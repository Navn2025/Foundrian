from typing import TypedDict

from models.business_plan import BusinessPlan
from models.cost import CostReport
from models.deep_research import DiscoveryReport
from models.engineering_plan import EngineeringPlan
from models.execution_plan import ExecutionPlan
from models.finance_plan import FinancePlan
from models.growth_plan import GrowthPlan
from models.investor_plan import InvestorPlan
from models.product_plan import ProductPlan


class ExecutionState(TypedDict):
    # Surfaced from StartupState via matching field name — see its
    # docstring. Used by each team wrapper in nodes/execution_nodes.py to
    # derive a stable per-team child thread_id.
    run_id: str

    # Input from the Research Supervisor
    discovery_report: DiscoveryReport | None
    execution_plan: ExecutionPlan | None

    # Output of each execution team — None if the Supervisor skipped that team
    business_plan: BusinessPlan | None
    product_plan: ProductPlan | None
    engineering_plan: EngineeringPlan | None
    finance_plan: FinancePlan | None

    # Growth runs after all four teams above, since it consumes their
    # reports directly.
    growth_plan: GrowthPlan | None

    # Investor Manager runs last of all, since it consumes all five other
    # teams' reports directly.
    investor_plan: InvestorPlan | None

    # One CostReport per team, captured by wrapping that team's subgraph
    # .ainvoke() call in agents/cost_tracker.py's track_cost() — see
    # nodes/execution_nodes.py. None if the team was skipped, same
    # convention as that team's own plan field.
    business_cost: CostReport | None
    product_cost: CostReport | None
    engineering_cost: CostReport | None
    finance_cost: CostReport | None
    growth_cost: CostReport | None
    investor_cost: CostReport | None
