import { describe, expect, it } from "vitest";

import { exactFromJob, explorerReducer, initialExplorerState } from "@/explorer/state";
import { exactRequest, interactive, job, previewResponse, serviceCapabilities } from "../fixtures";

describe("Explorer state machine", () => {
  it("rejects a reordered preview response for an older input revision", () => {
    let state = explorerReducer(initialExplorerState, { type: "CAPABILITIES_READY", capabilities: serviceCapabilities });
    state = explorerReducer(state, { type: "PREVIEW_STARTED", revision: 0, requestId: "preview-old" });
    state = explorerReducer(state, { type: "CURRENT_CHANGED", id: "PF1_pair", value: "-10.00000001" });
    state = explorerReducer(state, { type: "PREVIEW_STARTED", revision: 1, requestId: "preview-new" });
    state = explorerReducer(state, { type: "PREVIEW_READY", revision: 0, requestId: "preview-old", response: previewResponse("preview-old") });
    expect(state.preview.phase).toBe("pending");
    expect(state.preview.requestId).toBe("preview-new");
    expect(state.preview.response).toBeNull();
  });

  it("marks a qualified result stale when inputs change", () => {
    let state = explorerReducer(initialExplorerState, { type: "CAPABILITIES_READY", capabilities: serviceCapabilities });
    const finished = job("succeeded");
    const request = exactRequest();
    state = explorerReducer(state, { type: "JOB_STARTED", revision: 0, request, job: job("queued") });
    state = explorerReducer(state, { type: "EXACT_READY", revision: 0, job: finished, response: exactFromJob(finished, request, interactive) });
    expect(state.exact.result?.revision).toBe(state.revision);
    state = explorerReducer(state, { type: "CURRENT_CHANGED", id: "PF2_pair", value: "40.00000001" });
    expect(state.exact.result?.revision).not.toBe(state.revision);
    expect(state.exact.result?.response.truth.is_equilibrium).toBe(true);
  });

  it("rejects preview truth and mismatched exact request identity", () => {
    const finished = job("succeeded", "different-id");
    expect(() => exactFromJob(finished, exactRequest(), interactive)).toThrow(/identity/);
    const forged = job("succeeded");
    forged.result = previewResponse("exact-test");
    expect(() => exactFromJob(forged, exactRequest(), interactive)).toThrow(/truth/);
  });

  it("rejects forged exact job, state and result identities before render", () => {
    const wrongKind = job("succeeded");
    wrongKind.kind = "exact_geqdsk";
    expect(() => exactFromJob(wrongKind, exactRequest(), interactive)).toThrow(/job identity/);

    const invalidHash = job("succeeded");
    invalidHash.result_sha256 = "not-a-sha";
    expect(() => exactFromJob(invalidHash, exactRequest(), interactive)).toThrow(/SHA-256/);

    const mismatchedState = job("succeeded");
    if (mismatchedState.result?.success && mismatchedState.result.operation === "exact") {
      mismatchedState.result.provenance.state_id = "3".repeat(64);
    }
    expect(() => exactFromJob(mismatchedState, exactRequest(), interactive)).toThrow(/identity/);

    const wrongCertificate = job("succeeded");
    if (wrongCertificate.result?.success && wrongCertificate.result.operation === "exact") {
      wrongCertificate.result.provenance.domain_certificate_id = "0".repeat(64);
    }
    expect(() => exactFromJob(wrongCertificate, exactRequest(), interactive)).toThrow(/identity/);
  });
});
