import { createHash } from "node:crypto";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { gzipSync } from "node:zlib";

const root = resolve(import.meta.dirname, "..");
const dist = resolve(root, "dist");
const budgets = JSON.parse(await readFile(resolve(root, "qualification/budgets.json"), "utf8"));
const html = await readFile(resolve(dist, "index.html"), "utf8");
const manifest = JSON.parse(await readFile(resolve(dist, ".vite/manifest.json"), "utf8"));

const eagerPaths = [...html.matchAll(/<script\b[^>]*\bsrc="([^"]+\.js)"/g)]
  .map((match) => match[1].replace(/^\//, ""));
if (eagerPaths.length === 0) throw new Error("performance gate found no eager JavaScript entry");

async function measured(path) {
  const bytes = await readFile(resolve(dist, path));
  return {
    path,
    raw_bytes: bytes.length,
    gzip_bytes: gzipSync(bytes, { level: 9 }).length,
    sha256: createHash("sha256").update(bytes).digest("hex"),
  };
}

const eager = await Promise.all(eagerPaths.map(measured));
const chunks = [];
for (const item of Object.values(manifest)) {
  if (typeof item?.file === "string" && item.file.endsWith(".js") && !chunks.some((value) => value.path === item.file)) {
    chunks.push(await measured(item.file));
  }
}
chunks.sort((a, b) => a.path.localeCompare(b.path));

const eagerRaw = eager.reduce((sum, item) => sum + item.raw_bytes, 0);
const eagerGzip = eager.reduce((sum, item) => sum + item.gzip_bytes, 0);
const failures = [];
function ceiling(label, actual, limit) {
  if (actual > limit) failures.push(`${label}: ${actual} > ${limit}`);
}
ceiling("eager raw bytes", eagerRaw, budgets.build.eager_javascript_raw_bytes);
ceiling("eager gzip bytes", eagerGzip, budgets.build.eager_javascript_gzip_bytes);
ceiling("public Home raw bytes", eagerRaw, budgets.build.public_home_javascript_raw_bytes);
ceiling("public Home gzip bytes", eagerGzip, budgets.build.public_home_javascript_gzip_bytes);
for (const chunk of chunks.filter((item) => !eagerPaths.includes(item.path))) {
  ceiling(`${chunk.path} raw bytes`, chunk.raw_bytes, budgets.build.single_lazy_chunk_raw_bytes);
  ceiling(`${chunk.path} gzip bytes`, chunk.gzip_bytes, budgets.build.single_lazy_chunk_gzip_bytes);
}

const report = {
  format_version: "1.0.0",
  success: failures.length === 0,
  budgets: budgets.build,
  eager: { paths: eagerPaths, raw_bytes: eagerRaw, gzip_bytes: eagerGzip },
  chunks,
  failures,
};
const output = resolve(root, "../output/browser_qualification/build-performance.json");
await mkdir(dirname(output), { recursive: true });
await writeFile(output, `${JSON.stringify(report, null, 2)}\n`, "utf8");
if (failures.length > 0) {
  for (const failure of failures) process.stderr.write(`performance budget: ${failure}\n`);
  process.exitCode = 1;
} else {
  process.stdout.write(`performance budgets passed: ${eagerRaw} raw / ${eagerGzip} gzip eager bytes\n`);
}
