from pydantic import BaseModel, Field


class CostItem(BaseModel):
    name: str = Field(description="Name of the cost item.")
    category: str = Field(description="Category, e.g. 'infrastructure', 'personnel', 'compliance'.")
    estimated_cost: str = Field(description="Estimated cost, as a range or figure with currency.")


class FinancePlan(BaseModel):
    cost_model: list[CostItem] = Field(default_factory=list, description="Key cost drivers.")
    revenue_model: str = Field(description="A substantive multi-paragraph treatment of how the startup will generate revenue — not a one-liner.")
    pricing_strategy: str = Field(description="A substantive multi-paragraph treatment of the recommended pricing approach and the reasoning behind it — not a one-liner.")
    funding_requirements: str = Field(description="A substantive multi-paragraph treatment of the estimated funding needed and a suggested funding path — not a one-liner.")
    financial_projections: str = Field(description="A substantive multi-paragraph financial outlook / projections narrative — the actual numbers and the reasoning behind them, not a one-liner.")
    summary: str = Field(description="A thorough summary of the financial plan, at least 150-250 words — not a one-liner.")
