from pydantic import BaseModel, Field


class SWOTAnalysis(BaseModel):
    strengths: list[str] = Field(default_factory=list, description="Internal strengths supporting this startup.")
    weaknesses: list[str] = Field(default_factory=list, description="Internal weaknesses or gaps.")
    opportunities: list[str] = Field(default_factory=list, description="External opportunities to exploit.")
    threats: list[str] = Field(default_factory=list, description="External threats to watch for.")


class BusinessPlan(BaseModel):
    """The Business Manager team's final report. business_model and summary
    are read directly by the Finance Team (nodes/finance_team_nodes.py) —
    keep their names and meaning stable even as other fields are added."""

    market_overview: str = Field(default="", description="A substantive multi-paragraph treatment of market size and growth, from the Market Analysis — several hundred words, not a one-liner.")
    customer_insights: str = Field(default="", description="A substantive multi-paragraph treatment of who the customer is and what they need, from the Customer Analysis — several hundred words, not a one-liner.")
    market_positioning: str = Field(description="A substantive multi-paragraph treatment of how this startup should position itself in the market — several hundred words, not a one-liner.")
    competitive_strategy: str = Field(description="A substantive multi-paragraph treatment of the strategy for competing against the identified competitors — several hundred words, not a one-liner.")
    swot: SWOTAnalysis = Field(default_factory=SWOTAnalysis, description="SWOT analysis grounded in the discovery report — each point should carry its evidence inline.")
    business_model: str = Field(description="Recommended business/revenue model, kept to one concise line — the Finance Team reads this field directly.")
    financial_overview: str = Field(default="", description="A substantive multi-paragraph treatment of the Financial Analysis's key figures (margins, CAC/LTV, break-even) in prose — several hundred words, not a one-liner.")
    go_to_market_strategy: str = Field(description="A substantive multi-paragraph treatment of how the startup should reach its first customers — several hundred words, not a one-liner.")
    risks: list[str] = Field(default_factory=list, description="The most significant risks, from the Risk Analysis.")
    recommendations: list[str] = Field(default_factory=list, description="Concrete next actions.")
    conclusion: str = Field(default="", description="A substantive multi-paragraph overall verdict on whether and how to proceed — several hundred words, not a one-liner.")
    summary: str = Field(description="A thorough executive-style summary of the business strategy, at least 150-250 words — not a one-liner.")
