import type {
  ArtifactDescriptorV1,
  CapabilitiesSuccessV1,
  ExactGEQDSKSuccessV1,
  ExactSuccessV1,
  ExperimentalExactSuccessV1,
  ForwardSuccessV1,
  KernelRequestV1,
  KernelResponseV1,
  PreviewSuccessV1,
  PhysicalConfigV1,
  PhysicalExportRequestV1,
} from "@/generated/kernel-contracts";

export type {
  CapabilitiesSuccessV1,
  ArtifactDescriptorV1,
  ExactGEQDSKSuccessV1,
  ExactSuccessV1,
  ExperimentalExactSuccessV1,
  ForwardSuccessV1,
  KernelRequestV1,
  KernelResponseV1,
  PreviewSuccessV1,
  PhysicalConfigV1,
  PhysicalExportRequestV1,
};

export interface InteractiveCapabilityV1 {
  contract_version: "1.0.0";
  case_id: "symmetric_baseline";
  domain_certificate_id: string;
  exact_anchor_id: string;
  group_ids: string[];
  baseline_currents_hat: number[];
  per_group_scale_hat: number[];
  normalized_radius: number;
  definition: string;
  clipping_allowed: false;
  exact_geqdsk_qualified: true;
}

export interface ServiceCapabilitiesV1 {
  kernel: CapabilitiesSuccessV1;
  service: {
    service_version: string;
    contract_version: "1.0.0";
    schema_version: number;
    limits: {
      request_bytes: number;
      artifact_bytes: number;
      queued_jobs: number;
      owner_nonterminal_jobs: number;
      attempts: number;
      deadline_seconds: number;
    };
  };
  interactive: InteractiveCapabilityV1;
  target_design: TargetDesignCapabilityV1;
}

export interface HatCoordinateV1 {
  R_hat: number;
  Z_hat: number;
}

export interface TargetDesignFilamentV1 extends HatCoordinateV1 {
  id: string;
  group_id: string;
}

export interface TargetDesignPresetV1 {
  preset_id: string;
  label: string;
  preset_sha256: string;
  family: string;
  basis_indices: number[];
  symmetry: "up_down_mirrored" | "independent";
  source: { a_hat: number; b_hat: number };
  magnetic_axis: HatCoordinateV1;
  x_points: HatCoordinateV1[];
  limiting_x_point_index: number;
  inner_midplane_R_hat: number;
  outer_midplane_R_hat: number;
  filaments: TargetDesignFilamentV1[];
  current_group_ids: string[];
  numerics: {
    matching_point_count: number;
    matching_point_count_min: number;
    matching_eta: number;
    matching_point_mode: "arclength_full";
  };
}

export interface TargetDesignCapabilityV1 {
  contract_version: "1.3.0";
  operation: "forward";
  execution: "asynchronous_server_python_kernel";
  truth: {
    is_equilibrium: true;
    qualification_status: "numerically_validated_forward_only";
    geqdsk_export_allowed: false;
    free_boundary_qualified: false;
  };
  experimental_geqdsk: {
    available: true;
    requested_by_default: false;
    production_ready: false;
    template_physical_config_sha256: string;
    scale_modes: Array<"reference_field" | "target_plasma_current">;
    defaults: PhysicalExportRequestV1;
    target_current_default_a: number;
    editable_ranges: {
      reference_major_radius_m: [number, number];
      reference_magnetic_field_t: [number, number];
      target_plasma_current_a: [number, number];
      rcentr_over_r0: [number, number];
      bcentr_over_bref: [number, number];
      reference_pressure_pa: [number, number];
      R_hat: [number, number];
      Z_hat: [number, number];
      grid_count: [number, number];
      limiter_point_count: [number, number];
    };
    frozen: {
      cocos: 3;
      toroidal_field_sign: 1;
      plasma_current_sign: -1;
      f_branch_sign: 1;
      flux_convention: "poloidal_flux_wb_per_rad";
      two_pi_convention: "psi_equals_poloidal_flux_over_2pi";
      f_reference_policy: "boundary_equals_rcentr_times_bcentr";
      q_profile: PhysicalConfigV1["q_profile"];
      validation: PhysicalConfigV1["validation"];
    };
    estimated_additional_runtime_s: [number, number];
    limitations: string[];
  };
  editable_ranges: {
    source_hat: [number, number];
    magnetic_axis_R_hat: [number, number];
    magnetic_axis_Z_hat: [number, number];
    x_point_R_hat: [number, number];
    x_point_Z_hat: [number, number];
    midplane_R_hat: [number, number];
    coil_R_hat: [number, number];
    coil_Z_hat: [number, number];
    matching_point_count_max: number;
    matching_eta_options: number[];
    current_group_count: [number, number];
    filament_count_max: number;
  };
  protected_plasma_envelope: {
    R_min_hat: number;
    R_max_hat: number;
    Z_min_hat: number;
    Z_max_hat: number;
  };
  immutable_fields: string[];
  presets: TargetDesignPresetV1[];
}

export interface TargetDesignRequestV1 {
  contract_version: "1.3.0";
  request_id: string;
  operation: "forward";
  payload: {
    design: {
      preset_id: string;
      preset_sha256: string;
      source: { a_hat: number; b_hat: number };
      magnetic_axis: HatCoordinateV1;
      x_points: HatCoordinateV1[];
      inner_midplane_R_hat: number;
      outer_midplane_R_hat: number;
      filaments: TargetDesignFilamentV1[];
    };
    numerics: {
      matching_point_count: number;
      matching_eta: number;
    };
    export: {
      experimental_geqdsk: boolean;
      physical_export: PhysicalExportRequestV1 | null;
    };
  };
}

export type JobState =
  | "queued"
  | "running"
  | "cancel_requested"
  | "cancelled"
  | "succeeded"
  | "failed"
  | "timed_out"
  | "interrupted";

export interface ServiceJobV1 {
  id: string;
  kind: "forward" | "exact" | "exact_geqdsk" | "experimental_exact";
  state: JobState;
  attempt_count: number;
  created_at: number;
  updated_at: number;
  started_at: number | null;
  finished_at: number | null;
  progress: number | null;
  kernel_status: string | null;
  error: { code: string; message: string } | null;
  result: KernelResponseV1 | null;
  result_sha256: string | null;
  artifact_manifest_sha256: string | null;
}

export interface SessionV1 {
  authenticated: true;
  username: string;
  csrf_token: string;
  absolute_expires_at?: number;
  idle_expires_at?: number;
}

export interface LoginChallengeV1 {
  csrf_token: string;
  expires_in: number;
}

export type PreviewRequestV1 = Extract<KernelRequestV1, { operation: "preview" }>;
export type ExactRequestV1 = Extract<KernelRequestV1, { operation: "exact" }>;
export type ExactGEQDSKRequestV1 = Extract<KernelRequestV1, { operation: "exact_geqdsk" }>;

export interface ExperimentalExactRequestV1 {
  contract_version: "1.3.0";
  request_id: string;
  operation: "experimental_exact";
  payload: {
    design: TargetDesignRequestV1["payload"]["design"];
    numerics: TargetDesignRequestV1["payload"]["numerics"];
    delta_currents_hat: Record<string, number>;
  };
}
