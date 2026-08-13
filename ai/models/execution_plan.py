from pydantic import BaseModel, Field


class ExecutionGroup(BaseModel):
    group_id: int = Field(
        description="Execution group number."
    )

    agents: list[str] = Field(
        default_factory=list,
        description="Agents that execute in parallel."
    )


class AgentExecution(BaseModel):
    agent_name: str = Field(
        description="Name of the agent to execute."
    )

    objective: str = Field(
        description="Objective assigned to the agent."
    )

    priority: int = Field(
        ge=1,
        le=5,
        description="Execution priority. 1 is highest."
    )

    can_run_parallel: bool = Field(
        description="Whether this agent can run in parallel with others."
    )


class ExecutionPlan(BaseModel):
    selected_agents: list[AgentExecution] = Field(
        default_factory=list,
        description="Agents selected for execution."
    )

    execution_groups: list[ExecutionGroup] = Field(
        default_factory=list,
        description="Parallel execution groups."
    )

    skipped_agents: list[str] = Field(
        default_factory=list,
        description="Agents intentionally skipped."
    )

    execution_summary: str = Field(
        description="Short explanation of the execution strategy."
    )
