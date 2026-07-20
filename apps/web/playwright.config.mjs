import { defineConfig, devices } from "@playwright/test";
import path from "node:path";
import { fileURLToPath } from "node:url";

const currentDirectory = path.dirname(fileURLToPath(import.meta.url));
const workspace = path.resolve(currentDirectory, "../..");
const channel = process.env.PLAYWRIGHT_CHANNEL;
const skipWebServer = process.env.PLAYWRIGHT_SKIP_WEBSERVER === "1";
const python = process.platform === "win32"
  ? path.join(workspace, ".venv", "Scripts", "python.exe")
  : path.join(workspace, ".venv", "bin", "python");

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: "http://127.0.0.1:5173",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    launchOptions: channel ? { channel } : undefined,
  },
  webServer: skipWebServer ? undefined : [
    {
      command: `"${python}" -m uvicorn sentinelops.main:app --host 127.0.0.1 --port 8000`,
      cwd: workspace,
      url: "http://127.0.0.1:8000/api/v1/health/live",
      reuseExistingServer: true,
      timeout: 120_000,
      env: {
        UV_CACHE_DIR: path.join(workspace, ".uv-cache"),
        SENTINELOPS_LLM_MODE: "fake",
        SENTINELOPS_TOOL_TRANSPORT: "inprocess",
        SENTINELOPS_AUTH_ENABLED: "false",
        SENTINELOPS_TIMEZONE: "Asia/Shanghai",
      },
    },
    {
      command: "npm run dev -- --host 127.0.0.1 --port 5173",
      cwd: currentDirectory,
      url: "http://127.0.0.1:5173",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
  projects: [
    {
      name: "desktop",
      use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 1000 } },
    },
    {
      name: "mobile",
      use: { ...devices["Pixel 7"], viewport: { width: 412, height: 915 } },
    },
  ],
});
