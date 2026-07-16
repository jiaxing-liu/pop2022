import { ContractValidationError } from "@/api/errors";
import { parseKernelResponse } from "@/api/schema";
import type {
  ArtifactDescriptorV1,
  ExactGEQDSKRequestV1,
  ExactGEQDSKSuccessV1,
  ExactRequestV1,
  ExactSuccessV1,
  InteractiveCapabilityV1,
  ServiceJobV1,
} from "@/api/types";
import acceptedGeqdskPreset from "@/generated/accepted-geqdsk-preset";
import { canonicalArtifactPath } from "./artifacts";
import {
  asObject,
  canonicalSha256,
  exactKeys,
  parseCanonicalJson,
  prettyJsonBytes,
  sortedJsonValue,
} from "./json";

export const CASE_FORMAT = "openfusionlab_case" as const;
export const CASE_VERSION = "1.0.0" as const;
export const MAX_CASE_BYTES = 5 * 1024 * 1024;
const SHA256 = /^[0-9a-f]{64}$/;

export interface AcceptedCapabilitySnapshotV1 {
  case_id: string;
  domain_certificate_id: string;
  exact_anchor_id: string;
  group_ids: string[];
  baseline_currents_hat: number[];
}

export interface CaseRecordV1 {
  format: typeof CASE_FORMAT;
  format_version: typeof CASE_VERSION;
  record_sha256: string;
  saved_at_utc: string;
  label: string;
  evidence_label: "Imported or saved record — not recomputed";
  accepted_capability: AcceptedCapabilitySnapshotV1;
  request: ExactRequestV1 | ExactGEQDSKRequestV1;
  job: {
    id: string;
    kind: "exact" | "exact_geqdsk";
    result_sha256: string;
    artifact_manifest_sha256: string;
  };
  response: ExactSuccessV1 | ExactGEQDSKSuccessV1;
  artifacts: ArtifactDescriptorV1[];
  source_service_origin: string;
}

function snapshot(capability: InteractiveCapabilityV1): AcceptedCapabilitySnapshotV1 {
  return {
    case_id: capability.case_id,
    domain_certificate_id: capability.domain_certificate_id,
    exact_anchor_id: capability.exact_anchor_id,
    group_ids: [...capability.group_ids],
    baseline_currents_hat: [...capability.baseline_currents_hat],
  };
}

function withoutHash(record: Omit<CaseRecordV1, "record_sha256"> | CaseRecordV1): Omit<CaseRecordV1, "record_sha256"> {
  const { record_sha256: _ignored, ...value } = record as CaseRecordV1;
  return value;
}

function assertNoSecrets(value: unknown, path = "record"): void {
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertNoSecrets(item, `${path}[${index}]`));
    return;
  }
  if (value === null || typeof value !== "object") return;
  for (const [key, item] of Object.entries(value as Record<string, unknown>)) {
    const normalized = key.toLowerCase().replace(/[^a-z0-9]/g, "");
    if ([
      "password", "passwd", "cookie", "csrftoken", "xsrftoken", "sessiontoken",
      "authorization", "cloudflareapitoken", "apitoken", "accesstoken",
      "refreshtoken", "clientsecret", "tokensecret",
    ].includes(normalized)) {
      throw new ContractValidationError(`case record contains forbidden secret field ${path}.${key}`);
    }
    assertNoSecrets(item, `${path}.${key}`);
  }
}

function sameArray<T>(actual: readonly T[], expected: readonly T[]): boolean {
  return actual.length === expected.length && actual.every((item, index) => item === expected[index]);
}

function sameDescriptor(actual: ArtifactDescriptorV1, expected: ArtifactDescriptorV1): boolean {
  return actual.relative_path === expected.relative_path && actual.media_type === expected.media_type &&
    actual.size_bytes === expected.size_bytes && actual.sha256 === expected.sha256;
}

export async function createCaseRecord(input: {
  capability: InteractiveCapabilityV1;
  request: ExactRequestV1 | ExactGEQDSKRequestV1;
  job: ServiceJobV1;
  response: ExactSuccessV1 | ExactGEQDSKSuccessV1;
  sourceServiceOrigin: string;
  label?: string;
  savedAtUtc?: string;
}): Promise<CaseRecordV1> {
  if (
    !["exact", "exact_geqdsk"].includes(input.job.kind) ||
    input.job.state !== "succeeded" ||
    input.job.result_sha256 === null ||
    input.job.artifact_manifest_sha256 === null
  ) {
    throw new ContractValidationError("only a published successful job can create a case record");
  }
  const exactKind = input.job.kind as "exact" | "exact_geqdsk";
  const base: Omit<CaseRecordV1, "record_sha256"> = {
    format: CASE_FORMAT,
    format_version: CASE_VERSION,
    saved_at_utc: input.savedAtUtc ?? new Date().toISOString(),
    label: input.label ?? `${input.response.data.case_id} ${input.response.operation}`,
    evidence_label: "Imported or saved record — not recomputed",
    accepted_capability: snapshot(input.capability),
    request: structuredClone(input.request),
    job: {
      id: input.job.id,
      kind: exactKind,
      result_sha256: input.job.result_sha256,
      artifact_manifest_sha256: input.job.artifact_manifest_sha256,
    },
    response: structuredClone(input.response),
    artifacts: structuredClone(input.response.artifacts),
    source_service_origin: new URL(input.sourceServiceOrigin).origin,
  };
  const record: CaseRecordV1 = { ...base, record_sha256: await canonicalSha256(base) };
  return validateCaseRecord(record, input.capability);
}

export function caseRecordBytes(record: CaseRecordV1): Uint8Array {
  return prettyJsonBytes(record);
}

export async function parseCaseRecord(
  bytes: Uint8Array,
  capability: InteractiveCapabilityV1,
): Promise<CaseRecordV1> {
  if (bytes.length === 0 || bytes.length > MAX_CASE_BYTES) {
    throw new ContractValidationError("case record exceeds the accepted size");
  }
  const raw = parseCanonicalJson(bytes, "case record");
  const record = validateCaseRecord(raw, capability);
  if (await canonicalSha256(withoutHash(record)) !== record.record_sha256) {
    throw new ContractValidationError("case record SHA-256 mismatch");
  }
  return record;
}

export function validateCaseRecord(value: unknown, capability: InteractiveCapabilityV1): CaseRecordV1 {
  assertNoSecrets(value);
  const raw = asObject(value, "case record");
  exactKeys(raw, [
    "accepted_capability", "artifacts", "evidence_label", "format", "format_version",
    "job", "label", "record_sha256", "request", "response", "saved_at_utc",
    "source_service_origin",
  ], "case record");
  if (
    raw.format !== CASE_FORMAT || raw.format_version !== CASE_VERSION ||
    typeof raw.record_sha256 !== "string" || !SHA256.test(raw.record_sha256) ||
    typeof raw.saved_at_utc !== "string" || Number.isNaN(Date.parse(raw.saved_at_utc)) ||
    typeof raw.label !== "string" || raw.label.length === 0 || raw.label.length > 200 ||
    raw.evidence_label !== "Imported or saved record — not recomputed" ||
    typeof raw.source_service_origin !== "string"
  ) {
    throw new ContractValidationError("case record metadata is invalid");
  }
  const origin = new URL(raw.source_service_origin);
  if (origin.origin !== raw.source_service_origin || !["http:", "https:"].includes(origin.protocol)) {
    throw new ContractValidationError("case record service origin is invalid");
  }
  const accepted = asObject(raw.accepted_capability, "accepted capability snapshot");
  exactKeys(accepted, ["baseline_currents_hat", "case_id", "domain_certificate_id", "exact_anchor_id", "group_ids"], "accepted capability snapshot");
  if (
    accepted.case_id !== capability.case_id ||
    accepted.domain_certificate_id !== capability.domain_certificate_id ||
    accepted.exact_anchor_id !== capability.exact_anchor_id ||
    !Array.isArray(accepted.group_ids) || !sameArray(accepted.group_ids, capability.group_ids) ||
    !Array.isArray(accepted.baseline_currents_hat) || !sameArray(accepted.baseline_currents_hat, capability.baseline_currents_hat)
  ) {
    throw new ContractValidationError("case record capability differs from the accepted browser capability");
  }
  const requestRaw = asObject(raw.request, "case request");
  exactKeys(requestRaw, ["contract_version", "operation", "payload", "request_id"], "case request");
  const payloadRaw = asObject(requestRaw.payload, "case request payload");
  const operation = requestRaw.operation;
  exactKeys(
    payloadRaw,
    operation === "exact_geqdsk"
      ? ["delta_currents_hat", "domain_certificate_id", "exact_anchor_id", "physical_config"]
      : ["delta_currents_hat", "domain_certificate_id", "exact_anchor_id"],
    "case request payload",
  );
  const deltaRaw = asObject(payloadRaw.delta_currents_hat, "case request current deltas");
  exactKeys(deltaRaw, capability.group_ids, "case request current deltas");
  const request = requestRaw as unknown as ExactRequestV1 | ExactGEQDSKRequestV1;
  if (
    request.contract_version !== "1.0.0" ||
    !["exact", "exact_geqdsk"].includes(request.operation) ||
    typeof request.request_id !== "string" || request.request_id.length === 0 ||
    request.payload.domain_certificate_id !== capability.domain_certificate_id ||
    request.payload.exact_anchor_id !== capability.exact_anchor_id ||
    !sameArray(Object.keys(request.payload.delta_currents_hat), capability.group_ids)
  ) {
    throw new ContractValidationError("case request identity is invalid");
  }
  const deltas = capability.group_ids.map((group) => request.payload.delta_currents_hat[group]);
  if (deltas.some((item) => typeof item !== "number" || !Number.isFinite(item))) {
    throw new ContractValidationError("case request currents are invalid");
  }
  if (request.operation === "exact_geqdsk") {
    if (JSON.stringify(sortedJsonValue(request.payload.physical_config)) !== JSON.stringify(sortedJsonValue(acceptedGeqdskPreset.physical_config))) {
      throw new ContractValidationError("case request physical GEQDSK preset is not accepted");
    }
  }
  const job = asObject(raw.job, "case job");
  exactKeys(job, ["artifact_manifest_sha256", "id", "kind", "result_sha256"], "case job");
  if (
    typeof job.id !== "string" || job.id.length === 0 || job.kind !== request.operation ||
    typeof job.result_sha256 !== "string" || !SHA256.test(job.result_sha256) ||
    typeof job.artifact_manifest_sha256 !== "string" || !SHA256.test(job.artifact_manifest_sha256)
  ) {
    throw new ContractValidationError("case job identity is invalid");
  }
  const response = parseKernelResponse(raw.response);
  if (
    !response.success || response.operation !== request.operation ||
    (response.operation !== "exact" && response.operation !== "exact_geqdsk") ||
    response.request_id !== request.request_id ||
    response.artifact_manifest_sha256 !== job.artifact_manifest_sha256 ||
    !response.truth.is_equilibrium || !response.truth.geqdsk_export_allowed ||
    response.provenance.domain_certificate_id !== capability.domain_certificate_id ||
    response.provenance.exact_anchor_id !== capability.exact_anchor_id ||
    response.provenance.state_id !== response.data.state_id || !SHA256.test(response.data.state_id) ||
    response.data.case_id !== capability.case_id || !sameArray(response.data.group_ids, capability.group_ids)
  ) {
    throw new ContractValidationError("case response truth or identity is invalid");
  }
  const expectedCurrents = capability.baseline_currents_hat.map((item, index) => item + (deltas[index] as number));
  if (!sameArray(response.data.currents_hat, expectedCurrents)) {
    throw new ContractValidationError("case response currents differ from the request");
  }
  if (
    response.operation === "exact_geqdsk" &&
    (response.provenance.physical_config_sha256 !== acceptedGeqdskPreset.physical_config_sha256 ||
      !response.data.geqdsk.production_ready)
  ) {
    throw new ContractValidationError("case GEQDSK physical identity is invalid");
  }
  if (!Array.isArray(raw.artifacts) || raw.artifacts.length === 0 || raw.artifacts.length !== response.artifacts.length) {
    throw new ContractValidationError("case artifact list is missing or incomplete");
  }
  const artifacts = raw.artifacts.map((value, index) => {
    const item = asObject(value, `case artifact descriptor ${index}`);
    exactKeys(item, ["media_type", "relative_path", "sha256", "size_bytes"], `case artifact descriptor ${index}`);
    return item as unknown as ArtifactDescriptorV1;
  });
  if (new Set(artifacts.map((item) => item.relative_path)).size !== artifacts.length) {
    throw new ContractValidationError("case artifact descriptors contain duplicate paths");
  }
  for (const [index, item] of artifacts.entries()) {
    const expected = response.artifacts[index];
    if (expected === undefined || !sameDescriptor(item, expected)) {
      throw new ContractValidationError("case artifact descriptors differ from the Kernel response");
    }
    canonicalArtifactPath(item.relative_path);
  }
  return raw as unknown as CaseRecordV1;
}
