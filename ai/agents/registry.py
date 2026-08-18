from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.settings import ModelSettings
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from agents import cost_tracker
from models.business_plan import BusinessPlan
from models.business_team import (
    BusinessAnalysisBrief,
    BusinessModelAnalysis,
    BusinessReview,
    CompanyAnalysis,
    CompetitorAnalysis,
    CustomerAnalysis,
    FinancialAnalysis,
    MarketAnalysis,
    RiskAnalysis,
    StrategyAnalysis,
    SWOTReport,
)
from models.deep_research import DiscoveryReport, QueryPlan, ResearchAnalysis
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
from models.enhanced_prompt import EnhancedPrompt
from models.execution_plan import ExecutionPlan
from models.finance_plan import FinancePlan
from models.finance_team import (
    CashFlowAnalysis,
    CostAnalysis,
    FinanceBrief,
    FinanceResearchBrief,
    FinanceReview,
    FinanceRiskAnalysis,
    FinancialModel,
    FundingAnalysis,
    PricingAnalysis,
    ProfitabilityAnalysis,
    RevenueAnalysis,
)
from models.growth_plan import GrowthPlan
from models.growth_team import (
    BrandingAnalysis,
    ContentAnalysis,
    EmailCRMAnalysis,
    ExperimentationAnalysis,
    GrowthAnalyticsAnalysis,
    GrowthBrief,
    GrowthResearch,
    GrowthReview,
    LaunchStrategyAnalysis,
    MarketingAnalysis,
    PaidAcquisitionAnalysis,
    SEOAnalysis,
    SocialMediaAnalysis,
)
from models.investor_plan import InvestorPlan
from models.investor_team import (
    CapTableAnalysis,
    DiligenceAnalysis,
    ExecutiveSummaryAnalysis,
    FundingStoryAnalysis,
    FundingStrategyAnalysis,
    InvestorBrief,
    InvestorQAAnalysis,
    InvestorResearch,
    InvestorReview,
    InvestorTargetAnalysis,
    PitchDeckAnalysis,
    TermSheetAnalysis,
    ValuationAnalysis,
)
from models.market_research import MarketResearchReport
from models.naming import NameAnswer, NameSuggestions, NameValidationResult
from models.product_plan import ProductPlan
from models.product_team import (
    MVPScope,
    PRD,
    PrioritizationPlan,
    ProductBrief,
    ProductCompetitorAnalysis,
    ProductRequirementAnalysis,
    ProductResearch,
    ProductReview,
    ProductRoadmap,
    UserStorySet,
    UXAnalysis,
)
from models.quality import ConsistencyReport, GroundingReport, QualityDecision
from models.requirements import Requirements
from models.research_plan import ResearchPlan
from models.ui_plan import UIPlan
from models.ui_team import (
    AccessibilityReview,
    AssetManifest,
    ChangeRequest,
    RenderedPages,
    ResponsiveReview,
    UIAssembly,
    UIBrief,
    UIDesign,
    UIReview,
    UISpecification,
    UXPlan,
)
from prompts.business_team import (
    BUSINESS_MODEL_ANALYST_PROMPT,
    BUSINESS_ORCHESTRATOR_PROMPT,
    BUSINESS_REPORT_PROMPT,
    BUSINESS_REVIEW_PROMPT,
    COMPANY_ANALYST_PROMPT,
    COMPETITOR_ANALYST_PROMPT,
    CUSTOMER_ANALYST_PROMPT,
    FINANCIAL_ANALYST_PROMPT,
    MARKET_ANALYST_PROMPT,
    RISK_ANALYST_PROMPT,
    STRATEGY_ANALYST_PROMPT,
    SWOT_ANALYST_PROMPT,
)
from prompts.engineering_team import (
    API_DESIGN_AGENT_PROMPT,
    ARCHITECTURE_AGENT_PROMPT,
    DATABASE_AGENT_PROMPT,
    DEVOPS_AGENT_PROMPT,
    ENGINEERING_ORCHESTRATOR_PROMPT,
    ENGINEERING_REPORT_PROMPT,
    ENGINEERING_REVIEW_PROMPT,
    OBSERVABILITY_AGENT_PROMPT,
    PERFORMANCE_AGENT_PROMPT,
    REQUIREMENT_ANALYZER_PROMPT,
    SECURITY_AGENT_PROMPT,
    SYSTEM_DESIGN_AGENT_PROMPT,
    TECH_STACK_AGENT_PROMPT,
    TESTING_AGENT_PROMPT,
)
from prompts.enhance import ENHANCE_PROMPT_SYSTEM
from prompts.finance_team import (
    CASH_FLOW_AGENT_PROMPT,
    COST_AGENT_PROMPT,
    FINANCE_ORCHESTRATOR_PROMPT,
    FINANCE_REPORT_PROMPT,
    FINANCE_RESEARCH_PROMPT,
    FINANCE_REVIEW_PROMPT,
    FINANCE_RISK_PROMPT,
    FINANCIAL_MODEL_PROMPT,
    FUNDING_AGENT_PROMPT,
    PRICING_AGENT_PROMPT,
    PROFITABILITY_AGENT_PROMPT,
    REVENUE_AGENT_PROMPT,
)
from prompts.growth_team import (
    BRANDING_AGENT_PROMPT,
    CONTENT_AGENT_PROMPT,
    EMAIL_CRM_AGENT_PROMPT,
    EXPERIMENTATION_AGENT_PROMPT,
    GROWTH_ANALYTICS_AGENT_PROMPT,
    GROWTH_ORCHESTRATOR_PROMPT,
    GROWTH_REPORT_PROMPT,
    GROWTH_RESEARCH_PROMPT,
    GROWTH_REVIEW_PROMPT,
    LAUNCH_STRATEGY_AGENT_PROMPT,
    MARKETING_AGENT_PROMPT,
    PAID_ACQUISITION_AGENT_PROMPT,
    SEO_AGENT_PROMPT,
    SOCIAL_MEDIA_AGENT_PROMPT,
)
from prompts.investor_team import (
    CAP_TABLE_PROMPT,
    DUE_DILIGENCE_PROMPT,
    EXECUTIVE_SUMMARY_PROMPT,
    FUNDING_STORY_PROMPT,
    FUNDING_STRATEGY_PROMPT,
    INVESTOR_ORCHESTRATOR_PROMPT,
    INVESTOR_QA_PROMPT,
    INVESTOR_REPORT_PROMPT,
    INVESTOR_RESEARCH_PROMPT,
    INVESTOR_REVIEW_PROMPT,
    INVESTOR_TARGET_PROMPT,
    PITCH_DECK_PROMPT,
    TERM_SHEET_PROMPT,
    VALUATION_PROMPT,
)
from prompts.market_research import MARKET_RESEARCH_PROMPT
from prompts.naming import NAME_ROUTING_AGENT_PROMPT, NAME_VALIDATION_AGENT_PROMPT, NAMING_AGENT_PROMPT
from prompts.product_team import (
    MVP_AGENT_PROMPT,
    PRD_AGENT_PROMPT,
    PRIORITIZATION_AGENT_PROMPT,
    PRODUCT_COMPETITOR_ANALYST_PROMPT,
    PRODUCT_ORCHESTRATOR_PROMPT,
    PRODUCT_REPORT_PROMPT,
    PRODUCT_RESEARCH_PROMPT,
    PRODUCT_REVIEW_PROMPT,
    REQUIREMENT_AGENT_PROMPT,
    ROADMAP_AGENT_PROMPT,
    USER_STORY_AGENT_PROMPT,
    UX_ANALYST_PROMPT,
)
from prompts.quality import (
    CONSISTENCY_CHECKER_PROMPT,
    GROUNDING_VALIDATOR_PROMPT,
    QUALITY_REVIEWER_PROMPT,
)
from prompts.query_planner import QUERY_PLANNER_PROMPT
from prompts.rework import (
    BUSINESS_PLAN_REWORK_PROMPT,
    ENGINEERING_PLAN_REWORK_PROMPT,
    FINANCE_PLAN_REWORK_PROMPT,
    GROWTH_PLAN_REWORK_PROMPT,
    INVESTOR_PLAN_REWORK_PROMPT,
    PRODUCT_PLAN_REWORK_PROMPT,
)
from prompts.report_synthesis import REPORT_SYNTHESIS_PROMPT
from prompts.requirements import REQUIREMENTS_SYSTEM_PROMPT, UPDATE_SYSTEM_PROMPT
from prompts.research_analysis import RESEARCH_ANALYSIS_PROMPT
from prompts.research_planner import RESEARCH_PLANNER_PROMPT
from prompts.research_supervisor import RESEARCH_SUPERVISOR_PROMPT
from prompts.ui_team import (
    ACCESSIBILITY_AGENT_PROMPT,
    ASSET_MANAGER_PROMPT,
    HTML_GENERATION_PROMPT,
    RESPONSIVE_AGENT_PROMPT,
    SUGGEST_DESIGN_CHANGES_PROMPT,
    UI_ASSEMBLY_AGENT_PROMPT,
    UI_DESIGNER_AGENT_PROMPT,
    UI_ORCHESTRATOR_PROMPT,
    UI_REPORT_PROMPT,
    UI_REVIEW_PROMPT,
    UI_SPECIFICATION_AGENT_PROMPT,
    UX_PLANNER_PROMPT,
)

# --- Model routing: four tiers by role ---
#
# Restored from a single shared low-budget model (gpt-4.1-nano, every tier
# collapsed onto it) after that collapse measurably thinned two things:
# the research/Discovery Report synthesis (LONGCTX_MODEL) and the six team
# *_report_agent's final Plan synthesis (moved from AGENT_MODEL to
# FINAL_MODEL — see the report/reviser call sites below). Per the user's
# explicit call this trades the old $0.50/1M-output ceiling for depth on
# exactly those two things; router/extraction agents stay on a cheap nano
# tier either way since they're flat-field routing decisions, not prose
# synthesis, and were never the actual complaint.
#
# ROUTER_MODEL: routing/extraction only (Requirements, *_Brief scoping,
# QueryPlan, ExecutionPlan, NameAnswer) — flat fields, no long-form
# reasoning needed.
ROUTER_MODEL = 'openai:gpt-5-nano'
# AGENT_MODEL: single-team analyst agents (MarketAnalysis, CostAnalysis,
# etc.) and each team's Review gate — real single-purpose reasoning over
# one team's brief, not the final deliverable itself.
AGENT_MODEL = 'openai:gpt-5-mini'
# LONGCTX_MODEL: long-document synthesis over scraped/searched external
# text or multiple upstream plans (MarketResearchReport, ResearchAnalysis,
# DiscoveryReport, and every team's *_research_agent that reads prior
# teams' plans in full) — the tier behind the "research reports aren't
# proper" complaint.
LONGCTX_MODEL = 'google:gemini-3.1-flash-lite'
# FINAL_MODEL: the six team *_report_agent's (final Plan synthesis per
# team) and their *_plan_reviser_agent rework counterparts, plus the
# cross-team Quality/Consistency/Grounding gate, name_validation_agent,
# and html_generator_agent — the highest-stakes single call per team, and
# the tier behind the "business reports aren't elaborated" complaint. All
# six team reports share this one tier (not six distinct models) since
# they're structurally the same job — synthesize that team's Plan from its
# own analyst outputs — with no team-specific reason to diverge.
FINAL_MODEL = 'openai:gpt-5.4-mini'

# Deliberately narrow re-introduction of Groq, per the user's earlier
# explicit request — NOT a tier every small-schema agent gets moved to.
# The account's Groq tier caps at 8000 TPM (tokens per minute), shared
# across every call to the model within the same rolling minute, not
# per-request — two live 413s in this account's history came from agents
# that either read a lot of upstream context on their own
# (research_supervisor_agent, team Orchestrators) or ran alongside many
# other same-tier calls in the same run. Only agents that are BOTH
# genuinely small-context (no Discovery Report, at most one or two
# upstream artifacts) AND called at most once per run (never racing
# another Groq call for the same minute's budget) are safe here: see the
# three call sites below (launch_strategy_agent, funding_story_agent,
# suggest_design_changes_agent). Untouched by the ROUTER/AGENT/LONGCTX/
# FINAL tier changes above — this is a separate, narrower carve-out. Do
# not widen this without checking both properties hold for the new agent,
# not just its output schema shape.
GROQ_SMALL_MODEL = 'groq:openai/gpt-oss-20b'

# One shared settings object per tier — max_tokens is a ceiling, not a
# target, so sizing it for the biggest default (non-overridden) need
# (DiscoveryReport-class long-document synthesis) costs nothing extra for
# the many small-schema agents (routing Briefs, single analyst fields)
# that never approach it; actual cost is driven by tokens actually
# generated, not the cap. REPORT_DEPTH_SETTINGS below overrides this
# per-call-site for the agents that need to write long enough to hit the
# report-length target.
_MODEL_SETTINGS = {
    ROUTER_MODEL: ModelSettings(max_tokens=16384),
    AGENT_MODEL: ModelSettings(max_tokens=16384),
    LONGCTX_MODEL: ModelSettings(max_tokens=16384),
    FINAL_MODEL: ModelSettings(max_tokens=16384),
    GROQ_SMALL_MODEL: ModelSettings(max_tokens=4096),
}

# Per-agent override, not a separate tier: same FINAL_MODEL these agents
# already run on, just an explicit floor on output headroom for the 6
# team *_report_agent's and their 6 *_plan_reviser_agent counterparts
# below, so a Quality-driven rework can't silently shrink a plan back
# under the 5-printed-page target set across the team report prompts
# (prompts/business_team.py, product_team.py, engineering_team.py,
# finance_team.py, growth_team.py, investor_team.py).
REPORT_DEPTH_SETTINGS = ModelSettings(max_tokens=16384)

# report_writer_agent (DiscoveryReport) alone, below — its 10-15 printed
# page / 5,000-7,500 word target (prompts/report_synthesis.py) is roughly
# 2-3x every other tier's need, so it gets its own explicit ceiling rather
# than raising the shared _MODEL_SETTINGS default (and every small-schema
# agent's headroom) just for this one call site. ~7,500 words of
# report_markdown alone runs ~11-13k tokens, plus the structured fields
# (competitors, industry_trends, regulations, opportunities, risks, etc.)
# that repeat the same findings in a different shape — 24576 leaves real
# margin above that so a long run doesn't get cut off mid-section.
RESEARCH_DEPTH_SETTINGS = ModelSettings(max_tokens=24576)


def _quota_exhausted(exc: ModelHTTPError) -> bool:
    """Whether a 429 is an unrecoverable billing/quota cap rather than a
    transient per-minute rate limit — confirmed live: OpenAI returns 429 for
    both. A rate limit clears within the retry window; a spend cap does not
    (it needs the account raised at platform.openai.com/settings/
    organization/limits), so every one of the 5 retry attempts below failed
    identically on a real run — ~2.5 minutes of pure wasted wall-clock
    (wait_exponential up to 90s each) before reraising anyway. Body shape
    varies by provider: OpenAI puts code/type at the top level
    ({"code": "organization_spend_limit_exceeded", "type":
    "insufficient_quota", ...}), Groq nests them under "error" — check both."""

    body = exc.body if isinstance(exc.body, dict) else {}
    inner = body.get("error") if isinstance(body.get("error"), dict) else body
    return inner.get("code") == "organization_spend_limit_exceeded" or inner.get("type") == "insufficient_quota"


def _is_rate_limited(exc: BaseException) -> bool:
    # 429 (rate limit) or any 5xx (transient server-side issue, e.g.
    # Gemini's "This model is currently experiencing high demand... Please
    # try again later" 503 — confirmed transient live: retried, succeeded).
    # A permanent error (401/403/404/schema mismatch, or a 429 that's
    # actually an exhausted spend cap — see _quota_exhausted) still raises
    # immediately. Mirrors search/orchestrator.py's _is_retryable exactly —
    # same "retry transient, not permanent" rule, same provider-agnostic
    # status-code check.
    if not isinstance(exc, ModelHTTPError):
        return False
    if exc.status_code == 429:
        return not _quota_exhausted(exc)
    return exc.status_code >= 500


def _record_retry_attempt(retry_state) -> None:
    # tenacity calls this with retry_state.args = (self, *run()'s own args),
    # since @retry wraps the unbound function before it's bound to self.
    lazy_agent = retry_state.args[0]
    cost_tracker.record_retry(lazy_agent.name, lazy_agent.model)


class LazyAgent:
    # name/model identify this agent for cost_tracker.py — name is the
    # output_type's class name (e.g. "MarketAnalysis"), not the registry.py
    # variable name, so every one of the ~70 _make_agent(...) call sites
    # below needs no change to get cost tracking; see _make_agent. Each
    # output_type in this file is used by exactly one agent, so it's an
    # unambiguous identity here.
    def __init__(self, factory, name: str, model: str):
        self._factory = factory
        self._agent = None
        self.name = name
        self.model = model

    def _get_agent(self):
        if self._agent is None:
            self._agent = self._factory()
        return self._agent

    def __getattr__(self, name):
        return getattr(self._get_agent(), name)

    # Defined explicitly (not left to __getattr__ delegation) so a transient
    # rate limit or server-side outage (any provider — see _is_rate_limited)
    # waits and retries instead of crashing the whole pipeline run. Only
    # retries those — a real validation/auth error still raises immediately,
    # since retrying those would just waste the same quota we're trying to
    # protect.
    @retry(
        retry=retry_if_exception(_is_rate_limited),
        wait=wait_exponential(multiplier=2, min=4, max=90),
        stop=stop_after_attempt(5),
        reraise=True,
        before_sleep=_record_retry_attempt,
    )
    async def run(self, *args, **kwargs):
        result = await self._get_agent().run(*args, **kwargs)
        # AgentRunResult.usage is a property in pydantic-ai 2.18, not a
        # method — every scripted test this session mocked .run()'s return
        # value entirely, so this line never ran against a real response
        # until a live call surfaced it. Confirmed via
        # inspect.getsource(AgentRunResult.usage) returning a `property`.
        usage = result.usage
        cost_tracker.record_call(self.name, self.model, usage.input_tokens, usage.output_tokens)
        return result


def _make_agent(output_type, system_prompt, model=FINAL_MODEL, name=None, settings=None):
    settings = settings or _MODEL_SETTINGS[model]
    return LazyAgent(
        lambda: Agent(
            model,
            output_type=output_type,
            system_prompt=system_prompt,
            model_settings=settings,
            # pydantic-ai's default output-validation retry budget is 1 —
            # confirmed live to be too tight for a large/complex schema
            # (DiscoveryReport, the biggest model in this codebase) on
            # Gemini: "Please return text or include your response in a
            # tool call" -> "Exceeded maximum output retries (1)", a hard
            # crash on the model's first malformed structured-output
            # attempt. Raised from 3 to 5 after the same "Exceeded maximum
            # output retries" crash recurred live on gpt-4.1-nano, back when
            # every tier ran on that one model — a weaker model needs more
            # self-correction attempts to land a nested schema, not fewer,
            # and ROUTER_MODEL is still a nano-class model today, so the
            # risk hasn't fully gone away. Applied to every agent, not just
            # the large ones — cheap to
            # raise (only costs extra attempts when actually needed), and
            # any schema can have an occasional off attempt.
            retries={"output": 5},
        ),
        # name defaults to the output_type's class name — every
        # _make_agent(...) call site relies on that default to get cost
        # tracking with no extra work, since each output_type is normally
        # used by exactly one agent. Pass name= explicitly the one time
        # that's not true (the plan-reviser agents below reuse an existing
        # team's Plan model as their output_type), so cost_tracker.py can
        # still tell "the original synthesis call" apart from "the
        # quality-driven rework call" instead of merging them under one
        # identity.
        name=name or output_type.__name__,
        model=model,
    )


# --- Deep Research team ---
# startup_agent/update_agent turn raw user text into flat Requirements
# fields — mechanical extraction, ROUTER_MODEL.
startup_agent = _make_agent(Requirements, REQUIREMENTS_SYSTEM_PROMPT, model=ROUTER_MODEL)
update_agent = _make_agent(Requirements, UPDATE_SYSTEM_PROMPT, model=ROUTER_MODEL)
# EnhancedPrompt is the single most foundational artifact in the whole
# pipeline — every team's Brief and the entire Discovery Report trace back
# to it, the same "everything downstream grounds in this" criterion that
# keeps every Review/Report agent on FINAL_MODEL. Stays on the default.
enhancer_agent = _make_agent(EnhancedPrompt, ENHANCE_PROMPT_SYSTEM)
# research_planner_agent/research_supervisor_agent are routing decisions
# (what to research, which execution teams to run next), not document
# synthesis — ROUTER_MODEL.
research_planner_agent = _make_agent(ResearchPlan, RESEARCH_PLANNER_PROMPT, model=ROUTER_MODEL)
research_supervisor_agent = _make_agent(ExecutionPlan, RESEARCH_SUPERVISOR_PROMPT, model=ROUTER_MODEL)
# query_planner_agent decides what to search next — also a routing
# decision, not the synthesis itself.
query_planner_agent = _make_agent(QueryPlan, QUERY_PLANNER_PROMPT, model=ROUTER_MODEL)
# market_research_agent/research_analysis_agent/report_writer_agent all
# synthesize large amounts of scraped/searched external text —
# LONGCTX_MODEL. report_writer_agent (DiscoveryReport) is the largest
# schema in this codebase and the only one with an explicit page target,
# so it alone gets RESEARCH_DEPTH_SETTINGS instead of the tier default.
market_research_agent = _make_agent(MarketResearchReport, MARKET_RESEARCH_PROMPT, model=LONGCTX_MODEL)
research_analysis_agent = _make_agent(ResearchAnalysis, RESEARCH_ANALYSIS_PROMPT, model=LONGCTX_MODEL)
report_writer_agent = _make_agent(DiscoveryReport, REPORT_SYNTHESIS_PROMPT, model=LONGCTX_MODEL, settings=RESEARCH_DEPTH_SETTINGS)

# --- Business Manager team ---
# Orchestrator is Brief generation from the objective + Discovery Report —
# a flat-field scoping decision, ROUTER_MODEL.
business_orchestrator_agent = _make_agent(BusinessAnalysisBrief, BUSINESS_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
market_analyst_agent = _make_agent(MarketAnalysis, MARKET_ANALYST_PROMPT, model=AGENT_MODEL)
# CompanyAnalysis is the schema that failed twice on Groq's
# llama-3.1-8b-instant (see AGENT_MODEL's note above) — the reason
# AGENT_MODEL is OpenAI now, not a second Groq model. No structured-output
# risk expected here; flagged only because this specific schema is this
# file's own precedent for "verify live, don't assume."
company_analyst_agent = _make_agent(CompanyAnalysis, COMPANY_ANALYST_PROMPT, model=AGENT_MODEL)
competitor_analyst_agent = _make_agent(CompetitorAnalysis, COMPETITOR_ANALYST_PROMPT, model=AGENT_MODEL)
customer_analyst_agent = _make_agent(CustomerAnalysis, CUSTOMER_ANALYST_PROMPT, model=AGENT_MODEL)
financial_analyst_agent = _make_agent(FinancialAnalysis, FINANCIAL_ANALYST_PROMPT, model=AGENT_MODEL)
swot_analyst_agent = _make_agent(SWOTReport, SWOT_ANALYST_PROMPT, model=AGENT_MODEL)
business_model_analyst_agent = _make_agent(BusinessModelAnalysis, BUSINESS_MODEL_ANALYST_PROMPT, model=AGENT_MODEL)
strategy_analyst_agent = _make_agent(StrategyAnalysis, STRATEGY_ANALYST_PROMPT, model=AGENT_MODEL)
risk_analyst_agent = _make_agent(RiskAnalysis, RISK_ANALYST_PROMPT, model=AGENT_MODEL)
# Review is this team's internal quality gate (per-team QA over the
# analyst outputs above) — AGENT_MODEL, same tier as the analysts it's
# checking. Report is the actual deliverable — the whole team's Plan,
# synthesized into the long-form document the founder reads — so it gets
# FINAL_MODEL, same tier as the cross-team Quality gate and the other five
# team reports below (see the model-routing block's FINAL_MODEL note).
business_review_agent = _make_agent(BusinessReview, BUSINESS_REVIEW_PROMPT, model=AGENT_MODEL)
business_report_agent = _make_agent(BusinessPlan, BUSINESS_REPORT_PROMPT, model=FINAL_MODEL, settings=REPORT_DEPTH_SETTINGS)

# --- Product Manager team ---
product_orchestrator_agent = _make_agent(ProductBrief, PRODUCT_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
# product_research_agent reads the Brief and synthesizes real market/user
# research into ProductResearch — long-document synthesis, LONGCTX_MODEL.
product_research_agent = _make_agent(ProductResearch, PRODUCT_RESEARCH_PROMPT, model=LONGCTX_MODEL)
requirement_agent = _make_agent(ProductRequirementAnalysis, REQUIREMENT_AGENT_PROMPT, model=AGENT_MODEL)
ux_analyst_agent = _make_agent(UXAnalysis, UX_ANALYST_PROMPT, model=AGENT_MODEL)
product_competitor_analyst_agent = _make_agent(ProductCompetitorAnalysis, PRODUCT_COMPETITOR_ANALYST_PROMPT, model=AGENT_MODEL)
prd_agent = _make_agent(PRD, PRD_AGENT_PROMPT, model=AGENT_MODEL)
user_story_agent = _make_agent(UserStorySet, USER_STORY_AGENT_PROMPT, model=AGENT_MODEL)
mvp_agent = _make_agent(MVPScope, MVP_AGENT_PROMPT, model=AGENT_MODEL)
roadmap_agent = _make_agent(ProductRoadmap, ROADMAP_AGENT_PROMPT, model=AGENT_MODEL)
prioritization_agent = _make_agent(PrioritizationPlan, PRIORITIZATION_AGENT_PROMPT, model=AGENT_MODEL)
product_review_agent = _make_agent(ProductReview, PRODUCT_REVIEW_PROMPT, model=AGENT_MODEL)
product_report_agent = _make_agent(ProductPlan, PRODUCT_REPORT_PROMPT, model=FINAL_MODEL, settings=REPORT_DEPTH_SETTINGS)

# --- Engineering Manager team ---
engineering_orchestrator_agent = _make_agent(EngineeringBrief, ENGINEERING_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
requirement_analyzer_agent = _make_agent(RequirementAnalysis, REQUIREMENT_ANALYZER_PROMPT, model=AGENT_MODEL)
architecture_agent = _make_agent(ArchitectureDesign, ARCHITECTURE_AGENT_PROMPT, model=AGENT_MODEL)
tech_stack_agent = _make_agent(TechStackChoice, TECH_STACK_AGENT_PROMPT, model=AGENT_MODEL)
database_agent = _make_agent(DatabaseDesign, DATABASE_AGENT_PROMPT, model=AGENT_MODEL)
system_design_agent = _make_agent(SystemDesignNotes, SYSTEM_DESIGN_AGENT_PROMPT, model=AGENT_MODEL)
api_design_agent = _make_agent(APIDesign, API_DESIGN_AGENT_PROMPT, model=AGENT_MODEL)
security_agent = _make_agent(SecurityReview, SECURITY_AGENT_PROMPT, model=AGENT_MODEL)
performance_agent = _make_agent(PerformanceReview, PERFORMANCE_AGENT_PROMPT, model=AGENT_MODEL)
testing_agent = _make_agent(TestStrategy, TESTING_AGENT_PROMPT, model=AGENT_MODEL)
devops_agent = _make_agent(DevOpsPlan, DEVOPS_AGENT_PROMPT, model=AGENT_MODEL)
observability_agent = _make_agent(ObservabilityPlan, OBSERVABILITY_AGENT_PROMPT, model=AGENT_MODEL)
engineering_review_agent = _make_agent(EngineeringReview, ENGINEERING_REVIEW_PROMPT, model=AGENT_MODEL)
engineering_report_agent = _make_agent(EngineeringPlan, ENGINEERING_REPORT_PROMPT, model=FINAL_MODEL, settings=REPORT_DEPTH_SETTINGS)

# --- Finance Manager team ---
finance_orchestrator_agent = _make_agent(FinanceBrief, FINANCE_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
# finance_research_agent reads the Business Plan and Engineering Plan in
# full to write a research brief — long-document synthesis, LONGCTX_MODEL.
finance_research_agent = _make_agent(FinanceResearchBrief, FINANCE_RESEARCH_PROMPT, model=LONGCTX_MODEL)
cost_agent = _make_agent(CostAnalysis, COST_AGENT_PROMPT, model=AGENT_MODEL)
revenue_agent = _make_agent(RevenueAnalysis, REVENUE_AGENT_PROMPT, model=AGENT_MODEL)
pricing_agent = _make_agent(PricingAnalysis, PRICING_AGENT_PROMPT, model=AGENT_MODEL)
financial_model_agent = _make_agent(FinancialModel, FINANCIAL_MODEL_PROMPT, model=AGENT_MODEL)
cash_flow_agent = _make_agent(CashFlowAnalysis, CASH_FLOW_AGENT_PROMPT, model=AGENT_MODEL)
funding_agent = _make_agent(FundingAnalysis, FUNDING_AGENT_PROMPT, model=AGENT_MODEL)
profitability_agent = _make_agent(ProfitabilityAnalysis, PROFITABILITY_AGENT_PROMPT, model=AGENT_MODEL)
finance_risk_agent = _make_agent(FinanceRiskAnalysis, FINANCE_RISK_PROMPT, model=AGENT_MODEL)
finance_review_agent = _make_agent(FinanceReview, FINANCE_REVIEW_PROMPT, model=AGENT_MODEL)
finance_report_agent = _make_agent(FinancePlan, FINANCE_REPORT_PROMPT, model=FINAL_MODEL, settings=REPORT_DEPTH_SETTINGS)

# --- Growth Manager team ---
# Runs last, after Business/Product/Engineering/Finance.
growth_orchestrator_agent = _make_agent(GrowthBrief, GROWTH_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
# growth_research_agent reads the other four teams' plans in full —
# long-document synthesis, LONGCTX_MODEL.
growth_research_agent = _make_agent(GrowthResearch, GROWTH_RESEARCH_PROMPT, model=LONGCTX_MODEL)
branding_agent = _make_agent(BrandingAnalysis, BRANDING_AGENT_PROMPT, model=AGENT_MODEL)
marketing_agent = _make_agent(MarketingAnalysis, MARKETING_AGENT_PROMPT, model=AGENT_MODEL)
seo_agent = _make_agent(SEOAnalysis, SEO_AGENT_PROMPT, model=AGENT_MODEL)
content_agent = _make_agent(ContentAnalysis, CONTENT_AGENT_PROMPT, model=AGENT_MODEL)
paid_acquisition_agent = _make_agent(PaidAcquisitionAnalysis, PAID_ACQUISITION_AGENT_PROMPT, model=AGENT_MODEL)
social_media_agent = _make_agent(SocialMediaAnalysis, SOCIAL_MEDIA_AGENT_PROMPT, model=AGENT_MODEL)
email_crm_agent = _make_agent(EmailCRMAnalysis, EMAIL_CRM_AGENT_PROMPT, model=AGENT_MODEL)
# LaunchStrategyAnalysis is 4 flat list[str]/str fields, no nested
# BaseModel — same confirmed-safe shape as an Orchestrator Brief. Called
# once per growth-team run reading 3 upstream analyses (Paid Acquisition,
# Social Media, Email/CRM) — small, standalone, safe for GROQ_SMALL_MODEL's
# shared 8000 TPM budget (see that constant's note).
launch_strategy_agent = _make_agent(LaunchStrategyAnalysis, LAUNCH_STRATEGY_AGENT_PROMPT, model=GROQ_SMALL_MODEL)
growth_analytics_agent = _make_agent(GrowthAnalyticsAnalysis, GROWTH_ANALYTICS_AGENT_PROMPT, model=AGENT_MODEL)
experimentation_agent = _make_agent(ExperimentationAnalysis, EXPERIMENTATION_AGENT_PROMPT, model=AGENT_MODEL)
growth_review_agent = _make_agent(GrowthReview, GROWTH_REVIEW_PROMPT, model=AGENT_MODEL)
growth_report_agent = _make_agent(GrowthPlan, GROWTH_REPORT_PROMPT, model=FINAL_MODEL, settings=REPORT_DEPTH_SETTINGS)

# --- Investor Manager team ---
# Runs last, after Business/Product/Engineering/Finance/Growth.
investor_orchestrator_agent = _make_agent(InvestorBrief, INVESTOR_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
# investor_research_agent reads all five other teams' plans in full —
# long-document synthesis, LONGCTX_MODEL.
investor_research_agent = _make_agent(InvestorResearch, INVESTOR_RESEARCH_PROMPT, model=LONGCTX_MODEL)
investor_target_agent = _make_agent(InvestorTargetAnalysis, INVESTOR_TARGET_PROMPT, model=AGENT_MODEL)
funding_strategy_agent = _make_agent(FundingStrategyAnalysis, FUNDING_STRATEGY_PROMPT, model=AGENT_MODEL)
# Valuation and Due Diligence are where a wrong or hallucinated answer
# matters most for this team, but they're still single-team analyst work,
# not a cross-team gate — AGENT_MODEL, same as their siblings.
valuation_agent = _make_agent(ValuationAnalysis, VALUATION_PROMPT, model=AGENT_MODEL)
executive_summary_agent = _make_agent(ExecutiveSummaryAnalysis, EXECUTIVE_SUMMARY_PROMPT, model=AGENT_MODEL)
pitch_deck_agent = _make_agent(PitchDeckAnalysis, PITCH_DECK_PROMPT, model=AGENT_MODEL)
# FundingStoryAnalysis is 3 flat fields, no nested BaseModel — same
# confirmed-safe shape as an Orchestrator Brief. Called once per
# investor-team run reading a single upstream artifact (Executive
# Summary) — the smallest-context candidate of the three, safe for
# GROQ_SMALL_MODEL's shared 8000 TPM budget (see that constant's note).
funding_story_agent = _make_agent(FundingStoryAnalysis, FUNDING_STORY_PROMPT, model=GROQ_SMALL_MODEL)
investor_qa_agent = _make_agent(InvestorQAAnalysis, INVESTOR_QA_PROMPT, model=AGENT_MODEL)
due_diligence_agent = _make_agent(DiligenceAnalysis, DUE_DILIGENCE_PROMPT, model=AGENT_MODEL)
cap_table_agent = _make_agent(CapTableAnalysis, CAP_TABLE_PROMPT, model=AGENT_MODEL)
term_sheet_agent = _make_agent(TermSheetAnalysis, TERM_SHEET_PROMPT, model=AGENT_MODEL)
investor_review_agent = _make_agent(InvestorReview, INVESTOR_REVIEW_PROMPT, model=AGENT_MODEL)
investor_report_agent = _make_agent(InvestorPlan, INVESTOR_REPORT_PROMPT, model=FINAL_MODEL, settings=REPORT_DEPTH_SETTINGS)

# --- Quality & Review layer ---
# Runs after all six execution teams. No per-objective Orchestrator/Brief
# stage here (nothing to scope — it reads all six finished plans), and
# these three gate every team's output, so they stay on FINAL_MODEL (the
# default) like every other Review/Report-tier agent.
consistency_checker_agent = _make_agent(ConsistencyReport, CONSISTENCY_CHECKER_PROMPT)
grounding_validator_agent = _make_agent(GroundingReport, GROUNDING_VALIDATOR_PROMPT)
quality_reviewer_agent = _make_agent(QualityDecision, QUALITY_REVIEWER_PROMPT)

# Cross-team rework — one agent per reworkable team's Plan model (see
# nodes/quality_nodes.py's _quality_rework), used when the Quality
# Reviewer above flags a specific team's plan. Patches the existing plan
# in light of targeted feedback rather than resynthesizing it from that
# team's original upstream analyses, so a single flagged field costs one
# call instead of rerunning that team's whole 10-14-agent subgraph.
# Same long-output shape as the *_report_agent it's patching (regenerates
# a whole Plan), so it gets the same FINAL_MODEL + REPORT_DEPTH_SETTINGS
# pairing as those — a rework must not silently shrink a plan back under
# the 3+ page depth the user asked for, or drop back to a weaker model,
# while "fixing" one flagged field.
business_plan_reviser_agent = _make_agent(BusinessPlan, BUSINESS_PLAN_REWORK_PROMPT, model=FINAL_MODEL, name="BusinessPlanRework", settings=REPORT_DEPTH_SETTINGS)
product_plan_reviser_agent = _make_agent(ProductPlan, PRODUCT_PLAN_REWORK_PROMPT, model=FINAL_MODEL, name="ProductPlanRework", settings=REPORT_DEPTH_SETTINGS)
engineering_plan_reviser_agent = _make_agent(EngineeringPlan, ENGINEERING_PLAN_REWORK_PROMPT, model=FINAL_MODEL, name="EngineeringPlanRework", settings=REPORT_DEPTH_SETTINGS)
finance_plan_reviser_agent = _make_agent(FinancePlan, FINANCE_PLAN_REWORK_PROMPT, model=FINAL_MODEL, name="FinancePlanRework", settings=REPORT_DEPTH_SETTINGS)
growth_plan_reviser_agent = _make_agent(GrowthPlan, GROWTH_PLAN_REWORK_PROMPT, model=FINAL_MODEL, name="GrowthPlanRework", settings=REPORT_DEPTH_SETTINGS)
investor_plan_reviser_agent = _make_agent(InvestorPlan, INVESTOR_PLAN_REWORK_PROMPT, model=FINAL_MODEL, name="InvestorPlanRework", settings=REPORT_DEPTH_SETTINGS)

# --- Naming ---
# name_router_agent classifies the founder's raw answer to "what would you
# like to name your startup" (gave a real name vs. asked for suggestions) —
# a mechanical routing decision, not synthesis, so ROUTER_MODEL like every
# other routing/extraction agent. Replaces a regex/keyword heuristic that
# missed real phrasings live (see models/naming.py's NameAnswer docstring).
name_router_agent = _make_agent(NameAnswer, NAME_ROUTING_AGENT_PROMPT, model=ROUTER_MODEL)
# naming_agent is creative generation over a nested list[NameCandidate] —
# real single-purpose reasoning, not a cross-team gate, so it now gets
# AGENT_MODEL rather than being forced onto the most expensive tier just
# because the schema is nested (that rule existed only because MODEL was
# the sole "safe" option available before this change).
naming_agent = _make_agent(NameSuggestions, NAMING_AGENT_PROMPT, model=AGENT_MODEL)
# name_validation_agent is the judgment call that gates the whole naming
# loop (accept this name or keep searching) — FINAL_MODEL (the default).
name_validation_agent = _make_agent(NameValidationResult, NAME_VALIDATION_AGENT_PROMPT)

# --- UI Manager team ---
# Runs last of all, after cross-team Quality Review — no wireframe step and
# no logo generation anymore (see graphs/ui_manager_graph.py); the UX Plan
# feeds the Designer directly, and HTML Generator produces the team's real
# renderable output.
ui_orchestrator_agent = _make_agent(UIBrief, UI_ORCHESTRATOR_PROMPT, model=ROUTER_MODEL)
ux_planner_agent = _make_agent(UXPlan, UX_PLANNER_PROMPT, model=AGENT_MODEL)
ui_specification_agent = _make_agent(UISpecification, UI_SPECIFICATION_AGENT_PROMPT, model=AGENT_MODEL)
ui_designer_agent = _make_agent(UIDesign, UI_DESIGNER_AGENT_PROMPT, model=AGENT_MODEL)
# ChangeRequest is 2 flat fields, no nested BaseModel. Only fires when a
# founder rejects a design (not every run) and reads a single upstream
# artifact (Current UI Design) plus the founder's raw feedback text —
# small, standalone, safe for GROQ_SMALL_MODEL's shared 8000 TPM budget
# (see that constant's note).
suggest_design_changes_agent = _make_agent(ChangeRequest, SUGGEST_DESIGN_CHANGES_PROMPT, model=GROQ_SMALL_MODEL)
asset_manager_agent = _make_agent(AssetManifest, ASSET_MANAGER_PROMPT, model=AGENT_MODEL)
ui_assembly_agent = _make_agent(UIAssembly, UI_ASSEMBLY_AGENT_PROMPT, model=AGENT_MODEL)
responsive_agent = _make_agent(ResponsiveReview, RESPONSIVE_AGENT_PROMPT, model=AGENT_MODEL)
accessibility_agent = _make_agent(AccessibilityReview, ACCESSIBILITY_AGENT_PROMPT, model=AGENT_MODEL)
ui_review_agent = _make_agent(UIReview, UI_REVIEW_PROMPT, model=AGENT_MODEL)
ui_report_agent = _make_agent(UIPlan, UI_REPORT_PROMPT, model=AGENT_MODEL)

# Already on FINAL_MODEL (the top tier — see the model-routing block
# above), so no separate upgrade needed here. HTML_GENERATION_SETTINGS
# gives it a much larger ceiling than the shared default 16384, since it
# emits several complete self-contained HTML documents in one call.
HTML_GENERATION_SETTINGS = ModelSettings(max_tokens=32768)
html_generator_agent = _make_agent(RenderedPages, HTML_GENERATION_PROMPT, model=FINAL_MODEL, settings=HTML_GENERATION_SETTINGS)
