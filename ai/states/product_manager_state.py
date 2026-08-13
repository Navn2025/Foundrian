from typing import TypedDict

from models.deep_research import DiscoveryReport
from models.product_plan import ProductPlan
from models.product_team import (
    MVPScope,
    PRD,
    PrioritizationPlan,
    ProductBrief,
    ProductCompetitorAnalysis,
    ProductRequirementAnalysis,
    ProductResearch,
    ProductReview,
    ProductRoadmap,
    UserStorySet,
    UXAnalysis,
)


class ProductManagerState(TypedDict):
    # Input from the Supervisor, via execution_graph's product_manager_node
    objective: str
    discovery_report: DiscoveryReport | None

    # Orchestrator
    brief: ProductBrief | None

    # Product Research — grounds the three parallel analysts below
    research: ProductResearch | None

    # Layer 1 — parallel, each reads only the brief + research
    requirement_analysis: ProductRequirementAnalysis | None
    ux_analysis: UXAnalysis | None
    competitor_analysis: ProductCompetitorAnalysis | None

    # PRD — synthesizes layer 1; re-run on rework
    prd: PRD | None

    # Layer 2 — parallel, each depends on the PRD
    user_stories: UserStorySet | None
    mvp_scope: MVPScope | None

    # Sequential chain from here on
    roadmap: ProductRoadmap | None
    prioritization: PrioritizationPlan | None
    review: ProductReview | None

    # Bounds the review -> rework -> prd loop
    rework_count: int

    # Final output — surfaced back to execution_graph as "product_plan"
    product_plan: ProductPlan | None
