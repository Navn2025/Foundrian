import os

from exa_py import AsyncExa
from tavily import AsyncTavilyClient

from models.deep_research import SearchResult
from search.base import SearchProvider


class TavilySearchProvider(SearchProvider):
    """Broad web search — general/news coverage, fast."""

    name = "tavily"

    def __init__(self, api_key: str | None = None):
        self._client = AsyncTavilyClient(api_key=api_key or os.getenv("TAVILY_API_KEY"))

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        response = await self._client.search(
            query,
            max_results=max_results,
            search_depth="advanced",
        )

        # provider="" is deliberate: the orchestrator stamps identity itself
        # (see search/base.py's docstring on why that split exists)
        return [
            SearchResult(
                title=item.get("title") or "",
                url=item.get("url") or "",
                snippet=item.get("content") or "",
                provider="",
                score=item.get("score") or 0.0,
                published_date=item.get("published_date") or "",
            )
            for item in response.get("results", [])
        ]


class ExaSearchProvider(SearchProvider):
    """Semantic/neural search — better for conceptual and long-tail queries."""

    name = "exa"

    def __init__(self, api_key: str | None = None):
        # "" rather than None when unset: Exa's constructor raises on a
        # missing key immediately, which would take the whole module down
        # at import time. An empty key fails at call time instead, where the
        # orchestrator already isolates and reports provider auth failures.
        self._client = AsyncExa(api_key=api_key or os.getenv("EXA_API_KEY") or "")

    async def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        response = await self._client.search_and_contents(
            query,
            num_results=max_results,
            text=True,
        )

        return [
            SearchResult(
                title=item.title or "",
                url=item.url or "",
                snippet=(item.summary or item.text or "")[:500],
                provider="",
                score=item.score or 0.0,
                published_date=item.published_date or "",
            )
            for item in response.results
        ]
