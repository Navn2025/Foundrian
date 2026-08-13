import { GROUP_ORDER, type Group } from "../lib/groups";
import type { StageStatus } from "../lib/pipelineState";
import { STAGE_THEME } from "../lib/stageTheme";
import ProgressBar from "./ui/ProgressBar";
import { IconCheck } from "./icons";

export default function PipelineTracker({ groupStatus }: { groupStatus: Record<string, StageStatus> }) {
  const done = GROUP_ORDER.filter((g) => groupStatus[g] === "done").length;

  return (
    <div>
      <div className="mb-5 flex items-end justify-between gap-4">
        <div>
          <p className="font-numeric text-4xl leading-none tracking-tight text-text">
            {done}
            <span className="text-text-faint">/{GROUP_ORDER.length}</span>
          </p>
          <p className="mt-1 font-eyebrow text-[0.62rem] text-text-faint">stages complete</p>
        </div>
        <ProgressBar
          value={done}
          max={GROUP_ORDER.length}
          label={`${done} of ${GROUP_ORDER.length} stages complete`}
          className="w-32 pb-1.5 sm:w-44"
        />
      </div>

      <ol className="relative">
        {GROUP_ORDER.map((group, i) => {
          const status = groupStatus[group] ?? "pending";
          const theme = STAGE_THEME[group as Group];
          const { Icon } = theme;
          const isLast = i === GROUP_ORDER.length - 1;
          const active = status === "running";

          return (
            <li key={group} className="relative flex gap-3.5 pb-1.5 sm:gap-4">
              {/* connector */}
              {!isLast && (
                <span
                  aria-hidden="true"
                  className={`absolute left-[1.125rem] top-9 bottom-0 w-px sm:left-5 ${
                    status === "done" ? "bg-accent/45" : "bg-border"
                  }`}
                />
              )}

              {/* marker */}
              <span className="relative z-10 flex h-9 w-9 shrink-0 items-center justify-center sm:h-10 sm:w-10">
                {active && (
                  <span
                    aria-hidden="true"
                    className={`absolute inset-1 animate-halo rounded-full ${theme.dot} opacity-30`}
                  />
                )}
                <span
                  className={`relative flex h-9 w-9 items-center justify-center rounded-full border transition-colors duration-300 sm:h-10 sm:w-10 ${
                    status === "pending"
                      ? "border-dashed border-border bg-transparent text-text-faint"
                      : status === "running"
                        ? `${theme.edge} ${theme.tint} ${theme.text}`
                        : `border-transparent ${theme.tint} ${theme.text}`
                  }`}
                >
                  {status === "done" ? <IconCheck className="h-4 w-4" /> : <Icon className="h-4 w-4" />}
                </span>
              </span>

              {/* label */}
              <div
                className={`min-w-0 flex-1 rounded-xl px-3 py-2.5 transition-colors duration-300 ${
                  active ? `${theme.tint} border ${theme.edge}` : "border border-transparent"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <p
                    className={`truncate text-sm ${
                      status === "pending" ? "text-text-faint" : active ? `font-medium ${theme.text}` : "text-text"
                    }`}
                  >
                    {group}
                  </p>
                  {active && (
                    <span className={`shrink-0 font-eyebrow text-[0.58rem] ${theme.text}`}>working</span>
                  )}
                  {status === "done" && (
                    <span className="shrink-0 font-eyebrow text-[0.58rem] text-text-faint">done</span>
                  )}
                </div>
                {active && (
                  <div className="mt-2 h-0.5 w-full overflow-hidden rounded-full bg-border">
                    <div className={`h-full w-1/3 animate-sweep rounded-full ${theme.dot}`} />
                  </div>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
