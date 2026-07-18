import { describe, expect, it } from "vitest";

import { parseCapabilities, parseKernelResponse } from "@/api/schema";
import {
  exactResponse,
  experimentalExactResponse,
  interactive,
  previewResponse,
  responseJacobian,
  serviceCapabilities,
} from "../fixtures";

describe("runtime contracts", () => {
  it("accepts complete preview and exact transport fixtures", () => {
    expect(parseKernelResponse(previewResponse()).operation).toBe("preview");
    expect(parseKernelResponse(exactResponse()).operation).toBe("exact");
    expect(parseKernelResponse(experimentalExactResponse(
      "experimental-schema-test",
      "symmetric_baseline",
      interactive.group_ids,
      interactive.baseline_currents_hat,
    )).operation).toBe("experimental_exact");
    expect(parseCapabilities(serviceCapabilities).interactive.group_ids).toHaveLength(7);
    expect(parseCapabilities(serviceCapabilities).target_design.presets).toHaveLength(4);
    expect(parseCapabilities(serviceCapabilities).target_design.experimental_geqdsk.template_physical_config_sha256)
      .toBe("7c16cad28d4fc31bb455ccb3431f760d35c68be772aed2f55cd98aa03062c890");

    const jacobian = previewResponse();
    jacobian.data.response_jacobian = structuredClone(responseJacobian);
    expect(parseKernelResponse(jacobian).operation).toBe("preview");
  });

  it("fails closed on truth, version and capability mutations", () => {
    const preview = structuredClone(previewResponse()) as unknown as Record<string, unknown>;
    preview.contract_version = "1.1.0";
    expect(() => parseKernelResponse(preview)).toThrow(/rejected/);

    const capabilities = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    capabilities.interactive.clipping_allowed = true;
    expect(() => parseCapabilities(capabilities)).toThrow(/clipping/);
    capabilities.interactive.clipping_allowed = false;
    capabilities.interactive.per_group_scale_hat.pop();
    expect(() => parseCapabilities(capabilities)).toThrow(/match group_ids/);

    const wellFormedForgery = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    wellFormedForgery.interactive.domain_certificate_id = "0".repeat(64);
    wellFormedForgery.interactive.exact_anchor_id = "1".repeat(64);
    wellFormedForgery.interactive.group_ids.reverse();
    wellFormedForgery.interactive.baseline_currents_hat.reverse();
    wellFormedForgery.interactive.per_group_scale_hat.reverse();
    expect(() => parseCapabilities(wellFormedForgery)).toThrow(/accepted scientific domain/);

    const staleCertificate = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    staleCertificate.interactive.baseline_currents_hat[0] += 1;
    expect(() => parseCapabilities(staleCertificate)).toThrow(/accepted scientific domain/);

    const badTargetTruth = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    badTargetTruth.target_design.truth.geqdsk_export_allowed = true;
    expect(() => parseCapabilities(badTargetTruth)).toThrow(/truth policy/);

    const badTargetTopology = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    badTargetTopology.target_design.presets[0].filaments[0].group_id = "unknown";
    expect(() => parseCapabilities(badTargetTopology)).toThrow(/group topology/);

    const badTargetMinimum = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    badTargetMinimum.target_design.presets[0].numerics.matching_point_count_min = 7;
    expect(() => parseCapabilities(badTargetMinimum)).toThrow(/matching numerics/);

    const badTargetConfig = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    badTargetConfig.target_design.experimental_geqdsk.defaults.grid_hat.NR += 2;
    expect(() => parseCapabilities(badTargetConfig)).toThrow(/tracked explicit preset/);

    const badTargetConfigHash = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
    badTargetConfigHash.target_design.experimental_geqdsk.template_physical_config_sha256 = "0".repeat(64);
    expect(() => parseCapabilities(badTargetConfigHash)).toThrow(/tracked explicit preset/);
  });

  it("rejects transposed, ragged and non-monotonic scientific transport grids", () => {
    const mutations: Array<(value: ReturnType<typeof previewResponse>) => void> = [
      (value) => { value.data.grid.shape.reverse(); },
      (value) => { value.data.grid.psi_preview_hat[0]?.pop(); },
      (value) => { value.data.grid.R_hat[1] = value.data.grid.R_hat[0] as number; },
      (value) => { value.data.group_ids.push("PF1_pair"); },
      (value) => { value.data.currents_hat.pop(); },
    ];
    for (const mutate of mutations) {
      const value = previewResponse();
      mutate(value);
      expect(() => parseKernelResponse(value)).toThrow();
    }
  });

  it("rejects malformed experimental scientific vectors and provenance", () => {
    const response = () => experimentalExactResponse(
      "experimental-schema-test",
      "symmetric_baseline",
      interactive.group_ids,
      interactive.baseline_currents_hat,
    );
    const mutations: Array<(value: ReturnType<typeof response>) => void> = [
      (value) => { value.data.grid.shape.reverse(); },
      (value) => { value.data.currents_hat.pop(); },
      (value) => { value.data.group_ids.push(value.data.group_ids[0]!); },
      (value) => { value.provenance.input_sha256 = "bad"; },
      (value) => { value.provenance.bridge_status = "failed" as "success"; },
    ];
    for (const mutate of mutations) {
      const value = response();
      mutate(value);
      expect(() => parseKernelResponse(value)).toThrow();
    }
  });
});
