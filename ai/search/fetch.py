import asyncio
import logging
import os
import re
from urllib.parse import urlsplit

from firecrawl import AsyncFirecrawl

from models.deep_research import SearchResult, WebDocument

logger = logging.getLogger(__name__)

# Firecrawl's rate-limit message includes "retry after Xs" — honor that
# instead of guessing a backoff that's too short (wastes the retry) or too
# long (wastes wall-clock time).
_RETRY_AFTER_RE = re.compile(r"retry after (\d+(?:\.\d+)?)s", re.IGNORECASE)

# Firecrawl refuses these outright ("Website Not Supported") — a permanent,
# not transient, failure. Skipping them locally saves a request against the
# rate-limit budget that has zero chance of succeeding.
_UNSUPPORTED_HOSTS = {"linkedin.com", "www.linkedin.com"}


def _is_rate_limited(error: BaseException) -> bool:
    status = getattr(error, "status_code", None)
    if status == 429:
        return True
    return "rate limit" in str(error).lower()


def _is_unsupported_host(url: str) -> bool:
    return urlsplit(url).netloc.lower() in _UNSUPPORTED_HOSTS


class DocumentFetcher:
    """Turns a SearchResult into full page content via Firecrawl.

    A scrape failure never drops the result — it falls back to the search
    snippet, so one flaky page can't erase a source the search step already
    found relevant. Mirrors SearchProvider's failure philosophy: isolate,
    don't propagate.

    Fetches run in small concurrent batches (fetch_many), not fully
    sequential and not fully parallel — a real latency fix (a full research
    round's worth of documents fetched one at a time, each with a long
    timeout, was the single biggest source of end-to-end wall-clock time;
    confirmed live via repeated TimeoutErrors on slow/dead pages) balanced
    against Firecrawl's free-tier rate limit (a handful of requests per
    minute — firing all of a round's documents at once would trigger a wave
    of 429s that individually backoff-retry, likely net slower than staying
    sequential). batch_size=4 is a middle ground, not a proven-optimal
    number — tune it if it turns out too aggressive (more 429s than before)
    or too conservative (still feels slow).
    """

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float = 20.0,
        max_attempts: int = 3,
        default_retry_backoff: float = 12.0,
        batch_size: int = 4,
    ):
        # A non-empty placeholder rather than None/"" when unset: Firecrawl's
        # v2 client rejects any falsy key at construction time, which would
        # take the whole module down at import. A bogus key instead fails
        # the HTTP call itself, which fetch() already catches and falls back
        # to the search snippet for.
        self._client = AsyncFirecrawl(api_key=api_key or os.getenv("FIRECRAWL_API_KEY") or "unset")
        # Lowered from 45s: a page that's going to fail isn't more likely to
        # succeed by waiting longer, and the failure path (timeout) is
        # exactly what was costing the most real time — a fallback to the
        # search snippet is still available either way, so failing faster
        # here is a straightforward win, not a quality/speed tradeoff.
        self.timeout = timeout
        self.max_attempts = max(1, max_attempts)
        self.default_retry_backoff = default_retry_backoff
        self.batch_size = max(1, batch_size)

    async def fetch(self, result: SearchResult) -> WebDocument:
        content = ""
        title = result.title

        if _is_unsupported_host(result.url):
            return WebDocument(
                title=title,
                url=result.url,
                content=result.snippet,
                source=result.provider,
            )

        for attempt in range(1, self.max_attempts + 1):
            try:
                document = await asyncio.wait_for(
                    self._client.scrape(
                        result.url,
                        formats=["markdown"],
                        only_main_content=True,
                    ),
                    self.timeout,
                )
                content = (document.markdown or "").strip()
                if document.metadata and document.metadata.title:
                    title = document.metadata.title
                break
            except Exception as error:
                if attempt == self.max_attempts or not _is_rate_limited(error):
                    # str(TimeoutError()) is "" — name the exception type too,
                    # so a timeout doesn't log as a blank, useless message.
                    logger.warning(
                        "scrape failed for %s: %s: %s",
                        result.url, type(error).__name__, error,
                    )
                    break

                match = _RETRY_AFTER_RE.search(str(error))
                wait = float(match.group(1)) + 1 if match else self.default_retry_backoff
                await asyncio.sleep(wait)

        return WebDocument(
            title=title,
            url=result.url,
            content=content or result.snippet,
            source=result.provider,
        )

    async def fetch_many(self, results: list[SearchResult]) -> list[WebDocument]:
        """Batched concurrency (self.batch_size at a time), not fully
        sequential — see the class docstring for why not fully parallel
        either. Order of the returned documents matches the input order."""

        documents: list[WebDocument] = []

        for i in range(0, len(results), self.batch_size):
            batch = results[i : i + self.batch_size]
            documents.extend(await asyncio.gather(*(self.fetch(r) for r in batch)))

        return documents
