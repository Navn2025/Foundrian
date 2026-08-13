from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.execution_nodes import (
    business_manager_node,
    engineering_team_node,
    finance_team_node,
    growth_manager_node,
    investor_manager_node,
    product_manager_node,
)
from states.execution_state import ExecutionState


def build_execution_graph():
    builder = StateGraph(ExecutionState)

    builder.add_node("business_manager", business_manager_node)
    builder.add_node("product_manager", product_manager_node)
    builder.add_node("engineering_team", engineering_team_node)
    builder.add_node("finance_team", finance_team_node)
    builder.add_node("growth_manager", growth_manager_node)
    builder.add_node("investor_manager", investor_manager_node)

    # Business and Product both read the Discovery Report independently, so
    # they run in parallel straight from the start.
    builder.add_edge(START, "business_manager")
    builder.add_edge(START, "product_manager")

    # Engineering builds against Product's MVP scope.
    builder.add_edge("product_manager", "engineering_team")

    # Finance needs Business's model and Engineering's cost drivers, so it
    # waits for both branches — LangGraph fans a node in once every incoming
    # edge's source has completed.
    builder.add_edge("business_manager", "finance_team")
    builder.add_edge("engineering_team", "finance_team")

    # Growth runs after Finance — it consumes the Business, Product,
    # Engineering, and Finance reports directly, so it waits for Finance,
    # which by that point has already waited on the other three.
    builder.add_edge("finance_team", "growth_manager")

    # Investor Manager runs last of all six teams — it consumes all five
    # other teams' reports directly, so it waits for Growth, which by that
    # point has already waited on everything else.
    builder.add_edge("growth_manager", "investor_manager")

    builder.add_edge("investor_manager", END)

    # UI Manager used to run here too (parallel with Engineering, its own
    # terminal branch) — it now runs as the very last step of the whole
    # pipeline instead, after cross-team Quality Review, so it always has
    # every other team's finished output available. See
    # graphs/startup_graph.py, which composes it directly after "quality".
    return builder.compile(checkpointer=memory)


execution_graph = build_execution_graph()
