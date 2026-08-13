from agents.registry import (
    business_model_analyst_agent,
    business_orchestrator_agent,
    business_report_agent,
    business_review_agent,
    company_analyst_agent,
    competitor_analyst_agent,
    customer_analyst_agent,
    financial_analyst_agent,
    market_analyst_agent,
    risk_analyst_agent,
    strategy_analyst_agent,
    swot_analyst_agent,
)
from nodes.supervisor_nodes import format_discovery_report
from states.business_manager_state import BusinessManagerState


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
    state: BusinessManagerState,
    upstream: dict | None = None,
    include_discovery_report: bool = True,
) -> str:
    parts = [f"Objective:\n{state['objective']}"]

    # Only included where the node's own prompt actually grounds in it
    # directly — everything downstream of layer 1 already receives what
    # matters via the upstream analyses that were themselves grounded in
    # it, so re-sending the full report to every node in the chain is pure
    # duplication, not additional information.
    if include_discovery_report:
        parts += ["", "Discovery Report:", format_discovery_report(state.get("discovery_report"))]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "Analysis Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    return "\n".join(parts)


async def orchestrator_node(state: BusinessManagerState) -> dict:
    prompt = f"""Objective:
{state['objective']}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}"""

    result = await business_orchestrator_agent.run(prompt)
    return {"brief": result.output}


async def market_analyst_node(state: BusinessManagerState) -> dict:
    result = await market_analyst_agent.run(_build_input(state))
    return {"market_analysis": result.output}


async def company_analyst_node(state: BusinessManagerState) -> dict:
    result = await company_analyst_agent.run(_build_input(state))
    return {"company_analysis": result.output}


async def competitor_analyst_node(state: BusinessManagerState) -> dict:
    result = await competitor_analyst_agent.run(_build_input(state))
    return {"competitor_analysis": result.output}


async def customer_analyst_node(state: BusinessManagerState) -> dict:
    upstream = {
        "Market Analysis": state.get("market_analysis"),
        "Company Analysis": state.get("company_analysis"),
        "Competitor Analysis": state.get("competitor_analysis"),
    }
    result = await customer_analyst_agent.run(_build_input(state, upstream))
    return {"customer_analysis": result.output}


async def financial_analyst_node(state: BusinessManagerState) -> dict:
    upstream = {
        "Market Analysis": state.get("market_analysis"),
        "Company Analysis": state.get("company_analysis"),
        "Competitor Analysis": state.get("competitor_analysis"),
    }
    result = await financial_analyst_agent.run(_build_input(state, upstream))
    return {"financial_analysis": result.output}


async def swot_analyst_node(state: BusinessManagerState) -> dict:
    # Grounds purely in the Customer/Financial analyses per its own prompt —
    # both already trace back to the Discovery Report, so re-sending it here
    # is redundant.
    upstream = {
        "Customer Analysis": state.get("customer_analysis"),
        "Financial Analysis": state.get("financial_analysis"),
    }
    result = await swot_analyst_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"swot": result.output}


async def business_model_analyst_node(state: BusinessManagerState) -> dict:
    # Grounds purely in the SWOT Analysis per its own prompt.
    upstream = {"SWOT Analysis": state.get("swot")}
    result = await business_model_analyst_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"business_model_analysis": result.output}


async def strategy_analyst_node(state: BusinessManagerState) -> dict:
    # Grounds purely in the Business Model Analysis per its own prompt.
    upstream = {"Business Model Analysis": state.get("business_model_analysis")}
    result = await strategy_analyst_agent.run(_build_input(state, upstream, include_discovery_report=False))
    return {"strategy_analysis": result.output}


async def risk_analyst_node(state: BusinessManagerState) -> dict:
    upstream = {"Strategy Analysis": state.get("strategy_analysis")}
    result = await risk_analyst_agent.run(_build_input(state, upstream))
    return {"risk_analysis": result.output}


def _full_chain_upstream(state: BusinessManagerState, include_review: bool = False) -> dict:
    upstream = {
        "Market Analysis": state.get("market_analysis"),
        "Company Analysis": state.get("company_analysis"),
        "Competitor Analysis": state.get("competitor_analysis"),
        "Customer Analysis": state.get("customer_analysis"),
        "Financial Analysis": state.get("financial_analysis"),
        "SWOT Analysis": state.get("swot"),
        "Business Model Analysis": state.get("business_model_analysis"),
        "Strategy Analysis": state.get("strategy_analysis"),
        "Risk Analysis": state.get("risk_analysis"),
    }
    if include_review:
        upstream["Review"] = state.get("review")
    return upstream


async def business_review_node(state: BusinessManagerState) -> dict:
    result = await business_review_agent.run(_build_input(state, _full_chain_upstream(state)))
    return {"review": result.output}


async def business_report_node(state: BusinessManagerState) -> dict:
    upstream = _full_chain_upstream(state, include_review=True)
    result = await business_report_agent.run(_build_input(state, upstream))
    return {"business_plan": result.output}
