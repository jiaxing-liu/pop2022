import type {
  ExactRequestV1,
  ExactSuccessV1,
  ExperimentalExactRequestV1,
  ExperimentalExactSuccessV1,
  InteractiveCapabilityV1,
  PreviewSuccessV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
} from "@/api/types";
import { ContractValidationError } from "@/api/errors";
import {
  domainFromCapability,
  initialCurrentText,
  validateCurrents,
  type CurrentDomainV1,
  type CurrentValidation,
} from "@/domain/currentDomain";

export interface PreviewState {
  phase: "idle" | "pending" | "ready" | "failed";
  revision: number;
  requestId: string | null;
  response: PreviewSuccessV1 | null;
  errorCode: string | null;
  error: string | null;
}

export interface ExactRecord {
  revision: number;
  jobId: string;
  resultSha256: string | null;
  response: ExactSuccessV1 | ExperimentalExactSuccessV1;
}

export interface ExactState {
  requestId: string | null;
  request: ExactRequestV1 | ExperimentalExactRequestV1 | null;
  revision: number | null;
  job: ServiceJobV1 | null;
  errorCode: string | null;
  error: string | null;
  result: ExactRecord | null;
}

export interface ExplorerState {
  phase: "loading" | "ready" | "failed";
  capabilities: ServiceCapabilitiesV1 | null;
  capabilityError: string | null;
  activeDomain: CurrentDomainV1 | null;
  currentText: Record<string, string>;
  validation: CurrentValidation | null;
  revision: number;
  preview: PreviewState;
  exact: ExactState;
}

export const initialExplorerState: ExplorerState = {
  phase: "loading",
  capabilities: null,
  capabilityError: null,
  activeDomain: null,
  currentText: {},
  validation: null,
  revision: 0,
  preview: { phase: "idle", revision: 0, requestId: null, response: null, errorCode: null, error: null },
  exact: { requestId: null, request: null, revision: null, job: null, errorCode: null, error: null, result: null },
};

export type ExplorerAction =
  | { type: "CAPABILITIES_READY"; capabilities: ServiceCapabilitiesV1 }
  | { type: "CAPABILITIES_FAILED"; error: string }
  | { type: "DOMAIN_CHANGED"; domain: CurrentDomainV1 | null }
  | { type: "CURRENT_CHANGED"; id: string; value: string }
  | { type: "RESTORE_CURRENTS"; values: Record<string, string> }
  | { type: "RESET_CURRENTS" }
  | { type: "PREVIEW_STARTED"; revision: number; requestId: string }
  | { type: "PREVIEW_READY"; revision: number; requestId: string; response: PreviewSuccessV1 }
  | { type: "PREVIEW_FAILED"; revision: number; requestId: string; code: string; error: string }
  | { type: "JOB_STARTED"; revision: number; request: ExactRequestV1 | ExperimentalExactRequestV1; job: ServiceJobV1 }
  | { type: "JOB_UPDATED"; job: ServiceJobV1 }
  | { type: "EXACT_READY"; revision: number; job: ServiceJobV1; response: ExactSuccessV1 | ExperimentalExactSuccessV1 }
  | { type: "EXACT_FAILED"; job: ServiceJobV1 | null; code: string; error: string };

function capabilityDomain(state: ExplorerState): CurrentDomainV1 | null {
  return state.activeDomain;
}

export function explorerReducer(state: ExplorerState, action: ExplorerAction): ExplorerState {
  switch (action.type) {
    case "CAPABILITIES_READY": {
      const activeDomain = domainFromCapability(action.capabilities.interactive);
      const currentText = initialCurrentText(activeDomain);
      return {
        ...state,
        phase: "ready",
        capabilities: action.capabilities,
        activeDomain,
        capabilityError: null,
        currentText,
        validation: validateCurrents(currentText, activeDomain),
      };
    }
    case "CAPABILITIES_FAILED":
      return { ...state, phase: "failed", capabilityError: action.error };
    case "DOMAIN_CHANGED": {
      const revision = state.revision + 1;
      if (action.domain === null) {
        return {
          ...state,
          activeDomain: null,
          currentText: {},
          validation: null,
          revision,
          preview: { phase: "idle", revision, requestId: null, response: null, errorCode: null, error: null },
          exact: { ...state.exact, errorCode: null, error: null },
        };
      }
      const currentText = initialCurrentText(action.domain);
      return {
        ...state,
        activeDomain: action.domain,
        currentText,
        validation: validateCurrents(currentText, action.domain),
        revision,
        preview: { phase: "idle", revision, requestId: null, response: null, errorCode: null, error: null },
        exact: { ...state.exact, errorCode: null, error: null },
      };
    }
    case "CURRENT_CHANGED": {
      const domain = capabilityDomain(state);
      if (domain === null) return state;
      const currentText = { ...state.currentText, [action.id]: action.value };
      const revision = state.revision + 1;
      return {
        ...state,
        currentText,
        revision,
        validation: validateCurrents(currentText, domain),
        preview: { phase: "idle", revision, requestId: null, response: null, errorCode: null, error: null },
        exact: { ...state.exact, errorCode: null, error: null },
      };
    }
    case "RESTORE_CURRENTS": {
      const domain = capabilityDomain(state);
      if (domain === null || !identicalArray(Object.keys(action.values), domain.group_ids)) return state;
      const revision = state.revision + 1;
      return {
        ...state,
        currentText: { ...action.values },
        revision,
        validation: validateCurrents(action.values, domain),
        preview: { phase: "idle", revision, requestId: null, response: null, errorCode: null, error: null },
        exact: { ...state.exact, errorCode: null, error: null },
      };
    }
    case "RESET_CURRENTS": {
      const domain = capabilityDomain(state);
      if (domain === null) return state;
      const currentText = initialCurrentText(domain);
      const revision = state.revision + 1;
      return {
        ...state,
        currentText,
        revision,
        validation: validateCurrents(currentText, domain),
        preview: { phase: "idle", revision, requestId: null, response: null, errorCode: null, error: null },
        exact: { ...state.exact, errorCode: null, error: null },
      };
    }
    case "PREVIEW_STARTED":
      if (action.revision !== state.revision) return state;
      return { ...state, preview: { phase: "pending", revision: action.revision, requestId: action.requestId, response: null, errorCode: null, error: null } };
    case "PREVIEW_READY":
      if (action.revision !== state.revision || action.requestId !== state.preview.requestId) return state;
      return { ...state, preview: { phase: "ready", revision: action.revision, requestId: action.requestId, response: action.response, errorCode: null, error: null } };
    case "PREVIEW_FAILED":
      if (action.revision !== state.revision || action.requestId !== state.preview.requestId) return state;
      return { ...state, preview: { phase: "failed", revision: action.revision, requestId: action.requestId, response: null, errorCode: action.code, error: action.error } };
    case "JOB_STARTED":
      return { ...state, exact: { ...state.exact, requestId: action.request.request_id, request: action.request, revision: action.revision, job: action.job, errorCode: null, error: null } };
    case "JOB_UPDATED":
      if (state.exact.job !== null && state.exact.job.id !== action.job.id) return state;
      return { ...state, exact: { ...state.exact, job: action.job } };
    case "EXACT_READY":
      if (state.exact.requestId !== action.response.request_id || state.exact.revision !== action.revision) return state;
      return {
        ...state,
        exact: {
          ...state.exact,
          job: action.job,
          errorCode: null,
          error: null,
          result: { revision: action.revision, jobId: action.job.id, resultSha256: action.job.result_sha256, response: action.response },
        },
      };
    case "EXACT_FAILED":
      return { ...state, exact: { ...state.exact, job: action.job ?? state.exact.job, errorCode: action.code, error: action.error } };
  }
}

export function isJobActive(job: ServiceJobV1 | null): job is ServiceJobV1 {
  return job !== null && ["queued", "running", "cancel_requested"].includes(job.state);
}

function identicalArray<T>(actual: readonly T[], expected: readonly T[]): boolean {
  return actual.length === expected.length && actual.every((item, index) => item === expected[index]);
}

export function exactFromJob(
  job: ServiceJobV1,
  request: ExactRequestV1,
  capability: InteractiveCapabilityV1,
): ExactSuccessV1 {
  if (
    job.kind !== "exact" ||
    job.state !== "succeeded" ||
    job.result === null ||
    job.result_sha256 === null ||
    !/^[0-9a-f]{64}$/.test(job.result_sha256) ||
    job.artifact_manifest_sha256 === null ||
    !/^[0-9a-f]{64}$/.test(job.artifact_manifest_sha256)
  ) {
    throw new ContractValidationError("Exact job identity or result SHA-256 is invalid.");
  }
  const response = job.result;
  const deltaGroups = Object.keys(request.payload.delta_currents_hat);
  const deltas = capability.group_ids.map((group) => request.payload.delta_currents_hat[group]);
  const expectedCurrents = capability.baseline_currents_hat.map(
    (baseline, index) => baseline + (deltas[index] as number),
  );
  if (
    !response.success ||
    response.operation !== "exact" ||
    response.request_id !== request.request_id ||
    !response.truth.is_equilibrium ||
    !response.truth.geqdsk_export_allowed ||
    response.artifact_manifest_sha256 !== job.artifact_manifest_sha256 ||
    response.artifacts.length === 0 ||
    new Set(response.artifacts.map((item) => item.relative_path)).size !== response.artifacts.length ||
    request.payload.domain_certificate_id !== capability.domain_certificate_id ||
    request.payload.exact_anchor_id !== capability.exact_anchor_id ||
    !identicalArray(deltaGroups, capability.group_ids) ||
    deltas.some((delta) => typeof delta !== "number" || !Number.isFinite(delta)) ||
    response.provenance.domain_certificate_id !== request.payload.domain_certificate_id ||
    response.provenance.exact_anchor_id !== request.payload.exact_anchor_id ||
    response.provenance.state_id !== response.data.state_id ||
    !/^[0-9a-f]{64}$/.test(response.data.state_id) ||
    response.data.case_id !== capability.case_id ||
    !identicalArray(response.data.group_ids, capability.group_ids) ||
    !identicalArray(response.data.currents_hat, expectedCurrents)
  ) {
    throw new ContractValidationError("Exact result truth, capability or request identity is invalid.");
  }
  return response;
}

export function experimentalExactFromJob(
  job: ServiceJobV1,
  request: ExperimentalExactRequestV1,
  domain: CurrentDomainV1,
): ExperimentalExactSuccessV1 {
  if (
    job.kind !== "experimental_exact" ||
    job.state !== "succeeded" ||
    job.result === null ||
    job.result_sha256 === null ||
    !/^[0-9a-f]{64}$/.test(job.result_sha256) ||
    job.artifact_manifest_sha256 === null ||
    !/^[0-9a-f]{64}$/.test(job.artifact_manifest_sha256)
  ) {
    throw new ContractValidationError("Experimental exact job identity or result SHA-256 is invalid.");
  }
  const response = job.result;
  const designGroups = [...new Set(request.payload.design.filaments.map((item) => item.group_id))];
  const groups = domain.group_ids;
  const deltas = groups.map((group) => request.payload.delta_currents_hat[group]);
  const expectedCurrents = domain.baseline_currents_hat.map(
    (baseline, index) => baseline + (deltas[index] as number),
  );
  if (
    !response.success ||
    response.operation !== "experimental_exact" ||
    response.request_id !== request.request_id ||
    !response.truth.is_equilibrium ||
    response.truth.geqdsk_export_allowed ||
    response.truth.qualification_status !== "experimental_unqualified" ||
    response.artifact_manifest_sha256 !== job.artifact_manifest_sha256 ||
    response.artifacts.length === 0 ||
    new Set(response.artifacts.map((item) => item.relative_path)).size !== response.artifacts.length ||
    designGroups.length !== groups.length ||
    designGroups.some((group) => !groups.includes(group)) ||
    !identicalArray(Object.keys(request.payload.delta_currents_hat), groups) ||
    deltas.some((delta) => typeof delta !== "number" || !Number.isFinite(delta)) ||
    response.provenance.case_id !== request.payload.design.preset_id ||
    response.provenance.qualification_status !== "experimental_unqualified" ||
    !/^[0-9a-f]{64}$/.test(response.provenance.input_sha256) ||
    !/^[0-9a-f]{64}$/.test(response.provenance.forward_anchor_id) ||
    !/^[0-9a-f]{64}$/.test(response.provenance.exact_anchor_id) ||
    response.provenance.bridge_status !== "success" ||
    response.provenance.state_id !== response.data.state_id ||
    !/^[0-9a-f]{64}$/.test(response.data.state_id) ||
    response.data.case_id !== request.payload.design.preset_id ||
    !identicalArray(response.data.group_ids, groups) ||
    !identicalArray(response.data.currents_hat, expectedCurrents)
  ) {
    throw new ContractValidationError("Experimental exact result truth, topology or request identity is invalid.");
  }
  return response;
}
