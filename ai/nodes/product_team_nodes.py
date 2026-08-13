from agents.registry import (
    mvp_agent,
    prd_agent,
    prioritization_agent,
    product_competitor_analyst_agent,
    product_orchestrator_agent,
    product_report_agent,
    product_research_agent,
    product_review_agent,
    requirement_agent,
    roadmap_agent,
    user_story_agent,
    ux_analyst_agent,
)
from nodes.supervisor_nodes import format_discovery_report
from states.product_manager_state import ProductManagerState

# Hard stop so a Product Review that keeps rejecting can never loop
# forever — after this many targeted reworks, the router forces the
# pipeline to the report step with whatever the last reworked agent
# produced, same convention as engineering_team_nodes.py's MAX_REWORKS.
MAX_REWORKS = 2

# Maps ProductReview.failed_stage directly to the graph node that re-runs
# just that agent — see route_review below. Keeping this as the single
# source of truth means a new stage only needs to be added here and to
# graphs/product_manager_graph.py, nowhere else.
_REWORK_TARGETS = {
    "product_research": "rework_product_research",
    "requirement_agent": "rework_requirement_agent",
    "ux_analyst": "rework_ux_analyst",
    "competitor_analyst": "rework_competitor_analyst",
    "prd_agent": "rework_prd_agent",
    "user_story_agent": "rework_user_story_agent",
    "mvp_agent": "rework_mvp_agent",
    "roadmap_agent": "rework_roadmap_agent",
    "prioritization_agent": "rework_prioritization_agent",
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


def _build_input(
    state: ProductManagerState,
    upstream: dict | None = None,
    include_discovery_report: bool = True,
) -> str:
    parts = [f"Objective:\n{state['objective']}"]

    # Only included where the node's own prompt actually grounds in it
    # directly — everything downstream of Product Research already receives
    # what matters via the upstream artifacts that were themselves grounded
    # in it, so re-sending the full report to every node is pure
    # duplication, not additional information.
    if include_discovery_report:
        parts += ["", "Discovery Report:", format_discovery_report(state.get("discovery_report"))]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Product Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    # Present only when this node is being re-run for a targeted rework —
    # the router only ever dispatches here because the last Product Review's
    # failed_stage named this exact stage, so it's always this stage's own
    # feedback to address.
    review = state.get("review")
    if review is not None:
        parts += [
            "",
            "Prior Product Review (you are being re-run to address this — fix exactly what it flagged):",
            _json(review),
        ]

    return "\n".join(parts)


async def orchestrator_node(state: ProductManagerState) -> dict:
    prompt = f"""Objective:
{state['objective']}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}"""

    result = await product_orchestrator_agent.run(prompt)
    return {"brief": result.output, "rework_count": 0}


async def product_research_node(state: ProductManagerState) -> dict:
    result = await product_research_agent.run(_build_input(state))
    return {"research": result.output}


async def requirement_agent_node(state: ProductManagerState) -> dict:
    # Grounds purely in Product Research per its own prompt — the report's
    # constraints are already surfaced there.
    upstream = {"Product Research": state.get("research")}
    result = await requirement_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"requirement_analysis": result.output}


async def ux_analyst_node(state: ProductManagerState) -> dict:
    # Grounds purely in Product Research per its own prompt.
    upstream = {"Product Research": state.get("research")}
    result = await ux_analyst_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"ux_analysis": result.output}


async def competitor_analyst_node(state: ProductManagerState) -> dict:
    # Grounds purely in Product Research's competitive_signals per its own
    # prompt.
    upstream = {"Product Research": state.get("research")}
    result = await product_competitor_analyst_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"competitor_analysis": result.output}


async def prd_agent_node(state: ProductManagerState) -> dict:
    # Reconciles the three upstream analyses per its own prompt, not the
    # raw report directly.
    upstream = {
        "Requirement Analysis": state.get("requirement_analysis"),
        "UX Analysis": state.get("ux_analysis"),
        "Competitor Analysis": state.get("competitor_analysis"),
    }
    result = await prd_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"prd": result.output}


async def user_story_agent_node(state: ProductManagerState) -> dict:
    upstream = {"PRD": state.get("prd")}
    result = await user_story_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"user_stories": result.output}


async def mvp_agent_node(state: ProductManagerState) -> dict:
    upstream = {"PRD": state.get("prd")}
    result = await mvp_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"mvp_scope": result.output}


async def roadmap_agent_node(state: ProductManagerState) -> dict:
    upstream = {
        "User Stories": state.get("user_stories"),
        "MVP Scope": state.get("mvp_scope"),
    }
    result = await roadmap_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"roadmap": result.output}


async def prioritization_agent_node(state: ProductManagerState) -> dict:
    # Kept — PRIORITIZATION_AGENT_PROMPT explicitly grounds rationale in
    # "a Discovery Report opportunity or risk".
    upstream = {"Roadmap": state.get("roadmap")}
    result = await prioritization_agent.run(_build_input(state, upstream))
    return {"prioritization": result.output}


def _full_chain_upstream(state: ProductManagerState) -> dict:
    return {
        "Product Research": state.get("research"),
        "Requirement Analysis": state.get("requirement_analysis"),
        "UX Analysis": state.get("ux_analysis"),
        "Competitor Analysis": state.get("competitor_analysis"),
        "PRD": state.get("prd"),
        "User Stories": state.get("user_stories"),
        "MVP Scope": state.get("mvp_scope"),
        "Roadmap": state.get("roadmap"),
        "Prioritization": state.get("prioritization"),
    }


async def product_review_node(state: ProductManagerState) -> dict:
    result = await product_review_agent.run(_build_input(state, _full_chain_upstream(state)))
    return {"review": result.output}


def should_rework(state: ProductManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state.

    Unlike a generic "start over from the PRD" loop, this dispatches
    straight to whichever single agent the Review named as at fault — see
    _REWORK_TARGETS. That agent re-runs, then control returns directly to
    product_review (not through the rest of the chain), so a missing
    acceptance criterion doesn't force the PRD, MVP, and everything else to
    be redone too.
    """

    review = state.get("review")
    rework_count = state.get("rework_count", 0)

    if review is None or review.verdict != "REJECT" or rework_count >= MAX_REWORKS:
        return "product_report"

    return _REWORK_TARGETS.get(review.failed_stage, "product_report")


async def _rework(node_fn, state: ProductManagerState) -> dict:
    """Runs the target stage's own node function (so it acts on the Prior
    Product Review already present in state via _build_input) and bumps the
    counter that bounds the loop."""

    result = await node_fn(state)
    result["rework_count"] = state.get("rework_count", 0) + 1
    return result


async def rework_product_research_node(state: ProductManagerState) -> dict:
    return await _rework(product_research_node, state)


async def rework_requirement_agent_node(state: ProductManagerState) -> dict:
    return await _rework(requirement_agent_node, state)


async def rework_ux_analyst_node(state: ProductManagerState) -> dict:
    return await _rework(ux_analyst_node, state)


async def rework_competitor_analyst_node(state: ProductManagerState) -> dict:
    return await _rework(competitor_analyst_node, state)


async def rework_prd_agent_node(state: ProductManagerState) -> dict:
    return await _rework(prd_agent_node, state)


async def rework_user_story_agent_node(state: ProductManagerState) -> dict:
    return await _rework(user_story_agent_node, state)


async def rework_mvp_agent_node(state: ProductManagerState) -> dict:
    return await _rework(mvp_agent_node, state)


async def rework_roadmap_agent_node(state: ProductManagerState) -> dict:
    return await _rework(roadmap_agent_node, state)


async def rework_prioritization_agent_node(state: ProductManagerState) -> dict:
    return await _rework(prioritization_agent_node, state)


async def product_report_node(state: ProductManagerState) -> dict:
    # The Review is already appended automatically by _build_input when
    # present, so it isn't repeated here in upstream.
    result = await product_report_agent.run(_build_input(state, _full_chain_upstream(state)))
    return {"product_plan": result.output}
