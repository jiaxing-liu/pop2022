import { ContractValidationError } from "./errors";
import type {
  ExactRequestV1,
  LoginChallengeV1,
  PreviewRequestV1,
  PreviewSuccessV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
  SessionV1,
} from "./types";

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

export class ApiClient {
  private csrfToken: string | null = null;

  constructor(
    readonly origin: string,
    private readonly fetchImpl: Fetch = globalThis.fetch.bind(globalThis) as Fetch,
  ) {}

  clearSession(): void {
    this.csrfToken = null;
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
    const { parseCapabilities } = await import("./schema");
    return parseCapabilities(await this.json("/v1/capabilities"));
  }

  async preview(request: PreviewRequestV1, signal?: AbortSignal): Promise<PreviewSuccessV1> {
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
      response.truth.geqdsk_export_allowed
    ) {
      throw new ContractValidationError("preview truth or request identity is invalid");
    }
    return response;
  }

  async submitExact(request: ExactRequestV1, idempotencyKey: string): Promise<ServiceJobV1> {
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
    return job;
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

export function requestId(prefix: "preview" | "exact"): string {
  return `${prefix}-${crypto.randomUUID()}`.slice(0, 64);
}

export function idempotencyKey(): string {
  return `ofl-${crypto.randomUUID()}`;
}
