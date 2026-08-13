from langgraph.graph import END, START, StateGraph
from graphs.execution_graph import execution_graph
from graphs.quality_manager_graph import quality_manager_graph
from graphs.research_graph import research_graph
from graphs.ui_manager_graph import ui_manager_graph
from config import memory
from nodes.naming_nodes import (
    ask_satisfaction_node,
    ask_startup_name,
    naming_agent_node,
    reject_and_retry_node,
    route_naming_answer,
    route_satisfaction,
    validate_name_node,
)
from nodes.requirements_nodes import (
    ask_question,
    check_missing_information,
    enhance_prompt,
    understand_requirements,
    update_requirements,
)
from states.startup_state import StartupState


def build_startup_graph():
    builder = StateGraph(StartupState)

    builder.add_node("understand_requirements", understand_requirements)
    builder.add_node("ask_question", ask_question)
    builder.add_node("update_requirements", update_requirements)
    builder.add_node("enhance_prompt", enhance_prompt)
    builder.add_node("ask_startup_name", ask_startup_name)
    builder.add_node("naming_agent", naming_agent_node)
    builder.add_node("validate_name", validate_name_node)
    builder.add_node("ask_satisfaction", ask_satisfaction_node)
    builder.add_node("reject_and_retry", reject_and_retry_node)
    builder.add_node("research", research_graph)
    builder.add_node("execution", execution_graph)
    builder.add_node("quality", quality_manager_graph)
    # Direct subgraph node (not a nodes/*.py wrapper) so its interrupt()
    # -based approval loops propagate correctly — see
    # graphs/ui_manager_graph.py's module docstring. Runs last of all,
    # after cross-team Quality Review, so it always has every other team's
    # finished output available and isn't racing anything else.
    builder.add_node("ui_manager", ui_manager_graph)

    builder.add_edge(START, "understand_requirements")
    builder.add_conditional_edges(
        "understand_requirements",
        check_missing_information,
        {
            "ask_question": "ask_question",
            "enhance_prompt": "enhance_prompt",
        },
    )
    builder.add_edge("ask_question", "update_requirements")
    builder.add_conditional_edges(
        "update_requirements",
        check_missing_information,
        {
            "ask_question": "ask_question",
            "enhance_prompt": "enhance_prompt",
        },
    )
    builder.add_edge("enhance_prompt", "ask_startup_name")
    builder.add_conditional_edges(
        "ask_startup_name",
        route_naming_answer,
        {
            "naming_agent": "naming_agent",
            "validate_name": "validate_name",
        },
    )
    builder.add_edge("naming_agent", "validate_name")
    builder.add_edge("validate_name", "ask_satisfaction")
    builder.add_conditional_edges(
        "ask_satisfaction",
        route_satisfaction,
        {
            "research": "research",
            "reject_and_retry": "reject_and_retry",
        },
    )
    builder.add_edge("reject_and_retry", "ask_startup_name")

    builder.add_edge("research", "execution")
    builder.add_edge("execution", "quality")
    builder.add_edge("quality", "ui_manager")
    builder.add_edge("ui_manager", END)

    return builder.compile(checkpointer=memory)


graph = build_startup_graph()
