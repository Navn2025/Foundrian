from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.finance_team_nodes import (
    cash_flow_agent_node,
    cost_agent_node,
    finance_report_node,
    finance_research_node,
    finance_review_node,
    finance_risk_node,
    financial_model_node,
    funding_agent_node,
    orchestrator_node,
    pricing_agent_node,
    profitability_agent_node,
    revenue_agent_node,
    rework_node,
    should_rework,
)
from states.finance_manager_state import FinanceManagerState


def build_finance_manager_graph():
    builder = StateGraph(FinanceManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("finance_research", finance_research_node)
    builder.add_node("cost_agent", cost_agent_node)
    builder.add_node("revenue_agent", revenue_agent_node)
    builder.add_node("pricing_agent", pricing_agent_node)
    builder.add_node("financial_model", financial_model_node)
    builder.add_node("cash_flow_agent", cash_flow_agent_node)
    builder.add_node("funding_agent", funding_agent_node)
    builder.add_node("profitability_agent", profitability_agent_node)
    builder.add_node("finance_risk", finance_risk_node)
    builder.add_node("finance_review", finance_review_node)
    builder.add_node("rework", rework_node)
    builder.add_node("finance_report", finance_report_node)

    builder.add_edge(START, "orchestrator")
    builder.add_edge("orchestrator", "finance_research")

    # Layer 1 — Cost, Revenue, and Pricing each read only the Finance Brief
    # and Finance Research Brief, so they run in parallel.
    builder.add_edge("finance_research", "cost_agent")
    builder.add_edge("finance_research", "revenue_agent")
    builder.add_edge("finance_research", "pricing_agent")

    # Financial Model waits for all of layer 1 (LangGraph fans a node in
    # once every incoming edge's source has completed).
    builder.add_edge("cost_agent", "financial_model")
    builder.add_edge("revenue_agent", "financial_model")
    builder.add_edge("pricing_agent", "financial_model")

    # Layer 2 — Cash Flow, Funding, and Profitability each depend only on
    # the Financial Model, so they run in parallel.
    builder.add_edge("financial_model", "cash_flow_agent")
    builder.add_edge("financial_model", "funding_agent")
    builder.add_edge("financial_model", "profitability_agent")

    # Risk waits for all of layer 2.
    builder.add_edge("cash_flow_agent", "finance_risk")
    builder.add_edge("funding_agent", "finance_risk")
    builder.add_edge("profitability_agent", "finance_risk")

    builder.add_edge("finance_risk", "finance_review")

    # Review is the loop's only decision point: either the chain is
    # internally consistent and moves on to the report, or it goes back to
    # the Financial Model with the Review's feedback — bounded by
    # MAX_REWORKS in nodes/finance_team_nodes.py so a stubborn Review can
    # never loop forever.
    builder.add_conditional_edges(
        "finance_review",
        should_rework,
        {
            "rework": "rework",
            "finance_report": "finance_report",
        },
    )
    builder.add_edge("rework", "financial_model")
    builder.add_edge("finance_report", END)

    return builder.compile(checkpointer=memory)


finance_manager_graph = build_finance_manager_graph()
