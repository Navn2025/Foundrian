from pydantic import BaseModel, Field


class SearchQuery(BaseModel):
    query: str = Field(
        description="Search query."
    )

    reason: str = Field(
        description="Why this query is needed."
    )

    priority: int = Field(
        ge=1,
        le=5
    )


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str

    # Which provider returned it. After a merge this can name several,
    # e.g. "exa+tavily" — two providers agreeing is a credibility signal.
    provider: str

    # Stable hash of the normalized URL, and the query that found it. Both are
    # stamped by the orchestrator rather than the adapters, so the dedup key is
    # computed in exactly one place. Evidence.supporting_sources points at `id`.
    id: str = ""
    query: str = ""

    # Provider-native relevance. Only comparable within a single provider —
    # never sort a merged list by it.
    score: float = 0.0

    published_date: str = ""


class WebDocument(BaseModel):
    title: str
    url: str
    content: str
    source: str


class Evidence(BaseModel):
    claim: str
    explanation: str
    supporting_sources: list[str]

    confidence: float = Field(
        ge=0,
        le=1
    )


class KnowledgeGap(BaseModel):
    question: str
    reason: str

    priority: int = Field(
        ge=1,
        le=5
    )


class QueryPlan(BaseModel):
    objective: str
    search_queries: list[SearchQuery]
    strategy: str
    expected_information: list[str]


class ResearchAnalysis(BaseModel):
    """Output of one analysis pass over the accumulated document corpus.

    Recomputed from scratch each round rather than appended to — the analysis
    agent reads every document collected so far, so re-emitting the full
    evidence and gap list (instead of a delta) is what lets a gap that got
    closed this round actually disappear instead of lingering forever.
    """

    evidence: list[Evidence] = Field(default_factory=list)

    knowledge_gaps: list[KnowledgeGap] = Field(default_factory=list)

    # how well "objective" is answered by the evidence gathered so far
    confidence: float = Field(ge=0, le=1)


class MarketSize(BaseModel):
    tam: str = Field(default="", description="Total addressable market, if the evidence supports an estimate.")
    sam: str = Field(default="", description="Serviceable addressable market, if the evidence supports an estimate.")
    som: str = Field(default="", description="Serviceable obtainable market, if the evidence supports an estimate.")


class InitialFeasibility(BaseModel):
    status: str = Field(default="", description="e.g. feasible, feasible_with_caveats, not_feasible.")
    reason: str = Field(default="", description="Why, grounded in the evidence gathered.")


class DiscoveryReport(BaseModel):
    """The structured output of a completed deep-research run — what the
    Supervisor Agent reads to decide which execution teams are needed.

    report_markdown carries the same long-form report a human would read;
    the rest is that report's content broken into fields a downstream agent
    can reason over without re-parsing prose. confidence_score,
    readiness_score, and is_complete are overwritten by synthesize_report_node
    from the research loop's own state rather than trusted from the model —
    see build_report_input's caller for why.
    """

    report_markdown: str = Field(description="The full long-form research report, exactly as specified below.")

    market_overview: str = Field(default="")
    market_size: MarketSize = Field(default_factory=MarketSize)
    competitors: list[str] = Field(default_factory=list)
    industry_trends: list[str] = Field(default_factory=list)
    regulations: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    research_summary: str = Field(default="", description="A short summary, distinct from report_markdown.")
    initial_feasibility: InitialFeasibility = Field(default_factory=InitialFeasibility)

    confidence_score: float = Field(ge=0, le=1, default=0.0)
    readiness_score: int = Field(ge=0, le=100, default=0)
    is_complete: bool = False

    # Same gaps as the "## Open Questions" section of report_markdown, kept
    # structured too — set by synthesize_report_node from the research
    # loop's own state (same "decided in code" convention as
    # confidence_score/readiness_score/is_complete above), so
    # nodes/research_nodes.py's founder Q&A loop can iterate them without
    # re-parsing prose.
    knowledge_gaps: list[KnowledgeGap] = Field(default_factory=list)
