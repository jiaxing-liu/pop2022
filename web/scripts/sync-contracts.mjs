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

// Freeze the complete accepted physical GEQDSK preset.  Runtime code must send
// this mapping verbatim; it is never allowed to fill physical scale or sign
// fields from browser defaults.
const geqdskRequestSource = JSON.parse(
  await readFile(
    resolve(repository, "reference/inputs/kernel_v1/exact-geqdsk-zero.request.json"),
    "utf8",
  ),
);
if (
  geqdskRequestSource.operation !== "exact_geqdsk" ||
  typeof geqdskRequestSource.payload?.physical_config !== "object"
) {
  throw new Error("accepted exact-GEQDSK source request is invalid");
}
const stableJson = (value) => {
  if (Array.isArray(value)) return `[${value.map(stableJson).join(",")}]`;
  if (value !== null && typeof value === "object") {
    return `{${Object.keys(value).sort().map((key) => `${JSON.stringify(key)}:${stableJson(value[key])}`).join(",")}}`;
  }
  return JSON.stringify(value);
};
const physicalConfig = geqdskRequestSource.payload.physical_config;
const physicalConfigSha256 = createHash("sha256")
  .update(stableJson(physicalConfig))
  .digest("hex");
const acceptedGeqdskPreset = `${JSON.stringify(
  {
    format: "openfusionlab_accepted_geqdsk_preset",
    format_version: "1.0.0",
    physical_config_sha256: physicalConfigSha256,
    physical_config: physicalConfig,
  },
  null,
  2,
)}\n`;
const acceptedGeqdskRelative = "src/generated/accepted-geqdsk-preset.json";
const acceptedGeqdskPath = resolve(webRoot, acceptedGeqdskRelative);
hashes[acceptedGeqdskRelative] = createHash("sha256")
  .update(acceptedGeqdskPreset)
  .digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(acceptedGeqdskPath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== acceptedGeqdskPreset) {
    drift = true;
    process.stderr.write(`contract drift: ${acceptedGeqdskRelative}\n`);
  }
} else {
  await mkdir(dirname(acceptedGeqdskPath), { recursive: true });
  await writeFile(acceptedGeqdskPath, acceptedGeqdskPreset, "utf8");
}
const acceptedGeqdskModule = `const acceptedGeqdskPreset = ${acceptedGeqdskPreset.trim()} as const;\nexport default acceptedGeqdskPreset;\n`;
const acceptedGeqdskModuleRelative = "src/generated/accepted-geqdsk-preset.ts";
const acceptedGeqdskModulePath = resolve(webRoot, acceptedGeqdskModuleRelative);
hashes[acceptedGeqdskModuleRelative] = createHash("sha256")
  .update(acceptedGeqdskModule)
  .digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(acceptedGeqdskModulePath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== acceptedGeqdskModule) {
    drift = true;
    process.stderr.write(`contract drift: ${acceptedGeqdskModuleRelative}\n`);
  }
} else {
  await mkdir(dirname(acceptedGeqdskModulePath), { recursive: true });
  await writeFile(acceptedGeqdskModulePath, acceptedGeqdskModule, "utf8");
}

// Freeze the complete target-design physical-scale template separately from the
// certificate-bound exact-GEQDSK preset. The capability must publish this
// mapping and its canonical digest verbatim; the UI never invents SI defaults.
const targetDesignPhysicalConfig = JSON.parse(
  await readFile(
    resolve(repository, "reference/inputs/target_design_geqdsk_physical_scale.json"),
    "utf8",
  ),
);
// This identity is produced by the Python Kernel's canonical JSON contract.
// JavaScript cannot independently recreate it after JSON.parse because JSON
// numbers do not retain lexical distinctions such as 0.0/0 or 2e-08/2e-8.
// Python tests recompute the certificate from the tracked config; the browser
// separately freezes and compares the complete numerical mapping below.
const targetDesignIdentity = JSON.parse(
  await readFile(
    resolve(
      repository,
      "reference/expected_outputs/target_design_geqdsk_physical_config.identity.json",
    ),
    "utf8",
  ),
);
if (
  targetDesignIdentity.format !== "openfusionlab_python_canonical_config_identity" ||
  targetDesignIdentity.format_version !== "1.0.0" ||
  targetDesignIdentity.canonicalization !== "python_json_sort_keys_compact" ||
  targetDesignIdentity.source !== "reference/inputs/target_design_geqdsk_physical_scale.json" ||
  typeof targetDesignIdentity.physical_config_sha256 !== "string" ||
  !/^[0-9a-f]{64}$/.test(targetDesignIdentity.physical_config_sha256)
) {
  throw new Error("target-design Python config identity is invalid");
}
const targetDesignPhysicalConfigSha256 = targetDesignIdentity.physical_config_sha256;
const targetDesignGeqdskPreset = `${JSON.stringify(
  {
    format: "openfusionlab_target_design_geqdsk_preset",
    format_version: "1.0.0",
    physical_config_sha256: targetDesignPhysicalConfigSha256,
    physical_config: targetDesignPhysicalConfig,
  },
  null,
  2,
)}\n`;
const targetDesignGeqdskRelative = "src/generated/target-design-geqdsk-preset.json";
const targetDesignGeqdskPath = resolve(webRoot, targetDesignGeqdskRelative);
hashes[targetDesignGeqdskRelative] = createHash("sha256")
  .update(targetDesignGeqdskPreset)
  .digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(targetDesignGeqdskPath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== targetDesignGeqdskPreset) {
    drift = true;
    process.stderr.write(`contract drift: ${targetDesignGeqdskRelative}\n`);
  }
} else {
  await mkdir(dirname(targetDesignGeqdskPath), { recursive: true });
  await writeFile(targetDesignGeqdskPath, targetDesignGeqdskPreset, "utf8");
}
const targetDesignGeqdskModule = `const targetDesignGeqdskPreset = ${targetDesignGeqdskPreset.trim()} as const;\nexport default targetDesignGeqdskPreset;\n`;
const targetDesignGeqdskModuleRelative = "src/generated/target-design-geqdsk-preset.ts";
const targetDesignGeqdskModulePath = resolve(webRoot, targetDesignGeqdskModuleRelative);
hashes[targetDesignGeqdskModuleRelative] = createHash("sha256")
  .update(targetDesignGeqdskModule)
  .digest("hex");
if (check) {
  let current = "";
  try {
    current = await readFile(targetDesignGeqdskModulePath, "utf8");
  } catch {
    drift = true;
  }
  if (current !== targetDesignGeqdskModule) {
    drift = true;
    process.stderr.write(`contract drift: ${targetDesignGeqdskModuleRelative}\n`);
  }
} else {
  await mkdir(dirname(targetDesignGeqdskModulePath), { recursive: true });
  await writeFile(targetDesignGeqdskModulePath, targetDesignGeqdskModule, "utf8");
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
