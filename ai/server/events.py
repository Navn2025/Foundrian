# Maps every LangGraph node name that can actually appear in
# graphs.startup_graph.graph.astream(..., stream_mode="updates", subgraphs=True)
# to a friendly {label, group} pair for the dashboard.
#
# IMPORTANT — why this list is shorter than "every node in every graphs/*.py
# file": astream(subgraphs=True) only recurses into nodes that are composed
# as an actual subgraph object (builder.add_node("x", some_compiled_graph)).
# Six of the seven execution teams (business/product/engineering/finance/
# growth/investor manager) are instead invoked *imperatively* — each
# nodes/execution_nodes.py function calls e.g.
# business_manager_graph.ainvoke(..., config={"thread_id": f"business-manager-{uuid4()}"})
# from inside a single plain node function. That inner invocation has its
# own separate checkpointer thread and never surfaces through the parent
# stream — from astream's point of view, "business_manager" is one atomic
# node, not 12. The exact same is true of research_graph's "deep_research"
# node (wraps deep_research_graph.ainvoke() the same way). ui_manager is the
# one execution-team exception: graphs/execution_graph.py composes it as a
# real subgraph node specifically so its interrupt()-based approval loops
# propagate to the top-level graph (see that file's comment) — so its
# internal nodes DO stream individually.
#
# This is why server/runs.py also emits a per-LLM-call "cost" event (via
# agents/cost_tracker.py's run_cost_hook) — that's the only way to see
# what's happening *inside* the six atomic team nodes while they run.
#
# ui_manager is the one exception to the "six atomic execution teams" rule
# above: graphs/startup_graph.py composes it as a real subgraph node (a
# sibling of "execution"/"quality", running after both — not nested inside
# execution_graph.py anymore) specifically so its interrupt()-based
# approval loops propagate to the top-level graph — so its internal nodes
# stream individually.

GROUP_ORDER = [
    "Understanding Your Idea",
    "Naming",
    "Research",
    "Business Manager",
    "Product Manager",
    "Engineering Team",
    "Finance Team",
    "Growth Manager",
    "Investor Manager",
    "Quality Review",
    "UI Manager",
]

NODE_INFO: dict[str, dict[str, str]] = {
    # --- graphs/startup_graph.py ---
    "understand_requirements": {"label": "Understand your idea", "group": "Understanding Your Idea"},
    "ask_question": {"label": "Clarifying question", "group": "Understanding Your Idea"},
    "update_requirements": {"label": "Recording your answer", "group": "Understanding Your Idea"},
    "enhance_prompt": {"label": "Enhancing the brief", "group": "Understanding Your Idea"},
    "ask_startup_name": {"label": "Naming question", "group": "Naming"},
    "naming_agent": {"label": "Suggesting names", "group": "Naming"},
    "validate_name": {"label": "Checking name availability", "group": "Naming"},
    "ask_satisfaction": {"label": "Confirming the name", "group": "Naming"},
    "reject_and_retry": {"label": "Trying another name", "group": "Naming"},

    # --- graphs/research_graph.py (research_supervisor_node lives in
    # nodes/supervisor_nodes.py but is wired in here) ---
    "research_planner_node": {"label": "Planning research", "group": "Research"},
    "deep_research": {"label": "Deep research", "group": "Research"},
    "ask_open_question": {"label": "Open research question", "group": "Research"},
    "fold_open_question_answers": {"label": "Recording your answers", "group": "Research"},
    "research_supervisor_node": {"label": "Choosing which teams to run", "group": "Research"},

    # --- graphs/execution_graph.py — see module note: these six are atomic
    # from the stream's perspective, each one a whole team's pipeline ---
    "business_manager": {"label": "Business Manager team", "group": "Business Manager"},
    "product_manager": {"label": "Product Manager team", "group": "Product Manager"},
    "engineering_team": {"label": "Engineering team", "group": "Engineering Team"},
    "finance_team": {"label": "Finance team", "group": "Finance Team"},
    "growth_manager": {"label": "Growth Manager team", "group": "Growth Manager"},
    "investor_manager": {"label": "Investor Manager team", "group": "Investor Manager"},

    # --- graphs/ui_manager_graph.py — composed as a real subgraph, so every
    # one of its internal nodes streams individually. No wireframe or logo
    # steps anymore — the UX Plan feeds the Designer directly, and HTML
    # Generator produces the team's real renderable output. ---
    "orchestrator": {"label": "UI orchestrator", "group": "UI Manager"},
    "skip": {"label": "Skipping UI (not selected)", "group": "UI Manager"},
    "ux_planner": {"label": "Planning UX flows", "group": "UI Manager"},
    "ask_ui_specification": {"label": "UI spec question", "group": "UI Manager"},
    "ui_specification": {"label": "Writing UI specification", "group": "UI Manager"},
    "ui_designer": {"label": "Designing the UI", "group": "UI Manager"},
    "ask_design_approval": {"label": "Design review question", "group": "UI Manager"},
    "suggest_design_changes": {"label": "Revising the design", "group": "UI Manager"},
    "ask_assets": {"label": "Asset question", "group": "UI Manager"},
    "asset_manager": {"label": "Assembling assets", "group": "UI Manager"},
    "ui_assembly": {"label": "Assembling the UI", "group": "UI Manager"},
    "html_generator": {"label": "Generating HTML pages", "group": "UI Manager"},
    "responsive": {"label": "Responsive review", "group": "UI Manager"},
    "accessibility": {"label": "Accessibility review", "group": "UI Manager"},
    "ui_review": {"label": "UI review", "group": "UI Manager"},
    "ui_report": {"label": "Finalizing UI plan", "group": "UI Manager"},
    "rework_ux_planner": {"label": "Reworking UX flows", "group": "UI Manager"},
    "rework_ui_specification": {"label": "Reworking UI specification", "group": "UI Manager"},
    "rework_ui_designer": {"label": "Reworking UI design", "group": "UI Manager"},
    "rework_asset_manager": {"label": "Reworking assets", "group": "UI Manager"},
    "rework_ui_assembly": {"label": "Reworking UI assembly", "group": "UI Manager"},
    "rework_html_generator": {"label": "Reworking HTML pages", "group": "UI Manager"},
    "rework_responsive": {"label": "Reworking responsive review", "group": "UI Manager"},
    "rework_accessibility": {"label": "Reworking accessibility review", "group": "UI Manager"},

    # --- graphs/quality_manager_graph.py ---
    "consistency_checker": {"label": "Checking consistency across plans", "group": "Quality Review"},
    "grounding_validator": {"label": "Checking claims are grounded", "group": "Quality Review"},
    "output_validator": {"label": "Validating outputs", "group": "Quality Review"},
    "quality_decision": {"label": "Final quality decision", "group": "Quality Review"},
    "rework_business_manager": {"label": "Reworking Business plan", "group": "Quality Review"},
    "rework_product_manager": {"label": "Reworking Product plan", "group": "Quality Review"},
    "rework_engineering_team": {"label": "Reworking Engineering plan", "group": "Quality Review"},
    "rework_finance_team": {"label": "Reworking Finance plan", "group": "Quality Review"},
    "rework_growth_manager": {"label": "Reworking Growth plan", "group": "Quality Review"},
    "rework_investor_manager": {"label": "Reworking Investor plan", "group": "Quality Review"},
}


def describe_node(node_name: str) -> dict[str, str]:
    """Never raises on an unmapped name — a node added later without an
    entry here should still show up in the dashboard, just less prettily,
    rather than breaking the SSE stream."""

    return NODE_INFO.get(node_name) or {
        "label": node_name.replace("_", " ").capitalize(),
        "group": "Other",
    }
