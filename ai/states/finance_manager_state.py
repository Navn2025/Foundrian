from typing import TypedDict

from models.business_plan import BusinessPlan
from models.deep_research import DiscoveryReport
from models.engineering_plan import EngineeringPlan
from models.finance_plan import FinancePlan
from models.finance_team import (
    CashFlowAnalysis,
    CostAnalysis,
    FinanceBrief,
    FinanceResearchBrief,
    FinanceReview,
    FinanceRiskAnalysis,
    FinancialModel,
    FundingAnalysis,
    PricingAnalysis,
    ProfitabilityAnalysis,
    RevenueAnalysis,
)


class FinanceManagerState(TypedDict):
    # Input from the Supervisor, via execution_graph's finance_team_node
    objective: str
    discovery_report: DiscoveryReport | None
    business_plan: BusinessPlan | None
    engineering_plan: EngineeringPlan | None

    # Orchestrator
    brief: FinanceBrief | None

    # Finance Research — consolidates business model + tech stack grounding
    research_brief: FinanceResearchBrief | None

    # Layer 1 — parallel, each reads only the brief + research brief
    cost_analysis: CostAnalysis | None
    revenue_analysis: RevenueAnalysis | None
    pricing_analysis: PricingAnalysis | None

    # Financial Model — synthesizes layer 1; re-run on rework
    financial_model: FinancialModel | None

    # Layer 2 — parallel, each depends on the Financial Model
    cash_flow_analysis: CashFlowAnalysis | None
    funding_analysis: FundingAnalysis | None
    profitability_analysis: ProfitabilityAnalysis | None

    # Sequential chain from here on
    risk_analysis: FinanceRiskAnalysis | None
    review: FinanceReview | None

    # Bounds the review -> rework -> financial model loop
    rework_count: int

    # Final output — surfaced back to execution_graph as "finance_plan"
    finance_plan: FinancePlan | None
