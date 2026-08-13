from pydantic import BaseModel, Field

from models.deep_research import MarketSize


class BusinessAnalysisBrief(BaseModel):
    """Orchestrator output — focuses every downstream analyst on the
    Supervisor's specific objective instead of a generic pass over the
    Discovery Report."""

    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically investigate for this objective.")
    key_questions: list[str] = Field(default_factory=list, description="Open questions each analyst should try to answer.")
    priority_notes: str = Field(default="", description="Any framing the analysts need before starting.")


class MarketAnalysis(BaseModel):
    market_overview: str = Field(description="Synthesis of the market opportunity from the Discovery Report.")
    market_size: MarketSize = Field(default_factory=MarketSize, description="TAM/SAM/SOM, refined from the Discovery Report for this specific objective.")
    growth_rate: str = Field(default="", description="Market growth rate, e.g. a CAGR figure, grounded in the Discovery Report.")
    growth_trends: list[str] = Field(default_factory=list, description="Relevant industry trends and their trajectory.")
    market_segments: list[str] = Field(default_factory=list, description="Distinct segments within the market.")
    major_players: list[str] = Field(default_factory=list, description="The market's major players — a sizing-level view, not the detailed profiles the Competitor Analyst produces.")
    attractive_geographies: list[str] = Field(default_factory=list, description="Geographic markets worth prioritizing, if the Discovery Report supports one over another.")
    summary: str = Field(description="Short summary of the market analysis.")


class CompanyAnalysis(BaseModel):
    value_proposition: str = Field(description="The startup's core value proposition.")
    core_capabilities: list[str] = Field(default_factory=list, description="Capabilities the startup needs to deliver on its value proposition.")
    resource_requirements: list[str] = Field(default_factory=list, description="Key resources (team, tech, partnerships) required.")
    summary: str = Field(description="Short summary of the company analysis.")


class CompetitorProfile(BaseModel):
    name: str = Field(description="Competitor name.")
    pricing: str = Field(default="", description="This competitor's pricing, if the Discovery Report supports an estimate.")
    key_features: list[str] = Field(default_factory=list, description="What this competitor's product actually offers.")
    target_customers: str = Field(default="", description="Who this competitor primarily serves.")
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    market_position: str = Field(default="", description="Where this competitor sits in the market.")


class CompetitorAnalysis(BaseModel):
    competitors: list[CompetitorProfile] = Field(default_factory=list, description="Profiles of the competitors named in the Discovery Report.")
    competitive_gaps: list[str] = Field(default_factory=list, description="Gap analysis across all profiled competitors — gaps this startup can exploit that no competitor currently covers.")
    summary: str = Field(description="Short summary of the competitive landscape.")


class CustomerPersona(BaseModel):
    name: str = Field(description="Short persona label, e.g. 'Rural Clinic CHO'.")
    demographics: str = Field(default="", description="Age range, location, or other demographic detail the Discovery Report supports.")
    needs: list[str] = Field(default_factory=list)
    pain_points: list[str] = Field(default_factory=list)
    current_alternatives: list[str] = Field(default_factory=list, description="What this persona uses today instead of this product.")
    why_switch: str = Field(default="", description="Why this persona would switch from their current alternative.")


class CustomerAnalysis(BaseModel):
    target_segments: list[str] = Field(default_factory=list, description="Customer segments to prioritize.")
    personas: list[CustomerPersona] = Field(default_factory=list, description="Representative customer personas.")
    unmet_needs: list[str] = Field(default_factory=list, description="Needs current alternatives leave unmet — the opening this startup can target.")
    willingness_to_pay: str = Field(default="", description="What the evidence suggests about willingness to pay.")
    summary: str = Field(description="Short summary of the customer analysis.")


class FinancialAnalysis(BaseModel):
    """Business-team-internal financial read on market viability — a
    business-level estimate, not a full costing exercise. A dedicated
    Finance Team builds the detailed cost/pricing/funding plan later using
    this as one of its inputs."""

    revenue_potential: str = Field(description="High-level read on revenue potential given the market size.")
    cost_drivers: list[str] = Field(default_factory=list, description="Likely major cost drivers at a business-model level.")
    unit_economics: str = Field(description="Narrative on whether the unit economics look viable.")
    gross_margin: str = Field(default="", description="Estimated gross margin, if the evidence supports one.")
    operating_margin: str = Field(default="", description="Estimated operating margin, if the evidence supports one.")
    cac: str = Field(default="", description="Estimated customer acquisition cost.")
    ltv: str = Field(default="", description="Estimated customer lifetime value.")
    burn_rate: str = Field(default="", description="Estimated monthly burn at this stage.")
    break_even_estimate: str = Field(default="", description="Rough estimate of when/under what conditions the business breaks even.")
    roi_estimate: str = Field(default="", description="Rough estimate of return on investment.")
    summary: str = Field(description="Short summary of the financial read.")


class SWOTItem(BaseModel):
    statement: str = Field(description="The SWOT point itself.")
    evidence: str = Field(description="What in the upstream analyses supports this — a figure, a named competitor gap, a named risk. Never leave this generic.")


class SWOTReport(BaseModel):
    strengths: list[SWOTItem] = Field(default_factory=list)
    weaknesses: list[SWOTItem] = Field(default_factory=list)
    opportunities: list[SWOTItem] = Field(default_factory=list)
    threats: list[SWOTItem] = Field(default_factory=list)
    summary: str = Field(description="Short summary of the SWOT analysis.")


class BusinessModelAnalysis(BaseModel):
    """Business Model Canvas, plus pricing/scalability — the analyst's job
    is to fill in all nine blocks, not just pick a revenue model."""

    recommended_model: str = Field(description="Recommended business/revenue model, in one line.")
    customer_segments: list[str] = Field(default_factory=list)
    value_proposition: str = Field(default="")
    channels: list[str] = Field(default_factory=list, description="How the product reaches and is delivered to customers.")
    customer_relationships: str = Field(default="", description="How the business acquires, retains, and grows customers.")
    revenue_streams: list[str] = Field(default_factory=list)
    key_resources: list[str] = Field(default_factory=list)
    key_activities: list[str] = Field(default_factory=list)
    key_partnerships: list[str] = Field(default_factory=list, description="Partnerships needed to execute the model.")
    cost_structure: list[str] = Field(default_factory=list)
    pricing_model: str = Field(default="", description="How pricing is structured, e.g. subscription, per-transaction, freemium.")
    scalability_notes: str = Field(default="", description="What does and doesn't scale about this model as volume grows.")
    summary: str = Field(description="Short summary of the business model analysis.")


class StrategyPhase(BaseModel):
    phase: str = Field(description="e.g. 'Phase 1', 'Phase 2'.")
    action: str = Field(description="What happens in this phase, e.g. 'Launch in Indore'.")


class StrategyAnalysis(BaseModel):
    strategic_priorities: list[str] = Field(default_factory=list)
    entry_phases: list[StrategyPhase] = Field(default_factory=list, description="Phased market-entry plan — the concrete answer to 'so what should the business actually do'.")
    go_to_market_strategy: str = Field(description="How the startup should reach its first customers.")
    competitive_strategy: str = Field(description="Strategy for competing against the identified competitors.")
    differentiation_strategy: str = Field(default="", description="What specifically sets this startup apart, grounded in the Competitor Analysis's gaps.")
    pricing_strategy: str = Field(default="", description="Recommended pricing approach, consistent with the Business Model Analysis.")
    summary: str = Field(description="Short summary of the strategy.")


class RiskItem(BaseModel):
    risk: str = Field(description="Description of the risk.")
    category: str = Field(default="", description="e.g. Market, Financial, Operational, Competitive, Regulatory, Technology, Customer, Execution.")
    probability: str = Field(default="", description="e.g. Low, Medium, High.")
    impact: str = Field(default="", description="e.g. Low, Medium, High.")
    severity: str = Field(description="Overall severity — should follow from probability x impact, not be assigned independently.")
    mitigation: str = Field(description="How to mitigate this risk.")


class RiskAnalysis(BaseModel):
    risks: list[RiskItem] = Field(default_factory=list)
    summary: str = Field(description="Short summary of the risk analysis.")


class BusinessReview(BaseModel):
    """Critiques the full chain of analyses before the final report is
    written — catches inconsistencies between analysts rather than
    re-deriving their conclusions."""

    is_approved: bool = Field(description="Whether the analysis chain is internally consistent and ready to report.")
    gaps: list[str] = Field(default_factory=list, description="Missing coverage — an analyst that skipped something it should have addressed.")
    contradictions: list[str] = Field(default_factory=list, description="Direct conflicts between two analysts' claims (e.g. Market Analysis says the market is growing, Financial Analysis's revenue_potential assumes it's shrinking) — named explicitly, not folded into gaps.")
    summary: str = Field(description="Short summary of the review.")
