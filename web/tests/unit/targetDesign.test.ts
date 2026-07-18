import { describe, expect, it } from "vitest";

import {
  addCoil,
  currentGroupIds,
  draftFromPreset,
  forwardFromJob,
  makeForwardRequest,
  makeExperimentalExactRequest,
  matchingPointCountMinimum,
  physicalExportDefaults,
  physicalExportWithMode,
  validatePhysicalExport,
  validateTargetDesign,
  removeCoil,
} from "@/domain/targetDesign";
import { targetTruthFor } from "@/explorer/TargetDesignPage";
import { forwardJob, forwardResponse, serviceCapabilities, targetDesign } from "../fixtures";

describe("target-design boundary", () => {
  it("builds only the compact editable request from a trusted preset", () => {
    const preset = targetDesign.presets[0]!;
    const draft = draftFromPreset(preset);
    const validation = validateTargetDesign(draft, preset, targetDesign);
    const request = makeForwardRequest("forward-target-test", draft, targetDesign);

    expect(validation).toEqual({ valid: true, errors: [] });
    expect(request.operation).toBe("forward");
    expect(request.payload.design.preset_sha256).toBe(preset.preset_sha256);
    expect(request.payload.design.filaments).toHaveLength(14);
    expect(request.payload.design).not.toHaveProperty("output_grid");
    expect(request.payload.design).not.toHaveProperty("solver");
    expect(request.payload.design).not.toHaveProperty("current_groups");
    expect(request.payload.numerics).toEqual({
      matching_point_count: preset.numerics.matching_point_count,
      matching_eta: preset.numerics.matching_eta,
    });
  });

  it("publishes bounded square or overdetermined matching controls", () => {
    const preset = targetDesign.presets[0]!;
    const draft = draftFromPreset(preset);
    draft.matching_point_count = 200;
    draft.matching_eta = 1e-3;
    expect(validateTargetDesign(draft, preset, targetDesign)).toEqual({ valid: true, errors: [] });
    expect(makeForwardRequest("forward-matching-controls", draft, targetDesign).payload.numerics).toEqual({
      matching_point_count: 200,
      matching_eta: 1e-3,
    });

    draft.matching_point_count = preset.numerics.matching_point_count_min - 1;
    expect(validateTargetDesign(draft, preset, targetDesign).errors.join(" ")).toMatch(/Matching-point count/);
    draft.matching_point_count = preset.numerics.matching_point_count_min;
    draft.matching_eta = 0.123;
    expect(validateTargetDesign(draft, preset, targetDesign).errors.join(" ")).toMatch(/Matching eta/);

    const asymmetric = targetDesign.presets.find(
      (item) => item.preset_id === "asymmetric_baseline",
    )!;
    expect(asymmetric.numerics.matching_point_count_min).toBe(
      asymmetric.current_group_ids.length,
    );
    const asymmetricDraft = draftFromPreset(asymmetric);
    asymmetricDraft.matching_point_count = asymmetric.current_group_ids.length;
    expect(validateTargetDesign(asymmetricDraft, asymmetric, targetDesign)).toEqual({ valid: true, errors: [] });
  });

  it("adds and removes complete mirrored pairs and independent filaments", () => {
    const symmetric = targetDesign.presets[0]!;
    const symmetricDraft = draftFromPreset(symmetric);
    const initialGroups = currentGroupIds(symmetricDraft);
    addCoil(symmetricDraft, symmetric.symmetry);
    expect(currentGroupIds(symmetricDraft)).toHaveLength(initialGroups.length + 1);
    const addedGroup = currentGroupIds(symmetricDraft).at(-1)!;
    expect(symmetricDraft.filaments.filter((item) => item.group_id === addedGroup)).toHaveLength(2);
    expect(validateTargetDesign(symmetricDraft, symmetric, targetDesign)).toEqual({ valid: true, errors: [] });
    removeCoil(symmetricDraft, symmetric.symmetry, addedGroup);
    expect(currentGroupIds(symmetricDraft)).toEqual(initialGroups);

    const asymmetric = targetDesign.presets.find((item) => item.preset_id === "asymmetric_baseline")!;
    const asymmetricDraft = draftFromPreset(asymmetric);
    addCoil(asymmetricDraft, asymmetric.symmetry);
    const independent = asymmetricDraft.filaments.at(-1)!;
    expect(independent.group_id).toBe(independent.id);
    expect(matchingPointCountMinimum(asymmetricDraft, asymmetric.symmetry)).toBe(
      currentGroupIds(asymmetricDraft).length,
    );
    expect(validateTargetDesign(asymmetricDraft, asymmetric, targetDesign)).toEqual({ valid: true, errors: [] });
  });

  it("accepts deterministic Kernel ordering after an old coil number is removed and re-added", () => {
    const preset = targetDesign.presets[0]!;
    const draft = draftFromPreset(preset);
    removeCoil(draft, preset.symmetry, "PF3_pair");
    addCoil(draft, preset.symmetry);
    expect(currentGroupIds(draft).at(-1)).toBe("PF3_pair");
    const request = makeForwardRequest("readded-order", draft, targetDesign);
    const finished = forwardJob("succeeded", request.request_id);
    const response = finished.result;
    if (!response?.success || response.operation !== "forward") {
      throw new Error("forward fixture did not produce a forward success");
    }
    const canonical = [...preset.current_group_ids];
    response.data.response_baseline.group_ids = canonical;
    response.data.response_baseline.baseline_currents_hat = canonical.map(
      (group) => response.data.pf_currents_hat[group]!,
    );
    response.data.response_baseline.per_group_scale_hat = canonical.map(() => 0.1);
    expect(forwardFromJob(finished, request, preset).data.response_baseline.group_ids)
      .toEqual(canonical);
  });

  it("rejects orphan mirrored filaments and binds experimental current groups", () => {
    const preset = targetDesign.presets[0]!;
    const draft = draftFromPreset(preset);
    draft.filaments.pop();
    expect(validateTargetDesign(draft, preset, targetDesign).errors.join(" ")).toMatch(/mirrored PF/);

    const valid = draftFromPreset(preset);
    const groups = currentGroupIds(valid);
    const request = makeExperimentalExactRequest(
      "experimental-target-test",
      valid,
      Object.fromEntries(groups.map((group) => [group, 0.5])),
    );
    expect(request.operation).toBe("experimental_exact");
    expect(Object.keys(request.payload.delta_currents_hat)).toEqual(groups);
    expect(request.payload.design.filaments).toEqual(valid.filaments);
  });

  it("keeps both physical scale modes explicit in the forward request", () => {
    const preset = targetDesign.presets[0]!;
    const modeA = physicalExportDefaults(targetDesign);
    expect(validatePhysicalExport(modeA, targetDesign)).toEqual({ valid: true, errors: [] });
    expect(makeForwardRequest("mode-a", draftFromPreset(preset), targetDesign, modeA).payload.export.physical_export).toEqual(modeA);

    const modeB = physicalExportWithMode(modeA, targetDesign, "target_plasma_current");
    expect(modeB.reference_magnetic_field_t).toBeNull();
    expect(modeB.target_plasma_current_a).toBe(targetDesign.experimental_geqdsk.target_current_default_a);
    expect(validatePhysicalExport(modeB, targetDesign)).toEqual({ valid: true, errors: [] });
    expect(makeForwardRequest("mode-b", draftFromPreset(preset), targetDesign, modeB).payload.export.physical_export).toEqual(modeB);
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
    const request = makeForwardRequest(
      "forward-target-test",
      draftFromPreset(preset),
      targetDesign,
    );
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

  it("treats current-group membership as identity, never JSON object order", () => {
    const preset = targetDesign.presets.find(
      (item) => item.preset_id === "asymmetric_baseline",
    )!;
    const request = makeForwardRequest(
      "forward-asymmetric-order-test",
      draftFromPreset(preset),
      targetDesign,
    );
    const completed = forwardJob(
      "succeeded",
      request.request_id,
      preset.preset_id,
    );

    const completedResult = completed.result;
    if (!completedResult?.success || completedResult.operation !== "forward") {
      throw new Error("forward fixture did not produce a forward success");
    }
    expect(Object.keys(completedResult.data.pf_currents_hat)).not.toEqual(
      preset.current_group_ids,
    );
    expect(forwardFromJob(completed, request, preset).data.case_id).toBe(
      "asymmetric_baseline",
    );

    const missing = structuredClone(completed);
    if (missing.result?.success && missing.result.operation === "forward") {
      delete missing.result.data.pf_currents_hat[preset.current_group_ids[0]!];
    }
    expect(() => forwardFromJob(missing, request, preset)).toThrow(/case|topology/);

    const extra = structuredClone(completed);
    if (extra.result?.success && extra.result.operation === "forward") {
      extra.result.data.pf_currents_hat.untrusted_group = 1;
    }
    expect(() => forwardFromJob(extra, request, preset)).toThrow(/case|topology/);
  });

  it("binds optional experimental GEQDSK artifacts to the opted-in request", () => {
    const preset = targetDesign.presets[0]!;
    const request = makeForwardRequest(
      "forward-experimental-geqdsk-test",
      draftFromPreset(preset),
      targetDesign,
      physicalExportDefaults(targetDesign),
    );
    const completed = forwardJob(
      "succeeded",
      request.request_id,
      preset.preset_id,
      true,
    );

    expect(request.payload.export).toEqual({
      experimental_geqdsk: true,
      physical_export: targetDesign.experimental_geqdsk.defaults,
    });
    expect(
      forwardFromJob(completed, request, preset).artifacts.some(
        (artifact) => artifact.relative_path === "experimental_geqdsk/gfile",
      ),
    ).toBe(true);

    const wrongConfigIdentity = structuredClone(completed);
    if (wrongConfigIdentity.result?.success && wrongConfigIdentity.result.operation === "forward") {
      wrongConfigIdentity.result.provenance.physical_config_sha256 = "0".repeat(64);
    }
    expect(() => forwardFromJob(wrongConfigIdentity, request, preset)).toThrow(/case|identity/);

    const missing = structuredClone(completed);
    if (missing.result?.success && missing.result.operation === "forward") {
      missing.result.artifacts = missing.result.artifacts.filter(
        (artifact) => artifact.relative_path !== "experimental_geqdsk/gfile",
      ) as typeof missing.result.artifacts;
    }
    expect(() => forwardFromJob(missing, request, preset)).toThrow(/artifact|identity/);

    const unexpected = structuredClone(completed);
    if (unexpected.result?.success && unexpected.result.operation === "forward") {
      const artifacts = unexpected.result.artifacts as unknown as Array<{
        relative_path: string;
        media_type: string;
        size_bytes: number;
        sha256: string;
      }>;
      artifacts.push({
        relative_path: "experimental_geqdsk/unreviewed.txt",
        media_type: "text/plain",
        size_bytes: 1,
        sha256: "f".repeat(64),
      });
    }
    expect(() => forwardFromJob(unexpected, request, preset)).toThrow(/artifact|identity/);

    const missingCurrents = structuredClone(completed);
    if (missingCurrents.result?.success && missingCurrents.result.operation === "forward") {
      missingCurrents.result.artifacts = missingCurrents.result.artifacts.filter(
        (artifact) => artifact.relative_path !== "forward/coil_currents.csv",
      ) as typeof missingCurrents.result.artifacts;
    }
    expect(() => forwardFromJob(missingCurrents, request, preset)).toThrow(/artifact|identity/);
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
