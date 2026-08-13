from pydantic import BaseModel, Field


class UIPlan(BaseModel):
    """The UI Manager team's final report — the presentation-layer output
    other teams (and eventually Frontend Manager's Requirement Reader) will
    read, same role as business_plan.py's BusinessPlan or growth_plan.py's
    GrowthPlan."""

    screens: list[str] = Field(default_factory=list, description="Every screen/page in the approved design.")
    design_system_summary: str = Field(default="", description="Colors, typography, and theme condensed into prose.")
    key_components: list[str] = Field(default_factory=list)
    accessibility_notes: list[str] = Field(default_factory=list)
    responsive_notes: list[str] = Field(default_factory=list)
    assets_needed: list[str] = Field(default_factory=list, description="Assets required but not yet provided.")
    open_gaps: list[str] = Field(default_factory=list, description="Anything unresolved when this report was written.")
    rendered_page_files: list[str] = Field(default_factory=list, description="Filenames of the generated static HTML pages, matching RenderedPage.filename — the actual HTML lives in the sibling rendered_pages state field, not duplicated here.")
    summary: str = Field(description="Short summary of the UI plan.")
