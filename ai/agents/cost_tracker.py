import json
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import litellm

from models.cost import AgentCostEntry, CallLogEntry, CostReport, GlobalCostSummary, ModelCostSummary

# pydantic-ai and litellm agree on almost every provider prefix ('groq',
# 'openai', 'anthropic', 'ollama', ...) — 'google' is the one confirmed
# mismatch (litellm expects 'gemini' for Google's Generative Language API).
# Add an entry here if another provider you actually wire up turns out to
# differ too; the fallback (same name) covers everything else pydantic-ai
# supports (see pydantic_ai.models.infer_provider_class for the full list).
_PROVIDER_ALIAS = {"google": "gemini"}


def _litellm_model_key(model: str) -> tuple[str, str]:
    """Converts a pydantic-ai model string ('provider:model-name') to the
    'provider/model-name' litellm expects for cost_per_token(). Returns
    (provider, litellm_key)."""

    provider, _, name = model.partition(":")
    litellm_provider = _PROVIDER_ALIAS.get(provider, provider)
    return provider, f"{litellm_provider}/{name}"


def _price(model: str, input_tokens: int, output_tokens: int) -> tuple[float, bool]:
    """Returns (cost_usd, priced). priced=False means litellm has no cost
    data for this model — cost_usd is 0.0 and must not be read as a real
    zero (see CallLogEntry.priced)."""

    _, litellm_key = _litellm_model_key(model)
    try:
        input_cost, output_cost = litellm.cost_per_token(
            model=litellm_key, prompt_tokens=input_tokens, completion_tokens=output_tokens
        )
        return input_cost + output_cost, True
    except Exception:
        # Covers litellm's "model isn't mapped yet" and any other lookup
        # failure — a missing price entry must never break the pipeline
        # that's actually doing the work.
        return 0.0, False


def _group_by_model(entries: list[CallLogEntry]) -> list[ModelCostSummary]:
    grouped: dict[str, ModelCostSummary] = {}
    for e in entries:
        summary = grouped.setdefault(e.model, ModelCostSummary(model=e.model))
        summary.requests += 1
        summary.input_tokens += e.input_tokens
        summary.output_tokens += e.output_tokens
        summary.cost_usd += e.cost_usd
        if not e.priced:
            summary.unpriced_requests += 1
    return sorted(grouped.values(), key=lambda s: s.cost_usd, reverse=True)


class CostTracker:
    """Accumulates LLM usage for one tracked scope (typically one execution
    team's subgraph run — see track_cost()). Calls to the same agent within
    one scope (e.g. a rework pass re-running an analyst) accumulate into a
    single AgentCostEntry rather than producing duplicates, since callers
    care about "what did this team cost", not a call-by-call log — for
    that, see the module-level global call log (record_call() also appends
    there, independent of any scope).

    Mutated via record_call()/record_retry()/record_web_search() rather than
    directly — those are the module-level functions LazyAgent.run and the
    search orchestrator actually call, so this class never needs importing
    outside this module and track_cost()'s caller."""

    def __init__(self) -> None:
        self._entries: dict[str, AgentCostEntry] = {}
        self._calls: list[CallLogEntry] = []
        self.web_search_calls = 0

    def record_call(self, agent_name: str, model: str, input_tokens: int, output_tokens: int, call_log: CallLogEntry) -> None:
        entry = self._entries.setdefault(agent_name, AgentCostEntry(agent=agent_name, model=model))
        entry.requests += 1
        entry.input_tokens += input_tokens
        entry.output_tokens += output_tokens
        entry.cost_usd += call_log.cost_usd
        if not call_log.priced:
            entry.unpriced_requests += 1
        self._calls.append(call_log)

    def record_retry(self, agent_name: str, model: str) -> None:
        entry = self._entries.setdefault(agent_name, AgentCostEntry(agent=agent_name, model=model))
        entry.retries += 1

    def record_web_search(self, count: int = 1) -> None:
        self.web_search_calls += count

    def to_report(self, label: str) -> CostReport:
        entries = sorted(self._entries.values(), key=lambda e: e.cost_usd, reverse=True)
        requests = sum(e.requests for e in entries)
        retries = sum(e.retries for e in entries)
        input_tokens = sum(e.input_tokens for e in entries)
        output_tokens = sum(e.output_tokens for e in entries)
        llm_cost = sum(e.cost_usd for e in entries)
        unpriced = sum(e.unpriced_requests for e in entries)

        summary = f"{requests} request(s), {input_tokens + output_tokens:,} tokens, ${llm_cost:.4f}"
        if retries:
            summary += f", {retries} retry(ies)"
        if unpriced:
            summary += f", {unpriced} unpriced call(s)"
        if self.web_search_calls:
            summary += f", {self.web_search_calls} web search call(s) (not priced)"

        return CostReport(
            label=label,
            entries=entries,
            by_model=_group_by_model(self._calls),
            web_search_calls=self.web_search_calls,
            requests=requests,
            retries=retries,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            llm_cost_usd=llm_cost,
            total_cost_usd=llm_cost,
            summary=summary,
        )


_current_tracker: ContextVar[CostTracker | None] = ContextVar("_current_tracker", default=None)
_current_scope_label: ContextVar[str] = ContextVar("_current_scope_label", default="")

# Independent of _current_tracker/track_cost() (which only scopes team-level
# reports and doesn't nest — see track_cost()'s docstring). This hook exists
# so a long-lived server handling multiple concurrent runs can get a live,
# per-run callback for every LLM call, without changing the CLI's
# process-global _GLOBAL_LOG/track_cost() semantics at all.
_current_run_hook: ContextVar["Callable[[CallLogEntry], None] | None"] = ContextVar("_current_run_hook", default=None)

# Persists for the whole process run, independent of any track_cost() scope
# — the "LangSmith-style, every model, every call" trace log. In-memory
# only (matches config.py's InMemorySaver — nothing here needs to survive a
# process restart); use export_global_log() to persist a run's data.
_GLOBAL_LOG: list[CallLogEntry] = []


@contextmanager
def track_cost(label: str = ""):
    """Scopes cost tracking to the wrapped block — see nodes/execution_nodes.py,
    where each team's subgraph.ainvoke() call is wrapped in one of these so
    every agent call inside that team's own graph (including any of its
    internal rework passes) records into the same CostTracker.

    Uses a ContextVar rather than threading a tracker through every node's
    state, so no state schema needs a cost-tracking field to make this work.
    A ContextVar set here is still visible to concurrent child tasks spawned
    inside the block (asyncio copies the current context on task creation),
    and since what's shared is a reference to one mutable CostTracker, calls
    made from parallel LangGraph nodes all correctly accumulate into it.

    Not nestable in a way that separates inner from outer — an agent call
    made while a track_cost() scope is already active from an outer caller
    always records into the innermost active tracker only (contextvars.set
    shadows, doesn't stack), which matches how this is actually used: one
    scope per team, never scopes nested inside each other. Every call is
    also appended to the global log regardless of scope nesting.
    """

    tracker = CostTracker()
    tracker_token = _current_tracker.set(tracker)
    label_token = _current_scope_label.set(label)
    try:
        yield tracker
    finally:
        _current_tracker.reset(tracker_token)
        _current_scope_label.reset(label_token)


@contextmanager
def run_cost_hook(callback: "Callable[[CallLogEntry], None]"):
    """Scopes a per-run callback, invoked with every CallLogEntry recorded
    while active (see record_call()) — e.g. server/runs.py uses this to push
    live 'cost' SSE events for one run. Same ContextVar propagation as
    track_cost(): child asyncio tasks spawned inside the block inherit it,
    so calls made deep inside a team's own subgraph still reach the hook."""

    token = _current_run_hook.set(callback)
    try:
        yield
    finally:
        _current_run_hook.reset(token)


def record_call(agent_name: str, model: str, input_tokens: int, output_tokens: int, is_retry_attempt: bool = False) -> None:
    cost_usd, priced = _price(model, input_tokens, output_tokens)
    provider, _ = _litellm_model_key(model)

    call_log = CallLogEntry(
        timestamp=datetime.now(timezone.utc).isoformat(),
        scope=_current_scope_label.get(),
        agent=agent_name,
        provider=provider,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost_usd,
        priced=priced,
        is_retry=is_retry_attempt,
    )
    _GLOBAL_LOG.append(call_log)

    tracker = _current_tracker.get()
    if tracker is not None:
        tracker.record_call(agent_name, model, input_tokens, output_tokens, call_log)

    hook = _current_run_hook.get()
    if hook is not None:
        hook(call_log)


def record_retry(agent_name: str, model: str) -> None:
    tracker = _current_tracker.get()
    if tracker is not None:
        tracker.record_retry(agent_name, model)


def record_web_search(count: int = 1) -> None:
    tracker = _current_tracker.get()
    if tracker is not None:
        tracker.record_web_search(count)


def get_global_log() -> list[CallLogEntry]:
    """Every LLM call made this process run, in order — the raw trace
    behind global_summary()."""

    return list(_GLOBAL_LOG)


def global_summary() -> GlobalCostSummary:
    """The whole run, grouped by model — 'cost tracking for every model'
    independent of team/agent boundaries."""

    by_model = _group_by_model(_GLOBAL_LOG)
    total_requests = sum(m.requests for m in by_model)
    total_cost = sum(m.cost_usd for m in by_model)
    unpriced_models = [m.model for m in by_model if m.unpriced_requests]
    total_retries = sum(1 for c in _GLOBAL_LOG if c.is_retry)

    summary = f"{total_requests} request(s) across {len(by_model)} model(s), ${total_cost:.4f}"
    if unpriced_models:
        summary += f" ({len(unpriced_models)} model(s) unpriced — real total is higher)"

    return GlobalCostSummary(
        by_model=by_model,
        total_requests=total_requests,
        total_retries=total_retries,
        total_cost_usd=total_cost,
        unpriced_models=unpriced_models,
        summary=summary,
    )


def export_global_log(path: str | Path) -> None:
    """Writes the full per-call trace log to a JSON file for later
    inspection — the closest equivalent this self-contained tracker has to
    pulling up a run in LangSmith."""

    Path(path).write_text(
        json.dumps([entry.model_dump() for entry in _GLOBAL_LOG], indent=2),
        encoding="utf-8",
    )


def reset_global_log() -> None:
    """Clears the global log — call at the start of a fresh top-level run if
    the process is long-lived (e.g. a server) and you don't want one run's
    calls bleeding into the next run's summary."""

    _GLOBAL_LOG.clear()
