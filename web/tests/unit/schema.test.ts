import { describe, expect, it } from "vitest";

import { parseCapabilities, parseKernelResponse } from "@/api/schema";
import { exactResponse, previewResponse, serviceCapabilities } from "../fixtures";

describe("runtime contracts", () => {
  it("accepts complete preview and exact transport fixtures", () => {
    expect(parseKernelResponse(previewResponse()).operation).toBe("preview");
    expect(parseKernelResponse(exactResponse()).operation).toBe("exact");
    expect(parseCapabilities(serviceCapabilities).interactive.group_ids).toHaveLength(7);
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
  });
});
