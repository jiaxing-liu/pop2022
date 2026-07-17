import { readFile, readdir } from "node:fs/promises";
import { resolve } from "node:path";

const html = await readFile(resolve("dist/index.html"), "utf8");
const packageDocument = JSON.parse(await readFile(resolve("package.json"), "utf8"));
const failures = [];
if (html.includes("__OFL_API_ORIGIN__")) failures.push("unresolved API-origin placeholder");
if (html.includes("unsafe-eval") || html.includes("unsafe-inline")) failures.push("unsafe CSP directive");
if (!html.includes("Content-Security-Policy")) failures.push("missing CSP");
const match = html.match(/connect-src 'self' ([^;]+);/);
if (!match || !match[1]?.startsWith("https://")) failures.push("production connect-src is not one HTTPS API origin");
if (html.includes("http://127.0.0.1") || html.includes("http://localhost")) failures.push("production bundle permits a local HTTP origin");
const assetEntries = await readdir(resolve("dist/assets"), { withFileTypes: true });
const expectedNamespace = `v${packageDocument.version}`;
if (assetEntries.length !== 1 || assetEntries[0]?.name !== expectedNamespace || !assetEntries[0]?.isDirectory()) {
  failures.push(`deployable assets must live only below assets/${expectedNamespace}/`);
}
if (failures.length) {
  for (const failure of failures) process.stderr.write(`build policy: ${failure}\n`);
  process.exitCode = 1;
}
