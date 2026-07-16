import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import standaloneCode from "ajv/dist/standalone/index.js";

const webRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const repository = resolve(webRoot, "..");
const check = process.argv.includes("--check");

const copies = [
  [
    "reference/contracts/kernel/v1/kernel-contracts.ts",
    "src/generated/kernel-contracts.ts",
  ],
  [
    "reference/contracts/kernel/v1/kernel-response.schema.json",
    "src/generated/kernel-response.schema.json",
  ],
];

const hashes = {};
let drift = false;
for (const [sourceRelative, targetRelative] of copies) {
  const source = await readFile(resolve(repository, sourceRelative));
  hashes[targetRelative] = createHash("sha256").update(source).digest("hex");
  const target = resolve(webRoot, targetRelative);
  if (check) {
    let current = null;
    try {
      current = await readFile(target);
    } catch {
      // Report all missing/drifted outputs together below.
    }
    if (current === null || !current.equals(source)) {
      drift = true;
      process.stderr.write(`contract drift: ${targetRelative}\n`);
    }
  } else {
    await mkdir(dirname(target), { recursive: true });
    await writeFile(target, source);
  }
}

// Freeze the complete accepted interactive capability into the browser build.
// The service recomputes its content-addressed certificate; the thin client
// independently rejects any capability whose scientific domain differs from
// this accepted repository record.
const domainSourceRelative =
  "reference/expected_outputs/supported_current_domain.json";
const domain = JSON.parse(
  await readFile(resolve(repository, domainSourceRelative), "utf8"),
);
const acceptedCapability = `${JSON.stringify(
  {
    contract_version: "1.0.0",
    case_id: domain.case_id,
    domain_certificate_id: domain.certificate_id,
    exact_anchor_id: domain.exact_anchor_id,
    group_ids: domain.group_ids,
    baseline_currents_hat: domain.baseline_currents_hat,
    per_group_scale_hat: domain.per_group_scale_hat,
    normalized_radius: domain.normalized_radius,
    definition: domain.definition,
    clipping_allowed: domain.clipping_allowed,
    exact_geqdsk_qualified: domain.exact_geqdsk_qualified,
  },
  null,
  2,
)}\n`;
const acceptedCapabilityModule = `const acceptedInteractiveCapability = ${acceptedCapability.trim()} as const;\nexport default acceptedInteractiveCapability;\n`;
const acceptedCapabilityRelative = "src/generated/product-capability.json";
const acceptedCapabilityPath = resolve(webRoot, acceptedCapabilityRelative);
hashes[acceptedCapabilityRelative] = createHash("sha256")
  .update(acceptedCapability)
  .digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(acceptedCapabilityPath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== acceptedCapability) {
    drift = true;
    process.stderr.write(`contract drift: ${acceptedCapabilityRelative}\n`);
  }
} else {
  await mkdir(dirname(acceptedCapabilityPath), { recursive: true });
  await writeFile(acceptedCapabilityPath, acceptedCapability, "utf8");
}
const acceptedCapabilityModuleRelative = "src/generated/product-capability.ts";
const acceptedCapabilityModulePath = resolve(webRoot, acceptedCapabilityModuleRelative);
hashes[acceptedCapabilityModuleRelative] = createHash("sha256")
  .update(acceptedCapabilityModule)
  .digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(acceptedCapabilityModulePath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== acceptedCapabilityModule) {
    drift = true;
    process.stderr.write(`contract drift: ${acceptedCapabilityModuleRelative}\n`);
  }
} else {
  await mkdir(dirname(acceptedCapabilityModulePath), { recursive: true });
  await writeFile(acceptedCapabilityModulePath, acceptedCapabilityModule, "utf8");
}

const schemaBytes = await readFile(
  resolve(repository, "reference/contracts/kernel/v1/kernel-response.schema.json"),
);
const ajv = new Ajv2020({
  allErrors: true,
  strict: false,
  code: { source: true, esm: true },
});
const validator = ajv.compile(JSON.parse(schemaBytes.toString("utf8")));
const standalone = `${standaloneCode(ajv, validator)}\n`;
const standaloneRelative = "src/generated/validate-kernel-response.js";
const standalonePath = resolve(webRoot, standaloneRelative);
hashes[standaloneRelative] = createHash("sha256").update(standalone).digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(standalonePath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== standalone) {
    drift = true;
    process.stderr.write(`contract drift: ${standaloneRelative}\n`);
  }
} else {
  await mkdir(dirname(standalonePath), { recursive: true });
  await writeFile(standalonePath, standalone, "utf8");
}

const declaration = `export interface ValidationIssue { instancePath: string; schemaPath: string; keyword: string; params: Record<string, unknown>; message?: string; }\ndeclare const validate: ((data: unknown) => boolean) & { errors?: ValidationIssue[] | null };\nexport default validate;\n`;
const declarationRelative = "src/generated/validate-kernel-response.d.ts";
const declarationPath = resolve(webRoot, declarationRelative);
hashes[declarationRelative] = createHash("sha256").update(declaration).digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(declarationPath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== declaration) {
    drift = true;
    process.stderr.write(`contract drift: ${declarationRelative}\n`);
  }
} else {
  await mkdir(dirname(declarationPath), { recursive: true });
  await writeFile(declarationPath, declaration, "utf8");
}

const manifest = `${JSON.stringify(
  {
    schema_version: "1.0.0",
    source: "Python-owned Kernel v1 contracts plus accepted current-domain capability; Ajv standalone build validator",
    generated_files: hashes,
  },
  null,
  2,
)}\n`;
const manifestPath = resolve(webRoot, "src/generated/manifest.json");
if (check) {
  let current = "";
  try {
    current = await readFile(manifestPath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== manifest) {
    drift = true;
    process.stderr.write("contract drift: src/generated/manifest.json\n");
  }
} else {
  await mkdir(dirname(manifestPath), { recursive: true });
  await writeFile(manifestPath, manifest, "utf8");
}

if (drift) {
  process.exitCode = 1;
}
