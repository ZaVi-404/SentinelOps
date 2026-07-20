import { AlertTriangle, BellRing, LoaderCircle, Plus } from "lucide-react";

import type { Incident, Scenario } from "../api/types";
import { formatTime, severityLabel, statusLabel } from "../lib/format";

interface IncidentQueueProps {
  scenarios: Scenario[];
  incidents: Incident[];
  selectedScenarioId: string;
  selectedIncidentId: string | null;
  isCreating: boolean;
  onScenarioChange: (scenarioId: string) => void;
  onCreate: () => void;
  onSelect: (incidentId: string) => void;
}

export function IncidentQueue({
  scenarios,
  incidents,
  selectedScenarioId,
  selectedIncidentId,
  isCreating,
  onScenarioChange,
  onCreate,
  onSelect,
}: IncidentQueueProps) {
  return (
    <aside className="incident-sidebar" aria-label="事件队列">
      <div className="scenario-control">
        <label htmlFor="scenario">故障场景</label>
        <select
          id="scenario"
          value={selectedScenarioId}
          onChange={(event) => onScenarioChange(event.target.value)}
        >
          {scenarios.map((scenario) => (
            <option key={scenario.id} value={scenario.id}>
              {scenario.service} · {severityLabel[scenario.severity]}
            </option>
          ))}
        </select>
        <button
          className="primary-command"
          type="button"
          onClick={onCreate}
          disabled={!selectedScenarioId || isCreating}
        >
          {isCreating ? <LoaderCircle className="spin" size={17} /> : <Plus size={17} />}
          注入告警
        </button>
      </div>

      <div className="queue-heading">
        <div>
          <span className="eyebrow">INCIDENT QUEUE</span>
          <h2>事件队列</h2>
        </div>
        <span className="queue-count" aria-label={`${incidents.length} 个事件`}>
          {incidents.length}
        </span>
      </div>

      <div className="incident-list">
        {incidents.length === 0 ? (
          <div className="queue-empty">
            <BellRing size={20} />
            <span>等待告警</span>
          </div>
        ) : (
          incidents.map((incident) => (
            <button
              key={incident.id}
              type="button"
              className={`incident-row ${selectedIncidentId === incident.id ? "selected" : ""}`}
              onClick={() => onSelect(incident.id)}
            >
              <span className={`severity-rail ${incident.severity}`} />
              <span className="incident-row-body">
                <span className="incident-row-topline">
                  <span className="service-name">{incident.service}</span>
                  <span className={`status-dot ${incident.status}`} title={statusLabel[incident.status]} />
                </span>
                <strong>{incident.title}</strong>
                <span className="incident-row-meta">
                  <span>{severityLabel[incident.severity]}</span>
                  <span>{formatTime(incident.created_at)}</span>
                </span>
              </span>
              {incident.status === "failed" && <AlertTriangle className="row-alert" size={15} />}
            </button>
          ))
        )}
      </div>
    </aside>
  );
}
