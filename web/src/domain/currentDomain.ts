import type { InteractiveCapabilityV1 } from "@/api/types";

export interface CurrentDomainV1 {
  group_ids: string[];
  baseline_currents_hat: number[];
  per_group_scale_hat: number[];
  normalized_radius: number;
  qualification_eligible: boolean;
  source: "accepted_baseline" | "custom_forward";
}

export type CurrentExplorationTier = "qualified" | "experimental" | "exploratory";

export interface CurrentValidation {
  valid: boolean;
  values: Record<string, number>;
  deltas: Record<string, number>;
  normalizedNorm: number | null;
  errors: Record<string, string>;
  domainError: string | null;
  qualified: boolean;
  tier: CurrentExplorationTier | null;
}

export function domainFromCapability(domain: InteractiveCapabilityV1): CurrentDomainV1 {
  return {
    group_ids: [...domain.group_ids],
    baseline_currents_hat: [...domain.baseline_currents_hat],
    per_group_scale_hat: [...domain.per_group_scale_hat],
    normalized_radius: domain.normalized_radius,
    qualification_eligible: true,
    source: "accepted_baseline",
  };
}

export function initialCurrentText(domain: CurrentDomainV1): Record<string, string> {
  return Object.fromEntries(
    domain.group_ids.map((id, index) => [id, String(domain.baseline_currents_hat[index])]),
  );
}

export function validateCurrents(
  text: Record<string, string>,
  domain: CurrentDomainV1,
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
    if (Math.abs(delta) > 1000) {
      errors[id] = "Normalized current change must not exceed 1000 in magnitude.";
      return;
    }
    values[id] = value;
    deltas[id] = delta;
    sum += (delta / scale) ** 2;
  });

  if (Object.keys(errors).length > 0) {
    return {
      valid: false,
      values,
      deltas,
      normalizedNorm: null,
      errors,
      domainError: null,
      qualified: false,
      tier: null,
    };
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
  const qualified = domain.qualification_eligible && normalizedNorm <= membershipLimit;
  const tier: CurrentExplorationTier = qualified
    ? "qualified"
    : normalizedNorm <= 1.0
      ? "experimental"
      : "exploratory";
  return {
    valid: true,
    values,
    deltas,
    normalizedNorm,
    errors,
    domainError: null,
    qualified,
    tier,
  };
}

export function individualRange(
  domain: CurrentDomainV1,
  index: number,
): readonly [number, number] {
  const baseline = domain.baseline_currents_hat[index];
  const scale = domain.per_group_scale_hat[index];
  if (baseline === undefined || scale === undefined) {
    throw new Error("Current group index is outside the accepted capability");
  }
  const displacement = Math.max(10 * scale, 0.1 * Math.abs(baseline), 0.01);
  return [baseline - displacement, baseline + displacement];
}
