import { describe, expect, it } from "vitest";

import { initialCurrentText, validateCurrents } from "@/domain/currentDomain";
import { interactive } from "../fixtures";

describe("qualified current domain", () => {
  it("accepts the anchor and retains every signed value", () => {
    const result = validateCurrents(initialCurrentText(interactive), interactive);
    expect(result.valid).toBe(true);
    expect(result.normalizedNorm).toBe(0);
    expect(result.values.PF1_pair).toBe(interactive.baseline_currents_hat[0]);
    expect(result.values.PF4_pair).toBe(interactive.baseline_currents_hat[3]);
  });

  it("accepts the exact ellipsoid boundary and rejects beyond without clipping", () => {
    const text = initialCurrentText(interactive);
    text.PF3_pair = String((interactive.baseline_currents_hat[2] as number) + interactive.normalized_radius * (interactive.per_group_scale_hat[2] as number));
    const boundary = validateCurrents(text, interactive);
    expect(boundary.valid).toBe(true);
    expect(boundary.normalizedNorm).toBeCloseTo(0.02, 9);

    text.PF3_pair = String((interactive.baseline_currents_hat[2] as number) + 1.01 * interactive.normalized_radius * (interactive.per_group_scale_hat[2] as number));
    const outside = validateCurrents(text, interactive);
    expect(outside.valid).toBe(false);
    expect(outside.domainError).toMatch(/not clipped/i);
    expect(outside.values.PF3_pair).toBe(Number(text.PF3_pair));
  });

  it("matches the Python membership roundoff bound for large signed totals", () => {
    const text = initialCurrentText(interactive);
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
    const boundary = validateCurrents(text, interactive);

    expect(boundary.normalizedNorm).toBeGreaterThan(interactive.normalized_radius);
    expect(boundary.valid).toBe(true);

    text.PF1_pair = (baseline + scale * (
      interactive.normalized_radius + 2 * roundoffBound
    )).toPrecision(17);
    const outside = validateCurrents(text, interactive);
    expect(outside.valid).toBe(false);
    expect(outside.values.PF1_pair).toBe(Number(text.PF1_pair));
  });

  it("enforces the coupled norm rather than independent ranges", () => {
    const text = initialCurrentText(interactive);
    for (const index of [0, 1]) {
      const id = interactive.group_ids[index] as string;
      text[id] = String((interactive.baseline_currents_hat[index] as number) + 0.015 * (interactive.per_group_scale_hat[index] as number));
    }
    const result = validateCurrents(text, interactive);
    expect(result.normalizedNorm).toBeCloseTo(Math.sqrt(2) * 0.015, 8);
    expect(result.valid).toBe(false);
  });
});
