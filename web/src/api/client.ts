import { ContractValidationError } from "./errors";
import type {
  ExactGEQDSKRequestV1,
  ExactRequestV1,
  ExperimentalExactRequestV1,
  InteractiveCapabilityV1,
  LoginChallengeV1,
  PreviewRequestV1,
  PreviewSuccessV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
  SessionV1,
  TargetDesignCapabilityV1,
  TargetDesignRequestV1,
} from "./types";
import type { DownloadResponse } from "@/data/artifacts";

type Fetch = typeof fetch;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function object(value: unknown): Record<string, unknown> | null {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function identicalArray<T>(actual: readonly T[], expected: readonly T[]): boolean {
  return actual.length === expected.length && actual.every((item, index) => item === expected[index]);
}

function validateCurrentRequest(
  request: PreviewRequestV1 | ExactRequestV1 | ExactGEQDSKRequestV1,
  capability: InteractiveCapabilityV1,
): number[] {
  if (
    request.payload.domain_certificate_id !== capability.domain_certificate_id ||
    request.payload.exact_anchor_id !== capability.exact_anchor_id ||
    !identicalArray(Object.keys(request.payload.delta_currents_hat), capability.group_ids)
  ) {
    throw new ContractValidationError(
      "request identity or PF group order differs from the accepted capability",
    );
  }
  const deltas = capability.group_ids.map((group) => request.payload.delta_currents_hat[group]);
  if (deltas.some((delta) => typeof delta !== "number" || !Number.isFinite(delta))) {
    throw new ContractValidationError("request current deltas must be finite");
  }
  return deltas as number[];
}

export class ApiClient {
  private csrfToken: string | null = null;
  private interactiveCapability: InteractiveCapabilityV1 | null = null;
  private targetDesignCapability: TargetDesignCapabilityV1 | null = null;

  constructor(
    readonly origin: string,
    private readonly fetchImpl: Fetch = globalThis.fetch.bind(globalThis) as Fetch,
  ) {}

  clearSession(): void {
    this.csrfToken = null;
    this.interactiveCapability = null;
    this.targetDesignCapability = null;
  }

  private async json(
    path: string,
    init: RequestInit = {},
  ): Promise<unknown> {
    let response: Response;
    try {
      response = await this.fetchImpl(new URL(path, this.origin), {
        ...init,
        credentials: "include",
        headers: {
          Accept: "application/json",
          ...init.headers,
        },
      });
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        throw error;
      }
      throw new ApiError(0, "origin_offline", "The local compute service is unavailable.");
    }
    let value: unknown = null;
    try {
      value = await response.json();
    } catch {
      throw new ApiError(response.status, "invalid_service_response", "The service returned invalid JSON.");
    }
    if (!response.ok) {
      const envelope = object(value);
      const detail = object(envelope?.error);
      const code = typeof detail?.code === "string" ? detail.code : "request_failed";
      const message = typeof detail?.message === "string" ? detail.message : "The service rejected the request.";
      if (response.status === 401) this.clearSession();
      throw new ApiError(response.status, code, message);
    }
    return value;
  }

  private csrfHeaders(extra: Record<string, string> = {}): Record<string, string> {
    if (this.csrfToken === null) {
      throw new ApiError(401, "authentication_required", "A valid session is required.");
    }
    return { "X-CSRF-Token": this.csrfToken, ...extra };
  }

  private async binary(
    path: string,
    maxBytes: number,
    signal?: AbortSignal,
  ): Promise<DownloadResponse> {
    if (!Number.isSafeInteger(maxBytes) || maxBytes < 0) {
      throw new ContractValidationError("download memory ceiling is invalid");
    }
    let response: Response;
    try {
      response = await this.fetchImpl(new URL(path, this.origin), {
        credentials: "include",
        headers: { Accept: "application/octet-stream, application/json;q=0.9, */*;q=0.8" },
        ...(signal === undefined ? {} : { signal }),
      });
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") throw error;
      throw new ApiError(0, "origin_offline", "The local compute service is unavailable.");
    }
    if (!response.ok) {
      let code = "download_failed";
      let message = "The service rejected the download.";
      try {
        const envelope = object(await response.json());
        const detail = object(envelope?.error);
        if (typeof detail?.code === "string") code = detail.code;
        if (typeof detail?.message === "string") message = detail.message;
      } catch {
        // Preserve the stable generic failure if the error envelope is invalid.
      }
      if (response.status === 401) this.clearSession();
      throw new ApiError(response.status, code, message);
    }
    const contentLength = response.headers.get("content-length");
    if (contentLength !== null) {
      const declared = Number(contentLength);
      if (!Number.isSafeInteger(declared) || declared < 0) {
        throw new ApiError(
          response.status,
          "invalid_service_response",
          "The service returned an invalid Content-Length.",
        );
      }
      if (declared > maxBytes) {
        throw new ApiError(
          413,
          "download_too_large",
          "The download exceeds the browser memory ceiling.",
        );
      }
    }

    const chunks: Uint8Array[] = [];
    let total = 0;
    if (response.body === null) {
      const chunk = new Uint8Array(await response.arrayBuffer());
      if (chunk.byteLength > maxBytes) {
        throw new ApiError(413, "download_too_large", "The download exceeds the browser memory ceiling.");
      }
      chunks.push(chunk);
      total = chunk.byteLength;
    } else {
      const reader = response.body.getReader();
      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const next = total + value.byteLength;
          if (next > maxBytes) {
            await reader.cancel("browser download memory ceiling exceeded");
            throw new ApiError(413, "download_too_large", "The download exceeds the browser memory ceiling.");
          }
          chunks.push(value);
          total = next;
        }
      } finally {
        reader.releaseLock();
      }
    }
    const bytes = new Uint8Array(total);
    let offset = 0;
    for (const chunk of chunks) {
      bytes.set(chunk, offset);
      offset += chunk.byteLength;
    }
    return {
      bytes,
      contentType: response.headers.get("content-type"),
      contentLength,
    };
  }

  async loginChallenge(): Promise<LoginChallengeV1> {
    const raw = object(await this.json("/v1/auth/login-csrf"));
    if (typeof raw?.csrf_token !== "string" || typeof raw.expires_in !== "number") {
      throw new ContractValidationError("login challenge is invalid");
    }
    return { csrf_token: raw.csrf_token, expires_in: raw.expires_in };
  }

  async login(username: string, password: string): Promise<SessionV1> {
    const challenge = await this.loginChallenge();
    const raw = object(
      await this.json("/v1/auth/login", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": challenge.csrf_token,
        },
        body: JSON.stringify({ username, password }),
      }),
    );
    if (raw?.authenticated !== true || typeof raw.username !== "string" || typeof raw.csrf_token !== "string") {
      throw new ContractValidationError("login response is invalid");
    }
    this.csrfToken = raw.csrf_token;
    return { authenticated: true, username: raw.username, csrf_token: raw.csrf_token };
  }

  async restoreSession(): Promise<SessionV1> {
    const raw = object(await this.json("/v1/session"));
    if (raw?.authenticated !== true || typeof raw.username !== "string" || typeof raw.csrf_token !== "string") {
      throw new ContractValidationError("session response is invalid");
    }
    this.csrfToken = raw.csrf_token;
    return {
      authenticated: true,
      username: raw.username,
      csrf_token: raw.csrf_token,
      ...(typeof raw.absolute_expires_at === "number" ? { absolute_expires_at: raw.absolute_expires_at } : {}),
      ...(typeof raw.idle_expires_at === "number" ? { idle_expires_at: raw.idle_expires_at } : {}),
    };
  }

  async logout(): Promise<void> {
    await this.json("/v1/auth/logout", { method: "POST", headers: this.csrfHeaders() });
    this.clearSession();
  }

  async capabilities(): Promise<ServiceCapabilitiesV1> {
    this.interactiveCapability = null;
    this.targetDesignCapability = null;
    const { parseCapabilities } = await import("./schema");
    const capabilities = parseCapabilities(await this.json("/v1/capabilities"));
    this.interactiveCapability = capabilities.interactive;
    this.targetDesignCapability = capabilities.target_design;
    return capabilities;
  }

  async submitForward(
    request: TargetDesignRequestV1,
    idempotencyKey: string,
  ): Promise<ServiceJobV1> {
    const capability = this.targetDesignCapability;
    if (capability === null) {
      throw new ContractValidationError("target-design capability is unavailable");
    }
    const preset = capability.presets.find(
      (item) => item.preset_id === request.payload.design.preset_id,
    );
    const design = request.payload.design;
    const numerics = request.payload.numerics;
    const exportRequest = request.payload.export;
    const { validatePhysicalExport, validateTargetDesign } = await import(
      "@/domain/targetDesign"
    );
    const designValidation = preset === undefined
      ? null
      : validateTargetDesign(
          {
            ...structuredClone(design),
            matching_point_count: numerics.matching_point_count,
            matching_eta: numerics.matching_eta,
          },
          preset,
          capability,
        );
    const physicalValidation = exportRequest.physical_export === null
      ? null
      : validatePhysicalExport(exportRequest.physical_export, capability);
    if (
      request.contract_version !== capability.contract_version ||
      preset === undefined ||
      designValidation === null ||
      !designValidation.valid ||
      typeof exportRequest.experimental_geqdsk !== "boolean"
      || (exportRequest.experimental_geqdsk
        ? exportRequest.physical_export === null
        : exportRequest.physical_export !== null)
      || (physicalValidation !== null && !physicalValidation.valid)
    ) {
      throw new ContractValidationError(
        "target-design request is outside the published dynamic topology or export contract",
      );
    }
    const { parseJobEnvelope } = await import("./schema");
    const { job } = parseJobEnvelope(
      await this.json("/v1/jobs", {
        method: "POST",
        headers: this.csrfHeaders({
          "Content-Type": "application/json",
          "Idempotency-Key": idempotencyKey,
        }),
        body: JSON.stringify(request),
      }),
    );
    if (job.kind !== "forward") {
      throw new ContractValidationError(
        "target-design request was admitted as the wrong job kind",
      );
    }
    return job;
  }

  async preview(request: PreviewRequestV1, signal?: AbortSignal): Promise<PreviewSuccessV1> {
    const capability = this.interactiveCapability;
    if (capability === null) {
      throw new ContractValidationError("accepted interactive capability is unavailable");
    }
    const deltas = validateCurrentRequest(request, capability);
    const { parseKernelResponse } = await import("./schema");
    const response = parseKernelResponse(
      await this.json("/v1/preview", {
        method: "POST",
        headers: this.csrfHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(request),
        ...(signal === undefined ? {} : { signal }),
      }),
    );
    if (
      !response.success ||
      response.operation !== "preview" ||
      response.request_id !== request.request_id ||
      response.truth.is_equilibrium ||
      response.truth.geqdsk_export_allowed ||
      response.provenance.case_id !== capability.case_id ||
      response.provenance.domain_certificate_id !== request.payload.domain_certificate_id ||
      response.provenance.exact_anchor_id !== request.payload.exact_anchor_id ||
      response.data.case_id !== capability.case_id ||
      !identicalArray(response.data.group_ids, capability.group_ids) ||
      !identicalArray(response.data.baseline_currents_hat, capability.baseline_currents_hat) ||
      !identicalArray(response.data.delta_currents_hat, deltas) ||
      !identicalArray(
        response.data.currents_hat,
        capability.baseline_currents_hat.map((baseline, index) => baseline + (deltas[index] as number)),
      ) ||
      response.data.diagnostics.per_group_trust_radii_hat.length !== capability.group_ids.length
    ) {
      throw new ContractValidationError("preview truth, capability or request identity is invalid");
    }
    return response;
  }

  async submitExact(request: ExactRequestV1, idempotencyKey: string): Promise<ServiceJobV1> {
    const capability = this.interactiveCapability;
    if (capability === null) {
      throw new ContractValidationError("accepted interactive capability is unavailable");
    }
    validateCurrentRequest(request, capability);
    const { parseJobEnvelope } = await import("./schema");
    const { job } = parseJobEnvelope(
      await this.json("/v1/jobs", {
        method: "POST",
        headers: this.csrfHeaders({
          "Content-Type": "application/json",
          "Idempotency-Key": idempotencyKey,
        }),
        body: JSON.stringify(request),
      }),
    );
    if (job.kind !== "exact") {
      throw new ContractValidationError("exact request was admitted as the wrong job kind");
    }
    return job;
  }

  async submitExperimentalExact(
    request: ExperimentalExactRequestV1,
    idempotencyKey: string,
  ): Promise<ServiceJobV1> {
    const capability = this.targetDesignCapability;
    const preset = capability?.presets.find(
      (item) => item.preset_id === request.payload.design.preset_id,
    );
    const { currentGroupIds, validateTargetDesign } = await import(
      "@/domain/targetDesign"
    );
    const draft = {
      ...structuredClone(request.payload.design),
      matching_point_count: request.payload.numerics.matching_point_count,
      matching_eta: request.payload.numerics.matching_eta,
    };
    const groups = preset === undefined ? [] : currentGroupIds(draft);
    const deltas = groups.map((group) => request.payload.delta_currents_hat[group]);
    if (
      capability === null ||
      request.contract_version !== capability.contract_version ||
      preset === undefined ||
      !validateTargetDesign(draft, preset, capability).valid ||
      Object.keys(request.payload.delta_currents_hat).length !== groups.length ||
      Object.keys(request.payload.delta_currents_hat).some(
        (group) => !groups.includes(group),
      ) ||
      deltas.some(
        (delta) =>
          typeof delta !== "number" ||
          !Number.isFinite(delta) ||
          Math.abs(delta) > 1000,
      )
    ) {
      throw new ContractValidationError("accepted target-design capability is unavailable or incompatible");
    }
    const { parseJobEnvelope } = await import("./schema");
    const { job } = parseJobEnvelope(
      await this.json("/v1/jobs", {
        method: "POST",
        headers: this.csrfHeaders({
          "Content-Type": "application/json",
          "Idempotency-Key": idempotencyKey,
        }),
        body: JSON.stringify(request),
      }),
    );
    if (job.kind !== "experimental_exact") {
      throw new ContractValidationError("experimental exact request was admitted as the wrong job kind");
    }
    return job;
  }

  async submitExactGEQDSK(request: ExactGEQDSKRequestV1, idempotencyKey: string): Promise<ServiceJobV1> {
    const capability = this.interactiveCapability;
    if (capability === null) {
      throw new ContractValidationError("accepted interactive capability is unavailable");
    }
    validateCurrentRequest(request, capability);
    const [{ default: acceptedGeqdskPreset }, { canonicalJsonBytes }] = await Promise.all([
      import("@/generated/accepted-geqdsk-preset"),
      import("@/data/json"),
    ]);
    const actual = canonicalJsonBytes(request.payload.physical_config);
    const accepted = canonicalJsonBytes(acceptedGeqdskPreset.physical_config);
    if (actual.length !== accepted.length || actual.some((item, index) => item !== accepted[index])) {
      throw new ContractValidationError("physical GEQDSK config differs from the accepted explicit preset");
    }
    const { parseJobEnvelope } = await import("./schema");
    const { job } = parseJobEnvelope(
      await this.json("/v1/jobs", {
        method: "POST",
        headers: this.csrfHeaders({
          "Content-Type": "application/json",
          "Idempotency-Key": idempotencyKey,
        }),
        body: JSON.stringify(request),
      }),
    );
    if (job.kind !== "exact_geqdsk") {
      throw new ContractValidationError("exact GEQDSK request was admitted as the wrong job kind");
    }
    return job;
  }

  async artifactManifest(jobId: string, signal?: AbortSignal): Promise<DownloadResponse> {
    const { MAX_MANIFEST_BYTES } = await import("@/data/artifacts");
    return this.binary(
      `/v1/jobs/${encodeURIComponent(jobId)}/artifact-manifest`,
      MAX_MANIFEST_BYTES,
      signal,
    );
  }

  async artifact(
    jobId: string,
    relativePath: string,
    maxBytes: number,
    signal?: AbortSignal,
  ): Promise<DownloadResponse> {
    const { artifactRequestPath } = await import("@/data/artifacts");
    return this.binary(artifactRequestPath(jobId, relativePath), maxBytes, signal);
  }

  async job(jobId: string): Promise<ServiceJobV1> {
    const { parseJobEnvelope } = await import("./schema");
    return parseJobEnvelope(await this.json(`/v1/jobs/${encodeURIComponent(jobId)}`)).job;
  }

  async cancel(jobId: string): Promise<ServiceJobV1> {
    const { parseJobEnvelope } = await import("./schema");
    return parseJobEnvelope(
      await this.json(`/v1/jobs/${encodeURIComponent(jobId)}/cancel`, {
        method: "POST",
        headers: this.csrfHeaders(),
      }),
    ).job;
  }
}

export function requestId(prefix: "preview" | "forward" | "response-baseline" | "exact" | "experimental-exact" | "geqdsk"): string {
  return `${prefix}-${crypto.randomUUID()}`.slice(0, 64);
}

export function idempotencyKey(): string {
  return `ofl-${crypto.randomUUID()}`;
}
