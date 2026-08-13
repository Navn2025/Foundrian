from pydantic import BaseModel, Field

from models.finance_plan import CostItem


class FinanceBrief(BaseModel):
    """Orchestrator output — focuses every downstream finance agent on the
    Supervisor's specific objective instead of a generic pass over the
    Discovery Report."""

    required_analyses: list[str] = Field(
        default_factory=list,
        description="Which of the team's analyses (cost, revenue, pricing, funding, cash flow, profitability, financial model, financial risk) matter most for this objective, and why.",
    )
    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically investigate for this objective.")
    key_questions: list[str] = Field(default_factory=list, description="Open financial questions each agent should try to answer.")
    priority_notes: str = Field(default="", description="Any framing the team needs before starting (e.g. a feasibility concern from the Discovery Report).")


class FinanceResearchBrief(BaseModel):
    """Finance Research output — consolidates the Business Manager's business
    model, the Engineering Team's tech stack, and external financial
    reference data into the grounding every downstream financial agent
    builds on, so Cost, Revenue, and Pricing don't each have to re-derive or
    re-search it."""

    business_model_summary: str = Field(default="", description="The business model to build cost/revenue/pricing on top of.")
    tech_stack_summary: str = Field(default="", description="The tech stack driving infrastructure and personnel cost.")
    market_financial_context: str = Field(description="Market size and willingness-to-pay evidence relevant to revenue and pricing.")
    competitor_pricing: str = Field(default="", description="What competitors charge, if named in the Discovery Report.")
    industry_benchmarks: str = Field(default="", description="Relevant industry cost/margin/growth benchmarks for this kind of business.")
    tax_regulatory_notes: str = Field(default="", description="Tax or regulatory factors from the Discovery Report that carry a financial cost.")
    funding_landscape: str = Field(default="", description="What funding sources (angel, VC, grants, debt) are realistically available for this kind of startup.")
    economic_indicators: str = Field(default="", description="Interest rates or other macro factors relevant to funding cost and cash flow.")
    key_assumptions: list[str] = Field(default_factory=list, description="Assumptions Cost, Revenue, and Pricing should share so their numbers stay consistent with each other.")
    summary: str = Field(description="Short summary of the research grounding.")


class CostAnalysis(BaseModel):
    fixed_costs: list[CostItem] = Field(default_factory=list, description="Costs that don't scale with volume — rent, salaries, software, infrastructure, insurance, admin.")
    variable_costs: list[CostItem] = Field(default_factory=list, description="Costs that scale with volume — cloud usage, payment fees, shipping, support, API usage, production.")
    cost_per_customer: str = Field(default="", description="Total cost divided by customer count.")
    cost_per_transaction: str = Field(default="", description="Cost incurred per transaction processed.")
    cost_per_unit: str = Field(default="", description="Cost incurred per unit produced or delivered.")
    customer_acquisition_cost: str = Field(default="", description="Cost to acquire one customer (CAC).")
    operating_cost: str = Field(default="", description="Total recurring operating cost.")
    cost_structure_notes: str = Field(default="", description="Fixed vs. variable cost structure and how it scales.")
    summary: str = Field(description="Short summary of the cost analysis.")


class RevenueScenario(BaseModel):
    label: str = Field(description="'Conservative', 'Base', or 'Optimistic'.")
    users: str = Field(description="Projected user count for this scenario.")
    conversion_rate: str = Field(description="Projected free-to-paying (or lead-to-customer) conversion rate.")
    average_revenue_per_user: str = Field(description="Projected ARPU for this scenario.")
    projected_revenue: str = Field(description="Users x conversion rate x ARPU, stated as a figure.")


class RevenueAnalysis(BaseModel):
    revenue_model: str = Field(description="How the startup will generate revenue (subscription, transaction fee, commission, advertising, marketplace, freemium, enterprise contracts, etc.).")
    revenue_streams: list[str] = Field(default_factory=list, description="Distinct revenue streams.")
    scenarios: list[RevenueScenario] = Field(default_factory=list, description="Conservative, Base, and Optimistic revenue scenarios.")
    summary: str = Field(description="Short summary of the revenue analysis.")


class PricingTier(BaseModel):
    name: str = Field(description="Tier name, e.g. 'Basic', 'Pro', 'Business', 'Enterprise'.")
    price: str = Field(description="Price for this tier, or 'Custom' for negotiated tiers.")
    rationale: str = Field(default="", description="Why this tier is priced this way.")


class PricingAnalysis(BaseModel):
    pricing_strategy: str = Field(description="Recommended pricing approach.")
    tiers: list[PricingTier] = Field(default_factory=list, description="Concrete pricing tiers.")
    competitor_pricing_notes: str = Field(default="", description="How this pricing compares to competitors named in the Finance Research Brief.")
    willingness_to_pay_notes: str = Field(default="", description="What the evidence suggests about customer willingness to pay.")
    cost_floor: str = Field(default="", description="The minimum price that covers cost, from the Cost Analysis.")
    gross_margin_target: str = Field(default="", description="Target gross margin this pricing is designed to hit.")
    elasticity_notes: str = Field(default="", description="How sensitive demand is expected to be to price changes.")
    discount_strategy: str = Field(default="", description="Discounts or promotions, if any, and when to use them.")
    revenue_profit_impact: str = Field(description="How this pricing is expected to affect revenue and profit versus alternatives considered.")
    summary: str = Field(description="Short summary of the pricing analysis.")


class ProfitAndLoss(BaseModel):
    revenue: str = Field(description="Total revenue.")
    cogs: str = Field(description="Cost of goods sold.")
    gross_profit: str = Field(description="Revenue minus COGS.")
    operating_expenses: str = Field(description="Total operating expenses.")
    net_profit: str = Field(description="Gross profit minus operating expenses.")
    gross_margin: str = Field(description="Gross profit as a percentage of revenue.")
    net_margin: str = Field(description="Net profit as a percentage of revenue.")


class FinancialModel(BaseModel):
    """Synthesizes Cost, Revenue, and Pricing into a single coherent model —
    the basis every downstream agent (Cash Flow, Funding, Profitability,
    Risk) builds on."""

    key_assumptions: list[str] = Field(default_factory=list, description="Assumptions the model relies on.")
    profit_and_loss: ProfitAndLoss = Field(description="Summary P&L reconciling Cost and Revenue.")
    unit_economics: str = Field(description="Narrative on cost-per-unit vs. revenue-per-unit.")
    break_even_analysis: str = Field(description="When and under what conditions the startup breaks even.")
    roi: str = Field(default="", description="Expected return on investment.")
    runway: str = Field(default="", description="How long current/projected cash lasts at the projected burn rate.")
    financial_projections: str = Field(description="High-level financial outlook / projections narrative.")
    summary: str = Field(description="Short summary of the financial model.")


class CashFlowMonth(BaseModel):
    month: str = Field(description="e.g. 'M1', 'M2'.")
    inflow: str = Field(description="Cash inflow this month.")
    outflow: str = Field(description="Cash outflow this month.")
    net_cash_flow: str = Field(description="Inflow minus outflow this month.")
    cash_balance: str = Field(description="Running cash balance at the end of this month.")


class CashFlowAnalysis(BaseModel):
    monthly_projection: list[CashFlowMonth] = Field(default_factory=list, description="Month-by-month cash flow projection.")
    cash_out_month: str = Field(default="", description="The month the projection shows the cash balance going negative, or 'Not within projection window' if it doesn't.")
    cash_flow_risks: list[str] = Field(default_factory=list, description="Specific risks to cash flow (e.g. seasonality, long payment cycles, upfront infrastructure spend).")
    summary: str = Field(description="Short summary of the cash flow analysis.")


class FundingAnalysis(BaseModel):
    funding_options_considered: list[str] = Field(default_factory=list, description="Funding sources evaluated (bootstrapping, angel, VC, debt, loans, grants, crowdfunding) with a note on fit.")
    recommended_source: str = Field(description="The recommended funding source given the options considered.")
    amount_required: str = Field(description="Estimated funding needed.")
    timing: str = Field(default="", description="When this funding is needed relative to the cash-out point.")
    dilution_or_interest: str = Field(default="", description="Expected equity dilution or interest cost of the recommended source.")
    current_cash: str = Field(default="", description="Cash currently available, if known.")
    monthly_burn: str = Field(default="", description="Projected monthly net cash outflow.")
    runway_months: str = Field(default="", description="Current cash divided by monthly burn.")
    use_of_funds: list[str] = Field(default_factory=list, description="What the funding will actually be spent on.")
    summary: str = Field(description="Short summary of the funding analysis.")


class ProfitabilityAnalysis(BaseModel):
    gross_profit: str = Field(default="", description="From the Financial Model's P&L.")
    ebitda: str = Field(default="", description="Earnings before interest, tax, depreciation, and amortization.")
    operating_profit: str = Field(default="", description="Operating profit.")
    net_profit: str = Field(default="", description="From the Financial Model's P&L.")
    gross_margin: str = Field(default="", description="From the Financial Model's P&L.")
    net_margin: str = Field(default="", description="From the Financial Model's P&L.")
    contribution_margin: str = Field(default="", description="Revenue per unit minus variable cost per unit, as a margin.")
    cac: str = Field(default="", description="Customer acquisition cost, from the Cost Analysis.")
    customer_revenue: str = Field(default="", description="Average revenue per customer.")
    variable_cost_per_customer: str = Field(default="", description="Average variable cost per customer.")
    contribution_per_customer: str = Field(default="", description="Customer revenue minus variable cost per customer.")
    ltv_cac_ratio: str = Field(default="", description="Lifetime value to CAC ratio.")
    profitability_outlook: str = Field(description="Narrative on the path to profitability.")
    summary: str = Field(description="Short summary of the profitability analysis.")


class FinanceRiskItem(BaseModel):
    category: str = Field(description="e.g. cash-flow, revenue, pricing, debt, interest-rate, market, funding, customer concentration, currency.")
    risk: str = Field(description="Description of the financial risk.")
    probability: str = Field(description="e.g. low, medium, high.")
    impact: str = Field(description="e.g. low, medium, high, very high.")
    mitigation: str = Field(description="How to mitigate this risk.")


class FinanceRiskAnalysis(BaseModel):
    risks: list[FinanceRiskItem] = Field(default_factory=list)
    summary: str = Field(description="Short summary of the financial risk analysis.")


class FinanceReview(BaseModel):
    """Critiques the full chain of financial analyses before the final
    report is written — catches inconsistencies between agents (e.g.
    Funding that doesn't cover the Cost model's burn, a Revenue Analysis
    whose customer count contradicts the Business Plan) rather than
    re-deriving their conclusions."""

    is_approved: bool = Field(description="Whether the financial chain is internally consistent and ready to report.")
    reconciliation_notes: str = Field(default="", description="Whether Revenue -> Expenses -> Profit -> Cash Flow actually ties out across the chain.")
    assumption_concerns: list[str] = Field(default_factory=list, description="Assumptions that look unrealistic or unsupported (e.g. an unsupported growth rate, a CAC not backed by the research brief, pricing not backed by competitor/customer evidence).")
    cross_agent_contradictions: list[str] = Field(default_factory=list, description="Numbers that disagree across agents or against the Business Plan (e.g. a customer count in Revenue that doesn't match the Business Plan's).")
    gaps: list[str] = Field(default_factory=list, description="Other inconsistencies or missing coverage found across the analyses.")
    rework_notes: str = Field(default="", description="If not approved, specific guidance for the Financial Model Agent's rework pass.")
    summary: str = Field(description="Short summary of the review.")
