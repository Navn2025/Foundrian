from agents.cost_tracker import track_cost
from graphs.business_manager_graph import business_manager_graph
from graphs.engineering_manager_graph import engineering_manager_graph
from graphs.finance_manager_graph import finance_manager_graph
from graphs.growth_manager_graph import growth_manager_graph
from graphs.investor_manager_graph import investor_manager_graph
from graphs.product_manager_graph import product_manager_graph
from models.execution_plan import AgentExecution, ExecutionPlan
from states.execution_state import ExecutionState

# Keyword match rather than exact string match — the Supervisor names teams
# in prose ("Business Manager", "the Business team", ...) and doesn't
# guarantee exact casing/wording.
_TEAM_KEYWORDS = {
    "business_manager": "business",
    "product_manager": "product",
    "engineering_team": "engineer",
    "finance_team": "finance",
    "growth_manager": "growth",
    "investor_manager": "investor",
    "ui_manager": "ui",
}


def find_selection(execution_plan: ExecutionPlan | None, node_name: str) -> AgentExecution | None:
    """Whether the Supervisor selected this team, and if so, the objective
    it assigned. Returns None when the team was skipped or no plan exists."""

    if execution_plan is None:
        return None

    keyword = _TEAM_KEYWORDS[node_name]
    for agent in execution_plan.selected_agents:
        if keyword in agent.agent_name.lower():
            return agent

    return None


async def _run_team_subgraph(team_graph, thread_id: str, initial_state: dict) -> dict:
    """Resumes thread_id's own checkpoint if this team already made partial
    progress under it (e.g. the outer graph crashed mid-team and got
    resumed) instead of discarding that progress and re-paying for the
    whole multi-agent pipeline from scratch. thread_id is derived from the
    top-level run's own run_id (state["run_id"], see states/startup_state.py),
    so it's stable across retries of the SAME run but distinct across
    different runs — unlike the fresh uuid4() this used to generate on
    every single call, which made ANY re-invocation of a team node (not
    just a genuine crash-resume) restart that team's entire subgraph from
    nothing, silently re-billing every agent already paid for. Confirmed
    live: a run that crashed mid-Growth-Manager and was resumed re-ran
    several of that team's agents up to 4 times before this fix — none of
    it visible in the per-team CostReport, which only reflects the last
    invocation's tracker."""

    cfg = {"configurable": {"thread_id": thread_id}}
    existing = await team_graph.aget_state(cfg)
    stream_input = None if existing.values else initial_state
    return await team_graph.ainvoke(stream_input, config=cfg)


async def business_manager_node(state: ExecutionState) -> dict:
    """Business Manager is its own 12-agent pipeline (orchestrator -> nine
    analysts -> review -> report), not a single LLM call — see
    graphs/business_manager_graph.py."""

    selection = find_selection(state.get("execution_plan"), "business_manager")
    if selection is None:
        return {"business_plan": None}

    initial_state = {
        "objective": selection.objective,
        "discovery_report": state.get("discovery_report"),
        "brief": None,
        "market_analysis": None,
        "company_analysis": None,
        "competitor_analysis": None,
        "customer_analysis": None,
        "financial_analysis": None,
        "swot": None,
        "business_model_analysis": None,
        "strategy_analysis": None,
        "risk_analysis": None,
        "review": None,
        "business_plan": None,
    }

    with track_cost("Business Manager") as tracker:
        result = await _run_team_subgraph(
            business_manager_graph, f"business-manager-{state['run_id']}", initial_state
        )

    return {"business_plan": result["business_plan"], "business_cost": tracker.to_report("Business Manager")}


async def product_manager_node(state: ExecutionState) -> dict:
    """Product Manager is its own 12-agent pipeline (orchestrator ->
    research -> requirement/UX/competitor -> PRD -> user stories/MVP ->
    roadmap -> prioritization -> review -> report, with a bounded rework
    loop back to the PRD Agent on a rejected review), not a single LLM
    call — see graphs/product_manager_graph.py."""

    selection = find_selection(state.get("execution_plan"), "product_manager")
    if selection is None:
        return {"product_plan": None}

    initial_state = {
        "objective": selection.objective,
        "discovery_report": state.get("discovery_report"),
        "brief": None,
        "research": None,
        "requirement_analysis": None,
        "ux_analysis": None,
        "competitor_analysis": None,
        "prd": None,
        "user_stories": None,
        "mvp_scope": None,
        "roadmap": None,
        "prioritization": None,
        "review": None,
        "rework_count": 0,
        "product_plan": None,
    }

    with track_cost("Product Manager") as tracker:
        result = await _run_team_subgraph(
            product_manager_graph, f"product-manager-{state['run_id']}", initial_state
        )

    return {"product_plan": result["product_plan"], "product_cost": tracker.to_report("Product Manager")}


async def engineering_team_node(state: ExecutionState) -> dict:
    """Engineering is its own 14-agent pipeline (orchestrator -> requirement
    analyzer -> architecture -> tech stack/database/system design ->
    api design -> security/performance -> testing -> devops ->
    observability -> review -> report, with a bounded rework loop that
    re-runs only the single agent the Review names as at fault), not a
    single LLM call — see graphs/engineering_manager_graph.py."""

    selection = find_selection(state.get("execution_plan"), "engineering_team")
    if selection is None:
        return {"engineering_plan": None}

    initial_state = {
        "objective": selection.objective,
        "discovery_report": state.get("discovery_report"),
        "product_plan": state.get("product_plan"),  # the Product Report
        "brief": None,
        "requirement_analysis": None,
        "architecture_design": None,
        "tech_stack": None,
        "database_design": None,
        "system_design": None,
        "api_design": None,
        "security_review": None,
        "performance_review": None,
        "test_strategy": None,
        "devops_plan": None,
        "observability_plan": None,
        "review": None,
        "rework_count": 0,
        "engineering_plan": None,
    }

    with track_cost("Engineering Team") as tracker:
        result = await _run_team_subgraph(
            engineering_manager_graph, f"engineering-manager-{state['run_id']}", initial_state
        )

    return {"engineering_plan": result["engineering_plan"], "engineering_cost": tracker.to_report("Engineering Team")}


async def finance_team_node(state: ExecutionState) -> dict:
    """Finance Team is its own multi-agent pipeline (orchestrator -> finance
    research -> cost/revenue/pricing -> financial model -> cash
    flow/funding/profitability -> risk -> review -> report), not a single
    LLM call — see graphs/finance_manager_graph.py."""

    selection = find_selection(state.get("execution_plan"), "finance_team")
    if selection is None:
        return {"finance_plan": None}

    initial_state = {
        "objective": selection.objective,
        "discovery_report": state.get("discovery_report"),
        "business_plan": state.get("business_plan"),
        "engineering_plan": state.get("engineering_plan"),
        "brief": None,
        "research_brief": None,
        "cost_analysis": None,
        "revenue_analysis": None,
        "pricing_analysis": None,
        "financial_model": None,
        "cash_flow_analysis": None,
        "funding_analysis": None,
        "profitability_analysis": None,
        "risk_analysis": None,
        "review": None,
        "rework_count": 0,
        "finance_plan": None,
    }

    with track_cost("Finance Team") as tracker:
        result = await _run_team_subgraph(
            finance_manager_graph, f"finance-manager-{state['run_id']}", initial_state
        )

    return {"finance_plan": result["finance_plan"], "finance_cost": tracker.to_report("Finance Team")}


async def growth_manager_node(state: ExecutionState) -> dict:
    """Growth Manager is its own multi-agent pipeline (orchestrator ->
    growth research -> branding/marketing/seo -> content -> paid
    acquisition/social media/email-crm -> launch strategy -> growth
    analytics -> experimentation -> review -> report, with a bounded
    rework loop that re-runs only the single agent the Review names as at
    fault), not a single LLM call — see graphs/growth_manager_graph.py.
    Runs last, after Business/Product/Engineering/Finance, since it
    consumes all four of their reports directly."""

    selection = find_selection(state.get("execution_plan"), "growth_manager")
    if selection is None:
        return {"growth_plan": None}

    initial_state = {
        "objective": selection.objective,
        "discovery_report": state.get("discovery_report"),
        "business_plan": state.get("business_plan"),
        "product_plan": state.get("product_plan"),
        "engineering_plan": state.get("engineering_plan"),
        "finance_plan": state.get("finance_plan"),
        "brief": None,
        "research": None,
        "branding": None,
        "marketing": None,
        "seo": None,
        "content": None,
        "paid_acquisition": None,
        "social_media": None,
        "email_crm": None,
        "launch_strategy": None,
        "growth_analytics": None,
        "experimentation": None,
        "review": None,
        "rework_count": 0,
        "growth_plan": None,
    }

    with track_cost("Growth Manager") as tracker:
        result = await _run_team_subgraph(
            growth_manager_graph, f"growth-manager-{state['run_id']}", initial_state
        )

    return {"growth_plan": result["growth_plan"], "growth_cost": tracker.to_report("Growth Manager")}


async def investor_manager_node(state: ExecutionState) -> dict:
    """Investor Manager is its own multi-agent pipeline (orchestrator ->
    investor research -> investor target/funding strategy/valuation ->
    executive summary -> pitch deck/funding story -> investor Q&A -> due
    diligence -> cap table/term sheet -> review -> report, with a bounded
    rework loop that re-runs only the single agent the Review names as at
    fault), not a single LLM call — see graphs/investor_manager_graph.py.
    Runs last of all six teams, since it consumes all five other teams'
    reports directly."""

    selection = find_selection(state.get("execution_plan"), "investor_manager")
    if selection is None:
        return {"investor_plan": None}

    initial_state = {
        "objective": selection.objective,
        "discovery_report": state.get("discovery_report"),
        "business_plan": state.get("business_plan"),
        "product_plan": state.get("product_plan"),
        "engineering_plan": state.get("engineering_plan"),
        "finance_plan": state.get("finance_plan"),
        "growth_plan": state.get("growth_plan"),
        "brief": None,
        "research": None,
        "investor_target": None,
        "funding_strategy": None,
        "valuation": None,
        "executive_summary": None,
        "pitch_deck": None,
        "funding_story": None,
        "investor_qa": None,
        "due_diligence": None,
        "cap_table": None,
        "term_sheet": None,
        "review": None,
        "rework_count": 0,
        "investor_plan": None,
    }

    with track_cost("Investor Manager") as tracker:
        result = await _run_team_subgraph(
            investor_manager_graph, f"investor-manager-{state['run_id']}", initial_state
        )

    return {"investor_plan": result["investor_plan"], "investor_cost": tracker.to_report("Investor Manager")}
