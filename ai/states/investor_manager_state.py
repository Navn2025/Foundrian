from typing import TypedDict

from models.business_plan import BusinessPlan
from models.deep_research import DiscoveryReport
from models.engineering_plan import EngineeringPlan
from models.finance_plan import FinancePlan
from models.growth_plan import GrowthPlan
from models.investor_plan import InvestorPlan
from models.investor_team import (
    CapTableAnalysis,
    DiligenceAnalysis,
    ExecutiveSummaryAnalysis,
    FundingStoryAnalysis,
    FundingStrategyAnalysis,
    InvestorBrief,
    InvestorQAAnalysis,
    InvestorResearch,
    InvestorReview,
    InvestorTargetAnalysis,
    PitchDeckAnalysis,
    TermSheetAnalysis,
    ValuationAnalysis,
)
from models.product_plan import ProductPlan


class InvestorManagerState(TypedDict):
    # Input from the Supervisor, via execution_graph's investor_manager_node
    # — Investor Manager runs last, after all five other teams, since it
    # consumes their reports directly.
    objective: str
    discovery_report: DiscoveryReport | None
    business_plan: BusinessPlan | None
    product_plan: ProductPlan | None
    engineering_plan: EngineeringPlan | None
    finance_plan: FinancePlan | None
    growth_plan: GrowthPlan | None

    # Orchestrator
    brief: InvestorBrief | None

    # Investor Research — grounds the three parallel analysts below
    research: InvestorResearch | None

    # Layer 1 — parallel, each reads only the brief + research
    investor_target: InvestorTargetAnalysis | None
    funding_strategy: FundingStrategyAnalysis | None
    valuation: ValuationAnalysis | None

    # Executive Summary — synthesizes layer 1; re-run on rework
    executive_summary: ExecutiveSummaryAnalysis | None

    # Layer 2 — parallel, each depends on Executive Summary
    pitch_deck: PitchDeckAnalysis | None
    funding_story: FundingStoryAnalysis | None

    # Sequential chain from here on
    investor_qa: InvestorQAAnalysis | None
    due_diligence: DiligenceAnalysis | None

    # Layer 3 — parallel, each depends on Due Diligence
    cap_table: CapTableAnalysis | None
    term_sheet: TermSheetAnalysis | None

    review: InvestorReview | None

    # Bounds the review -> rework loop
    rework_count: int

    # Final output — surfaced back to execution_graph as "investor_plan"
    investor_plan: InvestorPlan | None
