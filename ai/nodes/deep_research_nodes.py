from agents.registry import query_planner_agent, report_writer_agent, research_analysis_agent
from models.deep_research import Evidence, KnowledgeGap, WebDocument
from nodes.query_planner_nodes import build_query_plan_input
from search.fetch import DocumentFetcher
from search.orchestrator import SearchOrchestrator
from search.providers import ExaSearchProvider, TavilySearchProvider
from states.deep_research_state import DeepResearchState

# guaranteed rounds of research before confidence/no-gaps can end it early —
# without this, a confident first pass over a handful of documents produces
# a thin report even though the iteration budget below allows for much more
MIN_ITERATIONS = 3

# hard stop, so a stubborn set of gaps can never loop forever
MAX_ITERATIONS = 6

# "good enough to act on" — see RESEARCH_ANALYSIS_PROMPT for the scale
CONFIDENCE_THRESHOLD = 0.75

# how many newly-found pages to fetch full content for per round — also
# the natural cap on analyze_node's per-round input, now that it only ever
# sees this round's new documents (see build_analysis_input)
MAX_DOCUMENTS_PER_ROUND = 18

# cap per-document text so a single long page cannot crowd out the rest
MAX_CHARS_PER_DOCUMENT = 4000

# module-level singletons: the orchestrator's cache and per-provider rate
# limits are only useful if every round shares the same instance
_orchestrator = SearchOrchestrator([TavilySearchProvider(), ExaSearchProvider()])
_fetcher = DocumentFetcher()


async def search_node(state: DeepResearchState) -> dict:
    results = await _orchestrator.search(
        state["search_queries"],
        max_results_per_provider=8,
    )

    # delta only — search_results accumulates via the state's add-reducer
    return {"search_results": results}


async def fetch_documents_node(state: DeepResearchState) -> dict:
    """Fetch full content for results not already in the corpus.

    Dedup is by URL against what's already fetched, not against this round's
    raw search results — the same page can legitimately show up again under
    a different query, and that's fine as long as we don't pay to fetch it
    twice.
    """

    known_urls = {doc.url for doc in state["documents"]}
    candidates = [r for r in state["search_results"] if r.url not in known_urls]

    # de-dup candidates themselves (same URL can appear once per query)
    seen: set[str] = set()
    unique_candidates = []
    for result in candidates:
        if result.url in seen:
            continue
        seen.add(result.url)
        unique_candidates.append(result)

    unique_candidates.sort(key=lambda r: r.score, reverse=True)
    targets = unique_candidates[:MAX_DOCUMENTS_PER_ROUND]

    documents: list[WebDocument] = await _fetcher.fetch_many(targets)

    return {
        "documents": documents,
        "latest_documents": documents,
    }


def build_analysis_input(
    objective: str,
    previous_evidence: list[Evidence],
    new_documents: list[WebDocument],
    previous_gaps: list[KnowledgeGap],
) -> str:
    # Every document is analyzed exactly once, in the round it's fetched —
    # fetch_documents_node already dedupes by URL, so a document is never
    # "new" twice. What earlier rounds' documents supported is carried
    # forward as compact Evidence instead of being resent as raw text, so
    # the prompt stays bounded by MAX_DOCUMENTS_PER_ROUND (this round's
    # fetch) rather than growing with the whole corpus across iterations.
    evidence_lines = "\n".join(
        f"- {item.claim} ({', '.join(item.supporting_sources)}) "
        f"[confidence: {item.confidence:.2f}]\n  {item.explanation}"
        for item in previous_evidence
    ) or "None yet."

    doc_blocks = "\n\n".join(
        f"[{i}] {doc.title}\nURL: {doc.url}\n{doc.content[:MAX_CHARS_PER_DOCUMENT]}"
        for i, doc in enumerate(new_documents, start=1)
    )

    gap_lines = "\n".join(f"- {gap.question}" for gap in previous_gaps) or "None yet."

    return f"""
Research Objective:
{objective}

Previously Identified Gaps:
{gap_lines}

Evidence Already Extracted (from earlier rounds' documents, not shown again):
{evidence_lines}

New Source Documents Gathered This Round:
{doc_blocks or "No new documents were gathered this round."}
"""


async def analyze_node(state: DeepResearchState) -> dict:
    result = await research_analysis_agent.run(
        build_analysis_input(
            state["objective"],
            state["evidence"],
            state["latest_documents"],
            state["knowledge_gaps"],
        )
    )
    analysis = result.output

    return {
        "evidence": analysis.evidence,
        "knowledge_gaps": analysis.knowledge_gaps,
        "confidence": analysis.confidence,
    }


def should_continue(state: DeepResearchState) -> str:
    """Pure router — see check_missing_information for why conditional-edge
    functions must not mutate state."""

    if state["iteration"] < MIN_ITERATIONS:
        return "gap_requery"

    if state["confidence"] >= CONFIDENCE_THRESHOLD:
        return "synthesize_report"

    if state["iteration"] >= MAX_ITERATIONS:
        return "synthesize_report"

    if not state["knowledge_gaps"]:
        return "synthesize_report"

    return "gap_requery"


def build_gap_requery_input(objective: str, gaps: list[KnowledgeGap]) -> str:
    if not gaps:
        # Below MIN_ITERATIONS with nothing flagged as missing yet — push for
        # breadth on angles not yet covered, rather than "closing gaps" that
        # don't exist.
        return build_query_plan_input(
            f"{objective}\n\nEarlier rounds found no specific open questions "
            f"yet. Generate queries that explore different angles of this "
            f"objective than a first pass would — deeper, more specific, or "
            f"adjacent topics — to broaden and deepen the research."
        )

    ordered = sorted(gaps, key=lambda gap: gap.priority)
    gap_lines = "\n".join(f"- {gap.question} ({gap.reason})" for gap in ordered)

    return build_query_plan_input(
        f"{objective}\n\nThe previous round of research left these specific "
        f"gaps open. Generate queries that close them:\n{gap_lines}"
    )


async def gap_requery_node(state: DeepResearchState) -> dict:
    result = await query_planner_agent.run(
        build_gap_requery_input(state["objective"], state["knowledge_gaps"])
    )

    return {
        "query_plan": result.output,
        "search_queries": result.output.search_queries,
        "iteration": state["iteration"] + 1,
    }


def build_report_input(
    objective: str,
    evidence: list[Evidence],
    knowledge_gaps: list[KnowledgeGap],
) -> str:
    evidence_lines = "\n".join(
        f"- {item.claim} ({', '.join(item.supporting_sources)}) "
        f"[confidence: {item.confidence:.2f}]\n  {item.explanation}"
        for item in evidence
    ) or "No evidence was gathered."

    gap_lines = "\n".join(f"- {gap.question}" for gap in knowledge_gaps) or "None."

    return f"""
Research Objective:
{objective}

Evidence:
{evidence_lines}

Remaining Open Questions:
{gap_lines}
"""


async def synthesize_report_node(state: DeepResearchState) -> dict:
    result = await report_writer_agent.run(
        build_report_input(state["objective"], state["evidence"], state["knowledge_gaps"])
    )
    report = result.output

    # Derived completion signals are computed here, not trusted from the
    # model — same convention as requirements_nodes.py's _refresh_scores:
    # decided in code, so they can never drift from what the research loop
    # itself already determined.
    report.confidence_score = state["confidence"]
    report.readiness_score = round(state["confidence"] * 100)
    report.is_complete = (
        state["confidence"] >= CONFIDENCE_THRESHOLD or not state["knowledge_gaps"]
    )
    report.knowledge_gaps = state["knowledge_gaps"]

    return {"final_report": report.report_markdown, "discovery_report": report}
