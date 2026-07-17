import { createRequire } from "node:module";
import { readFile, stat } from "node:fs/promises";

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
  expect(page.url()).toBe(staticOrigin + "/en");
  await expect(page.getByRole("heading", { name: /Shape the field/ })).toBeVisible();
  await expect(page.locator("body")).toContainText("COCOS 3");
  await noDocumentOverflow(page);
  await noSeriousAxeViolations(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload({ waitUntil: "networkidle" });
  await noDocumentOverflow(page);
  await page.goto("/zh-Hans/", { waitUntil: "networkidle" });
  await expect(page.getByRole("heading", { name: "塑造磁场，同时让物理始终可见。" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "zh-Hans");
  await noDocumentOverflow(page);
  await noSeriousAxeViolations(page);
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
  await expect(page).toHaveURL(staticOrigin + "/en/explorer");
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
  await expect(page).toHaveURL(staticOrigin + "/en/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await expect(page.getByLabel("Trusted preset family").locator("option")).toHaveCount(4);
  await page.getByLabel("Trusted preset family").selectOption("asymmetric_baseline");
  await expect(page.getByText("All upper and lower filaments are independent in this family.")).toBeVisible();
  await expect(page.locator(".geometry-preview .pf-filaments > g")).toHaveCount(14);

  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics|No new equilibrium was published)$/,
  })).toBeVisible({ timeout: 10 * 60_000 });
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics)$/,
  })).toBeVisible();
  await expect(page.locator(".equilibrium-frame .pf-filaments > g")).toHaveCount(14);
  await expect(page.getByText("X2 Ẑ", { exact: true })).toBeVisible();
  await expect(page.getByText("PF7L", { exact: true }).last()).toBeVisible();
  await expect(page.getByText("Experimental GEQDSK not requested", { exact: true })).toBeVisible();
  await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
  const coilDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download coil currents/ }).click();
  const coilDownload = await coilDownloadPromise;
  const coilPath = await coilDownload.path();
  expect(coilPath).not.toBeNull();
  expect((await stat(coilPath as string)).size).toBeGreaterThan(100);
  expect(await readFile(coilPath as string, "utf8")).toContain("current_hat");

  await page.getByLabel("Generate experimental GEQDSK").check();
  await expect(page.getByLabel("Reference major radius")).toHaveValue("1.7");
  await expect(page.getByLabel("Reference magnetic field")).toHaveValue("3.2");
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics|No new equilibrium was published)$/,
  })).toBeVisible({ timeout: 10 * 60_000 });
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics)$/,
  })).toBeVisible();
  await expect(page.getByText("Experimental GEQDSK ready", { exact: true })).toBeVisible();
  await expect(page.locator(".export-note")).toContainText("production_ready=false");

  const gfileDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download experimental GEQDSK/ }).click();
  const gfileDownload = await gfileDownloadPromise;
  const gfilePath = await gfileDownload.path();
  expect(gfilePath).not.toBeNull();
  expect((await stat(gfilePath as string)).size).toBeGreaterThan(10_000);

  await page.getByText(/All artifact downloads/).click();
  const metadataDownloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /experimental_geqdsk\/gfile\.metadata\.json/ }).click();
  const metadataDownload = await metadataDownloadPromise;
  const metadataPath = await metadataDownload.path();
  expect(metadataPath).not.toBeNull();
  const metadata = JSON.parse(await readFile(metadataPath as string, "utf8"));
  expect(metadata.production_ready).toBe(false);
  expect(metadata.flux_convention).toBe("poloidal_flux_wb_per_rad");
  expect(metadata.two_pi_convention).toBe("psi_equals_poloidal_flux_over_2pi");

  await page.getByLabel(/B · Target plasma current/).check();
  await expect(page.getByLabel("Signed target plasma current")).toHaveValue("-6030.5779049");
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics|No new equilibrium was published)$/,
  })).toBeVisible({ timeout: 10 * 60_000 });
  await expect(page.getByRole("heading", {
    name: /^(Target shape solved by the Python Kernel|Review the Kernel diagnostics)$/,
  })).toBeVisible();
  await expect(page.getByText("Experimental GEQDSK ready", { exact: true })).toBeVisible();
  await expect(page.getByText("target_plasma_current", { exact: true })).toBeVisible();
  await expect(page.getByText("Submitted target CURRENT", { exact: true })).toBeVisible();
  await expect(page.getByText("Calculated CURRENT", { exact: true })).toBeVisible();

  const modeBCurrentPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download coil currents/ }).click();
  const modeBCurrentPath = await (await modeBCurrentPromise).path();
  expect(modeBCurrentPath).not.toBeNull();
  const modeBCurrentCsv = await readFile(modeBCurrentPath as string, "utf8");
  const modeBCurrentLines = modeBCurrentCsv.trim().split("\n");
  const modeBHeaders = modeBCurrentLines[0]!.split(",");
  const ampereColumn = modeBHeaders.indexOf("current_a_if_scaled");
  expect(ampereColumn).toBeGreaterThanOrEqual(0);
  expect(modeBCurrentLines.slice(1).every((line) => line.split(",")[ampereColumn]?.trim() !== "")).toBe(true);

  const modeBGfilePromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download experimental GEQDSK/ }).click();
  const modeBGfilePath = await (await modeBGfilePromise).path();
  expect(modeBGfilePath).not.toBeNull();
  expect((await stat(modeBGfilePath as string)).size).toBeGreaterThan(10_000);
  await expect(page.getByRole("alert").filter({ hasText: "Artifact download blocked" })).toHaveCount(0);
  await noDocumentOverflow(page);
  await noSeriousAxeViolations(page);
});
