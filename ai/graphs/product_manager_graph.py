from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.product_team_nodes import (
    competitor_analyst_node,
    mvp_agent_node,
    orchestrator_node,
    prd_agent_node,
    prioritization_agent_node,
    product_report_node,
    product_research_node,
    product_review_node,
    requirement_agent_node,
    rework_competitor_analyst_node,
    rework_mvp_agent_node,
    rework_prd_agent_node,
    rework_prioritization_agent_node,
    rework_product_research_node,
    rework_requirement_agent_node,
    rework_roadmap_agent_node,
    rework_ux_analyst_node,
    rework_user_story_agent_node,
    roadmap_agent_node,
    should_rework,
    user_story_agent_node,
    ux_analyst_node,
)
from states.product_manager_state import ProductManagerState


def build_product_manager_graph():
    builder = StateGraph(ProductManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("product_research", product_research_node)
    builder.add_node("requirement_agent", requirement_agent_node)
    builder.add_node("ux_analyst", ux_analyst_node)
    builder.add_node("competitor_analyst", competitor_analyst_node)
    builder.add_node("prd_agent", prd_agent_node)
    builder.add_node("user_story_agent", user_story_agent_node)
    builder.add_node("mvp_agent", mvp_agent_node)
    builder.add_node("roadmap_agent", roadmap_agent_node)
    builder.add_node("prioritization_agent", prioritization_agent_node)
    builder.add_node("product_review", product_review_node)
    builder.add_node("product_report", product_report_node)

    # One rework node per stage — each re-runs only that stage's own agent
    # (reading the Prior Product Review from state) and returns straight to
    # product_review, rather than re-entering the forward chain. See
    # should_rework / _REWORK_TARGETS in nodes/product_team_nodes.py.
    builder.add_node("rework_product_research", rework_product_research_node)
    builder.add_node("rework_requirement_agent", rework_requirement_agent_node)
    builder.add_node("rework_ux_analyst", rework_ux_analyst_node)
    builder.add_node("rework_competitor_analyst", rework_competitor_analyst_node)
    builder.add_node("rework_prd_agent", rework_prd_agent_node)
    builder.add_node("rework_user_story_agent", rework_user_story_agent_node)
    builder.add_node("rework_mvp_agent", rework_mvp_agent_node)
    builder.add_node("rework_roadmap_agent", rework_roadmap_agent_node)
    builder.add_node("rework_prioritization_agent", rework_prioritization_agent_node)

    builder.add_edge(START, "orchestrator")
    builder.add_edge("orchestrator", "product_research")

    # Layer 1 — Requirement, UX, and Competitor each read only the Product
    # Research (and Brief), so they run in parallel.
    builder.add_edge("product_research", "requirement_agent")
    builder.add_edge("product_research", "ux_analyst")
    builder.add_edge("product_research", "competitor_analyst")

    # PRD Agent waits for all of layer 1 (LangGraph fans a node in once
    # every incoming edge's source has completed).
    builder.add_edge("requirement_agent", "prd_agent")
    builder.add_edge("ux_analyst", "prd_agent")
    builder.add_edge("competitor_analyst", "prd_agent")

    # Layer 2 — User Story and MVP each depend only on the PRD.
    builder.add_edge("prd_agent", "user_story_agent")
    builder.add_edge("prd_agent", "mvp_agent")

    # Roadmap waits for all of layer 2.
    builder.add_edge("user_story_agent", "roadmap_agent")
    builder.add_edge("mvp_agent", "roadmap_agent")

    builder.add_edge("roadmap_agent", "prioritization_agent")
    builder.add_edge("prioritization_agent", "product_review")

    # Review is the loop's only decision point: APPROVE moves on to the
    # report; REJECT names exactly one stage to re-run, bounded by
    # MAX_REWORKS in nodes/product_team_nodes.py so a stubborn Review can
    # never loop forever.
    builder.add_conditional_edges(
        "product_review",
        should_rework,
        {
            "rework_product_research": "rework_product_research",
            "rework_requirement_agent": "rework_requirement_agent",
            "rework_ux_analyst": "rework_ux_analyst",
            "rework_competitor_analyst": "rework_competitor_analyst",
            "rework_prd_agent": "rework_prd_agent",
            "rework_user_story_agent": "rework_user_story_agent",
            "rework_mvp_agent": "rework_mvp_agent",
            "rework_roadmap_agent": "rework_roadmap_agent",
            "rework_prioritization_agent": "rework_prioritization_agent",
            "product_report": "product_report",
        },
    )

    # Each rework node returns straight to the Review — only the flagged
    # agent re-runs, not the rest of the chain.
    builder.add_edge("rework_product_research", "product_review")
    builder.add_edge("rework_requirement_agent", "product_review")
    builder.add_edge("rework_ux_analyst", "product_review")
    builder.add_edge("rework_competitor_analyst", "product_review")
    builder.add_edge("rework_prd_agent", "product_review")
    builder.add_edge("rework_user_story_agent", "product_review")
    builder.add_edge("rework_mvp_agent", "product_review")
    builder.add_edge("rework_roadmap_agent", "product_review")
    builder.add_edge("rework_prioritization_agent", "product_review")

    builder.add_edge("product_report", END)

    return builder.compile(checkpointer=memory)


product_manager_graph = build_product_manager_graph()
