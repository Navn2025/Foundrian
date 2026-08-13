from pydantic import BaseModel, Field


class UserStory(BaseModel):
    epic: str = Field(default="", description="The epic this story belongs to, e.g. 'Task Management'.")
    feature: str = Field(default="", description="The feature within the epic, e.g. 'Create Task'.")
    role: str = Field(description="The user role, e.g. 'community health worker'.")
    goal: str = Field(description="What the user wants to do.")
    benefit: str = Field(description="Why the user wants it.")
    acceptance_criteria: list[str] = Field(default_factory=list, description="Given/When/Then criteria that define this story as done.")


class RoadmapPhase(BaseModel):
    phase: str = Field(description="Name of the phase, e.g. 'MVP', 'Phase 2'.")
    description: str = Field(description="What ships in this phase and why this phase and not earlier/later — a few real sentences, not a fragment.")
    timeline: str = Field(description="Rough timeline for this phase.")


class ProductPlan(BaseModel):
    product_requirements: list[str] = Field(default_factory=list, description="Concrete product requirements.")
    user_stories: list[UserStory] = Field(default_factory=list, description="User stories grounded in the target users.")
    mvp_scope: list[str] = Field(default_factory=list, description="Features included in the MVP — what Engineering builds first.")
    roadmap: list[RoadmapPhase] = Field(default_factory=list, description="Phased roadmap beyond the MVP.")
    summary: str = Field(description="A substantive multi-paragraph summary of the product strategy (400-600+ words) — the MVP rationale, how the roadmap phases build on each other, and the prioritization reasoning, not a one-liner.")
