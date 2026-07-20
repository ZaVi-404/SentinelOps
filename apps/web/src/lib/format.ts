import type { IncidentStatus, Severity } from "../api/types";

export const severityLabel: Record<Severity, string> = {
  critical: "严重",
  high: "高",
  medium: "中",
  low: "低",
};

export const statusLabel: Record<IncidentStatus, string> = {
  open: "已接收",
  analyzing: "分析中",
  waiting_approval: "等待审批",
  executing: "执行中",
  verifying: "验证中",
  resolved: "已完成",
  rejected: "已拒绝",
  manual_handoff: "转人工",
  failed: "失败",
};

export function formatTime(value: string): string {
  return new Intl.DateTimeFormat("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
    timeZone: "Asia/Shanghai",
  }).format(new Date(value));
}

export function formatConfidence(value: unknown): string {
  if (typeof value !== "number") return "--";
  return `${Math.round(value * 100)}%`;
}
