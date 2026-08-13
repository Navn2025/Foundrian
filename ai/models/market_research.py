from pydantic import BaseModel, Field


class MarketTrend(BaseModel):
    title: str = Field(
        description="Name of the market trend."
    )

    description: str = Field(
        description="Explanation of the trend."
    )


class MarketOpportunity(BaseModel):
    title: str = Field(
        description="Opportunity title."
    )

    description: str = Field(
        description="Explanation of the opportunity."
    )


class MarketRisk(BaseModel):
    title: str = Field(
        description="Risk title."
    )

    description: str = Field(
        description="Explanation of the risk."
    )


class MarketResearchReport(BaseModel):
    market_summary: str = Field(
        description="High-level summary of the target market."
    )

    target_market: str = Field(
        description="Description of the intended market."
    )

    market_size: str = Field(
        description="Estimated market size if available."
    )

    growth_rate: str = Field(
        description="Market growth information if available."
    )

    trends: list[MarketTrend] = Field(
        default_factory=list
    )

    opportunities: list[MarketOpportunity] = Field(
        default_factory=list
    )

    risks: list[MarketRisk] = Field(
        default_factory=list
    )

    key_takeaways: list[str] = Field(
        default_factory=list
    )

    sources: list[str] = Field(
        default_factory=list,
        description="References used during research."
    )
