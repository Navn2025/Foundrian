import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { createRun, listRuns } from "../lib/api";
import { GROUP_ORDER } from "../lib/groups";
import type { RunSummary } from "../lib/types";
import { StatusDot } from "../components/StatusBadge";
import Button from "../components/ui/Button";
import Skeleton from "../components/ui/Skeleton";
import ThemeToggle from "../components/ui/ThemeToggle";
import { IconAlert, IconArrowRight } from "../components/icons";

const EXAMPLES = ["An AI doctor for rural villages", "A marketplace for used lab equipment"];

function relativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return "";
  const mins = Math.round((Date.now() - then) / 60000);
  if (mins < 1) return "now";
  if (mins < 60) return `${mins}m`;
  const hours = Math.round(mins / 60);
  if (hours < 24) return `${hours}h`;
  const days = Math.round(hours / 24);
  return days < 30 ? `${days}d` : new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

export default function Home() {
  const navigate = useNavigate();
  const [idea, setIdea] = useState("");
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runs, setRuns] = useState<RunSummary[] | null>(null);
  const [runsError, setRunsError] = useState(false);

  useEffect(() => {
    listRuns()
      .then(setRuns)
      .catch(() => {
        setRuns([]);
        setRunsError(true);
      });
  }, []);

  async function handleStart() {
    if (!idea.trim() || starting) return;
    setStarting(true);
    setError(null);
    try {
      const { run_id } = await createRun(idea.trim());
      navigate(`/runs/${run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start run");
      setStarting(false);
    }
  }

  return (
    <div>
      {/* --- masthead ----------------------------------------------------- */}
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-5 py-4 sm:px-8">
        <span className="font-eyebrow text-xs text-text">Foundrian</span>
        <ThemeToggle />
      </header>

      {/* --- hero band -----------------------------------------------------
          Full-bleed forest field. The page's one big contrast move: the
          headline, the input and the CTA all land above the fold against it,
          instead of floating in cream. */}
      <section className="bg-hero text-hero-ink">
        <div className="mx-auto grid max-w-6xl gap-10 px-5 py-12 sm:px-8 lg:grid-cols-[1.15fr_0.85fr] lg:gap-16 lg:py-16">
          {/* left: pitch + composer */}
          <div className="min-w-0">
            <h1 className="swash font-display text-[2.9rem] leading-[0.92] tracking-tight text-hero-ink sm:text-6xl">
              Build your startup with an AI co-founder
            </h1>
            <p className="mt-5 max-w-md text-[0.95rem] leading-relaxed text-hero-dim">
              Describe an idea. Eleven agents research the market, model the business, write the PRD,
              design the architecture, and build the pitch.
            </p>

            <div className="mt-8 rounded-2xl bg-hero-card p-5 shadow-lift sm:p-6">
              <label htmlFor="idea" className="font-eyebrow text-[0.6rem] text-hero-card-dim">
                Your idea
              </label>
              <textarea
                id="idea"
                value={idea}
                onChange={(e) => setIdea(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) handleStart();
                }}
                rows={2}
                placeholder="I want to build an AI doctor for villages."
                className="mt-2.5 w-full resize-none border-0 bg-transparent p-0 font-secondary text-xl leading-snug text-hero-card-ink outline-none placeholder:text-hero-card-dim/60 sm:text-2xl"
              />

              {error && (
                <p className="mt-3 flex items-center gap-2 text-sm text-err">
                  <IconAlert className="h-4 w-4 shrink-0" />
                  {error}
                </p>
              )}

              <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-hero-card-dim/20 pt-4">
                <Button
                  variant="primary"
                  size="md"
                  onClick={handleStart}
                  disabled={!idea.trim()}
                  loading={starting}
                >
                  {starting ? "Starting" : "Start building"}
                  {!starting && <IconArrowRight className="h-4 w-4" />}
                </Button>
                <span className="hidden font-mono text-[0.7rem] text-hero-card-dim sm:inline">⌘↵</span>
                <span className="ml-auto flex flex-wrap items-center gap-x-3 gap-y-1">
                  {EXAMPLES.map((example) => (
                    <button
                      key={example}
                      type="button"
                      onClick={() => setIdea(example)}
                      className="text-xs text-hero-card-dim underline decoration-hero-card-dim/30 underline-offset-4 transition-colors hover:text-hero-card-ink hover:decoration-accent"
                    >
                      {example}
                    </button>
                  ))}
                </span>
              </div>
            </div>
          </div>

          {/* right: the actual pipeline, as a contents page */}
          <aside className="min-w-0 lg:border-l lg:border-hero-dim/20 lg:pl-12">
            <p className="font-eyebrow text-[0.6rem] text-hero-dim">The eleven stages</p>
            <ol className="mt-4 grid grid-cols-2 gap-x-6 gap-y-0.5 lg:grid-cols-1">
              {GROUP_ORDER.map((group, i) => (
                <li
                  key={group}
                  className="flex items-baseline gap-3 border-b border-hero-dim/10 py-1.5 last:border-0"
                >
                  <span className="font-mono text-[0.65rem] tabular-nums text-hero-dim/60">
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <span className="min-w-0 truncate text-[0.82rem] text-hero-ink">{group}</span>
                </li>
              ))}
            </ol>
          </aside>
        </div>
      </section>

      {/* --- past runs -----------------------------------------------------
          A ruled list, not a card grid: rows can't stretch to a neighbour's
          height, columns stay aligned, and long ideas clamp to one line. */}
      <section className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <div className="flex items-baseline justify-between gap-4 pb-3">
          <h2 className="font-eyebrow text-[0.65rem] text-text-faint">Past runs</h2>
          {runs && runs.length > 0 && (
            <span className="font-numeric text-sm tabular-nums text-text-faint">{runs.length}</span>
          )}
        </div>

        {runs === null && (
          <ul className="border-t border-border">
            {[0, 1, 2, 3, 4].map((n) => (
              <li key={n} className="flex items-center gap-4 border-b border-border py-4">
                <Skeleton className="h-3.5 w-40" />
                <Skeleton className="h-3 w-56 max-sm:hidden" />
                <Skeleton className="ml-auto h-3 w-10" />
              </li>
            ))}
          </ul>
        )}

        {runs !== null && runs.length === 0 && (
          <p className="border-t border-border py-10 text-sm text-text-faint">
            {runsError
              ? "Couldn't reach the server — past runs will appear here once it's up."
              : "Nothing built yet. Your first run will show up here."}
          </p>
        )}

        {runs !== null && runs.length > 0 && (
          <ul className="border-t border-border">
            {runs.map((run) => (
              <li key={run.run_id}>
                <button
                  onClick={() => navigate(`/runs/${run.run_id}`)}
                  className="group flex w-full items-center gap-4 border-b border-border py-3.5 text-left transition-colors hover:bg-surface"
                >
                  <span className="min-w-0 flex-1 sm:flex sm:items-baseline sm:gap-4">
                    <span className="block truncate font-secondary text-[0.95rem] font-semibold text-text sm:max-w-[20rem] sm:shrink-0">
                      {run.startup_name || run.idea}
                    </span>
                    {run.startup_name && (
                      <span className="mt-0.5 block truncate text-sm text-text-faint sm:mt-0">{run.idea}</span>
                    )}
                  </span>

                  <span className="shrink-0">
                    <StatusDot status={run.status} />
                  </span>

                  <span className="w-8 shrink-0 text-right font-mono text-xs tabular-nums text-text-faint">
                    {relativeTime(run.created_at)}
                  </span>

                  <IconArrowRight className="h-3.5 w-3.5 shrink-0 text-transparent transition-colors group-hover:text-accent" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
