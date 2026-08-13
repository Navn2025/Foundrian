from agents.registry import (
    branding_agent,
    content_agent,
    email_crm_agent,
    experimentation_agent,
    growth_analytics_agent,
    growth_orchestrator_agent,
    growth_report_agent,
    growth_research_agent,
    growth_review_agent,
    launch_strategy_agent,
    marketing_agent,
    paid_acquisition_agent,
    seo_agent,
    social_media_agent,
)
from models.business_plan import BusinessPlan
from models.engineering_plan import EngineeringPlan
from models.finance_plan import FinancePlan
from models.product_plan import ProductPlan
from nodes.supervisor_nodes import format_discovery_report
from states.growth_manager_state import GrowthManagerState

# Hard stop so a Growth Review that keeps failing can never loop forever —
# after this many targeted reworks, the router forces the pipeline to the
# report step with whatever the last reworked agent produced, same
# convention as engineering_team_nodes.py's MAX_REWORKS.
MAX_REWORKS = 2

# Maps GrowthReview.failed_stage directly to the graph node that re-runs
# just that agent — see should_rework below.
_REWORK_TARGETS = {
    "growth_research": "rework_growth_research",
    "branding": "rework_branding",
    "marketing": "rework_marketing",
    "seo": "rework_seo",
    "content": "rework_content",
    "paid_acquisition": "rework_paid_acquisition",
    "social_media": "rework_social_media",
    "email_crm": "rework_email_crm",
    "launch_strategy": "rework_launch_strategy",
    "growth_analytics": "rework_growth_analytics",
    "experimentation": "rework_experimentation",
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


def _format_growth_context(
    business_plan: BusinessPlan | None,
    product_plan: ProductPlan | None,
    finance_plan: FinancePlan | None,
    engineering_plan: EngineeringPlan | None,
) -> str:
    """The four upstream team reports — the Growth Manager's primary input
    alongside the Discovery Report. Only consumed by the Orchestrator and
    Growth Research; everything downstream grounds in Growth Research
    instead."""

    parts = []

    if business_plan is not None:
        parts.append(f"""Business Report:
Positioning: {business_plan.market_positioning}
Business Model: {business_plan.business_model}
Go-To-Market: {business_plan.go_to_market_strategy}
Summary: {business_plan.summary}""")
    else:
        parts.append("Business Report: Not available — Business Manager did not run or was skipped.")

    if product_plan is not None:
        mvp = "\n".join(f"- {item}" for item in product_plan.mvp_scope) or "None listed."
        parts.append(f"""Product Report:
MVP Scope:
{mvp}
Summary: {product_plan.summary}""")
    else:
        parts.append("Product Report: Not available — Product Manager did not run or was skipped.")

    if finance_plan is not None:
        parts.append(f"""Finance Report:
Pricing Strategy: {finance_plan.pricing_strategy}
Revenue Model: {finance_plan.revenue_model}
Summary: {finance_plan.summary}""")
    else:
        parts.append("Finance Report: Not available — Finance Team did not run or was skipped.")

    if engineering_plan is not None:
        tech_stack = ", ".join(engineering_plan.tech_stack) or "Not specified."
        parts.append(f"""Engineering Summary:
Tech Stack: {tech_stack}
Summary: {engineering_plan.summary}""")
    else:
        parts.append("Engineering Report: Not available — Engineering Team did not run or was skipped.")

    return "\n\n".join(parts)


def _build_input(
    state: GrowthManagerState,
    upstream: dict | None = None,
    include_sources: bool = True,
) -> str:
    parts = [f"Objective:\n{state['objective']}"]

    # Only included for the Orchestrator and Growth Research — everything
    # downstream grounds in Growth Research's consolidated signals, which
    # were themselves already grounded in these sources, so re-sending all
    # four reports plus the Discovery Report to every node would be pure
    # duplication.
    if include_sources:
        parts += [
            "",
            "Discovery Report:",
            format_discovery_report(state.get("discovery_report")),
            "",
            _format_growth_context(
                state.get("business_plan"),
                state.get("product_plan"),
                state.get("finance_plan"),
                state.get("engineering_plan"),
            ),
        ]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Growth Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    # Present only when this node is being re-run for a targeted rework —
    # the router only ever dispatches here because the last Growth
    # Review's failed_stage named this exact stage.
    review = state.get("review")
    if review is not None:
        parts += [
            "",
            "Prior Growth Review (you are being re-run to address this — fix exactly what it flagged):",
            _json(review),
        ]

    return "\n".join(parts)


async def orchestrator_node(state: GrowthManagerState) -> dict:
    prompt = f"""Objective:
{state['objective']}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}

{_format_growth_context(
    state.get('business_plan'),
    state.get('product_plan'),
    state.get('finance_plan'),
    state.get('engineering_plan'),
)}"""

    result = await growth_orchestrator_agent.run(prompt)
    return {"brief": result.output, "rework_count": 0}


async def growth_research_node(state: GrowthManagerState) -> dict:
    result = await growth_research_agent.run(_build_input(state))
    return {"research": result.output}


async def branding_node(state: GrowthManagerState) -> dict:
    upstream = {"Growth Research": state.get("research")}
    result = await branding_agent.run(_build_input(state, upstream, include_sources=False))
    return {"branding": result.output}


async def marketing_node(state: GrowthManagerState) -> dict:
    upstream = {"Growth Research": state.get("research")}
    result = await marketing_agent.run(_build_input(state, upstream, include_sources=False))
    return {"marketing": result.output}


async def seo_node(state: GrowthManagerState) -> dict:
    upstream = {"Growth Research": state.get("research")}
    result = await seo_agent.run(_build_input(state, upstream, include_sources=False))
    return {"seo": result.output}


async def content_node(state: GrowthManagerState) -> dict:
    upstream = {
        "Branding Analysis": state.get("branding"),
        "Marketing Analysis": state.get("marketing"),
        "SEO Analysis": state.get("seo"),
    }
    result = await content_agent.run(_build_input(state, upstream, include_sources=False))
    return {"content": result.output}


async def paid_acquisition_node(state: GrowthManagerState) -> dict:
    upstream = {"Content Analysis": state.get("content")}
    result = await paid_acquisition_agent.run(_build_input(state, upstream, include_sources=False))
    return {"paid_acquisition": result.output}


async def social_media_node(state: GrowthManagerState) -> dict:
    upstream = {"Content Analysis": state.get("content")}
    result = await social_media_agent.run(_build_input(state, upstream, include_sources=False))
    return {"social_media": result.output}


async def email_crm_node(state: GrowthManagerState) -> dict:
    upstream = {"Content Analysis": state.get("content")}
    result = await email_crm_agent.run(_build_input(state, upstream, include_sources=False))
    return {"email_crm": result.output}


async def launch_strategy_node(state: GrowthManagerState) -> dict:
    upstream = {
        "Paid Acquisition Analysis": state.get("paid_acquisition"),
        "Social Media Analysis": state.get("social_media"),
        "Email/CRM Analysis": state.get("email_crm"),
    }
    result = await launch_strategy_agent.run(_build_input(state, upstream, include_sources=False))
    return {"launch_strategy": result.output}


async def growth_analytics_node(state: GrowthManagerState) -> dict:
    upstream = {"Launch Strategy": state.get("launch_strategy")}
    result = await growth_analytics_agent.run(_build_input(state, upstream, include_sources=False))
    return {"growth_analytics": result.output}


async def experimentation_node(state: GrowthManagerState) -> dict:
    upstream = {"Growth Analytics": state.get("growth_analytics")}
    result = await experimentation_agent.run(_build_input(state, upstream, include_sources=False))
    return {"experimentation": result.output}


def _full_chain_upstream(state: GrowthManagerState) -> dict:
    return {
        "Growth Research": state.get("research"),
        "Branding Analysis": state.get("branding"),
        "Marketing Analysis": state.get("marketing"),
        "SEO Analysis": state.get("seo"),
        "Content Analysis": state.get("content"),
        "Paid Acquisition Analysis": state.get("paid_acquisition"),
        "Social Media Analysis": state.get("social_media"),
        "Email/CRM Analysis": state.get("email_crm"),
        "Launch Strategy": state.get("launch_strategy"),
        "Growth Analytics": state.get("growth_analytics"),
        "Experimentation": state.get("experimentation"),
    }


async def growth_review_node(state: GrowthManagerState) -> dict:
    result = await growth_review_agent.run(_build_input(state, _full_chain_upstream(state), include_sources=False))
    return {"review": result.output}


def should_rework(state: GrowthManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state.

    Dispatches straight to whichever single agent the Review named as at
    fault — see _REWORK_TARGETS. That agent re-runs, then control returns
    directly to growth_review (not through the rest of the chain), so a
    weak Experimentation output doesn't force the whole team to redo their
    work.
    """

    review = state.get("review")
    rework_count = state.get("rework_count", 0)

    if review is None or review.verdict != "FAIL" or rework_count >= MAX_REWORKS:
        return "growth_report"

    return _REWORK_TARGETS.get(review.failed_stage, "growth_report")


async def _rework(node_fn, state: GrowthManagerState) -> dict:
    """Runs the target stage's own node function (so it acts on the Prior
    Growth Review already present in state via _build_input) and bumps the
    counter that bounds the loop."""

    result = await node_fn(state)
    result["rework_count"] = state.get("rework_count", 0) + 1
    return result


async def rework_growth_research_node(state: GrowthManagerState) -> dict:
    return await _rework(growth_research_node, state)


async def rework_branding_node(state: GrowthManagerState) -> dict:
    return await _rework(branding_node, state)


async def rework_marketing_node(state: GrowthManagerState) -> dict:
    return await _rework(marketing_node, state)


async def rework_seo_node(state: GrowthManagerState) -> dict:
    return await _rework(seo_node, state)


async def rework_content_node(state: GrowthManagerState) -> dict:
    return await _rework(content_node, state)


async def rework_paid_acquisition_node(state: GrowthManagerState) -> dict:
    return await _rework(paid_acquisition_node, state)


async def rework_social_media_node(state: GrowthManagerState) -> dict:
    return await _rework(social_media_node, state)


async def rework_email_crm_node(state: GrowthManagerState) -> dict:
    return await _rework(email_crm_node, state)


async def rework_launch_strategy_node(state: GrowthManagerState) -> dict:
    return await _rework(launch_strategy_node, state)


async def rework_growth_analytics_node(state: GrowthManagerState) -> dict:
    return await _rework(growth_analytics_node, state)


async def rework_experimentation_node(state: GrowthManagerState) -> dict:
    return await _rework(experimentation_node, state)


async def growth_report_node(state: GrowthManagerState) -> dict:
    result = await growth_report_agent.run(_build_input(state, _full_chain_upstream(state), include_sources=False))
    return {"growth_plan": result.output}
