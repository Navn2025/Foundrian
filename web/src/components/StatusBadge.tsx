import type { RunStatus } from "../lib/types";
import Badge from "./ui/Badge";
import { IconAlert, IconCheck, IconClock, IconStop } from "./icons";

const STYLES: Record<RunStatus, string> = {
  running: "border-accent/40 bg-accent/10 text-accent",
  waiting_for_input: "border-warn/45 bg-warn/10 text-warn",
  finished: "border-ok/45 bg-ok/10 text-ok",
  error: "border-err/45 bg-err/10 text-err",
  stopped: "border-border-soft bg-surface-2 text-text-dim",
};

const LABELS: Record<RunStatus, string> = {
  running: "Running",
  waiting_for_input: "Needs you",
  finished: "Finished",
  error: "Error",
  stopped: "Stopped",
};

const DOT: Record<RunStatus, string> = {
  running: "bg-accent",
  waiting_for_input: "bg-warn",
  finished: "bg-ok",
  error: "bg-err",
  stopped: "bg-text-faint",
};

const TEXT: Record<RunStatus, string> = {
  running: "text-accent",
  waiting_for_input: "text-warn",
  finished: "text-text-faint",
  error: "text-err",
  stopped: "text-text-faint",
};

/**
 * The quiet variant, for dense lists where a full pill on every row would
 * turn the page into confetti. Finished runs deliberately read as neutral —
 * in a history list, "it worked" is the boring default.
 */
export function StatusDot({ status }: { status: RunStatus }) {
  return (
    <span className={`inline-flex items-center gap-2 ${TEXT[status]}`}>
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${DOT[status]} ${status === "running" ? "animate-halo" : ""}`} />
      <span className="hidden font-label text-[0.6rem] uppercase tracking-[0.1em] sm:inline">{LABELS[status]}</span>
    </span>
  );
}

export default function StatusBadge({ status }: { status: RunStatus }) {
  return (
    <Badge className={STYLES[status]} pulse={status === "running"}>
      {status === "waiting_for_input" && <IconClock className="h-3 w-3" />}
      {status === "finished" && <IconCheck className="h-3 w-3" />}
      {status === "error" && <IconAlert className="h-3 w-3" />}
      {status === "stopped" && <IconStop className="h-3 w-3" />}
      {LABELS[status]}
    </Badge>
  );
}
