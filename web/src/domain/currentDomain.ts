import type { InteractiveCapabilityV1 } from "@/api/types";

export interface CurrentValidation {
  valid: boolean;
  values: Record<string, number>;
  deltas: Record<string, number>;
  normalizedNorm: number | null;
  errors: Record<string, string>;
  domainError: string | null;
}

export function initialCurrentText(domain: InteractiveCapabilityV1): Record<string, string> {
  return Object.fromEntries(
    domain.group_ids.map((id, index) => [id, String(domain.baseline_currents_hat[index])]),
  );
}

export function validateCurrents(
  text: Record<string, string>,
  domain: InteractiveCapabilityV1,
): CurrentValidation {
  const values: Record<string, number> = {};
  const deltas: Record<string, number> = {};
  const errors: Record<string, string> = {};
  let sum = 0;

  domain.group_ids.forEach((id, index) => {
    const source = text[id]?.trim() ?? "";
    const value = source === "" ? Number.NaN : Number(source);
    const baseline = domain.baseline_currents_hat[index];
    const scale = domain.per_group_scale_hat[index];
    if (!Number.isFinite(value) || baseline === undefined || scale === undefined || scale <= 0) {
      errors[id] = "Enter a finite normalized current.";
      return;
    }
    const delta = value - baseline;
    values[id] = value;
    deltas[id] = delta;
    sum += (delta / scale) ** 2;
  });

  if (Object.keys(errors).length > 0) {
    return { valid: false, values, deltas, normalizedNorm: null, errors, domainError: null };
  }
  const normalizedNorm = Math.sqrt(sum);
  const coordinateRoundoff = domain.group_ids.map((id, index) => {
    const value = values[id] as number;
    const baseline = domain.baseline_currents_hat[index] as number;
    const scale = domain.per_group_scale_hat[index] as number;
    return (8 * Number.EPSILON * Math.max(1, Math.abs(value), Math.abs(baseline))) / scale;
  });
  const roundoffBound = Math.hypot(...coordinateRoundoff);
  const membershipLimit = domain.normalized_radius * (1 + 256 * Number.EPSILON) + roundoffBound;
  const valid = normalizedNorm <= membershipLimit;
  return {
    valid,
    values,
    deltas,
    normalizedNorm,
    errors,
    domainError: valid
      ? null
      : `Coupled normalized distance ${normalizedNorm.toExponential(4)} exceeds ${domain.normalized_radius.toExponential(4)}. Values were not clipped.`,
  };
}

export function individualRange(
  domain: InteractiveCapabilityV1,
  index: number,
): readonly [number, number] {
  const baseline = domain.baseline_currents_hat[index];
  const scale = domain.per_group_scale_hat[index];
  if (baseline === undefined || scale === undefined) {
    throw new Error("Current group index is outside the accepted capability");
  }
  const displacement = domain.normalized_radius * scale;
  return [baseline - displacement, baseline + displacement];
}
