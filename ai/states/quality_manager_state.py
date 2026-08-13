from models.quality import ConsistencyReport, GroundingReport, OutputValidationReport, QualityDecision
from states.execution_state import ExecutionState


class QualityManagerState(ExecutionState):
    """Extends ExecutionState (TypedDict inheritance) rather than
    duplicating its fields under a new name. nodes/quality_nodes.py's rework
    nodes re-invoke the six team node functions from nodes/execution_nodes.py
    directly, and those are typed against ExecutionState, reading
    execution_plan/discovery_report/each team's upstream plan dependencies
    via state.get(...) — a state that IS an ExecutionState (plus these
    quality-specific fields) satisfies them with no translation layer, and
    ExecutionState stays the single source of truth for what those six
    functions need."""

    # Cross-team check outputs — see models/quality.py
    consistency_report: ConsistencyReport | None
    grounding_report: GroundingReport | None
    output_validation: OutputValidationReport | None
    quality_decision: QualityDecision | None

    # Bounds the quality_decision -> rework -> quality_decision loop,
    # independent of any one team's own internal rework_count (already spent
    # inside that team's own subgraph before its plan ever reached here).
    quality_rework_count: int
