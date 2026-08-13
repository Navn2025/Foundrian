from pydantic import BaseModel, Field


class CallLogEntry(BaseModel):
    """One real LLM call — the atomic unit of the global, LangSmith-style
    trace log in agents/cost_tracker.py. Every agent call across the whole
    process run appends one of these, independent of any track_cost() scope
    boundary, so the full run can be inspected or exported after the fact."""

    timestamp: str = Field(description="ISO 8601 UTC.")
    scope: str = Field(default="", description="The track_cost() label active when this call happened (e.g. 'Business Manager'), empty if none was active.")
    agent: str = Field(description="The agent variable name in agents/registry.py.")
    provider: str = Field(description="The provider prefix from the pydantic-ai model string, e.g. 'groq', 'openai', 'anthropic', 'google', 'ollama'.")
    model: str = Field(description="The full pydantic-ai model string, e.g. 'groq:llama-3.3-70b-versatile'.")
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    priced: bool = Field(default=True, description="False when this model wasn't found in litellm's cost map — cost_usd is 0.0 and NOT a real zero, see ModelCostSummary.unpriced_requests.")
    is_retry: bool = False


class ModelCostSummary(BaseModel):
    """Cost grouped by model — what the user actually asked for ('cost
    tracking for each and every model'), independent of which agent or team
    made the call."""

    model: str
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    unpriced_requests: int = Field(default=0, description="Requests to this model that litellm has no cost data for — their tokens are counted above but their cost_usd contribution is 0.0, not a real zero. See GlobalCostSummary.unpriced_models.")


class GlobalCostSummary(BaseModel):
    """The whole process run, grouped by model — see
    agents/cost_tracker.py's global_summary(). Independent of the per-team
    CostReport scopes; this is the top-level 'every model, every call' view."""

    by_model: list[ModelCostSummary] = Field(default_factory=list, description="Most expensive model first.")
    total_requests: int = 0
    total_retries: int = 0
    total_cost_usd: float = 0.0
    unpriced_models: list[str] = Field(default_factory=list, description="Models actually called that litellm has no cost data for — total_cost_usd understates the real cost by whatever these models actually charge.")
    summary: str = Field(default="")


class AgentCostEntry(BaseModel):
    """One agent's accumulated usage within a tracked scope (see
    agents/cost_tracker.py). Multiple calls to the same agent within one
    scope (e.g. a rework pass re-running an analyst) accumulate into a
    single entry rather than producing duplicates."""

    agent: str = Field(description="The agent variable name in agents/registry.py, e.g. 'market_analyst_agent'.")
    model: str = Field(description="The underlying model string, e.g. 'groq:llama-3.3-70b-versatile'.")
    requests: int = Field(default=0, description="Number of LLM API calls made.")
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    retries: int = Field(default=0, description="Retries triggered by a rate-limited (429) response — see LazyAgent.run.")
    cost_usd: float = Field(default=0.0, description="input_tokens/output_tokens priced via litellm's cost map.")
    unpriced_requests: int = Field(default=0, description="Requests where litellm had no cost data for this model — see CallLogEntry.priced.")


class CostReport(BaseModel):
    """Cost breakdown for one tracked scope — typically one execution team's
    subgraph run, produced by agents/cost_tracker.py's track_cost() context
    manager. Deliberately does not claim a dollar figure for web search or
    embeddings: this system makes no embedding calls today, and web search
    provider pricing (Tavily/Exa/Firecrawl) depends on the caller's own plan
    tier, which this codebase has no way to know — call counts are reported
    instead of a guessed cost."""

    label: str = Field(description="What this report covers, e.g. 'Business Manager'.")
    entries: list[AgentCostEntry] = Field(default_factory=list, description="Per-agent breakdown, most expensive first.")
    by_model: list[ModelCostSummary] = Field(default_factory=list, description="The same calls regrouped by model instead of by agent — most expensive first.")
    web_search_calls: int = Field(default=0, description="Search-provider calls made in this scope — not priced, see class docstring.")
    requests: int = Field(default=0, description="Total LLM requests across all agents in this scope.")
    retries: int = Field(default=0, description="Total retries across all agents in this scope.")
    input_tokens: int = Field(default=0)
    output_tokens: int = Field(default=0)
    llm_cost_usd: float = Field(default=0.0)
    total_cost_usd: float = Field(default=0.0, description="Currently equal to llm_cost_usd — the only priced component. Kept as its own field so a priced web-search or embedding component can be added later without changing every caller.")
    summary: str = Field(default="", description="One-line human-readable summary, e.g. '12 requests, 8,430 tokens, $0.0142.'")
