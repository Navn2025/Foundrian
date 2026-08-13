from langgraph.graph import END, START, StateGraph

from config import memory
from nodes.engineering_team_nodes import (
    api_design_node,
    architecture_node,
    database_node,
    devops_node,
    engineering_report_node,
    engineering_review_node,
    observability_node,
    orchestrator_node,
    performance_node,
    requirement_analyzer_node,
    rework_api_design_node,
    rework_architecture_node,
    rework_database_node,
    rework_devops_node,
    rework_observability_node,
    rework_performance_node,
    rework_requirement_analyzer_node,
    rework_security_node,
    rework_system_design_node,
    rework_tech_stack_node,
    rework_testing_node,
    security_node,
    should_rework,
    system_design_node,
    tech_stack_node,
    testing_node,
)
from states.engineering_manager_state import EngineeringManagerState


def build_engineering_manager_graph():
    builder = StateGraph(EngineeringManagerState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("requirement_analyzer", requirement_analyzer_node)
    builder.add_node("architecture", architecture_node)
    builder.add_node("tech_stack", tech_stack_node)
    builder.add_node("database", database_node)
    builder.add_node("system_design", system_design_node)
    builder.add_node("api_design", api_design_node)
    builder.add_node("security", security_node)
    builder.add_node("performance", performance_node)
    builder.add_node("testing", testing_node)
    builder.add_node("devops", devops_node)
    builder.add_node("observability", observability_node)
    builder.add_node("engineering_review", engineering_review_node)
    builder.add_node("engineering_report", engineering_report_node)

    # One rework node per stage — each re-runs only that stage's own agent
    # (reading the Prior Engineering Review from state) and returns straight
    # to engineering_review, rather than re-entering the forward chain. See
    # should_rework / _REWORK_TARGETS in nodes/engineering_team_nodes.py.
    builder.add_node("rework_requirement_analyzer", rework_requirement_analyzer_node)
    builder.add_node("rework_architecture", rework_architecture_node)
    builder.add_node("rework_tech_stack", rework_tech_stack_node)
    builder.add_node("rework_database", rework_database_node)
    builder.add_node("rework_system_design", rework_system_design_node)
    builder.add_node("rework_api_design", rework_api_design_node)
    builder.add_node("rework_security", rework_security_node)
    builder.add_node("rework_performance", rework_performance_node)
    builder.add_node("rework_testing", rework_testing_node)
    builder.add_node("rework_devops", rework_devops_node)
    builder.add_node("rework_observability", rework_observability_node)

    builder.add_edge(START, "orchestrator")
    builder.add_edge("orchestrator", "requirement_analyzer")
    builder.add_edge("requirement_analyzer", "architecture")

    # Layer 1 — Tech Stack, Database, and System Design each depend only on
    # the Architecture Design, so they run in parallel.
    builder.add_edge("architecture", "tech_stack")
    builder.add_edge("architecture", "database")
    builder.add_edge("architecture", "system_design")

    # API Design waits for all of layer 1 (LangGraph fans a node in once
    # every incoming edge's source has completed).
    builder.add_edge("tech_stack", "api_design")
    builder.add_edge("database", "api_design")
    builder.add_edge("system_design", "api_design")

    # Layer 2 — Security and Performance each depend only on the API Design.
    builder.add_edge("api_design", "security")
    builder.add_edge("api_design", "performance")

    # Testing waits for all of layer 2.
    builder.add_edge("security", "testing")
    builder.add_edge("performance", "testing")

    builder.add_edge("testing", "devops")
    builder.add_edge("devops", "observability")
    builder.add_edge("observability", "engineering_review")

    # Review is the loop's only decision point: PASS moves on to the
    # report; FAIL names exactly one stage to re-run, bounded by
    # MAX_REWORKS in nodes/engineering_team_nodes.py so a stubborn Review
    # can never loop forever.
    builder.add_conditional_edges(
        "engineering_review",
        should_rework,
        {
            "rework_requirement_analyzer": "rework_requirement_analyzer",
            "rework_architecture": "rework_architecture",
            "rework_tech_stack": "rework_tech_stack",
            "rework_database": "rework_database",
            "rework_system_design": "rework_system_design",
            "rework_api_design": "rework_api_design",
            "rework_security": "rework_security",
            "rework_performance": "rework_performance",
            "rework_testing": "rework_testing",
            "rework_devops": "rework_devops",
            "rework_observability": "rework_observability",
            "engineering_report": "engineering_report",
        },
    )

    # Each rework node returns straight to the Review — only the flagged
    # agent re-runs, not the rest of the chain.
    builder.add_edge("rework_requirement_analyzer", "engineering_review")
    builder.add_edge("rework_architecture", "engineering_review")
    builder.add_edge("rework_tech_stack", "engineering_review")
    builder.add_edge("rework_database", "engineering_review")
    builder.add_edge("rework_system_design", "engineering_review")
    builder.add_edge("rework_api_design", "engineering_review")
    builder.add_edge("rework_security", "engineering_review")
    builder.add_edge("rework_performance", "engineering_review")
    builder.add_edge("rework_testing", "engineering_review")
    builder.add_edge("rework_devops", "engineering_review")
    builder.add_edge("rework_observability", "engineering_review")

    builder.add_edge("engineering_report", END)

    return builder.compile(checkpointer=memory)


engineering_manager_graph = build_engineering_manager_graph()
