from typing import TypedDict

from models.business_plan import BusinessPlan
from models.deep_research import DiscoveryReport
from models.engineering_plan import EngineeringPlan
from models.finance_plan import FinancePlan
from models.growth_plan import GrowthPlan
from models.growth_team import (
    BrandingAnalysis,
    ContentAnalysis,
    EmailCRMAnalysis,
    ExperimentationAnalysis,
    GrowthAnalyticsAnalysis,
    GrowthBrief,
    GrowthResearch,
    GrowthReview,
    LaunchStrategyAnalysis,
    MarketingAnalysis,
    PaidAcquisitionAnalysis,
    SEOAnalysis,
    SocialMediaAnalysis,
)
from models.product_plan import ProductPlan


class GrowthManagerState(TypedDict):
    # Input from the Supervisor, via execution_graph's growth_manager_node —
    # Growth runs last, after Business/Product/Engineering/Finance, so all
    # four of their reports are available.
    objective: str
    discovery_report: DiscoveryReport | None
    business_plan: BusinessPlan | None
    product_plan: ProductPlan | None
    engineering_plan: EngineeringPlan | None
    finance_plan: FinancePlan | None

    # Orchestrator
    brief: GrowthBrief | None

    # Growth Research — grounds the three parallel analysts below
    research: GrowthResearch | None

    # Layer 1 — parallel, each reads only the brief + research
    branding: BrandingAnalysis | None
    marketing: MarketingAnalysis | None
    seo: SEOAnalysis | None

    # Content — synthesizes layer 1; re-run on rework
    content: ContentAnalysis | None

    # Layer 2 — parallel, each depends on Content
    paid_acquisition: PaidAcquisitionAnalysis | None
    social_media: SocialMediaAnalysis | None
    email_crm: EmailCRMAnalysis | None

    # Sequential chain from here on
    launch_strategy: LaunchStrategyAnalysis | None
    growth_analytics: GrowthAnalyticsAnalysis | None
    experimentation: ExperimentationAnalysis | None
    review: GrowthReview | None

    # Bounds the review -> rework loop
    rework_count: int

    # Final output — surfaced back to execution_graph as "growth_plan"
    growth_plan: GrowthPlan | None
