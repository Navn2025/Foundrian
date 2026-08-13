from typing import TypedDict

from models.deep_research import DiscoveryReport
from models.execution_plan import ExecutionPlan
from models.product_plan import ProductPlan
from models.ui_plan import UIPlan
from models.ui_team import (
    AccessibilityReview,
    AssetManifest,
    ChangeRequest,
    RenderedPage,
    ResponsiveReview,
    UIAssembly,
    UIBrief,
    UIDesign,
    UIReview,
    UISpecification,
    UXPlan,
)


class UIManagerState(TypedDict):
    """Deliberately NOT a StartupState/ExecutionState subclass. This graph
    is composed as a direct subgraph node (now in graphs/startup_graph.py,
    running as the pipeline's last step after Quality Review — not in
    graphs/execution_graph.py in parallel with Engineering, as it used to)
    so its interrupt()-based approval loops propagate correctly. A direct
    subgraph node shares read/write channels with the parent for every
    field its schema has in common with the parent, even fields none of
    its own nodes touch. That used to matter a lot: when this ran in
    parallel with engineering_team, inheriting ExecutionState wholesale
    made it echo back an unchanged copy of every other team's plan/cost
    field on completion, which raced engineering_team_node's real write to
    "engineering_plan" and blew up with InvalidUpdateError. Now that this
    runs strictly last (nothing left to race), that specific collision
    can't recur — but there's no benefit to reverting the standalone
    shape, so it stays: only the handful of parent-state fields this team
    actually reads or writes are declared below. That also means there's
    no wrapper to pre-populate objective the way every other team gets it;
    this team's own orchestrator node computes it via
    find_selection(state["execution_plan"], "ui_manager")."""

    # Inputs read from the parent StartupState.
    discovery_report: DiscoveryReport | None
    execution_plan: ExecutionPlan | None
    product_plan: ProductPlan | None

    # Outputs surfaced back to the parent StartupState.
    ui_plan: UIPlan | None
    rendered_pages: list[RenderedPage] | None

    objective: str | None

    brief: UIBrief | None
    ux_plan: UXPlan | None

    # Raw free-text answer from ask_ui_specification, before
    # ui_specification_agent_node structures it.
    ui_specification_raw: str
    ui_specification: UISpecification | None

    ui_design: UIDesign | None
    design_feedback: str | None
    design_change_request: ChangeRequest | None
    design_rounds: int

    # Raw free-text answer from ask_assets.
    asset_input: str
    asset_manifest: AssetManifest | None

    ui_assembly: UIAssembly | None
    responsive_review: ResponsiveReview | None
    accessibility_review: AccessibilityReview | None

    review: UIReview | None
    rework_count: int
