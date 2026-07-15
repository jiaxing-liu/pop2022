import { createRequire } from "node:module";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { test, expect } from "@playwright/test";

const require = createRequire(import.meta.url);
const axePath = require.resolve("axe-core/axe.min.js");
const designRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = resolve(designRoot, "..");

async function open(page, query) {
  await page.goto(`/design/prototype/index.html?${query}`, {waitUntil: "networkidle"});
  await page.waitForFunction(() => document.documentElement.dataset.ready === "true");
}

function hexToRgb(hex) {
  const value = hex.replace("#", "");
  return [0, 2, 4].map((offset) => Number.parseInt(value.slice(offset, offset + 2), 16) / 255);
}

function luminance(hex) {
  return hexToRgb(hex)
    .map((component) => component <= 0.04045 ? component / 12.92 : ((component + 0.055) / 1.055) ** 2.4)
    .reduce((sum, component, index) => sum + component * [0.2126, 0.7152, 0.0722][index], 0);
}

function contrast(foreground, background) {
  const values = [luminance(foreground), luminance(background)].sort((a, b) => b - a);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

test("semantic tokens are complete, synchronized, referenced, and AA", async () => {
  const tokens = JSON.parse(await readFile(resolve(designRoot, "tokens.json"), "utf8"));
  const generated = await readFile(resolve(designRoot, "prototype/tokens.css"), "utf8");
  const styles = await readFile(resolve(designRoot, "prototype/styles.css"), "utf8");
  const declarations = new Set([...generated.matchAll(/(--ofl-[a-z0-9-]+):/g)].map((match) => match[1]));
  const references = new Set([...styles.matchAll(/var\((--ofl-[a-z0-9-]+)\)/g)].map((match) => match[1]));
  expect(declarations.size).toBeGreaterThanOrEqual(80);
  expect([...references].filter((name) => !declarations.has(name))).toEqual([]);

  const pairs = [
    ["ink", "canvas"], ["ink", "surface"], ["inkMuted", "surface"],
    ["brandStrong", "canvas"], ["brand", "surfaceRaised"],
    ["surfaceRaised", "brand"], ["surfaceRaised", "brandStrong"],
    ["success", "successSoft"], ["warning", "warningSoft"],
    ["danger", "dangerSoft"], ["info", "infoSoft"],
    ["plotText", "plotCanvas"], ["lcfs", "plotCanvas"],
  ];
  for (const [foreground, background] of pairs) {
    const ratio = contrast(tokens.color[foreground].value, tokens.color[background].value);
    expect(ratio, `${foreground} on ${background}: ${ratio}`).toBeGreaterThanOrEqual(4.5);
  }
});

test("display fixture is anchored to accepted Kernel contracts", async () => {
  const fixture = JSON.parse(await readFile(resolve(designRoot, "fixtures/explorer-states.json"), "utf8"));
  const exact = JSON.parse(await readFile(resolve(repoRoot, fixture.source.exact), "utf8"));
  expect(fixture.identity.result_id).toBe(exact.data.state_id);
  expect(fixture.identity.model).toBe(exact.model);
  expect(fixture.identity.kernel_version).toBe(exact.kernel_version);
  expect(fixture.conventions.cocos).toBe(exact.conventions.cocos);
  expect(fixture.grid.shape_ZR).toEqual(exact.data.grid.shape);
  expect(Number(fixture.geometry.axis.R_hat)).toBe(exact.data.critical_points.magnetic_axis.R_hat);
  expect(Number(fixture.geometry.axis.Z_hat)).toBe(exact.data.critical_points.magnetic_axis.Z_hat);
  expect(fixture.coils.map((coil) => Number(coil.current_hat))).toEqual(exact.data.currents_hat);
  expect(Number(fixture.diagnostics.residual)).toBe(exact.data.diagnostics.green_boundary_relative_residual);
  expect(fixture.conventions.two_pi).toContain("No extra");
});

test("screenshot evidence has exact dimensions, hashes, and required state coverage", async () => {
  const manifest = JSON.parse(await readFile(resolve(designRoot, "evidence/screenshot-manifest.json"), "utf8"));
  expect(manifest.browser).toBe("chromium-1228 / Chrome 149.0.7827.55");
  expect(manifest.captures).toHaveLength(16);
  expect(new Set(manifest.captures.map((item) => item.name)).size).toBe(16);
  for (const capture of manifest.captures) {
    const bytes = await readFile(resolve(designRoot, "evidence/screenshots", `${capture.name}.png`));
    expect(bytes.subarray(1, 4).toString("ascii"), capture.name).toBe("PNG");
    expect(bytes.readUInt32BE(16), capture.name).toBe(capture.width);
    expect(bytes.readUInt32BE(20), capture.name).toBe(capture.height);
    expect(bytes.length, capture.name).toBe(capture.bytes);
    expect(createHash("sha256").update(bytes).digest("hex"), capture.name).toBe(capture.sha256);
  }
  const names = manifest.captures.map((item) => item.name).join(" ");
  for (const required of ["preview", "success", "warning", "nonconverged", "topology", "offline", "stale", "version", "integrity"]) {
    expect(names).toContain(required);
  }
});

for (const [name, viewport] of Object.entries({
  desktop: {width: 1440, height: 1024},
  tablet: {width: 1024, height: 1366},
  mobile: {width: 390, height: 844},
  reflow: {width: 720, height: 900},
})) {
  test(`home and Explorer have no document overflow at ${name}`, async ({page}) => {
    await page.setViewportSize(viewport);
    for (const query of ["page=home", "page=explorer&state=preview", "page=explorer&state=success", "page=explorer&state=topology"]) {
      await open(page, query);
      const dimensions = await page.evaluate(() => ({
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
      }));
      expect(dimensions.scrollWidth, query).toBeLessThanOrEqual(dimensions.clientWidth);
    }
  });
}

test("all truth states preserve semantics and export eligibility", async ({page}) => {
  const fixture = JSON.parse(await readFile(resolve(designRoot, "fixtures/explorer-states.json"), "utf8"));
  for (const [stateName, state] of Object.entries(fixture.states)) {
    await open(page, `page=explorer&state=${stateName}`);
    await expect(page.locator("#status-eyebrow")).toHaveText(state.eyebrow);
    await expect(page.locator("#status-title")).toHaveText(state.title);
    const disabled = await page.locator("[data-export]").evaluateAll((buttons) => buttons.map((button) => button.disabled));
    expect(disabled, stateName).toEqual([!state.export, !state.export, !state.export]);
    if (state.stale) await expect(page.locator("#stale-badge")).toBeVisible();
    if (!state.export) await expect(page.locator("#export-note")).toContainText("Exact equilibrium required");
  }
});

test("preview and exact result can never be confused", async ({page}) => {
  await open(page, "page=explorer&state=preview");
  await expect(page.locator("#status-eyebrow")).toHaveText("Frozen-source preview");
  await expect(page.locator("#status-title")).toHaveText("Not an equilibrium");
  await expect(page.locator("#plot-model-badge")).toHaveText("Frozen-source preview");
  await expect(page.locator("[data-export]").first()).toBeDisabled();

  await open(page, "page=explorer&state=success");
  await expect(page.locator("#status-eyebrow")).toHaveText("Exact equilibrium qualified");
  await expect(page.locator("#plot-model-badge")).toHaveText("Exact equilibrium");
  await expect(page.locator("[data-export]").first()).toBeEnabled();
  await expect(page.locator("#result-id")).toHaveAttribute("aria-label", /e3eb11a4ca79d798/);
});

test("scientific failure visibly marks prior geometry and preserves full current values", async ({page}) => {
  await open(page, "page=explorer&state=nonconverged");
  await expect(page.locator("#plot-failure-overlay")).toBeVisible();
  await expect(page.locator("#plot-failure-title")).toHaveText("Nonlinear continuation did not converge");
  const clipped = await page.locator(".value-wrap input").evaluateAll((inputs) => inputs.map((input) => ({
    value: input.value,
    clipped: input.scrollWidth > input.clientWidth,
  })));
  expect(clipped.filter((item) => item.clipped)).toEqual([]);
});

test("artifact integrity failure never masquerades as a preview or exportable result", async ({page}) => {
  await open(page, "page=explorer&state=integrity");
  await expect(page.locator("#plot-model-badge")).toHaveText("Unverified prior geometry");
  await expect(page.locator("#plot-failure-overlay")).toBeVisible();
  await expect(page.locator("[data-export]").first()).toBeDisabled();
});

test("mobile keeps critical truth, units, result identity, and export eligibility visible", async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await open(page, "page=explorer&state=stale");
  for (const selector of ["#truth-banner", "#plot-model-badge", ".rail-note", "#result-id", "#export-note"]) {
    await expect(page.locator(selector)).toBeVisible();
  }
  await expect(page.locator(".rail-note")).toContainText("Signed normalized current");
  await expect(page.locator("#metric-grid")).toHaveText("131 × 129 (Z,R)");
  await expect(page.locator("[data-export]").first()).toBeDisabled();
});

test("interactive controls meet target size and keyboard focus order", async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await open(page, "page=explorer&state=running");
  const smallTargets = await page.locator("button, select").evaluateAll((elements) => elements
    .filter((element) => !element.hidden)
    .map((element) => ({name: element.getAttribute("aria-label") || element.textContent.trim(), rect: element.getBoundingClientRect()}))
    .filter(({rect}) => rect.width < 44 || rect.height < 44)
    .map(({name, rect}) => ({name, width: rect.width, height: rect.height})));
  expect(smallTargets).toEqual([]);

  await page.keyboard.press("Tab");
  await expect(page.locator(".skip-link")).toBeFocused();
  await expect(page.locator(".skip-link")).toBeVisible();
  await page.keyboard.press("Enter");
  await expect(page.locator("#main-content")).toBeFocused();
});

test("home and representative Explorer states have no serious axe violations", async ({page}) => {
  for (const query of ["page=home", "page=explorer&state=preview", "page=explorer&state=success", "page=explorer&state=nonconverged", "page=explorer&state=offline", "page=explorer&state=validation"]) {
    await open(page, query);
    await page.addScriptTag({path: axePath});
    const result = await page.evaluate(async () => window.axe.run(document, {
      resultTypes: ["violations"],
      rules: {"color-contrast": {enabled: true}},
    }));
    const blocking = result.violations.filter((item) => ["serious", "critical"].includes(item.impact));
    expect(blocking.map(({id, impact, nodes}) => ({
      id,
      impact,
      nodes: nodes.map((node) => ({target: node.target, summary: node.failureSummary})),
    })), query).toEqual([]);
  }
});

test("prototype makes no external request and honors reduced motion", async ({page}) => {
  const external = [];
  page.on("request", (request) => {
    const url = new URL(request.url());
    if (url.hostname !== "127.0.0.1") external.push(request.url());
  });
  await page.emulateMedia({reducedMotion: "reduce"});
  await open(page, "page=explorer&state=running");
  expect(external).toEqual([]);
  expect(await page.evaluate(() => matchMedia("(prefers-reduced-motion: reduce)").matches)).toBe(true);
  const duration = await page.locator(".button-primary").first().evaluate((element) => getComputedStyle(element).transitionDuration);
  expect(Math.max(...duration.split(",").map((value) => Number.parseFloat(value)))).toBeLessThanOrEqual(0.00001);
});
