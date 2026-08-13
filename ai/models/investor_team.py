from typing import Literal

from pydantic import BaseModel, Field

# Every stage the Investor Review can send back for a targeted rework — see
# route_review in nodes/investor_team_nodes.py, which maps each of these
# directly to a graph node name.
InvestorStageName = Literal[
    "investor_research",
    "investor_target",
    "funding_strategy",
    "valuation",
    "executive_summary",
    "pitch_deck",
    "funding_story",
    "investor_qa",
    "due_diligence",
    "cap_table",
    "term_sheet",
]


class InvestorBrief(BaseModel):
    """Orchestrator output — focuses every downstream investor agent on the
    Supervisor's specific objective and what the Business/Product/
    Engineering/Finance/Growth reports actually established, instead of a
    generic fundraising template."""

    investment_goals: list[str] = Field(default_factory=list, description="What this fundraise needs to achieve.")
    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically investigate or build for this objective.")
    key_questions: list[str] = Field(default_factory=list, description="Open fundraising questions each agent should try to answer.")
    priority_notes: str = Field(default="", description="Any framing the team needs before starting (e.g. a feasibility concern that affects investment readiness).")


class InvestorResearch(BaseModel):
    """Investor Research output — consolidates the Discovery Report and the
    five upstream team reports into the grounding every downstream agent
    builds on. Because Investor Target, Funding Strategy, and Valuation run
    in parallel and never see each other's output, any assumption they need
    to share must be stated here."""

    readiness_signals: list[str] = Field(default_factory=list, description="Evidence of investment readiness (or gaps) from the upstream reports.")
    traction_signals: list[str] = Field(default_factory=list, description="Evidence of traction/validation from the Business/Product/Growth reports.")
    market_signals: list[str] = Field(default_factory=list, description="Market size/growth signals relevant to fundraising narrative.")
    financial_signals: list[str] = Field(default_factory=list, description="Burn, revenue, margin, and cost signals from the Finance Report.")
    key_assumptions: list[str] = Field(default_factory=list, description="Assumptions Investor Target, Funding Strategy, and Valuation should share so their outputs stay consistent with each other.")
    summary: str = Field(description="Short summary of the research grounding.")


class InvestorProfile(BaseModel):
    """An investor archetype, not a claim about a specific named fund's
    actual thesis or terms. Only name a real firm when citing a genuinely
    well-known, stable public fact (e.g. "generalist, invests across
    stages") — never assert a specific cheque size, portfolio detail, or
    partner preference for a named real fund as if verified, since nothing
    in this pipeline actually researched them."""

    archetype: str = Field(description="e.g. 'Seed-stage AI-focused VC', 'Healthtech-focused angel syndicate' — a category, not necessarily one specific real fund.")
    investor_type: str = Field(description="e.g. VC, Angel, Accelerator, Family Office, Corporate Investor, Government Fund.")
    stage_focus: str = Field(default="")
    sector_focus: str = Field(default="")
    typical_cheque: str = Field(default="")
    geography: str = Field(default="")
    thesis_notes: str = Field(default="", description="Why this archetype would plausibly be interested, grounded in the Investor Research.")
    fit_score: int = Field(ge=0, le=100, description="0-100 fit against this company's profile.")
    fit_rationale: str = Field(description="Why this score, grounded in the Investor Research's signals.")


class InvestorTargetAnalysis(BaseModel):
    investor_shortlist: list[InvestorProfile] = Field(default_factory=list)
    tiering_notes: str = Field(default="", description="How the shortlist breaks into tiers, e.g. Tier 1 (95%+), Tier 2 (80-95%), Tier 3 (<80%).")
    summary: str = Field(description="Short summary of the investor targeting strategy.")


class UseOfFundsItem(BaseModel):
    category: str = Field(description="e.g. Engineering, Growth, Operations, Infrastructure, Reserve.")
    percentage: str = Field(description="Share of the raise allocated to this category.")
    rationale: str = Field(default="")


class FundingStrategyAnalysis(BaseModel):
    current_cash_estimate: str = Field(default="", description="From the Finance Report, if available.")
    monthly_burn_estimate: str = Field(default="")
    runway_estimate: str = Field(default="", description="Current runway before this raise.")
    required_capital: str = Field(description="How much should be raised.")
    funding_round: str = Field(description="e.g. Pre-seed, Seed, Series A.")
    target_amount: str = Field(description="Concrete target raise amount.")
    expected_runway_after_raise: str = Field(default="")
    use_of_funds: list[UseOfFundsItem] = Field(default_factory=list)
    milestones: list[str] = Field(default_factory=list, description="Milestones this raise should get the company to.")
    summary: str = Field(description="Short summary of the funding strategy.")


class ValuationApproach(BaseModel):
    method: str = Field(description="e.g. Revenue Multiple, DCF, VC Method, Scorecard Method, Berkus Method, Comparable Transactions.")
    estimated_value: str = Field(description="This method's resulting estimate.")
    key_assumptions: list[str] = Field(default_factory=list)
    rationale: str = Field(default="")


class ValuationAnalysis(BaseModel):
    """Presents a range grounded in multiple methods — never a single
    number presented as objectively correct."""

    approaches: list[ValuationApproach] = Field(default_factory=list, description="Only the methods actually appropriate for this company's stage — not every method blindly applied.")
    valuation_range_low: str = Field(description="Low end of the defensible range.")
    valuation_range_high: str = Field(description="High end of the defensible range.")
    recommended_range: str = Field(description="The range to actually use in fundraising conversations.")
    stage_appropriate_methods_notes: str = Field(default="", description="Why these methods (and not others) fit this company's stage.")
    summary: str = Field(description="Short summary of the valuation analysis.")


class ExecutiveSummaryAnalysis(BaseModel):
    """The 'can an investor understand the company in 60 seconds' test."""

    problem: str = Field(description="")
    solution: str = Field(default="")
    market: str = Field(default="")
    traction: str = Field(default="")
    business_model: str = Field(default="")
    competitive_advantage: str = Field(default="")
    team: str = Field(default="")
    financials: str = Field(default="")
    funding_ask: str = Field(default="")
    use_of_funds: str = Field(default="")
    why_now: str = Field(default="")
    summary: str = Field(description="The full investment thesis in a few sentences.")


class PitchDeckSlide(BaseModel):
    slide_number: int = Field(ge=1)
    title: str = Field(description="e.g. 'Problem', 'Traction', 'Funding Ask'.")
    content: list[str] = Field(default_factory=list, description="Bullet points for this slide — must trace back to a real upstream artifact, never an invented number.")


class PitchDeckAnalysis(BaseModel):
    slides: list[PitchDeckSlide] = Field(default_factory=list, description="Cover, Problem, Solution, Product, Market, Business Model, Traction, Competition, Moat, Go-to-Market, Financials, Team, Funding Ask, Use of Funds, Vision — whichever apply.")
    summary: str = Field(description="Short summary of the deck.")


class FundingStoryAnalysis(BaseModel):
    """Distinct from the Pitch Deck: the Pitch Deck answers what information
    appears on slides; this answers why an investor should believe the
    company can become very valuable."""

    narrative_arc: list[str] = Field(default_factory=list, description="Ordered beats, e.g. Problem -> Market change -> Opportunity -> Product -> Traction -> Growth -> Moat -> Future -> Investment opportunity.")
    core_narrative: str = Field(description="The story in prose.")
    summary: str = Field(description="Short summary of the funding story.")


class QAPair(BaseModel):
    question: str = Field(description="An aggressive, realistic investor question — 'why now', 'why will you win', 'what's your CAC/LTV/churn', 'why is this valuation justified', etc.")
    answer: str = Field(description="")
    evidence: str = Field(default="", description="What upstream artifact backs this answer.")
    confidence: str = Field(default="", description="e.g. Low, Medium, High.")
    potential_follow_up: str = Field(default="", description="The sharper follow-up question an investor would ask next.")


class InvestorQAAnalysis(BaseModel):
    qa_pairs: list[QAPair] = Field(default_factory=list)
    weak_areas: list[str] = Field(default_factory=list, description="Questions where the answer or evidence is genuinely weak — surfaced honestly, not smoothed over.")
    summary: str = Field(description="Short summary of the Q&A readiness.")


class DiligenceItem(BaseModel):
    area: str = Field(description="e.g. Financial, Legal, IP, Technology, Contracts, Cap Table, Team, Compliance, Security, Customer Data.")
    status: str = Field(description="Green, Yellow, or Red.")
    notes: str = Field(default="")


class DiligenceAnalysis(BaseModel):
    """Checks the pitch narrative against the underlying numbers — this is
    where the system catches the difference between what the deck claims
    and what the Finance/Business reports actually established."""

    items: list[DiligenceItem] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list, description="Direct conflicts between the pitch narrative (Executive Summary/Pitch Deck/Funding Story) and the underlying reports — e.g. a growth rate claimed in the deck that doesn't match the Business/Finance report's figures. Named explicitly, not folded into general notes.")
    overall_readiness: str = Field(description="Overall diligence readiness verdict.")
    summary: str = Field(description="Short summary of the diligence findings.")


class CapTableEntry(BaseModel):
    holder: str = Field(description="e.g. 'Founder A', 'ESOP Pool', 'Seed Investors'.")
    ownership_percentage: str = Field(description="")


class CapTableAnalysis(BaseModel):
    current_cap_table: list[CapTableEntry] = Field(default_factory=list, description="Only populate with real structure if the Business Report established one; otherwise use a reasonable illustrative structure and say so in the summary.")
    pre_money_valuation: str = Field(default="")
    investment_amount: str = Field(default="", description="Should match the Funding Strategy's target_amount.")
    post_money_valuation: str = Field(default="")
    new_investor_ownership: str = Field(default="")
    dilution_notes: str = Field(default="", description="ESOP dilution, founder dilution, effect of future rounds, convertible instruments.")
    summary: str = Field(description="Short summary of the cap table analysis.")


class TermSheetTerm(BaseModel):
    term: str = Field(description="e.g. Liquidation Preference, Board Seats, Anti-Dilution, Vesting, Founder Lock-in, ESOP.")
    meaning: str = Field(default="")
    founder_impact: str = Field(default="")
    risk_level: str = Field(default="", description="e.g. Low, Medium, High.")


class TermSheetAnalysis(BaseModel):
    terms: list[TermSheetTerm] = Field(default_factory=list, description="Standard terms this company should expect to negotiate, given its stage and the Funding Strategy/Valuation analyses.")
    overall_assessment: str = Field(default="")
    disclaimer: str = Field(
        default="This is analysis and drafting support, not legal advice. Have a qualified startup lawyer review any actual term sheet before signing.",
        description="Must always be present, worded to make clear this doesn't substitute for a lawyer — never remove or soften this.",
    )
    summary: str = Field(description="Short summary of the term sheet analysis.")


class InvestorReview(BaseModel):
    """Last check before the Investor Report is written. A FAIL names the
    single stage most responsible so the pipeline can re-run only that
    agent — see should_rework in nodes/investor_team_nodes.py — instead of
    restarting the whole chain."""

    verdict: Literal["PASS", "FAIL"]
    failed_stage: InvestorStageName | None = Field(default=None, description="The single stage to re-run. Required when verdict is FAIL, must be omitted/null when verdict is PASS.")
    issues: list[str] = Field(default_factory=list, description="Concrete problems to fix. Empty when verdict is PASS.")
    summary: str = Field(description="Short summary of the review.")
