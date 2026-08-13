from agents.registry import query_planner_agent
from states.deep_research_state import DeepResearchState


def build_query_plan_input(objective: str) -> str:
    return f"""
Research Objective

{objective}
"""


async def query_planner_node(state: DeepResearchState) -> dict:
    result = await query_planner_agent.run(
        build_query_plan_input(state["objective"])
    )

    return {
        "query_plan": result.output,
        "search_queries": result.output.search_queries,
    }
