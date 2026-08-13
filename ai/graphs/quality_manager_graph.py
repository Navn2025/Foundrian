from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.quality_nodes import (
    consistency_checker_node,
    grounding_validator_node,
    output_validator_node,
    quality_decision_node,
    rework_business_manager_node,
    rework_engineering_team_node,
    rework_finance_team_node,
    rework_growth_manager_node,
    rework_investor_manager_node,
    rework_product_manager_node,
    should_rework,
)
from states.quality_manager_state import QualityManagerState


def build_quality_manager_graph():
    builder = StateGraph(QualityManagerState)

    builder.add_node("consistency_checker", consistency_checker_node)
    builder.add_node("grounding_validator", grounding_validator_node)
    builder.add_node("output_validator", output_validator_node)
    builder.add_node("quality_decision", quality_decision_node)

    builder.add_node("rework_business_manager", rework_business_manager_node)
    builder.add_node("rework_product_manager", rework_product_manager_node)
    builder.add_node("rework_engineering_team", rework_engineering_team_node)
    builder.add_node("rework_finance_team", rework_finance_team_node)
    builder.add_node("rework_growth_manager", rework_growth_manager_node)
    builder.add_node("rework_investor_manager", rework_investor_manager_node)

    # Both only read the six plans (+ discovery report for grounding), so
    # they run in parallel — same shape as any team's own layer-1 analysts.
    builder.add_edge(START, "consistency_checker")
    builder.add_edge(START, "grounding_validator")

    # output_validator is deterministic and needs neither report directly,
    # but sits here as the shared fan-in point (LangGraph fans a node in once
    # every incoming edge's source has completed) so quality_decision always
    # sees all three reports without a separate 3-way fan-in of its own.
    builder.add_edge("consistency_checker", "output_validator")
    builder.add_edge("grounding_validator", "output_validator")

    builder.add_edge("output_validator", "quality_decision")

    # quality_decision is the loop's only decision point — mirrors
    # product_review's role in product_manager_graph.py exactly.
    builder.add_conditional_edges(
        "quality_decision",
        should_rework,
        {
            "rework_business_manager": "rework_business_manager",
            "rework_product_manager": "rework_product_manager",
            "rework_engineering_team": "rework_engineering_team",
            "rework_finance_team": "rework_finance_team",
            "rework_growth_manager": "rework_growth_manager",
            "rework_investor_manager": "rework_investor_manager",
            "end": END,
        },
    )

    # Each rework node patches exactly that team's plan via a single
    # plan-revision agent call (see nodes/quality_nodes.py's
    # _quality_rework), then the whole check layer re-runs against the
    # updated plan set — bounded by MAX_REWORKS in nodes/quality_nodes.py.
    for rework_node in (
        "rework_business_manager",
        "rework_product_manager",
        "rework_engineering_team",
        "rework_finance_team",
        "rework_growth_manager",
        "rework_investor_manager",
    ):
        builder.add_edge(rework_node, "consistency_checker")
        builder.add_edge(rework_node, "grounding_validator")

    return builder.compile(checkpointer=memory)


quality_manager_graph = build_quality_manager_graph()
