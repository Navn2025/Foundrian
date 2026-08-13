from typing import TypedDict

from models.business_plan import BusinessPlan
from models.business_team import (
    BusinessAnalysisBrief,
    BusinessModelAnalysis,
    BusinessReview,
    CompanyAnalysis,
    CompetitorAnalysis,
    CustomerAnalysis,
    FinancialAnalysis,
    MarketAnalysis,
    RiskAnalysis,
    StrategyAnalysis,
    SWOTReport,
)
from models.deep_research import DiscoveryReport


class BusinessManagerState(TypedDict):
    # Input from the Supervisor, via execution_graph's business_manager_node
    objective: str
    discovery_report: DiscoveryReport | None

    # Orchestrator
    brief: BusinessAnalysisBrief | None

    # Layer 1 — parallel, each reads only the brief + Discovery Report
    market_analysis: MarketAnalysis | None
    company_analysis: CompanyAnalysis | None
    competitor_analysis: CompetitorAnalysis | None

    # Layer 2 — parallel, each depends on all of layer 1
    customer_analysis: CustomerAnalysis | None
    financial_analysis: FinancialAnalysis | None

    # Sequential chain from here on
    swot: SWOTReport | None
    business_model_analysis: BusinessModelAnalysis | None
    strategy_analysis: StrategyAnalysis | None
    risk_analysis: RiskAnalysis | None
    review: BusinessReview | None

    # Final output — surfaced back to execution_graph as "business_plan"
    business_plan: BusinessPlan | None
