import { describe, expect, it } from "vitest";

import { domainFromCapability, individualRange, initialCurrentText, validateCurrents } from "@/domain/currentDomain";
import { interactive } from "../fixtures";

describe("qualified current domain", () => {
  const domain = domainFromCapability(interactive);

  it("accepts the anchor and retains every signed value", () => {
    const result = validateCurrents(initialCurrentText(domain), domain);
    expect(result.valid).toBe(true);
    expect(result.qualified).toBe(true);
    expect(result.tier).toBe("qualified");
    expect(result.normalizedNorm).toBe(0);
    expect(result.values.PF1_pair).toBe(interactive.baseline_currents_hat[0]);
    expect(result.values.PF4_pair).toBe(interactive.baseline_currents_hat[3]);
  });

  it("keeps the exact ellipsoid boundary qualified and routes larger inputs to experimental exact", () => {
    const text = initialCurrentText(domain);
    text.PF3_pair = String((interactive.baseline_currents_hat[2] as number) + interactive.normalized_radius * (interactive.per_group_scale_hat[2] as number));
    const boundary = validateCurrents(text, domain);
    expect(boundary.valid).toBe(true);
    expect(boundary.qualified).toBe(true);
    expect(boundary.normalizedNorm).toBeCloseTo(0.02, 9);

    text.PF3_pair = String((interactive.baseline_currents_hat[2] as number) + 1.01 * interactive.normalized_radius * (interactive.per_group_scale_hat[2] as number));
    const outside = validateCurrents(text, domain);
    expect(outside.valid).toBe(true);
    expect(outside.qualified).toBe(false);
    expect(outside.tier).toBe("experimental");
    expect(outside.domainError).toBeNull();
    expect(outside.values.PF3_pair).toBe(Number(text.PF3_pair));
  });

  it("matches the Python membership roundoff bound for large signed totals", () => {
    const text = initialCurrentText(domain);
    const roundoffBound = Math.hypot(...interactive.group_ids.map((_, index) => (
      8 * Number.EPSILON * Math.max(
        1,
        Math.abs(interactive.baseline_currents_hat[index] as number),
      ) / (interactive.per_group_scale_hat[index] as number)
    )));
    const baseline = interactive.baseline_currents_hat[0] as number;
    const scale = interactive.per_group_scale_hat[0] as number;
    text.PF1_pair = (baseline + scale * (
      interactive.normalized_radius + 0.5 * roundoffBound
    )).toPrecision(17);
    const boundary = validateCurrents(text, domain);

    expect(boundary.normalizedNorm).toBeGreaterThan(interactive.normalized_radius);
    expect(boundary.valid).toBe(true);
    expect(boundary.qualified).toBe(true);

    text.PF1_pair = (baseline + scale * (
      interactive.normalized_radius + 2 * roundoffBound
    )).toPrecision(17);
    const outside = validateCurrents(text, domain);
    expect(outside.valid).toBe(true);
    expect(outside.qualified).toBe(false);
    expect(outside.values.PF1_pair).toBe(Number(text.PF1_pair));
  });

  it("uses the coupled norm to label qualification without blocking exploration", () => {
    const text = initialCurrentText(domain);
    for (const index of [0, 1]) {
      const id = interactive.group_ids[index] as string;
      text[id] = String((interactive.baseline_currents_hat[index] as number) + 0.015 * (interactive.per_group_scale_hat[index] as number));
    }
    const result = validateCurrents(text, domain);
    expect(result.normalizedNorm).toBeCloseTo(Math.sqrt(2) * 0.015, 8);
    expect(result.valid).toBe(true);
    expect(result.qualified).toBe(false);
    expect(result.tier).toBe("experimental");
  });

  it("publishes a practically useful slider span while preserving typed admission bounds", () => {
    domain.group_ids.forEach((_, index) => {
      const [minimum, maximum] = individualRange(domain, index);
      const baseline = domain.baseline_currents_hat[index] as number;
      const scale = domain.per_group_scale_hat[index] as number;
      const halfRange = (maximum - minimum) / 2;
      const tolerance = 16 * Number.EPSILON * Math.max(1, Math.abs(baseline), halfRange);
      expect(halfRange + tolerance).toBeGreaterThanOrEqual(10 * scale);
      expect(halfRange + tolerance).toBeGreaterThanOrEqual(0.1 * Math.abs(baseline));
      expect(halfRange + tolerance).toBeGreaterThanOrEqual(0.01);
    });

    const text = initialCurrentText(domain);
    const id = domain.group_ids[0] as string;
    text[id] = String((domain.baseline_currents_hat[0] as number) + 1000.01);
    expect(validateCurrents(text, domain).valid).toBe(false);
  });
});
