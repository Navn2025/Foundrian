from pydantic import BaseModel, Field


class ResearchTask(BaseModel):
    name: str = Field(
        description="Name of the research task."
    )

    objective: str = Field(
        description="What this task aims to discover."
    )

    search_queries: list[str] = Field(
        default_factory=list,
        description="Search queries to execute."
    )

    expected_output: str = Field(
        description="What information this task should produce."
    )

    priority: int = Field(
        ge=1,
        le=5,
        description="Priority of the task. 1 = Highest."
    )


class ResearchPlan(BaseModel):
    startup_description: str = Field(
        description="Short summary of the startup idea."
    )

    research_objectives: list[str] = Field(
        default_factory=list,
        description="High-level research goals."
    )

    keywords: list[str] = Field(
        default_factory=list,
        description="Important keywords extracted from the startup."
    )

    entities: list[str] = Field(
        default_factory=list,
        description="Companies, technologies, organizations, regulations, or products worth researching."
    )

    open_questions: list[str] = Field(
        default_factory=list,
        description="Questions that remain unanswered before planning."
    )

    research_tasks: list[ResearchTask] = Field(
        default_factory=list,
        description="Research tasks that downstream agents should execute."
    )
