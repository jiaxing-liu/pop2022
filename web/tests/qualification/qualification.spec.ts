import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { installMockService } from "../e2e/mockService";
import { interactive } from "../fixtures";

const require = createRequire(import.meta.url);
const axePath = require.resolve("axe-core/axe.min.js");
const livePreview = JSON.parse(readFileSync(resolve(import.meta.dirname, "../../../output/browser_qualification/live-kernel/responses/preview-zero.response.json"), "utf8"));

async function waitPreview(page: Page) {
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
}

async function runExact(page: Page) {
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: "Converged inside the accepted current domain" })).toBeVisible({ timeout: 12_000 });
}

async function axeViolations(page: Page) {
  await page.addScriptTag({ path: axePath });
  return page.evaluate(async () => {
    const result = await (window as any).axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
      resultTypes: ["violations"],
    });
    return result.violations.map((violation: any) => ({
      id: violation.id,
      impact: violation.impact,
      targets: violation.nodes.map((node: any) => node.target),
    }));
  });
}

test("public navigation is local and authentication fails closed", async ({ page }) => {
  const external: string[] = [];
  page.on("request", (request) => {
    const host = new URL(request.url()).hostname;
    if (!["127.0.0.1", "api.openfusionlab.com"].includes(host)) external.push(request.url());
  });
  const log = await installMockService(page, { authenticated: false });
  for (const [path, heading] of [["/", "Shape the field"], ["/model", "Model, conventions and limits"], ["/guide", "From current edit"], ["/formats", "Formats and provenance"]] as const) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: new RegExp(heading) }).first()).toBeVisible();
  }
  await page.goto("/explorer");
  await expect(page).toHaveURL(/\/login/);
  await page.getByLabel("Username").fill("jxliu");
  await page.getByLabel("Password").fill("qualification-only-secret");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Equilibrium Explorer", exact: true })).toBeVisible();
  expect(log.loginBodies).toEqual([{ username: "jxliu", passwordPresent: true }]);
  expect(await page.evaluate(() => ({ local: Object.keys(localStorage), session: Object.keys(sessionStorage) }))).toEqual({ local: [], session: [] });
  expect(external).toEqual([]);
});

test("a live Python non-square preview preserves truth and orientation", async ({ page }) => {
  await installMockService(page, { previewResponseDocument: livePreview });
  await page.goto("/explorer");
  await waitPreview(page);
  await expect(page.getByText("129 R × 131 Z")).toBeVisible();
  await expect(page.getByText("Frozen-source preview", { exact: true }).first()).toBeVisible();
  await expect(page.locator(".axis-mark")).toHaveAttribute("data-r-hat", String(livePreview.data.critical_points.magnetic_axis.R_hat));
  await expect(page.locator(".returned-boundary")).toBeVisible();
  await expect(page.getByText(/COCOS 3/).last()).toBeVisible();
});

test("exact, stale, failure and cancel states never overclaim", async ({ browser, baseURL }) => {
  const success = await browser.newContext({ baseURL });
  const successPage = await success.newPage();
  await installMockService(successPage);
  await successPage.goto("/explorer");
  await waitPreview(successPage);
  await runExact(successPage);
  await successPage.getByLabel("Total Î").nth(1).fill(String((interactive.baseline_currents_hat[1] as number) + 0.005 * (interactive.per_group_scale_hat[1] as number)));
  await expect(successPage.getByText("Retained prior result", { exact: true })).toBeVisible();
  await expect(successPage.getByText("Export blocked", { exact: true }).first()).toBeVisible();
  await success.close();

  const failed = await browser.newContext({ baseURL });
  const failedPage = await failed.newPage();
  await installMockService(failedPage, { exactOutcome: "failed" });
  await failedPage.goto("/explorer");
  await waitPreview(failedPage);
  await failedPage.getByRole("button", { name: "Request exact solve" }).click();
  await expect(failedPage.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible({ timeout: 12_000 });
  await expect(failedPage.getByText("Kernel says export-eligible")).toHaveCount(0);
  await failed.close();

  const cancelled = await browser.newContext({ baseURL });
  const cancelPage = await cancelled.newPage();
  const log = await installMockService(cancelPage, { exactOutcome: "running" });
  await cancelPage.goto("/explorer");
  await waitPreview(cancelPage);
  await cancelPage.getByRole("button", { name: "Request exact solve" }).click();
  await cancelPage.getByRole("button", { name: "Cancel exact job" }).click();
  await expect.poll(() => log.cancelCount).toBe(1);
  await expect(cancelPage.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible({ timeout: 12_000 });
  await cancelled.close();
});

test("verified data, local history, import and GEQDSK work end to end", async ({ page }) => {
  await installMockService(page);
  await page.goto("/explorer");
  await waitPreview(page);
  await runExact(page);
  const bundle = page.locator(".data-bundle").first();
  await expect(bundle).toHaveAttribute("data-phase", "verified");
  const caseDownload = page.waitForEvent("download");
  await bundle.getByRole("button", { name: "Download case JSON" }).click();
  const casePath = await (await caseDownload).path();
  expect(casePath).not.toBeNull();
  await page.locator(".file-button input").setInputFiles(casePath as string);
  await expect(page.getByText("Imported record verified — not recomputed.")).toBeVisible();
  await expect(page.locator(".history-card")).toContainText(/validated local case/);
  await page.getByRole("button", { name: "Compute exact GEQDSK" }).click();
  await expect(page.getByText(/Same exact state verified/)).toBeVisible({ timeout: 12_000 });
  await expect(page.locator(".data-bundle").filter({ hasText: "SI equilibrium with GEQDSK" })).toHaveAttribute("data-phase", "verified");
});

test("A and AA automated accessibility checks report no violation", async ({ page, browser, baseURL }) => {
  await installMockService(page);
  for (const path of ["/", "/model", "/explorer"]) {
    await page.goto(path);
    if (path === "/explorer") await waitPreview(page);
    expect(await axeViolations(page)).toEqual([]);
  }
  await runExact(page);
  expect(await axeViolations(page)).toEqual([]);

  await page.locator(".file-button input").setInputFiles({ name: "invalid.json", mimeType: "application/json", buffer: Buffer.from("{}\n") });
  await expect(page.getByText(/Import rejected:/)).toBeVisible();
  expect(await axeViolations(page)).toEqual([]);
  await page.getByLabel("Total Î").nth(1).fill(String((interactive.baseline_currents_hat[1] as number) + 0.005 * (interactive.per_group_scale_hat[1] as number)));
  await expect(page.getByText("Retained prior result", { exact: true })).toBeVisible();
  expect(await axeViolations(page)).toEqual([]);

  const warningContext = await browser.newContext({ baseURL, bypassCSP: true });
  const warningPage = await warningContext.newPage();
  await installMockService(warningPage, { previewWarning: true });
  await warningPage.goto("/explorer");
  await waitPreview(warningPage);
  await expect(warningPage.getByText("Preview is near the qualified trust margin.")).toBeVisible();
  expect(await axeViolations(warningPage)).toEqual([]);
  await warningContext.close();

  const failureContext = await browser.newContext({ baseURL, bypassCSP: true });
  const failurePage = await failureContext.newPage();
  await installMockService(failurePage, { previewFailure: true });
  await failurePage.goto("/explorer");
  await expect(failurePage.getByRole("heading", { name: "No current field response is displayed" })).toBeVisible();
  expect(await axeViolations(failurePage)).toEqual([]);
  await failureContext.close();
});

test("keyboard, touch, reduced motion and 200-percent reflow remain usable", async ({ page }) => {
  await page.setViewportSize({ width: 640, height: 512 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await installMockService(page);
  await page.goto("/explorer");
  await waitPreview(page);
  await page.keyboard.press("Tab");
  await expect(page.locator(".skip-link")).toBeFocused();
  expect(await page.evaluate(() => matchMedia("(prefers-reduced-motion: reduce)").matches)).toBe(true);
  const size = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth }));
  expect(size.scroll).toBeLessThanOrEqual(size.client);
  const undersized = await page.locator("button, select").evaluateAll((elements) => elements.filter((element) => !(element as HTMLButtonElement).disabled).map((element) => element.getBoundingClientRect()).filter((box) => box.width > 0 && box.height > 0 && (box.width < 44 || box.height < 44)));
  expect(undersized).toEqual([]);
});

test("project-specific desktop and mobile visual evidence", async ({ page }) => {
  await installMockService(page);
  await page.goto("/explorer");
  await waitPreview(page);
  await runExact(page);
  await page.evaluate(() => document.fonts.ready);
  await expect(page).toHaveScreenshot("exact-data-desktop.png", { animations: "disabled", mask: [page.locator(".history-list span")], maskColor: "#d8d4c9", maxDiffPixelRatio: 0 });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/explorer");
  await waitPreview(page);
  await page.evaluate(() => document.fonts.ready);
  await expect(page).toHaveScreenshot("preview-mobile.png", { animations: "disabled", maxDiffPixelRatio: 0 });
});
