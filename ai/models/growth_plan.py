from pydantic import BaseModel, Field


class GrowthPlan(BaseModel):
    """The Growth Manager team's final report — the state it maintains:
    growth goals, target audience, brand, acquisition channels, campaigns,
    metrics, experiments, budget, and overall growth strategy."""

    growth_goals: list[str] = Field(default_factory=list)
    target_audience: str = Field(description="A substantive multi-paragraph treatment of who growth is targeting and why — not a one-liner.")
    brand_summary: str = Field(default="", description="A substantive multi-paragraph treatment of the brand, from the Branding Analysis — not a one-liner.")
    acquisition_channels: list[str] = Field(default_factory=list, description="From Marketing/Paid Acquisition/Social Media, prioritized.")
    key_campaigns: list[str] = Field(default_factory=list)
    content_plan: list[str] = Field(default_factory=list, description="From the Content Analysis.")
    launch_plan: list[str] = Field(default_factory=list, description="Pre-launch, launch, and post-launch actions, condensed from the Launch Strategy — stays condensed, not expanded into prose.")
    key_metrics: list[str] = Field(default_factory=list, description="From Growth Analytics — the funnel and metrics to track.")
    experiments: list[str] = Field(default_factory=list, description="From the Experimentation Analysis.")
    budget_notes: str = Field(default="", description="A substantive multi-paragraph budget allocation treatment, consistent with the Finance Report — not a one-liner.")
    growth_strategy: str = Field(description="A substantive multi-paragraph treatment of the overall growth strategy in prose — how the channels/campaigns/content work together as one strategy, not a one-liner.")
    summary: str = Field(description="A thorough summary of the growth plan, at least 150-250 words — not a one-liner.")
