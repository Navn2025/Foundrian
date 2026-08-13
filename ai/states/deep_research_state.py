import operator
from typing import Annotated, TypedDict

from models.deep_research import (
    DiscoveryReport,
    Evidence,
    KnowledgeGap,
    QueryPlan,
    SearchQuery,
    SearchResult,
    WebDocument,
)


class DeepResearchState(TypedDict):
    objective: str

    query_plan: QueryPlan | None

    search_queries: list[SearchQuery]

    # grows every round — the orchestrator caches by query, so re-issuing a
    # past query in a later round costs nothing extra, and each node only
    # needs to return the round's new results for these to add up correctly.
    search_results: Annotated[list[SearchResult], operator.add]
    documents: Annotated[list[WebDocument], operator.add]

    # recomputed from the *whole* document corpus each round, not appended —
    # see ResearchAnalysis for why.
    evidence: list[Evidence]
    knowledge_gaps: list[KnowledgeGap]

    # latest round only — used to keep the analysis prompt bounded while the
    # cumulative document corpus continues to grow in state.
    latest_documents: list[WebDocument]

    iteration: int

    confidence: float

    final_report: str | None
    discovery_report: DiscoveryReport | None
