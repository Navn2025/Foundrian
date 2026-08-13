from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.growth_team_nodes import (
    branding_node,
    content_node,
    email_crm_node,
    experimentation_node,
    growth_analytics_node,
    growth_report_node,
    growth_research_node,
    growth_review_node,
    launch_strategy_node,
    marketing_node,
    orchestrator_node,
    paid_acquisition_node,
    rework_branding_node,
    rework_content_node,
    rework_email_crm_node,
    rework_experimentation_node,
    rework_growth_analytics_node,
    rework_growth_research_node,
    rework_launch_strategy_node,
    rework_marketing_node,
    rework_paid_acquisition_node,
    rework_seo_node,
    rework_social_media_node,
    seo_node,
    should_rework,
    social_media_node,
)
from states.growth_manager_state import GrowthManagerState


def build_growth_manager_graph():
    builder = StateGraph(GrowthManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("growth_research", growth_research_node)
    builder.add_node("branding", branding_node)
    builder.add_node("marketing", marketing_node)
    builder.add_node("seo", seo_node)
    builder.add_node("content", content_node)
    builder.add_node("paid_acquisition", paid_acquisition_node)
    builder.add_node("social_media", social_media_node)
    builder.add_node("email_crm", email_crm_node)
    builder.add_node("launch_strategy", launch_strategy_node)
    builder.add_node("growth_analytics", growth_analytics_node)
    builder.add_node("experimentation", experimentation_node)
    builder.add_node("growth_review", growth_review_node)
    builder.add_node("growth_report", growth_report_node)

    # One rework node per stage — each re-runs only that stage's own agent
    # (reading the Prior Growth Review from state) and returns straight to
    # growth_review, rather than re-entering the forward chain. See
    # should_rework / _REWORK_TARGETS in nodes/growth_team_nodes.py.
    builder.add_node("rework_growth_research", rework_growth_research_node)
    builder.add_node("rework_branding", rework_branding_node)
    builder.add_node("rework_marketing", rework_marketing_node)
    builder.add_node("rework_seo", rework_seo_node)
    builder.add_node("rework_content", rework_content_node)
    builder.add_node("rework_paid_acquisition", rework_paid_acquisition_node)
    builder.add_node("rework_social_media", rework_social_media_node)
    builder.add_node("rework_email_crm", rework_email_crm_node)
    builder.add_node("rework_launch_strategy", rework_launch_strategy_node)
    builder.add_node("rework_growth_analytics", rework_growth_analytics_node)
    builder.add_node("rework_experimentation", rework_experimentation_node)

    builder.add_edge(START, "orchestrator")
    builder.add_edge("orchestrator", "growth_research")

    # Layer 1 — Branding, Marketing, and SEO each read only Growth Research
    # (and the Brief), so they run in parallel.
    builder.add_edge("growth_research", "branding")
    builder.add_edge("growth_research", "marketing")
    builder.add_edge("growth_research", "seo")

    # Content waits for all of layer 1 (LangGraph fans a node in once every
    # incoming edge's source has completed).
    builder.add_edge("branding", "content")
    builder.add_edge("marketing", "content")
    builder.add_edge("seo", "content")

    # Layer 2 — Paid Acquisition, Social Media, and Email/CRM each depend
    # only on Content.
    builder.add_edge("content", "paid_acquisition")
    builder.add_edge("content", "social_media")
    builder.add_edge("content", "email_crm")

    # Launch Strategy waits for all of layer 2.
    builder.add_edge("paid_acquisition", "launch_strategy")
    builder.add_edge("social_media", "launch_strategy")
    builder.add_edge("email_crm", "launch_strategy")

    builder.add_edge("launch_strategy", "growth_analytics")
    builder.add_edge("growth_analytics", "experimentation")
    builder.add_edge("experimentation", "growth_review")

    # Review is the loop's only decision point: PASS moves on to the
    # report; FAIL names exactly one stage to re-run, bounded by
    # MAX_REWORKS in nodes/growth_team_nodes.py so a stubborn Review can
    # never loop forever.
    builder.add_conditional_edges(
        "growth_review",
        should_rework,
        {
            "rework_growth_research": "rework_growth_research",
            "rework_branding": "rework_branding",
            "rework_marketing": "rework_marketing",
            "rework_seo": "rework_seo",
            "rework_content": "rework_content",
            "rework_paid_acquisition": "rework_paid_acquisition",
            "rework_social_media": "rework_social_media",
            "rework_email_crm": "rework_email_crm",
            "rework_launch_strategy": "rework_launch_strategy",
            "rework_growth_analytics": "rework_growth_analytics",
            "rework_experimentation": "rework_experimentation",
            "growth_report": "growth_report",
        },
    )

    # Each rework node returns straight to the Review — only the flagged
    # agent re-runs, not the rest of the chain.
    builder.add_edge("rework_growth_research", "growth_review")
    builder.add_edge("rework_branding", "growth_review")
    builder.add_edge("rework_marketing", "growth_review")
    builder.add_edge("rework_seo", "growth_review")
    builder.add_edge("rework_content", "growth_review")
    builder.add_edge("rework_paid_acquisition", "growth_review")
    builder.add_edge("rework_social_media", "growth_review")
    builder.add_edge("rework_email_crm", "growth_review")
    builder.add_edge("rework_launch_strategy", "growth_review")
    builder.add_edge("rework_growth_analytics", "growth_review")
    builder.add_edge("rework_experimentation", "growth_review")

    builder.add_edge("growth_report", END)

    return builder.compile(checkpointer=memory)


growth_manager_graph = build_growth_manager_graph()
