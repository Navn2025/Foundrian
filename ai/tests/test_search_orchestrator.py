"""Orchestrator behaviour, provider-free.

Everything worth checking here is about what happens when providers disagree,
overlap, or fall over — none of which needs a real API key. Run from the `ai`
directory with `pytest tests/test_search_orchestrator.py`.
"""

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from models.deep_research import SearchQuery, SearchResult  # noqa: E402
from search.base import SearchProvider  # noqa: E402
from search.orchestrator import ProviderFailure, SearchMode, SearchOrchestrator  # noqa: E402
from search.urls import normalize_url, result_id  # noqa: E402


class FakeProvider(SearchProvider):
    def __init__(self, name, urls=(), error=None, delay=0.0, fail_times=0):
        self.name = name
        self.urls = list(urls)
        self.error = error
        self.delay = delay
        self.fail_times = fail_times
        self.calls: list[str] = []
        self.peak_concurrency = 0
        self._in_flight = 0

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        self.calls.append(query)
        self._in_flight += 1
        self.peak_concurrency = max(self.peak_concurrency, self._in_flight)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            if self.fail_times > 0:
                self.fail_times -= 1
                raise ConnectionError("transient")
            if self.error:
                raise self.error
            return [
                SearchResult(
                    title=f"{self.name} on {url}",
                    url=url,
                    snippet=self.name * 3,
                    provider="",
                )
                for url in self.urls[:max_results]
            ]
        finally:
            self._in_flight -= 1


def q(text, priority=1):
    return SearchQuery(query=text, reason="because", priority=priority)


class TimeoutError429(Exception):
    status_code = 429


class AuthError(Exception):
    status_code = 401


# ------------------------------------------------------------------ urls

def test_normalize_url_collapses_cosmetic_differences():
    variants = [
        "https://www.Example.com/a/b/?utm_source=x&id=7#section",
        "http://example.com/a/b?id=7",
        "example.com/a/b/",
    ]
    assert normalize_url(variants[0]) == "https://example.com/a/b?id=7"
    assert normalize_url(variants[2]) == "https://example.com/a/b"

    # www, trailing slash, casing, tracking params, fragment and http/https
    # are all cosmetic: the first two variants are the same document
    assert len({result_id(v) for v in variants[:2]}) == 1

    # a different path is a different document
    assert result_id("https://example.com/a/b") != result_id("https://example.com/a/c")


# ------------------------------------------------- 1. failure isolation

@pytest.mark.asyncio
async def test_one_provider_failing_does_not_discard_the_others():
    good = FakeProvider("good", ["https://a.com"])
    bad = FakeProvider("bad", error=AuthError("invalid api key"))

    orch = SearchOrchestrator([good, bad])
    results = await orch.search([q("rural telemedicine")])

    assert [r.url for r in results] == ["https://a.com"]
    assert len(orch.failures) == 1
    assert orch.failures[0].provider == "bad"
    assert isinstance(orch.failures[0], ProviderFailure)


@pytest.mark.asyncio
async def test_all_providers_failing_returns_empty_not_raises():
    orch = SearchOrchestrator([
        FakeProvider("a", error=AuthError("bad key")),
        FakeProvider("b", error=AuthError("bad key")),
    ])

    assert await orch.search([q("anything")]) == []
    assert len(orch.failures) == 2


@pytest.mark.asyncio
async def test_transient_errors_retry_and_auth_errors_do_not():
    flaky = FakeProvider("flaky", ["https://a.com"], fail_times=2)
    orch = SearchOrchestrator([flaky], max_attempts=3, retry_backoff=0)
    assert len(await orch.search([q("x")])) == 1

    dead = FakeProvider("dead", error=AuthError("invalid api key"))
    orch = SearchOrchestrator([dead], max_attempts=3, retry_backoff=0)
    await orch.search([q("x")])
    assert len(dead.calls) == 1, "auth failures must not be retried"

    throttled = FakeProvider("throttled", error=TimeoutError429("rate limited"))
    orch = SearchOrchestrator([throttled], max_attempts=3, retry_backoff=0)
    await orch.search([q("x")])
    assert len(throttled.calls) == 3, "429 must be retried"


# ------------------------------------------------------------ 2. modes

@pytest.mark.asyncio
async def test_merge_hits_every_provider_race_stops_at_the_first():
    def pair():
        return FakeProvider("exa", ["https://a.com"]), FakeProvider("tavily", ["https://b.com"])

    exa, tavily = pair()
    merged = await SearchOrchestrator([exa, tavily], mode=SearchMode.MERGE).search([q("x")])
    assert len(merged) == 2 and len(exa.calls) == 1 and len(tavily.calls) == 1

    exa, tavily = pair()
    raced = await SearchOrchestrator([exa, tavily], mode=SearchMode.RACE).search([q("x")])
    assert len(raced) == 1 and len(tavily.calls) == 0, "second provider must not be paid for"


@pytest.mark.asyncio
async def test_race_falls_through_failures_and_empty_answers():
    dead = FakeProvider("dead", error=AuthError("bad key"))
    empty = FakeProvider("empty", [])
    good = FakeProvider("good", ["https://c.com"])

    orch = SearchOrchestrator([dead, empty, good], mode=SearchMode.RACE, retry_backoff=0)
    results = await orch.search([q("x")])

    assert [r.provider for r in results] == ["good"]
    assert len(empty.calls) == 1


@pytest.mark.asyncio
async def test_route_sends_each_query_to_its_own_provider():
    news = FakeProvider("tavily", ["https://news.com"])
    neural = FakeProvider("exa", ["https://paper.com"])

    def router(search_query, providers):
        return [news] if "latest" in search_query.query else [neural]

    orch = SearchOrchestrator([news, neural], mode=SearchMode.ROUTE, router=router)
    results = await orch.search([q("latest funding"), q("similar architectures")])

    assert {r.provider for r in results} == {"tavily", "exa"}
    assert news.calls == ["latest funding"] and neural.calls == ["similar architectures"]


def test_route_without_a_router_is_rejected_at_construction():
    with pytest.raises(ValueError):
        SearchOrchestrator([FakeProvider("a")], mode=SearchMode.ROUTE)


# --------------------------------------------- 3. identity, dedup, linkage

@pytest.mark.asyncio
async def test_same_page_from_two_providers_becomes_one_result():
    exa = FakeProvider("exa", ["https://www.shared.com/page/?utm_source=x"])
    tavily = FakeProvider("tavily", ["http://shared.com/page"])

    results = await SearchOrchestrator([exa, tavily]).search([q("x")])

    assert len(results) == 1, "cosmetic URL differences must not survive dedup"
    assert results[0].provider == "exa+tavily", "agreement is kept, not discarded"


@pytest.mark.asyncio
async def test_results_are_stamped_with_id_and_query():
    orch = SearchOrchestrator([FakeProvider("exa", ["https://a.com"])])
    (result,) = await orch.search([q("rural telemedicine india")])

    assert result.id == result_id("https://a.com")
    assert result.query == "rural telemedicine india"


@pytest.mark.asyncio
async def test_one_page_answering_two_queries_stays_linked_to_both():
    orch = SearchOrchestrator([FakeProvider("exa", ["https://a.com"])])
    results = await orch.search([q("first question"), q("second question")])

    assert len(results) == 2
    assert {r.query for r in results} == {"first question", "second question"}
    assert len({r.id for r in results}) == 1, "same page, same id"


@pytest.mark.asyncio
async def test_results_without_a_url_are_dropped():
    class Junk(FakeProvider):
        async def search(self, query, max_results=10):
            return [SearchResult(title="t", url="", snippet="s", provider="")]

    assert await SearchOrchestrator([Junk("junk")]).search([q("x")]) == []


# --------------------------------------------------- cost and rate limits

@pytest.mark.asyncio
async def test_repeat_queries_are_served_from_cache():
    provider = FakeProvider("exa", ["https://a.com"])
    orch = SearchOrchestrator([provider])

    await orch.search([q("same question")])
    await orch.search([q("Same Question  ")])

    assert len(provider.calls) == 1, "the research loop re-asks; we pay once"


@pytest.mark.asyncio
async def test_concurrency_is_capped_per_provider():
    provider = FakeProvider("exa", ["https://a.com"], delay=0.01)
    orch = SearchOrchestrator([provider], max_concurrency_per_provider=2, cache=False)

    await orch.search([q(f"query {i}") for i in range(8)])

    assert provider.peak_concurrency <= 2


@pytest.mark.asyncio
async def test_no_providers_or_no_queries_is_not_an_error():
    assert await SearchOrchestrator([]).search([q("x")]) == []
    assert await SearchOrchestrator([FakeProvider("a", ["https://a.com"])]).search([]) == []
