import { expect, test, type Page } from "@playwright/test";

import { installMockService, type MockOptions } from "./mockService";

async function exact(page: Page, options: MockOptions = {}) {
  const log = await installMockService(page, { exactOutcome: "success", ...options });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: "Converged inside the accepted current domain" })).toBeVisible({ timeout: 10_000 });
  return log;
}

test("exact Kernel files require manifest and per-file verification before download", async ({ page }) => {
  await exact(page);
  const bundle = page.locator(".data-bundle").first();
  await expect(bundle).toHaveAttribute("data-phase", "verified");
  await expect(bundle.getByText(/Manifest verified/)).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await bundle.getByRole("button", { name: /result\.json/ }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("result.json");
  await expect(bundle.getByText("result.json verified and downloaded.")).toBeVisible();

  const svgPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download SVG" }).click();
  expect((await svgPromise).suggestedFilename()).toMatch(/presentation\.svg$/);
  const pngPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download PNG" }).click();
  expect((await pngPromise).suggestedFilename()).toMatch(/presentation\.png$/);
  await expect(page.getByText(/not Kernel scientific artifacts/i)).toBeVisible();
});

test("an in-flight verified package can be cancelled without creating a stale ZIP", async ({ page }) => {
  await exact(page, { artifactDelayMs: 800 });
  const bundle = page.locator(".data-bundle").first();
  await expect(bundle).toHaveAttribute("data-phase", "verified");
  let downloads = 0;
  page.on("download", () => { downloads += 1; });
  await bundle.getByRole("button", { name: "Download complete verified ZIP" }).click();
  await bundle.getByRole("button", { name: "Cancel download" }).click();
  await expect(bundle.getByText("Package download cancelled; no ZIP was created.")).toBeVisible();
  expect(downloads).toBe(0);
});

test("tampered manifest and artifact bytes fail closed without a download", async ({ browser }) => {
  const manifestContext = await browser.newContext({ baseURL: "http://127.0.0.1:4184" });
  const manifestPage = await manifestContext.newPage();
  await exact(manifestPage, { manifestTampered: true });
  const rejected = manifestPage.locator(".data-bundle").first();
  await expect(rejected).toHaveAttribute("data-phase", "failed");
  await expect(rejected.getByRole("alert")).toContainText("SHA-256 mismatch");
  await expect(rejected.getByRole("button", { name: /result\.json/ })).toBeDisabled();
  await manifestContext.close();

  const artifactContext = await browser.newContext({ baseURL: "http://127.0.0.1:4184" });
  const artifactPage = await artifactContext.newPage();
  await exact(artifactPage, { artifactTampered: true });
  let downloads = 0;
  artifactPage.on("download", () => { downloads += 1; });
  const bundle = artifactPage.locator(".data-bundle").first();
  await expect(bundle).toHaveAttribute("data-phase", "verified");
  await bundle.getByRole("button", { name: /result\.json/ }).click();
  await expect(bundle.getByText(/Download blocked:/)).toContainText(/length mismatch|SHA-256 mismatch/);
  expect(downloads).toBe(0);
  await artifactContext.close();
});

test("complete ZIP, case JSON, strict import and bounded history form one truthful workflow", async ({ page }) => {
  await exact(page);
  const bundle = page.locator(".data-bundle").first();
  await expect(bundle).toHaveAttribute("data-phase", "verified");
  const caseButton = bundle.getByRole("button", { name: "Download case JSON" });
  await expect(caseButton).toBeEnabled();
  const caseDownloadPromise = page.waitForEvent("download");
  await caseButton.click();
  const caseDownload = await caseDownloadPromise;
  const casePath = await caseDownload.path();
  expect(casePath).not.toBeNull();

  const zipDownloadPromise = page.waitForEvent("download");
  await bundle.getByRole("button", { name: "Download complete verified ZIP" }).click();
  expect((await zipDownloadPromise).suggestedFilename()).toMatch(/\.zip$/);
  await expect(bundle.getByText("Complete package verified and downloaded.")).toBeVisible();

  await page.locator(".file-button input").setInputFiles(casePath as string);
  await expect(page.getByText("Imported record verified — not recomputed.")).toBeVisible();
  await expect(page.getByText("Imported record — not recomputed", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Restore inputs and request a new preview" }).click();
  await expect(page.locator(".data-workspace")).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
});

test("invalid case import is rejected and local history persists across a reload", async ({ page }) => {
  await exact(page);
  await expect(page.locator(".history-card")).toContainText(/validated local case/);
  await page.locator(".file-button input").setInputFiles({
    name: "forged-case.json",
    mimeType: "application/json",
    buffer: Buffer.from('{"format":"openfusionlab_case","password":"secret"}\n'),
  });
  await expect(page.getByText(/Import rejected:/)).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: "Converged inside the accepted current domain" })).toBeVisible({ timeout: 10_000 });
  await expect(page.locator(".history-card")).toContainText(/validated local case/);
});

test("explicit GEQDSK preset recomputes and binds the same exact state", async ({ page }) => {
  const log = await exact(page);
  await expect(page.getByText("1.7 m / 3.2 T").first()).toBeVisible();
  await expect(page.getByText("Wb/rad · no extra 2π")).toBeVisible();
  await page.getByRole("button", { name: "Compute exact GEQDSK" }).click();
  await expect(page.getByText(/Same exact state verified/)).toBeVisible({ timeout: 10_000 });
  expect(log.exactRequests.at(-1)?.operation).toBe("exact_geqdsk");
  expect(log.exactRequests.at(-1)?.payload.physical_config.reference_major_radius_m).toBe(1.7);
  expect(log.exactRequests.at(-1)?.payload.physical_config.plasma_current_sign).toBe(-1);
  const geqdskBundle = page.locator(".data-bundle").filter({ hasText: "SI equilibrium with GEQDSK" });
  await expect(geqdskBundle).toHaveAttribute("data-phase", "verified");
  const downloadPromise = page.waitForEvent("download");
  await geqdskBundle.getByRole("button", { name: /geqdsk\/gfile/ }).click();
  expect((await downloadPromise).suggestedFilename()).toBe("gfile");
});

test("verified data workspace reflows without horizontal document overflow", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await exact(page);
  await expect(page.locator(".data-bundle").first()).toHaveAttribute("data-phase", "verified");
  const width = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth }));
  expect(width.scroll).toBeLessThanOrEqual(width.client);
  await expect(page.getByRole("heading", { name: "Downloads, GEQDSK and recent cases" })).toBeVisible();
});

test("deterministic verified-data visual states", async ({ page }) => {
  await exact(page);
  const workspace = page.locator(".data-workspace");
  await expect(page.locator(".data-bundle").first()).toHaveAttribute("data-phase", "verified");
  await expect(workspace).toHaveScreenshot("data-verified-desktop.png", {
    animations: "disabled",
    mask: [page.locator(".history-list span")],
    maskColor: "#d8d4c9",
    maxDiffPixelRatio: 0,
  });

  await page.locator(".file-button input").setInputFiles({
    name: "invalid.json",
    mimeType: "application/json",
    buffer: Buffer.from("{}\n"),
  });
  await expect(page.getByText(/Import rejected:/)).toBeVisible();
  await expect(page.locator(".import-card")).toHaveScreenshot("data-invalid-import.png", { animations: "disabled", maxDiffPixelRatio: 0 });

  await page.getByRole("button", { name: "Compute exact GEQDSK" }).click();
  await expect(page.getByRole("button", { name: /GEQDSK (queued|running)/ })).toBeVisible();
  await expect(page.locator(".geqdsk-card")).toHaveScreenshot("data-geqdsk-progress.png", { animations: "disabled", maxDiffPixelRatio: 0 });
  const progressImage = await page.locator(".geqdsk-card").screenshot({ animations: "disabled" });
  await expect(page.getByText(/Same exact state verified/)).toBeVisible({ timeout: 10_000 });
  await expect(page.locator(".geqdsk-card")).toHaveScreenshot("data-geqdsk-success.png", { animations: "disabled", maxDiffPixelRatio: 0 });
  const successImage = await page.locator(".geqdsk-card").screenshot({ animations: "disabled" });
  expect(progressImage.equals(successImage)).toBe(false);
  await expect(page.locator(".history-card")).toHaveScreenshot("data-history.png", {
    animations: "disabled",
    mask: [page.locator(".history-list span")],
    maskColor: "#d8d4c9",
    maxDiffPixelRatio: 0,
  });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  const skipBox = await page.locator(".skip-link").boundingBox();
  expect(skipBox === null || skipBox.y + skipBox.height <= 0).toBe(true);
  await workspace.evaluate((element) => element.scrollIntoView({ block: "start" }));
  await expect(page).toHaveScreenshot("data-verified-mobile.png", {
    animations: "disabled",
    maxDiffPixelRatio: 0,
  });
});
