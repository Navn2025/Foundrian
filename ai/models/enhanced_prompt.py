from typing import Literal

from pydantic import BaseModel

from models.intent import Intent


class EnhancedQuery(BaseModel):
    objective: str
    problem_statement: str
    target_users: str
    platform: str | None
    business_model: str | None
    budget: str | None
    timeline: str | None
    core_features: list[str]
    constraints: list[str]


class EnhancedPrompt(BaseModel):
    normalized_query: str
    enhanced_query: EnhancedQuery
    detailed_prompt: str

    language: str

    keywords: list[str]
    entities: list[str]

    related_domains: list[str]

    intent: Intent
    complexity: Literal["simple", "moderate", "complex", "enterprise"]

    ambiguities: list[str]
    assumptions: list[str]
