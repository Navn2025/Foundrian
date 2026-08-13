from typing import Literal

from pydantic import BaseModel, Field

# Every stage the Growth Review can send back for a targeted rework — see
# route_review in nodes/growth_team_nodes.py, which maps each of these
# directly to a graph node name.
GrowthStageName = Literal[
    "growth_research",
    "branding",
    "marketing",
    "seo",
    "content",
    "paid_acquisition",
    "social_media",
    "email_crm",
    "launch_strategy",
    "growth_analytics",
    "experimentation",
]


class GrowthBrief(BaseModel):
    """Orchestrator output — focuses every downstream growth agent on the
    Supervisor's specific objective and what the Business/Product/Finance/
    Engineering reports actually established, instead of a generic pass
    over the Discovery Report."""

    growth_goals: list[str] = Field(default_factory=list, description="What growth should achieve for this objective.")
    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically investigate or build for this objective.")
    key_questions: list[str] = Field(default_factory=list, description="Open growth questions each agent should try to answer.")
    priority_notes: str = Field(default="", description="Any framing the team needs before starting (e.g. a budget or feasibility constraint from an upstream report).")


class GrowthResearch(BaseModel):
    """Growth Research output — consolidates the Discovery Report and the
    Business/Product/Finance/Engineering reports into the grounding every
    downstream agent builds on. Because Branding, Marketing, and SEO run in
    parallel and never see each other's output, any assumption they need to
    share must be stated here."""

    target_audience_signals: list[str] = Field(default_factory=list, description="Evidence about who the target audience is, from the upstream reports.")
    competitive_signals: list[str] = Field(default_factory=list, description="Competitor-related signals relevant to growth positioning.")
    market_signals: list[str] = Field(default_factory=list, description="Market/industry trends relevant to growth strategy.")
    budget_signals: list[str] = Field(default_factory=list, description="Budget or funding constraints from the Finance Report that growth must operate within.")
    key_assumptions: list[str] = Field(default_factory=list, description="Assumptions Branding, Marketing, and SEO should share so their outputs stay consistent with each other.")
    summary: str = Field(description="Short summary of the research grounding.")


class BrandingAnalysis(BaseModel):
    """Brand strategy, not visual asset generation — logo/SVG production
    needs a real generation tool this pipeline doesn't have, so this stays
    at the level of direction a design agent or human would execute
    against."""

    positioning: str = Field(description="Who the brand is for and how it's positioned against alternatives.")
    personality: list[str] = Field(default_factory=list, description="Brand personality traits, e.g. 'smart', 'friendly', 'modern'.")
    voice: str = Field(description="How the brand speaks — tone and style of language.")
    value_proposition: str = Field(description="The core value proposition in one line.")
    tagline: str = Field(default="", description="A candidate tagline.")
    messaging_pillars: list[str] = Field(default_factory=list, description="The core messages the brand repeats across channels.")
    color_direction: str = Field(default="", description="Color direction in words (e.g. 'warm, energetic, high-contrast') — not hex codes or generated assets.")
    typography_direction: str = Field(default="", description="Typography direction in words (e.g. 'clean, modern sans-serif') — not a rendered asset.")
    guidelines: list[str] = Field(default_factory=list, description="Brand dos and don'ts for anyone producing content or assets.")
    summary: str = Field(description="Short summary of the brand strategy.")


class ChannelRecommendation(BaseModel):
    channel: str = Field(description="e.g. Instagram, YouTube, LinkedIn, Google Search, Campus events.")
    priority: str = Field(description="e.g. Low, Medium, High.")
    rationale: str = Field(default="", description="Why this priority for this channel.")


class MarketingAnalysis(BaseModel):
    target_audience: str = Field(description="Who marketing is targeting, grounded in the Growth Research.")
    channels: list[ChannelRecommendation] = Field(default_factory=list)
    campaigns: list[str] = Field(default_factory=list, description="Campaign concepts to run.")
    content_strategy: str = Field(default="", description="High-level content approach — the Content Agent executes against this.")
    advertising_strategy: str = Field(default="", description="High-level paid approach — the Paid Acquisition Agent executes against this.")
    influencer_strategy: str = Field(default="")
    partnership_strategy: str = Field(default="")
    community_strategy: str = Field(default="")
    summary: str = Field(description="Short summary of the marketing strategy.")


class TopicCluster(BaseModel):
    topic: str = Field(description="The pillar topic, e.g. 'Productivity'.")
    subtopics: list[str] = Field(default_factory=list, description="Cluster subtopics, e.g. 'Student productivity', 'AI study planner'.")


class SEOAnalysis(BaseModel):
    keyword_research: list[str] = Field(default_factory=list, description="Target keywords.")
    search_intent_notes: str = Field(default="", description="What searchers are actually looking for behind the target keywords.")
    topic_clusters: list[TopicCluster] = Field(default_factory=list)
    on_page_seo: list[str] = Field(default_factory=list)
    technical_seo: list[str] = Field(default_factory=list)
    internal_linking_strategy: str = Field(default="")
    backlink_strategy: str = Field(default="")
    competitor_seo_notes: list[str] = Field(default_factory=list)
    programmatic_seo_opportunities: list[str] = Field(default_factory=list, description="Templated/scaled content opportunities, if any fit this product.")
    summary: str = Field(description="Short summary of the SEO strategy.")


class ContentAnalysis(BaseModel):
    """Consumes Branding's tone/voice/messaging directly so output stays
    consistent, and Marketing's/SEO's strategy so content actually serves
    the channels and keywords chosen upstream."""

    blog_posts: list[str] = Field(default_factory=list, description="Blog post topics/titles.")
    social_posts: list[str] = Field(default_factory=list, description="Social post concepts.")
    youtube_scripts: list[str] = Field(default_factory=list, description="Video script concepts.")
    landing_page_copy: str = Field(default="", description="Core landing page messaging.")
    email_campaigns: list[str] = Field(default_factory=list, description="Email campaign concepts — the Email/CRM Agent turns these into sequences.")
    ad_copy: list[str] = Field(default_factory=list, description="Ad copy concepts — the Paid Acquisition Agent uses these.")
    product_announcements: list[str] = Field(default_factory=list)
    case_studies: list[str] = Field(default_factory=list)
    brand_consistency_notes: str = Field(default="", description="How this content applies Branding's voice and messaging pillars.")
    summary: str = Field(description="Short summary of the content plan.")


class PaidCampaign(BaseModel):
    platform: str = Field(description="e.g. Google Ads, Meta Ads, YouTube Ads, LinkedIn Ads.")
    budget: str = Field(default="", description="Budget allocation for this campaign.")
    target_audience: str = Field(default="")
    expected_cac: str = Field(default="", description="Expected customer acquisition cost.")
    rationale: str = Field(default="")


class PaidAcquisitionAnalysis(BaseModel):
    campaigns: list[PaidCampaign] = Field(default_factory=list)
    budget_allocation_strategy: str = Field(default="", description="How budget shifts between campaigns based on CAC/ROAS, e.g. toward the lower-CAC campaign.")
    overall_cac_target: str = Field(default="")
    overall_roas_target: str = Field(default="")
    summary: str = Field(description="Short summary of the paid acquisition strategy.")


class SocialMediaAnalysis(BaseModel):
    platforms: list[str] = Field(default_factory=list)
    content_calendar_notes: str = Field(default="", description="Cadence and structure of the content calendar.")
    posting_strategy: str = Field(default="")
    engagement_strategy: str = Field(default="")
    trend_opportunities: list[str] = Field(default_factory=list)
    community_growth_strategy: str = Field(default="")
    summary: str = Field(description="Short summary of the social media strategy.")


class EmailCRMAnalysis(BaseModel):
    """Retention, not just acquisition — the welcome-through-churn-
    prevention lifecycle."""

    welcome_sequence: list[str] = Field(default_factory=list)
    onboarding_flow: list[str] = Field(default_factory=list)
    activation_campaigns: list[str] = Field(default_factory=list, description="Campaigns aimed at users who signed up but haven't activated.")
    re_engagement_campaigns: list[str] = Field(default_factory=list, description="Campaigns aimed at inactive users.")
    retention_campaigns: list[str] = Field(default_factory=list)
    churn_prevention_strategy: str = Field(default="")
    summary: str = Field(description="Short summary of the email/CRM strategy.")


class LaunchStrategyAnalysis(BaseModel):
    """Combines Content, Paid Acquisition, Social Media, and Email/CRM (and
    transitively Branding/Marketing/SEO via Content) into a phased plan."""

    pre_launch: list[str] = Field(default_factory=list, description="e.g. landing page, waitlist, SEO content, social teasers.")
    launch: list[str] = Field(default_factory=list, description="e.g. Product Hunt, social campaign, paid ads, influencers, email.")
    post_launch: list[str] = Field(default_factory=list, description="e.g. retargeting, content, referral, retention.")
    summary: str = Field(description="Short summary of the launch strategy.")


class FunnelStage(BaseModel):
    stage: str = Field(description="e.g. Visitors, Signups, Activated, Retained, Paying.")
    target_metric: str = Field(description="What's measured at this stage, e.g. 'signup conversion rate'.")
    target_value: str = Field(description="The target value/benchmark for this stage — an estimate to track against, not a claimed measurement, since the product hasn't launched yet.")


class GrowthAnalyticsAnalysis(BaseModel):
    """Defines the funnel and metrics the team will track once live — this
    is a measurement PLAN, not real usage data, since the product hasn't
    launched. Never report a funnel/metric value as if it were observed."""

    funnel_stages: list[FunnelStage] = Field(default_factory=list, description="The funnel from first touch to paying customer, each with a target to track against.")
    key_metrics: list[str] = Field(default_factory=list, description="Metrics to track: conversion rate, activation rate, retention, churn, CAC, LTV, ARPU, MRR, ARR — with target/benchmark values where estimable.")
    north_star_metric: str = Field(description="The single metric that best captures whether the product is actually growing.")
    measurement_plan: str = Field(default="", description="How and where these will actually be tracked once live (analytics tooling, instrumentation).")
    summary: str = Field(description="Short summary of the analytics plan.")


class Experiment(BaseModel):
    problem: str = Field(description="The bottleneck this experiment addresses, grounded in the Growth Analytics funnel.")
    hypothesis: str = Field(description="What change is expected to fix the bottleneck, and why.")
    variant_a: str = Field(description="Control.")
    variant_b: str = Field(description="Treatment.")
    success_metric: str = Field(description="The metric from Growth Analytics this experiment moves.")
    expected_impact: str = Field(default="", description="Expected direction/magnitude of impact.")


class ExperimentationAnalysis(BaseModel):
    """Turns Growth Analytics's funnel into an actual test loop: bottleneck
    -> hypothesis -> experiment -> measure -> decide."""

    experiments: list[Experiment] = Field(default_factory=list)
    experimentation_process: str = Field(default="", description="How the team should run this loop on an ongoing basis.")
    summary: str = Field(description="Short summary of the experimentation plan.")


class GrowthReview(BaseModel):
    """Last check before the Growth Report is written. A FAIL names the
    single stage most responsible so the pipeline can re-run only that
    agent — see should_rework in nodes/growth_team_nodes.py — instead of
    restarting the whole chain."""

    verdict: Literal["PASS", "FAIL"]
    failed_stage: GrowthStageName | None = Field(default=None, description="The single stage to re-run. Required when verdict is FAIL, must be omitted/null when verdict is PASS.")
    issues: list[str] = Field(default_factory=list, description="Concrete problems to fix. Empty when verdict is PASS.")
    summary: str = Field(description="Short summary of the review.")
