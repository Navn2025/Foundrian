import { useEffect, useRef, useState } from "react";
import type { ActivityItem } from "../lib/pipelineState";
import Card, { CardTitle } from "./ui/Card";
import { IconCoins, IconRefresh } from "./icons";

/** Eases the displayed total toward the real one so spend reads as a climb. */
function useCountUp(target: number): number {
  const [shown, setShown] = useState(target);
  const frame = useRef<number | undefined>(undefined);
  const from = useRef(target);
  const start = useRef(0);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setShown(target);
      return;
    }

    from.current = shown;
    start.current = performance.now();

    const tick = (now: number) => {
      const t = Math.min(1, (now - start.current) / 600);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(from.current + (target - from.current) * eased);
      if (t < 1) frame.current = requestAnimationFrame(tick);
    };

    frame.current = requestAnimationFrame(tick);
    return () => {
      if (frame.current !== undefined) cancelAnimationFrame(frame.current);
    };
    // Intentionally keyed on `target` only — `shown` is read as the animation's
    // starting point, and depending on it would restart the tween every frame.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target]);

  return shown;
}

export default function CostTicker({ totalCostUsd, activity }: { totalCostUsd: number; activity: ActivityItem[] }) {
  const shown = useCountUp(totalCostUsd);

  return (
    <Card className="flex h-full flex-col">
      <div className="flex items-start justify-between gap-3">
        <div>
          <CardTitle>Spend so far</CardTitle>
          <p className="mt-2 font-numeric text-5xl leading-none tracking-tight text-text tabular-nums">
            <span className="text-text-faint">$</span>
            {shown.toFixed(4)}
          </p>
        </div>
        <span className="rounded-full border border-border bg-surface-2 p-2 text-accent">
          <IconCoins className="h-4 w-4" />
        </span>
      </div>

      <div className="mt-5 border-t border-border pt-4">
        <CardTitle className="mb-2.5">Live activity</CardTitle>

        {activity.length === 0 ? (
          <p className="py-4 text-center text-xs text-text-faint">No model calls yet.</p>
        ) : (
          <ul
            aria-live="polite"
            aria-label="Live model activity"
            className="-mr-2 max-h-64 space-y-0.5 overflow-y-auto pr-2 font-mono text-[0.7rem]"
          >
            {activity.map((item, i) => (
              <li
                key={`${item.ts}-${i}`}
                className={`flex items-center gap-2 rounded-lg px-2 py-1.5 ${
                  i === 0 ? "animate-rise" : ""
                } ${item.is_retry ? "bg-warn/10" : "hover:bg-surface-2"}`}
              >
                <span
                  aria-hidden="true"
                  className={`h-1.5 w-1.5 shrink-0 rounded-full ${item.is_retry ? "bg-warn" : "bg-accent"}`}
                />
                <span className="min-w-0 flex-1 truncate text-text" title={item.agent}>
                  {item.agent}
                </span>
                {item.is_retry && (
                  <IconRefresh className="h-3 w-3 shrink-0 text-warn" />
                )}
                <span className="hidden shrink-0 truncate text-text-faint sm:inline" title={item.model}>
                  {item.model.replace(/^(anthropic|openai|google)\//, "")}
                </span>
                <span className="shrink-0 tabular-nums text-text-dim">${item.cost_usd.toFixed(4)}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
}
