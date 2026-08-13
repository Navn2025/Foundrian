// Mirrors ai/server/events.py's GROUP_ORDER — kept in sync by hand (see that
// file's module note on why the pipeline's real streaming granularity is
// uneven: 6 of the 7 execution teams are one atomic node each).
export const GROUP_ORDER = [
  "Understanding Your Idea",
  "Naming",
  "Research",
  "Business Manager",
  "Product Manager",
  "Engineering Team",
  "Finance Team",
  "Growth Manager",
  "Investor Manager",
  "Quality Review",
  "UI Manager",
] as const;

export type Group = (typeof GROUP_ORDER)[number];

// The three groups here run strictly one after another before execution
// fans out — used by pipelineState.ts to retroactively mark an earlier
// phase "done" the moment the next one's first event arrives, since some of
// them (Naming in particular) have no single reliable "this phase is over"
// node name to key off of.
export const SEQUENTIAL_PREFIX: Group[] = ["Understanding Your Idea", "Naming", "Research"];

// Node names whose arrival means that group's forward work is complete —
// only needed for groups with more than one node_update and no atomic
// single-node shortcut (see the six team groups, handled separately in
// pipelineState.ts since each of those is exactly one node_update, full stop).
export const TERMINAL_NODE: Partial<Record<Group, string[]>> = {
  "Understanding Your Idea": ["enhance_prompt"],
  Research: ["research_supervisor_node"],
  "UI Manager": ["ui_report", "skip"],
};

// agent (LazyAgent.name, i.e. its output_type's class name — see
// agents/registry.py) -> group, for the one phase whose LLM calls carry no
// track_cost() scope AND whose own node_update is a single atomic node
// hiding several minutes of internal work: Research's "deep_research" node.
// The six execution teams don't need this map — their cost events' `scope`
// field already equals the group name exactly (see server/runs.py's
// cost_callback).
const AGENT_GROUP: Record<string, Group> = {
  ResearchPlan: "Research",
  QueryPlan: "Research",
  ResearchAnalysis: "Research",
  DiscoveryReport: "Research",
  ExecutionPlan: "Research",
};

export function groupForCostEvent(scope: string, agent: string): Group | null {
  if ((GROUP_ORDER as readonly string[]).includes(scope)) return scope as Group;
  return AGENT_GROUP[agent] ?? null;
}
