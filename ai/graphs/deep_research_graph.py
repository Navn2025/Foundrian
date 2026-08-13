from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.deep_research_nodes import (
    analyze_node,
    fetch_documents_node,
    gap_requery_node,
    search_node,
    should_continue,
    synthesize_report_node,
)
from nodes.query_planner_nodes import query_planner_node
from states.deep_research_state import DeepResearchState


def build_deep_research_graph():
    builder = StateGraph(DeepResearchState)

    builder.add_node("query_planner", query_planner_node)
    builder.add_node("search", search_node)
    builder.add_node("fetch_documents", fetch_documents_node)
    builder.add_node("analyze", analyze_node)
    builder.add_node("gap_requery", gap_requery_node)
    builder.add_node("synthesize_report", synthesize_report_node)

    builder.add_edge(START, "query_planner")
    builder.add_edge("query_planner", "search")
    builder.add_edge("search", "fetch_documents")
    builder.add_edge("fetch_documents", "analyze")

    # analyze is the loop's only decision point: either a gap is worth
    # another round of search, or we have enough to write the report
    builder.add_conditional_edges(
        "analyze",
        should_continue,
        {
            "gap_requery": "gap_requery",
            "synthesize_report": "synthesize_report",
        },
    )
    builder.add_edge("gap_requery", "search")
    builder.add_edge("synthesize_report", END)

    return builder.compile(checkpointer=memory)


deep_research_graph = build_deep_research_graph()
