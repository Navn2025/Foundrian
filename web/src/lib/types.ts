export type RunStatus = "running" | "waiting_for_input" | "finished" | "error" | "stopped";

export interface RunSummary {
  run_id: string;
  idea: string;
  status: RunStatus;
  current_question: string | null;
  startup_name: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface CostEntry {
  agent: string;
  model: string;
  requests: number;
  input_tokens: number;
  output_tokens: number;
  retries: number;
  cost_usd: number;
  unpriced_requests: number;
}

export interface ModelCostSummary {
  model: string;
  requests: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
  unpriced_requests: number;
}

export interface CostReport {
  label: string;
  entries: CostEntry[];
  by_model: ModelCostSummary[];
  web_search_calls: number;
  requests: number;
  retries: number;
  input_tokens: number;
  output_tokens: number;
  llm_cost_usd: number;
  total_cost_usd: number;
  summary: string;
}

export interface PlanSummary {
  summary: string;
  [key: string]: unknown;
}

export interface ExecutionPlan {
  execution_summary: string;
  execution_groups: { group_id: number | string; agents: string[] }[];
}

export interface QualityDecision {
  verdict: string;
  overall_score: number;
  failed_team: string | null;
  summary: string;
}

export interface RenderedPage {
  screen: string;
  filename: string;
  html: string;
  is_valid: boolean;
}

export type PlanKey =
  | "business_plan"
  | "product_plan"
  | "engineering_plan"
  | "finance_plan"
  | "growth_plan"
  | "investor_plan"
  | "ui_plan";

export type CostKey =
  | "business_cost"
  | "product_cost"
  | "engineering_cost"
  | "finance_cost"
  | "growth_cost"
  | "investor_cost";

export interface RunSnapshot extends RunSummary {
  has_live_stream: boolean;
  requirements: Record<string, unknown> | null;
  discovery_report: Record<string, unknown> | null;
  execution_plan: ExecutionPlan | null;
  plans: Record<PlanKey, PlanSummary | null>;
  costs: Record<CostKey, CostReport | null>;
  quality_decision: QualityDecision | null;
  rendered_pages: RenderedPage[] | null;
}

export type SSEEvent =
  | { type: "node_update"; node: string; label: string; group: string; ts: string }
  | { type: "interrupt"; question: string; ts: string }
  | {
      type: "cost";
      agent: string;
      scope: string;
      model: string;
      cost_usd: number;
      input_tokens: number;
      output_tokens: number;
      is_retry: boolean;
      ts: string;
    }
  | { type: "status"; status: string; ts: string }
  | { type: "done"; startup_name: string | null; ts: string }
  | { type: "error"; message: string; ts: string }
  | { type: "stopped"; ts: string };
