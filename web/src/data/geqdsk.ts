import { ContractValidationError } from "@/api/errors";
import type {
  ExactGEQDSKRequestV1,
  ExactGEQDSKSuccessV1,
  ExactSuccessV1,
  InteractiveCapabilityV1,
  PhysicalConfigV1,
  ServiceJobV1,
} from "@/api/types";
import acceptedPreset from "@/generated/accepted-geqdsk-preset";
import { canonicalJsonBytes } from "./json";

export const acceptedPhysicalConfig = structuredClone(
  acceptedPreset.physical_config,
) as unknown as PhysicalConfigV1;
export const acceptedPhysicalConfigSha256 = acceptedPreset.physical_config_sha256;

function sameArray<T>(actual: readonly T[], expected: readonly T[]): boolean {
  return actual.length === expected.length && actual.every((item, index) => item === expected[index]);
}

export function makeExactGEQDSKRequest(
  requestId: string,
  capability: InteractiveCapabilityV1,
  deltas: Record<string, number>,
): ExactGEQDSKRequestV1 {
  if (
    !sameArray(Object.keys(deltas), capability.group_ids) ||
    capability.group_ids.some((group) => !Number.isFinite(deltas[group]))
  ) {
    throw new ContractValidationError("GEQDSK request PF group order or current values are invalid");
  }
  return {
    contract_version: "1.0.0",
    operation: "exact_geqdsk",
    request_id: requestId,
    payload: {
      domain_certificate_id: capability.domain_certificate_id,
      exact_anchor_id: capability.exact_anchor_id,
      delta_currents_hat: structuredClone(deltas),
      physical_config: structuredClone(acceptedPhysicalConfig),
    },
  };
}

export function exactGEQDSKFromJob(
  job: ServiceJobV1,
  request: ExactGEQDSKRequestV1,
  capability: InteractiveCapabilityV1,
  acceptedExact: ExactSuccessV1,
): ExactGEQDSKSuccessV1 {
  if (
    job.kind !== "exact_geqdsk" || job.state !== "succeeded" ||
    job.result_sha256 === null || !/^[0-9a-f]{64}$/.test(job.result_sha256) ||
    job.artifact_manifest_sha256 === null || !/^[0-9a-f]{64}$/.test(job.artifact_manifest_sha256) ||
    job.result === null || !job.result.success || job.result.operation !== "exact_geqdsk"
  ) {
    throw new ContractValidationError("exact GEQDSK job identity is invalid");
  }
  const response = job.result;
  const configActual = canonicalJsonBytes(request.payload.physical_config);
  const configAccepted = canonicalJsonBytes(acceptedPhysicalConfig);
  const gfile = response.artifacts.find((item) => item.relative_path === "geqdsk/gfile");
  const deltaKeys = Object.keys(request.payload.delta_currents_hat);
  const deltas = capability.group_ids.map((group) => request.payload.delta_currents_hat[group]);
  const expectedCurrents = capability.baseline_currents_hat.map(
    (baseline, index) => baseline + (deltas[index] as number),
  );
  if (
    request.request_id !== response.request_id ||
    request.payload.domain_certificate_id !== capability.domain_certificate_id ||
    request.payload.exact_anchor_id !== capability.exact_anchor_id ||
    !sameArray(deltaKeys, capability.group_ids) ||
    deltas.some((item) => typeof item !== "number" || !Number.isFinite(item)) ||
    configActual.length !== configAccepted.length || configActual.some((item, index) => item !== configAccepted[index]) ||
    response.provenance.domain_certificate_id !== capability.domain_certificate_id ||
    response.provenance.exact_anchor_id !== capability.exact_anchor_id ||
    response.provenance.physical_config_sha256 !== acceptedPhysicalConfigSha256 ||
    response.provenance.state_id !== response.data.state_id ||
    response.data.state_id !== acceptedExact.data.state_id ||
    !sameArray(response.data.group_ids, capability.group_ids) ||
    !sameArray(response.data.currents_hat, expectedCurrents) ||
    !sameArray(response.data.currents_hat, acceptedExact.data.currents_hat) ||
    response.artifact_manifest_sha256 !== job.artifact_manifest_sha256 ||
    response.artifacts.length === 0 ||
    new Set(response.artifacts.map((item) => item.relative_path)).size !== response.artifacts.length ||
    !response.data.geqdsk.production_ready ||
    gfile === undefined || gfile.sha256 !== response.data.geqdsk.gfile_sha256
  ) {
    throw new ContractValidationError("GEQDSK result differs from the visible exact state or accepted physical preset");
  }
  return response;
}
