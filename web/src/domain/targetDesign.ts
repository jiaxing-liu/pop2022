import { ContractValidationError } from "@/api/errors";
import type {
  ExperimentalExactRequestV1,
  ForwardSuccessV1,
  PhysicalExportRequestV1,
  ServiceJobV1,
  TargetDesignCapabilityV1,
  TargetDesignPresetV1,
  TargetDesignRequestV1,
} from "@/api/types";

export interface TargetDesignDraft {
  preset_id: string;
  preset_sha256: string;
  source: { a_hat: number; b_hat: number };
  magnetic_axis: { R_hat: number; Z_hat: number };
  x_points: Array<{ R_hat: number; Z_hat: number }>;
  inner_midplane_R_hat: number;
  outer_midplane_R_hat: number;
  filaments: Array<{ id: string; group_id: string; R_hat: number; Z_hat: number }>;
  matching_point_count: number;
  matching_eta: number;
}

export interface DesignValidation {
  valid: boolean;
  errors: string[];
}

export interface PhysicalExportValidation {
  valid: boolean;
  errors: string[];
}

export function physicalExportDefaults(
  capability: TargetDesignCapabilityV1,
): PhysicalExportRequestV1 {
  return structuredClone(capability.experimental_geqdsk.defaults);
}

export function physicalExportWithMode(
  current: PhysicalExportRequestV1,
  capability: TargetDesignCapabilityV1,
  scaleMode: PhysicalExportRequestV1["scale_mode"],
): PhysicalExportRequestV1 {
  const next = structuredClone(current);
  next.scale_mode = scaleMode;
  if (scaleMode === "reference_field") {
    next.reference_magnetic_field_t =
      capability.experimental_geqdsk.defaults.reference_magnetic_field_t;
    next.target_plasma_current_a = null;
  } else {
    next.reference_magnetic_field_t = null;
    next.target_plasma_current_a =
      capability.experimental_geqdsk.target_current_default_a;
  }
  return next;
}

export function validatePhysicalExport(
  value: PhysicalExportRequestV1,
  capability: TargetDesignCapabilityV1,
): PhysicalExportValidation {
  const errors: string[] = [];
  const ranges = capability.experimental_geqdsk.editable_ranges;
  const bounded = (candidate: number | null, range: readonly [number, number]) =>
    candidate !== null && Number.isFinite(candidate) && candidate >= range[0] && candidate <= range[1];
  if (!bounded(value.reference_major_radius_m, ranges.reference_major_radius_m)) {
    errors.push("Reference major radius is outside the published range.");
  }
  if (value.scale_mode === "reference_field") {
    if (!bounded(value.reference_magnetic_field_t, ranges.reference_magnetic_field_t) || value.target_plasma_current_a !== null) {
      errors.push("Reference-field mode requires a positive reference field and no target plasma current.");
    }
  } else if (
    value.scale_mode !== "target_plasma_current" ||
    value.reference_magnetic_field_t !== null ||
    !bounded(value.target_plasma_current_a, ranges.target_plasma_current_a)
  ) {
    errors.push("Target-current mode requires a signed negative target current and no reference-field input.");
  }
  if (!bounded(value.rcentr_over_r0, ranges.rcentr_over_r0)) errors.push("RCENTR/R0 is outside the published range.");
  if (!bounded(value.bcentr_over_bref, ranges.bcentr_over_bref)) errors.push("BCENTR/Bref is outside the published range.");
  if (!bounded(value.pressure.reference_pressure_pa, ranges.reference_pressure_pa)) errors.push("Reference pressure is outside the published range.");
  if (!['axis', 'boundary'].includes(value.pressure.reference_surface)) errors.push("Pressure reference surface is invalid.");
  if (!['error', 'warn_experimental'].includes(value.pressure.negative_policy)) errors.push("Negative-pressure policy is invalid.");
  const grid = value.grid_hat;
  if (
    !bounded(grid.R_min_hat, ranges.R_hat) || !bounded(grid.R_max_hat, ranges.R_hat) || grid.R_min_hat >= grid.R_max_hat ||
    !bounded(grid.Z_min_hat, ranges.Z_hat) || !bounded(grid.Z_max_hat, ranges.Z_hat) || grid.Z_min_hat >= grid.Z_max_hat ||
    !Number.isInteger(grid.NR) || !Number.isInteger(grid.NZ) ||
    !bounded(grid.NR, ranges.grid_count) || !bounded(grid.NZ, ranges.grid_count)
  ) errors.push("GEQDSK normalized grid bounds or counts are invalid.");
  const limiter = value.limiter_hat;
  if (limiter.mode === "none") {
    if (limiter.points_hat.length !== 0) errors.push("Limiter points must be empty when limiter mode is none.");
  } else if (
    limiter.mode !== "user" ||
    !bounded(limiter.points_hat.length, ranges.limiter_point_count) ||
    limiter.points_hat.some((point) => !bounded(point.R_hat, ranges.R_hat) || !bounded(point.Z_hat, ranges.Z_hat))
  ) errors.push("User limiter points are outside the published range or count.");
  return { valid: errors.length === 0, errors };
}

export function draftFromPreset(preset: TargetDesignPresetV1): TargetDesignDraft {
  return {
    preset_id: preset.preset_id,
    preset_sha256: preset.preset_sha256,
    source: { ...preset.source },
    magnetic_axis: { ...preset.magnetic_axis },
    x_points: preset.x_points.map((point) => ({ ...point })),
    inner_midplane_R_hat: preset.inner_midplane_R_hat,
    outer_midplane_R_hat: preset.outer_midplane_R_hat,
    filaments: preset.filaments.map(({ id, group_id, R_hat, Z_hat }) => ({ id, group_id, R_hat, Z_hat })),
    matching_point_count: preset.numerics.matching_point_count,
    matching_eta: preset.numerics.matching_eta,
  };
}

function inRange(value: number, range: readonly [number, number]): boolean {
  return Number.isFinite(value) && value >= range[0] && value <= range[1];
}

export function validateTargetDesign(
  draft: TargetDesignDraft,
  preset: TargetDesignPresetV1,
  capability: TargetDesignCapabilityV1,
): DesignValidation {
  const errors: string[] = [];
  const ranges = capability.editable_ranges;
  if (
    draft.preset_id !== preset.preset_id ||
    draft.preset_sha256 !== preset.preset_sha256
  ) {
    errors.push("Preset identity differs from the published capability.");
  }
  if (
    !Number.isInteger(draft.matching_point_count) ||
    draft.matching_point_count < matchingPointCountMinimum(draft, preset.symmetry) ||
    draft.matching_point_count > ranges.matching_point_count_max
  ) {
    errors.push("Matching-point count is outside the published range.");
  }
  if (!ranges.matching_eta_options.includes(draft.matching_eta)) {
    errors.push("Matching eta is not one of the validated options.");
  }
  if (
    !inRange(draft.source.a_hat, ranges.source_hat) ||
    !inRange(draft.source.b_hat, ranges.source_hat)
  ) {
    errors.push("Source parameters are outside the published range.");
  }
  if (
    !inRange(draft.magnetic_axis.R_hat, ranges.magnetic_axis_R_hat) ||
    !inRange(draft.magnetic_axis.Z_hat, ranges.magnetic_axis_Z_hat)
  ) {
    errors.push("Magnetic-axis coordinates are outside the published range.");
  }
  if (
    !inRange(draft.inner_midplane_R_hat, ranges.midplane_R_hat) ||
    !inRange(draft.outer_midplane_R_hat, ranges.midplane_R_hat) ||
    !(draft.inner_midplane_R_hat < draft.magnetic_axis.R_hat) ||
    !(draft.magnetic_axis.R_hat < draft.outer_midplane_R_hat) ||
    Math.min(
      draft.magnetic_axis.R_hat - draft.inner_midplane_R_hat,
      draft.outer_midplane_R_hat - draft.magnetic_axis.R_hat,
    ) < 0.005
  ) {
    errors.push("Midplane constraints must bracket the axis by at least 0.005 R₀.");
  }
  if (
    draft.x_points.length !== preset.x_points.length ||
    draft.x_points.some(
      (point) =>
        !inRange(point.R_hat, ranges.x_point_R_hat) ||
        !inRange(point.Z_hat, ranges.x_point_Z_hat),
    )
  ) {
    errors.push("X-point coordinates are outside the published topology or range.");
  }
  if (
    draft.filaments.length > ranges.filament_count_max ||
    draft.filaments.some(
      (filament) =>
        !/^PF[1-9][0-9]{0,2}[UL]$/.test(filament.id) ||
        !inRange(filament.R_hat, ranges.coil_R_hat) ||
        !inRange(filament.Z_hat, ranges.coil_Z_hat),
    )
  ) {
    errors.push("PF filament topology or coordinates are outside the published capability.");
  }
  const ids = draft.filaments.map((item) => item.id);
  const groupIds = currentGroupIds(draft);
  if (
    new Set(ids).size !== ids.length ||
    groupIds.length < ranges.current_group_count[0] ||
    groupIds.length > ranges.current_group_count[1]
  ) {
    errors.push("PF filament topology or coordinates are outside the published capability.");
  }
  const envelope = capability.protected_plasma_envelope;
  if (
    draft.filaments.some(
      (filament) =>
        filament.R_hat >= envelope.R_min_hat &&
        filament.R_hat <= envelope.R_max_hat &&
        filament.Z_hat >= envelope.Z_min_hat &&
        filament.Z_hat <= envelope.Z_max_hat,
    )
  ) {
    errors.push("A PF filament enters the protected plasma envelope.");
  }
  for (let index = 0; index < draft.filaments.length; index += 1) {
    const first = draft.filaments[index];
    if (first === undefined) continue;
    for (const second of draft.filaments.slice(index + 1)) {
      if (Math.hypot(first.R_hat - second.R_hat, first.Z_hat - second.Z_hat) < 1e-4) {
        errors.push("PF filament coordinates must remain distinct.");
        index = draft.filaments.length;
        break;
      }
    }
  }
  if (preset.symmetry === "up_down_mirrored") {
    if (Math.abs(draft.magnetic_axis.Z_hat) > 1e-12) {
      errors.push("A symmetric family requires magnetic-axis Ẑ = 0.");
    }
    const [upper, lower] = draft.x_points;
    if (
      upper === undefined ||
      lower === undefined ||
      upper.Z_hat <= 0 ||
      lower.Z_hat >= 0 ||
      Math.abs(upper.R_hat - lower.R_hat) > 1e-12 ||
      Math.abs(upper.Z_hat + lower.Z_hat) > 1e-12
    ) {
      errors.push("A symmetric family requires mirrored X points.");
    }
    const byId = new Map(draft.filaments.map((item) => [item.id, item]));
    const upperIds = draft.filaments.filter((item) => item.id.endsWith("U"));
    const lowerIds = draft.filaments.filter((item) => item.id.endsWith("L"));
    if (draft.filaments.length % 2 !== 0 || upperIds.length !== lowerIds.length) {
      errors.push("A symmetric family requires mirrored PF filament pairs.");
    }
    for (const upperFilament of upperIds) {
      const lowerFilament = byId.get(`${upperFilament.id.slice(0, -1)}L`);
      if (
        lowerFilament === undefined ||
        upperFilament.Z_hat <= 0 ||
        lowerFilament.Z_hat >= 0 ||
        Math.abs(upperFilament.R_hat - lowerFilament.R_hat) > 1e-12 ||
        Math.abs(upperFilament.Z_hat + lowerFilament.Z_hat) > 1e-12
        || upperFilament.group_id !== `PF${upperFilament.id.slice(2, -1)}_pair`
        || lowerFilament.group_id !== upperFilament.group_id
      ) {
        errors.push("A symmetric family requires mirrored PF filament pairs.");
        break;
      }
    }
  } else if (draft.filaments.some((item) => item.group_id !== item.id)) {
    errors.push("Independent PF filaments require one same-named current group each.");
  }
  return { valid: errors.length === 0, errors };
}

export function makeForwardRequest(
  requestId: string,
  draft: TargetDesignDraft,
  capability: TargetDesignCapabilityV1,
  physicalExport: PhysicalExportRequestV1 | null = null,
): TargetDesignRequestV1 {
  const {
    matching_point_count,
    matching_eta,
    ...design
  } = structuredClone(draft);
  return {
    contract_version: "1.3.0",
    request_id: requestId,
    operation: "forward",
    payload: {
      design,
      numerics: { matching_point_count, matching_eta },
      export: {
        experimental_geqdsk: physicalExport !== null,
        physical_export: physicalExport === null ? null : structuredClone(physicalExport),
      },
    },
  };
}

export function makeExperimentalExactRequest(
  requestId: string,
  draft: TargetDesignDraft,
  deltaCurrentsHat: Record<string, number>,
): ExperimentalExactRequestV1 {
  const {
    matching_point_count,
    matching_eta,
    ...design
  } = structuredClone(draft);
  return {
    contract_version: "1.3.0",
    request_id: requestId,
    operation: "experimental_exact",
    payload: {
      design,
      numerics: { matching_point_count, matching_eta },
      delta_currents_hat: { ...deltaCurrentsHat },
    },
  };
}

export function forwardFromJob(
  job: ServiceJobV1,
  request: TargetDesignRequestV1,
  preset: TargetDesignPresetV1,
): ForwardSuccessV1 {
  const result = job.result;
  if (
    job.kind !== "forward" ||
    job.state !== "succeeded" ||
    result === null ||
    job.result_sha256 === null ||
    !/^[0-9a-f]{64}$/.test(job.result_sha256) ||
    job.artifact_manifest_sha256 === null ||
    !/^[0-9a-f]{64}$/.test(job.artifact_manifest_sha256)
  ) {
    throw new ContractValidationError("forward job identity is incomplete");
  }
  if (
    !result.success ||
    result.operation !== "forward" ||
    result.request_id !== request.request_id ||
    !result.truth.is_equilibrium ||
    result.truth.geqdsk_export_allowed ||
    result.truth.qualification_status !== "numerically_validated_forward_only"
  ) {
    throw new ContractValidationError("forward result truth or request identity is invalid");
  }
  if (
    result.data.case_id !== preset.preset_id ||
    result.provenance.case_id !== preset.preset_id ||
    !/^[0-9a-f]{64}$/.test(result.provenance.input_sha256) ||
    (request.payload.export.experimental_geqdsk
      ? (
          !/^[0-9a-f]{64}$/.test(result.provenance.physical_config_sha256 ?? "") ||
          !/^[0-9a-f]{64}$/.test(result.provenance.physical_export_request_sha256 ?? "") ||
          result.data.physical_export === null ||
          result.data.physical_export.physical_config_sha256 !== result.provenance.physical_config_sha256 ||
          result.data.physical_export.request?.physical_export_request_sha256 !== result.provenance.physical_export_request_sha256 ||
          result.data.physical_export.request?.scale_mode !== request.payload.export.physical_export?.scale_mode
        )
      : (
          result.provenance.physical_config_sha256 !== undefined ||
          result.provenance.physical_export_request_sha256 !== undefined ||
          result.data.physical_export !== null
        )) ||
    result.artifact_manifest_sha256 !== job.artifact_manifest_sha256 ||
    result.artifacts.length < 1 ||
    result.data.critical_points.x_points.length !== preset.x_points.length ||
    result.data.numerics.matching_point_count !== request.payload.numerics.matching_point_count ||
    result.data.numerics.matching_eta !== request.payload.numerics.matching_eta ||
    result.data.numerics.response_matrix_shape[0] !== request.payload.numerics.matching_point_count ||
    result.data.numerics.response_matrix_shape[1] !== currentGroupIdsFromRequest(request).length ||
    (() => {
      const actual = Object.keys(result.data.pf_currents_hat);
      const expected = new Set(currentGroupIdsFromRequest(request));
      return actual.length !== expected.size
        || actual.some((group) => !expected.has(group));
    })() ||
    (() => {
      const baseline = result.data.response_baseline;
      const expected = currentGroupIdsFromRequest(request);
      const expectedSet = new Set(expected);
      const expectedCurrents = baseline.group_ids.map(
        (group) => result.data.pf_currents_hat[group],
      );
      return baseline.group_ids.length !== expected.length
        || new Set(baseline.group_ids).size !== expected.length
        || baseline.group_ids.some((group) => !expectedSet.has(group))
        || baseline.baseline_currents_hat.length !== expected.length
        || baseline.baseline_currents_hat.some((value, index) => value !== expectedCurrents[index])
        || (baseline.available
          ? baseline.anchor_id === null
            || !/^[0-9a-f]{64}$/.test(baseline.anchor_id)
            || baseline.per_group_scale_hat.length !== expected.length
            || baseline.per_group_scale_hat.some((value) => !Number.isFinite(value) || value <= 0)
          : baseline.anchor_id !== null || baseline.per_group_scale_hat.length !== 0);
    })() ||
    (() => {
      const paths = result.artifacts.map((artifact) => artifact.relative_path);
      const unique = new Set(paths);
      const experimentalPaths = paths.filter((path) =>
        path.startsWith("experimental_geqdsk/"),
      );
      const requiredExperimentalPaths = [
        "experimental_geqdsk/gfile",
        "experimental_geqdsk/gfile.metadata.json",
        "experimental_geqdsk/gfile.components.npz",
      ];
      const requested = request.payload.export.experimental_geqdsk;
      return unique.size !== paths.length
        || !unique.has("forward/coil_currents.csv")
        || (requested && (
          experimentalPaths.length !== requiredExperimentalPaths.length
          || !requiredExperimentalPaths.every((path) => unique.has(path))
        ))
        || (!requested && experimentalPaths.length > 0);
    })()
  ) {
    throw new ContractValidationError("forward result case, topology or artifact identity is invalid");
  }
  return result;
}

export function currentGroupIds(draft: TargetDesignDraft): string[] {
  return [...new Set(draft.filaments.map((item) => item.group_id))];
}

export function currentGroupIdsFromRequest(request: TargetDesignRequestV1): string[] {
  return [...new Set(request.payload.design.filaments.map((item) => item.group_id))];
}

export function matchingPointCountMinimum(
  draft: TargetDesignDraft,
  symmetry: TargetDesignPresetV1["symmetry"],
): number {
  const groups = currentGroupIds(draft).length;
  return symmetry === "up_down_mirrored" ? 2 * groups : groups;
}

function nextCoilSlot(
  draft: TargetDesignDraft,
  symmetry: TargetDesignPresetV1["symmetry"],
): { index: number; suffix: "U" | "L"; R_hat: number; Z_hat: number } {
  const used = new Set(draft.filaments.map((item) => item.id));
  for (let index = 1; index <= 999; index += 1) {
    for (const suffix of (["U", "L"] as const)) {
      if (symmetry === "up_down_mirrored" && suffix === "L") continue;
      if (!used.has(`PF${index}${suffix}`)) {
        const position = draft.filaments.length;
        const R_hat = position % 2 === 0 ? 0.60 : 1.55;
        const magnitude = 0.28 + 0.09 * (Math.floor(position / 2) % 7);
        const sign = suffix === "U" ? 1 : -1;
        return { index, suffix, R_hat, Z_hat: sign * magnitude };
      }
    }
  }
  throw new Error("No deterministic PF identifier remains");
}

export function addCoil(
  draft: TargetDesignDraft,
  symmetry: TargetDesignPresetV1["symmetry"],
): void {
  const slot = nextCoilSlot(draft, symmetry);
  if (symmetry === "up_down_mirrored") {
    const group_id = `PF${slot.index}_pair`;
    draft.filaments.push(
      { id: `PF${slot.index}U`, group_id, R_hat: slot.R_hat, Z_hat: Math.abs(slot.Z_hat) },
      { id: `PF${slot.index}L`, group_id, R_hat: slot.R_hat, Z_hat: -Math.abs(slot.Z_hat) },
    );
  } else {
    const id = `PF${slot.index}${slot.suffix}`;
    draft.filaments.push({ id, group_id: id, R_hat: slot.R_hat, Z_hat: slot.Z_hat });
  }
  draft.matching_point_count = Math.max(
    draft.matching_point_count,
    matchingPointCountMinimum(draft, symmetry),
  );
}

export function removeCoil(
  draft: TargetDesignDraft,
  symmetry: TargetDesignPresetV1["symmetry"],
  groupId: string,
): void {
  draft.filaments = draft.filaments.filter((item) => item.group_id !== groupId);
  draft.matching_point_count = Math.max(
    draft.matching_point_count,
    matchingPointCountMinimum(draft, symmetry),
  );
}
