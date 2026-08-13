from typing import Literal

from pydantic import BaseModel, Field

# Every stage the Engineering Review can send back for a targeted rework —
# see route_review in nodes/engineering_team_nodes.py, which maps each of
# these directly to a graph node name.
EngineeringStageName = Literal[
    "requirement_analyzer",
    "architecture",
    "tech_stack",
    "database",
    "system_design",
    "api_design",
    "security",
    "performance",
    "testing",
    "devops",
    "observability",
]


class EngineeringBrief(BaseModel):
    """Orchestrator output — focuses every downstream engineering agent on
    the Supervisor's specific objective and the Product Report instead of a
    generic pass over the Discovery Report."""

    focus_areas: list[str] = Field(default_factory=list, description="What the team should specifically build/design for this objective.")
    key_constraints: list[str] = Field(default_factory=list, description="Hard constraints from the Discovery Report, Product Report, or named regulations.")
    priority_notes: str = Field(default="", description="Any framing the team needs before starting.")


class RequirementItem(BaseModel):
    id: str = Field(description="e.g. FR-01, NFR-01 — stable so downstream agents (Testing, Review) can reference it.")
    description: str


class RequirementAnalysis(BaseModel):
    functional_requirements: list[RequirementItem] = Field(default_factory=list, description="IDs prefixed FR-.")
    non_functional_requirements: list[RequirementItem] = Field(default_factory=list, description="IDs prefixed NFR-.")
    dependencies: list[str] = Field(default_factory=list, description="External or internal dependencies implied by the requirements (third-party APIs, other services, data sources).")
    constraints: list[str] = Field(default_factory=list, description="Hard constraints from the Discovery Report or Product Report.")
    scale_assumptions: list[str] = Field(default_factory=list, description="Assumed scale — expected users, request volume, data volume.")
    security_requirements: list[str] = Field(default_factory=list, description="Security-specific requirements called out separately from general NFRs.")
    assumptions: list[str] = Field(default_factory=list, description="Assumptions made to fill gaps the input left open.")


class ArchitectureComponent(BaseModel):
    name: str
    responsibility: str
    rationale: str = Field(description="Why this component exists.")


class ArchitectureDesign(BaseModel):
    style: str = Field(description="e.g. monolith, modular monolith, microservices, event-driven, serverless.")
    data_flow: list[str] = Field(default_factory=list, description="Ordered high-level flow, e.g. ['Frontend', 'API Gateway', 'Backend', 'Services', 'Database', 'Cache', 'Message Queue', 'Workers'].")
    components: list[ArchitectureComponent] = Field(default_factory=list, description="Major system components, each with why it exists.")
    overview: str = Field(description="How the components fit together.")
    rationale: str = Field(description="Why this style/shape fits the requirements and constraints, over the alternatives.")


class TechStackChoice(BaseModel):
    frontend: str = ""
    backend: str = ""
    database: str = ""
    cache: str = ""
    queue: str = ""
    storage: str = ""
    authentication: str = ""
    ai_ml: str = ""
    infrastructure: str = ""
    monitoring: str = ""
    technologies: list[str] = Field(default_factory=list, description="Flat list of every technology named in the category fields above, for downstream consumers.")
    trade_offs: list[str] = Field(default_factory=list, description="One line per non-obvious choice: requirement -> candidates considered -> trade-off -> decision.")
    rationale: str = ""


class DatabaseEntity(BaseModel):
    name: str
    fields: list[str] = Field(default_factory=list)
    relationships: list[str] = Field(default_factory=list, description="How this entity relates to others, e.g. 'belongs to Project'.")


class DatabaseIndex(BaseModel):
    target: str = Field(description="e.g. 'users.email'.")
    index_type: str = Field(description="e.g. UNIQUE, INDEX, COMPOSITE.")
    reason: str = ""


class DatabaseDesign(BaseModel):
    databases: list[str] = Field(default_factory=list, description="Every datastore used — relational, document, cache, vector, object storage — not just one.")
    entities: list[DatabaseEntity] = Field(default_factory=list)
    indexes: list[DatabaseIndex] = Field(default_factory=list)
    scaling_strategy: list[str] = Field(default_factory=list, description="Read replicas, partitioning, sharding, caching, connection pooling — whichever apply.")
    overview: str = ""
    rationale: str = ""


class LoadScenario(BaseModel):
    scale: str = Field(description="e.g. '10 users', '10,000 users'.")
    design: str = Field(description="What the system looks like at this scale.")


class SystemDesignNotes(BaseModel):
    scalability_approach: str = ""
    availability_approach: str = ""
    reliability_approach: str = ""
    consistency_model: str = ""
    fault_tolerance: list[str] = Field(default_factory=list)
    load_scenarios: list[LoadScenario] = Field(default_factory=list, description="How the design changes as scale grows.")
    key_data_flows: list[str] = Field(default_factory=list, description="Each names the components it passes through, in order.")
    tradeoffs: list[str] = Field(default_factory=list)


class APIEndpoint(BaseModel):
    method: str = Field(description="e.g. GET, POST, PATCH, DELETE.")
    path: str
    description: str = ""
    request_schema: str = ""
    response_schema: str = ""
    auth_required: bool = True


class APIDesign(BaseModel):
    style: str = Field(description="e.g. REST, GraphQL, RPC, WebSockets, events.")
    endpoints: list[APIEndpoint] = Field(default_factory=list)
    authentication: str = ""
    authorization: str = ""
    error_format: str = Field(default="", description="The shape of an error response, e.g. a JSON example with code/message.")
    status_codes: list[str] = Field(default_factory=list, description="Status codes used and what they mean in this API.")
    pagination: str = ""
    rate_limiting: str = ""
    versioning: str = ""
    idempotency: str = ""
    overview: str = ""


class ThreatModelEntry(BaseModel):
    asset: str
    threat: str
    attack_vector: str
    risk: str = Field(description="e.g. low, medium, high, critical.")
    mitigation: str


class SecurityReview(BaseModel):
    threat_model: list[ThreatModelEntry] = Field(default_factory=list)
    authentication_strategy: str = ""
    authorization_strategy: str = ""
    encryption: list[str] = Field(default_factory=list, description="Encryption at rest / in transit, secrets management.")
    input_validation: list[str] = Field(default_factory=list, description="SQLi/XSS/CSRF and other injection defenses.")
    rate_limiting: str = ""
    dependency_scanning: str = ""
    compliance_requirements: list[str] = Field(default_factory=list, description="Named regulations/certifications this design must satisfy.")


class PerformanceReview(BaseModel):
    expected_load: str = Field(default="", description="e.g. requests/minute, concurrent users.")
    expected_bottlenecks: list[str] = Field(default_factory=list)
    optimizations: list[str] = Field(default_factory=list)
    caching_strategy: str = ""
    targets: list[str] = Field(default_factory=list, description="Concrete targets, e.g. p95 latency, throughput, DB connection pool size.")


class TestCase(BaseModel):
    requirement_id: str = Field(description="The Requirement Analysis ID this covers, e.g. FR-01.")
    scenario: str
    expected_result: str


class TestStrategy(BaseModel):
    test_types: list[str] = Field(default_factory=list, description="e.g. unit, integration, e2e, load, security, regression.")
    test_cases: list[TestCase] = Field(default_factory=list, description="Maps requirements to concrete test scenarios.")
    coverage_targets: str = ""
    tooling: list[str] = Field(default_factory=list)


class DevOpsPlan(BaseModel):
    ci_cd_pipeline: list[str] = Field(default_factory=list, description="Ordered pipeline stages, e.g. ['lint', 'test', 'build image', 'push to registry', 'deploy'].")
    containerization: str = ""
    orchestration: str = Field(default="", description="e.g. Kubernetes, ECS, none.")
    infrastructure_as_code: str = Field(default="", description="e.g. Terraform, Pulumi, none.")
    deployment_strategy: str = ""
    environments: list[str] = Field(default_factory=list)
    secrets_management: str = ""
    rollback_strategy: str = ""


class ObservabilityPlan(BaseModel):
    logging: str = ""
    metrics: list[str] = Field(default_factory=list)
    tracing: str = ""
    alerting: list[str] = Field(default_factory=list)
    health_checks: list[str] = Field(default_factory=list)


class EngineeringReview(BaseModel):
    """Last check before the Engineering Report is written. A FAIL names the
    single stage most responsible so the pipeline can re-run only that
    agent — see route_review in nodes/engineering_team_nodes.py — instead
    of restarting the whole chain."""

    verdict: Literal["PASS", "FAIL"]
    failed_stage: EngineeringStageName | None = Field(default=None, description="The single stage to re-run. Required when verdict is FAIL, must be omitted/null when verdict is PASS.")
    issues: list[str] = Field(default_factory=list, description="Concrete problems to fix. Empty when verdict is PASS.")
    summary: str = Field(description="Short summary of the review.")
