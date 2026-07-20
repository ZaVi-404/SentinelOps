import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const output = fileURLToPath(new URL("../../../docs/assets/", import.meta.url));
await fs.mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: "msedge" });
try {
  for (const [name, viewport] of [
    ["desktop", { width: 1440, height: 1000 }],
    ["mobile", { width: 412, height: 915 }],
  ]) {
    const page = await browser.newPage({ viewport });
    await page.goto("http://127.0.0.1:5173");
    await page.getByRole("button", { name: "注入告警" }).click();
    await page.waitForTimeout(1_000);
    await page.locator(".incident-row").first().click();
    const approve = page.locator(".approve-command");
    const postmortem = page.getByRole("heading", { name: "复盘草稿" });
    try {
      await approve.waitFor({ state: "visible", timeout: 15_000 });
      await approve.click();
    } catch {
      // The selected incident may already be resolved from a previous visual pass.
    }
    await postmortem.waitFor({ state: "visible", timeout: 15_000 });
    if (name === "mobile") {
      await page.addStyleTag({ content: ".topbar { position: static !important; }" });
    }
    await page.screenshot({ path: path.join(output, `sentinelops-${name}.png`), fullPage: true });
    const dimensions = await page.evaluate(() => ({
      bodyWidth: document.body.scrollWidth,
      viewportWidth: window.innerWidth,
      height: document.body.scrollHeight,
    }));
    console.log(name, JSON.stringify(dimensions));
    if (dimensions.bodyWidth > dimensions.viewportWidth + 1) {
      throw new Error(`${name} has horizontal overflow`);
    }
    await page.close();
  }
} finally {
  await browser.close();
}
