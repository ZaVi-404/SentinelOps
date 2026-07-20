import {
  BellRing,
  BrainCircuit,
  Check,
  CircleAlert,
  FileCheck2,
  Radar,
  Search,
} from "lucide-react";
import type { ComponentType } from "react";

import type { IncidentEvent } from "../api/types";
import { formatTime } from "../lib/format";

const eventPresentation: Record<string, { label: string; icon: ComponentType<{ size?: number }> }> = {
  "incident.created": { label: "告警已接收", icon: BellRing },
  "incident.status_changed": { label: "事件状态更新", icon: Radar },
  "evidence.collected": { label: "证据已采集", icon: Search },
  "hypothesis.updated": { label: "根因假设已生成", icon: BrainCircuit },
  "plan.created": { label: "处置计划已生成", icon: FileCheck2 },
  "policy.evaluated": { label: "策略校验已完成", icon: Check },
  "approval.requested": { label: "等待人工审批", icon: CircleAlert },
  "approval.decided": { label: "审批结果已记录", icon: Check },
  "action.completed": { label: "受控动作已执行", icon: Check },
  "verification.completed": { label: "恢复结果已验证", icon: FileCheck2 },
  "workflow.node_completed": { label: "工作流节点完成", icon: Check },
  "workflow.failed": { label: "分析失败", icon: CircleAlert },
};

function eventLabel(event: IncidentEvent): string {
  const custom = event.data.label;
  if (typeof custom === "string") return custom;
  const title = event.data.title;
  if (typeof title === "string") return title;
  return eventPresentation[event.event_type]?.label ?? event.event_type;
}

export function WorkflowTimeline({ events }: { events: IncidentEvent[] }) {
  return (
    <section className="timeline-section" aria-labelledby="timeline-heading">
      <div className="section-heading">
        <div>
          <span className="eyebrow">AGENT WORKFLOW</span>
          <h2 id="timeline-heading">执行时间线</h2>
        </div>
        <span className="activity-indicator">
          <span /> LIVE
        </span>
      </div>
      <ol className="timeline">
        {events.map((event) => {
          const presentation = eventPresentation[event.event_type] ?? {
            label: event.event_type,
            icon: FileCheck2,
          };
          const Icon = presentation.icon;
          return (
            <li key={event.id}>
              <div className="timeline-icon">
                <Icon size={15} />
              </div>
              <div className="timeline-copy">
                <strong>{eventLabel(event)}</strong>
                <span>{event.event_type}</span>
              </div>
              <time>{formatTime(event.created_at)}</time>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
