from typing import Literal

from pydantic import BaseModel, Field


class NameAnswer(BaseModel):
    """Name Routing Agent output — classifies the founder's raw answer to
    "What would you like to name your startup?" so nodes/naming_nodes.py
    never has to guess from keywords/regex whether they gave a real name or
    asked for suggestions (confirmed live: regex-based matching missed
    phrasings like "Suggest names for me")."""

    wants_suggestions: bool = Field(description="True if the founder is asking to be given name suggestions rather than providing a name themselves.")
    candidate_name: str | None = Field(default=None, description="The startup name the founder provided, exactly as given but with surrounding quotes/punctuation stripped. Must be None when wants_suggestions is True.")


class NameCandidate(BaseModel):
    name: str = Field(description="A candidate startup name.")
    rationale: str = Field(description="Why this name fits the startup's domain, problem, and target users.")
    style_notes: str = Field(default="", description="e.g. 'short, brandable', 'descriptive', 'evokes trust' — what kind of name this is.")


class NameSuggestions(BaseModel):
    """Naming Agent output — a ranked shortlist, not a single verdict. The
    top candidate is what nodes/naming_nodes.py sends to Name Validation."""

    candidates: list[NameCandidate] = Field(default_factory=list, description="Ranked best-first.")
    summary: str = Field(description="Short summary of the naming direction taken.")


class NameConflictFinding(BaseModel):
    source_title: str = Field(description="Title of the search result this finding is based on.")
    source_url: str = Field(description="URL of the search result this finding is based on.")
    concern: str = Field(description="What about this source suggests a naming conflict.")


class NameValidationResult(BaseModel):
    """Name Validation Agent output. status must follow from findings, not
    be asserted independently — see NAME_VALIDATION_AGENT_PROMPT. An empty
    findings list with status=CLEAR means the search genuinely turned up
    nothing concerning, not that no search was done."""

    name: str = Field(description="The candidate name being validated.")
    status: Literal["CLEAR", "POTENTIAL_CONFLICT", "LIKELY_TAKEN"]
    findings: list[NameConflictFinding] = Field(default_factory=list, description="Evidence backing the status. Empty only when status is CLEAR.")
    confidence: float = Field(ge=0, le=1)
    rationale: str = Field(description="Why this status, grounded in the findings (or their absence).")
    summary: str = Field(description="Short, user-facing summary of the validation result.")
