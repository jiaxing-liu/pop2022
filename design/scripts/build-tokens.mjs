import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const designRoot = resolve(here, "..");
const sourcePath = resolve(designRoot, "tokens.json");
const outputPath = resolve(designRoot, "prototype", "tokens.css");
const checkOnly = process.argv.includes("--check");

const source = await readFile(sourcePath, "utf8");
const tokens = JSON.parse(source);
const requiredGroups = [
  "color", "font", "space", "size", "radius", "border", "shadow", "motion", "z",
];

for (const group of requiredGroups) {
  if (!tokens[group] || typeof tokens[group] !== "object") {
    throw new Error(`missing token group: ${group}`);
  }
}

const declarations = [];
const names = new Set();

function kebab(value) {
  return value
    .replace(/([a-z0-9])([A-Z])/g, "$1-$2")
    .replace(/[^a-zA-Z0-9]+/g, "-")
    .toLowerCase();
}

function visit(node, path) {
  for (const [key, value] of Object.entries(node)) {
    const nextPath = [...path, key];
    if (value && typeof value === "object" && "value" in value) {
      if (typeof value.type !== "string" || typeof value.value !== "string") {
        throw new Error(`invalid token leaf: ${nextPath.join(".")}`);
      }
      const name = `--ofl-${nextPath.map(kebab).join("-")}`;
      if (names.has(name)) throw new Error(`duplicate CSS token: ${name}`);
      names.add(name);
      declarations.push(`  ${name}: ${value.value};`);
    } else if (value && typeof value === "object") {
      visit(value, nextPath);
    } else {
      throw new Error(`invalid token node: ${nextPath.join(".")}`);
    }
  }
}

for (const group of requiredGroups) visit(tokens[group], [group]);
if (declarations.length < 70) {
  throw new Error(`token set is unexpectedly small: ${declarations.length}`);
}

const digest = createHash("sha256").update(source).digest("hex");
const output = [
  "/* Generated from design/tokens.json. Do not edit by hand. */",
  `/* source-sha256: ${digest} */`,
  ":root {",
  ...declarations,
  "}",
  "",
].join("\n");

if (checkOnly) {
  const current = await readFile(outputPath, "utf8");
  if (current !== output) {
    throw new Error("prototype/tokens.css is not synchronized with tokens.json");
  }
  console.log(`tokens: PASS (${declarations.length} tokens, ${digest})`);
} else {
  await writeFile(outputPath, output, "utf8");
  console.log(`wrote ${outputPath} (${declarations.length} tokens)`);
}
