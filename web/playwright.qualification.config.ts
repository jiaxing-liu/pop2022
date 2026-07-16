import { defineConfig, devices } from "@playwright/test";

const outputDir = process.env.OFL_TEST_OUTPUT ?? "../output/browser_qualification/playwright-results";

export default defineConfig({
  testDir: "./tests/qualification",
  timeout: 45_000,
  expect: { timeout: 9_000 },
  fullyParallel: false,
  workers: 1,
  forbidOnly: true,
  reporter: [["line"], ["json", { outputFile: `${outputDir}/report.json` }]],
  outputDir,
  snapshotPathTemplate: "{testDir}/{testFilePath}-snapshots/{arg}-{projectName}-{platform}{ext}",
  use: {
    baseURL: "http://127.0.0.1:4184",
    colorScheme: "light",
    locale: "en-US",
    timezoneId: "Asia/Shanghai",
    deviceScaleFactor: 1,
    viewport: { width: 1440, height: 1024 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    reducedMotion: "reduce",
    bypassCSP: true,
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"], channel: undefined, reducedMotion: "reduce", bypassCSP: true, launchOptions: { args: ["--enable-precise-memory-info"] } } },
    { name: "firefox", testIgnore: "**/performance.spec.ts", use: { ...devices["Desktop Firefox"], reducedMotion: "reduce", bypassCSP: true } },
    { name: "webkit", testIgnore: "**/performance.spec.ts", use: { ...devices["Desktop Safari"], reducedMotion: "reduce", bypassCSP: true } },
  ],
  webServer: {
    command: process.env.OFL_READONLY_PREVIEW === "1"
      ? "node scripts/serve-dist.mjs"
      : "npm run preview -- --port 4184 --strictPort",
    url: "http://127.0.0.1:4184",
    reuseExistingServer: false,
    timeout: 20_000,
  },
});
