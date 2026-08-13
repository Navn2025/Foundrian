import asyncio
import logging
from collections.abc import Callable
from enum import Enum

from models.deep_research import SearchQuery, SearchResult
from search.base import SearchProvider
from search.urls import result_id

logger = logging.getLogger(__name__)


class SearchMode(str, Enum):
    #: every provider sees every query, results deduped afterwards. Best
    #: recall, highest cost.
    MERGE = "merge"

    #: providers are tried in order until one returns results. Cheapest, and
    #: the natural fallback path when a provider is down.
    RACE = "race"

    #: a caller-supplied router picks the providers per query.
    ROUTE = "route"


Router = Callable[[SearchQuery, list[SearchProvider]], list[SearchProvider]]


class ProviderFailure(Exception):
    """Wraps whatever a provider raised, tagged with which one and for what."""

    def __init__(self, provider: str, query: str, error: BaseException):
        super().__init__(f"{provider} failed on {query!r}: {error}")
        self.provider = provider
        self.query = query
        self.error = error


def _is_retryable(error: BaseException) -> bool:
    """Retry transient failures only. An invalid API key will still be invalid
    on the third attempt — retrying it just costs three times the latency."""

    status = getattr(error, "status_code", None) or getattr(
        getattr(error, "response", None), "status_code", None
    )
    if status is not None:
        return status == 429 or status >= 500

    text = f"{type(error).__name__} {error}".lower()
    if any(word in text for word in ("api key", "apikey", "unauthorized", "forbidden", "invalid key")):
        return False

    return isinstance(error, (asyncio.TimeoutError, ConnectionError, OSError))


class SearchOrchestrator:
    """Runs queries across providers and returns one clean result set.

    Everything that must behave identically no matter which provider is
    plugged in lives here: failure isolation, retries, concurrency limits,
    caching, identity and dedup.
    """

    def __init__(
        self,
        providers: list[SearchProvider],
        *,
        mode: SearchMode = SearchMode.MERGE,
        router: Router | None = None,
        max_concurrency_per_provider: int = 4,
        max_attempts: int = 3,
        retry_backoff: float = 0.5,
        cache: bool = True,
        timeout: float | None = 30.0,
    ):
        if mode is SearchMode.ROUTE and router is None:
            raise ValueError("SearchMode.ROUTE needs a router")

        self.providers = providers
        self.mode = mode
        self.router = router
        self.max_attempts = max(1, max_attempts)
        self.retry_backoff = retry_backoff
        self.timeout = timeout

        self._limits = {
            provider.key: asyncio.Semaphore(max_concurrency_per_provider)
            for provider in providers
        }
        self._cache: dict[tuple[str, str, int], list[SearchResult]] | None = {} if cache else None

        #: failures from the most recent search() call, for logging and tests
        self.failures: list[ProviderFailure] = []

    # ----------------------------------------------------------------- calls

    async def _call(
        self,
        provider: SearchProvider,
        query: str,
        max_results: int,
    ) -> list[SearchResult]:
        """One provider, one query, with the cross-cutting rules applied."""

        cache_key = (provider.key, query.strip().lower(), max_results)

        if self._cache is not None and cache_key in self._cache:
            # the research loop re-issues near-identical queries every round;
            # this is where we stop paying for that twice
            return [r.model_copy(deep=True) for r in self._cache[cache_key]]

        results: list[SearchResult] | None = None

        for attempt in range(1, self.max_attempts + 1):
            try:
                async with self._limits[provider.key]:
                    coro = provider.search(query=query, max_results=max_results)
                    results = await (
                        asyncio.wait_for(coro, self.timeout) if self.timeout else coro
                    )
                break
            except Exception as error:
                if attempt == self.max_attempts or not _is_retryable(error):
                    raise ProviderFailure(provider.key, query, error) from error
                await asyncio.sleep(self.retry_backoff * (2 ** (attempt - 1)))

        stamped = self._stamp(results or [], provider=provider.key, query=query)

        if self._cache is not None:
            self._cache[cache_key] = [r.model_copy(deep=True) for r in stamped]

        return stamped

    def _stamp(
        self,
        results: list[SearchResult],
        *,
        provider: str,
        query: str,
    ) -> list[SearchResult]:
        """Identity is assigned here, not in the adapters — one place to get
        the dedup key right, and adapters that cannot get it wrong."""

        stamped = []
        for result in results:
            if not result.url:
                continue
            stamped.append(
                result.model_copy(update={
                    "id": result.id or result_id(result.url),
                    "query": result.query or query,
                    "provider": result.provider or provider,
                })
            )
        return stamped

    # ---------------------------------------------------------------- modes

    def _providers_for(self, search_query: SearchQuery) -> list[SearchProvider]:
        if self.mode is SearchMode.ROUTE:
            return list(self.router(search_query, self.providers))
        return self.providers

    async def _race(self, search_query: SearchQuery, max_results: int) -> list[SearchResult]:
        """First provider that actually returns something wins; a failure or an
        empty answer falls through to the next instead of ending the query."""

        for provider in self._providers_for(search_query):
            try:
                results = await self._call(provider, search_query.query, max_results)
            except ProviderFailure as failure:
                self.failures.append(failure)
                logger.warning("%s", failure)
                continue

            if results:
                return results

        return []

    async def _fan_out(self, search_query: SearchQuery, max_results: int) -> list[SearchResult]:
        providers = self._providers_for(search_query)

        # return_exceptions=True is the whole point: one provider rate-limiting
        # must not discard the results the others already returned
        gathered = await asyncio.gather(
            *(self._call(p, search_query.query, max_results) for p in providers),
            return_exceptions=True,
        )

        results: list[SearchResult] = []
        for provider, outcome in zip(providers, gathered):
            if isinstance(outcome, BaseException):
                failure = (
                    outcome if isinstance(outcome, ProviderFailure)
                    else ProviderFailure(provider.key, search_query.query, outcome)
                )
                self.failures.append(failure)
                logger.warning("%s", failure)
                continue
            results.extend(outcome)

        return results

    # --------------------------------------------------------------- public

    async def search(
        self,
        queries: list[SearchQuery],
        max_results_per_provider: int = 10,
        max_results_per_query: int | None = None,
    ) -> list[SearchResult]:

        self.failures = []

        if not self.providers or not queries:
            return []

        runner = self._race if self.mode is SearchMode.RACE else self._fan_out

        per_query = await asyncio.gather(
            *(runner(q, max_results_per_provider) for q in queries)
        )

        merged: list[SearchResult] = []
        for results in per_query:
            merged.extend(self._dedupe(results, limit=max_results_per_query))

        return merged

    def _dedupe(
        self,
        results: list[SearchResult],
        limit: int | None = None,
    ) -> list[SearchResult]:
        """Collapse the same page returned by several providers into one entry.

        Keyed on (query, id): provider duplication is pure waste and gets
        merged, but a page that answers two different queries stays linked to
        both — that linkage is what lets evidence be traced back to a question.
        """

        by_key: dict[tuple[str, str], SearchResult] = {}

        for result in results:
            key = (result.query, result.id)
            seen = by_key.get(key)

            if seen is None:
                by_key[key] = result
                continue

            providers = sorted({*seen.provider.split("+"), *result.provider.split("+")} - {""})

            by_key[key] = seen.model_copy(update={
                # agreement across providers is worth keeping, not discarding
                "provider": "+".join(providers),
                # scores are not comparable across providers, so keep the
                # strongest claim rather than averaging incomparable numbers
                "score": max(seen.score, result.score),
                "snippet": seen.snippet if len(seen.snippet) >= len(result.snippet) else result.snippet,
                "title": seen.title or result.title,
                "published_date": seen.published_date or result.published_date,
            })

        deduped = list(by_key.values())
        return deduped[:limit] if limit else deduped
