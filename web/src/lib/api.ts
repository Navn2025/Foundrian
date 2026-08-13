import type { PlanKey, RunSnapshot, RunSummary, SSEEvent } from "./types";

const BASE = "/api";

async function unwrap<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    throw new Error(text || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export async function createRun(idea: string): Promise<{ run_id: string }> {
  return unwrap(
    await fetch(`${BASE}/runs`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idea }),
    }),
  );
}

export async function listRuns(): Promise<RunSummary[]> {
  return unwrap(await fetch(`${BASE}/runs`));
}

export async function getRun(runId: string): Promise<RunSnapshot> {
  return unwrap(await fetch(`${BASE}/runs/${runId}`));
}

export async function answerRun(runId: string, answer: string): Promise<void> {
  await unwrap(
    await fetch(`${BASE}/runs/${runId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answer }),
    }),
  );
}

export async function resumeRun(runId: string): Promise<void> {
  await unwrap(await fetch(`${BASE}/runs/${runId}/resume`, { method: "POST" }));
}

export async function stopRun(runId: string): Promise<void> {
  await unwrap(await fetch(`${BASE}/runs/${runId}/stop`, { method: "POST" }));
}

export function downloadUrl(runId: string, artifact: "report" | "html" | "cost" | PlanKey): string {
  return `${BASE}/runs/${runId}/download/${artifact}`;
}

export function htmlPageUrl(runId: string, filename: string): string {
  return `${downloadUrl(runId, "html")}?page=${encodeURIComponent(filename)}`;
}

const EVENT_TYPES: SSEEvent["type"][] = ["node_update", "interrupt", "cost", "status", "done", "error", "stopped"];

export function subscribeToRun(runId: string, onEvent: (event: SSEEvent) => void): () => void {
  const source = new EventSource(`${BASE}/runs/${runId}/events`);

  for (const type of EVENT_TYPES) {
    source.addEventListener(type, (raw) => {
      const event = JSON.parse((raw as MessageEvent).data) as SSEEvent;
      onEvent(event);
    });
  }

  return () => source.close();
}
