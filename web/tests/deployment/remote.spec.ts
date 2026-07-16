import { createRequire } from "node:module";
import { stat } from "node:fs/promises";

import { expect, test, type Page } from "@playwright/test";

const require = createRequire(import.meta.url);
const axePath = require.resolve("axe-core/axe.min.js");
const mode = process.env.OFL_REMOTE_MODE as "preview" | "production" | "outage";
const staticOrigin = process.env.OFL_REMOTE_STATIC_ORIGIN as string;
const apiOrigin = "https://api.openfusionlab.com";

async function noSeriousAxeViolations(page: Page): Promise<void> {
  const violations = await page.evaluate(async () => {
    if (!(window as any).axe) throw new Error("axe init script is unavailable");
    const result = await (window as any).axe.run(document, { resultTypes: ["violations"] });
    return result.violations
      .filter((item: any) => ["serious", "critical"].includes(item.impact))
      .map((item: any) => ({
        id: item.id,
        impact: item.impact,
        nodes: item.nodes.map((node: any) => ({
          target: node.target,
          summary: node.failureSummary,
        })),
      }));
  });
  expect(violations).toEqual([]);
}

async function noDocumentOverflow(page: Page): Promise<void> {
  const width = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth,
  }));
  expect(width.scroll).toBeLessThanOrEqual(width.client);
}

test.beforeEach(async ({ page }) => {
  // Playwright init scripts are test instrumentation; unlike bypassCSP they do
  // not disable enforcement for the deployed application's own resources.
  await page.addInitScript({ path: axePath });
  const foreign: string[] = [];
  page.on("request", (request) => {
    const value = new URL(request.url());
    const legacyNavigation =
      (page as any).__allowLegacyOrigin === true &&
      value.origin === "https://openfusionlab.com";
    if (
      ["http:", "https:"].includes(value.protocol) &&
      ![staticOrigin, apiOrigin].includes(value.origin) &&
      !legacyNavigation
    ) {
      foreign.push(value.origin);
    }
  });
  (page as any).__foreignOrigins = foreign;
});

test.afterEach(async ({ page }) => {
  expect((page as any).__foreignOrigins).toEqual([]);
});

test("deployed public surface is exact, accessible and responsive", async ({ page }) => {
  const response = await page.goto("/", { waitUntil: "networkidle" });
  expect(response?.status()).toBe(200);
  expect(page.url()).toBe(staticOrigin + "/");
  await expect(page.getByRole("heading", { name: /Shape the field/ })).toBeVisible();
  await expect(page.locator("body")).toContainText("COCOS 3");
  await noDocumentOverflow(page);
  await noSeriousAxeViolations(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload({ waitUntil: "networkidle" });
  await noDocumentOverflow(page);
});

test("preview deployment remains public-static only", async ({ page }) => {
  test.skip(mode !== "preview", "preview-only gate");
  await page.goto("/explorer", { waitUntil: "networkidle" });
  await expect(page).toHaveURL(/\/login\?next=/);
  await expect(page.getByRole("heading", { name: "Sign in to Equilibrium Explorer" })).toBeVisible();
  await expect(page.locator(".equilibrium-plot")).toHaveCount(0);
  await expect(page.getByRole("button", { name: /Download|Request exact solve/ })).toHaveCount(0);
});

test("legacy apex preserves route, query and fragment while redirecting", async ({ page }) => {
  test.skip(mode !== "production", "production-only legacy-origin gate");
  (page as any).__allowLegacyOrigin = true;
  await page.goto("https://openfusionlab.com/explorer?case=symmetric_baseline#downloads", {
    waitUntil: "domcontentloaded",
  });
  await expect(page).toHaveURL(
    "https://equilibrium.openfusionlab.com/explorer?case=symmetric_baseline#downloads",
  );
  (page as any).__allowLegacyOrigin = false;
});

test("connector outage cannot present stale success", async ({ page }) => {
  test.skip(mode !== "outage", "outage-only gate");
  await page.goto("/explorer", { waitUntil: "domcontentloaded" });
  await expect(page).toHaveURL(/\/login\?next=/);
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(page.locator(".equilibrium-plot")).toHaveCount(0);
  await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
  await expect(page.getByRole("button", { name: /Download|Request exact solve/ })).toHaveCount(0);
  await noDocumentOverflow(page);
});

test("final same-site browser completes login, preview, exact and verified download", async ({ page }) => {
  test.skip(mode !== "production", "production-only gate");
  const username = process.env.OFL_REMOTE_USERNAME;
  const password = process.env.OFL_REMOTE_PASSWORD;
  expect(username).toBeTruthy();
  expect(password).toBeTruthy();

  await page.goto("/explorer", { waitUntil: "domcontentloaded" });
  await expect(page).toHaveURL(/\/login\?next=/);
  await page.getByLabel("Username").fill(username as string);
  await page.getByLabel("Password").fill(password as string);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(staticOrigin + "/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible({ timeout: 90_000 });
  await expect(page.getByText("Frozen-source preview", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
  await noDocumentOverflow(page);

  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: /Waiting for the single Python Kernel worker|Re-equilibrating/ })).toBeVisible();
  await expect(page.getByRole("heading", {
    name: /^(Converged inside the accepted current domain|Converged; review the published warning)$/,
  })).toBeVisible({ timeout: 15 * 60_000 });
  await expect(page.getByText("Kernel says export-eligible")).toBeVisible();
  await expect(page.getByRole("button", { name: "Download complete verified ZIP" })).toBeEnabled({ timeout: 90_000 });
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download complete verified ZIP" }).click();
  const download = await downloadPromise;
  const path = await download.path();
  expect(path).not.toBeNull();
  expect((await stat(path as string)).size).toBeGreaterThan(0);
  await expect(page.getByRole("status").filter({ hasText: "Complete package verified and downloaded." })).toBeVisible();
  await noSeriousAxeViolations(page);
  expect(await page.evaluate(() => Object.keys(sessionStorage))).toEqual([]);
});

test("final same-site browser completes the target-shape Python Kernel workflow", async ({ page }) => {
  test.skip(mode !== "production", "production-only gate");
  const username = process.env.OFL_REMOTE_USERNAME;
  const password = process.env.OFL_REMOTE_PASSWORD;
  expect(username).toBeTruthy();
  expect(password).toBeTruthy();

  await page.goto("/explorer", { waitUntil: "domcontentloaded" });
  await page.getByLabel("Username").fill(username as string);
  await page.getByLabel("Password").fill(password as string);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(staticOrigin + "/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await expect(page.getByLabel("Trusted preset family").locator("option")).toHaveCount(4);
  await expect(page.locator(".geometry-preview .pf-filaments > g")).toHaveCount(14);

  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics|No new equilibrium was published)$/,
  })).toBeVisible({ timeout: 10 * 60_000 });
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics)$/,
  })).toBeVisible();
  await expect(page.locator(".equilibrium-frame .pf-filaments > g")).toHaveCount(14);
  await expect(page.getByText("GEQDSK blocked", { exact: true })).toBeVisible();
  await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
  await page.getByText("Artifact downloads", { exact: true }).click();
  const artifactButton = page.getByRole("button", { name: /forward\/result.json/ });
  await expect(artifactButton).toBeEnabled();
  const downloadPromise = page.waitForEvent("download");
  await artifactButton.click();
  const download = await downloadPromise;
  const path = await download.path();
  expect(path).not.toBeNull();
  expect((await stat(path as string)).size).toBeGreaterThan(0);
  await expect(page.getByRole("alert").filter({ hasText: "Artifact download blocked" })).toHaveCount(0);
  await noDocumentOverflow(page);
  await noSeriousAxeViolations(page);
});
