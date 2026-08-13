from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.ui_team_nodes import (
    accessibility_node,
    ask_assets,
    ask_design_approval,
    ask_ui_specification,
    asset_manager_node,
    html_generator_node,
    orchestrator_node,
    responsive_node,
    rework_accessibility_node,
    rework_asset_manager_node,
    rework_html_generator_node,
    rework_responsive_node,
    rework_ui_assembly_node,
    rework_ui_designer_node,
    rework_ui_specification_node,
    rework_ux_planner_node,
    route_after_orchestrator,
    route_design_approval,
    should_rework,
    skip_node,
    suggest_design_changes_node,
    ui_assembly_node,
    ui_designer_node,
    ui_report_node,
    ui_review_node,
    ui_specification_agent_node,
    ux_planner_node,
)
from states.ui_manager_state import UIManagerState

# Composed as a direct subgraph node in graphs/startup_graph.py (never
# invoked manually via .ainvoke() the way nodes/execution_nodes.py wraps
# the six execution teams) — this is required for its interrupt()-based
# approval loops to actually propagate up to the top-level graph and
# resume correctly. Runs as the pipeline's last step, after cross-team
# Quality Review — see startup_graph.py.


def build_ui_manager_graph():
    builder = StateGraph(UIManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("skip", skip_node)
    builder.add_node("ux_planner", ux_planner_node)
    builder.add_node("ask_ui_specification", ask_ui_specification)
    builder.add_node("ui_specification", ui_specification_agent_node)
    builder.add_node("ui_designer", ui_designer_node)
    builder.add_node("ask_design_approval", ask_design_approval)
    builder.add_node("suggest_design_changes", suggest_design_changes_node)
    builder.add_node("ask_assets", ask_assets)
    builder.add_node("asset_manager", asset_manager_node)
    builder.add_node("ui_assembly", ui_assembly_node)
    builder.add_node("html_generator", html_generator_node)
    builder.add_node("responsive", responsive_node)
    builder.add_node("accessibility", accessibility_node)
    builder.add_node("ui_review", ui_review_node)
    builder.add_node("ui_report", ui_report_node)

    # One rework node per stage — each re-runs only that stage's own agent
    # and returns straight to ui_review, rather than re-entering the
    # forward chain. See should_rework / _REWORK_TARGETS in
    # nodes/ui_team_nodes.py.
    builder.add_node("rework_ux_planner", rework_ux_planner_node)
    builder.add_node("rework_ui_specification", rework_ui_specification_node)
    builder.add_node("rework_ui_designer", rework_ui_designer_node)
    builder.add_node("rework_asset_manager", rework_asset_manager_node)
    builder.add_node("rework_ui_assembly", rework_ui_assembly_node)
    builder.add_node("rework_html_generator", rework_html_generator_node)
    builder.add_node("rework_responsive", rework_responsive_node)
    builder.add_node("rework_accessibility", rework_accessibility_node)

    builder.add_edge(START, "orchestrator")

    # UI Manager may not have been selected by the Supervisor for this run
    # — skip straight to a None ui_plan rather than running the pipeline
    # anyway. See route_after_orchestrator.
    builder.add_conditional_edges(
        "orchestrator",
        route_after_orchestrator,
        {
            "ux_planner": "ux_planner",
            "skip": "skip",
        },
    )
    builder.add_edge("skip", END)

    # No wireframe step — the UX Plan's screens/flows go straight into the
    # UI Specification collection, then the Designer works directly off
    # the UX Plan (see ui_designer_node).
    builder.add_edge("ux_planner", "ask_ui_specification")

    builder.add_edge("ask_ui_specification", "ui_specification")
    builder.add_edge("ui_specification", "ui_designer")
    builder.add_edge("ui_designer", "ask_design_approval")

    # Approval loop: reject -> suggest changes -> revise design -> ask
    # again. Approve -> move straight to asset collection (no logo flow).
    builder.add_conditional_edges(
        "ask_design_approval",
        route_design_approval,
        {
            "suggest_design_changes": "suggest_design_changes",
            "ask_assets": "ask_assets",
        },
    )
    builder.add_edge("suggest_design_changes", "ui_designer")

    builder.add_edge("ask_assets", "asset_manager")
    builder.add_edge("asset_manager", "ui_assembly")
    # Real HTML generation happens right after Design/Assets/Assembly
    # converge, and before the Responsive/Accessibility reviews so those
    # agents can inspect the actual generated markup instead of prose
    # notes — see html_generator_node.
    builder.add_edge("ui_assembly", "html_generator")
    builder.add_edge("html_generator", "responsive")
    builder.add_edge("responsive", "accessibility")
    builder.add_edge("accessibility", "ui_review")

    # ui_review is the internal loop's only decision point — mirrors
    # product_review's role in product_manager_graph.py exactly.
    builder.add_conditional_edges(
        "ui_review",
        should_rework,
        {
            "rework_ux_planner": "rework_ux_planner",
            "rework_ui_specification": "rework_ui_specification",
            "rework_ui_designer": "rework_ui_designer",
            "rework_asset_manager": "rework_asset_manager",
            "rework_ui_assembly": "rework_ui_assembly",
            "rework_html_generator": "rework_html_generator",
            "rework_responsive": "rework_responsive",
            "rework_accessibility": "rework_accessibility",
            "ui_report": "ui_report",
        },
    )
    for rework_node in (
        "rework_ux_planner",
        "rework_ui_specification",
        "rework_ui_designer",
        "rework_asset_manager",
        "rework_ui_assembly",
        "rework_html_generator",
        "rework_responsive",
        "rework_accessibility",
    ):
        builder.add_edge(rework_node, "ui_review")

    builder.add_edge("ui_report", END)

    return builder.compile(checkpointer=memory)


ui_manager_graph = build_ui_manager_graph()
