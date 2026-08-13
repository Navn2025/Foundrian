from agents.registry import research_supervisor_agent
from models.deep_research import DiscoveryReport
from models.execution_plan import AgentExecution, ExecutionPlan
from states.research_state import ResearchState

# Same keyword-match convention as nodes/execution_nodes.py's _TEAM_KEYWORDS
# — the Supervisor names teams in prose, not a fixed casing/wording.
_UI_KEYWORD = "ui"
_PRODUCT_KEYWORD = "product"


def _has_team(execution_plan: ExecutionPlan, keyword: str) -> bool:
    return any(keyword in agent.agent_name.lower() for agent in execution_plan.selected_agents)


def _force_ui_manager(execution_plan: ExecutionPlan) -> ExecutionPlan:
    """UI Manager is mandatory, per the user's explicit call — not just
    prompted for, guaranteed. The Supervisor is an LLM judgment call and
    prompting alone (see RESEARCH_SUPERVISOR_PROMPT) can't guarantee
    compliance, so this forces it in code instead: add UI Manager (and its
    hard prerequisite, Product Manager — ui_manager_graph reads the Product
    Report) if the model left either out, rather than trusting the model
    to have selected them."""

    added = []

    if not _has_team(execution_plan, _PRODUCT_KEYWORD):
        execution_plan.selected_agents.append(AgentExecution(
            agent_name="Product Manager",
            objective="Define product requirements, user stories, MVP scope, and roadmap — required as a prerequisite for UI Manager.",
            priority=1,
            can_run_parallel=True,
        ))
        added.append("Product Manager (UI Manager's prerequisite)")

    if not _has_team(execution_plan, _UI_KEYWORD):
        execution_plan.selected_agents.append(AgentExecution(
            agent_name="UI Manager",
            objective="Design the product's UX flows, wireframe, design system, and generate the actual interface.",
            priority=2,
            can_run_parallel=True,
        ))
        added.append("UI Manager")

    if added:
        execution_plan.skipped_agents = [
            a for a in execution_plan.skipped_agents
            if not any(keyword in a.lower() for keyword in (_UI_KEYWORD, _PRODUCT_KEYWORD))
        ]
        execution_plan.execution_summary += f" (UI Manager is mandatory — force-added: {', '.join(added)}.)"

    return execution_plan


def format_discovery_report(discovery_report: DiscoveryReport | None) -> str:
    """Shared by the Supervisor and every execution-team node — they all
    reason over the same Discovery Report fields."""

    if discovery_report is None:
        return "No discovery report was produced — deep research did not complete."

    return f"""Market Overview:
{discovery_report.market_overview or "Unknown"}

Market Size:
- TAM: {discovery_report.market_size.tam or "Unknown"}
- SAM: {discovery_report.market_size.sam or "Unknown"}
- SOM: {discovery_report.market_size.som or "Unknown"}

Competitors:
{chr(10).join(f"- {c}" for c in discovery_report.competitors) or "None identified."}

Industry Trends:
{chr(10).join(f"- {t}" for t in discovery_report.industry_trends) or "None identified."}

Regulations:
{chr(10).join(f"- {r}" for r in discovery_report.regulations) or "None identified."}

Opportunities:
{chr(10).join(f"- {o}" for o in discovery_report.opportunities) or "None identified."}

Risks:
{chr(10).join(f"- {r}" for r in discovery_report.risks) or "None identified."}

Research Summary:
{discovery_report.research_summary or "None."}

Initial Feasibility:
- Status: {discovery_report.initial_feasibility.status or "Unknown"}
- Reason: {discovery_report.initial_feasibility.reason or "None given."}

Confidence Score: {discovery_report.confidence_score:.2f}
Readiness Score: {discovery_report.readiness_score}
Research Complete: {discovery_report.is_complete}"""


def build_supervisor_input(startup_description: str, discovery_report: DiscoveryReport | None) -> str:
    return f"""
Startup Description:
{startup_description}

Discovery Report:
{format_discovery_report(discovery_report)}
"""


async def research_supervisor_node(state: ResearchState) -> dict:
    """Reviews the completed Discovery Report and decides which execution
    teams are required to build the startup."""

    research_plan = state["research_plan"]
    startup_description = research_plan.startup_description if research_plan else ""

    supervisor_input = build_supervisor_input(startup_description, state.get("discovery_report"))

    result = await research_supervisor_agent.run(supervisor_input)

    execution_plan = _force_ui_manager(result.output)

    return {
        "execution_plan": execution_plan
    }
