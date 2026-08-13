from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.supervisor_nodes import research_supervisor_node
from states.supervisor_state import SupervisorState


def build_supervisor_graph():
    builder = StateGraph(SupervisorState)

    builder.add_node("research_supervisor", research_supervisor_node)

    builder.add_edge(START, "research_supervisor")
    builder.add_edge("research_supervisor", END)

    return builder.compile(checkpointer=memory)


supervisor_graph = build_supervisor_graph()
