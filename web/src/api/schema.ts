import validateKernelResponse from "@/generated/validate-kernel-response.js";
import acceptedInteractiveCapability from "@/generated/product-capability";
import targetDesignGeqdskPreset from "@/generated/target-design-geqdsk-preset";
import { canonicalJsonBytes } from "@/data/json";
import { ContractValidationError } from "./errors";
import type {
  CapabilitiesSuccessV1,
  InteractiveCapabilityV1,
  KernelResponseV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
  TargetDesignCapabilityV1,
  TargetDesignPresetV1,
} from "./types";

export { ContractValidationError } from "./errors";

function object(value: unknown, label: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new ContractValidationError(`${label} must be an object`);
  }
  return value as Record<string, unknown>;
}

function string(value: unknown, label: string): string {
  if (typeof value !== "string" || value.length === 0) {
    throw new ContractValidationError(`${label} must be a non-empty string`);
  }
  return value;
}

function finite(value: unknown, label: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new ContractValidationError(`${label} must be finite`);
  }
  return value;
}

function integer(value: unknown, label: string): number {
  const parsed = finite(value, label);
  if (!Number.isInteger(parsed)) {
    throw new ContractValidationError(`${label} must be an integer`);
  }
  return parsed;
}

function stringArray(value: unknown, label: string): string[] {
  if (!Array.isArray(value) || value.length === 0) {
    throw new ContractValidationError(`${label} must be a non-empty array`);
  }
  return value.map((item, index) => string(item, `${label}[${index}]`));
}

function numberArray(value: unknown, label: string): number[] {
  if (!Array.isArray(value) || value.length === 0) {
    throw new ContractValidationError(`${label} must be a non-empty array`);
  }
  return value.map((item, index) => finite(item, `${label}[${index}]`));
}

function pair(value: unknown, label: string): [number, number] {
  const values = numberArray(value, label);
  const first = values[0];
  const second = values[1];
  if (values.length !== 2 || first === undefined || second === undefined || first >= second) {
    throw new ContractValidationError(`${label} must be an increasing finite pair`);
  }
  return [first, second];
}

function coordinate(value: unknown, label: string): { R_hat: number; Z_hat: number } {
  const item = object(value, label);
  return {
    R_hat: finite(item.R_hat, `${label}.R_hat`),
    Z_hat: finite(item.Z_hat, `${label}.Z_hat`),
  };
}

function identicalArray<T>(actual: readonly T[], accepted: readonly T[]): boolean {
  return actual.length === accepted.length && actual.every((item, index) => item === accepted[index]);
}

function strictlyIncreasing(values: readonly number[]): boolean {
  return values.every((value, index) => index === 0 || value > (values[index - 1] as number));
}

function validateScientificGrid(value: unknown, label: string): void {
  const grid = object(value, label);
  if (
    !Array.isArray(grid.shape) || grid.shape.length !== 2 ||
    grid.shape.some((item) => typeof item !== "number" || !Number.isInteger(item) || item <= 0)
  ) {
    throw new ContractValidationError(`${label} shape is invalid`);
  }
  const [nz, nr] = grid.shape as [number, number];
  const r = numberArray(grid.R_hat, `${label} R_hat`);
  const z = numberArray(grid.Z_hat, `${label} Z_hat`);
  if (r.length !== nr || z.length !== nz || !strictlyIncreasing(r) || !strictlyIncreasing(z)) {
    throw new ContractValidationError(`${label} coordinates differ from its [Z,R] shape`);
  }
  const fields = Object.entries(grid).filter(([key]) => key.startsWith("psi_"));
  if (fields.length === 0) throw new ContractValidationError(`${label} has no flux field`);
  for (const [name, matrix] of fields) {
    if (!Array.isArray(matrix) || matrix.length !== nz) {
      throw new ContractValidationError(`${label} ${name} Z dimension is invalid`);
    }
    for (const [index, row] of matrix.entries()) {
      if (!Array.isArray(row) || row.length !== nr || row.some((item) => typeof item !== "number" || !Number.isFinite(item))) {
        throw new ContractValidationError(`${label} ${name}[${index}] R dimension is invalid`);
      }
    }
  }
}

function validateScientificTransport(value: unknown): void {
  const response = object(value, "Kernel response");
  if (response.success !== true || !["forward", "preview", "exact", "exact_geqdsk", "experimental_exact"].includes(String(response.operation))) return;
  const data = object(response.data, "Kernel response data");
  validateScientificGrid(data.grid, `${String(response.operation)} grid`);
  if (["preview", "exact", "exact_geqdsk", "experimental_exact"].includes(String(response.operation))) {
    const groups = stringArray(data.group_ids, "response group_ids");
    if (new Set(groups).size !== groups.length) throw new ContractValidationError("response group_ids must be unique");
    for (const name of response.operation === "preview"
      ? ["baseline_currents_hat", "delta_currents_hat", "currents_hat"]
      : ["currents_hat"]) {
      if (numberArray(data[name], `response ${name}`).length !== groups.length) {
        throw new ContractValidationError(`response ${name} length differs from group_ids`);
      }
    }
  }
}

export function parseKernelResponse(value: unknown): KernelResponseV1 {
  if (!validateKernelResponse(value)) {
    const detail = (validateKernelResponse.errors ?? [])
      .map((issue) => `${issue.instancePath || "/"} ${issue.message ?? issue.keyword}`)
      .join("; ");
    throw new ContractValidationError(`Kernel response rejected: ${detail}`);
  }
  validateScientificTransport(value);
  return value as unknown as KernelResponseV1;
}

function parseInteractive(value: unknown): InteractiveCapabilityV1 {
  const capability = object(value, "interactive capability");
  if (capability.contract_version !== "1.0.0") {
    throw new ContractValidationError("interactive capability version mismatch");
  }
  if (capability.case_id !== "symmetric_baseline") {
    throw new ContractValidationError("unsupported interactive case");
  }
  if (capability.clipping_allowed !== false) {
    throw new ContractValidationError("current clipping must remain disabled");
  }
  if (capability.exact_geqdsk_qualified !== true) {
    throw new ContractValidationError("exact GEQDSK qualification is unavailable");
  }
  const groupIds = stringArray(capability.group_ids, "interactive group_ids");
  if (new Set(groupIds).size !== groupIds.length) {
    throw new ContractValidationError("interactive group_ids must be unique");
  }
  const baseline = numberArray(capability.baseline_currents_hat, "baseline currents");
  const scales = numberArray(capability.per_group_scale_hat, "per-group scales");
  if (baseline.length !== groupIds.length || scales.length !== groupIds.length) {
    throw new ContractValidationError("interactive current vectors must match group_ids");
  }
  if (scales.some((scale) => scale <= 0)) {
    throw new ContractValidationError("interactive current scales must be positive");
  }
  const radius = finite(capability.normalized_radius, "normalized radius");
  if (radius <= 0) {
    throw new ContractValidationError("normalized radius must be positive");
  }
  const certificate = string(capability.domain_certificate_id, "domain certificate");
  const anchor = string(capability.exact_anchor_id, "exact anchor");
  if (!/^[0-9a-f]{64}$/.test(certificate) || !/^[0-9a-f]{64}$/.test(anchor)) {
    throw new ContractValidationError("interactive identities must be SHA-256 values");
  }
  const definition = string(capability.definition, "domain definition");
  if (
    certificate !== acceptedInteractiveCapability.domain_certificate_id ||
    anchor !== acceptedInteractiveCapability.exact_anchor_id ||
    !identicalArray(groupIds, acceptedInteractiveCapability.group_ids) ||
    !identicalArray(baseline, acceptedInteractiveCapability.baseline_currents_hat) ||
    !identicalArray(scales, acceptedInteractiveCapability.per_group_scale_hat) ||
    radius !== acceptedInteractiveCapability.normalized_radius ||
    definition !== acceptedInteractiveCapability.definition
  ) {
    throw new ContractValidationError(
      "interactive capability differs from the accepted scientific domain",
    );
  }
  return {
    contract_version: "1.0.0",
    case_id: "symmetric_baseline",
    domain_certificate_id: certificate,
    exact_anchor_id: anchor,
    group_ids: groupIds,
    baseline_currents_hat: baseline,
    per_group_scale_hat: scales,
    normalized_radius: radius,
    definition,
    clipping_allowed: false,
    exact_geqdsk_qualified: true,
  };
}

const TARGET_PRESETS = [
  "symmetric_baseline",
  "symmetric_high_elongation",
  "asymmetric_baseline",
  "nonunit_triangularity",
] as const;

function parseTargetPreset(value: unknown, index: number): TargetDesignPresetV1 {
  const label = `target preset[${index}]`;
  const preset = object(value, label);
  const presetId = string(preset.preset_id, `${label}.preset_id`);
  if (presetId !== TARGET_PRESETS[index]) {
    throw new ContractValidationError("target-design presets are incomplete or out of order");
  }
  const sha = string(preset.preset_sha256, `${label}.preset_sha256`);
  if (!/^[0-9a-f]{64}$/.test(sha)) {
    throw new ContractValidationError(`${label} SHA-256 is invalid`);
  }
  const source = object(preset.source, `${label}.source`);
  const symmetry = preset.symmetry;
  if (symmetry !== "up_down_mirrored" && symmetry !== "independent") {
    throw new ContractValidationError(`${label} symmetry is invalid`);
  }
  if (!Array.isArray(preset.x_points) || preset.x_points.length < 1) {
    throw new ContractValidationError(`${label} X points are invalid`);
  }
  if (!Array.isArray(preset.filaments) || preset.filaments.length < 1) {
    throw new ContractValidationError(`${label} PF filaments are invalid`);
  }
  const filaments = preset.filaments.map((value, filamentIndex) => {
    const item = object(value, `${label}.filaments[${filamentIndex}]`);
    return {
      id: string(item.id, `${label}.filaments[${filamentIndex}].id`),
      group_id: string(item.group_id, `${label}.filaments[${filamentIndex}].group_id`),
      ...coordinate(item, `${label}.filaments[${filamentIndex}]`),
    };
  });
  if (new Set(filaments.map((item) => item.id)).size !== filaments.length) {
    throw new ContractValidationError(`${label} PF filament IDs must be unique`);
  }
  const groupIds = stringArray(preset.current_group_ids, `${label}.current_group_ids`);
  if (
    new Set(groupIds).size !== groupIds.length ||
    filaments.some((item) => !groupIds.includes(item.group_id))
  ) {
    throw new ContractValidationError(`${label} PF group topology is invalid`);
  }
  const basisIndices = numberArray(preset.basis_indices, `${label}.basis_indices`);
  if (basisIndices.some((item) => !Number.isInteger(item))) {
    throw new ContractValidationError(`${label} basis indices must be integers`);
  }
  const limiting = integer(preset.limiting_x_point_index, `${label}.limiting_x_point_index`);
  if (limiting < 0 || limiting >= preset.x_points.length) {
    throw new ContractValidationError(`${label} limiting X-point index is invalid`);
  }
  const numerics = object(preset.numerics, `${label}.numerics`);
  const matchingPointCount = integer(
    numerics.matching_point_count,
    `${label}.numerics.matching_point_count`,
  );
  const matchingPointCountMin = integer(
    numerics.matching_point_count_min,
    `${label}.numerics.matching_point_count_min`,
  );
  const matchingEta = finite(numerics.matching_eta, `${label}.numerics.matching_eta`);
  if (
    matchingPointCountMin !== (symmetry === "up_down_mirrored" ? 2 * groupIds.length : groupIds.length) ||
    matchingPointCount < matchingPointCountMin ||
    matchingPointCount > 200 ||
    matchingEta <= 0 ||
    numerics.matching_point_mode !== "arclength_full"
  ) {
    throw new ContractValidationError(`${label} matching numerics are invalid`);
  }
  return {
    preset_id: presetId,
    label: string(preset.label, `${label}.label`),
    preset_sha256: sha,
    family: string(preset.family, `${label}.family`),
    basis_indices: basisIndices,
    symmetry,
    source: {
      a_hat: finite(source.a_hat, `${label}.source.a_hat`),
      b_hat: finite(source.b_hat, `${label}.source.b_hat`),
    },
    magnetic_axis: coordinate(preset.magnetic_axis, `${label}.magnetic_axis`),
    x_points: preset.x_points.map((item, pointIndex) =>
      coordinate(item, `${label}.x_points[${pointIndex}]`),
    ),
    limiting_x_point_index: limiting,
    inner_midplane_R_hat: finite(preset.inner_midplane_R_hat, `${label}.inner_midplane_R_hat`),
    outer_midplane_R_hat: finite(preset.outer_midplane_R_hat, `${label}.outer_midplane_R_hat`),
    filaments,
    current_group_ids: groupIds,
    numerics: {
      matching_point_count: matchingPointCount,
      matching_point_count_min: matchingPointCountMin,
      matching_eta: matchingEta,
      matching_point_mode: "arclength_full",
    },
  };
}

function parseTargetDesign(value: unknown): TargetDesignCapabilityV1 {
  const capability = object(value, "target-design capability");
  if (
    capability.contract_version !== "1.3.0" ||
    capability.operation !== "forward" ||
    capability.execution !== "asynchronous_server_python_kernel"
  ) {
    throw new ContractValidationError("target-design execution contract is invalid");
  }
  const truth = object(capability.truth, "target-design truth");
  if (
    truth.is_equilibrium !== true ||
    truth.qualification_status !== "numerically_validated_forward_only" ||
    truth.geqdsk_export_allowed !== false ||
    truth.free_boundary_qualified !== false
  ) {
    throw new ContractValidationError("target-design truth policy is invalid");
  }
  const geqdsk = object(capability.experimental_geqdsk, "target-design experimental GEQDSK");
  const templateSha = string(
    geqdsk.template_physical_config_sha256,
    "target-design experimental GEQDSK template SHA-256",
  );
  const runtime = pair(
    geqdsk.estimated_additional_runtime_s,
    "target-design experimental GEQDSK runtime",
  );
  const limitations = stringArray(
    geqdsk.limitations,
    "target-design experimental GEQDSK limitations",
  );
  const defaults = object(geqdsk.defaults, "target-design experimental GEQDSK defaults");
  const config = targetDesignGeqdskPreset.physical_config;
  const radius = config.reference_major_radius_m;
  const field = config.reference_magnetic_field_t;
  const expectedDefaults = {
    format_version: "1.0.0",
    scale_mode: "reference_field",
    reference_major_radius_m: radius,
    reference_magnetic_field_t: field,
    target_plasma_current_a: null,
    rcentr_over_r0: config.rcentr_m / radius,
    bcentr_over_bref: config.bcentr_t / field,
    pressure: structuredClone(config.pressure),
    grid_hat: {
      R_min_hat: config.grid.R_min_m / radius,
      R_max_hat: config.grid.R_max_m / radius,
      Z_min_hat: config.grid.Z_min_m / radius,
      Z_max_hat: config.grid.Z_max_m / radius,
      NR: config.grid.NW,
      NZ: config.grid.NH,
    },
    limiter_hat: { mode: "none", points_hat: [] },
  };
  const actualDefaults = canonicalJsonBytes(defaults);
  const acceptedDefaults = canonicalJsonBytes(expectedDefaults);
  const scaleModes = Array.isArray(geqdsk.scale_modes) ? geqdsk.scale_modes : [];
  const frozen = object(geqdsk.frozen, "target-design experimental GEQDSK frozen settings");
  const frozenQ = canonicalJsonBytes(frozen.q_profile);
  const acceptedQ = canonicalJsonBytes(config.q_profile);
  const frozenValidation = canonicalJsonBytes(frozen.validation);
  const acceptedValidation = canonicalJsonBytes(config.validation);
  if (
    geqdsk.available !== true ||
    geqdsk.requested_by_default !== false ||
    geqdsk.production_ready !== false ||
    templateSha !== targetDesignGeqdskPreset.physical_config_sha256 ||
    !/^[0-9a-f]{64}$/.test(templateSha) ||
    !identicalArray(scaleModes, ["reference_field", "target_plasma_current"]) ||
    actualDefaults.length !== acceptedDefaults.length ||
    actualDefaults.some((item, index) => item !== acceptedDefaults[index]) ||
    frozen.cocos !== 3 ||
    frozen.toroidal_field_sign !== 1 ||
    frozen.plasma_current_sign !== -1 ||
    frozen.f_branch_sign !== 1 ||
    frozen.flux_convention !== "poloidal_flux_wb_per_rad" ||
    frozen.two_pi_convention !== "psi_equals_poloidal_flux_over_2pi" ||
    frozen.f_reference_policy !== "boundary_equals_rcentr_times_bcentr" ||
    frozenQ.length !== acceptedQ.length ||
    frozenQ.some((item, index) => item !== acceptedQ[index]) ||
    frozenValidation.length !== acceptedValidation.length ||
    frozenValidation.some((item, index) => item !== acceptedValidation[index])
  ) {
    throw new ContractValidationError(
      "target-design experimental GEQDSK capability differs from the tracked explicit preset",
    );
  }
  const ranges = object(capability.editable_ranges, "target-design ranges");
  const geqdskRanges = object(geqdsk.editable_ranges, "target-design GEQDSK ranges");
  const envelope = object(capability.protected_plasma_envelope, "protected plasma envelope");
  const immutable = stringArray(capability.immutable_fields, "target-design immutable fields");
  for (const required of ["geometry_except_matching_point_count_and_eta", "integration", "output_grid", "solver", "current_group_multipliers", "topology_family", "experimental_geqdsk_sign_cocos_q_and_validation_settings"]) {
    if (!immutable.includes(required)) {
      throw new ContractValidationError("target-design immutable fields are incomplete");
    }
  }
  if (!Array.isArray(capability.presets) || capability.presets.length !== TARGET_PRESETS.length) {
    throw new ContractValidationError("target-design must publish four trusted presets");
  }
  const parsedEnvelope = {
    R_min_hat: finite(envelope.R_min_hat, "protected R_min_hat"),
    R_max_hat: finite(envelope.R_max_hat, "protected R_max_hat"),
    Z_min_hat: finite(envelope.Z_min_hat, "protected Z_min_hat"),
    Z_max_hat: finite(envelope.Z_max_hat, "protected Z_max_hat"),
  };
  if (
    parsedEnvelope.R_min_hat >= parsedEnvelope.R_max_hat ||
    parsedEnvelope.Z_min_hat >= parsedEnvelope.Z_max_hat
  ) {
    throw new ContractValidationError("protected plasma envelope is invalid");
  }
  return {
    contract_version: "1.3.0",
    operation: "forward",
    execution: "asynchronous_server_python_kernel",
    truth: {
      is_equilibrium: true,
      qualification_status: "numerically_validated_forward_only",
      geqdsk_export_allowed: false,
      free_boundary_qualified: false,
    },
    experimental_geqdsk: {
      available: true,
      requested_by_default: false,
      production_ready: false,
      template_physical_config_sha256: templateSha,
      scale_modes: ["reference_field", "target_plasma_current"],
      defaults: structuredClone(expectedDefaults) as unknown as TargetDesignCapabilityV1["experimental_geqdsk"]["defaults"],
      target_current_default_a: finite(geqdsk.target_current_default_a, "target current default"),
      editable_ranges: {
        reference_major_radius_m: pair(geqdskRanges.reference_major_radius_m, "R0 range"),
        reference_magnetic_field_t: pair(geqdskRanges.reference_magnetic_field_t, "B reference range"),
        target_plasma_current_a: pair(geqdskRanges.target_plasma_current_a, "target current range"),
        rcentr_over_r0: pair(geqdskRanges.rcentr_over_r0, "RCENTR ratio range"),
        bcentr_over_bref: pair(geqdskRanges.bcentr_over_bref, "BCENTR ratio range"),
        reference_pressure_pa: pair(geqdskRanges.reference_pressure_pa, "pressure range"),
        R_hat: pair(geqdskRanges.R_hat, "GEQDSK R range"),
        Z_hat: pair(geqdskRanges.Z_hat, "GEQDSK Z range"),
        grid_count: pair(geqdskRanges.grid_count, "GEQDSK grid-count range"),
        limiter_point_count: pair(geqdskRanges.limiter_point_count, "limiter count range"),
      },
      frozen: {
        cocos: 3,
        toroidal_field_sign: 1,
        plasma_current_sign: -1,
        f_branch_sign: 1,
        flux_convention: "poloidal_flux_wb_per_rad",
        two_pi_convention: "psi_equals_poloidal_flux_over_2pi",
        f_reference_policy: "boundary_equals_rcentr_times_bcentr",
        q_profile: structuredClone(config.q_profile) as unknown as TargetDesignCapabilityV1["experimental_geqdsk"]["frozen"]["q_profile"],
        validation: structuredClone(config.validation) as unknown as TargetDesignCapabilityV1["experimental_geqdsk"]["frozen"]["validation"],
      },
      estimated_additional_runtime_s: runtime,
      limitations,
    },
    editable_ranges: {
      source_hat: pair(ranges.source_hat, "source range"),
      magnetic_axis_R_hat: pair(ranges.magnetic_axis_R_hat, "axis R range"),
      magnetic_axis_Z_hat: pair(ranges.magnetic_axis_Z_hat, "axis Z range"),
      x_point_R_hat: pair(ranges.x_point_R_hat, "X-point R range"),
      x_point_Z_hat: pair(ranges.x_point_Z_hat, "X-point Z range"),
      midplane_R_hat: pair(ranges.midplane_R_hat, "midplane range"),
      coil_R_hat: pair(ranges.coil_R_hat, "PF coil R range"),
      coil_Z_hat: pair(ranges.coil_Z_hat, "PF coil Z range"),
      matching_point_count_max: integer(ranges.matching_point_count_max, "matching-point maximum"),
      matching_eta_options: numberArray(ranges.matching_eta_options, "matching eta options"),
      current_group_count: pair(ranges.current_group_count, "PF current-group count range"),
      filament_count_max: integer(ranges.filament_count_max, "PF filament-count maximum"),
    },
    protected_plasma_envelope: parsedEnvelope,
    immutable_fields: immutable,
    presets: capability.presets.map(parseTargetPreset),
  };
}

export function parseCapabilities(value: unknown): ServiceCapabilitiesV1 {
  const envelope = object(value, "capability response");
  const kernel = parseKernelResponse(envelope.kernel);
  if (!kernel.success || kernel.operation !== "capabilities") {
    throw new ContractValidationError("Kernel capability response is unavailable");
  }
  const service = object(envelope.service, "service capability");
  if (service.contract_version !== "1.0.0") {
    throw new ContractValidationError("service contract version mismatch");
  }
  const limits = object(service.limits, "service limits");
  const parsedLimits = {
    request_bytes: integer(limits.request_bytes, "request_bytes"),
    artifact_bytes: integer(limits.artifact_bytes, "artifact_bytes"),
    queued_jobs: integer(limits.queued_jobs, "queued_jobs"),
    owner_nonterminal_jobs: integer(limits.owner_nonterminal_jobs, "owner_nonterminal_jobs"),
    attempts: integer(limits.attempts, "attempts"),
    deadline_seconds: integer(limits.deadline_seconds, "deadline_seconds"),
  };
  if (Object.values(parsedLimits).some((limit) => limit <= 0)) {
    throw new ContractValidationError("service limits must be positive");
  }
  return {
    kernel: kernel as CapabilitiesSuccessV1,
    service: {
      service_version: string(service.service_version, "service version"),
      contract_version: "1.0.0",
      schema_version: integer(service.schema_version, "schema version"),
      limits: parsedLimits,
    },
    interactive: parseInteractive(envelope.interactive),
    target_design: parseTargetDesign(envelope.target_design),
  };
}

const JOB_STATES = new Set([
  "queued",
  "running",
  "cancel_requested",
  "cancelled",
  "succeeded",
  "failed",
  "timed_out",
  "interrupted",
]);

export function parseJobEnvelope(value: unknown): { job: ServiceJobV1; created?: boolean } {
  const envelope = object(value, "job envelope");
  const raw = object(envelope.job, "job");
  const state = string(raw.state, "job state");
  if (!JOB_STATES.has(state)) {
    throw new ContractValidationError("job state is unsupported");
  }
  let result: KernelResponseV1 | null = null;
  if (raw.result !== null && raw.result !== undefined) {
    result = parseKernelResponse(raw.result);
  }
  let error: { code: string; message: string } | null = null;
  if (raw.error !== null && raw.error !== undefined) {
    const parsed = object(raw.error, "job error");
    error = { code: string(parsed.code, "job error code"), message: string(parsed.message, "job error message") };
  }
  const nullableNumber = (item: unknown, label: string): number | null =>
    item === null || item === undefined ? null : finite(item, label);
  const nullableString = (item: unknown, label: string): string | null =>
    item === null || item === undefined ? null : string(item, label);
  const job: ServiceJobV1 = {
    id: string(raw.id, "job id"),
    kind: raw.kind === "forward"
      ? "forward"
      : raw.kind === "exact_geqdsk"
        ? "exact_geqdsk"
        : raw.kind === "experimental_exact"
          ? "experimental_exact"
          : raw.kind === "exact"
            ? "exact"
            : (() => { throw new ContractValidationError("job kind is unsupported"); })(),
    state: state as ServiceJobV1["state"],
    attempt_count: integer(raw.attempt_count, "attempt count"),
    created_at: finite(raw.created_at, "created_at"),
    updated_at: finite(raw.updated_at, "updated_at"),
    started_at: nullableNumber(raw.started_at, "started_at"),
    finished_at: nullableNumber(raw.finished_at, "finished_at"),
    progress: nullableNumber(raw.progress, "progress"),
    kernel_status: nullableString(raw.kernel_status, "kernel_status"),
    error,
    result,
    result_sha256: nullableString(raw.result_sha256, "result_sha256"),
    artifact_manifest_sha256: nullableString(raw.artifact_manifest_sha256, "artifact_manifest_sha256"),
  };
  return typeof envelope.created === "boolean" ? { job, created: envelope.created } : { job };
}
