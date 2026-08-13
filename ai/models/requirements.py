from pydantic import BaseModel, Field


class Requirements(BaseModel):
    domain: str = ""
    problem_statement: str = ""
    target_users: str = ""
    location: str = ""
    budget: str = ""
    timeline: str = ""
    business_model: str = ""
    platform: str = ""

    features: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)

    # field_name -> follow-up question, so each missing field always has
    # exactly one matching question (two parallel lists could drift apart).
    # None (not {}) means nothing is missing.
    missing_information: dict[str, str] | None = None

    requirements_confidence: float = Field(
        ge=0.0,
        le=1.0,
        default=0.0,
        description="How certain the extraction is that the startup idea was understood correctly.",
    )
    readiness_score: int = Field(
        ge=0,
        le=100,
        default=0,
        description=(
            "How ready the idea is for planning and execution. "
            "0-30 insufficient, 31-60 partial, 61-80 good, 81-100 ready for planning."
        ),
    )
