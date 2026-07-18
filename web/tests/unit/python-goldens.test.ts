import { describe, expect, it } from "vitest";

import capabilitiesGolden from "../../../reference/expected_outputs/kernel_v1_2_0/capabilities.golden.json";
import certificateFailureGolden from "../../../reference/expected_outputs/kernel_v1_2_0/certificate-mismatch.golden.json";
import exactGolden from "../../../reference/expected_outputs/kernel_v1_2_0/exact-zero.golden.json";
import previewGolden from "../../../reference/expected_outputs/kernel_v1_2_0/preview-zero.golden.json";
import versionFailureGolden from "../../../reference/expected_outputs/kernel_v1_2_0/version-mismatch.golden.json";
import { parseKernelResponse } from "@/api/schema";

describe("Python-generated Kernel golden evidence", () => {
  it("validates Python semantic goldens after restoring non-scientific transport fields", () => {
    const fullEnvelope = <T extends object>(golden: T) => ({
      ...golden,
      kernel_version: "1.2.0",
      artifacts: "artifacts" in golden ? golden.artifacts : [],
      artifact_manifest_sha256: null,
      elapsed_time_s: 0,
    });
    expect(parseKernelResponse(fullEnvelope(capabilitiesGolden)).operation).toBe("capabilities");
    expect(parseKernelResponse(fullEnvelope(certificateFailureGolden)).status).toBe("certificate_mismatch");
    expect(parseKernelResponse(fullEnvelope(versionFailureGolden)).status).toBe("unsupported_contract_version");
  });

  it("freezes truth, conventions and ten non-square Z-R samples", () => {
    expect(previewGolden.truth).toEqual({
      geqdsk_export_allowed: false,
      is_equilibrium: false,
      qualification_status: "non_equilibrium_preview",
    });
    expect(exactGolden.truth).toEqual({
      geqdsk_export_allowed: true,
      is_equilibrium: true,
      qualification_status: "qualified_local_v1",
    });
    expect(previewGolden.conventions).toEqual(exactGolden.conventions);
    expect(previewGolden.conventions.cocos).toBe(3);
    expect(previewGolden.conventions.two_pi).toBe(
      "no_extra_2pi; psi_is_poloidal_flux_per_radian",
    );

    const grid = previewGolden.data.grid;
    const [nz, nr] = grid.shape as [number, number];
    const sampleIndices = grid.sample_indices_ZR as Array<[number, number]>;
    expect(grid.axis_order).toEqual(["Z", "R"]);
    expect(grid.shape).toEqual([131, 129]);
    expect(sampleIndices).toHaveLength(10);
    expect(new Set(sampleIndices.map(([z, r]) => `${z}:${r}`)).size).toBe(10);
    expect(sampleIndices).toContainEqual([130, 0]);
    for (const [z, r] of sampleIndices) {
      expect(z).toBeGreaterThanOrEqual(0);
      expect(z).toBeLessThan(nz);
      expect(r).toBeGreaterThanOrEqual(0);
      expect(r).toBeLessThan(nr);
    }
    for (const samples of Object.values(grid.field_samples)) {
      expect(samples).toHaveLength(10);
      expect(samples.every(Number.isFinite)).toBe(true);
    }

    // Swapping Z/R makes the accepted Z=130 sample an invalid R index for NR=129.
    expect(sampleIndices.some(([z]) => z >= nr)).toBe(true);
  });
});
