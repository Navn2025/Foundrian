# Orchestration core for the web UI: turns graphs.startup_graph.graph (the
# same graph ai/chat.py drives for the CLI) into a multi-run, streamable
# service. Each run gets its own thread_id (a uuid4) instead of chat.py's
# single hardcoded "startup-1" — see chat.py/config.py for why the CLI
# stayed on a fixed thread.
#
# Two independently-run coroutines drive a run:
#   - start_run(): a fresh graph.astream() over a freshly-built initial state
#   - submit_answer()/resume_crashed(): continue an existing thread_id,
#     either via Command(resume=answer) (a real interrupt() answer) or None
#     (crash/orphan recovery — same semantics as chat.py's resume_from_crash)
# Both funnel through _drive(), which emits SSE-shaped events into an
# in-memory per-run queue (see server/app.py's /events route) and updates
# server/registry.py so the run survives a server restart at least well
# enough to know it needs resuming.

import asyncio
import uuid
from datetime import datetime, timezone

from langgraph.types import Command

from agents.cost_tracker import run_cost_hook
from server import registry
from server.events import describe_node

graph = None  # set by init(); see the ordering note in config.py's docstring

# run_id -> asyncio.Queue[dict]: the live tail every SSE connection reads
# from. One queue per run (not one per connection) — a reconnect resumes
# reading the same queue rather than getting its own broadcast copy, which
# is fine for this app's single-viewer-per-run usage.
_queues: dict[str, asyncio.Queue] = {}

# run_id -> capped list of every event emitted so far, so a client that
# connects after a run has already produced events (page refresh, or
# connecting mid-run) can catch up before tailing live ones.
_buffers: dict[str, list[dict]] = {}
_BUFFER_LIMIT = 1000

# run_ids with a _drive() task currently in flight. Deliberately separate
# from _queues: subscribe() (called from the passive GET /events route)
# also populates _queues via setdefault so a client that connects to an
# orphaned/errored run still gets a queue to listen on — so _queues
# membership means "someone or something has a queue," not "the graph is
# actively running." has_live_stream() needs the latter (it gates
# resume_crashed's "don't double-resume" check) — confirmed live that
# reusing _queues for this check is wrong: the Run page's own passive SSE
# subscription (opened unconditionally on mount, orphaned or not) created
# a _queues entry before Resume was ever clicked, so resume_crashed()
# raised "already has an active stream" on every attempt, on a run that
# had no _drive() task running at all.
_active: set[str] = set()

# run_id -> the in-flight _drive() Task, so stop_run() has something to
# cancel. Separate from _active (a set of names) because asyncio.Task.cancel()
# needs the actual Task object, not just a marker that one exists.
_tasks: dict[str, asyncio.Task] = {}


async def init() -> None:
    """Must run inside a running event loop — see config.py's module
    docstring on why these imports can't happen at module import time."""

    global graph
    from config import memory
    from graphs.startup_graph import graph as _graph

    await memory.setup()
    graph = _graph
    await registry.setup()


async def shutdown() -> None:
    await registry.close()


def _run_config(run_id: str) -> dict:
    return {"configurable": {"thread_id": run_id}}


def _emit(run_id: str, event: dict) -> None:
    event = {**event, "ts": datetime.now(timezone.utc).isoformat()}
    buffer = _buffers.setdefault(run_id, [])
    buffer.append(event)
    if len(buffer) > _BUFFER_LIMIT:
        del buffer[: len(buffer) - _BUFFER_LIMIT]

    queue = _queues.get(run_id)
    if queue is not None:
        queue.put_nowait(event)


def subscribe(run_id: str) -> asyncio.Queue:
    return _queues.setdefault(run_id, asyncio.Queue())


def replay(run_id: str) -> list[dict]:
    return list(_buffers.get(run_id, []))


def has_live_stream(run_id: str) -> bool:
    return run_id in _active


async def _drive(run_id: str, stream_input) -> None:
    """Pumps graph.astream() for one run until it hits an interrupt, reaches
    END, or raises — emitting an SSE event for each. stream_input is either
    a fresh initial state dict, a Command(resume=...), or None (continue an
    already-checkpointed run with no new input — mirrors chat.py's
    resume_from_crash)."""

    cfg = _run_config(run_id)
    _active.add(run_id)

    def cost_callback(call_log) -> None:
        _emit(run_id, {
            "type": "cost",
            "agent": call_log.agent,
            # The track_cost() label active for this call (e.g. "Business
            # Manager"), empty for calls outside any team scope (Requirements,
            # Naming, ...) — lets the frontend show a team as "in progress"
            # from its very first LLM call, since the team's own node_update
            # only fires once the *whole* team finishes (LangGraph's
            # stream_mode="updates" is post-node, not pre-node — see
            # server/events.py's module note).
            "scope": call_log.scope,
            "model": call_log.model,
            "cost_usd": call_log.cost_usd,
            "input_tokens": call_log.input_tokens,
            "output_tokens": call_log.output_tokens,
            "is_retry": call_log.is_retry,
        })

    try:
        with run_cost_hook(cost_callback):
            async for _namespace, chunk in graph.astream(
                stream_input, config=cfg, stream_mode="updates", subgraphs=True
            ):
                if "__interrupt__" in chunk:
                    question = chunk["__interrupt__"][0].value
                    await registry.mark_waiting(run_id, question)
                    _emit(run_id, {"type": "interrupt", "question": question})
                    continue

                for node_name in chunk:
                    info = describe_node(node_name)
                    _emit(run_id, {"type": "node_update", "node": node_name, **info})

        snapshot = await graph.aget_state(cfg)
        if snapshot.next:
            # The stream ended without __interrupt__ surfacing but the graph
            # still has pending work — shouldn't normally happen, but
            # claiming "done" here would be a false positive, so leave the
            # run's status alone rather than guess.
            return

        state = snapshot.values or {}
        startup_name = state.get("startup_name")
        await registry.mark_finished(run_id, startup_name)
        _emit(run_id, {"type": "done", "startup_name": startup_name})
    except asyncio.CancelledError:
        # A user-requested stop (see stop_run below), not a crash — the
        # cancellation interrupts graph.astream() at whatever await point
        # was in flight (typically mid-LLM-call), so whatever node was
        # running did not complete and was never checkpointed; everything
        # before it was. Deliberately swallowed, not re-raised: this task
        # is fire-and-forget (nothing awaits it), so there's no caller for
        # a re-raised CancelledError to propagate to.
        await registry.mark_stopped(run_id)
        _emit(run_id, {"type": "stopped"})
    except Exception as exc:
        await registry.mark_error(run_id, str(exc))
        _emit(run_id, {"type": "error", "message": str(exc)})
    finally:
        _queues.pop(run_id, None)
        _active.discard(run_id)
        _tasks.pop(run_id, None)


async def start_run(idea: str) -> str:
    from chat import build_initial_state

    run_id = str(uuid.uuid4())
    await registry.create_run(run_id, idea)
    _queues[run_id] = asyncio.Queue()
    _buffers[run_id] = []
    _tasks[run_id] = asyncio.create_task(_drive(run_id, build_initial_state(idea)))
    return run_id


async def submit_answer(run_id: str, answer: str) -> None:
    run = await registry.get_run(run_id)
    if run is None:
        raise KeyError(run_id)
    if run["status"] != "waiting_for_input":
        raise ValueError(f"Run {run_id} is not waiting for input (status={run['status']!r})")

    await registry.mark_running(run_id)
    _queues.setdefault(run_id, asyncio.Queue())
    _emit(run_id, {"type": "status", "status": "running"})
    _tasks[run_id] = asyncio.create_task(_drive(run_id, Command(resume=answer)))


async def resume_crashed(run_id: str) -> None:
    """For a run with no _drive() task currently in flight — either the
    server restarted mid-run (status still 'running', in-process state
    lost), or the run hit a real error (status 'error', e.g. a provider
    outage/quota cap — see registry.py's LONGCTX_MODEL note for a live
    example). Same recovery main.py's resume_from_crash() performs for the
    CLI, scoped to one run_id: replays only whatever hadn't completed at
    the last checkpoint, so already-finished steps aren't re-paid-for."""

    run = await registry.get_run(run_id)
    if run is None:
        raise KeyError(run_id)
    if has_live_stream(run_id):
        raise ValueError(f"Run {run_id} already has an active stream")

    await registry.mark_running(run_id)
    # setdefault, not a plain assignment — a client's passive SSE
    # subscription (GET /events, opened whenever the run's page is open)
    # may already have created this run's queue via subscribe() below.
    # Reusing it here means that already-connected listener keeps getting
    # events after resume instead of being left listening on an
    # about-to-be-abandoned queue object.
    _queues.setdefault(run_id, asyncio.Queue())
    _buffers.setdefault(run_id, [])
    _emit(run_id, {"type": "status", "status": "running"})
    _tasks[run_id] = asyncio.create_task(_drive(run_id, None))


async def stop_run(run_id: str) -> None:
    """Cancels the in-flight _drive() task for this run, if there is one.
    Only meaningful while status is genuinely 'running' with real work in
    flight — a run sitting at 'waiting_for_input' has no task to cancel
    (interrupt() already paused it; see _drive's docstring), so this raises
    the same way submit_answer/resume_crashed do on a state mismatch."""

    run = await registry.get_run(run_id)
    if run is None:
        raise KeyError(run_id)

    task = _tasks.get(run_id)
    if task is None or task.done():
        raise ValueError(f"Run {run_id} has no active work to stop (status={run['status']!r})")

    task.cancel()


def _dump(value):
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value


async def get_snapshot(run_id: str) -> dict:
    run = await registry.get_run(run_id)
    if run is None:
        raise KeyError(run_id)

    state = (await graph.aget_state(_run_config(run_id))).values or {}

    plans = {
        key: _dump(state.get(key))
        for key in (
            "business_plan", "product_plan", "engineering_plan",
            "finance_plan", "growth_plan", "investor_plan", "ui_plan",
        )
    }
    costs = {
        key: _dump(state.get(key))
        for key in (
            "business_cost", "product_cost", "engineering_cost",
            "finance_cost", "growth_cost", "investor_cost",
        )
    }

    return {
        "run_id": run_id,
        "idea": run["idea"],
        "status": run["status"],
        "current_question": run["current_question"],
        "startup_name": run["startup_name"] or state.get("startup_name"),
        "error": run["error"],
        "created_at": run["created_at"],
        "updated_at": run["updated_at"],
        "has_live_stream": has_live_stream(run_id),
        "requirements": _dump(state.get("requirements")),
        "discovery_report": state.get("discovery_report"),
        "execution_plan": _dump(state.get("execution_plan")),
        "plans": plans,
        "costs": costs,
        "quality_decision": _dump(state.get("quality_decision")),
        "rendered_pages": [_dump(p) for p in (state.get("rendered_pages") or [])] or None,
    }


async def list_runs() -> list[dict]:
    return await registry.list_runs()
