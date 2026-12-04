import { defineConfig, devices } from "@playwright/test";
import { demoOrigin, webOrigin } from "./e2e/origins";

export default defineConfig({
  testDir: "./e2e",
  // The tests share one disposable database; each test cleans up its own records.
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  timeout: 30_000,
  expect: { timeout: 10_000 },
  reporter: [["list"], ["html", { open: "never" }]],
  outputDir: "test-results",
  use: {
    // Deliberately fixed to the isolated Compose stack, never the development app.
    baseURL: webOrigin,
    locale: "pt-BR",
    timezoneId: "America/Sao_Paulo",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    { name: "chromium", testIgnore: "**/demo.spec.ts", use: { ...devices["Desktop Chrome"] } },
    {
      name: "demo", testMatch: "**/demo.spec.ts", use: {
        ...devices["Desktop Chrome"], baseURL: demoOrigin,
        video: process.env.CAPTURE_DEMO === "1" ? { mode: "on", size: { width: 1280, height: 900 } } : "off",
        launchOptions: { slowMo: process.env.CAPTURE_DEMO === "1" ? 380 : 0 },
      },
    },
  ],
});
