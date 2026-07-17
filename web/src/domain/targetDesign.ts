import { ContractValidationError } from "@/api/errors";
import type {
  ForwardSuccessV1,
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
  filaments: Array<{ id: string; R_hat: number; Z_hat: number }>;
}

export interface DesignValidation {
  valid: boolean;
  errors: string[];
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
    filaments: preset.filaments.map(({ id, R_hat, Z_hat }) => ({ id, R_hat, Z_hat })),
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
    draft.filaments.length !== preset.filaments.length ||
    draft.filaments.some(
      (filament, index) =>
        filament.id !== preset.filaments[index]?.id ||
        !inRange(filament.R_hat, ranges.coil_R_hat) ||
        !inRange(filament.Z_hat, ranges.coil_Z_hat),
    )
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
    for (const upperFilament of draft.filaments.filter((item) => item.id.endsWith("U"))) {
      const lowerFilament = byId.get(`${upperFilament.id.slice(0, -1)}L`);
      if (
        lowerFilament === undefined ||
        upperFilament.Z_hat <= 0 ||
        lowerFilament.Z_hat >= 0 ||
        Math.abs(upperFilament.R_hat - lowerFilament.R_hat) > 1e-12 ||
        Math.abs(upperFilament.Z_hat + lowerFilament.Z_hat) > 1e-12
      ) {
        errors.push("A symmetric family requires mirrored PF filament pairs.");
        break;
      }
    }
  }
  return { valid: errors.length === 0, errors };
}

export function makeForwardRequest(
  requestId: string,
  draft: TargetDesignDraft,
  capability: TargetDesignCapabilityV1,
  experimentalGeqdsk: boolean = capability.experimental_geqdsk.requested_by_default,
): TargetDesignRequestV1 {
  return {
    contract_version: "1.1.0",
    request_id: requestId,
    operation: "forward",
    payload: {
      design: structuredClone(draft),
      export: {
        experimental_geqdsk: experimentalGeqdsk,
        physical_config_sha256: experimentalGeqdsk
          ? capability.experimental_geqdsk.physical_config_sha256
          : null,
      },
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
      ? result.provenance.physical_config_sha256 !== request.payload.export.physical_config_sha256
      : result.provenance.physical_config_sha256 !== undefined) ||
    result.artifact_manifest_sha256 !== job.artifact_manifest_sha256 ||
    result.artifacts.length < 1 ||
    result.data.critical_points.x_points.length !== preset.x_points.length ||
    (() => {
      const actual = Object.keys(result.data.pf_currents_hat);
      const expected = new Set(preset.current_group_ids);
      return actual.length !== expected.size
        || actual.some((group) => !expected.has(group));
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
