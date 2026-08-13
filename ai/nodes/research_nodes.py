from langgraph.types import interrupt

from agents.registry import research_planner_agent
from models.deep_research import KnowledgeGap
from models.enhanced_prompt import EnhancedPrompt
from states.research_state import ResearchState

# Caps how many of the Discovery Report's open questions the founder gets
# asked — a thin research pass can surface a dozen+ gaps, and asking all of
# them would turn "quick founder check-in" into a full interrogation. Same
# convention as every other MAX_* bound in this codebase (MAX_ITERATIONS,
# MAX_REWORKS, MAX_NAMING_ROUNDS): a hard code-level cap, not left to the
# model's judgment.
MAX_OPEN_QUESTIONS = 5


def build_research_input(prompt: EnhancedPrompt) -> str:
    return f"""
Startup Description:
{prompt.enhanced_query.objective}

Problem Statement:
{prompt.enhanced_query.problem_statement}

Target Users:
{prompt.enhanced_query.target_users}

Platform:
{prompt.enhanced_query.platform}

Business Model:
{prompt.enhanced_query.business_model}

Budget:
{prompt.enhanced_query.budget}

Timeline:
{prompt.enhanced_query.timeline}

Core Features:
{", ".join(prompt.enhanced_query.core_features)}

Constraints:
{", ".join(prompt.enhanced_query.constraints)}

Keywords:
{", ".join(prompt.keywords)}

Entities:
{", ".join(prompt.entities)}

Related Domains:
{", ".join(prompt.related_domains)}

Ambiguities:
{", ".join(prompt.ambiguities)}

Assumptions:
{", ".join(prompt.assumptions)}
"""


async def research_planner_node(state: ResearchState) -> dict:
    """Generate a structured research plan."""

    enhanced_prompt = state["enhanced_prompt"]

    planner_input = build_research_input(enhanced_prompt)

    result = await research_planner_agent.run(planner_input)

    research_plan = result.output

    return {
        "research_plan": research_plan,
    }


def seed_open_questions(discovery_report) -> dict:
    """Called from graphs/research_graph.py's deep_research_node once the
    Discovery Report exists — the founder Q&A loop below walks this list,
    highest priority (lowest number) first."""

    gaps: list[KnowledgeGap] = discovery_report.knowledge_gaps if discovery_report else []
    ordered = sorted(gaps, key=lambda gap: gap.priority)[:MAX_OPEN_QUESTIONS]
    return {"open_questions": ordered, "open_question_answers": {}}


def route_open_questions(state: ResearchState) -> str:
    """Pure router — see requirements_nodes.py's check_missing_information
    for why conditional-edge functions must not mutate state. Reused at two
    call sites in research_graph.py (each with its own path_map), so it
    returns a generic continue/done signal rather than a node name."""

    return "continue" if state.get("open_questions") else "done"


def ask_open_question_node(state: ResearchState) -> dict:
    """One research gap per node call, same one-interrupt-per-node pattern
    as requirements_nodes.py's ask_question and naming_nodes.py's
    ask_startup_name — looping over several gaps inside a single node would
    re-ask the first one on every resume, since interrupt() restarts its
    node from the top."""

    gaps = state.get("open_questions") or []
    gap = gaps[0]

    # interrupt() re-runs this node from the top on resume, so every write
    # belongs after it — see requirements_nodes.py's ask_question.
    answer = interrupt(f"{gap.question}\n(Why this matters: {gap.reason})")

    answers = dict(state.get("open_question_answers") or {})
    answers[gap.question] = str(answer or "").strip()

    return {"open_questions": gaps[1:], "open_question_answers": answers}


def fold_open_question_answers(state: ResearchState) -> dict:
    """Appends the founder's answers straight into the Discovery Report's
    own report_markdown, so every downstream reader (the Supervisor, every
    execution team's Orchestrator) sees them the same way it sees the rest
    of the research — via the one field they already all read — instead of
    needing a side-channel only some nodes know to check."""

    report = state.get("discovery_report")
    answers = state.get("open_question_answers") or {}
    if report is None or not answers:
        return {}

    block = "\n\n## Founder-Provided Answers\n\n" + "\n\n".join(
        f"**Q: {question}**\n{answer or '*No answer given.*'}"
        for question, answer in answers.items()
    )
    updated_report = report.model_copy(update={"report_markdown": report.report_markdown + block})

    return {"discovery_report": updated_report}
