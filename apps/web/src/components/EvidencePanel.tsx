import { Activity, BookOpenText, FileClock, ScrollText } from "lucide-react";
import type { ComponentType } from "react";

import type { Evidence } from "../api/types";

const kindPresentation: Record<
  Evidence["kind"],
  { label: string; icon: ComponentType<{ size?: number }> }
> = {
  metric: { label: "指标", icon: Activity },
  log: { label: "日志", icon: ScrollText },
  change: { label: "变更", icon: FileClock },
  runbook: { label: "Runbook", icon: BookOpenText },
};

export function EvidencePanel({ evidence }: { evidence: Evidence[] }) {
  return (
    <section className="evidence-section" aria-labelledby="evidence-heading">
      <div className="section-heading">
        <div>
          <span className="eyebrow">EVIDENCE</span>
          <h2 id="evidence-heading">证据</h2>
        </div>
        <span className="queue-count">{evidence.length}</span>
      </div>
      <div className="evidence-list">
        {evidence.map((item) => {
          const presentation = kindPresentation[item.kind];
          const Icon = presentation.icon;
          return (
            <article className="evidence-item" key={item.id}>
              <div className={`evidence-icon ${item.kind}`}>
                <Icon size={16} />
              </div>
              <div>
                <span className="evidence-source">
                  {presentation.label} · {item.source}
                </span>
                <h3>{item.title}</h3>
                <p>{item.content}</p>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
