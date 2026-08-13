from pydantic import BaseModel, Field


class EngineeringPlan(BaseModel):
    architecture_overview: str = Field(description="A substantive multi-paragraph treatment of the high-level system architecture — the components, why they were chosen, how they interact, and the tradeoffs implied — not a one-liner.")
    tech_stack: list[str] = Field(default_factory=list, description="Recommended technologies.")
    database_design: str = Field(description="A substantive multi-paragraph treatment of the data model / database approach — not a one-liner.")
    api_design: str = Field(description="A substantive multi-paragraph treatment of the API structure and key endpoints or contracts — not a one-liner.")
    security_considerations: list[str] = Field(default_factory=list, description="Security and compliance measures required by the discovery report's regulations or risks — each a full sentence naming the concrete measure and the specific regulation/risk it addresses, not a keyword fragment.")
    summary: str = Field(description="A thorough summary of the engineering approach, at least 150-250 words — not a one-liner.")
