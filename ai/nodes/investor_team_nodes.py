from agents.registry import (
    cap_table_agent,
    due_diligence_agent,
    executive_summary_agent,
    funding_story_agent,
    funding_strategy_agent,
    investor_orchestrator_agent,
    investor_qa_agent,
    investor_report_agent,
    investor_research_agent,
    investor_review_agent,
    investor_target_agent,
    pitch_deck_agent,
    term_sheet_agent,
    valuation_agent,
)
from models.business_plan import BusinessPlan
from models.engineering_plan import EngineeringPlan
from models.finance_plan import FinancePlan
from models.growth_plan import GrowthPlan
from models.product_plan import ProductPlan
from nodes.supervisor_nodes import format_discovery_report
from states.investor_manager_state import InvestorManagerState

# Hard stop so an Investor Review that keeps failing can never loop
# forever — after this many targeted reworks, the router forces the
# pipeline to the report step with whatever the last reworked agent
# produced, same convention as growth_team_nodes.py's MAX_REWORKS.
MAX_REWORKS = 2

# Maps InvestorReview.failed_stage directly to the graph node that re-runs
# just that agent — see should_rework below.
_REWORK_TARGETS = {
    "investor_research": "rework_investor_research",
    "investor_target": "rework_investor_target",
    "funding_strategy": "rework_funding_strategy",
    "valuation": "rework_valuation",
    "executive_summary": "rework_executive_summary",
    "pitch_deck": "rework_pitch_deck",
    "funding_story": "rework_funding_story",
    "investor_qa": "rework_investor_qa",
    "due_diligence": "rework_due_diligence",
    "cap_table": "rework_cap_table",
    "term_sheet": "rework_term_sheet",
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


def _format_investor_context(
    business_plan: BusinessPlan | None,
    product_plan: ProductPlan | None,
    engineering_plan: EngineeringPlan | None,
    finance_plan: FinancePlan | None,
    growth_plan: GrowthPlan | None,
) -> str:
    """The five upstream team reports — the Investor Manager's primary
    input alongside the Discovery Report. Only consumed by the Orchestrator
    and Investor Research; everything downstream grounds in Investor
    Research instead."""

    parts = []

    if business_plan is not None:
        parts.append(f"""Business Report:
Positioning: {business_plan.market_positioning}
Business Model: {business_plan.business_model}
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

    if engineering_plan is not None:
        tech_stack = ", ".join(engineering_plan.tech_stack) or "Not specified."
        parts.append(f"""Engineering Report:
Tech Stack: {tech_stack}
Summary: {engineering_plan.summary}""")
    else:
        parts.append("Engineering Report: Not available — Engineering Team did not run or was skipped.")

    if finance_plan is not None:
        parts.append(f"""Finance Report:
Revenue Model: {finance_plan.revenue_model}
Financial Projections: {finance_plan.financial_projections}
Summary: {finance_plan.summary}""")
    else:
        parts.append("Finance Report: Not available — Finance Team did not run or was skipped.")

    if growth_plan is not None:
        parts.append(f"""Growth Report:
Target Audience: {growth_plan.target_audience}
Growth Strategy: {growth_plan.growth_strategy}
Summary: {growth_plan.summary}""")
    else:
        parts.append("Growth Report: Not available — Growth Manager did not run or was skipped.")

    return "\n\n".join(parts)


def _build_input(
    state: InvestorManagerState,
    upstream: dict | None = None,
    include_sources: bool = True,
) -> str:
    parts = [f"Objective:\n{state['objective']}"]

    # Only included for the Orchestrator and Investor Research — everything
    # downstream grounds in Investor Research's consolidated signals, which
    # were themselves already grounded in these sources.
    if include_sources:
        parts += [
            "",
            "Discovery Report:",
            format_discovery_report(state.get("discovery_report")),
            "",
            _format_investor_context(
                state.get("business_plan"),
                state.get("product_plan"),
                state.get("engineering_plan"),
                state.get("finance_plan"),
                state.get("growth_plan"),
            ),
        ]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Investor Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    # Present only when this node is being re-run for a targeted rework —
    # the router only ever dispatches here because the last Investor
    # Review's failed_stage named this exact stage.
    review = state.get("review")
    if review is not None:
        parts += [
            "",
            "Prior Investor Review (you are being re-run to address this — fix exactly what it flagged):",
            _json(review),
        ]

    return "\n".join(parts)


async def orchestrator_node(state: InvestorManagerState) -> dict:
    prompt = f"""Objective:
{state['objective']}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}

{_format_investor_context(
    state.get('business_plan'),
    state.get('product_plan'),
    state.get('engineering_plan'),
    state.get('finance_plan'),
    state.get('growth_plan'),
)}"""

    result = await investor_orchestrator_agent.run(prompt)
    return {"brief": result.output, "rework_count": 0}


async def investor_research_node(state: InvestorManagerState) -> dict:
    result = await investor_research_agent.run(_build_input(state))
    return {"research": result.output}


async def investor_target_node(state: InvestorManagerState) -> dict:
    upstream = {"Investor Research": state.get("research")}
    result = await investor_target_agent.run(_build_input(state, upstream, include_sources=False))
    return {"investor_target": result.output}


async def funding_strategy_node(state: InvestorManagerState) -> dict:
    upstream = {"Investor Research": state.get("research")}
    result = await funding_strategy_agent.run(_build_input(state, upstream, include_sources=False))
    return {"funding_strategy": result.output}


async def valuation_node(state: InvestorManagerState) -> dict:
    upstream = {"Investor Research": state.get("research")}
    result = await valuation_agent.run(_build_input(state, upstream, include_sources=False))
    return {"valuation": result.output}


async def executive_summary_node(state: InvestorManagerState) -> dict:
    upstream = {
        "Investor Target Analysis": state.get("investor_target"),
        "Funding Strategy Analysis": state.get("funding_strategy"),
        "Valuation Analysis": state.get("valuation"),
    }
    result = await executive_summary_agent.run(_build_input(state, upstream, include_sources=False))
    return {"executive_summary": result.output}


async def pitch_deck_node(state: InvestorManagerState) -> dict:
    upstream = {"Executive Summary": state.get("executive_summary")}
    result = await pitch_deck_agent.run(_build_input(state, upstream, include_sources=False))
    return {"pitch_deck": result.output}


async def funding_story_node(state: InvestorManagerState) -> dict:
    upstream = {"Executive Summary": state.get("executive_summary")}
    result = await funding_story_agent.run(_build_input(state, upstream, include_sources=False))
    return {"funding_story": result.output}


async def investor_qa_node(state: InvestorManagerState) -> dict:
    upstream = {
        "Pitch Deck": state.get("pitch_deck"),
        "Funding Story": state.get("funding_story"),
    }
    result = await investor_qa_agent.run(_build_input(state, upstream, include_sources=False))
    return {"investor_qa": result.output}


async def due_diligence_node(state: InvestorManagerState) -> dict:
    upstream = {"Investor Q&A": state.get("investor_qa")}
    result = await due_diligence_agent.run(_build_input(state, upstream, include_sources=False))
    return {"due_diligence": result.output}


async def cap_table_node(state: InvestorManagerState) -> dict:
    upstream = {
        "Funding Strategy": state.get("funding_strategy"),
        "Valuation Analysis": state.get("valuation"),
    }
    result = await cap_table_agent.run(_build_input(state, upstream, include_sources=False))
    return {"cap_table": result.output}


async def term_sheet_node(state: InvestorManagerState) -> dict:
    upstream = {
        "Funding Strategy": state.get("funding_strategy"),
        "Valuation Analysis": state.get("valuation"),
    }
    result = await term_sheet_agent.run(_build_input(state, upstream, include_sources=False))
    return {"term_sheet": result.output}


def _full_chain_upstream(state: InvestorManagerState) -> dict:
    return {
        "Investor Research": state.get("research"),
        "Investor Target Analysis": state.get("investor_target"),
        "Funding Strategy": state.get("funding_strategy"),
        "Valuation Analysis": state.get("valuation"),
        "Executive Summary": state.get("executive_summary"),
        "Pitch Deck": state.get("pitch_deck"),
        "Funding Story": state.get("funding_story"),
        "Investor Q&A": state.get("investor_qa"),
        "Due Diligence": state.get("due_diligence"),
        "Cap Table": state.get("cap_table"),
        "Term Sheet": state.get("term_sheet"),
    }


async def investor_review_node(state: InvestorManagerState) -> dict:
    result = await investor_review_agent.run(_build_input(state, _full_chain_upstream(state), include_sources=False))
    return {"review": result.output}


def should_rework(state: InvestorManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state.

    Dispatches straight to whichever single agent the Review named as at
    fault — see _REWORK_TARGETS. That agent re-runs, then control returns
    directly to investor_review (not through the rest of the chain), so a
    single weak term doesn't force the whole fundraising narrative to be
    rebuilt.
    """

    review = state.get("review")
    rework_count = state.get("rework_count", 0)

    if review is None or review.verdict != "FAIL" or rework_count >= MAX_REWORKS:
        return "investor_report"

    return _REWORK_TARGETS.get(review.failed_stage, "investor_report")


async def _rework(node_fn, state: InvestorManagerState) -> dict:
    """Runs the target stage's own node function (so it acts on the Prior
    Investor Review already present in state via _build_input) and bumps
    the counter that bounds the loop."""

    result = await node_fn(state)
    result["rework_count"] = state.get("rework_count", 0) + 1
    return result


async def rework_investor_research_node(state: InvestorManagerState) -> dict:
    return await _rework(investor_research_node, state)


async def rework_investor_target_node(state: InvestorManagerState) -> dict:
    return await _rework(investor_target_node, state)


async def rework_funding_strategy_node(state: InvestorManagerState) -> dict:
    return await _rework(funding_strategy_node, state)


async def rework_valuation_node(state: InvestorManagerState) -> dict:
    return await _rework(valuation_node, state)


async def rework_executive_summary_node(state: InvestorManagerState) -> dict:
    return await _rework(executive_summary_node, state)


async def rework_pitch_deck_node(state: InvestorManagerState) -> dict:
    return await _rework(pitch_deck_node, state)


async def rework_funding_story_node(state: InvestorManagerState) -> dict:
    return await _rework(funding_story_node, state)


async def rework_investor_qa_node(state: InvestorManagerState) -> dict:
    return await _rework(investor_qa_node, state)


async def rework_due_diligence_node(state: InvestorManagerState) -> dict:
    return await _rework(due_diligence_node, state)


async def rework_cap_table_node(state: InvestorManagerState) -> dict:
    return await _rework(cap_table_node, state)


async def rework_term_sheet_node(state: InvestorManagerState) -> dict:
    return await _rework(term_sheet_node, state)


async def investor_report_node(state: InvestorManagerState) -> dict:
    result = await investor_report_agent.run(_build_input(state, _full_chain_upstream(state), include_sources=False))
    return {"investor_plan": result.output}
