from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.business_team_nodes import (
    business_model_analyst_node,
    business_report_node,
    business_review_node,
    company_analyst_node,
    competitor_analyst_node,
    customer_analyst_node,
    financial_analyst_node,
    market_analyst_node,
    orchestrator_node,
    risk_analyst_node,
    strategy_analyst_node,
    swot_analyst_node,
)
from states.business_manager_state import BusinessManagerState


def build_business_manager_graph():
    builder = StateGraph(BusinessManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("market_analyst", market_analyst_node)
    builder.add_node("company_analyst", company_analyst_node)
    builder.add_node("competitor_analyst", competitor_analyst_node)
    builder.add_node("customer_analyst", customer_analyst_node)
    builder.add_node("financial_analyst", financial_analyst_node)
    builder.add_node("swot_analyst", swot_analyst_node)
    builder.add_node("business_model_analyst", business_model_analyst_node)
    builder.add_node("strategy_analyst", strategy_analyst_node)
    builder.add_node("risk_analyst", risk_analyst_node)
    builder.add_node("business_review", business_review_node)
    builder.add_node("business_report", business_report_node)

    builder.add_edge(START, "orchestrator")

    # Layer 1 — Market, Company, and Competitor each read only the brief.
    builder.add_edge("orchestrator", "market_analyst")
    builder.add_edge("orchestrator", "company_analyst")
    builder.add_edge("orchestrator", "competitor_analyst")

    # Layer 2 — Customer and Financial each depend on all of layer 1
    # (LangGraph fans a node in once every incoming edge's source completes).
    builder.add_edge("market_analyst", "customer_analyst")
    builder.add_edge("company_analyst", "customer_analyst")
    builder.add_edge("competitor_analyst", "customer_analyst")
    builder.add_edge("market_analyst", "financial_analyst")
    builder.add_edge("company_analyst", "financial_analyst")
    builder.add_edge("competitor_analyst", "financial_analyst")

    # From SWOT onward it's a single sequential chain, each step folding in
    # the last.
    builder.add_edge("customer_analyst", "swot_analyst")
    builder.add_edge("financial_analyst", "swot_analyst")
    builder.add_edge("swot_analyst", "business_model_analyst")
    builder.add_edge("business_model_analyst", "strategy_analyst")
    builder.add_edge("strategy_analyst", "risk_analyst")
    builder.add_edge("risk_analyst", "business_review")
    builder.add_edge("business_review", "business_report")
    builder.add_edge("business_report", END)

    return builder.compile(checkpointer=memory)


business_manager_graph = build_business_manager_graph()
