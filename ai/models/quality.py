from typing import Literal

from pydantic import BaseModel, Field

# Mirrors nodes/execution_nodes.py's _TEAM_KEYWORDS keys exactly. Used by
# Contradiction/UnsupportedClaim/OutputValidationIssue, where any team —
# including ui_manager — can legitimately be named.
TeamName = Literal[
    "business_manager",
    "product_manager",
    "engineering_team",
    "finance_team",
    "growth_manager",
    "investor_manager",
    "ui_manager",
]

# QualityDecision.failed_team is deliberately narrower than TeamName: it's
# fed straight into nodes/quality_nodes.py's _REWORK_TARGETS to dispatch a
# headless rework of that team's own subgraph by re-invoking its plain
# wrapper function from nodes/execution_nodes.py (business_manager_node,
# etc.). ui_manager has no such function — it's composed as a direct
# subgraph node specifically so its human-in-the-loop interrupts propagate
# correctly (see graphs/ui_manager_graph.py) — and re-running it headlessly
# would mean re-triggering its own approval interrupts mid-quality-check,
# which doesn't make sense the way a batch team's rework does. The Quality
# Reviewer can still name a UI-related problem in its free-text issues; it
# just can't set failed_team to a team with no automated rework path.
ReworkableTeamName = Literal[
    "business_manager",
    "product_manager",
    "engineering_team",
    "finance_team",
    "growth_manager",
    "investor_manager",
]


class Contradiction(BaseModel):
    team_a: TeamName = Field(description="First team involved in the conflict.")
    team_b: TeamName = Field(description="Second team involved in the conflict.")
    claim_a: str = Field(description="The specific claim from team_a's plan.")
    claim_b: str = Field(description="The specific claim from team_b's plan that conflicts with claim_a.")
    explanation: str = Field(description="Why these two claims cannot both be true.")


class ConsistencyReport(BaseModel):
    """Cross-team check none of the six teams' own internal Review agents can
    do themselves — each only looks inside its own chain, never at the other
    five teams' plans."""

    is_consistent: bool = Field(description="Whether the six plans are free of direct contradictions.")
    contradictions: list[Contradiction] = Field(default_factory=list, description="Direct conflicts between two teams' claims, named explicitly.")
    summary: str = Field(description="Short summary of the consistency check.")


class UnsupportedClaim(BaseModel):
    team: TeamName = Field(description="The team whose plan makes this claim.")
    claim: str = Field(description="The specific claim that looks unsupported.")
    reason: str = Field(description="Why the Discovery Report gives no basis for this claim.")


class GroundingReport(BaseModel):
    """Checks each plan's key claims against the Discovery Report — the only
    ground-truth evidence available (no live web search is wired to this
    system). Consolidates the diagram's separate Fact Checker / Hallucination
    Detector / Evidence Validator into one check, since without live search
    all three reduce to the same thing."""

    is_grounded: bool = Field(description="Whether every checked claim across the six plans traces back to the Discovery Report.")
    unsupported_claims: list[UnsupportedClaim] = Field(default_factory=list, description="Claims that look fabricated or unsupported by the Discovery Report.")
    summary: str = Field(description="Short summary of the grounding check.")


class OutputValidationIssue(BaseModel):
    team: TeamName = Field(description="The team whose plan has the structural problem.")
    issue: str = Field(description="The specific structural problem found.")


class OutputValidationReport(BaseModel):
    """Deterministic structural-completeness check — NOT an LLM agent.
    pydantic-ai's structured outputs already guarantee schema validity, so
    there's no malformed-JSON case to catch; this instead catches a plan
    that's None despite its team being selected, an empty narrative field, or
    suspiciously empty list fields for a team that should have populated
    them. See nodes/quality_nodes.py's output_validator_node."""

    is_valid: bool = Field(description="Whether every selected team's plan passed the structural checks.")
    issues: list[OutputValidationIssue] = Field(default_factory=list)
    summary: str = Field(description="Short summary of the structural check.")


class QualityDecision(BaseModel):
    """The final gate over the whole six-team execution output — aggregates
    the Consistency, Grounding, and Output Validation reports into a rubric
    score and verdict. A REVISION_NEEDED names exactly one team most
    responsible so nodes/quality_nodes.py's should_rework can dispatch a
    targeted rework of just that team's own subgraph — the same
    single-stage-not-a-list convention as every team's own internal Review
    (e.g. ProductReview.failed_stage)."""

    verdict: Literal["PASS", "REVISION_NEEDED"]
    failed_team: ReworkableTeamName | None = Field(default=None, description="The single team most responsible for the most severe issue found. Required when verdict is REVISION_NEEDED, must be omitted/null when verdict is PASS. Excludes ui_manager — see ReworkableTeamName.")
    consistency_score: int = Field(ge=1, le=5, description="1-5 from the Consistency Report's severity, 5 is best.")
    grounding_score: int = Field(ge=1, le=5, description="1-5 from the Grounding Report's severity, 5 is best.")
    completeness_score: int = Field(ge=1, le=5, description="1-5 from the Output Validation Report's severity, 5 is best.")
    overall_score: int = Field(ge=1, le=5, description="Overall score — should follow from the three dimension scores, not be assigned independently.")
    issues: list[str] = Field(default_factory=list, description="Concrete problems driving the verdict, drawn from the three reports. Empty when verdict is PASS.")
    summary: str = Field(description="Short summary of the quality decision.")
