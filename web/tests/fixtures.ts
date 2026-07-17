import type {
  ExactSuccessV1,
  ExactGEQDSKSuccessV1,
  ExactRequestV1,
  ForwardSuccessV1,
  InteractiveCapabilityV1,
  PreviewSuccessV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
  TargetDesignCapabilityV1,
} from "@/api/types";
import acceptedInteractiveCapability from "@/generated/product-capability";
import acceptedGeqdskPreset from "@/generated/accepted-geqdsk-preset";
import targetDesignGeqdskPreset from "@/generated/target-design-geqdsk-preset";

export const conventions = {
  cocos: 3 as const,
  coordinates: "right_handed_cylindrical_R_phi_Z",
  psi_definition: "psi=R*A_phi=Phi_p/(2*pi)",
  poloidal_field: { B_R: "-(1/R)*dpsi/dZ", B_Z: "+(1/R)*dpsi/dR" },
  source_signs: { pprime_hat: "-a_hat", ffprime_hat: "-b_hat", Jphi_hat: "-a_hat*R_hat-b_hat/R_hat" },
  two_pi: "no_extra_2pi; psi_is_poloidal_flux_per_radian",
  normalization: { R_hat: "R/R0", Z_hat: "Z/R0", psi_hat: "psi/(R0^2*B0)", current_hat: "mu0*I/(R0*B0)" },
  array_order: { internal: ["Z", "R"] as ["Z", "R"], shape: "(NZ,NR)" as const, geqdsk_psirz: "R_index_fastest" as const },
};

export const interactive = structuredClone(
  acceptedInteractiveCapability,
) as unknown as InteractiveCapabilityV1;

const filamentCoordinates = [
  ["PF1", 0.668729, 0.4780712],
  ["PF2", 0.813997, 0.742514],
  ["PF3", 0.977938, 0.746766],
  ["PF4", 1.03905, 0.685809],
  ["PF5", 1.09054, 0.653204],
  ["PF6", 1.31997, 0.3766535],
  ["PF7", 1.43581, 0.2227845],
] as const;

function targetPreset(
  presetId: string,
  label: string,
  family: string,
  symmetry: "up_down_mirrored" | "independent",
  hashDigit: string,
) {
  const upper = filamentCoordinates.map(([id, R_hat, Z_hat]) => ({ id: `${id}U`, R_hat, Z_hat, group_id: `${id}_pair` }));
  const lower = filamentCoordinates.map(([id, R_hat, Z_hat]) => ({ id: `${id}L`, R_hat, Z_hat: -Z_hat, group_id: `${id}_pair` }));
  const filaments = symmetry === "independent"
    ? [...upper, ...lower].map((item) => ({ ...item, group_id: item.id }))
    : upper.flatMap((item, index) => [item, lower[index]!]);
  return {
    preset_id: presetId,
    label,
    preset_sha256: hashDigit.repeat(64),
    family,
    basis_indices: symmetry === "independent" ? [1, 2, 3, 4, 5, 6, 7] : [1, 2, 3, 4],
    symmetry,
    source: { a_hat: 1.2, b_hat: -1 },
    magnetic_axis: { R_hat: 1, Z_hat: 0 },
    x_points: symmetry === "independent"
      ? [{ R_hat: 0.95, Z_hat: -0.06 }, { R_hat: 0.94, Z_hat: 0.07 }]
      : [{ R_hat: 0.95, Z_hat: 0.06 }, { R_hat: 0.95, Z_hat: -0.06 }],
    limiting_x_point_index: 0,
    inner_midplane_R_hat: 0.95,
    outer_midplane_R_hat: 1.048982,
    filaments,
    current_group_ids: symmetry === "independent"
      ? filaments.map((item) => item.id)
      : filamentCoordinates.map(([id]) => `${id}_pair`),
  };
}

export const targetDesign = {
  contract_version: "1.1.0",
  operation: "forward",
  execution: "asynchronous_server_python_kernel",
  truth: {
    is_equilibrium: true,
    qualification_status: "numerically_validated_forward_only",
    geqdsk_export_allowed: false,
    free_boundary_qualified: false,
  },
  experimental_geqdsk: {
    available: true,
    requested_by_default: false,
    production_ready: false,
    physical_config_sha256: targetDesignGeqdskPreset.physical_config_sha256,
    physical_config: structuredClone(targetDesignGeqdskPreset.physical_config),
    estimated_additional_runtime_s: [30, 90],
    limitations: [
      "demonstration SI scale; not recovered machine data",
      "forward fixed-boundary result; not free-boundary qualified",
      "exact-X QPSI boundary uses the documented last-interior hold",
      "each generated file is internally validated but not dynamically third-party certified",
    ],
  },
  editable_ranges: {
    source_hat: [-5, 5], magnetic_axis_R_hat: [0.85, 1.15], magnetic_axis_Z_hat: [-0.12, 0.12],
    x_point_R_hat: [0.82, 1.18], x_point_Z_hat: [-0.15, 0.15], midplane_R_hat: [0.82, 1.18],
    coil_R_hat: [0.55, 1.6], coil_Z_hat: [-0.9, 0.9],
  },
  protected_plasma_envelope: { R_min_hat: 0.82, R_max_hat: 1.18, Z_min_hat: -0.18, Z_max_hat: 0.18 },
  immutable_fields: ["model", "family", "basis_indices", "flux_gauge", "limiting_x_point_index", "current_groups", "geometry", "integration", "output_grid", "solver", "experimental_geqdsk_physical_config"],
  presets: [
    targetPreset("symmetric_baseline", "Symmetric baseline", "up_down_symmetric_4term", "up_down_mirrored", "3"),
    targetPreset("symmetric_high_elongation", "Symmetric high elongation", "up_down_symmetric_4term", "up_down_mirrored", "4"),
    targetPreset("asymmetric_baseline", "Up-down asymmetric baseline", "up_down_asymmetric_7term", "independent", "5"),
    targetPreset("nonunit_triangularity", "Non-unit triangularity", "up_down_symmetric_triangularity_6term", "up_down_mirrored", "6"),
  ],
} as unknown as TargetDesignCapabilityV1;

const kernelCapability: ServiceCapabilitiesV1["kernel"] = {
  contract_version: "1.0.0",
  kernel_version: "1.0.0",
  request_id: "test-capabilities",
  request_sha256: "a".repeat(64),
  operation: "capabilities",
  model: "openfusionlab_kernel",
  success: true,
  status: "accepted",
  truth: { is_equilibrium: false, geqdsk_export_allowed: false, qualification_status: "not_applicable" },
  conventions,
  provenance: { contract_source: "solver.kernel.contracts" },
  data: {
    browser_scientific_implementation: false,
    models: { exact: "solovev_free_boundary_fixed_ip_paxis", forward: "solovev_fixed_boundary_green_pf", preview: "frozen_source_preview" },
    operations: {
      capabilities: { artifacts: false, execution: "synchronous" },
      exact: { artifacts: true, execution: "synchronous_kernel_call_async_at_service_boundary" },
      exact_geqdsk: { artifact_output_required: true, artifacts: true, execution: "synchronous_kernel_call_async_at_service_boundary" },
      forward: { artifacts: true, execution: "synchronous_kernel_call" },
      preview: { artifacts: true, execution: "prepared_synchronous_kernel_call", is_equilibrium: false },
    },
    scientific_kernel_count: 1,
    supported_contract_versions: ["1.0.0"],
  },
  artifacts: [],
  artifact_manifest_sha256: null,
  elapsed_time_s: 0.001,
  warnings: [],
  errors: [],
};

export const serviceCapabilities: ServiceCapabilitiesV1 = {
  kernel: kernelCapability,
  service: {
    service_version: "1.2.0",
    contract_version: "1.0.0",
    schema_version: 3,
    limits: { request_bytes: 1048576, artifact_bytes: 536870912, queued_jobs: 4, owner_nonterminal_jobs: 2, attempts: 2, deadline_seconds: 900 },
  },
  interactive,
  target_design: targetDesign,
};

const R = [0.8, 0.9, 1.0, 1.1, 1.2];
const Z = [-0.2, -0.05, 0.1];
const psi = Z.map((z) => R.map((r) => r + 10 * z));
const critical = {
  magnetic_axis: { id: "axis", classification: "minimum", R_hat: 1.0, Z_hat: -0.05, psi_hat: 0.5, gradient_norm: 1e-15 },
  x_points: [
    { id: "x0", classification: "saddle", R_hat: 0.9, Z_hat: 0.1, psi_hat: 1.9, gradient_norm: 2e-15 },
    { id: "x1", classification: "saddle", R_hat: 1.1, Z_hat: -0.2, psi_hat: -0.9, gradient_norm: 3e-15 },
  ],
  limiting_x_point_index: 0,
};
const observables = { area_hat2: 0.01, elongation: 1.2, inner_midplane_R_hat: 0.9, outer_midplane_R_hat: 1.1 };
export const exactArtifact = {
  relative_path: "result.json",
  media_type: "application/json",
  size_bytes: 3,
  sha256: "ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356",
};
export const exactManifestSha256 = "be076eee183434e411008964b96304aed9b1ab77e8b7e96711f4c1cee902f968";
export const geqdskArtifacts = [
  {
    relative_path: "geqdsk/gfile",
    media_type: "application/x-geqdsk",
    size_bytes: 14,
    sha256: "39cd204071da56021cc5060d45da992f8ccdca49636d346a07a535d5b4682bda",
  },
  exactArtifact,
] as const;
export const geqdskManifestSha256 = "3603f9077eae02b5eb7dea7f6ecd4dc737fd26f2a97e66c1c2135e634862996e";

export function previewResponse(id = "preview-test"): PreviewSuccessV1 {
  return {
    contract_version: "1.0.0", kernel_version: "1.0.0", request_id: id, request_sha256: "b".repeat(64), operation: "preview", model: "frozen_source_preview", success: true, status: "preview_ready",
    truth: { is_equilibrium: false, geqdsk_export_allowed: false, qualification_status: "non_equilibrium_preview" }, conventions,
    provenance: { case_id: "symmetric_baseline", domain_certificate_id: interactive.domain_certificate_id, exact_anchor_id: interactive.exact_anchor_id, preview_anchor_id: "c".repeat(64) },
    data: {
      case_id: "symmetric_baseline", group_ids: [...interactive.group_ids], baseline_currents_hat: [...interactive.baseline_currents_hat], delta_currents_hat: interactive.group_ids.map(() => 0), currents_hat: [...interactive.baseline_currents_hat],
      observables, critical_points: critical,
      boundary: { points_hat: [[0.9, -0.1], [1.1, -0.1], [1.15, 0.05], [1.0, 0.12], [0.85, 0.05]], psi_boundary_hat: 1 },
      grid: { axis_order: ["Z", "R"], shape: [3, 5], R_hat: R, Z_hat: Z, psi_anchor_hat: psi, psi_delta_coils_hat: Z.map(() => R.map(() => 0)), psi_preview_hat: psi },
      diagnostics: { candidate_count: 4, coil_flux_forcing_ratio: 0, displacement_trust_norm: 0, ellipsoidal_trust_norm: 0, extremum_candidate_count: 1, field_superposition_maximum_error_hat: 0, forcing_trust_norm: 0, interpolation_heldout_maximum_error_hat: 1e-11, maximum_hessian_condition_number: 2, minimum_absolute_hessian_eigenvalue: 0.08, minimum_assignment_margin_ratio: 10, normalized_trust_norm: 0, per_group_trust_radii_hat: [...interactive.per_group_scale_hat], plasma_unchanged: true, saddle_candidate_count: 3, within_linear_trust_region: true },
      response_jacobian: null,
    },
    artifacts: [], artifact_manifest_sha256: null, elapsed_time_s: 0.08, warnings: [], errors: [],
  };
}

export function exactResponse(id = "exact-test"): ExactSuccessV1 {
  return {
    contract_version: "1.0.0", kernel_version: "1.0.0", request_id: id, request_sha256: "f".repeat(64), operation: "exact", model: "solovev_free_boundary_fixed_ip_paxis", success: true, status: "qualified_local_v1",
    truth: { is_equilibrium: true, geqdsk_export_allowed: true, qualification_status: "qualified_local_v1" }, conventions,
    provenance: { domain_certificate_id: interactive.domain_certificate_id, exact_anchor_id: interactive.exact_anchor_id, state_id: "1".repeat(64) },
    data: {
      case_id: "symmetric_baseline", state_id: "1".repeat(64), group_ids: [...interactive.group_ids], currents_hat: [...interactive.baseline_currents_hat],
      source_parameters_hat: { a_hat: 1, b_hat: -0.5 }, observables, critical_points: critical,
      lcfs: { orientation: "counterclockwise", points_hat: [[0.9, -0.1], [1.1, -0.1], [1.15, 0.05], [1.0, 0.12], [0.85, 0.05]], psi_boundary_hat: 1 },
      grid: { axis_order: ["Z", "R"], shape: [3, 5], R_hat: R, Z_hat: Z, psi_plasma_hat: Z.map(() => R.map(() => 0.25)), psi_coils_hat: Z.map(() => R.map(() => 0.75)), psi_total_hat: psi },
      diagnostics: { nonlinear_relative_update: 1e-9, pde_relative_residual: 2e-9, green_boundary_relative_residual: 3e-9, boundary_cache_relative_error: 4e-15, current_relative_error: 5e-9, plasma_current_hat: -0.001, plasma_current_target_hat: -0.001 },
    },
    artifacts: [exactArtifact], artifact_manifest_sha256: exactManifestSha256, elapsed_time_s: 110, warnings: [], errors: [],
  };
}

export const forwardArtifact = {
  relative_path: "forward/result.json",
  media_type: "application/json",
  size_bytes: 3,
  sha256: "ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356",
};
export const forwardCoilArtifact = {
  relative_path: "forward/coil_currents.csv",
  media_type: "text/csv",
  size_bytes: 21,
  sha256: "ebb09809e128cf7a9c3ef76a8c744e9d759a13e0448be9ad18a509076919845d",
};
export const forwardExperimentalArtifacts = [
  {
    relative_path: "experimental_geqdsk/gfile",
    media_type: "application/x-geqdsk",
    size_bytes: 14,
    sha256: "39cd204071da56021cc5060d45da992f8ccdca49636d346a07a535d5b4682bda",
  },
  {
    relative_path: "experimental_geqdsk/gfile.metadata.json",
    media_type: "application/json",
    size_bytes: 3,
    sha256: "ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356",
  },
  {
    relative_path: "experimental_geqdsk/gfile.components.npz",
    media_type: "application/x-npz",
    size_bytes: 4,
    sha256: "e504aee512604f727129d1f1a4384eb0e3c5b1a5704d4205e3e56177772941c5",
  },
] as const;
export const forwardManifestSha256 = "8".repeat(64);

export function forwardResponse(
  id = "forward-test",
  presetId = "symmetric_baseline",
  experimentalGeqdsk = false,
): ForwardSuccessV1 {
  const preset = targetDesign.presets.find((item) => item.preset_id === presetId)
    ?? targetDesign.presets[0]!;
  const orderedGroups = [...preset.current_group_ids].sort();
  return {
    contract_version: "1.0.0", kernel_version: "1.0.0", request_id: id,
    request_sha256: "d".repeat(64), operation: "forward", model: "solovev_fixed_boundary_green_pf",
    success: true,
    truth: { is_equilibrium: true, geqdsk_export_allowed: false, qualification_status: "numerically_validated_forward_only" },
    conventions,
    provenance: {
      case_id: preset.preset_id,
      input_sha256: "9".repeat(64),
      ...(experimentalGeqdsk
        ? { physical_config_sha256: targetDesign.experimental_geqdsk.physical_config_sha256 }
        : {}),
    },
    data: {
      case_id: preset.preset_id,
      coefficients_hat: [1, 2, 3, 4],
      pf_currents_hat: Object.fromEntries(orderedGroups.map((group, index) => [group, index % 2 ? index + 1 : -(index + 1)])),
      critical_points: critical,
      geometry: {
        lcfs_points_hat: [[0.9, -0.1], [1.1, -0.1], [1.15, 0.05], [1.0, 0.12], [0.85, 0.05]],
        matching_surface_points_hat: [[0.91, -0.08], [1.08, -0.08], [1.1, 0.04], [1.0, 0.1], [0.88, 0.04]],
        matching_points_hat: [[0.91, -0.08], [1.08, -0.08], [1.1, 0.04], [1.0, 0.1]],
        psi_axis_hat: 0, psi_boundary_hat: 1, psi_match_hat: 0.9,
      },
      grid: { axis_order: ["Z", "R"], shape: [3, 5], R_hat: R, Z_hat: Z, psi_plasma_hat: Z.map(() => R.map(() => 0.25)), psi_coils_hat: Z.map(() => R.map(() => 0.75)), psi_total_hat: psi },
      diagnostics: { matrix_rank: 7, condition_number: 10, relative_residual: 1e-10, maximum_matching_error_hat: 2e-10, lcfs_flux_error_hat: 3e-10, maximum_decomposition_error_hat: 4e-15 },
    },
    artifacts: experimentalGeqdsk
      ? [forwardArtifact, forwardCoilArtifact, ...forwardExperimentalArtifacts]
      : [forwardArtifact, forwardCoilArtifact],
    artifact_manifest_sha256: forwardManifestSha256,
    elapsed_time_s: experimentalGeqdsk ? 50.2 : 1.2,
    warnings: experimentalGeqdsk
      ? ["experimental GEQDSK uses an explicit demonstration SI scale and is not production-ready"]
      : [],
    status: experimentalGeqdsk ? "success_with_warnings" : "success",
    errors: [],
  };
}

export function exactRequest(
  id = "exact-test",
  deltas: Record<string, number> = Object.fromEntries(
    interactive.group_ids.map((group) => [group, 0]),
  ),
): ExactRequestV1 {
  return {
    contract_version: "1.0.0",
    request_id: id,
    operation: "exact",
    payload: {
      domain_certificate_id: interactive.domain_certificate_id,
      exact_anchor_id: interactive.exact_anchor_id,
      delta_currents_hat: deltas,
    },
  };
}

export function exactGEQDSKResponse(id = "geqdsk-test"): ExactGEQDSKSuccessV1 {
  const base = exactResponse(id);
  return {
    ...base,
    request_sha256: "e".repeat(64),
    operation: "exact_geqdsk",
    provenance: {
      ...base.provenance,
      physical_config_sha256: acceptedGeqdskPreset.physical_config_sha256,
    },
    data: {
      ...base.data,
      geqdsk: {
        gfile_sha256: geqdskArtifacts[0].sha256,
        NW: 65,
        NH: 67,
        CURRENT_a: -6030.5779049,
        SIMAG_wb_per_rad: 0,
        SIBRY_wb_per_rad: 0.01,
        q_validation_status: "validated",
        production_ready: true,
      },
    },
    artifacts: structuredClone(geqdskArtifacts) as unknown as ExactGEQDSKSuccessV1["artifacts"],
    artifact_manifest_sha256: geqdskManifestSha256,
  };
}

export function job(state: ServiceJobV1["state"], request = "exact-test"): ServiceJobV1 {
  return {
    id: "job-0000000000000001", kind: "exact", state, attempt_count: state === "queued" ? 0 : 1,
    created_at: 1, updated_at: 2, started_at: state === "queued" ? null : 1.5, finished_at: state === "succeeded" ? 2 : null,
    progress: state === "running" ? 40 : state === "succeeded" ? 100 : 0, kernel_status: state === "succeeded" ? "qualified_local_v1" : null,
    error: null, result: state === "succeeded" ? exactResponse(request) : null,
    result_sha256: state === "succeeded" ? "2".repeat(64) : null, artifact_manifest_sha256: state === "succeeded" ? exactManifestSha256 : null,
  };
}

export function forwardJob(
  state: ServiceJobV1["state"],
  request = "forward-test",
  presetId = "symmetric_baseline",
  experimentalGeqdsk = false,
): ServiceJobV1 {
  return {
    id: "job-forward-00000001", kind: "forward", state,
    attempt_count: state === "queued" ? 0 : 1,
    created_at: 1, updated_at: 2, started_at: state === "queued" ? null : 1.5,
    finished_at: state === "succeeded" ? 2 : null,
    progress: state === "running" ? 40 : state === "succeeded" ? 100 : 0,
    kernel_status: state === "succeeded" ? "success" : null,
    error: null, result: state === "succeeded" ? forwardResponse(request, presetId, experimentalGeqdsk) : null,
    result_sha256: state === "succeeded" ? "a".repeat(64) : null,
    artifact_manifest_sha256: state === "succeeded" ? forwardManifestSha256 : null,
  };
}
