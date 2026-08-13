import asyncio
import uuid
from pathlib import Path

from graphs.deep_research_graph import deep_research_graph


async def run_deep_research(objective: str) -> str:
    initial_state = {
        "objective": objective,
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

    # its own thread per run — a deep-research run has nothing to resume
    # across turns the way the startup chat does, so a fresh id avoids
    # colliding with (or replaying into) another graph's checkpoint history
    config = {"configurable": {"thread_id": f"deep-research-{uuid.uuid4()}"}}

    result = await deep_research_graph.ainvoke(initial_state, config=config)
    report = result["final_report"]
    if report:
        Path("research_report.md").write_text(report, encoding="utf-8")
    return report


if __name__ == "__main__":
    objective = (
        "Assess the market, competitors, and regulatory landscape for an "
        "AI-powered symptom checker serving rural villages in India."
    )
    report = asyncio.run(run_deep_research(objective))
    print(report)
