import { spawnSync } from "node:child_process";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const catalogDirectory = resolve(root, "src/i18n/messages");
const locales = ["en", "zh-Hans"];
const catalogs = new Map();

for (const locale of locales) {
  const path = resolve(catalogDirectory, `${locale}.json`);
  const catalog = JSON.parse(await readFile(path, "utf8"));
  if (catalog === null || Array.isArray(catalog) || typeof catalog !== "object") {
    throw new Error(`${locale} catalog must be a JSON object`);
  }
  for (const [id, message] of Object.entries(catalog)) {
    if (typeof message !== "string" || message.trim() === "") {
      throw new Error(`${locale} message ${id} is empty or non-string`);
    }
  }
  catalogs.set(locale, catalog);
}

const referenceKeys = Object.keys(catalogs.get("en")).sort();
for (const locale of locales.slice(1)) {
  const keys = Object.keys(catalogs.get(locale)).sort();
  const missing = referenceKeys.filter((key) => !keys.includes(key));
  const extra = keys.filter((key) => !referenceKeys.includes(key));
  if (missing.length || extra.length) {
    throw new Error(`${locale} catalog key mismatch; missing=${missing.join(",")}; extra=${extra.join(",")}`);
  }
}

const scratch = await mkdtemp(join(tmpdir(), "openfusionlab-i18n-"));
try {
  for (const locale of locales) {
    const result = spawnSync(
      resolve(root, "node_modules/.bin/formatjs"),
      [
        "compile",
        resolve(catalogDirectory, `${locale}.json`),
        "--ast",
        "--out-file",
        resolve(scratch, `${locale}.json`),
      ],
      { cwd: root, encoding: "utf8" },
    );
    if (result.status !== 0) {
      throw new Error(`FormatJS rejected ${locale}: ${result.stderr || result.stdout}`);
    }
  }
} finally {
  await rm(scratch, { recursive: true, force: true });
}

process.stdout.write(`i18n catalogs passed: ${referenceKeys.length} messages in ${locales.join(", ")}\n`);
