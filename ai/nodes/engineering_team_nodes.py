from agents.registry import (
    api_design_agent,
    architecture_agent,
    database_agent,
    devops_agent,
    engineering_orchestrator_agent,
    engineering_report_agent,
    engineering_review_agent,
    observability_agent,
    performance_agent,
    requirement_analyzer_agent,
    security_agent,
    system_design_agent,
    tech_stack_agent,
    testing_agent,
)
from models.product_plan import ProductPlan
from nodes.supervisor_nodes import format_discovery_report
from states.engineering_manager_state import EngineeringManagerState

# Hard stop so an Engineering Review that keeps failing can never loop
# forever — after this many targeted reworks, the router forces the
# pipeline to the report step with whatever the last reworked agent
# produced, same convention as deep_research_nodes.py's MAX_ITERATIONS.
MAX_REWORKS = 2

# Maps EngineeringReview.failed_stage directly to the graph node that
# re-runs just that agent — see route_review below. Keeping this as the
# single source of truth means a new stage only needs to be added here and
# to graphs/engineering_manager_graph.py, nowhere else.
_REWORK_TARGETS = {
    "requirement_analyzer": "rework_requirement_analyzer",
    "architecture": "rework_architecture",
    "tech_stack": "rework_tech_stack",
    "database": "rework_database",
    "system_design": "rework_system_design",
    "api_design": "rework_api_design",
    "security": "rework_security",
    "performance": "rework_performance",
    "testing": "rework_testing",
    "devops": "rework_devops",
    "observability": "rework_observability",
}


def _json(model) -> str:
    # Not every upstream value is a Pydantic model — e.g. finance_team_nodes
    # .finance_research_node deliberately passes plain strings (a single
    # field pulled off another team's plan). Crashed live on the assumption
    # every value had .model_dump_json(); str(model) is the same output
    # exclude_defaults=True would have produced for the plain-string case.
    if model is None:
        return "Not available."
    if hasattr(model, "model_dump_json"):
        return model.model_dump_json(exclude_defaults=True)
    return str(model)


def _format_product_report(product_plan: ProductPlan | None) -> str:
    """The Product Manager's completed ProductPlan — what the diagram calls
    the "Product Report", the Engineering Manager's primary input alongside
    the Discovery Report."""

    if product_plan is None:
        return "Not available — Product Manager did not run or was skipped."

    requirements = "\n".join(f"- {r}" for r in product_plan.product_requirements) or "None listed."
    mvp_scope = "\n".join(f"- {item}" for item in product_plan.mvp_scope) or "None listed."

    return f"""Product Requirements:
{requirements}

MVP Scope (Engineering builds against this):
{mvp_scope}

Product Summary:
{product_plan.summary}"""


def _build_input(
    state: EngineeringManagerState,
    upstream: dict | None = None,
    include_sources: bool = True,
) -> str:
    parts = [f"Objective:\n{state['objective']}"]

    # Only included where the node's own prompt actually grounds in these
    # raw sources directly — most mid-chain stages ground entirely in their
    # immediate upstream artifact (Requirement Analysis, Architecture
    # Design, ...), which was itself already grounded in these when it was
    # produced, so re-sending both full sources to every node is pure
    # duplication, not additional information.
    if include_sources:
        parts += [
            "",
            "Discovery Report:",
            format_discovery_report(state.get("discovery_report")),
            "",
            "Product Report:",
            _format_product_report(state.get("product_plan")),
        ]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Engineering Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    # Present only when this node is being re-run for a targeted rework —
    # the router only ever dispatches here because the last Engineering
    # Review's failed_stage named this exact stage, so it's always this
    # stage's own feedback to address.
    review = state.get("review")
    if review is not None:
        parts += [
            "",
            "Prior Engineering Review (you are being re-run to address this — fix exactly what it flagged):",
            _json(review),
        ]

    return "\n".join(parts)


async def orchestrator_node(state: EngineeringManagerState) -> dict:
    prompt = f"""Objective:
{state['objective']}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}

Product Report:
{_format_product_report(state.get('product_plan'))}"""

    result = await engineering_orchestrator_agent.run(prompt)
    return {"brief": result.output, "rework_count": 0}


async def requirement_analyzer_node(state: EngineeringManagerState) -> dict:
    result = await requirement_analyzer_agent.run(_build_input(state))
    return {"requirement_analysis": result.output}


async def architecture_node(state: EngineeringManagerState) -> dict:
    # Grounds purely in the Requirement Analysis per its own prompt, which
    # was itself already grounded in both raw sources.
    upstream = {"Requirement Analysis": state.get("requirement_analysis")}
    result = await architecture_agent.run(_build_input(state, upstream, include_sources=False))
    return {"architecture_design": result.output}


async def tech_stack_node(state: EngineeringManagerState) -> dict:
    upstream = {"Architecture Design": state.get("architecture_design")}
    result = await tech_stack_agent.run(_build_input(state, upstream, include_sources=False))
    return {"tech_stack": result.output}


async def database_node(state: EngineeringManagerState) -> dict:
    upstream = {"Architecture Design": state.get("architecture_design")}
    result = await database_agent.run(_build_input(state, upstream, include_sources=False))
    return {"database_design": result.output}


async def system_design_node(state: EngineeringManagerState) -> dict:
    upstream = {"Architecture Design": state.get("architecture_design")}
    result = await system_design_agent.run(_build_input(state, upstream, include_sources=False))
    return {"system_design": result.output}


async def api_design_node(state: EngineeringManagerState) -> dict:
    # Kept — "every functional requirement must be reachable" currently
    # checks against the Product Report's product_requirements, its only
    # available source for that (Requirement Analysis isn't threaded
    # through to this node).
    upstream = {
        "Tech Stack": state.get("tech_stack"),
        "Database Design": state.get("database_design"),
        "System Design Notes": state.get("system_design"),
    }
    result = await api_design_agent.run(_build_input(state, upstream))
    return {"api_design": result.output}


async def security_node(state: EngineeringManagerState) -> dict:
    # Kept — SECURITY_AGENT_PROMPT explicitly names the Discovery Report as
    # a source for compliance_requirements.
    upstream = {"API Design": state.get("api_design")}
    result = await security_agent.run(_build_input(state, upstream))
    return {"security_review": result.output}


async def performance_node(state: EngineeringManagerState) -> dict:
    upstream = {"API Design": state.get("api_design")}
    result = await performance_agent.run(_build_input(state, upstream, include_sources=False))
    return {"performance_review": result.output}


async def testing_node(state: EngineeringManagerState) -> dict:
    upstream = {
        "Security Review": state.get("security_review"),
        "Performance Review": state.get("performance_review"),
    }
    result = await testing_agent.run(_build_input(state, upstream, include_sources=False))
    return {"test_strategy": result.output}


async def devops_node(state: EngineeringManagerState) -> dict:
    upstream = {"Test Strategy": state.get("test_strategy")}
    result = await devops_agent.run(_build_input(state, upstream, include_sources=False))
    return {"devops_plan": result.output}


async def observability_node(state: EngineeringManagerState) -> dict:
    upstream = {"DevOps Plan": state.get("devops_plan")}
    result = await observability_agent.run(_build_input(state, upstream, include_sources=False))
    return {"observability_plan": result.output}


def _full_chain_upstream(state: EngineeringManagerState) -> dict:
    return {
        "Requirement Analysis": state.get("requirement_analysis"),
        "Architecture Design": state.get("architecture_design"),
        "Tech Stack": state.get("tech_stack"),
        "Database Design": state.get("database_design"),
        "System Design Notes": state.get("system_design"),
        "API Design": state.get("api_design"),
        "Security Review": state.get("security_review"),
        "Performance Review": state.get("performance_review"),
        "Test Strategy": state.get("test_strategy"),
        "DevOps Plan": state.get("devops_plan"),
        "Observability Plan": state.get("observability_plan"),
    }


async def engineering_review_node(state: EngineeringManagerState) -> dict:
    result = await engineering_review_agent.run(_build_input(state, _full_chain_upstream(state)))
    return {"review": result.output}


def should_rework(state: EngineeringManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state.

    Unlike a generic "start over from Architecture" loop, this dispatches
    straight to whichever single agent the Review named as at fault — see
    _REWORK_TARGETS. That agent re-runs, then control returns directly to
    engineering_review (not through the rest of the chain), so a bad
    database index doesn't force Architecture, Tech Stack, and everything
    else to be redone too.
    """

    review = state.get("review")
    rework_count = state.get("rework_count", 0)

    if review is None or review.verdict != "FAIL" or rework_count >= MAX_REWORKS:
        return "engineering_report"

    return _REWORK_TARGETS.get(review.failed_stage, "engineering_report")


async def _rework(node_fn, state: EngineeringManagerState) -> dict:
    """Runs the target stage's own node function (so it acts on the Prior
    Engineering Review already present in state via _build_input) and bumps
    the counter that bounds the loop."""

    result = await node_fn(state)
    result["rework_count"] = state.get("rework_count", 0) + 1
    return result


async def rework_requirement_analyzer_node(state: EngineeringManagerState) -> dict:
    return await _rework(requirement_analyzer_node, state)


async def rework_architecture_node(state: EngineeringManagerState) -> dict:
    return await _rework(architecture_node, state)


async def rework_tech_stack_node(state: EngineeringManagerState) -> dict:
    return await _rework(tech_stack_node, state)


async def rework_database_node(state: EngineeringManagerState) -> dict:
    return await _rework(database_node, state)


async def rework_system_design_node(state: EngineeringManagerState) -> dict:
    return await _rework(system_design_node, state)


async def rework_api_design_node(state: EngineeringManagerState) -> dict:
    return await _rework(api_design_node, state)


async def rework_security_node(state: EngineeringManagerState) -> dict:
    return await _rework(security_node, state)


async def rework_performance_node(state: EngineeringManagerState) -> dict:
    return await _rework(performance_node, state)


async def rework_testing_node(state: EngineeringManagerState) -> dict:
    return await _rework(testing_node, state)


async def rework_devops_node(state: EngineeringManagerState) -> dict:
    return await _rework(devops_node, state)


async def rework_observability_node(state: EngineeringManagerState) -> dict:
    return await _rework(observability_node, state)


async def engineering_report_node(state: EngineeringManagerState) -> dict:
    # The Review is already appended automatically by _build_input when
    # present, so it isn't repeated here in upstream.
    result = await engineering_report_agent.run(_build_input(state, _full_chain_upstream(state)))
    return {"engineering_plan": result.output}
