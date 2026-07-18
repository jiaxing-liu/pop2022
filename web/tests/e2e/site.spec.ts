import { createRequire } from "node:module";
import { readFile } from "node:fs/promises";

import { expect, test } from "@playwright/test";

import { installMockService } from "./mockService";
import { forwardResponse, interactive, serviceCapabilities } from "../fixtures";

const require = createRequire(import.meta.url);
const axePath = require.resolve("axe-core/axe.min.js");

function currentAt(groupIndex: number, normalizedDelta: number): string {
  const baseline = interactive.baseline_currents_hat[groupIndex] as number;
  const scale = interactive.per_group_scale_hat[groupIndex] as number;
  return (baseline + scale * normalizedDelta).toPrecision(17);
}

test("public routes are local, responsive and scientifically explicit", async ({ page }) => {
  const external: string[] = [];
  page.on("request", (request) => {
    const host = new URL(request.url()).hostname;
    if (!["127.0.0.1", "api.openfusionlab.com"].includes(host)) external.push(request.url());
  });
  await installMockService(page, { authenticated: false });
  const routes = [["/", "Shape the field"], ["/model", "Model, conventions and limits"], ["/guide", "From current edit"], ["/formats", "Formats and provenance"]] as const;
  for (const [path, heading] of routes) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: new RegExp(heading) }).first()).toBeVisible();
  }
  await expect(page.locator("body")).toContainText("COCOS 3");
  expect(external).toEqual([]);
});

test("localized routes preserve path and query while changing presentation only", async ({ page }) => {
  await installMockService(page, { authenticated: false });
  await page.goto("/zh-Hans/model?source=locale-test#contract");
  await expect(page.getByRole("heading", { name: "模型、约定与限制" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "zh-Hans");
  await page.getByLabel("语言").selectOption("en");
  await expect(page).toHaveURL(/\/en\/model\?source=locale-test#contract$/);
  await expect(page.getByRole("heading", { name: "Model, conventions and limits" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
});

test("English and Simplified Chinese submit identical scientific target payloads", async ({ page }) => {
  const log = await installMockService(page);

  await page.goto("/en/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await page.getByRole("spinbutton", { name: /Matching-point count/ }).fill("50");
  await page.getByLabel("η").selectOption("0.001");
  await page.getByLabel("Generate experimental GEQDSK").check();
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect.poll(() => log.forwardRequests.length).toBe(1);

  await page.goto("/zh-Hans/explorer");
  await page.getByRole("tab", { name: /目标形状设计/ }).click();
  await page.getByRole("spinbutton", { name: /匹配点数量/ }).fill("50");
  await page.getByLabel("η").selectOption("0.001");
  await page.getByLabel("生成实验性 GEQDSK").check();
  await page.getByRole("button", { name: "求解目标形状" }).click();
  await expect.poll(() => log.forwardRequests.length).toBe(2);

  expect(log.forwardRequests[1]?.payload).toEqual(log.forwardRequests[0]?.payload);
});

test("login follows one-use challenge and never persists credentials", async ({ page }) => {
  const log = await installMockService(page, { authenticated: false });
  await page.goto("/explorer");
  await expect(page).toHaveURL(/\/en\/login\?next=(%2Fen%2Fexplorer|\/en\/explorer)/);
  await page.getByLabel("Username").fill("jxliu");
  await page.getByLabel("Password").fill("temporary-test-secret");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect.poll(() => new URL(page.url()).pathname).toBe("/en/explorer");
  await expect(page.getByRole("heading", { name: "Equilibrium Explorer", exact: true })).toBeVisible();
  expect(log.loginBodies).toEqual([{ username: "jxliu", passwordPresent: true }]);
  expect(await page.evaluate(() => ({ local: Object.keys(localStorage), session: Object.keys(sessionStorage) }))).toEqual({ local: ["openfusionlab.locale"], session: [] });
});

test("login failure is explicit and clears the password field", async ({ page }) => {
  await installMockService(page, { authenticated: false, rejectLogin: true });
  await page.goto("/explorer");
  await page.getByLabel("Username").fill("jxliu");
  await page.getByLabel("Password").fill("temporary-test-secret");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toHaveText("Authentication failed.");
  await expect(page.getByLabel("Password")).toHaveValue("");
  await expect(page).toHaveURL(/\/login/);
});

test("preview stays non-equilibrium and renders non-square R-Z truth", async ({ page }) => {
  await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await expect(page.getByText("Frozen-source preview", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("5 R × 3 Z")).toBeVisible();
  await expect(page.locator(".returned-boundary")).toBeVisible();
  await expect(page.locator(".axis-mark")).toHaveAttribute("data-r-hat", "1");
  await expect(page.locator(".x-marks > g")).toHaveCount(2);
  await expect(page.locator(".pf-filaments > g")).toHaveCount(14);
  await expect(page.getByRole("button", { name: "Machine view" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("X1 R̂", { exact: true })).toBeVisible();
  await expect(page.getByText("X2 Ẑ", { exact: true })).toBeVisible();
  await expect(page.getByText("Active PF filament geometry", { exact: true })).toBeVisible();
  await expect(page.locator(".artifact-list .artifact-button")).toHaveAttribute("aria-disabled", "true");
  await expect(page.locator(".polarity-key .negative")).toHaveCount(4);
  await expect(page.locator(".polarity-key .polarity:not(.negative)")).toHaveCount(3);
});

test("response Jacobian exposes every qualified matrix and exports complete CSV", async ({ page }) => {
  await installMockService(page);
  await page.goto("/explorer");
  await page.getByLabel("Include response Jacobian").check();
  const table = page.getByTestId("complete-response-jacobian");
  await expect(table).toBeVisible();
  await expect(table.locator("tbody tr")).toHaveCount(28);
  await expect(table).toContainText("implicit derivative");
  await expect(table).toContainText("finite difference");
  await expect(table).toContainText("Richardson error");
  await expect(page.getByText("analytic max scaled difference", { exact: true })).toBeVisible();
  await expect(page.getByText("One observable uses finite differences only.")).toBeVisible();

  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download Jacobian CSV" }).click();
  const download = await downloadPromise;
  const path = await download.path();
  expect(path).not.toBeNull();
  const csv = await readFile(path!, "utf-8");
  expect(csv).toContain("implicit_hat_per_current,finite_difference_hat_per_current,richardson_error_hat_per_current");
  expect(csv.trim().split("\n")).toHaveLength(29);
});

test("target shape design edits trusted geometry and publishes only a forward equilibrium", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();

  await expect(page.getByRole("heading", { name: "Target shape design" })).toBeVisible();
  await expect(page.getByLabel("Trusted preset family").locator("option")).toHaveCount(4);
  await expect(page.getByText("Input geometry only", { exact: true })).toBeVisible();
  await expect(page.locator(".geometry-preview .pf-filaments > g")).toHaveCount(14);

  await page.getByLabel("Axis R̂").fill("1.01");
  await page.getByRole("spinbutton", { name: /Matching-point count/ }).fill("7");
  await expect(page.getByRole("button", { name: "Solve target shape" })).toBeDisabled();
  await page.getByRole("spinbutton", { name: /Matching-point count/ }).fill("50");
  await page.getByLabel("η").selectOption("0.001");
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();
  await expect(page.locator(".equilibrium-frame .pf-filaments > g")).toHaveCount(14);
  await page.getByRole("button", { name: "Plasma flux" }).click();
  await expect(page.getByRole("button", { name: "Plasma flux" })).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".equilibrium-plot desc")).toContainText("Plasma flux");
  await page.getByRole("button", { name: "Total flux" }).click();
  await expect(page.getByText("Experimental GEQDSK not requested", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /Download coil currents/ })).toBeVisible();
  expect(log.forwardRequests).toHaveLength(1);
  const design = log.forwardRequests[0]?.payload.design;
  expect(design.magnetic_axis.R_hat).toBe(1.01);
  expect(design.filaments).toHaveLength(14);
  expect(log.forwardRequests[0]?.payload.numerics).toEqual({ matching_point_count: 50, matching_eta: 0.001 });
  await expect(page.getByText("50 × 7", { exact: true })).toBeVisible();
  await expect(page.getByText("numpy_svd_lstsq", { exact: true })).toBeVisible();
  await page.getByText("Complete immutable numerical configuration", { exact: true }).click();
  await expect(page.getByTestId("frozen-numerical-configuration")).toContainText("sympy_digits");
  expect(design).not.toHaveProperty("output_grid");
  expect(design).not.toHaveProperty("solver");
  expect(design).not.toHaveProperty("current_groups");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);

  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByText("Retained result", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: /Download coil currents/ })).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Download coil currents/ })).toBeVisible();

  await page.getByLabel("Trusted preset family").selectOption("asymmetric_baseline");
  await expect(page.getByText("All upper and lower filaments are independent in this family.")).toBeVisible();
  await expect(page.locator(".coordinate-row").filter({ hasText: "PF7L" })).toHaveCount(1);
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();
  await expect(page.getByText("X2 Ẑ", { exact: true })).toBeVisible();
  await expect(page.getByText("PF7L", { exact: true }).last()).toBeVisible();
  expect(log.forwardRequests.at(-1)?.payload.design.preset_id).toBe("asymmetric_baseline");
  expect(Object.keys(forwardResponse("check", "asymmetric_baseline").data.pf_currents_hat)).not.toEqual(
    serviceCapabilities.target_design.presets.find((item) => item.preset_id === "asymmetric_baseline")?.current_group_ids,
  );
});

test("target shape design adds, removes and solves a bounded mirrored coil pair", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await expect(page.getByText("7 current groups", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /Add mirrored pair/ }).click();
  await expect(page.getByText("8 current groups", { exact: true })).toBeVisible();
  await expect(page.locator(".geometry-preview .pf-filaments > g")).toHaveCount(16);
  await page.getByRole("button", { name: "Remove current group PF8_pair" }).click();
  await expect(page.getByText("7 current groups", { exact: true })).toBeVisible();
  await expect(page.locator(".geometry-preview .pf-filaments > g")).toHaveCount(14);
  await page.getByRole("button", { name: /Add mirrored pair/ }).click();
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();
  expect(log.forwardRequests.at(-1)?.payload.design.filaments).toHaveLength(16);
  await expect(page.locator(".equilibrium-frame .pf-filaments > g")).toHaveCount(16);
});

test("target shape design adds, removes and solves a bounded independent filament", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await page.getByLabel("Trusted preset family").selectOption("asymmetric_baseline");
  await expect(page.getByText("14 current groups", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: /Add independent filament/ }).click();
  await expect(page.getByText("15 current groups", { exact: true })).toBeVisible();
  await expect(page.locator(".geometry-preview .pf-filaments > g")).toHaveCount(15);
  await page.getByRole("button", { name: "Remove current group PF8U" }).click();
  await expect(page.getByText("14 current groups", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: /Add independent filament/ }).click();

  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();
  expect(log.forwardRequests.at(-1)?.payload.design.filaments).toHaveLength(15);
  expect(log.forwardRequests.at(-1)?.payload.design.filaments.at(-1)).toMatchObject({
    id: "PF8U",
    group_id: "PF8U",
  });
  await expect(page.locator(".equilibrium-frame .pf-filaments > g")).toHaveCount(15);
});

test("target design can request and download a clearly experimental GEQDSK", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await page.getByLabel("Generate experimental GEQDSK").check();
  await expect(page.getByLabel("Reference major radius")).toHaveValue("1.7");
  await expect(page.getByLabel("Reference magnetic field")).toHaveValue("3.2");
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByText("Experimental GEQDSK ready", { exact: true })).toBeVisible();
  await expect(page.locator(".export-note")).toContainText("production_ready=false");
  expect(log.forwardRequests.at(-1)?.payload.export).toEqual({
    experimental_geqdsk: true,
    physical_export: serviceCapabilities.target_design.experimental_geqdsk.defaults,
  });
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download experimental GEQDSK/ }).click();
  expect((await downloadPromise).suggestedFilename()).toBe("gfile");
  await page.getByText(/All artifact downloads/).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
  await page.getByLabel(/B · Target plasma current/).check();
  await expect(page.getByLabel("Signed target plasma current")).toHaveValue("-6030.5779049");
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByText("Experimental GEQDSK ready", { exact: true })).toBeVisible();
  expect(log.forwardRequests.at(-1)?.payload.export.physical_export).toMatchObject({
    scale_mode: "target_plasma_current",
    reference_magnetic_field_t: null,
    target_plasma_current_a: -6030.5779049,
  });
  await expect(page.getByText("Submitted target CURRENT", { exact: true })).toBeVisible();
  await expect(page.getByText("Calculated CURRENT", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
});

test("target Kernel warnings remain visible and warning-dominant", async ({ page }) => {
  await installMockService(page, { forwardWarning: true });
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await page.getByRole("button", { name: "Solve target shape" }).click();

  await expect(page.getByRole("heading", { name: "Review the Kernel diagnostics" })).toBeVisible();
  await expect(page.getByText("Review warnings", { exact: true })).toBeVisible();
  await expect(page.locator(".state-diagnostic").filter({ hasText: "Kernel warnings" })).toContainText("condition number");
  await expect(page.getByText("Experimental GEQDSK not requested", { exact: true })).toBeVisible();
});

test("target artifact tampering is blocked without invalidating the equilibrium", async ({ page }) => {
  await installMockService(page, { artifactTampered: true });
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await page.getByRole("button", { name: "Solve target shape" }).click();
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();

  await page.getByText(/All artifact downloads/).click();
  await page.getByRole("button", { name: /forward\/result.json/ }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Artifact download blocked" })).toContainText("SHA-256 mismatch");
  await expect(page.getByRole("heading", { name: "Target shape solved by the Python Kernel" })).toBeVisible();
});

test("target shape design has deterministic responsive visual evidence", async ({ page }) => {
  await installMockService(page);
  await page.goto("/explorer");
  await page.getByRole("tab", { name: /Target shape design/ }).click();
  await expect(page.getByText("Input geometry only", { exact: true })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator(".target-layout")).toHaveScreenshot("target-design-desktop.png", {
    animations: "disabled",
    maxDiffPixelRatio: 0,
  });

  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
  await expect(page.locator(".target-layout")).toHaveScreenshot("target-design-mobile.png", {
    animations: "disabled",
    maxDiffPixelRatio: 0,
  });
});

for (const [name, viewport] of Object.entries({ desktop: { width: 1440, height: 1024 }, tablet: { width: 1024, height: 1366 }, mobile: { width: 390, height: 844 }, reflow: { width: 720, height: 900 } })) {
  test(`Simplified Chinese scientific views remain deterministic at ${name}`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await installMockService(page);
    await page.goto("/zh-Hans/explorer");
    await expect(page.locator("html")).toHaveAttribute("lang", "zh-Hans");
    await expect(page.locator(".equilibrium-plot")).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
    await expect(page).toHaveScreenshot(`zh-preview-${name}.png`, {
      animations: "disabled",
      maxDiffPixelRatio: 0,
    });

    await page.getByRole("tab", { name: /目标形状设计/ }).click();
    await expect(page.getByText("仅输入几何", { exact: true })).toBeVisible();
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true);
    await expect(page.locator(".target-layout")).toHaveScreenshot(`zh-target-${name}.png`, {
      animations: "disabled",
      maxDiffPixelRatio: 0,
    });
  });
}

test("preview pending, warning and failure states remain non-equilibrium", async ({ browser }) => {
  const pendingContext = await browser.newContext({ baseURL: "http://127.0.0.1:4184" });
  const pendingPage = await pendingContext.newPage();
  await installMockService(pendingPage, { previewDelay: () => 700 });
  await pendingPage.goto("/explorer");
  await expect(pendingPage.getByRole("heading", { name: "Updating — not an equilibrium" })).toBeVisible();
  await expect(pendingPage.getByText("Export blocked", { exact: true }).first()).toBeVisible();
  await pendingContext.close();

  const warningContext = await browser.newContext({ baseURL: "http://127.0.0.1:4184" });
  const warningPage = await warningContext.newPage();
  await installMockService(warningPage, { previewWarning: true });
  await warningPage.goto("/explorer");
  await expect(warningPage.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await expect(warningPage.getByText("Preview is near the qualified trust margin.")).toBeVisible();
  await warningContext.close();

  const failureContext = await browser.newContext({ baseURL: "http://127.0.0.1:4184" });
  const failurePage = await failureContext.newPage();
  await installMockService(failurePage, { previewFailure: true });
  await failurePage.goto("/explorer");
  await expect(failurePage.getByRole("heading", { name: "No current field response is displayed" })).toBeVisible();
  await expect(failurePage.getByText("preview_unavailable", { exact: true })).toBeVisible();
  await expect(failurePage.locator(".equilibrium-plot")).toHaveCount(0);
  await failureContext.close();
});

test("rapid edits cannot let an older preview overwrite the newest request", async ({ page }) => {
  const log = await installMockService(page, { previewDelay: (index) => index === 2 ? 800 : 0 });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  const input = page.getByLabel("Total Î").first();
  await input.fill(currentAt(0, 0.005));
  await expect.poll(() => log.previewRequests.length).toBe(2);
  await input.fill(currentAt(0, 0.01));
  await expect.poll(() => log.previewRequests.length).toBe(3);
  const newest = log.previewRequests[2]?.request_id as string;
  await expect(page.locator(".result-id-row")).toHaveAttribute("data-request-id", newest);
  await page.waitForTimeout(900);
  await expect(page.locator(".result-id-row")).toHaveAttribute("data-request-id", newest);
});

test("outside-certificate input stays unclipped and runs only as experimental exact", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  const before = log.previewRequests.length;
  const input = page.getByLabel("Total Î").first();
  await input.fill(currentAt(0, 0.1));
  await expect(input).toHaveValue(currentAt(0, 0.1));
  await expect(page.getByText("Experimental exact region: outside the frozen certificate", { exact: true })).toBeVisible();
  const experimental = page.getByRole("button", { name: "Run experimental exact solve" });
  await expect(experimental).toBeEnabled();
  await page.waitForTimeout(500);
  expect(log.previewRequests).toHaveLength(before);
  await experimental.click();
  await expect(page.getByRole("heading", { name: "Converged outside the frozen production certificate" })).toBeVisible({ timeout: 10_000 });
  expect(log.exactRequests.at(-1)?.operation).toBe("experimental_exact");
  await expect(page.getByText("production GEQDSK export remains blocked", { exact: false })).toBeVisible();
});

test("current sliders expose the useful range without changing the typed safety bound", async ({ page }) => {
  await installMockService(page);
  await page.goto("/explorer");
  const slider = page.getByLabel("Local slider").first();
  const minimum = Number(await slider.getAttribute("min"));
  const maximum = Number(await slider.getAttribute("max"));
  const baseline = interactive.baseline_currents_hat[0] as number;
  const scale = interactive.per_group_scale_hat[0] as number;
  const halfRange = (maximum - minimum) / 2;
  expect(halfRange).toBeGreaterThanOrEqual(10 * scale - 1e-12);
  expect(halfRange).toBeGreaterThanOrEqual(0.1 * Math.abs(baseline) - 1e-12);

  const input = page.getByLabel("Total Î").first();
  await input.fill(String(baseline + 1000.01));
  await expect(page.getByRole("heading", { name: "A signed current is invalid" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Run experimental exact solve" })).toBeDisabled();
});

test("PF response can add, remove and solve a custom mirrored topology", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByText("7 current groups", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Add mirrored pair" }).click();
  await expect(page.getByText("8 current groups", { exact: true })).toBeVisible();
  await expect(page.getByText("Dynamic minimum: 16 matching points", { exact: true })).toBeVisible();
  await expect(page.getByText("A new response baseline is required", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Remove current group PF8_pair" }).click();
  await expect(page.getByText("7 current groups", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Add mirrored pair" }).click();

  await page.getByRole("button", { name: "Build response baseline" }).click();
  await expect(page.getByText("Custom experimental baseline active", { exact: true })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByLabel("Total Î")).toHaveCount(8);
  expect(log.forwardRequests.at(-1)?.payload.design.filaments).toHaveLength(16);

  await page.getByRole("button", { name: "Run experimental exact solve" }).click();
  await expect(page.getByRole("heading", { name: "Converged outside the frozen production certificate" })).toBeVisible({ timeout: 10_000 });
  expect(log.exactRequests.at(-1)?.operation).toBe("experimental_exact");
  expect(log.exactRequests.at(-1)?.payload.design.filaments).toHaveLength(16);
  await expect(page.locator(".equilibrium-frame .pf-filaments > g, .equilibrium-plot .pf-filaments > g")).toHaveCount(16);
});

test("PF response can add, remove and solve a custom independent topology", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await page.getByLabel("Qualified case").selectOption("asymmetric_baseline");
  await expect(page.getByText("14 current groups", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Add independent filament" }).click();
  await expect(page.getByText("15 current groups", { exact: true })).toBeVisible();
  await expect(page.getByText("Dynamic minimum: 15 matching points", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Remove current group PF8U" }).click();
  await expect(page.getByText("14 current groups", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Add independent filament" }).click();

  await page.getByRole("button", { name: "Build response baseline" }).click();
  await expect(page.getByText("Custom experimental baseline active", { exact: true })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByLabel("Total Î")).toHaveCount(15);
  expect(log.forwardRequests.at(-1)?.payload.design.filaments).toHaveLength(15);
  expect(log.forwardRequests.at(-1)?.payload.design.filaments.at(-1)).toMatchObject({
    id: "PF8U",
    group_id: "PF8U",
  });

  await page.getByRole("button", { name: "Run experimental exact solve" }).click();
  await expect(page.getByRole("heading", { name: "Converged outside the frozen production certificate" })).toBeVisible({ timeout: 10_000 });
  expect(log.exactRequests.at(-1)?.operation).toBe("experimental_exact");
  expect(log.exactRequests.at(-1)?.payload.design.filaments).toHaveLength(15);
  expect(Object.keys(log.exactRequests.at(-1)?.payload.delta_currents_hat ?? {})).toHaveLength(15);
  await expect(page.locator(".equilibrium-frame .pf-filaments > g, .equilibrium-plot .pf-filaments > g")).toHaveCount(15);
});

test("a coupled-domain boundary input is accepted without clipping", async ({ page }) => {
  const log = await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  const before = log.previewRequests.length;
  const input = page.getByLabel("Total Î").first();
  await input.fill(currentAt(0, interactive.normalized_radius));
  await expect.poll(() => log.previewRequests.length).toBe(before + 1);
  await expect(input).toHaveValue(currentAt(0, interactive.normalized_radius));
  await expect(page.getByRole("button", { name: "Request exact solve" })).toBeEnabled();
});

test("exact queue reaches qualified result, then an edit makes it stale", async ({ page }) => {
  const log = await installMockService(page, { exactOutcome: "success" });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: /Waiting for the single Python Kernel worker|Re-equilibrating/ })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Converged inside the accepted current domain" })).toBeVisible({ timeout: 10_000 });
  await expect(page.locator(".plot-summary")).toContainText("Kernel-qualified exact equilibrium");
  await expect(page.getByText("Kernel says export-eligible")).toBeVisible();
  expect(log.exactIdempotencyKeys).toHaveLength(1);
  expect(log.exactIdempotencyKeys[0]).toMatch(/^ofl-[0-9a-f-]{36}$/);
  await page.getByLabel("Total Î").nth(1).fill(currentAt(1, 0.005));
  await expect(page.getByText("Retained prior result", { exact: true })).toBeVisible();
  await expect(page.getByText(/This evidence is stale/)).toBeVisible();
  await expect(page.getByText("Export blocked", { exact: true }).first()).toBeVisible();
});

test("exact warning remains qualified but publishes its warning", async ({ page }) => {
  await installMockService(page, { exactWarning: true });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: "Converged; review the published warning" })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText(/close to a qualification margin/)).toBeVisible();
  await expect(page.getByText("Kernel says export-eligible")).toBeVisible();
});

test("queue admission failure cannot publish or reuse an equilibrium", async ({ page }) => {
  await installMockService(page, { admissionRejected: true });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: "No new equilibrium was published" })).toBeVisible();
  await expect(page.getByText("The bounded exact queue is full.").first()).toBeVisible();
  await expect(page.getByText("queue_full", { exact: true })).toBeVisible();
  await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
});

test("exact failure and cancellation never publish a new equilibrium", async ({ page }) => {
  await installMockService(page, { exactOutcome: "failed" });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible({ timeout: 10_000 });
  await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
});

test("running exact job can be cancelled explicitly", async ({ page }) => {
  const log = await installMockService(page, { exactOutcome: "running" });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Request exact solve" }).click();
  await expect(page.getByRole("heading", { name: /Waiting for the single Python Kernel worker|Re-equilibrating/ })).toBeVisible();
  await page.getByRole("button", { name: "Cancel exact job" }).click();
  await expect.poll(() => log.cancelCount).toBe(1);
  await expect(page.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible({ timeout: 8_000 });
});

for (const terminal of ["timed_out", "interrupted"] as const) {
  test(`exact ${terminal} is terminal and produces no equilibrium`, async ({ page }) => {
    await installMockService(page, { exactOutcome: terminal });
    await page.goto("/explorer");
    await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
    await page.getByRole("button", { name: "Request exact solve" }).click();
    await expect(page.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible({ timeout: 10_000 });
    await expect(page.getByText("Kernel says export-eligible")).toHaveCount(0);
  });
}

test("capability mutation fails closed without a plot", async ({ page }) => {
  await installMockService(page, { capabilityMutation: (value) => { value.interactive.clipping_allowed = true; } });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Explorer is unavailable" })).toBeVisible();
  await expect(page.locator(".equilibrium-plot")).toHaveCount(0);
  await expect(page.getByText(/clipping must remain disabled/i)).toBeVisible();
});

test("well-formed but unaccepted capability identity fails closed", async ({ page }) => {
  await installMockService(page, { capabilityMutation: (value) => {
    value.interactive.domain_certificate_id = "0".repeat(64);
  } });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Explorer is unavailable" })).toBeVisible();
  await expect(page.getByText(/accepted scientific domain/i)).toBeVisible();
  await expect(page.locator(".equilibrium-plot")).toHaveCount(0);
});

test("an offline API fails closed with a visible diagnostic", async ({ page }) => {
  await installMockService(page, { capabilityOffline: true });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Explorer is unavailable" })).toBeVisible();
  await expect(page.getByText("The local compute service is unavailable.")).toBeVisible();
  await expect(page.locator(".equilibrium-plot")).toHaveCount(0);
});

test("an expired session fails closed and returns to login", async ({ page }) => {
  await installMockService(page, { previewUnauthorized: true });
  await page.goto("/explorer");
  await expect(page).toHaveURL(/\/en\/login\?next=(%2Fen%2Fexplorer|\/en\/explorer)/);
  await expect(page.getByRole("heading", { name: "Sign in to Equilibrium Explorer" })).toBeVisible();
  await expect(page.locator(".equilibrium-plot")).toHaveCount(0);
});

test("without JavaScript the page states that no calculation ran", async ({ browser }) => {
  const context = await browser.newContext({
    baseURL: "http://127.0.0.1:4184",
    javaScriptEnabled: false,
  });
  const page = await context.newPage();
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "JavaScript is required for Equilibrium Explorer" })).toBeVisible();
  await expect(page.locator("main.boot-status")).toContainText("No calculation has run.");
  await expect(page.locator("main")).toHaveCount(1);
  await context.close();
});

test("result identity copy failure is explicit", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: { writeText: () => Promise.reject(new Error("clipboard denied")) },
    });
  });
  await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.getByRole("button", { name: "Copy Preview request SHA-256" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Copy failed" })).toBeVisible();
});

for (const [name, viewport] of Object.entries({ desktop: { width: 1440, height: 1024 }, tablet: { width: 1024, height: 1366 }, mobile: { width: 390, height: 844 }, reflow: { width: 720, height: 900 } })) {
  test(`preview has no document overflow and keeps truth visible at ${name}`, async ({ page }) => {
    await page.setViewportSize(viewport);
    await installMockService(page);
    await page.goto("/explorer");
    await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
    const width = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth }));
    expect(width.scroll).toBeLessThanOrEqual(width.client);
    await expect(page.locator(".plot-summary")).toBeVisible();
    await expect(page.getByText(/COCOS 3/).last()).toBeVisible();
  });
}

test("public and Explorer representative states have no serious axe violations", async ({ browser }) => {
  const context = await browser.newContext({ baseURL: "http://127.0.0.1:4184", bypassCSP: true, viewport: { width: 1440, height: 1024 } });
  const page = await context.newPage();
  await installMockService(page);
  for (const path of ["/", "/model", "/explorer"]) {
    await page.goto(path);
    if (path === "/explorer") await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
    await page.addScriptTag({ path: axePath });
    const violations = await page.evaluate(async () => {
      const result = await (window as any).axe.run(document, { resultTypes: ["violations"] });
      return result.violations.filter((item: any) => ["serious", "critical"].includes(item.impact)).map((item: any) => ({ id: item.id, impact: item.impact, targets: item.nodes.map((node: any) => node.target) }));
    });
    expect(violations).toEqual([]);
  }
  await context.close();
});

test("keyboard focus and touch targets remain usable on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.locator(".skip-link")).toBeFocused();
  const undersized = await page.locator("button, select").evaluateAll((elements) => elements.filter((element) => !(element as HTMLButtonElement).disabled).map((element) => ({ label: element.getAttribute("aria-label") ?? element.textContent, box: element.getBoundingClientRect() })).filter(({ box }) => box.width > 0 && box.height > 0 && (box.width < 44 || box.height < 44)));
  expect(undersized).toEqual([]);
});

test("deterministic visual snapshots", async ({ page }) => {
  await installMockService(page);
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  await expect(page).toHaveScreenshot("home-desktop.png", { animations: "disabled", maxDiffPixelRatio: 0 });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await expect(page).toHaveScreenshot("explorer-preview-desktop.png", { animations: "disabled", maxDiffPixelRatio: 0 });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  await expect(page).toHaveScreenshot("explorer-preview-mobile.png", { animations: "disabled", maxDiffPixelRatio: 0 });
});

for (const [name, viewport] of Object.entries({ desktop: { width: 1440, height: 1024 }, tablet: { width: 1024, height: 1366 }, mobile: { width: 390, height: 844 }, reflow: { width: 720, height: 900 } })) {
  test(`production truth-state visual matrix at ${name}`, async ({ page }) => {
    test.setTimeout(45_000);
    await page.setViewportSize(viewport);
    await installMockService(page, { previewDelay: (index) => index >= 2 ? 5000 : 0 });

    const expectNoOverflow = async (target = page) => {
      const width = await target.evaluate(() => ({
        scroll: document.documentElement.scrollWidth,
        client: document.documentElement.clientWidth,
      }));
      expect(width.scroll).toBeLessThanOrEqual(width.client);
    };
    const capture = async (stateName: string, target = page) => {
      await target.evaluate(async () => {
        const root = document.documentElement;
        (document.activeElement as HTMLElement | null)?.blur();
        root.style.setProperty("scroll-behavior", "auto", "important");
        root.style.setProperty("overflow-anchor", "none");
        for (let frame = 0; frame < 3; frame += 1) {
          window.scrollTo({ top: 0, left: 0, behavior: "auto" });
          root.scrollTop = 0;
          document.body.scrollTop = 0;
          await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));
        }
      });
      expect(await target.evaluate(() => window.scrollY)).toBe(0);
      await target.evaluate(async () => {
        await Promise.all([
          document.fonts.load('400 16px "Instrument Sans Variable"', "OpenFusionLab equilibrium"),
          document.fonts.load('700 16px "Instrument Sans Variable"', "Exact result stale"),
          document.fonts.load('400 16px "JetBrains Mono Variable"', "0123456789abcdef"),
        ]);
        await document.fonts.ready;
        if (
          !document.fonts.check('400 16px "Instrument Sans Variable"') ||
          !document.fonts.check('700 16px "Instrument Sans Variable"') ||
          !document.fonts.check('400 16px "JetBrains Mono Variable"')
        ) {
          throw new Error("deterministic screenshot fonts did not load");
        }
      });
      await expectNoOverflow(target);
      await expect(target).toHaveScreenshot(`matrix-${stateName}-${name}.png`, {
        animations: "disabled",
        maxDiffPixelRatio: 0,
      });
    };

    await page.goto("/");
    await expect(page.getByRole("heading", { name: /Shape the field/ })).toBeVisible();
    await capture("home");

    await page.goto("/explorer");
    await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
    await capture("preview");

    await page.getByRole("button", { name: "Request exact solve" }).click();
    await expect(page.getByRole("heading", { name: "Converged inside the accepted current domain" })).toBeVisible({ timeout: 10_000 });
    await capture("exact");

    await page.getByLabel("Total Î").nth(1).fill(currentAt(1, 0.005));
    await expect(page.getByRole("heading", { name: "Prior exact result is stale" })).toBeVisible();
    await capture("stale");

    const failurePage = await page.context().newPage();
    await failurePage.setViewportSize(viewport);
    await installMockService(failurePage, { exactOutcome: "failed" });
    await failurePage.goto("/explorer");
    await expect(failurePage.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
    await failurePage.getByRole("button", { name: "Request exact solve" }).click();
    await expect(failurePage.getByRole("heading", { name: "No new equilibrium was produced" })).toBeVisible({ timeout: 10_000 });
    await expect(failurePage.getByText("nonlinear_nonconvergence", { exact: true })).toBeVisible();
    await capture("failure", failurePage);
    await failurePage.close();
  });
}

test("reduced-motion preference suppresses production transitions", async ({ browser }) => {
  const context = await browser.newContext({
    baseURL: "http://127.0.0.1:4184",
    reducedMotion: "reduce",
    viewport: { width: 1024, height: 768 },
  });
  const page = await context.newPage();
  await installMockService(page);
  await page.goto("/explorer");
  await expect(page.getByRole("heading", { name: "Not an equilibrium" })).toBeVisible();
  const result = await page.evaluate(() => {
    const toMilliseconds = (duration: string): number => {
      if (duration.endsWith("ms")) return Number.parseFloat(duration);
      if (duration.endsWith("s")) return Number.parseFloat(duration) * 1000;
      return Number.parseFloat(duration);
    };
    const durations = [...document.querySelectorAll("*")].flatMap((element) => {
      const style = getComputedStyle(element);
      return [...style.animationDuration.split(","), ...style.transitionDuration.split(",")]
        .map((item) => toMilliseconds(item.trim()));
    });
    return {
      reduced: matchMedia("(prefers-reduced-motion: reduce)").matches,
      maximumDurationMs: Math.max(...durations),
    };
  });
  expect(result.reduced).toBe(true);
  expect(result.maximumDurationMs).toBeLessThanOrEqual(0.01);
  await context.close();
});
