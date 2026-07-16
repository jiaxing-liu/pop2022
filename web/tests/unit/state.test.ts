import { describe, expect, it } from "vitest";

import { exactFromJob, explorerReducer, initialExplorerState } from "@/explorer/state";
import { job, previewResponse, serviceCapabilities } from "../fixtures";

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
    state = explorerReducer(state, { type: "JOB_STARTED", revision: 0, requestId: "exact-test", job: job("queued") });
    state = explorerReducer(state, { type: "EXACT_READY", revision: 0, job: finished, response: exactFromJob(finished, "exact-test") });
    expect(state.exact.result?.revision).toBe(state.revision);
    state = explorerReducer(state, { type: "CURRENT_CHANGED", id: "PF2_pair", value: "40.00000001" });
    expect(state.exact.result?.revision).not.toBe(state.revision);
    expect(state.exact.result?.response.truth.is_equilibrium).toBe(true);
  });

  it("rejects preview truth and mismatched exact request identity", () => {
    const finished = job("succeeded", "different-id");
    expect(() => exactFromJob(finished, "exact-test")).toThrow(/identity/);
    const forged = job("succeeded");
    forged.result = previewResponse("exact-test");
    expect(() => exactFromJob(forged, "exact-test")).toThrow(/truth/);
  });
});
