import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { answerRun, getRun, resumeRun, stopRun, subscribeToRun } from "../lib/api";
import type { RunSnapshot, SSEEvent } from "../lib/types";
import { reducePipelineEvents } from "../lib/pipelineState";
import PipelineTracker from "../components/PipelineTracker";
import QuestionPanel from "../components/QuestionPanel";
import CostTicker from "../components/CostTicker";
import ResultsPanel from "../components/ResultsPanel";
import StatusBadge from "../components/StatusBadge";
import Card, { CardTitle } from "../components/ui/Card";
import Button from "../components/ui/Button";
import Skeleton from "../components/ui/Skeleton";
import ThemeToggle from "../components/ui/ThemeToggle";
import { IconAlert, IconArrowLeft, IconRefresh, IconStop } from "../components/icons";

export default function Run() {
  const { runId } = useParams<{ runId: string }>();
  const [snapshot, setSnapshot] = useState<RunSnapshot | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [events, setEvents] = useState<SSEEvent[]>([]);
  const [answerError, setAnswerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [resuming, setResuming] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [stopError, setStopError] = useState<string | null>(null);
  const unsubscribeRef = useRef<(() => void) | null>(null);

  // Shared by the mount effect and handleResume: closes any existing
  // subscription first, then resets the event log before opening a fresh
  // one. Resetting matters on resume — the server replays a run's full
  // buffered history to every new subscriber (including a stale "error"
  // event from before the resume), so starting from an empty array avoids
  // appending that history on top of what's already in state and
  // double-counting things like totalCostUsd.
  function connect(id: string) {
    unsubscribeRef.current?.();
    setEvents([]);
    unsubscribeRef.current = subscribeToRun(id, (event) => setEvents((prev) => [...prev, event]));
  }

  useEffect(() => {
    if (!runId) return;
    let cancelled = false;

    (async () => {
      try {
        const snap = await getRun(runId);
        if (cancelled) return;
        setSnapshot(snap);
      } catch (err) {
        if (!cancelled) setLoadError(err instanceof Error ? err.message : "Failed to load run");
        return;
      }

      if (cancelled) return;
      connect(runId);
    })();

    return () => {
      cancelled = true;
      unsubscribeRef.current?.();
      unsubscribeRef.current = null;
    };
  }, [runId]);

  const seed = useMemo(
    () => ({ currentQuestion: snapshot?.current_question ?? null, startupName: snapshot?.startup_name ?? null }),
    [snapshot?.current_question, snapshot?.startup_name],
  );
  const pipeline = useMemo(() => reducePipelineEvents(events, seed), [events, seed]);

  // Once the run finishes, the initial snapshot (fetched before any work was
  // done) is stale — refetch so ResultsPanel gets the real plans/costs/logo.
  useEffect(() => {
    if (pipeline.isDone && runId) {
      getRun(runId)
        .then(setSnapshot)
        .catch(() => {});
    }
  }, [pipeline.isDone, runId]);

  // Same refetch, but per-stage instead of only at the very end — each team
  // (and the research step) writes its result to the checkpoint as soon as
  // it finishes, well before the whole pipeline is done, so there's no
  // reason ResultsPanel has to wait for pipeline.isDone to show it. Keyed on
  // which groups are "done" (not the whole groupStatus object) so this only
  // fires when a stage actually completes, not on every "running" tick.
  const doneGroupsKey = useMemo(
    () =>
      Object.entries(pipeline.groupStatus)
        .filter(([, status]) => status === "done")
        .map(([group]) => group)
        .join(","),
    [pipeline.groupStatus],
  );
  useEffect(() => {
    if (!runId || !doneGroupsKey) return;
    getRun(runId)
      .then(setSnapshot)
      .catch(() => {});
  }, [doneGroupsKey, runId]);

  // Stopping is async on the server (cancelling the task just schedules the
  // CancelledError, registry.mark_stopped runs once _drive() actually
  // unwinds) — refetch once the "stopped" SSE event confirms it actually
  // landed, so snapshot.status catches up to "stopped" without a poll.
  useEffect(() => {
    if (pipeline.isStopped && runId) {
      getRun(runId)
        .then(setSnapshot)
        .catch(() => {});
    }
  }, [pipeline.isStopped, runId]);

  async function handleAnswer(text: string) {
    if (!runId || submitting) return;
    setSubmitting(true);
    setAnswerError(null);
    try {
      await answerRun(runId, text);
    } catch (err) {
      setAnswerError(err instanceof Error ? err.message : "Failed to submit answer");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResume() {
    if (!runId || resuming) return;
    setResuming(true);
    setLoadError(null);
    try {
      await resumeRun(runId);
      // Reconnect after the resume call returns, not before — the server
      // only creates the resumed run's queue synchronously inside
      // resume_crashed(), so reconnecting any earlier could race a fresh
      // subscribe() against it.
      connect(runId);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : "Failed to resume run");
    } finally {
      setResuming(false);
    }
  }

  // The server flips the run's persisted status and emits a "stopped" event;
  // the existing subscription stays open, so there is nothing to reconnect.
  async function handleStop() {
    if (!runId || stopping) return;
    setStopping(true);
    setStopError(null);
    try {
      await stopRun(runId);
      // Refetch rather than wait on the stream: the persisted status is what
      // the banner and badge key off, and it is already flipped by now.
      const snap = await getRun(runId);
      setSnapshot(snap);
    } catch (err) {
      setStopError(err instanceof Error ? err.message : "Failed to stop run");
    } finally {
      setStopping(false);
    }
  }

  if (loadError) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 font-eyebrow text-[0.65rem] text-text-dim hover:text-text"
        >
          <IconArrowLeft className="h-3.5 w-3.5" />
          Back
        </Link>
        <Card className="mt-6 border-err/40">
          <div className="flex items-start gap-3">
            <IconAlert className="mt-0.5 h-4 w-4 shrink-0 text-err" />
            <p className="text-sm text-err">{loadError}</p>
          </div>
        </Card>
      </div>
    );
  }

  if (!snapshot || !runId) {
    return (
      <div className="mx-auto max-w-5xl space-y-6 px-4 py-16 sm:px-6">
        <Skeleton className="h-8 w-64" />
        <div className="grid gap-4 md:grid-cols-[1fr_340px]">
          <Skeleton className="h-96 rounded-2xl" />
          <Skeleton className="h-56 rounded-2xl" />
        </div>
      </div>
    );
  }

  // Whatever's actually landed so far — not gated on the whole pipeline
  // being done, so ResultsPanel can show the research report or a team's
  // plan the moment that stage finishes.
  const hasResults =
    Boolean(snapshot.discovery_report) ||
    Object.values(snapshot.plans).some(Boolean) ||
    Boolean(snapshot.rendered_pages);

  const orphaned = snapshot.status === "running" && !snapshot.has_live_stream && events.length === 0;
  // pipeline.isError only reflects an "error" event actually seen in
  // `events` — on a fresh page load (or after a backend restart, which
  // wipes the in-memory event buffer/queues) that event may never have
  // replayed, even though the run's persisted status is "error". Fall
  // back to the snapshot's own status/error fields — those come from
  // runs.db, not the in-memory buffer, so they survive a restart.
  const isErrored = pipeline.isError || snapshot.status === "error";
  const errorMessage = pipeline.isError ? pipeline.errorMessage : snapshot.error;
  const isStopped = snapshot.status === "stopped";
  // Only offer Stop while there is actually something to interrupt.
  const canStop = !pipeline.isDone && !isErrored && !isStopped && !orphaned;

  return (
    <div>
      {/* --- sticky header ------------------------------------------------ */}
      <header className="sticky top-0 z-20 border-b border-border bg-bg/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 sm:px-6">
          <Link
            to="/"
            className="inline-flex shrink-0 items-center gap-1.5 font-eyebrow text-[0.62rem] text-text-dim transition-colors hover:text-text"
          >
            <IconArrowLeft className="h-3.5 w-3.5" />
            Back
          </Link>

          <div className="min-w-0 flex-1">
            <h1 className="truncate font-secondary text-lg leading-tight font-semibold text-text sm:text-xl">
              {pipeline.startupName || snapshot.idea}
            </h1>
          </div>

          <span className="hidden font-numeric text-lg tabular-nums text-text-dim sm:inline">
            ${pipeline.totalCostUsd.toFixed(4)}
          </span>
          <StatusBadge status={pipeline.isDone ? "finished" : isErrored ? "error" : snapshot.status} />
          {canStop && (
            <Button variant="ghost" size="sm" onClick={handleStop} loading={stopping} title="Stop this run">
              {!stopping && <IconStop className="h-3.5 w-3.5" />}
              {stopping ? "Stopping" : "Stop"}
            </Button>
          )}
          <ThemeToggle className="hidden sm:inline-flex" />
        </div>
      </header>

      <div className="mx-auto max-w-5xl px-4 pt-6 pb-20 sm:px-6 sm:pt-8">
        {pipeline.startupName && (
          <p className="mb-6 max-w-2xl text-sm leading-relaxed text-text-dim">{snapshot.idea}</p>
        )}

        {/* --- banners ---------------------------------------------------- */}
        {orphaned && (
          <Card className="mb-5 border-warn/45 bg-warn/10">
            <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center">
              <IconAlert className="h-4 w-4 shrink-0 text-warn" />
              <p className="flex-1 text-sm text-text">
                This run was left mid-step (the server likely restarted). It can pick up right where it stopped.
              </p>
              <Button variant="primary" size="sm" onClick={handleResume} loading={resuming} className="shrink-0">
                {!resuming && <IconRefresh className="h-3.5 w-3.5" />}
                {resuming ? "Resuming" : "Resume"}
              </Button>
            </div>
          </Card>
        )}

        {isStopped && (
          <Card className="mb-5 border-border-soft">
            <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center">
              <IconStop className="h-4 w-4 shrink-0 text-text-dim" />
              <p className="flex-1 text-sm text-text">
                This run was stopped. Everything finished so far is kept — resuming picks up from the last
                checkpoint.
              </p>
              <Button variant="primary" size="sm" onClick={handleResume} loading={resuming} className="shrink-0">
                {!resuming && <IconRefresh className="h-3.5 w-3.5" />}
                {resuming ? "Resuming" : "Resume"}
              </Button>
            </div>
          </Card>
        )}

        {stopError && (
          <Card className="mb-5 border-err/45 bg-err/10">
            <div className="flex items-start gap-3">
              <IconAlert className="mt-0.5 h-4 w-4 shrink-0 text-err" />
              <p className="text-sm text-err">{stopError}</p>
            </div>
          </Card>
        )}

        {isErrored && (
          <Card className="mb-5 border-err/45 bg-err/10">
            <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-center">
              <IconAlert className="h-4 w-4 shrink-0 text-err" />
              <p className="flex-1 text-sm text-err">{errorMessage}</p>
              <Button variant="primary" size="sm" onClick={handleResume} loading={resuming} className="shrink-0">
                {!resuming && <IconRefresh className="h-3.5 w-3.5" />}
                {resuming ? "Resuming" : "Resume from checkpoint"}
              </Button>
            </div>
          </Card>
        )}

        {pipeline.currentQuestion && !pipeline.isDone && (
          <div className="mb-6">
            <QuestionPanel
              question={pipeline.currentQuestion}
              onSubmit={handleAnswer}
              submitting={submitting}
              error={answerError}
            />
          </div>
        )}

        {/* --- console ---------------------------------------------------- */}
        <div className="grid items-start gap-4 md:grid-cols-[1fr_340px]">
          <Card>
            <CardTitle className="mb-4">Pipeline</CardTitle>
            <PipelineTracker groupStatus={pipeline.groupStatus} />
          </Card>
          <div className="md:sticky md:top-20">
            <CostTicker totalCostUsd={pipeline.totalCostUsd} activity={pipeline.activity} />
          </div>
        </div>

        {hasResults && (
          <div className="mt-8">
            <ResultsPanel snapshot={snapshot} runId={runId} live={!pipeline.isDone} />
          </div>
        )}
      </div>
    </div>
  );
}
