import os

os.environ.setdefault("LANGGRAPH_STRICT_MSGPACK", "true")

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from server import runs
from server.markdown import plan_to_markdown

# artifact name -> (state key, display title) for the seven team Plan
# downloads (see download_artifact's PLAN_KEYS branch below).
PLAN_KEYS = {
    "business_plan": ("business_plan", "Business Plan"),
    "product_plan": ("product_plan", "Product Plan"),
    "engineering_plan": ("engineering_plan", "Engineering Plan"),
    "finance_plan": ("finance_plan", "Finance Plan"),
    "growth_plan": ("growth_plan", "Growth Plan"),
    "investor_plan": ("investor_plan", "Investor Plan"),
    "ui_plan": ("ui_plan", "UI Plan"),
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await runs.init()
    yield
    await runs.shutdown()


app = FastAPI(title="Foundrian API", lifespan=lifespan)

# Vite's default dev port. This is a local dev tool (see the plan's scope
# note on no auth/multi-tenant) — CORS is wide open to that one origin, not
# to "*", so it still refuses random other sites.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunCreateRequest(BaseModel):
    idea: str


class AnswerRequest(BaseModel):
    answer: str


@app.post("/api/runs")
async def create_run(body: RunCreateRequest):
    if not body.idea.strip():
        raise HTTPException(400, "idea must not be empty")
    run_id = await runs.start_run(body.idea.strip())
    return {"run_id": run_id}


@app.get("/api/runs")
async def list_runs():
    return await runs.list_runs()


@app.get("/api/runs/{run_id}")
async def get_run(run_id: str):
    try:
        return await runs.get_snapshot(run_id)
    except KeyError:
        raise HTTPException(404, "run not found")


@app.get("/api/runs/{run_id}/events")
async def stream_events(run_id: str, request: Request):
    run = await runs.registry.get_run(run_id)
    if run is None:
        raise HTTPException(404, "run not found")

    async def event_generator():
        for event in runs.replay(run_id):
            if await request.is_disconnected():
                return
            yield {"event": event["type"], "data": json.dumps(event)}

        queue = runs.subscribe(run_id)
        while True:
            if await request.is_disconnected():
                return
            event = await queue.get()
            yield {"event": event["type"], "data": json.dumps(event)}

    return EventSourceResponse(event_generator())


@app.post("/api/runs/{run_id}/answer")
async def answer_run(run_id: str, body: AnswerRequest):
    try:
        await runs.submit_answer(run_id, body.answer)
    except KeyError:
        raise HTTPException(404, "run not found")
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True}


@app.post("/api/runs/{run_id}/resume")
async def resume_run(run_id: str):
    try:
        await runs.resume_crashed(run_id)
    except KeyError:
        raise HTTPException(404, "run not found")
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True}


@app.post("/api/runs/{run_id}/stop")
async def stop_run(run_id: str):
    try:
        await runs.stop_run(run_id)
    except KeyError:
        raise HTTPException(404, "run not found")
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return {"ok": True}


@app.get("/api/runs/{run_id}/download/{artifact}")
async def download_artifact(run_id: str, artifact: str, request: Request):
    try:
        snapshot = await runs.get_snapshot(run_id)
    except KeyError:
        raise HTTPException(404, "run not found")

    if artifact == "report":
        state = (await runs.graph.aget_state(runs._run_config(run_id))).values or {}
        report = state.get("deep_research_report")
        if not report:
            raise HTTPException(404, "no research report yet")
        return PlainTextResponse(report, media_type="text/markdown")

    if artifact in PLAN_KEYS:
        state_key, title = PLAN_KEYS[artifact]
        state = (await runs.graph.aget_state(runs._run_config(run_id))).values or {}
        plan = state.get(state_key)
        if plan is None:
            raise HTTPException(404, f"no {title.lower()} yet")
        return PlainTextResponse(plan_to_markdown(title, plan), media_type="text/markdown")

    if artifact == "html":
        pages = snapshot["rendered_pages"] or []
        if not pages:
            raise HTTPException(404, "no HTML pages yet")

        page_name = request.query_params.get("page")
        if page_name:
            match = next((p for p in pages if p["filename"] == page_name), None)
            if match is None:
                raise HTTPException(404, f"no such page {page_name!r}")
            return PlainTextResponse(match["html"], media_type="text/html")

        # No ?page= — a small deterministic (non-LLM) index linking every
        # generated page, same "one artifact = one blob" route shape as
        # every other download, just with an index as the default blob.
        links = "".join(f'<li><a href="?page={p["filename"]}">{p["screen"]}</a></li>' for p in pages)
        index = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<title>Generated pages</title></head><body>"
            f"<h1>Generated pages</h1><ul>{links}</ul></body></html>"
        )
        return PlainTextResponse(index, media_type="text/html")

    if artifact == "cost":
        return snapshot["costs"]

    raise HTTPException(404, f"unknown artifact {artifact!r}")
