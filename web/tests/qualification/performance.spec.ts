import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

import { expect, test } from "@playwright/test";

import { installMockService } from "../e2e/mockService";
import { interactive } from "../fixtures";

const budgets = JSON.parse(readFileSync(resolve(import.meta.dirname, "../../qualification/budgets.json"), "utf8"));

function p95(values: number[]) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.ceil(0.95 * sorted.length) - 1] as number;
}

test("frozen runtime, route-loading and heap budgets", async ({ page, browser, browserName, baseURL }) => {
  test.skip(browserName !== "chromium", "frozen local runtime budget is pinned to Chromium");
  const dcl: number[] = [];
  const fcp: number[] = [];
  const homeResources: string[] = [];
  for (let index = 0; index < budgets.runtime_ms.sample_count; index += 1) {
    const coldContext = await browser.newContext({ baseURL, colorScheme: "light", locale: "en-US", timezoneId: "Asia/Shanghai" });
    const coldPage = await coldContext.newPage();
    await coldPage.goto("/");
    await expect(coldPage.getByRole("heading", { name: /Shape the field/ })).toBeVisible();
    await coldPage.waitForTimeout(50);
    const timing = await coldPage.evaluate(() => {
      const nav = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming;
      const paint = performance.getEntriesByName("first-contentful-paint")[0];
      return { dcl: nav.domContentLoadedEventEnd, fcp: paint?.startTime ?? Number.NaN };
    });
    expect(Number.isFinite(timing.fcp)).toBe(true);
    dcl.push(timing.dcl);
    fcp.push(timing.fcp);
    homeResources.push(...await coldPage.evaluate(() => performance.getEntriesByType("resource").map((entry) => entry.name)));
    await coldContext.close();
  }
  expect(homeResources.some((url) => /ExplorerPage|DataWorkspace|schema-|artifacts-/.test(url))).toBe(false);

  await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  const heapBefore = await page.evaluate(() => (performance as Performance & { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? null);
  const dispatch: number[] = [];
  const visible: number[] = [];
  const input = page.getByLabel("Total Î").first();
  for (let index = 0; index < 20; index += 1) {
    const normalized = 0.001 + (index % 10) * 0.0002;
    const value = (Number(interactive.baseline_currents_hat[0]) + normalized * Number(interactive.per_group_scale_hat[0])).toPrecision(17);
    const requestPromise = page.waitForRequest((request) => new URL(request.url()).pathname === "/v1/preview");
    const started = performance.now();
    await input.fill(value);
    const request = await requestPromise;
    const dispatched = performance.now();
    const requestId = (request.postDataJSON() as { request_id: string }).request_id;
    await expect(page.locator(".result-id-row")).toHaveAttribute("data-request-id", requestId);
    const shown = performance.now();
    if (index >= 10) dispatch.push(dispatched - started);
    if (index >= 10) visible.push(shown - dispatched);
  }
  const admissionStarted = performance.now();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: /Waiting for the single Python Kernel worker|Re-equilibrating/ })).toBeVisible();
  const exactAdmission = performance.now() - admissionStarted;
  await expect(page.getByRole("heading", { name: "Converged inside the accepted current domain" })).toBeVisible({ timeout: 12_000 });
  await expect(page.locator(".data-bundle").first()).toHaveAttribute("data-phase", "verified");

  const zipStarted = performance.now();
  const zipDownload = page.waitForEvent("download");
  await page.locator(".data-bundle").first().getByRole("button", { name: "Download complete verified ZIP" }).click();
  await zipDownload;
  const zip = performance.now() - zipStarted;

  const caseDownload = page.waitForEvent("download");
  await page.locator(".data-bundle").first().getByRole("button", { name: "Download case JSON" }).click();
  const casePath = await (await caseDownload).path();
  const importStarted = performance.now();
  await page.locator(".file-button input").setInputFiles(casePath as string);
  await expect(page.getByText("Imported record verified — not recomputed.")).toBeVisible();
  const strictImport = performance.now() - importStarted;
  const historyStarted = performance.now();
  await expect(page.locator(".history-card")).toContainText(/validated local case/);
  const history = performance.now() - historyStarted;
  const heapAfter = await page.evaluate(() => (performance as Performance & { memory?: { usedJSHeapSize: number } }).memory?.usedJSHeapSize ?? null);

  const cancelContext = await browser.newContext({ baseURL });
  const cancelPage = await cancelContext.newPage();
  await installMockService(cancelPage, { exactOutcome: "running" });
  await cancelPage.goto("/explorer");
  await expect(cancelPage.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await cancelPage.getByRole("button", { name: "Request exact solve" }).click();
  await expect(cancelPage.getByRole("button", { name: "Cancel exact job" })).toBeVisible();
  const cancelStarted = performance.now();
  await cancelPage.getByRole("button", { name: "Cancel exact job" }).click();
  await expect(cancelPage.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible();
  const cancelTerminal = performance.now() - cancelStarted;
  await cancelContext.close();

  const report = {
    format: "openfusionlab_browser_runtime_performance",
    format_version: "1.0.0",
    environment: budgets.environment,
    samples: { home_dom_content_loaded_ms: dcl, home_first_contentful_paint_ms: fcp, preview_dispatch_ms: dispatch, preview_visible_ms: visible },
    measurements: {
      home_dom_content_loaded_p95: p95(dcl),
      home_first_contentful_paint_p95: p95(fcp),
      preview_dispatch_p95: p95(dispatch),
      preview_visible_p95: p95(visible),
      exact_admission_visible: exactAdmission,
      cancel_terminal: cancelTerminal,
      verified_zip: zip,
      strict_import: strictImport,
      history_operation: history,
      heap_before: heapBefore,
      heap_after: heapAfter,
      heap_growth: heapBefore === null || heapAfter === null ? null : heapAfter - heapBefore,
    },
    budgets,
  };
  const output = resolve(import.meta.dirname, "../../../output/browser_qualification/runtime-performance.json");
  mkdirSync(resolve(output, ".."), { recursive: true });
  writeFileSync(output, `${JSON.stringify(report, null, 2)}\n`);

  expect(p95(dcl)).toBeLessThanOrEqual(budgets.runtime_ms.home_dom_content_loaded_p95);
  expect(p95(fcp)).toBeLessThanOrEqual(budgets.runtime_ms.home_first_contentful_paint_p95);
  expect(p95(dispatch)).toBeLessThanOrEqual(budgets.runtime_ms.preview_dispatch_p95);
  expect(p95(visible)).toBeLessThanOrEqual(budgets.runtime_ms.preview_visible_p95);
  expect(exactAdmission).toBeLessThanOrEqual(budgets.runtime_ms.exact_admission_visible_p95);
  expect(cancelTerminal).toBeLessThanOrEqual(budgets.runtime_ms.cancel_terminal_max);
  expect(zip).toBeLessThanOrEqual(budgets.runtime_ms.verified_zip_max);
  expect(strictImport).toBeLessThanOrEqual(budgets.runtime_ms.strict_import_max);
  expect(history).toBeLessThanOrEqual(budgets.runtime_ms.history_operation_max);
  expect(heapAfter).not.toBeNull();
  expect(heapAfter as number).toBeLessThanOrEqual(budgets.memory_bytes.heap_after_workflow_max);
  expect((heapAfter as number) - (heapBefore as number)).toBeLessThanOrEqual(budgets.memory_bytes.heap_growth_max);
});
