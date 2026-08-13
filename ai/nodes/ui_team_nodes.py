import re

from langgraph.types import interrupt

from agents.registry import (
    accessibility_agent,
    asset_manager_agent,
    html_generator_agent,
    responsive_agent,
    suggest_design_changes_agent,
    ui_assembly_agent,
    ui_designer_agent,
    ui_orchestrator_agent,
    ui_report_agent,
    ui_review_agent,
    ui_specification_agent,
    ux_planner_agent,
)
from nodes.execution_nodes import find_selection
from nodes.supervisor_nodes import format_discovery_report
from states.ui_manager_state import UIManagerState

# Bounds each approval loop so a founder who keeps rejecting can never loop
# forever — past this many rounds, the pipeline proceeds with whatever's on
# the table, same safety-valve philosophy as nodes/naming_nodes.py's
# MAX_NAMING_ROUNDS.
MAX_APPROVAL_ROUNDS = 5

# Hard stop for the internal UI Review's targeted rework loop — same
# convention as every other team's MAX_REWORKS (e.g. product_team_nodes.py).
MAX_REWORKS = 2

# Maps UIReview.failed_stage directly to the graph node that re-runs just
# that agent — see should_rework below.
_REWORK_TARGETS = {
    "ux_planner": "rework_ux_planner",
    "ui_specification": "rework_ui_specification",
    "ui_designer": "rework_ui_designer",
    "asset_manager": "rework_asset_manager",
    "ui_assembly": "rework_ui_assembly",
    "html_generator": "rework_html_generator",
    "responsive": "rework_responsive",
    "accessibility": "rework_accessibility",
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


def _clean(text: object) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _parse_yes_no(answer: object) -> bool:
    """Decided in code, not by a model — same convention as
    nodes/naming_nodes.py's _parse_yes_no and requirements_nodes.py's
    philosophy generally."""

    normalized = _clean(answer).lower().rstrip("?. !")
    yes_words = {"yes", "y", "yeah", "yep", "sure", "correct", "approve", "approved", "great", "perfect", "good", "ok", "okay", "love it"}
    return normalized in yes_words or normalized.startswith("y")


def _looks_like_html(markup: str) -> bool:
    """Deterministic check, not trusted to the model — a schema-valid
    string field doesn't guarantee well-formed HTML. HTML5 isn't valid XML
    (unclosed <br>, <img>, etc. are legal), so this is a best-effort
    structural check, not a real parse: case-insensitive doctype at the
    start plus a closing </html> tag somewhere. Same "check deterministically
    after generation" philosophy as the old _is_valid_svg, just not the
    same XML-parser mechanics — those don't apply to HTML5."""

    normalized = markup.strip().lower()
    return normalized.startswith("<!doctype html") and "</html>" in normalized


def _build_input(
    state: UIManagerState,
    upstream: dict | None = None,
    include_context: bool = True,
) -> str:
    parts = [f"Objective:\n{state.get('objective') or ''}"]

    # Only included where a node's own prompt actually grounds in it
    # directly — everything downstream of the UX Plan already receives what
    # matters via the upstream artifacts that were themselves grounded in
    # it, so re-sending the full Discovery/Product Report to every node
    # would be pure duplication, not additional information.
    if include_context:
        parts += [
            "",
            "Discovery Report:",
            format_discovery_report(state.get("discovery_report")),
            "",
            "Product Report:",
            _json(state.get("product_plan")),
        ]

    brief = state.get("brief")
    if brief is not None:
        parts += ["", "UI Brief:", _json(brief)]

    for label, value in (upstream or {}).items():
        if value is not None:
            parts += ["", f"{label}:", _json(value)]

    # Present only on a targeted rework pass — the router only ever
    # dispatches here because the last UI Review's failed_stage named this
    # exact stage. Also read by ui_report_node as plain synthesis input
    # (same dual-use convention as nodes/product_team_nodes.py's
    # _build_input).
    review = state.get("review")
    if review is not None:
        parts += [
            "",
            "Prior UI Review (you are being re-run to address this — fix exactly what it flagged):",
            _json(review),
        ]

    return "\n".join(parts)


async def orchestrator_node(state: UIManagerState) -> dict:
    selection = find_selection(state.get("execution_plan"), "ui_manager")
    if selection is None:
        return {"objective": None}

    prompt = f"""Objective:
{selection.objective}

Discovery Report:
{format_discovery_report(state.get('discovery_report'))}

Product Report:
{_json(state.get('product_plan'))}"""

    result = await ui_orchestrator_agent.run(prompt)
    return {"objective": selection.objective, "brief": result.output}


def route_after_orchestrator(state: UIManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state.

    UI Manager wasn't selected by the Supervisor for this run when
    objective is unset — same "None plan, do nothing" outcome as every
    other team's wrapper function returns early, just expressed as an
    in-graph route since this team has no wrapper (see
    states/ui_manager_state.py's docstring)."""

    return "ux_planner" if state.get("objective") else "skip"


def skip_node(state: UIManagerState) -> dict:
    return {"ui_plan": None}


async def ux_planner_node(state: UIManagerState) -> dict:
    result = await ux_planner_agent.run(_build_input(state))
    return {"ux_plan": result.output}


def ask_ui_specification(state: UIManagerState) -> dict:
    answer = interrupt(
        "Great, the UX plan is ready! Now tell me about your visual "
        "preferences — theme, colors, style, typography, animation, "
        "reference sites, brand guidelines, target devices. Or say 'no "
        "preference' and I'll make reasonable choices."
    )
    return {"ui_specification_raw": _clean(answer)}


async def ui_specification_agent_node(state: UIManagerState) -> dict:
    # Narrower than _build_input on purpose — UI_SPECIFICATION_AGENT_PROMPT
    # asks only for the founder's raw answer, not the full Objective/
    # Discovery/Product context every other stage gets.
    parts = [f"Founder's Answer:\n{state.get('ui_specification_raw', '')}"]

    review = state.get("review")
    if review is not None:
        parts.append(
            "\nPrior UI Review (you are being re-run to address this — "
            f"fix exactly what it flagged):\n{_json(review)}"
        )

    result = await ui_specification_agent.run("\n".join(parts))
    return {"ui_specification": result.output}


async def ui_designer_node(state: UIManagerState) -> dict:
    upstream = {
        "UX Plan": state.get("ux_plan"),
        "UI Specification": state.get("ui_specification"),
    }

    change_request = state.get("design_change_request")
    if change_request is not None:
        upstream["Requested Changes"] = change_request

    result = await ui_designer_agent.run(_build_input(state, upstream, include_context=False))
    return {"ui_design": result.output}


def ask_design_approval(state: UIManagerState) -> dict:
    design = state["ui_design"]
    rounds = state.get("design_rounds", 0)

    answer = interrupt(
        f"Here's the proposed design system:\n{design.summary}\n"
        "Do you approve it? If not, describe what you'd like changed."
    )

    approved = _parse_yes_no(answer) or rounds >= MAX_APPROVAL_ROUNDS
    return {"design_feedback": None if approved else _clean(answer)}


def route_design_approval(state: UIManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information."""

    return "suggest_design_changes" if state.get("design_feedback") else "ask_assets"


async def suggest_design_changes_node(state: UIManagerState) -> dict:
    upstream = {"Current UI Design": state.get("ui_design")}
    prompt = _build_input(state, upstream, include_context=False)
    prompt += f"\n\nFounder Feedback:\n{state.get('design_feedback')}"

    result = await suggest_design_changes_agent.run(prompt)
    return {
        "design_change_request": result.output,
        "design_rounds": state.get("design_rounds", 0) + 1,
    }


def ask_assets(state: UIManagerState) -> dict:
    answer = interrupt(
        "Almost there — describe any other brand assets you have (images, "
        "icons, fonts, illustrations, an existing logo), or say 'none' if "
        "you don't have any yet."
    )
    return {"asset_input": _clean(answer)}


async def asset_manager_node(state: UIManagerState) -> dict:
    upstream = {"UI Design": state.get("ui_design")}
    prompt = _build_input(state, upstream, include_context=False)
    prompt += f"\n\nFounder's Asset Description:\n{state.get('asset_input', '')}"

    result = await asset_manager_agent.run(prompt)
    return {"asset_manifest": result.output}


async def ui_assembly_node(state: UIManagerState) -> dict:
    upstream = {
        "UX Plan": state.get("ux_plan"),
        "UI Design": state.get("ui_design"),
        "Asset Manifest": state.get("asset_manifest"),
    }
    result = await ui_assembly_agent.run(_build_input(state, upstream, include_context=False))
    return {"ui_assembly": result.output}


async def html_generator_node(state: UIManagerState) -> dict:
    upstream = {
        "UX Plan": state.get("ux_plan"),
        "UI Design": state.get("ui_design"),
        "Asset Manifest": state.get("asset_manifest"),
        "UI Assembly": state.get("ui_assembly"),
    }
    result = await html_generator_agent.run(_build_input(state, upstream, include_context=False))
    pages = [page.model_copy(update={"is_valid": _looks_like_html(page.html)}) for page in result.output.pages]
    return {"rendered_pages": pages}


def _rendered_pages_summary(state: UIManagerState) -> str:
    """Screen + filename only, not the full HTML — used where a node needs
    to know what pages exist without bloating its prompt with raw markup
    it doesn't act on (see _full_chain_upstream). responsive_node/
    accessibility_node get the full pages instead, since they genuinely
    need to inspect the real markup/CSS."""

    pages = state.get("rendered_pages") or []
    if not pages:
        return "Not available."
    return "\n".join(f"- {page.screen}: {page.filename}" for page in pages)


async def responsive_node(state: UIManagerState) -> dict:
    upstream = {
        "UI Assembly": state.get("ui_assembly"),
        "UI Design": state.get("ui_design"),
        "Rendered Pages": state.get("rendered_pages"),
    }
    result = await responsive_agent.run(_build_input(state, upstream, include_context=False))
    return {"responsive_review": result.output}


async def accessibility_node(state: UIManagerState) -> dict:
    upstream = {
        "UI Assembly": state.get("ui_assembly"),
        "UI Design": state.get("ui_design"),
        "Rendered Pages": state.get("rendered_pages"),
    }
    result = await accessibility_agent.run(_build_input(state, upstream, include_context=False))
    return {"accessibility_review": result.output}


def _full_chain_upstream(state: UIManagerState) -> dict:
    return {
        "UX Plan": state.get("ux_plan"),
        "UI Specification": state.get("ui_specification"),
        "UI Design": state.get("ui_design"),
        "Asset Manifest": state.get("asset_manifest"),
        "UI Assembly": state.get("ui_assembly"),
        "Rendered Pages": _rendered_pages_summary(state),
        "Responsive Review": state.get("responsive_review"),
        "Accessibility Review": state.get("accessibility_review"),
    }


async def ui_review_node(state: UIManagerState) -> dict:
    result = await ui_review_agent.run(_build_input(state, _full_chain_upstream(state), include_context=False))
    return {"review": result.output}


def should_rework(state: UIManagerState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information.

    Dispatches straight to whichever single agent the Review named as at
    fault — see _REWORK_TARGETS. That agent re-runs, then control returns
    directly to ui_review (not through the rest of the chain), so a weak
    Accessibility pass doesn't force the whole team to redo their work.
    """

    review = state.get("review")
    rework_count = state.get("rework_count", 0)

    if review is None or review.verdict != "FAIL" or rework_count >= MAX_REWORKS:
        return "ui_report"

    return _REWORK_TARGETS.get(review.failed_stage, "ui_report")


async def _rework(node_fn, state: UIManagerState) -> dict:
    """Runs the target stage's own node function (so it acts on the Prior
    UI Review already present in state via _build_input) and bumps the
    counter that bounds the loop."""

    result = await node_fn(state)
    result["rework_count"] = state.get("rework_count", 0) + 1
    return result


async def rework_ux_planner_node(state: UIManagerState) -> dict:
    return await _rework(ux_planner_node, state)


async def rework_ui_specification_node(state: UIManagerState) -> dict:
    return await _rework(ui_specification_agent_node, state)


async def rework_ui_designer_node(state: UIManagerState) -> dict:
    return await _rework(ui_designer_node, state)


async def rework_asset_manager_node(state: UIManagerState) -> dict:
    return await _rework(asset_manager_node, state)


async def rework_ui_assembly_node(state: UIManagerState) -> dict:
    return await _rework(ui_assembly_node, state)


async def rework_html_generator_node(state: UIManagerState) -> dict:
    return await _rework(html_generator_node, state)


async def rework_responsive_node(state: UIManagerState) -> dict:
    return await _rework(responsive_node, state)


async def rework_accessibility_node(state: UIManagerState) -> dict:
    return await _rework(accessibility_node, state)


async def ui_report_node(state: UIManagerState) -> dict:
    # The Review is already appended automatically by _build_input when
    # present, so it isn't repeated here in upstream — same convention as
    # nodes/product_team_nodes.py's product_report_node.
    result = await ui_report_agent.run(_build_input(state, _full_chain_upstream(state), include_context=False))
    return {"ui_plan": result.output}
