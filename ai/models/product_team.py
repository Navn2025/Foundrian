from typing import Literal

from pydantic import BaseModel, Field

from models.product_plan import RoadmapPhase, UserStory

# Every stage the Product Review can send back for a targeted rework — see
# route_review in nodes/product_team_nodes.py, which maps each of these
# directly to a graph node name.
ProductStageName = Literal[
    "product_research",
    "requirement_agent",
    "ux_analyst",
    "competitor_analyst",
    "prd_agent",
    "user_story_agent",
    "mvp_agent",
    "roadmap_agent",
    "prioritization_agent",
]


class ProductBrief(BaseModel):
    """Orchestrator output — focuses every downstream product agent on the
    Supervisor's specific objective instead of a generic pass over the
    Discovery Report."""

    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically investigate or build for this objective.")
    key_questions: list[str] = Field(default_factory=list, description="Open product questions each agent should try to answer.")
    priority_notes: str = Field(default="", description="Any framing the team needs before starting.")


class ProductResearch(BaseModel):
    """Product Research output — consolidates the Discovery Report into the
    grounding every downstream analyst builds on. Because Requirement, UX,
    and Competitor agents run in parallel and never see each other's output,
    any assumption they need to share must be stated here."""

    user_signals: list[str] = Field(default_factory=list, description="Evidence about target users and their needs from the Discovery Report.")
    market_signals: list[str] = Field(default_factory=list, description="Market/industry trends relevant to product scoping.")
    competitive_signals: list[str] = Field(default_factory=list, description="Competitor-related signals relevant to product scoping.")
    key_assumptions: list[str] = Field(default_factory=list, description="Assumptions Requirement, UX, and Competitor agents should share so their outputs stay consistent with each other.")
    summary: str = Field(description="Short summary of the research grounding.")


class ProductRequirementItem(BaseModel):
    id: str = Field(description="e.g. FR-01, NFR-01 — stable so downstream agents (User Story, Review) can reference it.")
    description: str


class ProductRequirementAnalysis(BaseModel):
    functional_requirements: list[ProductRequirementItem] = Field(default_factory=list, description="IDs prefixed FR-.")
    non_functional_requirements: list[ProductRequirementItem] = Field(default_factory=list, description="IDs prefixed NFR-.")
    constraints: list[str] = Field(default_factory=list, description="Hard constraints from the Discovery Report (regulatory, budget, timeline, environment).")
    dependencies: list[str] = Field(default_factory=list, description="External or internal dependencies implied by the requirements (third-party APIs, other teams' outputs, data sources).")
    assumptions: list[str] = Field(default_factory=list, description="Assumptions made to fill gaps the input left open.")
    summary: str = Field(description="Short summary of the requirement analysis.")


class UXPersona(BaseModel):
    role: str = Field(description="The user role, e.g. 'community health worker'.")
    goals: list[str] = Field(default_factory=list)
    pain_points: list[str] = Field(default_factory=list)


class UXAnalysis(BaseModel):
    personas: list[UXPersona] = Field(default_factory=list, description="Representative user personas grounded in the Product Research's user signals.")
    key_user_flows: list[str] = Field(default_factory=list, description="The critical flows a user takes through the product.")
    usability_requirements: list[str] = Field(default_factory=list, description="UX constraints the design must satisfy (e.g. low-literacy, low-bandwidth).")
    summary: str = Field(description="Short summary of the UX analysis.")


class ProductCompetitorProfile(BaseModel):
    name: str = Field(description="Competitor name.")
    product_strengths: list[str] = Field(default_factory=list)
    product_gaps: list[str] = Field(default_factory=list, description="Where this competitor's product falls short.")


class ProductCompetitorAnalysis(BaseModel):
    competitors: list[ProductCompetitorProfile] = Field(default_factory=list, description="Product-level profiles of the competitors named in the Discovery Report.")
    differentiation_opportunities: list[str] = Field(default_factory=list, description="Where this product can differentiate on capability, not just price or marketing.")
    summary: str = Field(description="Short summary of the competitive product landscape.")


class PRD(BaseModel):
    """Product Requirements Document — synthesizes Requirement, UX, and
    Competitor analyses into the single spec everything downstream builds
    against."""

    problem_statement: str = Field(description="The problem this product solves, grounded in the upstream analyses.")
    objectives: list[str] = Field(default_factory=list, description="What the product must achieve.")
    functional_requirements: list[str] = Field(default_factory=list)
    non_functional_requirements: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list, description="What this product explicitly will not do.")
    success_metrics: list[str] = Field(default_factory=list, description="How success will be measured.")
    summary: str = Field(description="Short summary of the PRD.")


class UserStorySet(BaseModel):
    user_stories: list[UserStory] = Field(default_factory=list, description="User stories grounded in the PRD.")
    summary: str = Field(description="Short summary of the user stories.")


class MVPScope(BaseModel):
    """MoSCoW classification of the PRD's requirements — the MVP is
    must_have + should_have, not a single flat feature list."""

    must_have: list[str] = Field(default_factory=list, description="Required to test the core value proposition at all.")
    should_have: list[str] = Field(default_factory=list, description="Important but the MVP survives without them.")
    nice_to_have: list[str] = Field(default_factory=list, description="Worth doing eventually, not load-bearing.")
    not_now: list[str] = Field(default_factory=list, description="Explicitly deferred — a real PRD item that isn't happening yet.")
    rationale: str = Field(description="Why this classification, not a larger or smaller MVP.")
    summary: str = Field(description="Short summary of the MVP scope.")


class ProductRoadmap(BaseModel):
    phases: list[RoadmapPhase] = Field(default_factory=list, description="Phased roadmap starting from the MVP.")
    summary: str = Field(description="Short summary of the roadmap.")


class PrioritizedFeature(BaseModel):
    feature: str = Field(description="The feature or roadmap item.")
    value: int = Field(ge=1, le=5, description="Value/impact if built. 5 is highest.")
    effort: int = Field(ge=1, le=5, description="Effort to build. 5 is highest (most effort).")
    priority: int = Field(ge=1, le=5, description="Resulting priority. 1 is highest — should follow from value vs. effort, not be independent of it.")
    rationale: str = Field(description="Why this value/effort/priority, grounded in the PRD's success metrics or the Discovery Report.")


class PrioritizationPlan(BaseModel):
    framework: str = Field(default="Value vs. Effort", description="The prioritization framework used, e.g. RICE, MoSCoW, Kano, Value vs. Effort.")
    prioritized_features: list[PrioritizedFeature] = Field(default_factory=list)
    deprioritized_features: list[str] = Field(default_factory=list, description="Roadmap items explicitly deprioritized, and implicitly why.")
    summary: str = Field(description="Short summary of the prioritization.")


class ProductReview(BaseModel):
    """Last check before the Product Report is written. A REJECT names the
    single stage most responsible so the pipeline can re-run only that
    agent — see route_review in nodes/product_team_nodes.py — instead of
    restarting the whole chain."""

    verdict: Literal["APPROVE", "REJECT"]
    failed_stage: ProductStageName | None = Field(default=None, description="The single stage to re-run. Required when verdict is REJECT, must be omitted/null when verdict is APPROVE.")
    issues: list[str] = Field(default_factory=list, description="Concrete problems to fix. Empty when verdict is APPROVE.")
    summary: str = Field(description="Short summary of the review.")
