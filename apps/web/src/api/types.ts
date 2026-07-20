export interface Scenario {
  id: string;
  title: string;
  service: string;
  severity: Severity;
  description: string;
}

export type Severity = "critical" | "high" | "medium" | "low";
export type IncidentStatus =
  | "open"
  | "analyzing"
  | "waiting_approval"
  | "executing"
  | "verifying"
  | "resolved"
  | "rejected"
  | "manual_handoff"
  | "failed";

export interface Evidence {
  id: string;
  kind: "metric" | "log" | "change" | "runbook";
  source: string;
  title: string;
  content: string;
  metadata: Record<string, unknown>;
  collected_at: string;
}

export interface IncidentEvent {
  id: number;
  event_type: string;
  data: Record<string, unknown>;
  created_at: string;
}

export interface Incident {
  id: string;
  title: string;
  service: string;
  severity: Severity;
  status: IncidentStatus;
  scenario_id: string;
  summary: string | null;
  postmortem: string | null;
  created_at: string;
  updated_at: string;
}

export interface IncidentDetail extends Incident {
  evidence: Evidence[];
  events: IncidentEvent[];
  action_plan: ActionPlan | null;
  approvals: Approval[];
  executions: ActionExecution[];
  workflow: WorkflowRun | null;
}

export interface WorkflowRun {
  id: string;
  thread_id: string;
  correlation_id: string;
  status: string;
  last_node: string | null;
  error: string | null;
  llm_input_tokens: number;
  llm_cached_input_tokens: number;
  llm_output_tokens: number;
  estimated_cost: number;
  cost_currency: string;
  degradation: string | null;
  created_at: string;
  updated_at: string;
}

export interface User {
  id: string;
  username: string;
  role: "responder" | "approver";
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface AuthConfig {
  enabled: boolean;
  issuer: string;
  audience: string;
}

export interface ActionPlan {
  id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  risk: "low" | "medium" | "high";
  rationale: string;
  rollback: string;
  verification: string;
  plan_hash: string;
  status: string;
  expires_at: string;
  created_at: string;
}

export interface Approval {
  id: string;
  decision: "approved" | "rejected";
  actor: string;
  reason: string;
  plan_hash: string;
  decided_at: string;
}

export interface ActionExecution {
  id: string;
  idempotency_key: string;
  tool_name: string;
  request: Record<string, unknown>;
  result: Record<string, unknown> | null;
  status: string;
  created_at: string;
  completed_at: string | null;
}
