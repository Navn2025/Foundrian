from typing import Literal

from pydantic import BaseModel, Field

# Every stage the UI Review can send back for a targeted rework — see
# should_rework in nodes/ui_team_nodes.py, which maps each of these
# directly to a graph node name.
UIStageName = Literal[
    "ux_planner",
    "ui_specification",
    "ui_designer",
    "asset_manager",
    "ui_assembly",
    "html_generator",
    "responsive",
    "accessibility",
]


class UIBrief(BaseModel):
    """Orchestrator output — focuses every downstream UI agent on the
    Supervisor's specific objective instead of a generic pass over the
    Product Report."""

    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically design for this objective.")
    key_questions: list[str] = Field(default_factory=list, description="Open UX/design questions each agent should try to answer.")
    priority_notes: str = Field(default="", description="Any framing the team needs before starting (e.g. a platform or accessibility constraint).")


class ScreenFlow(BaseModel):
    screen: str = Field(description="Screen/page name.")
    purpose: str = Field(description="What this screen is for.")
    leads_to: list[str] = Field(default_factory=list, description="Names of screens a user can navigate to from here.")


class UXPlan(BaseModel):
    screens: list[str] = Field(default_factory=list, description="Every screen/page this product needs.")
    user_flows: list[ScreenFlow] = Field(default_factory=list)
    information_architecture: list[str] = Field(default_factory=list, description="Navigation structure — how screens are grouped and reached.")
    key_interactions: list[str] = Field(default_factory=list, description="The critical interactions a user performs.")
    summary: str = Field(description="Short summary of the UX plan.")


class ChangeRequest(BaseModel):
    """Shared by both approval loops' "suggest changes" agents. Built from
    the prior artifact + the user's raw rejection feedback — the revised
    agent folds this in to revise the existing artifact, never regenerating
    from scratch."""

    changes: list[str] = Field(default_factory=list, description="Specific, concrete changes to make — never vague ('improve the design').")
    rationale: str = Field(default="", description="Why these changes address the user's feedback.")


class UISpecification(BaseModel):
    """Structured output of the interactive UI Specification collector —
    turns the founder's free-text preferences into fields the UI Designer
    can act on directly instead of re-interpreting prose every time."""

    theme: str = Field(default="", description="e.g. 'dark', 'light', 'auto'.")
    style: str = Field(default="", description="e.g. 'minimal', 'playful', 'corporate', 'bold'.")
    primary_color: str = Field(default="")
    secondary_color: str = Field(default="")
    border_radius: str = Field(default="", description="e.g. 'sharp', 'medium', 'very rounded'.")
    animation_level: str = Field(default="", description="e.g. 'none', 'subtle', 'expressive'.")
    typography_preference: str = Field(default="")
    reference_sites: list[str] = Field(default_factory=list, description="Sites/products the founder wants this to feel like.")
    brand_guidelines: str = Field(default="", description="Any existing brand guidelines to follow.")
    target_devices: list[str] = Field(default_factory=list, description="e.g. 'desktop', 'mobile', 'tablet'.")
    summary: str = Field(description="Short summary of the specification.")


class ColorToken(BaseModel):
    name: str = Field(description="e.g. 'primary', 'surface', 'danger'.")
    value: str = Field(description="e.g. a hex code or color description.")
    usage: str = Field(default="", description="Where this token is used.")


class UIDesign(BaseModel):
    """The full design system — expanded beyond just colors so the
    Engineering Team can consume it directly."""

    color_system: list[ColorToken] = Field(default_factory=list)
    typography: list[str] = Field(default_factory=list, description="Type scale and font choices.")
    theme: str = Field(default="", description="Consistent with the UI Specification's theme.")
    spacing_scale: list[str] = Field(default_factory=list)
    grid_system: str = Field(default="")
    border_radius_scale: list[str] = Field(default_factory=list)
    shadows: list[str] = Field(default_factory=list)
    icon_style: str = Field(default="")
    components: list[str] = Field(default_factory=list, description="Reusable components this design system defines.")
    component_states: list[str] = Field(default_factory=list, description="e.g. 'Button: default/hover/active/disabled'.")
    design_tokens_summary: str = Field(default="", description="How the tokens above compose into a coherent system.")
    summary: str = Field(description="Short summary of the design system.")


class AssetItem(BaseModel):
    type: str = Field(description="e.g. 'logo', 'image', 'icon', 'font', 'illustration'.")
    description: str = Field(description="What this asset is.")
    used_in: list[str] = Field(default_factory=list, description="Which components/screens use this asset.")


class AssetManifest(BaseModel):
    assets: list[AssetItem] = Field(default_factory=list, description="Grounded in what the founder actually provided/described — never invent an asset that wasn't mentioned.")
    gaps: list[str] = Field(default_factory=list, description="Assets the design needs but the founder didn't provide.")
    summary: str = Field(description="Short summary of the asset manifest.")


class UIAssembly(BaseModel):
    """How the UX Plan's screens, UI Design, and Asset Manifest combine into
    one coherent screen-by-screen spec — the synthesis step before the real
    HTML pages get generated from it."""

    screens: list[str] = Field(default_factory=list)
    assembly_notes: list[str] = Field(default_factory=list, description="Per-screen notes on how layout + design system + assets come together.")
    summary: str = Field(description="Short summary of the assembly.")


class RenderedPage(BaseModel):
    """One real, renderable HTML document — unlike every other model in
    this file (those describe a design; this one *is* one), same "real
    artifact" exception the old generated logo used to get. is_valid is set
    deterministically after generation in nodes/ui_team_nodes.py's
    _looks_like_html, not trusted to the model — a schema-valid string
    field doesn't by itself guarantee well-formed HTML."""

    screen: str = Field(description="Must match a screen name from the UX Plan.")
    filename: str = Field(description="Lowercase, hyphen-separated, unique '.html' filename. The primary/landing screen must use 'index.html'. Every in-page navigation link must reference another page's exact filename.")
    html: str = Field(description="A complete, self-contained HTML5 document: <!DOCTYPE html>, <html>, a <head> with an inline <style> implementing the UI Design's tokens as CSS, and a <body> with real semantic markup for this screen. No external references (fonts, images, stylesheets, scripts) — everything inline.")
    is_valid: bool = Field(default=False, description="Set deterministically after generation, not by the model.")


class RenderedPages(BaseModel):
    pages: list[RenderedPage] = Field(default_factory=list)
    notes: str = Field(default="", description="Anything notable about the generated pages, e.g. a screen that couldn't be fully realized from the design system.")


class ResponsiveReview(BaseModel):
    desktop_notes: list[str] = Field(default_factory=list)
    tablet_notes: list[str] = Field(default_factory=list)
    mobile_notes: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list, description="Concrete responsive problems — overflow, broken grids, bad scaling, touch targets.")
    summary: str = Field(description="Short summary of the responsive review.")


class AccessibilityReview(BaseModel):
    contrast_notes: list[str] = Field(default_factory=list)
    keyboard_navigation_notes: list[str] = Field(default_factory=list)
    aria_labeling_notes: list[str] = Field(default_factory=list)
    touch_target_notes: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    summary: str = Field(description="Short summary of the accessibility review.")


class UIReview(BaseModel):
    """Last check before the UI Report is written. A FAIL names the single
    stage most responsible so the pipeline can re-run only that agent — see
    should_rework in nodes/ui_team_nodes.py — instead of restarting the
    whole chain."""

    verdict: Literal["PASS", "FAIL"]
    failed_stage: UIStageName | None = Field(default=None, description="The single stage to re-run. Required when verdict is FAIL, must be omitted/null when verdict is PASS.")
    issues: list[str] = Field(default_factory=list, description="Concrete problems to fix. Empty when verdict is PASS.")
    summary: str = Field(description="Short summary of the review.")
