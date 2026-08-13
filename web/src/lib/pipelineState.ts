import type { SSEEvent } from "./types";
import { GROUP_ORDER, type Group, SEQUENTIAL_PREFIX, TERMINAL_NODE, groupForCostEvent } from "./groups";

export type StageStatus = "pending" | "running" | "done";

export interface ActivityItem {
  ts: string;
  agent: string;
  model: string;
  cost_usd: number;
  is_retry: boolean;
}

export interface PipelineState {
  groupStatus: Record<Group, StageStatus>;
  activity: ActivityItem[];
  totalCostUsd: number;
  isDone: boolean;
  isError: boolean;
  errorMessage: string | null;
  isStopped: boolean;
  startupName: string | null;
  currentQuestion: string | null;
}

// These six are each exactly one node_update, full stop — see
// server/events.py's module note on why the six imperatively-invoked
// execution teams are atomic from the stream's point of view.
const ATOMIC_TEAM_GROUPS: Group[] = [
  "Business Manager",
  "Product Manager",
  "Engineering Team",
  "Finance Team",
  "Growth Manager",
  "Investor Manager",
];

const ACTIVITY_LIMIT = 50;

function initialGroupStatus(): Record<Group, StageStatus> {
  const status = {} as Record<Group, StageStatus>;
  for (const g of GROUP_ORDER) status[g] = "pending";
  return status;
}

export function initialPipelineState(seed?: {
  currentQuestion?: string | null;
  startupName?: string | null;
}): PipelineState {
  return {
    groupStatus: initialGroupStatus(),
    activity: [],
    totalCostUsd: 0,
    isDone: false,
    isError: false,
    errorMessage: null,
    isStopped: false,
    startupName: seed?.startupName ?? null,
    currentQuestion: seed?.currentQuestion ?? null,
  };
}

function markSequentialPrefixDone(status: Record<Group, StageStatus>, upTo: Group): void {
  const idx = SEQUENTIAL_PREFIX.indexOf(upTo);
  if (idx < 0) return;
  for (let i = 0; i < idx; i++) status[SEQUENTIAL_PREFIX[i]] = "done";
}

export function applyEvent(state: PipelineState, event: SSEEvent): PipelineState {
  switch (event.type) {
    case "node_update": {
      const groupStatus = { ...state.groupStatus };
      const group = event.group as Group;

      if (ATOMIC_TEAM_GROUPS.includes(group)) {
        groupStatus[group] = "done";
      } else {
        if (SEQUENTIAL_PREFIX.includes(group)) markSequentialPrefixDone(groupStatus, group);
        const terminals = TERMINAL_NODE[group] ?? [];
        groupStatus[group] = terminals.includes(event.node) ? "done" : "running";
      }

      return { ...state, groupStatus };
    }

    case "cost": {
      const group = groupForCostEvent(event.scope, event.agent);
      const groupStatus =
        group && state.groupStatus[group] === "pending"
          ? { ...state.groupStatus, [group]: "running" as StageStatus }
          : state.groupStatus;

      const activity = [
        { ts: event.ts, agent: event.agent, model: event.model, cost_usd: event.cost_usd, is_retry: event.is_retry },
        ...state.activity,
      ].slice(0, ACTIVITY_LIMIT);

      return { ...state, groupStatus, activity, totalCostUsd: state.totalCostUsd + event.cost_usd };
    }

    case "interrupt":
      return { ...state, currentQuestion: event.question };

    case "status":
      // Posted right after an answer is submitted, or right after a
      // stopped/crashed/errored run is resumed — either way the run is live
      // again: the question just answered is no longer current, and a prior
      // error/stop (if any) no longer reflects where the run stands.
      // Subsequent node_update/cost events re-derive real group progress on
      // their own.
      return { ...state, currentQuestion: null, isError: false, errorMessage: null, isStopped: false };

    case "done": {
      const groupStatus = { ...state.groupStatus };
      for (const g of GROUP_ORDER) groupStatus[g] = "done";
      return { ...state, groupStatus, isDone: true, startupName: event.startup_name, currentQuestion: null };
    }

    case "error":
      return { ...state, isError: true, errorMessage: event.message };

    case "stopped":
      return { ...state, isStopped: true };

    default:
      return state;
  }
}

export function reducePipelineEvents(
  events: SSEEvent[],
  seed?: { currentQuestion?: string | null; startupName?: string | null },
): PipelineState {
  return events.reduce(applyEvent, initialPipelineState(seed));
}
