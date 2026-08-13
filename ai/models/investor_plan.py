from pydantic import BaseModel, Field


class InvestorPlan(BaseModel):
    """The Investor Manager team's final report: is this company
    investment-ready, who should we approach, how much should we raise, and
    how should we present the opportunity."""

    investment_readiness: str = Field(description="A substantive multi-paragraph overall readiness verdict and the reasoning behind it — not a one-liner.")
    funding_requirement: str = Field(default="", description="A substantive multi-paragraph treatment of the Funding Strategy — amount, round, use of funds, and the reasoning behind them — not a one-liner.")
    investor_shortlist_summary: list[str] = Field(default_factory=list, description="From the Investor Target Analysis.")
    valuation_range: str = Field(default="", description="A substantive multi-paragraph treatment of the Valuation Analysis — always a range, with the reasoning behind it — not a one-liner.")
    executive_summary: str = Field(description="The investment thesis — lead with the headline in the first sentence, but still a full multi-paragraph treatment underneath it, not literally 60 seconds of text.")
    pitch_deck_highlights: list[str] = Field(default_factory=list)
    funding_story: str = Field(default="", description="A substantive multi-paragraph treatment of the Funding Story Analysis — not a one-liner.")
    qa_highlights: list[str] = Field(default_factory=list, description="Key Q&A points, including any weak areas flagged.")
    due_diligence_status: str = Field(default="", description="A substantive multi-paragraph treatment of overall diligence readiness, and any contradictions found — not a one-liner.")
    cap_table_summary: str = Field(default="", description="A substantive multi-paragraph treatment of the Cap Table Analysis — not a one-liner.")
    term_sheet_notes: str = Field(default="", description="A substantive multi-paragraph treatment of the Term Sheet Analysis. Must retain the not-legal-advice disclaimer regardless of length.")
    summary: str = Field(description="A thorough summary of the investment plan, at least 150-250 words — not a one-liner.")
