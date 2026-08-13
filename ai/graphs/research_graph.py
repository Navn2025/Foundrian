import uuid

from langgraph.graph import END, START, StateGraph

from graphs.deep_research_graph import deep_research_graph
from config import memory
from nodes.research_nodes import (
    ask_open_question_node,
    fold_open_question_answers,
    research_planner_node,
    route_open_questions,
    seed_open_questions,
)
from nodes.supervisor_nodes import research_supervisor_node
from states.research_state import ResearchState


def build_research_graph():
    builder = StateGraph(ResearchState)

    builder.add_node("research_planner_node", research_planner_node)
    builder.add_node("deep_research", deep_research_node)
    builder.add_node("ask_open_question", ask_open_question_node)
    builder.add_node("fold_open_question_answers", fold_open_question_answers)
    builder.add_node("research_supervisor_node", research_supervisor_node)

    builder.add_edge(START, "research_planner_node")
    builder.add_edge("research_planner_node", "deep_research")

    # The Discovery Report's remaining open questions get asked back to the
    # founder — real product/business facts only they'd know (an existing
    # partnership, a regulatory detail, a preference) that general web
    # research can't surface — before the Supervisor decides which teams to
    # run, so its decision (and every team's Orchestrator downstream) sees
    # the founder's answers too. route_open_questions is reused at both
    # branch points below with a different path_map each time.
    builder.add_conditional_edges(
        "deep_research",
        route_open_questions,
        {"continue": "ask_open_question", "done": "research_supervisor_node"},
    )
    builder.add_conditional_edges(
        "ask_open_question",
        route_open_questions,
        {"continue": "ask_open_question", "done": "fold_open_question_answers"},
    )
    builder.add_edge("fold_open_question_answers", "research_supervisor_node")

    builder.add_edge("research_supervisor_node", END)

    return builder.compile(checkpointer=memory)


async def deep_research_node(state: ResearchState) -> dict:
    research_plan = state["research_plan"]

    if research_plan is None:
        return {"deep_research_report": None, "discovery_report": None}

    initial_state = {
        "objective": research_plan.startup_description,
        "query_plan": None,
        "search_queries": [],
        "search_results": [],
        "documents": [],
        "evidence": [],
        "knowledge_gaps": [],
        "latest_documents": [],
        "iteration": 1,
        "confidence": 0.0,
        "final_report": None,
        "discovery_report": None,
    }

    result = await deep_research_graph.ainvoke(
        initial_state,
        config={
            "configurable": {
                "thread_id": f"deep-research-{uuid.uuid4()}"
            }
        },
    )

    return {
        "deep_research_report": result["final_report"],
        "discovery_report": result["discovery_report"],
        **seed_open_questions(result["discovery_report"]),
    }


research_graph = build_research_graph()
