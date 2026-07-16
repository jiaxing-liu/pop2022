import { describe, expect, it } from "vitest";

import {
  draftFromPreset,
  forwardFromJob,
  makeForwardRequest,
  validateTargetDesign,
} from "@/domain/targetDesign";
import { targetTruthFor } from "@/explorer/TargetDesignPage";
import { forwardJob, forwardResponse, serviceCapabilities, targetDesign } from "../fixtures";

describe("target-design boundary", () => {
  it("builds only the compact editable request from a trusted preset", () => {
    const preset = targetDesign.presets[0]!;
    const draft = draftFromPreset(preset);
    const validation = validateTargetDesign(draft, preset, targetDesign);
    const request = makeForwardRequest("forward-target-test", draft);

    expect(validation).toEqual({ valid: true, errors: [] });
    expect(request.operation).toBe("forward");
    expect(request.payload.design.preset_sha256).toBe(preset.preset_sha256);
    expect(request.payload.design.filaments).toHaveLength(14);
    expect(request.payload.design).not.toHaveProperty("output_grid");
    expect(request.payload.design).not.toHaveProperty("solver");
    expect(request.payload.design).not.toHaveProperty("current_groups");
  });

  it("rejects symmetry, protected-envelope and topology mutations", () => {
    const preset = targetDesign.presets[0]!;

    const asymmetric = draftFromPreset(preset);
    asymmetric.x_points[1]!.R_hat += 0.01;
    expect(validateTargetDesign(asymmetric, preset, targetDesign).errors.join(" ")).toMatch(/mirrored X/);

    const envelope = draftFromPreset(preset);
    Object.assign(envelope.filaments[0]!, { R_hat: 1, Z_hat: 0.1 });
    expect(validateTargetDesign(envelope, preset, targetDesign).errors.join(" ")).toMatch(/protected plasma/);

    const topology = draftFromPreset(preset);
    topology.filaments[0]!.id = "PF2U";
    expect(validateTargetDesign(topology, preset, targetDesign).errors.join(" ")).toMatch(/topology/);
  });

  it("accepts only a successful forward result bound to request, case and artifacts", () => {
    const preset = targetDesign.presets[0]!;
    const request = makeForwardRequest("forward-target-test", draftFromPreset(preset));
    const completed = forwardJob("succeeded", request.request_id);

    expect(forwardFromJob(completed, request, preset).data.case_id).toBe(preset.preset_id);

    const wrongTruth = structuredClone(completed);
    if (wrongTruth.result?.success && wrongTruth.result.operation === "forward") {
      (wrongTruth.result.truth as { geqdsk_export_allowed: boolean }).geqdsk_export_allowed = true;
    }
    expect(() => forwardFromJob(wrongTruth, request, preset)).toThrow(/truth/);

    const wrongCase = structuredClone(completed);
    if (wrongCase.result?.success && wrongCase.result.operation === "forward") {
      wrongCase.result.data.case_id = "other";
    }
    expect(() => forwardFromJob(wrongCase, request, preset)).toThrow(/case|topology/);
  });

  it("makes a Kernel warning dominant over the success presentation", () => {
    const result = forwardResponse("warning-target-test");
    result.status = "success_with_warnings";
    result.warnings = ["PF matching condition number exceeds the preferred review threshold."];

    const truth = targetTruthFor(
      serviceCapabilities,
      null,
      [],
      null,
      result,
      false,
      null,
    );

    expect(truth.tone).toBe("warning");
    expect(truth.title).toMatch(/Review/);
    expect(truth.detail).toContain("condition number");
  });
});
