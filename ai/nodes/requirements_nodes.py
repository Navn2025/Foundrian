import json
import re

from langgraph.types import interrupt

from agents.registry import enhancer_agent, startup_agent, update_agent
from models.requirements import Requirements
from states.startup_state import StartupState

# Which fields are mandatory is decided here, in code — never by the model.
# The text is only a fallback: it is used when the model did not supply a
# usable question for that field.
REQUIRED_REQUIREMENT_QUESTIONS = {
    "domain": "What industry or domain does your startup belong to?",
    "problem_statement": "What specific problem does your startup solve?",
    "target_users": "Who are your target users?",
    "location": "Where will this startup primarily operate?",
    "budget": "What is your estimated development budget?",
    "timeline": "What is your expected timeline for development?",
    "business_model": "What is your proposed business model?",
    "platform": "What platform will this be built on?",
}

# hard stop, so a model that keeps returning junk can never loop forever
MAX_CLARIFICATION_ROUNDS = 12

# things models have actually emitted instead of a real question
_PLACEHOLDER_QUESTIONS = {"string", "n/a", "na", "none", "null", "unknown", "todo"}

_SCORE_FIELDS = (
    "domain",
    "problem_statement",
    "target_users",
    "location",
    "budget",
    "timeline",
    "business_model",
    "platform",
    "features",
    "constraints",
)

_DOMAIN_KEYWORDS = {
    "healthcare": "Healthcare",
    "doctor": "Healthcare",
    "medical": "Healthcare",
    "clinic": "Healthcare",
    "telehealth": "Healthcare",
    "telemedicine": "Healthcare",
    "education": "Education",
    "school": "Education",
    "student": "Education",
    "finance": "Finance",
    "payment": "Finance",
    "bank": "Finance",
    "agriculture": "Agriculture",
    "farm": "Agriculture",
    "e-commerce": "E-commerce",
    "ecommerce": "E-commerce",
    "cybersecurity": "Cybersecurity",
    "legal": "LegalTech",
    "hr": "HRTech",
    "productivity": "Productivity",
}

_PLATFORM_KEYWORDS = {
    "mobile": "Mobile",
    "app": "Mobile",
    "web": "Web",
    "website": "Web",
    "api": "API",
    "browser extension": "Browser Extension",
    "desktop": "Desktop",
    "saas": "SaaS",
    "agent": "AI Agent",
}


def _usable_question(value: object) -> str:
    """Return the model's question, or "" if it can't be shown to a user."""
    text = str(value or "").strip()

    if len(text) < 8:
        return ""

    normalized = text.lower().rstrip("?. ")
    if normalized in _PLACEHOLDER_QUESTIONS or normalized.replace(" ", "").startswith("question"):
        return ""

    return text


def find_missing_requirements(
    req: Requirements,
    proposed: dict[str, str] | None = None,
) -> dict[str, str] | None:
    """Which fields are still missing is computed from the actual field values,
    so the set is guaranteed to shrink every round. The wording of each question
    comes from the model (`proposed`) whenever it supplied a usable one — it has
    seen the startup idea and can ask something specific — and falls back to the
    static default otherwise."""

    proposed = proposed or {}

    missing = {}
    for field, fallback_question in REQUIRED_REQUIREMENT_QUESTIONS.items():
        if str(getattr(req, field)).strip():
            continue
        # keys outside REQUIRED_REQUIREMENT_QUESTIONS are ignored by construction,
        # so a hallucinated entry like "readiness_score" can never reach interrupt()
        missing[field] = _usable_question(proposed.get(field)) or fallback_question

    return missing or None


def _completion_ratio(req: Requirements) -> float:
    completed = 0

    for field in _SCORE_FIELDS:
        value = getattr(req, field)
        if isinstance(value, list):
            if value:
                completed += 1
            continue

        if str(value).strip():
            completed += 1

    return completed / len(_SCORE_FIELDS)


def _refresh_scores(req: Requirements) -> None:
    ratio = _completion_ratio(req)
    req.requirements_confidence = round(ratio, 2)
    req.readiness_score = int(round(ratio * 100))


def _extract_domain(text: str) -> str:
    lowered = text.lower()
    for keyword, domain in _DOMAIN_KEYWORDS.items():
        if keyword in lowered:
            return domain
    return ""


def _extract_platform(text: str) -> str:
    lowered = text.lower()
    for keyword, platform in _PLATFORM_KEYWORDS.items():
        if keyword in lowered:
            return platform
    return ""


def _extract_target_users(text: str) -> str:
    lowered = text.lower()

    if "village" in lowered or "villages" in lowered or "rural" in lowered:
        return "Village residents"

    if "student" in lowered:
        return "Students"

    if "patient" in lowered:
        return "Patients"

    if "business" in lowered or "company" in lowered:
        return "Businesses"

    return ""


def _extract_location(text: str) -> str:
    lowered = text.lower()
    if "village" in lowered or "villages" in lowered:
        return "Villages"
    if "rural" in lowered:
        return "Rural areas"
    return ""


def _extract_problem_statement(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^i\s+want\s+to\s+build\s+", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^build\s+", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip().rstrip(".")

    if not cleaned:
        return ""

    if cleaned[0].islower():
        cleaned = cleaned[0].upper() + cleaned[1:]

    return cleaned if cleaned.endswith(".") else f"{cleaned}."


def _extract_requirements(user_input: str) -> Requirements:
    text = user_input.strip()
    req = Requirements()

    req.domain = _extract_domain(text)
    req.problem_statement = _extract_problem_statement(text)
    req.target_users = _extract_target_users(text)
    req.location = _extract_location(text)
    req.platform = _extract_platform(text)

    # Keep the first pass conservative: only populate what we can infer with
    # high confidence, and let clarification gather the rest.
    req.features = []
    req.constraints = []

    _refresh_scores(req)
    req.missing_information = find_missing_requirements(req)
    return req


async def understand_requirements(state: StartupState) -> StartupState:
    try:
        result = await startup_agent.run(state["user_input"])
        req = result.output
    except Exception:
        # Model unavailable/erroring must not crash the conversation — fall
        # back to deterministic keyword extraction and let clarification
        # fill in the rest.
        req = _extract_requirements(state["user_input"])

    _refresh_scores(req)
    req.missing_information = find_missing_requirements(req, req.missing_information)

    state["requirements"] = req
    return state


def ask_question(state: StartupState) -> StartupState:
    req = state["requirements"]

    if not req.missing_information:
        return state

    field, question = next(iter(req.missing_information.items()))

    # interrupt() re-runs this node from the top on resume, so every write
    # belongs after it — anything above would execute twice per answer
    answer = interrupt(question)

    state["current_field"] = field
    state["current_question"] = question
    state["latest_answer"] = answer

    return state


def check_missing_information(state: StartupState):
    """Pure router. Conditional-edge functions must not mutate state —
    LangGraph only persists what a *node* returns, so any write here would
    silently vanish on the next checkpoint round-trip."""

    if state["requirements"].missing_information:
        return "ask_question"

    return "enhance_prompt"


async def update_requirements(state: StartupState) -> StartupState:
    previous = state["requirements"]
    field = state["current_field"]
    answer = state["latest_answer"]

    try:
        prompt = json.dumps({
            "requirements": previous.model_dump(),
            "current_field": field,
            "user_answer": answer,
        })
        result = await update_agent.run(prompt)
        updated = result.output

        # A malformed response must never erase what was already collected —
        # the model has returned an all-blank object before, which reset
        # every field and restarted the whole questionnaire.
        for name in REQUIRED_REQUIREMENT_QUESTIONS:
            if not str(getattr(updated, name)).strip() and getattr(previous, name):
                setattr(updated, name, getattr(previous, name))

        for name in ("features", "constraints"):
            if not getattr(updated, name) and getattr(previous, name):
                setattr(updated, name, getattr(previous, name))

        # The field just asked about must reflect the user's actual answer,
        # otherwise the same question comes back around forever.
        if field in REQUIRED_REQUIREMENT_QUESTIONS and not str(getattr(updated, field)).strip():
            setattr(updated, field, answer)
    except Exception:
        # Model unavailable/erroring must not crash the conversation — apply
        # the answer deterministically instead.
        updated = previous.model_copy(deep=True)

        if field in REQUIRED_REQUIREMENT_QUESTIONS:
            setattr(updated, field, str(answer).strip())
        elif field and hasattr(updated, field):
            setattr(updated, field, answer)

    # Prefer this round's wording, but fall back to the questions already
    # generated for the idea, so a dropped key doesn't silently downgrade a
    # tailored question back to the static default.
    proposed = {
        **(previous.missing_information or {}),
        **(updated.missing_information or {}),
    }

    updated.missing_information = find_missing_requirements(updated, proposed)
    _refresh_scores(updated)
    state["requirements"] = updated

    return state


async def enhance_prompt(state: StartupState) -> StartupState:
    try:
        result = await enhancer_agent.run(state["requirements"].model_dump_json())
        state["enhanced_prompt"] = result.output
    except Exception:
        # If the model fails, keep the workflow moving with a deterministic
        # fallback instead of crashing the whole conversation.
        req = state["requirements"]
        from models.enhanced_prompt import EnhancedPrompt, EnhancedQuery
        from models.intent import Intent

        state["enhanced_prompt"] = EnhancedPrompt(
            normalized_query=req.problem_statement or req.domain or state["user_input"],
            enhanced_query=EnhancedQuery(
                objective=req.problem_statement or state["user_input"],
                problem_statement=req.problem_statement,
                target_users=req.target_users,
                platform=req.platform or None,
                business_model=req.business_model or None,
                budget=req.budget or None,
                timeline=req.timeline or None,
                core_features=req.features,
                constraints=req.constraints,
            ),
            detailed_prompt=req.problem_statement or state["user_input"],
            language="en",
            keywords=[],
            entities=[],
            related_domains=[],
            intent=Intent.BUILD_STARTUP,
            complexity="complex" if req.domain == "Healthcare" else "moderate",
            ambiguities=[],
            assumptions=[],
        )

    return state
