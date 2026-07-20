import { describe, expect, it } from "vitest";

import { formatConfidence, severityLabel, statusLabel } from "./format";

describe("format helpers", () => {
  it("formats confidence without leaking floating point precision", () => {
    expect(formatConfidence(0.943)).toBe("94%");
    expect(formatConfidence(undefined)).toBe("--");
  });

  it("provides labels for all API states", () => {
    expect(severityLabel.critical).toBe("严重");
    expect(statusLabel.resolved).toBe("已完成");
  });
});
