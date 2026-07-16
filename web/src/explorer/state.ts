import type {
  ExactSuccessV1,
  InteractiveCapabilityV1,
  PreviewSuccessV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
} from "@/api/types";
import { initialCurrentText, validateCurrents, type CurrentValidation } from "@/domain/currentDomain";

export interface PreviewState {
  phase: "idle" | "pending" | "ready" | "failed";
  revision: number;
  requestId: string | null;
  response: PreviewSuccessV1 | null;
  error: string | null;
}

export interface ExactRecord {
  revision: number;
  jobId: string;
  resultSha256: string | null;
  response: ExactSuccessV1;
}

export interface ExactState {
  requestId: string | null;
  revision: number | null;
  job: ServiceJobV1 | null;
  error: string | null;
  result: ExactRecord | null;
}

export interface ExplorerState {
  phase: "loading" | "ready" | "failed";
  capabilities: ServiceCapabilitiesV1 | null;
  capabilityError: string | null;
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
  currentText: {},
  validation: null,
  revision: 0,
  preview: { phase: "idle", revision: 0, requestId: null, response: null, error: null },
  exact: { requestId: null, revision: null, job: null, error: null, result: null },
};

export type ExplorerAction =
  | { type: "CAPABILITIES_READY"; capabilities: ServiceCapabilitiesV1 }
  | { type: "CAPABILITIES_FAILED"; error: string }
  | { type: "CURRENT_CHANGED"; id: string; value: string }
  | { type: "RESET_CURRENTS" }
  | { type: "PREVIEW_STARTED"; revision: number; requestId: string }
  | { type: "PREVIEW_READY"; revision: number; requestId: string; response: PreviewSuccessV1 }
  | { type: "PREVIEW_FAILED"; revision: number; requestId: string; error: string }
  | { type: "JOB_STARTED"; revision: number; requestId: string; job: ServiceJobV1 }
  | { type: "JOB_UPDATED"; job: ServiceJobV1 }
  | { type: "EXACT_READY"; revision: number; job: ServiceJobV1; response: ExactSuccessV1 }
  | { type: "EXACT_FAILED"; job: ServiceJobV1 | null; error: string };

function capabilityDomain(state: ExplorerState): InteractiveCapabilityV1 | null {
  return state.capabilities?.interactive ?? null;
}

export function explorerReducer(state: ExplorerState, action: ExplorerAction): ExplorerState {
  switch (action.type) {
    case "CAPABILITIES_READY": {
      const currentText = initialCurrentText(action.capabilities.interactive);
      return {
        ...state,
        phase: "ready",
        capabilities: action.capabilities,
        capabilityError: null,
        currentText,
        validation: validateCurrents(currentText, action.capabilities.interactive),
      };
    }
    case "CAPABILITIES_FAILED":
      return { ...state, phase: "failed", capabilityError: action.error };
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
        preview: { phase: "idle", revision, requestId: null, response: null, error: null },
        exact: { ...state.exact, error: null },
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
        preview: { phase: "idle", revision, requestId: null, response: null, error: null },
        exact: { ...state.exact, error: null },
      };
    }
    case "PREVIEW_STARTED":
      if (action.revision !== state.revision) return state;
      return { ...state, preview: { phase: "pending", revision: action.revision, requestId: action.requestId, response: null, error: null } };
    case "PREVIEW_READY":
      if (action.revision !== state.revision || action.requestId !== state.preview.requestId) return state;
      return { ...state, preview: { phase: "ready", revision: action.revision, requestId: action.requestId, response: action.response, error: null } };
    case "PREVIEW_FAILED":
      if (action.revision !== state.revision || action.requestId !== state.preview.requestId) return state;
      return { ...state, preview: { phase: "failed", revision: action.revision, requestId: action.requestId, response: null, error: action.error } };
    case "JOB_STARTED":
      return { ...state, exact: { ...state.exact, requestId: action.requestId, revision: action.revision, job: action.job, error: null } };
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
          error: null,
          result: { revision: action.revision, jobId: action.job.id, resultSha256: action.job.result_sha256, response: action.response },
        },
      };
    case "EXACT_FAILED":
      return { ...state, exact: { ...state.exact, job: action.job ?? state.exact.job, error: action.error } };
  }
}

export function isJobActive(job: ServiceJobV1 | null): job is ServiceJobV1 {
  return job !== null && ["queued", "running", "cancel_requested"].includes(job.state);
}

export function exactFromJob(job: ServiceJobV1, requestId: string): ExactSuccessV1 {
  if (job.state !== "succeeded" || job.result === null) {
    throw new Error("Exact job did not publish a result.");
  }
  const response = job.result;
  if (
    !response.success ||
    response.operation !== "exact" ||
    response.request_id !== requestId ||
    !response.truth.is_equilibrium ||
    !response.truth.geqdsk_export_allowed
  ) {
    throw new Error("Exact result truth or request identity is invalid.");
  }
  return response;
}
