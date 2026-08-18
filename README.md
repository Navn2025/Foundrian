# Foundrian

**Build your startup with an AI Co-Founder.**

Foundrian turns a one-line startup idea into a full set of investor-ready artifacts — research report, business model, PRD, architecture, financials, growth plan, pitch deck material, and a generated UI — by running a hierarchical multi-agent pipeline built on LangGraph and PydanticAI.

Status: **working MVP**. A LangGraph pipeline of ~115 typed agents runs end to end, driven either from the CLI or from a React web UI over a FastAPI + SSE backend.

---

## What it does

You give it an idea (`"I want to build an AI doctor for villages."`). It then:

1. **Clarifies requirements** — asks you follow-up questions until it has enough to work with.
2. **Names the startup** — proposes candidates, validates them for conflicts, and loops until you approve.
3. **Runs deep research** — plans queries, searches the web across multiple providers, fetches and extracts pages, gathers evidence, identifies knowledge gaps, iterates, and synthesizes a Discovery Report. Open questions only a founder can answer get asked back to you.
4. **Plans execution** — a Supervisor agent decides which teams to run.
5. **Runs six teams** (partly in parallel, partly dependency-ordered):
   Business → Product → Engineering → Finance → Growth → Investor.
6. **Reviews quality across teams** — consistency checking, grounding validation against the research, and output validation, then a verdict. Failing work is sent back to the responsible team for rework.
7. **Designs and generates the UI** — UX plan, spec, visual design, assets, then real HTML pages, with responsive and accessibility review and your approval on the design.

Along the way every LLM call is priced and tracked per agent, per team, and per model.

---

## Architecture

```
                                 Founder
                                    │
                    ┌───────────────┴───────────────┐
                    ▼                               ▼
              CLI (ai/main.py)            Web UI (React + Vite)
                    │                               │
                    │                        FastAPI + SSE
                    └───────────────┬───────────────┘
                                    ▼
                          startup_graph (LangGraph)
                                    │
        ┌───────────────┬───────────┴───────┬───────────────┐
        ▼               ▼                   ▼               ▼
  Requirements       Naming             Research        Execution
   + questions     + validation      (deep_research)    (6 teams)
                                                            │
                                                            ▼
                                                    Quality Review
                                                     (+ rework loop)
                                                            │
                                                            ▼
                                                       UI Manager
                                                    (HTML generation)
```

**Execution team ordering** — Business and Product start in parallel; Engineering builds on Product's MVP scope; Finance waits on both Business and Engineering; Growth follows Finance; Investor runs last, consuming all five.

Every step is checkpointed to SQLite, so a crashed or interrupted run resumes from its last completed step instead of re-paying for finished LLM calls.

---

## Repository layout

```
ai/
  main.py               CLI entrypoint (async, drives the graph + prints results)
  chat.py               Graph invocation / resume helpers
  config.py             Checkpointer (AsyncSqliteSaver) + thread config
  agents/
    registry.py         ~115 typed PydanticAI agents, lazily constructed
    cost_tracker.py     Per-call token/cost accounting and export
  graphs/               LangGraph builders (startup, research, execution,
                        per-team managers, quality, UI)
  nodes/                Node implementations for each graph
  models/               Pydantic output schemas for every agent
  states/               TypedDict state definitions per graph
  prompts/              System prompts per agent/team
  search/               Multi-provider search (Tavily, Exa) + Firecrawl fetch,
                        with merge/race/route modes, dedupe and retries
  server/               FastAPI app, run registry, SSE events, markdown export
  tests/                Pytest suite
  module_overview.md    Technology/stack notes

web/                    React 19 + TypeScript + Vite + Tailwind v4 front end
  src/pages/            Home (start a run) and Run (live pipeline view)
  src/components/       Pipeline tracker, cost ticker, question panel, results
  src/lib/              API client, SSE subscription, pipeline state, theming
```

---

## Getting started

### Prerequisites

- Python 3.12+ and Node 20+
- API keys (see below)

### 1. Environment

Create `ai/.env`:

```dotenv
OPENAI_API_KEY=...      # primary model provider
GROQ_API_KEY=...        # used by a small number of agents
TAVILY_API_KEY=...      # web search
EXA_API_KEY=...         # semantic search
FIRECRAWL_API_KEY=...   # page content extraction
```

### 2. Python setup

```bash
python -m venv venv
venv\Scripts\activate            # PowerShell: venv\Scripts\Activate.ps1
pip install langgraph langgraph-checkpoint-sqlite pydantic-ai \
            fastapi uvicorn sse-starlette aiosqlite python-dotenv \
            tavily-python exa-py firecrawl-py tenacity \
            pytest pytest-asyncio
```

### 3. Run it

**CLI:**

```bash
cd ai
python main.py
```

It picks up an interrupted run automatically if one exists; otherwise it starts a new one from the idea currently hardcoded in `main.py`'s `chat(...)` call — edit that line to run a different idea. Answer the questions it asks at the prompt.

**Web UI** — two terminals:

```bash
cd ai
uvicorn server.app:app --reload        # http://127.0.0.1:8000
```

```bash
cd web
npm install
npm run dev                            # http://localhost:5173
```

Vite proxies `/api` to the backend, so open `http://localhost:5173`.

---

## Web UI

- Start a run from an idea, or reopen any previous run.
- Live pipeline tracker driven by server-sent events — node updates, status, interrupts, cost.
- Answer the pipeline's questions inline; approve or reject the startup name and the UI design.
- Running cost ticker, broken down as the run proceeds.
- Stop a run, or resume one orphaned by a server restart.
- Download artifacts: research report, the seven team plans as Markdown, generated HTML pages, and the cost log.

### API

| Method | Route | Purpose |
| --- | --- | --- |
| `POST` | `/api/runs` | Start a run from an idea |
| `GET` | `/api/runs` | List runs |
| `GET` | `/api/runs/{id}` | Snapshot of a run |
| `GET` | `/api/runs/{id}/events` | SSE stream (replays buffered events, then tails) |
| `POST` | `/api/runs/{id}/answer` | Answer the current question |
| `POST` | `/api/runs/{id}/resume` | Resume a crashed/orphaned run |
| `POST` | `/api/runs/{id}/stop` | Cancel an in-flight run |
| `GET` | `/api/runs/{id}/download/{artifact}` | `report`, `cost`, `html`, or a plan key |

---

## Outputs

CLI runs write into `ai/`:

- `research_report.md` — the synthesized Discovery Report
- `ui_pages/` — generated HTML pages
- `cost_log.json` — every LLM call, priced
- `checkpoints.db` / `runs.db` — checkpoint and run state (gitignored)

The web UI serves the same artifacts as downloads, with plans rendered to Markdown.

---

## Cost control

Models are configured centrally in `ai/agents/registry.py` (`CHEAP_MODEL`, `ROUTER_MODEL`, `AGENT_MODEL`, `LONGCTX_MODEL`, `FINAL_MODEL`). The MVP runs almost everything on a cheap tier by default; upgrading a class of agents is a one-line change. `agents/cost_tracker.py` records tokens and USD per call, aggregates by agent, team, and model, and flags unpriced models.

---

## Testing

```bash
cd ai
pytest
```

---

## Roadmap

Shipped in the MVP: requirements intake, naming, deep research, all six execution teams, cross-team quality review with rework, UI generation, cost tracking, checkpoint/resume, and the web UI.

Still ahead:

- Persistence beyond SQLite (Postgres + pgvector), user accounts and workspaces
- Long-term memory and retrieval across runs
- Multi-LLM routing with per-agent model tiers and fallbacks
- MCP tool integrations (GitHub, Notion, financial calculators)
- Source citations surfaced in the UI
- Export to PDF, PowerPoint, and Notion
- Collaboration and version history

See `ai/module_overview.md` for the full intended stack.

---

## Long-term goal

Foundrian aims to become an AI operating system for founders — one that doesn't just answer questions, but collaborates with entrepreneurs throughout the entire startup lifecycle, from ideation to launch and beyond.
