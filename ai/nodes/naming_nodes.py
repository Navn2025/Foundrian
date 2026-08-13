import re

from langgraph.types import interrupt

from agents.registry import name_router_agent, name_validation_agent, naming_agent
from models.deep_research import SearchQuery
from search.orchestrator import SearchOrchestrator
from search.providers import ExaSearchProvider, TavilySearchProvider
from states.startup_state import StartupState

# Bounds the ask_startup_name -> validate -> ask_satisfaction loop so a
# founder who keeps rejecting names can never loop forever — same
# convention as requirements_nodes.py's MAX_CLARIFICATION_ROUNDS.
MAX_NAMING_ROUNDS = 5

_YES_WORDS = {"yes", "y", "yeah", "yep", "sure", "correct", "great", "perfect", "good", "ok", "okay", "love it"}

# module-level singleton — same construction as nodes/deep_research_nodes.py,
# so caching/rate-limits are shared across calls rather than rebuilt per node
_orchestrator = SearchOrchestrator([TavilySearchProvider(), ExaSearchProvider()])


def _clean(text: object) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _parse_yes_no(answer: object) -> bool:
    normalized = _clean(answer).lower().rstrip("?. !")
    return normalized in _YES_WORDS or normalized.startswith("y")


def _naming_context(state: StartupState) -> str:
    parts = []

    req = state.get("requirements")
    if req is not None:
        parts.append(f"Domain: {req.domain}\nProblem: {req.problem_statement}\nTarget Users: {req.target_users}")

    enhanced = state.get("enhanced_prompt")
    if enhanced is not None:
        eq = enhanced.enhanced_query
        parts.append(f"Objective: {eq.objective}\nCore Features: {', '.join(eq.core_features)}")

    if not parts:
        parts.append(f"Startup idea (raw): {state.get('user_input', '')}")

    rejected = state.get("rejected_names") or []
    if rejected:
        parts.append(f"Already rejected by the founder — do not repeat or reword these: {', '.join(rejected)}")

    return "\n\n".join(parts)


async def ask_startup_name(state: StartupState) -> StartupState:
    # interrupt() re-runs this node from the top on resume, so every write
    # belongs after it — see requirements_nodes.py's ask_question.
    answer = interrupt(
        "What would you like to name your startup? "
        "If you'd like me to suggest names instead, just say so."
    )

    # Model-routed, not regex/keyword-matched — a fixed pattern list kept
    # missing real phrasings (confirmed live: "Suggest names for me" slipped
    # through whole and became the literal startup name). See
    # models/naming.py's NameAnswer and prompts/naming.py's
    # NAME_ROUTING_AGENT_PROMPT.
    result = await name_router_agent.run(_clean(answer))
    parsed = result.output

    state["startup_name_candidate"] = None if parsed.wants_suggestions else parsed.candidate_name
    return state


def route_naming_answer(state: StartupState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state."""

    return "validate_name" if state.get("startup_name_candidate") else "naming_agent"


async def naming_agent_node(state: StartupState) -> dict:
    result = await naming_agent.run(_naming_context(state))
    suggestions = result.output

    # A schema-valid but empty shortlist is possible (candidates has no
    # minimum length) — fall back rather than send None into validation;
    # the founder will naturally reject a placeholder and loop again.
    top = suggestions.candidates[0].name if suggestions.candidates else "Untitled Startup"

    return {"name_candidates": suggestions, "startup_name_candidate": top}


async def validate_name_node(state: StartupState) -> dict:
    name = state["startup_name_candidate"]

    queries = [
        SearchQuery(query=f'"{name}" startup', reason="Check for an existing startup using this name.", priority=1),
        SearchQuery(query=f'"{name}" company', reason="Check for an existing company using this name.", priority=1),
    ]
    results = await _orchestrator.search(queries, max_results_per_provider=5)

    results_block = "\n\n".join(
        f"[{i}] {r.title}\nURL: {r.url}\n{r.snippet}" for i, r in enumerate(results, start=1)
    ) or "No search results were returned."

    result = await name_validation_agent.run(f"Candidate Name: {name}\n\nSearch Results:\n{results_block}")

    return {"name_validation": result.output}


def ask_satisfaction_node(state: StartupState) -> dict:
    name = state["startup_name_candidate"]
    validation = state.get("name_validation")
    rounds = state.get("naming_rounds", 0)

    status_line = f"Validation: {validation.status} — {validation.summary}" if validation else "Validation: not available."

    # interrupt() re-runs this node from the top on resume — every write
    # belongs after it, same convention as ask_startup_name above.
    answer = interrupt(f'How about "{name}"?\n{status_line}\nAre you happy with this name? (yes/no)')

    # A forced acceptance past MAX_NAMING_ROUNDS proceeds with whatever
    # candidate is on the table rather than looping forever — same
    # philosophy as every MAX_REWORKS cap elsewhere in this codebase.
    satisfied = _parse_yes_no(answer) or rounds >= MAX_NAMING_ROUNDS

    if satisfied:
        return {"startup_name": name}

    return {}


def route_satisfaction(state: StartupState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state."""

    return "research" if state.get("startup_name") else "reject_and_retry"


def reject_and_retry_node(state: StartupState) -> dict:
    name = state.get("startup_name_candidate")
    rejected = list(state.get("rejected_names") or [])
    if name and name not in rejected:
        rejected.append(name)

    return {
        "rejected_names": rejected,
        "startup_name_candidate": None,
        "naming_rounds": state.get("naming_rounds", 0) + 1,
    }
