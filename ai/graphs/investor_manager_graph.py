from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.investor_team_nodes import (
    cap_table_node,
    due_diligence_node,
    executive_summary_node,
    funding_story_node,
    funding_strategy_node,
    investor_qa_node,
    investor_report_node,
    investor_research_node,
    investor_review_node,
    investor_target_node,
    orchestrator_node,
    pitch_deck_node,
    rework_cap_table_node,
    rework_due_diligence_node,
    rework_executive_summary_node,
    rework_funding_story_node,
    rework_funding_strategy_node,
    rework_investor_qa_node,
    rework_investor_research_node,
    rework_investor_target_node,
    rework_pitch_deck_node,
    rework_term_sheet_node,
    rework_valuation_node,
    should_rework,
    term_sheet_node,
    valuation_node,
)
from states.investor_manager_state import InvestorManagerState


def build_investor_manager_graph():
    builder = StateGraph(InvestorManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("investor_research", investor_research_node)
    builder.add_node("investor_target", investor_target_node)
    builder.add_node("funding_strategy", funding_strategy_node)
    builder.add_node("valuation", valuation_node)
    builder.add_node("executive_summary", executive_summary_node)
    builder.add_node("pitch_deck", pitch_deck_node)
    builder.add_node("funding_story", funding_story_node)
    builder.add_node("investor_qa", investor_qa_node)
    builder.add_node("due_diligence", due_diligence_node)
    builder.add_node("cap_table", cap_table_node)
    builder.add_node("term_sheet", term_sheet_node)
    builder.add_node("investor_review", investor_review_node)
    builder.add_node("investor_report", investor_report_node)

    # One rework node per stage — each re-runs only that stage's own agent
    # (reading the Prior Investor Review from state) and returns straight
    # to investor_review, rather than re-entering the forward chain. See
    # should_rework / _REWORK_TARGETS in nodes/investor_team_nodes.py.
    builder.add_node("rework_investor_research", rework_investor_research_node)
    builder.add_node("rework_investor_target", rework_investor_target_node)
    builder.add_node("rework_funding_strategy", rework_funding_strategy_node)
    builder.add_node("rework_valuation", rework_valuation_node)
    builder.add_node("rework_executive_summary", rework_executive_summary_node)
    builder.add_node("rework_pitch_deck", rework_pitch_deck_node)
    builder.add_node("rework_funding_story", rework_funding_story_node)
    builder.add_node("rework_investor_qa", rework_investor_qa_node)
    builder.add_node("rework_due_diligence", rework_due_diligence_node)
    builder.add_node("rework_cap_table", rework_cap_table_node)
    builder.add_node("rework_term_sheet", rework_term_sheet_node)

    builder.add_edge(START, "orchestrator")
    builder.add_edge("orchestrator", "investor_research")

    # Layer 1 — Investor Target, Funding Strategy, and Valuation each read
    # only Investor Research (and the Brief), so they run in parallel.
    builder.add_edge("investor_research", "investor_target")
    builder.add_edge("investor_research", "funding_strategy")
    builder.add_edge("investor_research", "valuation")

    # Executive Summary waits for all of layer 1 (LangGraph fans a node in
    # once every incoming edge's source has completed).
    builder.add_edge("investor_target", "executive_summary")
    builder.add_edge("funding_strategy", "executive_summary")
    builder.add_edge("valuation", "executive_summary")

    # Layer 2 — Pitch Deck and Funding Story each depend only on the
    # Executive Summary.
    builder.add_edge("executive_summary", "pitch_deck")
    builder.add_edge("executive_summary", "funding_story")

    # Investor Q&A waits for all of layer 2.
    builder.add_edge("pitch_deck", "investor_qa")
    builder.add_edge("funding_story", "investor_qa")

    builder.add_edge("investor_qa", "due_diligence")

    # Layer 3 — Cap Table and Term Sheet each depend on Due Diligence (and
    # read Funding Strategy/Valuation directly for the numbers).
    builder.add_edge("due_diligence", "cap_table")
    builder.add_edge("due_diligence", "term_sheet")

    # Investor Review waits for all of layer 3.
    builder.add_edge("cap_table", "investor_review")
    builder.add_edge("term_sheet", "investor_review")

    # Review is the loop's only decision point: PASS moves on to the
    # report; FAIL names exactly one stage to re-run, bounded by
    # MAX_REWORKS in nodes/investor_team_nodes.py so a stubborn Review can
    # never loop forever.
    builder.add_conditional_edges(
        "investor_review",
        should_rework,
        {
            "rework_investor_research": "rework_investor_research",
            "rework_investor_target": "rework_investor_target",
            "rework_funding_strategy": "rework_funding_strategy",
            "rework_valuation": "rework_valuation",
            "rework_executive_summary": "rework_executive_summary",
            "rework_pitch_deck": "rework_pitch_deck",
            "rework_funding_story": "rework_funding_story",
            "rework_investor_qa": "rework_investor_qa",
            "rework_due_diligence": "rework_due_diligence",
            "rework_cap_table": "rework_cap_table",
            "rework_term_sheet": "rework_term_sheet",
            "investor_report": "investor_report",
        },
    )

    # Each rework node returns straight to the Review — only the flagged
    # agent re-runs, not the rest of the chain.
    builder.add_edge("rework_investor_research", "investor_review")
    builder.add_edge("rework_investor_target", "investor_review")
    builder.add_edge("rework_funding_strategy", "investor_review")
    builder.add_edge("rework_valuation", "investor_review")
    builder.add_edge("rework_executive_summary", "investor_review")
    builder.add_edge("rework_pitch_deck", "investor_review")
    builder.add_edge("rework_funding_story", "investor_review")
    builder.add_edge("rework_investor_qa", "investor_review")
    builder.add_edge("rework_due_diligence", "investor_review")
    builder.add_edge("rework_cap_table", "investor_review")
    builder.add_edge("rework_term_sheet", "investor_review")

    builder.add_edge("investor_report", END)

    return builder.compile(checkpointer=memory)


investor_manager_graph = build_investor_manager_graph()
