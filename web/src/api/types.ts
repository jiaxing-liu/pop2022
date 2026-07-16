import type {
  ArtifactDescriptorV1,
  CapabilitiesSuccessV1,
  ExactGEQDSKSuccessV1,
  ExactSuccessV1,
  KernelRequestV1,
  KernelResponseV1,
  PreviewSuccessV1,
  PhysicalConfigV1,
} from "@/generated/kernel-contracts";

export type {
  CapabilitiesSuccessV1,
  ArtifactDescriptorV1,
  ExactGEQDSKSuccessV1,
  ExactSuccessV1,
  KernelRequestV1,
  KernelResponseV1,
  PreviewSuccessV1,
  PhysicalConfigV1,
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
  kind: "exact" | "exact_geqdsk";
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
