from typing import TypedDict

from models.business_plan import BusinessPlan
from models.cost import CostReport
from models.deep_research import DiscoveryReport
from models.engineering_plan import EngineeringPlan
from models.enhanced_prompt import EnhancedPrompt
from models.execution_plan import ExecutionPlan
from models.finance_plan import FinancePlan
from models.growth_plan import GrowthPlan
from models.investor_plan import InvestorPlan
from models.naming import NameSuggestions, NameValidationResult
from models.product_plan import ProductPlan
from models.quality import QualityDecision
from models.requirements import Requirements
from models.research_plan import ResearchPlan
from models.ui_plan import UIPlan
from models.ui_team import RenderedPage


class StartupState(TypedDict):
    # Generated once in chat.py's build_initial_state() and never
    # regenerated on resume (it's part of checkpointed state, so a resumed
    # run keeps the same value). Exists purely so nodes/execution_nodes.py
    # can derive a STABLE child thread_id per team subgraph — chat.py's own
    # top-level thread_id is a fixed "startup-1" shared by every CLI run
    # ever, so it can't be reused for that. See _run_team_subgraph.
    run_id: str

    user_input: str
    requirements: Requirements
    current_field: str
    current_question: str
    enhanced_prompt: EnhancedPrompt | None
    deep_research_report: str | None
    latest_answer: str
    attachments: list[str]

    # Naming flow (nodes/naming_nodes.py), runs after enhance_prompt and
    # before research. startup_name is the final accepted name; the rest are
    # working state for the ask_startup_name/naming_agent/validate_name/
    # ask_satisfaction loop.
    startup_name_candidate: str | None
    name_candidates: NameSuggestions | None
    name_validation: NameValidationResult | None
    rejected_names: list[str]
    naming_rounds: int
    startup_name: str | None

    # Surfaced from the "research" and "execution" subgraphs via matching
    # field names — LangGraph maps subgraph state in/out by shared keys.
    research_plan: ResearchPlan | None
    discovery_report: DiscoveryReport | None
    execution_plan: ExecutionPlan | None

    business_plan: BusinessPlan | None
    product_plan: ProductPlan | None
    engineering_plan: EngineeringPlan | None
    finance_plan: FinancePlan | None
    growth_plan: GrowthPlan | None
    investor_plan: InvestorPlan | None

    # Surfaced from the "ui_manager" subgraph via matching field names — it
    # runs as its own top-level step after "quality" now, not nested inside
    # "execution" (see graphs/startup_graph.py).
    ui_plan: UIPlan | None
    # The generated static HTML pages, if UI Manager ran — surfaced here so
    # main.py/server can actually write/serve them, not just leave them
    # buried in internal graph state (same role logo_svg used to play).
    rendered_pages: list[RenderedPage] | None

    # Surfaced from the "quality" subgraph via matching field name.
    quality_decision: QualityDecision | None

    # Surfaced from the "execution" subgraph via matching field names — one
    # per team, None if that team was skipped. See agents/cost_tracker.py
    # for the run-wide, per-model breakdown (not carried in graph state).
    business_cost: CostReport | None
    product_cost: CostReport | None
    engineering_cost: CostReport | None
    finance_cost: CostReport | None
    growth_cost: CostReport | None
    investor_cost: CostReport | None
