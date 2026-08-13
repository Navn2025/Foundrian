import os
import uuid

os.environ.setdefault("LANGGRAPH_STRICT_MSGPACK", "true")

from langgraph.types import Command

# This module must only be imported from inside a running asyncio event
# loop — it imports config, whose module-level checkpointer construction
# requires one. See config.py's module docstring. Concretely: main.py's
# `from chat import chat` (and everything else from this module) must be a
# local import inside async def run(), never at the top of main.py.
from config import config
from graphs.startup_graph import graph
from models.requirements import Requirements


def build_initial_state(user_input: str) -> dict:
    """The full StartupState a fresh run begins with — shared by chat() and
    by server/runs.py, which needs the same initial state but a per-run
    thread_id instead of chat.py's fixed config."""

    return {
        "run_id": str(uuid.uuid4()),
        "user_input": user_input,
        "requirements": Requirements(),
        "current_field": "",
        "current_question": "",
        "enhanced_prompt": None,
        "deep_research_report": None,
        "latest_answer": "",
        "attachments": [],
        "startup_name_candidate": None,
        "name_candidates": None,
        "name_validation": None,
        "rejected_names": [],
        "naming_rounds": 0,
        "startup_name": None,
        "research_plan": None,
        "discovery_report": None,
        "execution_plan": None,
        "business_plan": None,
        "product_plan": None,
        "engineering_plan": None,
        "finance_plan": None,
        "growth_plan": None,
        "investor_plan": None,
        "ui_plan": None,
        "quality_decision": None,
        "business_cost": None,
        "product_cost": None,
        "engineering_cost": None,
        "finance_cost": None,
        "growth_cost": None,
        "investor_cost": None,
    }


async def chat(message, resume=False):
    if not resume:
        return await graph.ainvoke(build_initial_state(message), config=config)

    return await graph.ainvoke(Command(resume=message), config=config)


async def has_incomplete_run() -> bool:
    """Whether the checkpointed thread has real prior state AND pending
    work — a run that was either paused at a deliberate interrupt() (e.g.
    the process died before the user answered) or crashed mid-node. Either
    way, resume_from_crash() is the correct recovery action — see
    main.py's startup check."""

    snapshot = await graph.aget_state(config)
    return bool(snapshot.values) and bool(snapshot.next)


async def resume_from_crash():
    """Continues execution from the last checkpoint with no new input —
    LangGraph replays only whatever hadn't completed yet (a genuinely
    crashed node re-runs; a pending interrupt() just re-surfaces the same
    question, which the caller's normal resume loop already handles via
    chat(answer, resume=True)). Verified live through a full crash/resume
    cycle before relying on this. Nothing already checkpointed — and
    already paid for — re-runs."""

    return await graph.ainvoke(None, config=config)
