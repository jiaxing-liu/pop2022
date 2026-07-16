import validateKernelResponse from "@/generated/validate-kernel-response.js";
import acceptedInteractiveCapability from "@/generated/product-capability";
import { ContractValidationError } from "./errors";
import type {
  CapabilitiesSuccessV1,
  InteractiveCapabilityV1,
  KernelResponseV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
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
  if (response.success !== true || !["forward", "preview", "exact", "exact_geqdsk"].includes(String(response.operation))) return;
  const data = object(response.data, "Kernel response data");
  validateScientificGrid(data.grid, `${String(response.operation)} grid`);
  if (["preview", "exact", "exact_geqdsk"].includes(String(response.operation))) {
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
    kind: raw.kind === "exact_geqdsk" ? "exact_geqdsk" : raw.kind === "exact" ? "exact" : (() => { throw new ContractValidationError("job kind is unsupported"); })(),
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
