import { defineConfig, devices } from "@playwright/test";
import { join, resolve } from "node:path";

// The browser drives the built app, served by the real backend in offline demo mode.
const PORT = 8799;
const python =
  process.env.BULLETPROOF_PYTHON ?? join(resolve(import.meta.dirname, "../backend"), ".venv/bin/python");

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: `${python} -c "from bulletproof.cli import app; app()" demo --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}/api/status`,
    timeout: 60_000,
    reuseExistingServer: false,
  },
});
