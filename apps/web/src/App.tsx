import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CircleCheck, Wifi } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { api } from "./api/client";
import { BrandMark } from "./components/BrandMark";
import { IncidentQueue } from "./components/IncidentQueue";
import { IncidentWorkspace } from "./components/IncidentWorkspace";
import { LoginScreen } from "./components/LoginScreen";
import type { User } from "./api/types";

const STREAM_EVENTS = [
  "incident.created",
  "incident.status_changed",
  "workflow.node_completed",
  "evidence.collected",
  "hypothesis.updated",
  "plan.created",
  "policy.evaluated",
  "approval.requested",
  "approval.decided",
  "action.completed",
  "verification.completed",
  "workflow.failed",
  "stream.closed",
];

export default function App() {
  const queryClient = useQueryClient();
  const [selectedScenarioId, setSelectedScenarioId] = useState("");
  const [selectedIncidentId, setSelectedIncidentId] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("sentinelops.user");
    return raw ? (JSON.parse(raw) as User) : null;
  });

  const authQuery = useQuery({ queryKey: ["auth-config"], queryFn: api.getAuthConfig });
  const loginMutation = useMutation({
    mutationFn: ({ username, password }: { username: string; password: string }) =>
      api.login(username, password),
    onSuccess: (session) => {
      localStorage.setItem("sentinelops.access_token", session.access_token);
      localStorage.setItem("sentinelops.user", JSON.stringify(session.user));
      setUser(session.user);
    },
  });

  const scenariosQuery = useQuery({ queryKey: ["scenarios"], queryFn: api.getScenarios });
  const incidentsQuery = useQuery({
    queryKey: ["incidents"],
    queryFn: api.getIncidents,
    refetchInterval: 2_000,
  });
  const incidentQuery = useQuery({
    queryKey: ["incident", selectedIncidentId],
    queryFn: () => api.getIncident(selectedIncidentId as string),
    enabled: selectedIncidentId !== null,
  });

  useEffect(() => {
    if (!selectedScenarioId && scenariosQuery.data?.length) {
      setSelectedScenarioId(scenariosQuery.data[0].id);
    }
  }, [scenariosQuery.data, selectedScenarioId]);

  useEffect(() => {
    if (!selectedIncidentId && incidentsQuery.data?.length) {
      setSelectedIncidentId(incidentsQuery.data[0].id);
    }
  }, [incidentsQuery.data, selectedIncidentId]);

  useEffect(() => {
    if (!selectedIncidentId) return;
    const source = new EventSource(api.eventUrl(selectedIncidentId));
    const refresh = () => {
      void queryClient.invalidateQueries({ queryKey: ["incident", selectedIncidentId] });
      void queryClient.invalidateQueries({ queryKey: ["incidents"] });
    };
    const close = () => {
      refresh();
      source.close();
    };
    STREAM_EVENTS.forEach((eventType) => {
      source.addEventListener(eventType, eventType === "stream.closed" ? close : refresh);
    });
    return () => source.close();
  }, [queryClient, selectedIncidentId]);

  const createMutation = useMutation({
    mutationFn: api.createIncident,
    onSuccess: (incident) => {
      setSelectedIncidentId(incident.id);
      void queryClient.invalidateQueries({ queryKey: ["incidents"] });
    },
  });

  const approvalMutation = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: "approved" | "rejected" }) =>
      api.decideApproval(id, decision),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["incident", selectedIncidentId] });
      void queryClient.invalidateQueries({ queryKey: ["incidents"] });
    },
  });

  const incidents = useMemo(() => incidentsQuery.data ?? [], [incidentsQuery.data]);
  const scenarios = useMemo(() => scenariosQuery.data ?? [], [scenariosQuery.data]);

  if (authQuery.data?.enabled && !user) {
    return (
      <LoginScreen
        isLoading={loginMutation.isPending}
        error={loginMutation.error instanceof Error ? loginMutation.error.message : null}
        onLogin={(username, password) => loginMutation.mutate({ username, password })}
      />
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <BrandMark />
          <div>
            <strong>SentinelOps</strong>
            <span>INCIDENT RESPONSE</span>
          </div>
        </div>
        <div className="topbar-status">
          <span className="environment-badge">DEMO</span>
          <span className="connection-status">
            <Wifi size={14} /> LOCAL
          </span>
          <span className="system-ready">
            <CircleCheck size={14} /> SYSTEM READY
          </span>
          {user && <span className="user-badge">{user.username} · {user.role}</span>}
          {user && (
            <button className="logout-button" type="button" onClick={() => {
              localStorage.removeItem("sentinelops.access_token");
              localStorage.removeItem("sentinelops.user");
              setUser(null);
            }}>退出</button>
          )}
        </div>
      </header>

      <div className="app-workspace">
        <IncidentQueue
          scenarios={scenarios}
          incidents={incidents}
          selectedScenarioId={selectedScenarioId}
          selectedIncidentId={selectedIncidentId}
          isCreating={createMutation.isPending}
          onScenarioChange={setSelectedScenarioId}
          onCreate={() => createMutation.mutate(selectedScenarioId)}
          onSelect={setSelectedIncidentId}
        />
        <IncidentWorkspace
          incident={incidentQuery.data}
          isApproving={approvalMutation.isPending}
          onApproval={(decision) => {
            if (selectedIncidentId) approvalMutation.mutate({ id: selectedIncidentId, decision });
          }}
        />
      </div>
    </div>
  );
}
