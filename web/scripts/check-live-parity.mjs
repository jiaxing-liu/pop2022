import { createHash } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";

import Ajv2020 from "ajv/dist/2020.js";

const webRoot = resolve(import.meta.dirname, "..");
const repository = resolve(webRoot, "..");
const corpus = resolve(process.env.OFL_PARITY_CORPUS ?? resolve(repository, "output/browser_qualification/live-kernel"));
const manifestPath = resolve(corpus, "manifest.json");
const manifest = JSON.parse(await readFile(manifestPath, "utf8"));
const schemaPath = resolve(repository, manifest.schema_path);
const schemaBytes = await readFile(schemaPath);
const ajv = new Ajv2020({ allErrors: true, strict: false });
const validateKernelResponse = ajv.compile(JSON.parse(schemaBytes.toString("utf8")));

function digest(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function pyRound(value) {
  const floor = Math.floor(value);
  const fraction = value - floor;
  if (Math.abs(fraction - 0.5) <= Number.EPSILON * Math.max(1, Math.abs(value))) {
    return floor % 2 === 0 ? floor : floor + 1;
  }
  return Math.round(value);
}

const fractions = [[0, 0], [0, 1], [1, 0], [1, 1], [0.07, 0.31], [0.19, 0.83], [0.41, 0.17], [0.63, 0.71], [0.82, 0.44], [0.96, 0.12]];

function gridProjection(grid) {
  const [nz, nr] = grid.shape;
  const indices = fractions.map(([zf, rf]) => [pyRound(zf * (nz - 1)), pyRound(rf * (nr - 1))]);
  const fieldNames = Object.keys(grid).filter((key) => key.startsWith("psi_") && Array.isArray(grid[key])).sort();
  return {
    axis_order: [...grid.axis_order],
    shape: [...grid.shape],
    R_hat_endpoints: [grid.R_hat[0], grid.R_hat.at(-1)],
    Z_hat_endpoints: [grid.Z_hat[0], grid.Z_hat.at(-1)],
    sample_indices_ZR: indices,
    field_samples: Object.fromEntries(fieldNames.map((name) => [name, indices.map(([z, r]) => grid[name][z][r])])),
  };
}

function curveProjection(points) {
  const count = points.length;
  const indices = [...new Set([0, Math.floor(count / 4), Math.floor(count / 2), Math.floor(3 * count / 4), count - 1])].sort((a, b) => a - b);
  return { point_count: count, sample_indices: indices, samples_hat: indices.map((index) => points[index]) };
}

function semanticProjection(mapping) {
  const projection = Object.fromEntries([
    "contract_version", "kernel_version", "request_id", "request_sha256", "operation",
    "model", "success", "status", "truth", "conventions", "provenance", "warnings", "errors",
  ].map((key) => [key, mapping[key]]));
  if (!mapping.success) return { ...projection, data: {}, artifacts: [] };
  const data = mapping.data;
  if (mapping.operation === "capabilities") return { ...projection, data };
  if (mapping.operation === "forward") {
    return { ...projection, data: {
      case_id: data.case_id,
      coefficients_hat: data.coefficients_hat,
      pf_currents_hat: data.pf_currents_hat,
      critical_points: data.critical_points,
      flux_levels_hat: Object.fromEntries(["psi_axis_hat", "psi_boundary_hat", "psi_match_hat"].map((key) => [key, data.geometry[key]])),
      lcfs: curveProjection(data.geometry.lcfs_points_hat),
      matching_surface: curveProjection(data.geometry.matching_surface_points_hat),
      diagnostics: data.diagnostics,
      response_baseline: data.response_baseline,
      grid: gridProjection(data.grid),
    } };
  }
  if (mapping.operation === "preview") {
    return { ...projection, data: {
      case_id: data.case_id,
      group_ids: data.group_ids,
      baseline_currents_hat: data.baseline_currents_hat,
      delta_currents_hat: data.delta_currents_hat,
      currents_hat: data.currents_hat,
      observables: data.observables,
      critical_points: data.critical_points,
      boundary: { psi_boundary_hat: data.boundary.psi_boundary_hat, ...curveProjection(data.boundary.points_hat) },
      diagnostics: data.diagnostics,
      response_jacobian: data.response_jacobian,
      grid: gridProjection(data.grid),
    } };
  }
  if (mapping.operation === "exact" || mapping.operation === "exact_geqdsk") {
    const exact = {
      case_id: data.case_id,
      state_id: data.state_id,
      group_ids: data.group_ids,
      currents_hat: data.currents_hat,
      source_parameters_hat: data.source_parameters_hat,
      observables: data.observables,
      critical_points: data.critical_points,
      lcfs: { orientation: data.lcfs.orientation, psi_boundary_hat: data.lcfs.psi_boundary_hat, ...curveProjection(data.lcfs.points_hat) },
      diagnostics: data.diagnostics,
      grid: gridProjection(data.grid),
    };
    if (mapping.operation === "exact_geqdsk") exact.geqdsk = data.geqdsk;
    return { ...projection, data: exact };
  }
  throw new Error(`unsupported live parity operation ${mapping.operation}`);
}

function equivalent(actual, expected) {
  if (typeof actual === "number" && typeof expected === "number") {
    const difference = Math.abs(actual - expected);
    return difference <= 5e-14 || difference <= 5e-12 * Math.max(Math.abs(actual), Math.abs(expected));
  }
  if (Array.isArray(actual) || Array.isArray(expected)) {
    return Array.isArray(actual) && Array.isArray(expected) && actual.length === expected.length && actual.every((item, index) => equivalent(item, expected[index]));
  }
  if (actual !== null && expected !== null && typeof actual === "object" && typeof expected === "object") {
    const actualKeys = Object.keys(actual).sort();
    const expectedKeys = Object.keys(expected).sort();
    return equivalent(actualKeys, expectedKeys) && actualKeys.every((key) => equivalent(actual[key], expected[key]));
  }
  return typeof actual === typeof expected && actual === expected;
}

function leafCount(value) {
  if (Array.isArray(value)) return value.reduce((sum, item) => sum + leafCount(item), 0);
  if (value !== null && typeof value === "object") return Object.values(value).reduce((sum, item) => sum + leafCount(item), 0);
  return 1;
}

function validArtifactManifest(manifest, response) {
  if (manifest === null || typeof manifest !== "object" || Array.isArray(manifest)) return false;
  const keys = Object.keys(manifest).sort();
  if (!equivalent(keys, ["artifacts", "format_version", "kernel_version", "operation", "request_sha256"].sort())) return false;
  if (manifest.format_version !== "1.0.0" || manifest.kernel_version !== response.kernel_version || manifest.operation !== response.operation || manifest.request_sha256 !== response.request_sha256) return false;
  if (!Array.isArray(manifest.artifacts) || !equivalent(manifest.artifacts, response.artifacts)) return false;
  return new Set(manifest.artifacts.map((item) => item.relative_path)).size === manifest.artifacts.length;
}

function validTransportDimensions(response) {
  if (!response.success || !["forward", "preview", "exact", "exact_geqdsk"].includes(response.operation)) return true;
  const grid = response.data.grid;
  const [nz, nr] = grid.shape;
  if (!Number.isInteger(nz) || !Number.isInteger(nr) || nz <= 0 || nr <= 0 || grid.Z_hat.length !== nz || grid.R_hat.length !== nr) return false;
  if (!grid.Z_hat.every((value, index) => index === 0 || value > grid.Z_hat[index - 1])) return false;
  if (!grid.R_hat.every((value, index) => index === 0 || value > grid.R_hat[index - 1])) return false;
  return Object.entries(grid).filter(([key]) => key.startsWith("psi_")).every(([, matrix]) =>
    Array.isArray(matrix) && matrix.length === nz && matrix.every((row) => Array.isArray(row) && row.length === nr && row.every(Number.isFinite)));
}

const failures = [];
const results = [];
if (manifest.format !== "openfusionlab_browser_parity_corpus" || manifest.format_version !== "1.0.0" || manifest.entries.length !== 8) {
  failures.push("corpus manifest identity or entry count is invalid");
}
if (digest(schemaBytes) !== manifest.schema_sha256) failures.push("response schema hash differs from corpus manifest");

for (const entry of manifest.entries) {
  const responseBytes = await readFile(resolve(corpus, entry.response_path));
  const goldenBytes = await readFile(resolve(repository, entry.golden_path));
  const response = JSON.parse(responseBytes);
  const golden = JSON.parse(goldenBytes);
  const entryFailures = [];
  if (responseBytes.length !== entry.response_size_bytes || digest(responseBytes) !== entry.response_sha256) entryFailures.push("response bytes/hash");
  if (digest(goldenBytes) !== entry.golden_sha256) entryFailures.push("golden hash");
  if (!validateKernelResponse(response)) entryFailures.push(`runtime schema: ${JSON.stringify(validateKernelResponse.errors)}`);
  if (!validTransportDimensions(response)) entryFailures.push("[Z,R] transport dimensions");
  const projection = semanticProjection(response);
  if (!equivalent(projection, golden)) entryFailures.push("semantic projection");

  if (response.success) {
    const cocos = structuredClone(response);
    cocos.conventions.cocos = 11;
    if (validateKernelResponse(cocos)) entryFailures.push("COCOS mutation escaped schema");
    if (response.data?.grid) {
      const transpose = structuredClone(response);
      transpose.data.grid.shape.reverse();
      if (validTransportDimensions(transpose)) entryFailures.push("transpose mutation escaped dimension check");
      const sign = structuredClone(response);
      const field = Object.keys(sign.data.grid).find((key) => key.startsWith("psi_"));
      const [z, r] = golden.data.grid.sample_indices_ZR?.[4] ?? [0, 0];
      if (field) sign.data.grid[field][z][r] *= -1;
      if (equivalent(semanticProjection(sign), golden)) entryFailures.push("flux-sign mutation escaped semantic parity");
    }
  }

  if (entry.bundle_path !== null) {
    const bundle = resolve(corpus, entry.bundle_path);
    const manifestBytes = await readFile(resolve(bundle, "manifest.json"));
    if (digest(manifestBytes) !== response.artifact_manifest_sha256) entryFailures.push("artifact manifest hash");
    const artifactManifest = JSON.parse(manifestBytes);
    if (!validArtifactManifest(artifactManifest, response)) entryFailures.push("artifact manifest/response identity or descriptor set");
    if (artifactManifest.artifacts.length > 1) {
      const droppedDescriptor = structuredClone(artifactManifest);
      droppedDescriptor.artifacts.pop();
      if (validArtifactManifest(droppedDescriptor, response)) entryFailures.push("dropped artifact descriptor escaped manifest binding mutation");
    }
    for (const descriptor of response.artifacts) {
      const path = descriptor.relative_path;
      if (path.startsWith("/") || path.split("/").some((part) => !part || part === "." || part === "..")) {
        entryFailures.push(`unsafe artifact path ${path}`);
        continue;
      }
      const bytes = await readFile(resolve(bundle, path));
      if (bytes.length !== descriptor.size_bytes || digest(bytes) !== descriptor.sha256) entryFailures.push(`artifact mismatch ${path}`);
    }
  }
  if (entryFailures.length) failures.push(`${entry.name}: ${entryFailures.join(", ")}`);
  results.push({ name: entry.name, operation: entry.operation, success: entry.success, semantic_leaf_count: leafCount(golden), response_sha256: entry.response_sha256, passed: entryFailures.length === 0 });
}

const report = {
  format: "openfusionlab_browser_parity_report",
  format_version: "1.0.0",
  success: failures.length === 0,
  corpus_manifest_sha256: digest(await readFile(manifestPath)),
  schema_sha256: manifest.schema_sha256,
  entry_count: results.length,
  semantic_leaf_count: results.reduce((sum, item) => sum + item.semantic_leaf_count, 0),
  layers: {
    live_python_kernel: "full responses and artifact bundles regenerated; frozen semantic goldens compared with numeric tolerance",
    async_service: "qualified separately with golden-backed child and actual job/storage HTTP tests",
    browser: "the frozen browser schema plus independent JS semantic projection, dimensions and mutations; the generated standalone validator is covered by browser unit/E2E tests",
  },
  results,
  failures,
};
const output = resolve(corpus, "../parity-report.json");
await mkdir(dirname(output), { recursive: true });
await writeFile(output, `${JSON.stringify(report, null, 2)}\n`, "utf8");
if (failures.length) {
  for (const failure of failures) process.stderr.write(`browser parity: ${failure}\n`);
  process.exitCode = 1;
} else {
  process.stdout.write(`browser parity passed: ${results.length} responses / ${report.semantic_leaf_count} semantic leaves\n`);
}
