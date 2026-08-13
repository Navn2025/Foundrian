from typing import TypedDict

from models.market_research import MarketResearchReport
from models.research_plan import ResearchPlan


class MarketResearchState(TypedDict):
    # Input
    research_plan: ResearchPlan

    # Output
    market_report: MarketResearchReport | None
