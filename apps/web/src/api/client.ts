import type {
  Approval,
  AuthConfig,
  Incident,
  IncidentDetail,
  Scenario,
  TokenResponse,
} from "./types";

const API_BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "/api/v1";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = localStorage.getItem("sentinelops.access_token");
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export const api = {
  getAuthConfig: () => request<AuthConfig>("/auth/config"),
  login: (username: string, password: string) =>
    request<TokenResponse>("/auth/token", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  getScenarios: () => request<Scenario[]>("/scenarios"),
  getIncidents: () => request<Incident[]>("/incidents"),
  getIncident: (id: string) => request<IncidentDetail>(`/incidents/${id}`),
  createIncident: (scenarioId: string) =>
    request<Incident>("/incidents", {
      method: "POST",
      body: JSON.stringify({ scenario_id: scenarioId }),
    }),
  decideApproval: (id: string, decision: "approved" | "rejected") =>
    request<Approval>(`/incidents/${id}/approval`, {
      method: "POST",
      body: JSON.stringify({
        decision,
        actor: "demo-approver",
        reason: decision === "approved" ? "Evidence and rollback reviewed." : "Deferred to manual response.",
      }),
    }),
  eventUrl: (id: string) => `${API_BASE}/incidents/${id}/events`,
};
