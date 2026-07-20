import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  CircleX,
  LoaderCircle,
  Server,
  ShieldCheck,
  Activity,
} from "lucide-react";

import type { IncidentDetail, IncidentEvent } from "../api/types";
import { formatConfidence, formatTime, severityLabel, statusLabel } from "../lib/format";
import { EvidencePanel } from "./EvidencePanel";
import { WorkflowTimeline } from "./WorkflowTimeline";

function getHypothesis(events: IncidentEvent[]) {
  return [...events].reverse().find((event) => event.event_type === "hypothesis.updated");
}

function formatCost(cost: number, currency: string) {
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency",
      currency,
      minimumFractionDigits: 6,
      maximumFractionDigits: 6,
    }).format(cost);
  } catch {
    return `${currency} ${cost.toFixed(6)}`;
  }
}

function Postmortem({ content }: { content: string }) {
  const sections = content
    .split("## ")
    .map((section) => section.trim())
    .filter(Boolean);
  return (
    <section className="postmortem-section">
      <div className="section-heading">
        <div>
          <span className="eyebrow">POSTMORTEM</span>
          <h2>复盘草稿</h2>
        </div>
        <CheckCircle2 size={18} />
      </div>
      <div className="postmortem-grid">
        {sections.map((section) => {
          const [title, ...body] = section.split("\n");
          return (
            <div key={title}>
              <h3>{title}</h3>
              <p>{body.join(" ").trim()}</p>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function ObservabilityPanel({ incident }: { incident: IncidentDetail }) {
  const workflow = incident.workflow;
  if (!workflow) return null;
  return (
    <section className="observability-panel" aria-labelledby="observability-heading">
      <div className="section-heading">
        <div><span className="eyebrow">OBSERVABILITY</span><h2 id="observability-heading">Trace 与成本</h2></div>
        <Activity size={18} />
      </div>
      <div className="observability-grid">
        <div><span>CORRELATION ID</span><code>{workflow.correlation_id}</code></div>
        <div><span>LAST NODE</span><strong>{workflow.last_node ?? "--"}</strong></div>
        <div><span>INPUT TOKENS</span><strong>{workflow.llm_input_tokens}</strong></div>
        <div><span>CACHED INPUT</span><strong>{workflow.llm_cached_input_tokens}</strong></div>
        <div><span>OUTPUT TOKENS</span><strong>{workflow.llm_output_tokens}</strong></div>
        <div><span>ESTIMATED COST</span><strong>{formatCost(workflow.estimated_cost, workflow.cost_currency)}</strong></div>
        <div><span>DEGRADATION</span><strong>{workflow.degradation ?? "none"}</strong></div>
      </div>
    </section>
  );
}

function ApprovalPanel({
  incident,
  isApproving,
  onApproval,
}: {
  incident: IncidentDetail;
  isApproving: boolean;
  onApproval: (decision: "approved" | "rejected") => void;
}) {
  if (!incident.action_plan || incident.approvals.length || incident.status !== "waiting_approval") {
    return null;
  }
  const plan = incident.action_plan;
  return (
    <section className="approval-panel" aria-labelledby="approval-heading">
      <div className="section-heading">
        <div>
          <span className="eyebrow">HUMAN-IN-THE-LOOP</span>
          <h2 id="approval-heading">审批处置计划</h2>
        </div>
        <ShieldCheck size={18} />
      </div>
      <div className="approval-grid">
        <div><span>TOOL</span><strong>{plan.tool_name}</strong></div>
        <div><span>RISK</span><strong className={`risk-${plan.risk}`}>{plan.risk.toUpperCase()}</strong></div>
        <div><span>RATIONALE</span><p>{plan.rationale}</p></div>
        <div><span>ROLLBACK</span><p>{plan.rollback}</p></div>
        <div><span>VERIFICATION</span><p>{plan.verification}</p></div>
        <div><span>ARGUMENTS</span><code>{JSON.stringify(plan.arguments)}</code></div>
      </div>
      <div className="approval-actions">
        <button type="button" className="approve-command" disabled={isApproving} onClick={() => onApproval("approved")}>
          <ShieldCheck size={15} /> 批准并执行
        </button>
        <button type="button" className="reject-command" disabled={isApproving} onClick={() => onApproval("rejected")}>
          <CircleX size={15} /> 拒绝
        </button>
      </div>
    </section>
  );
}

export function IncidentWorkspace({
  incident,
  isApproving = false,
  onApproval = () => undefined,
}: {
  incident: IncidentDetail | undefined;
  isApproving?: boolean;
  onApproval?: (decision: "approved" | "rejected") => void;
}) {
  if (!incident) {
    return (
      <main className="workspace-empty">
        <div className="empty-signal">
          <span />
          <span />
          <span />
        </div>
        <h1>等待事件</h1>
        <p>NO ACTIVE INCIDENT</p>
      </main>
    );
  }

  const hypothesis = getHypothesis(incident.events);
  const statement = typeof hypothesis?.data.statement === "string" ? hypothesis.data.statement : null;

  return (
    <main className="incident-workspace">
      <header className="incident-header">
        <div className="incident-title-row">
          <div>
            <div className="incident-labels">
              <span className={`severity-badge ${incident.severity}`}>
                <AlertCircle size={13} /> {severityLabel[incident.severity]}
              </span>
              <span className={`status-badge ${incident.status}`}>
                {incident.status === "analyzing" && <LoaderCircle className="spin" size={13} />}
                {statusLabel[incident.status]}
              </span>
            </div>
            <h1>{incident.title}</h1>
          </div>
          <div className="incident-service">
            <Server size={16} />
            <div>
              <span>SERVICE</span>
              <strong>{incident.service}</strong>
            </div>
          </div>
        </div>
        <div className="incident-meta">
          <span>INC-{incident.id.slice(0, 8).toUpperCase()}</span>
          <span>创建于 {formatTime(incident.created_at)}</span>
          <span>{typeof hypothesis?.data.model === "string" ? hypothesis.data.model : "STRUCTURED REASONING"}</span>
        </div>
      </header>

      {statement && (
        <section className="root-cause-band" aria-label="根因假设">
          <BrainCircuit size={21} />
          <div>
            <span>ROOT CAUSE · CONFIDENCE {formatConfidence(hypothesis?.data.confidence)}</span>
            <strong>{statement}</strong>
          </div>
        </section>
      )}

      <div className="workspace-columns">
        <WorkflowTimeline events={incident.events} />
        <EvidencePanel evidence={incident.evidence} />
      </div>

      <ApprovalPanel incident={incident} isApproving={isApproving} onApproval={onApproval} />

      <ObservabilityPanel incident={incident} />

      {incident.postmortem && <Postmortem content={incident.postmortem} />}
    </main>
  );
}
