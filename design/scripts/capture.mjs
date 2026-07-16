import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawn } from "node:child_process";

const here = dirname(fileURLToPath(import.meta.url));
const designRoot = resolve(here, "..");
const repoRoot = resolve(designRoot, "..");
const outputRoot = resolve(designRoot, "evidence", "screenshots");
const origin = "http://127.0.0.1:4173";
process.env.PLAYWRIGHT_BROWSERS_PATH = resolve(designRoot, ".browsers");
const { chromium } = await import("@playwright/test");

const captures = [
  ["home-desktop", "page=home", 1440, 1024],
  ["home-tablet", "page=home", 1024, 1366],
  ["home-mobile", "page=home", 390, 844],
  ["home-reflow-200", "page=home", 720, 900],
  ["explorer-preview-desktop", "page=explorer&state=preview", 1440, 1024],
  ["explorer-preview-tablet", "page=explorer&state=preview", 1024, 1366],
  ["explorer-preview-mobile", "page=explorer&state=preview", 390, 844],
  ["explorer-preview-reflow-200", "page=explorer&state=preview", 720, 900],
  ["explorer-success-desktop", "page=explorer&state=success", 1440, 1024],
  ["explorer-warning-desktop", "page=explorer&state=warning", 1440, 1024],
  ["explorer-nonconverged-desktop", "page=explorer&state=nonconverged", 1440, 1024],
  ["explorer-topology-desktop", "page=explorer&state=topology", 1440, 1024],
  ["explorer-offline-mobile", "page=explorer&state=offline", 390, 844],
  ["explorer-stale-mobile", "page=explorer&state=stale", 390, 844],
  ["explorer-version-tablet", "page=explorer&state=version", 1024, 1366],
  ["explorer-integrity-desktop", "page=explorer&state=integrity", 1440, 1024],
  ["explorer-load-error-desktop", "page=explorer&state=success", 1440, 1024, "load-error"],
  ["explorer-noscript-mobile", "page=explorer&state=success", 390, 844, "noscript"],
];

const server = spawn("python3", ["-m", "http.server", "4173", "--bind", "127.0.0.1", "--directory", repoRoot], {
  stdio: "ignore",
});

async function waitForServer() {
  for (let attempt = 0; attempt < 60; attempt += 1) {
    try {
      const response = await fetch(`${origin}/design/prototype/index.html`);
      if (response.ok) return;
    } catch {}
    await new Promise((resolvePromise) => setTimeout(resolvePromise, 100));
  }
  throw new Error("prototype server did not become ready");
}

try {
  await waitForServer();
  await mkdir(outputRoot, {recursive: true});
  const browser = await chromium.launch({headless: true});
  const manifest = {schema_version: "1.0.0", browser: "chromium-1228 / Chrome 149.0.7827.55", captures: []};

  for (const [name, query, width, height, mode = "ready"] of captures) {
    const context = await browser.newContext({
      viewport: {width, height},
      deviceScaleFactor: 1,
      colorScheme: "light",
      locale: "en-US",
      timezoneId: "Asia/Shanghai",
      reducedMotion: "reduce",
      javaScriptEnabled: mode !== "noscript",
    });
    const page = await context.newPage();
    if (mode === "load-error") {
      await page.route("**/design/fixtures/plot-geometry.json", (route) => route.abort());
    }
    await page.goto(`${origin}/design/prototype/index.html?${query}`, {waitUntil: "networkidle"});
    if (mode === "ready") await page.waitForFunction(() => document.documentElement.dataset.ready === "true");
    if (mode === "load-error") await page.waitForFunction(() => document.documentElement.dataset.ready === "error");
    if (mode !== "noscript") {
      await page.evaluate(async () => {
        await document.fonts.ready;
        window.scrollTo(0, 0);
        await new Promise((resolvePromise) => requestAnimationFrame(() => requestAnimationFrame(resolvePromise)));
      });
    }
    const path = resolve(outputRoot, `${name}.png`);
    await page.screenshot({path, fullPage: false, animations: "disabled"});
    const bytes = await readFile(path);
    manifest.captures.push({
      name,
      query,
      width,
      height,
      mode,
      bytes: bytes.length,
      sha256: createHash("sha256").update(bytes).digest("hex"),
    });
    await context.close();
  }
  await browser.close();
  await writeFile(resolve(designRoot, "evidence", "screenshot-manifest.json"), `${JSON.stringify(manifest, null, 2)}\n`, "utf8");
  console.log(`captured ${manifest.captures.length} deterministic screenshots`);
} finally {
  server.kill("SIGTERM");
}
