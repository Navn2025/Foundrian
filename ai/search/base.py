from abc import ABC, abstractmethod

from models.deep_research import SearchResult


class SearchProvider(ABC):
    """A provider does one thing: turn a query into that provider's results,
    normalized onto SearchResult.

    Deliberately dumb. Retries, concurrency limits, caching, dedup and
    identity belong to the orchestrator, so every provider behaves the same
    way under load and no two of them implement those rules slightly
    differently.
    """

    #: short, stable key used for caching and per-provider rate limiting
    name: str = ""

    @abstractmethod
    async def search(
        self,
        query: str,
        max_results: int = 10,
    ) -> list[SearchResult]:
        """Return search results."""
        raise NotImplementedError

    @property
    def key(self) -> str:
        return self.name or type(self).__name__.replace("SearchProvider", "").lower()
