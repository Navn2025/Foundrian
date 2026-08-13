from typing import TypedDict

from models.deep_research import DiscoveryReport
from models.engineering_plan import EngineeringPlan
from models.engineering_team import (
    APIDesign,
    ArchitectureDesign,
    DatabaseDesign,
    DevOpsPlan,
    EngineeringBrief,
    EngineeringReview,
    ObservabilityPlan,
    PerformanceReview,
    RequirementAnalysis,
    SecurityReview,
    SystemDesignNotes,
    TechStackChoice,
    TestStrategy,
)
from models.product_plan import ProductPlan


class EngineeringManagerState(TypedDict):
    # Input from the Supervisor, via execution_graph's engineering_team_node
    objective: str
    discovery_report: DiscoveryReport | None
    product_plan: ProductPlan | None  # the Product Report

    # Orchestrator
    brief: EngineeringBrief | None

    requirement_analysis: RequirementAnalysis | None
    architecture_design: ArchitectureDesign | None

    # Layer 1 — parallel, each depends only on the Architecture Design
    tech_stack: TechStackChoice | None
    database_design: DatabaseDesign | None
    system_design: SystemDesignNotes | None

    api_design: APIDesign | None

    # Layer 2 — parallel, each depends only on the API Design
    security_review: SecurityReview | None
    performance_review: PerformanceReview | None

    # Sequential chain from here on
    test_strategy: TestStrategy | None
    devops_plan: DevOpsPlan | None
    observability_plan: ObservabilityPlan | None
    review: EngineeringReview | None

    # Bounds the review -> targeted rework loop
    rework_count: int

    # Final output — surfaced back to execution_graph as "engineering_plan"
    engineering_plan: EngineeringPlan | None
