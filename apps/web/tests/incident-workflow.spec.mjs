import { expect, test } from "@playwright/test";

test("approves an incident and renders the recovered workflow", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByText("SentinelOps")).toBeVisible();
  await page.getByRole("button", { name: "注入告警" }).click();

  await expect(page.getByRole("heading", { name: "Checkout API 5xx error rate spike" })).toBeVisible();
  await expect(page.locator(".root-cause-band").getByText("ROOT CAUSE", { exact: false })).toBeVisible({
    timeout: 15_000,
  });
  await expect(page.getByRole("heading", { name: "证据" })).toBeVisible();
  await expect(page.locator(".evidence-item")).toHaveCount(4);
  await expect(page.getByRole("heading", { name: "审批处置计划" })).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: "批准并执行" }).click();
  await expect(page.getByRole("heading", { name: "复盘草稿" })).toBeVisible();
  await expect(page.getByText("已完成", { exact: true })).toBeVisible();
});
