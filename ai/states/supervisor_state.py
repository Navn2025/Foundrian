from typing import TypedDict

from models.execution_plan import ExecutionPlan
from models.research_plan import ResearchPlan


class SupervisorState(TypedDict):
    # Input from Research Planner
    research_plan: ResearchPlan

    # Output from Supervisor
    execution_plan: ExecutionPlan | None
