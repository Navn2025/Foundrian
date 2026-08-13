from agents.registry import (
    cash_flow_agent,
    cost_agent,
    finance_orchestrator_agent,
    finance_report_agent,
    finance_research_agent,
    finance_review_agent,
    finance_risk_agent,
    financial_model_agent,
    funding_agent,
    pricing_agent,
    profitability_agent,
    revenue_agent,
)
from nodes.supervisor_nodes import format_discovery_report
from states.finance_manager_state import FinanceManagerState

# Hard stop so a Finance Review that keeps failing can never loop forever —
# after this many rework passes, the router forces the pipeline to the
# report step with whatever the Financial Model last produced, same
# convention as deep_research_nodes.py's MAX_ITERATIONS.
MAX_REWORKS = 2


def _json(model) -> str:
    # Not every upstream value is a Pydantic model — finance_research_node
    # below deliberately passes plain strings (a single field pulled off
    # another team's plan, e.g. business_plan.business_model), which
    # crashed live here on the assumption every value had
    # .model_dump_json(); str(model) is the same output exclude_defaults
    # =True would have produced for the plain-string case.
    if model is None:
        return "Not available."
    if hasattr(model, "model_dump_json"):
        return model.model_dump_json(exclude_defaults=True)
    return str(model)


def _build_input(state: FinanceManagerState, upstream: dict | None = None) -> str:
    """Input for agents that reason over the Discovery Report directly
    (Orchestrator, Risk)."""

    parts = [
        f"Objective:\n{state['objective']}",
        "",
        "Discovery Report:",
        format_discovery_report(state.get("discovery_report")),
    ]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Finance Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    return "\n".join(parts)


def _build_research_input(state: FinanceManagerState, upstream: dict | None = None) -> str:
    """Input for agents downstream of Finance Research — they build on the
    Finance Brief and Research Brief, not the raw Discovery Report."""

    parts = [f"Objective:\n{state['objective']}"]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Finance Brief:", _json(brief)]

    research_brief = state.get("research_brief")
    if research_brief is not None:
        parts += ["", "Finance Research Brief:", _json(research_brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    return "\n".join(parts)


def _full_chain_upstream(state: FinanceManagerState, include_review: bool = False) -> dict:
    upstream = {
        "Cost Analysis": state.get("cost_analysis"),
        "Revenue Analysis": state.get("revenue_analysis"),
        "Pricing Analysis": state.get("pricing_analysis"),
        "Financial Model": state.get("financial_model"),
        "Cash Flow Analysis": state.get("cash_flow_analysis"),
        "Funding Analysis": state.get("funding_analysis"),
        "Profitability Analysis": state.get("profitability_analysis"),
        "Risk Analysis": state.get("risk_analysis"),
    }
    if include_review:
        upstream["Review"] = state.get("review")
    return upstream


async def orchestrator_node(state: FinanceManagerState) -> dict:
    prompt = f"""Objective:
{state['objective']}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}"""

    result = await finance_orchestrator_agent.run(prompt)
    return {"brief": result.output, "rework_count": 0}


async def finance_research_node(state: FinanceManagerState) -> dict:
    business_plan = state.get("business_plan")
    engineering_plan = state.get("engineering_plan")

    upstream: dict[str, str] = {}
    if business_plan is not None:
        upstream["Business Manager's Business Model"] = business_plan.business_model
        upstream["Business Summary"] = business_plan.summary
    if engineering_plan is not None:
        upstream["Engineering Team's Tech Stack"] = ", ".join(engineering_plan.tech_stack) or "Not specified."
        upstream["Engineering Summary"] = engineering_plan.summary

    prompt = _build_input(state, upstream)
    result = await finance_research_agent.run(prompt)
    return {"research_brief": result.output}


async def cost_agent_node(state: FinanceManagerState) -> dict:
    result = await cost_agent.run(_build_research_input(state))
    return {"cost_analysis": result.output}


async def revenue_agent_node(state: FinanceManagerState) -> dict:
    result = await revenue_agent.run(_build_research_input(state))
    return {"revenue_analysis": result.output}


async def pricing_agent_node(state: FinanceManagerState) -> dict:
    result = await pricing_agent.run(_build_research_input(state))
    return {"pricing_analysis": result.output}


async def financial_model_node(state: FinanceManagerState) -> dict:
    upstream = {
        "Cost Analysis": state.get("cost_analysis"),
        "Revenue Analysis": state.get("revenue_analysis"),
        "Pricing Analysis": state.get("pricing_analysis"),
    }

    # Present only on a rework pass — the first pass through has no review
    # yet, so this is omitted naturally rather than special-cased.
    review = state.get("review")
    if review is not None:
        upstream["Prior Finance Review (address this feedback)"] = review

    result = await financial_model_agent.run(_build_research_input(state, upstream))
    return {"financial_model": result.output}


async def cash_flow_agent_node(state: FinanceManagerState) -> dict:
    upstream = {"Financial Model": state.get("financial_model")}
    result = await cash_flow_agent.run(_build_research_input(state, upstream))
    return {"cash_flow_analysis": result.output}


async def funding_agent_node(state: FinanceManagerState) -> dict:
    upstream = {"Financial Model": state.get("financial_model")}
    result = await funding_agent.run(_build_research_input(state, upstream))
    return {"funding_analysis": result.output}


async def profitability_agent_node(state: FinanceManagerState) -> dict:
    upstream = {"Financial Model": state.get("financial_model")}
    result = await profitability_agent.run(_build_research_input(state, upstream))
    return {"profitability_analysis": result.output}


async def finance_risk_node(state: FinanceManagerState) -> dict:
    upstream = {
        "Cash Flow Analysis": state.get("cash_flow_analysis"),
        "Funding Analysis": state.get("funding_analysis"),
        "Profitability Analysis": state.get("profitability_analysis"),
    }
    result = await finance_risk_agent.run(_build_input(state, upstream))
    return {"risk_analysis": result.output}


async def finance_review_node(state: FinanceManagerState) -> dict:
    upstream = _full_chain_upstream(state)

    business_plan = state.get("business_plan")
    if business_plan is not None:
        upstream["Business Plan (cross-check numbers/assumptions against this)"] = business_plan

    result = await finance_review_agent.run(_build_research_input(state, upstream))
    return {"review": result.output}


def should_rework(state: FinanceManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state."""

    review = state.get("review")
    if review is not None and not review.is_approved and state.get("rework_count", 0) < MAX_REWORKS:
        return "rework"
    return "finance_report"


def rework_node(state: FinanceManagerState) -> dict:
    """Diagram's REWORK step — just advances the counter that bounds the
    loop. The Financial Model Agent it routes back to is what actually acts
    on the Review's feedback."""

    return {"rework_count": state.get("rework_count", 0) + 1}


async def finance_report_node(state: FinanceManagerState) -> dict:
    upstream = _full_chain_upstream(state, include_review=True)
    result = await finance_report_agent.run(_build_research_input(state, upstream))
    return {"finance_plan": result.output}
