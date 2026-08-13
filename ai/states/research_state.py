from typing import TypedDict

from models.deep_research import DiscoveryReport, KnowledgeGap
from models.enhanced_prompt import EnhancedPrompt
from models.execution_plan import ExecutionPlan
from models.research_plan import ResearchPlan


class ResearchState(TypedDict):
    # Input from Discovery Graph
    enhanced_prompt: EnhancedPrompt

    # Output of Research Planner
    research_plan: ResearchPlan | None

    # Output of the deep research subgraph
    deep_research_report: str | None
    discovery_report: DiscoveryReport | None

    # Working state for nodes/research_nodes.py's founder Q&A loop over
    # discovery_report.knowledge_gaps — scoped to this subgraph only, never
    # surfaced to StartupState (only the enriched discovery_report, folded
    # in by fold_open_question_answers, needs to leave this subgraph, via
    # the shared "discovery_report" key both states already have).
    open_questions: list[KnowledgeGap]
    open_question_answers: dict[str, str]

    # Output of Research Supervisor — reads discovery_report, decides which
    # execution teams are needed
    execution_plan: ExecutionPlan | None
