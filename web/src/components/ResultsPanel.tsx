import { downloadUrl, htmlPageUrl } from "../lib/api";
import type { PlanKey, RunSnapshot } from "../lib/types";
import { PLAN_GROUP, PLAN_LABELS, STAGE_THEME } from "../lib/stageTheme";
import Card, { CardTitle } from "./ui/Card";
import { buttonClass } from "./ui/buttonStyles";
import EmptyState from "./ui/EmptyState";
import { IconDoc, IconDownload, IconWindow } from "./icons";

function QualityMeter({ score }: { score: number }) {
  const filled = Math.round(Math.max(0, Math.min(5, score)));
  return (
    <div className="flex items-center gap-2">
      <div className="flex gap-1" role="img" aria-label={`Quality score ${score} out of 5`}>
        {[1, 2, 3, 4, 5].map((n) => (
          <span
            key={n}
            className={`h-1.5 w-6 rounded-full transition-colors ${n <= filled ? "bg-ok" : "bg-surface-3"}`}
          />
        ))}
      </div>
      <span className="font-numeric text-sm tabular-nums text-text-dim">{score}/5</span>
    </div>
  );
}

export default function ResultsPanel({
  snapshot,
  runId,
  live = false,
}: {
  snapshot: RunSnapshot;
  runId: string;
  /** True while the pipeline is still running — this panel is showing
   * whatever has landed so far, not the final result. */
  live?: boolean;
}) {
  const plans = Object.entries(snapshot.plans) as [PlanKey, RunSnapshot["plans"][PlanKey]][];
  const landed = plans.filter(([, plan]) => plan);
  const pending = plans.filter(([, plan]) => !plan);

  return (
    <div className="space-y-6">
      {/* --- header ------------------------------------------------------- */}
      <Card className={live ? "border-accent/40" : "border-ok/40"}>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
          <div className="min-w-0">
            <CardTitle className={live ? "text-accent" : "text-ok"}>
              {live ? "Landing as it goes" : "Delivered"}
            </CardTitle>
            <h2 className="swash mt-2 break-words font-display text-3xl leading-tight text-text sm:text-4xl">
              {snapshot.startup_name || "Your startup"}
            </h2>
            {live && (
              <p className="mt-1.5 text-sm text-text-dim">
                Still running — everything below fills in as each stage finishes.
              </p>
            )}
            {snapshot.quality_decision && (
              <div className="mt-3 flex flex-wrap items-center gap-3">
                <span className="font-eyebrow text-[0.62rem] text-text-faint">
                  {snapshot.quality_decision.verdict}
                </span>
                <QualityMeter score={snapshot.quality_decision.overall_score} />
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2 sm:ml-auto sm:shrink-0">
            {snapshot.discovery_report && (
              <a href={downloadUrl(runId, "report")} className={buttonClass("secondary", "sm")}>
                <IconDoc className="h-3.5 w-3.5" />
                Research
              </a>
            )}
            {snapshot.rendered_pages && (
              <a href={downloadUrl(runId, "html")} className={buttonClass("secondary", "sm")}>
                <IconWindow className="h-3.5 w-3.5" />
                Pages
              </a>
            )}
            <a href={downloadUrl(runId, "cost")} className={buttonClass("secondary", "sm")}>
              <IconDownload className="h-3.5 w-3.5" />
              Costs
            </a>
          </div>
        </div>

        {snapshot.quality_decision?.failed_team && (
          <p className="mt-4 border-t border-border pt-3 text-sm text-text-dim">
            Weakest area: <span className="text-text">{snapshot.quality_decision.failed_team}</span>
          </p>
        )}
      </Card>

      {/* --- plans -------------------------------------------------------- */}
      <section>
        <CardTitle className="mb-3">Deliverables</CardTitle>
        <div className="grid gap-4 sm:grid-cols-2">
          {landed.map(([key, plan]) => {
            const theme = STAGE_THEME[PLAN_GROUP[key]];
            const { Icon } = theme;
            return (
              plan && (
                <Card key={key} tone="paper" className="animate-rise flex flex-col">
                  <div className="flex items-center gap-2.5">
                    <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${theme.tint} ${theme.text}`}>
                      <Icon className="h-4 w-4" />
                    </span>
                    <h3 className="font-eyebrow text-[0.68rem] text-text">{PLAN_LABELS[key]}</h3>
                    <a
                      href={downloadUrl(runId, key)}
                      download={`${PLAN_LABELS[key].toLowerCase().replace(/[^a-z]+/g, "-")}.md`}
                      className="ml-auto shrink-0 rounded-full p-1.5 text-text-faint transition-colors hover:bg-surface-3 hover:text-text"
                      title={`Download ${PLAN_LABELS[key]} as Markdown`}
                    >
                      <IconDownload className="h-3.5 w-3.5" />
                    </a>
                  </div>
                  <p className="mt-3 text-sm leading-relaxed text-text-dim">{plan.summary}</p>
                  <span aria-hidden="true" className={`mt-4 h-0.5 w-10 rounded-full ${theme.dot}`} />
                </Card>
              )
            );
          })}

          {/* Not-yet-produced plans stay visible so the set reads as complete. */}
          {pending.map(([key]) => {
            const theme = STAGE_THEME[PLAN_GROUP[key]];
            const { Icon } = theme;
            return (
              <div
                key={key}
                className="flex items-center gap-2.5 rounded-2xl border border-dashed border-border px-5 py-4 opacity-70"
              >
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-surface-2 text-text-faint">
                  <Icon className="h-4 w-4" />
                </span>
                <h3 className="font-eyebrow text-[0.68rem] text-text-faint">{PLAN_LABELS[key]}</h3>
                <span className={`ml-auto font-eyebrow text-[0.58rem] ${theme.text} opacity-60`}>pending</span>
              </div>
            );
          })}
        </div>
      </section>

      {/* --- generated pages ---------------------------------------------- */}
      {snapshot.rendered_pages && (
        <section>
          <CardTitle className="mb-3">Generated screens</CardTitle>
          {snapshot.rendered_pages.length === 0 ? (
            <EmptyState icon={<IconWindow className="h-5 w-5" />} title="No screens yet" />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {snapshot.rendered_pages.map((page) => (
                <Card key={page.filename} padded={false} className="animate-rise overflow-hidden">
                  {/* Sandboxed with no allow-scripts/allow-same-origin — these
                      pages are LLM-generated, so the empty sandbox attribute
                      is the safest default for a preview iframe. */}
                  <iframe
                    srcDoc={page.html}
                    sandbox=""
                    title={page.screen}
                    loading="lazy"
                    className="h-52 w-full border-0 bg-white"
                  />
                  <div className="flex items-center gap-2 border-t border-border px-4 py-3">
                    <h4 className="min-w-0 flex-1 truncate text-sm text-text">{page.screen}</h4>
                    {!page.is_valid && (
                      <span className="shrink-0 font-eyebrow text-[0.55rem] text-warn">unverified</span>
                    )}
                    <a
                      href={htmlPageUrl(runId, page.filename)}
                      download={page.filename}
                      className="shrink-0 rounded-full p-1.5 text-text-faint transition-colors hover:bg-surface-2 hover:text-text"
                      title={`Download ${page.screen}`}
                    >
                      <IconDownload className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
