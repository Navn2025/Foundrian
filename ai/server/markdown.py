# Generic Pydantic-model -> markdown renderer for the team Plan downloads
# (see server/app.py's /download/{artifact} route). One generic renderer
# instead of seven bespoke per-team formatters — every Plan model
# (BusinessPlan, ProductPlan, EngineeringPlan, FinancePlan, GrowthPlan,
# InvestorPlan, UIPlan) is built from the same shapes (str, list[str],
# nested BaseModel, list[BaseModel]), so walking model_dump()'s plain
# dict/list/str structure covers all of them without per-model code.

from pydantic import BaseModel


def _title(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _scalar(value) -> str:
    if value is None:
        return "Not specified."
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _render_object(item: dict, indent: str) -> list[str]:
    """A nested object (e.g. one UserStory, one RoadmapPhase) as an indented
    bullet block — key: value per field, recursing into further nesting."""

    lines = []
    for key, value in item.items():
        label = _title(key)
        if isinstance(value, dict):
            lines.append(f"{indent}- **{label}:**")
            lines += _render_object(value, indent + "  ")
        elif isinstance(value, list) and any(isinstance(v, dict) for v in value):
            lines.append(f"{indent}- **{label}:**")
            for sub in value:
                lines += _render_object(sub, indent + "  ") if isinstance(sub, dict) else [f"{indent}  - {sub}"]
        elif isinstance(value, list):
            if value:
                lines.append(f"{indent}- **{label}:**")
                lines += [f"{indent}  - {v}" for v in value]
            else:
                lines.append(f"{indent}- **{label}:** None.")
        else:
            lines.append(f"{indent}- **{label}:** {_scalar(value)}")
    return lines


def _render_section(value) -> list[str]:
    if value in (None, "", [], {}):
        return ["*Not specified.*"]

    if isinstance(value, str):
        return [value]

    if isinstance(value, (int, float, bool)):
        return [_scalar(value)]

    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, dict):
                lines += _render_object(item, "")
                lines.append("")
            else:
                lines.append(f"- {item}")
        return lines

    if isinstance(value, dict):
        return _render_object(value, "")

    return [_scalar(value)]


def plan_to_markdown(title: str, plan: BaseModel) -> str:
    """Renders any team Plan model as a standalone markdown document — one
    `##` section per top-level field, in field-declaration order."""

    lines = [f"# {title}", ""]
    for key, value in plan.model_dump().items():
        lines.append(f"## {_title(key)}")
        lines.append("")
        lines += _render_section(value)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
