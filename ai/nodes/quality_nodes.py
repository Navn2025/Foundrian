from agents.registry import (
    business_plan_reviser_agent,
    consistency_checker_agent,
    engineering_plan_reviser_agent,
    finance_plan_reviser_agent,
    grounding_validator_agent,
    growth_plan_reviser_agent,
    investor_plan_reviser_agent,
    product_plan_reviser_agent,
    quality_reviewer_agent,
)
from models.quality import OutputValidationIssue, OutputValidationReport
from nodes.execution_nodes import find_selection
from nodes.supervisor_nodes import format_discovery_report
from states.quality_manager_state import QualityManagerState

# Hard stop so a Quality Reviewer that keeps sending a team back for rework
# can never loop forever — bounds THIS outer loop, counted independently via
# quality_rework_count (not any one team's own internal rework_count, which
# is already spent before its plan ever reaches this layer). Same convention
# as every team's own MAX_REWORKS (e.g. nodes/product_team_nodes.py).
MAX_REWORKS = 2

# Maps a QualityDecision.failed_team straight to the graph node that
# re-invokes that team's own subgraph — see should_rework below. Keys match
# nodes/execution_nodes.py's _TEAM_KEYWORDS exactly.
_REWORK_TARGETS = {
    "business_manager": "rework_business_manager",
    "product_manager": "rework_product_manager",
    "engineering_team": "rework_engineering_team",
    "finance_team": "rework_finance_team",
    "growth_manager": "rework_growth_manager",
    "investor_manager": "rework_investor_manager",
}

# (label, state key) per team — used to render every team's plan into a
# prompt and to look each one up by key. ui_manager is deliberately absent:
# it now runs AFTER Quality Review (see graphs/startup_graph.py), so
# ui_plan is always None at the point this runs — including it here would
# make output_validator_node flag a guaranteed false positive
# ("ui_manager was selected but produced no plan") on every single run.
_TEAM_LABELS = {
    "business_manager": ("Business Plan", "business_plan"),
    "product_manager": ("Product Plan", "product_plan"),
    "engineering_team": ("Engineering Plan", "engineering_plan"),
    "finance_team": ("Finance Plan", "finance_plan"),
    "growth_manager": ("Growth Plan", "growth_plan"),
    "investor_manager": ("Investor Plan", "investor_plan"),
}

# One plan-revision agent per team in _REWORK_TARGETS (ui_manager has no
# entry there either — see that dict's comment) — used by _quality_rework
# to patch just the flagged plan instead of rerunning the team's whole
# subgraph. See prompts/rework.py.
_PLAN_REVISERS = {
    "business_manager": business_plan_reviser_agent,
    "product_manager": product_plan_reviser_agent,
    "engineering_team": engineering_plan_reviser_agent,
    "finance_team": finance_plan_reviser_agent,
    "growth_manager": growth_plan_reviser_agent,
    "investor_manager": investor_plan_reviser_agent,
}


def _json(model) -> str:
    # Not every upstream value is a Pydantic model — e.g. finance_team_nodes
    # .finance_research_node deliberately passes plain strings (a single
    # field pulled off another team's plan). Crashed live on the assumption
    # every value had .model_dump_json(); str(model) is the same output
    # exclude_defaults=True would have produced for the plain-string case.
    if model is None:
        return "Not available."
    if hasattr(model, "model_dump_json"):
        return model.model_dump_json(exclude_defaults=True)
    return str(model)


def _plans_block(state: QualityManagerState) -> str:
    parts = []
    for team_key, (label, plan_key) in _TEAM_LABELS.items():
        parts += ["", f"{label} ({team_key}):", _json(state.get(plan_key))]
    return "\n".join(parts)


async def consistency_checker_node(state: QualityManagerState) -> dict:
    result = await consistency_checker_agent.run(f"Team Plans:\n{_plans_block(state)}")
    return {"consistency_report": result.output}


async def grounding_validator_node(state: QualityManagerState) -> dict:
    prompt = (
        f"Discovery Report:\n{format_discovery_report(state.get('discovery_report'))}\n\n"
        f"Team Plans:\n{_plans_block(state)}"
    )
    result = await grounding_validator_agent.run(prompt)
    return {"grounding_report": result.output}


def _check_plan_fields(team_key: str, plan) -> list[OutputValidationIssue]:
    """Team-specific structural completeness checks, designed off each Plan
    model's actual load-bearing fields (models/business_plan.py,
    product_plan.py, engineering_plan.py, finance_plan.py, growth_plan.py,
    investor_plan.py) — not a generic emptiness sweep."""

    issues: list[OutputValidationIssue] = []

    def flag(issue: str) -> None:
        issues.append(OutputValidationIssue(team=team_key, issue=issue))

    if not (plan.summary or "").strip():
        flag("summary is empty or whitespace-only.")

    if team_key == "business_manager":
        for field in ("market_positioning", "competitive_strategy", "business_model", "go_to_market_strategy"):
            if not (getattr(plan, field) or "").strip():
                flag(f"{field} is empty or whitespace-only.")
        if not plan.risks:
            flag("risks is empty.")
        if not plan.recommendations:
            flag("recommendations is empty.")

    elif team_key == "product_manager":
        if not plan.user_stories:
            flag("user_stories is empty.")
        if not plan.mvp_scope:
            flag("mvp_scope is empty.")
        if not plan.roadmap:
            flag("roadmap is empty.")

    elif team_key == "engineering_team":
        for field in ("architecture_overview", "database_design", "api_design"):
            if not (getattr(plan, field) or "").strip():
                flag(f"{field} is empty or whitespace-only.")
        if not plan.tech_stack:
            flag("tech_stack is empty.")
        if not plan.security_considerations:
            flag("security_considerations is empty.")

    elif team_key == "finance_team":
        if not plan.cost_model:
            flag("cost_model is empty.")
        for field in ("revenue_model", "pricing_strategy", "funding_requirements"):
            if not (getattr(plan, field) or "").strip():
                flag(f"{field} is empty or whitespace-only.")

    elif team_key == "growth_manager":
        if not plan.acquisition_channels:
            flag("acquisition_channels is empty.")
        if not plan.key_metrics:
            flag("key_metrics is empty.")
        if not (plan.growth_strategy or "").strip():
            flag("growth_strategy is empty or whitespace-only.")

    elif team_key == "investor_manager":
        for field in ("investment_readiness", "executive_summary"):
            if not (getattr(plan, field) or "").strip():
                flag(f"{field} is empty or whitespace-only.")
        if not plan.pitch_deck_highlights:
            flag("pitch_deck_highlights is empty.")

    return issues


def output_validator_node(state: QualityManagerState) -> dict:
    """Deterministic — not an LLM agent. pydantic-ai's structured outputs
    already guarantee schema validity, so there's no malformed-JSON case;
    this checks structural completeness instead. Runs as the shared fan-in
    point after consistency_checker and grounding_validator (see
    graphs/quality_manager_graph.py) purely so quality_decision always sees
    all three reports without a separate 3-way fan-in of its own."""

    execution_plan = state.get("execution_plan")
    issues: list[OutputValidationIssue] = []

    for team_key, (_, plan_key) in _TEAM_LABELS.items():
        selection = find_selection(execution_plan, team_key)
        plan = state.get(plan_key)

        if selection is not None and plan is None:
            issues.append(OutputValidationIssue(team=team_key, issue=f"{team_key} was selected in the execution plan but produced no plan."))
            continue

        if selection is None and plan is not None:
            issues.append(OutputValidationIssue(team=team_key, issue=f"{team_key} was not selected but a plan is present."))

        if plan is not None:
            issues.extend(_check_plan_fields(team_key, plan))

    summary = "All selected teams' plans passed structural checks." if not issues else f"{len(issues)} structural issue(s) found."
    return {"output_validation": OutputValidationReport(is_valid=not issues, issues=issues, summary=summary)}


async def quality_decision_node(state: QualityManagerState) -> dict:
    prompt = (
        f"Consistency Report:\n{_json(state.get('consistency_report'))}\n\n"
        f"Grounding Report:\n{_json(state.get('grounding_report'))}\n\n"
        f"Output Validation Report:\n{_json(state.get('output_validation'))}"
    )
    result = await quality_reviewer_agent.run(prompt)
    return {"quality_decision": result.output}


def should_rework(state: QualityManagerState) -> str:
    """Pure router — see product_team_nodes.py's should_rework for why
    conditional-edge functions must not mutate state."""

    decision = state.get("quality_decision")
    rework_count = state.get("quality_rework_count", 0)

    if decision is None or decision.verdict != "REVISION_NEEDED" or rework_count >= MAX_REWORKS:
        return "end"

    return _REWORK_TARGETS.get(decision.failed_team, "end")


def _feedback_text(team_key: str, state: QualityManagerState) -> str:
    """Everything the Quality layer found that specifically implicates this
    team, folded into one string that execution_nodes.py's team functions
    append to the Supervisor's own objective — so the team's own
    orchestrator/review loop actually sees and addresses it."""

    decision = state["quality_decision"]
    lines = [decision.summary] + [f"- {issue}" for issue in decision.issues]

    consistency = state.get("consistency_report")
    if consistency is not None:
        for c in consistency.contradictions:
            if team_key in (c.team_a, c.team_b):
                other = c.team_b if c.team_a == team_key else c.team_a
                lines.append(f"- Contradiction with {other}: {c.explanation}")

    grounding = state.get("grounding_report")
    if grounding is not None:
        for u in grounding.unsupported_claims:
            if u.team == team_key:
                lines.append(f"- Unsupported claim: {u.claim} ({u.reason})")

    validation = state.get("output_validation")
    if validation is not None:
        for i in validation.issues:
            if i.team == team_key:
                lines.append(f"- Structural issue: {i.issue}")

    return "\n".join(lines)


async def _quality_rework(team_key: str, state: QualityManagerState) -> dict:
    """Patches the target team's already-produced plan directly via its
    plan-revision agent (see _PLAN_REVISERS / prompts/rework.py), rather
    than re-invoking that team's own subgraph node function from
    nodes/execution_nodes.py — one LLM call instead of rerunning the whole
    10-14-agent pipeline for what's usually one flagged field. The plan
    already carries everything that pipeline produced, so the revision
    agent has what it needs without re-deriving it from scratch. Known
    limitation: does not cascade to downstream teams that already consumed
    the stale plan — same targeted-fix philosophy as every team's own
    internal rework loop."""

    label, plan_key = _TEAM_LABELS[team_key]
    reviser = _PLAN_REVISERS[team_key]
    feedback = _feedback_text(team_key, state)

    prompt = f"Current {label}:\n{_json(state.get(plan_key))}\n\nQuality Review feedback to address:\n{feedback}"
    result = await reviser.run(prompt)

    return {
        plan_key: result.output,
        "quality_rework_count": state.get("quality_rework_count", 0) + 1,
    }


async def rework_business_manager_node(state: QualityManagerState) -> dict:
    return await _quality_rework("business_manager", state)


async def rework_product_manager_node(state: QualityManagerState) -> dict:
    return await _quality_rework("product_manager", state)


async def rework_engineering_team_node(state: QualityManagerState) -> dict:
    return await _quality_rework("engineering_team", state)


async def rework_finance_team_node(state: QualityManagerState) -> dict:
    return await _quality_rework("finance_team", state)


async def rework_growth_manager_node(state: QualityManagerState) -> dict:
    return await _quality_rework("growth_manager", state)


async def rework_investor_manager_node(state: QualityManagerState) -> dict:
    return await _quality_rework("investor_manager", state)
