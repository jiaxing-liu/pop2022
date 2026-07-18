import type { Page, Route } from "@playwright/test";

import {
  exactArtifact,
  exactGEQDSKResponse,
  exactManifestSha256,
  exactResponse,
  experimentalExactResponse,
  forwardArtifact,
  forwardCoilArtifact,
  forwardExperimentalArtifacts,
  forwardJob,
  forwardManifestSha256,
  forwardResponse,
  geqdskArtifacts,
  geqdskManifestSha256,
  interactive,
  job,
  previewResponse,
  responseJacobian,
  serviceCapabilities,
} from "../fixtures";
import type { ServiceJobV1 } from "@/api/types";
import { prettyJsonBytes } from "@/data/json";

export interface MockOptions {
  authenticated?: boolean;
  exactOutcome?: "success" | "failed" | "running" | "timed_out" | "interrupted";
  exactWarning?: boolean;
  capabilityMutation?: (value: Record<string, any>) => void;
  capabilityOffline?: boolean;
  previewDelay?: (requestNumber: number) => number;
  previewUnauthorized?: boolean;
  previewFailure?: boolean;
  previewWarning?: boolean;
  forwardWarning?: boolean;
  rejectLogin?: boolean;
  admissionRejected?: boolean;
  manifestTampered?: boolean;
  artifactTampered?: boolean;
  artifactDelayMs?: number;
  previewResponseDocument?: Record<string, any>;
}

export interface MockLog {
  previewRequests: Array<Record<string, any>>;
  exactRequests: Array<Record<string, any>>;
  forwardRequests: Array<Record<string, any>>;
  exactIdempotencyKeys: string[];
  loginBodies: Array<{ username: string | null; passwordPresent: boolean }>;
  pollCount: number;
  cancelCount: number;
}

const originHeaders = {
  "Access-Control-Allow-Origin": "http://127.0.0.1:4184",
  "Access-Control-Allow-Credentials": "true",
  "Access-Control-Allow-Headers": "content-type, idempotency-key, x-csrf-token",
  "Access-Control-Allow-Methods": "GET, POST",
  "Content-Type": "application/json",
  "Cache-Control": "no-store",
};

async function fulfill(route: Route, value: unknown, status = 200) {
  await route.fulfill({ status, headers: originHeaders, body: JSON.stringify(value) });
}

export async function installMockService(page: Page, options: MockOptions = {}): Promise<MockLog> {
  const log: MockLog = { previewRequests: [], exactRequests: [], forwardRequests: [], exactIdempotencyKeys: [], loginBodies: [], pollCount: 0, cancelCount: 0 };
  let authenticated = options.authenticated ?? true;
  let exactRequestId = "exact-test";
  let exactDeltas = interactive.group_ids.map(() => 0);
  let activeOperation: "forward" | "exact" | "exact_geqdsk" | "experimental_exact" = "exact";
  let activeExperimentalGroups: string[] = [];
  let activeExperimentalBaseline: number[] = [];
  let activeExperimentalPreset = "symmetric_baseline";
  let activeJob: ServiceJobV1 = job("queued", exactRequestId);
  let activePollCount = 0;
  let jobCounter = 0;
  const publishedJobs = new Map<string, ServiceJobV1>();

  await page.route("https://api.openfusionlab.com/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (request.method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: originHeaders, body: "" });
      return;
    }
    if (url.pathname === "/v1/session") {
      if (!authenticated) {
        await fulfill(route, { error: { code: "authentication_required", message: "valid session required" } }, 401);
      } else {
        await fulfill(route, { authenticated: true, username: "jxliu", csrf_token: "session-csrf", absolute_expires_at: 9999999999, idle_expires_at: 9999999999 });
      }
      return;
    }
    if (url.pathname === "/v1/auth/login-csrf") {
      await fulfill(route, { csrf_token: "login-csrf", expires_in: 300 });
      return;
    }
    if (url.pathname === "/v1/auth/login" && request.method() === "POST") {
      const body = request.postDataJSON() as Record<string, unknown>;
      log.loginBodies.push({
        username: typeof body.username === "string" ? body.username : null,
        passwordPresent: typeof body.password === "string" && body.password.length > 0,
      });
      if (options.rejectLogin) {
        await fulfill(route, { error: { code: "invalid_credentials", message: "Authentication failed." } }, 401);
      } else {
        authenticated = true;
        await fulfill(route, { authenticated: true, username: "jxliu", csrf_token: "session-csrf" });
      }
      return;
    }
    if (url.pathname === "/v1/auth/logout") {
      authenticated = false;
      await fulfill(route, { authenticated: false });
      return;
    }
    if (!authenticated) {
      await fulfill(route, { error: { code: "authentication_required", message: "valid session required" } }, 401);
      return;
    }
    if (url.pathname === "/v1/capabilities") {
      if (options.capabilityOffline) {
        await route.abort("connectionfailed");
        return;
      }
      const capability = structuredClone(serviceCapabilities) as unknown as Record<string, any>;
      options.capabilityMutation?.(capability);
      await fulfill(route, capability);
      return;
    }
    if (url.pathname === "/v1/preview" && request.method() === "POST") {
      if (options.previewUnauthorized) {
        await fulfill(route, { error: { code: "authentication_required", message: "session expired" } }, 401);
        return;
      }
      const body = request.postDataJSON() as Record<string, any>;
      log.previewRequests.push(body);
      if (options.previewFailure) {
        await fulfill(route, { error: { code: "preview_unavailable", message: "The preview engine rejected the request." } }, 503);
        return;
      }
      const delay = options.previewDelay?.(log.previewRequests.length) ?? 0;
      if (delay) await new Promise((resolve) => setTimeout(resolve, delay));
      const response = options.previewResponseDocument === undefined
        ? previewResponse(body.request_id as string)
        : structuredClone(options.previewResponseDocument);
      response.request_id = body.request_id as string;
      const deltas = interactive.group_ids.map(
        (group) => body.payload.delta_currents_hat[group] as number,
      );
      response.data.delta_currents_hat = deltas;
      response.data.currents_hat = interactive.baseline_currents_hat.map(
        (baseline, index) => baseline + (deltas[index] as number),
      );
      response.data.response_jacobian = body.payload.include_response_jacobian
        ? structuredClone(responseJacobian)
        : null;
      if (options.previewWarning) response.warnings = ["Preview is near the qualified trust margin."];
      await fulfill(route, response);
      return;
    }
    if (url.pathname === "/v1/jobs" && request.method() === "POST") {
      if (options.admissionRejected) {
        await fulfill(route, { error: { code: "queue_full", message: "The bounded exact queue is full." } }, 429);
        return;
      }
      const body = request.postDataJSON() as Record<string, any>;
      if (body.operation === "forward") log.forwardRequests.push(body);
      else log.exactRequests.push(body);
      log.exactIdempotencyKeys.push(request.headers()["idempotency-key"] ?? "");
      exactRequestId = body.request_id as string;
      activeOperation = body.operation as "forward" | "exact" | "exact_geqdsk" | "experimental_exact";
      if (activeOperation === "experimental_exact") {
        activeExperimentalPreset = body.payload.design.preset_id as string;
        activeExperimentalGroups = [
          ...new Set(
            (body.payload.design.filaments as Array<{ group_id: string }>).map(
              (item) => item.group_id,
            ),
          ),
        ];
        const seed = forwardResponse("experimental-seed", activeExperimentalPreset);
        activeExperimentalBaseline = activeExperimentalPreset === "symmetric_baseline"
          && activeExperimentalGroups.length === interactive.group_ids.length
          && activeExperimentalGroups.every((group, index) => group === interactive.group_ids[index])
          ? [...interactive.baseline_currents_hat]
          : activeExperimentalGroups.map(
              (group, index) => seed.data.pf_currents_hat[group] ?? (index % 2 === 0 ? -(index + 1) : index + 1),
            );
        exactDeltas = activeExperimentalGroups.map(
          (group) => body.payload.delta_currents_hat[group] as number,
        );
      } else if (activeOperation !== "forward") {
        exactDeltas = interactive.group_ids.map(
          (group) => body.payload.delta_currents_hat[group] as number,
        );
      }
      jobCounter += 1;
      activePollCount = 0;
      activeJob = activeOperation === "forward"
        ? { ...forwardJob("queued", exactRequestId), id: `job-${String(jobCounter).padStart(16, "0")}` }
        : { ...job("queued", exactRequestId), id: `job-${String(jobCounter).padStart(16, "0")}`, kind: activeOperation };
      await fulfill(route, { job: activeJob, created: true }, 201);
      return;
    }
    if (url.pathname.endsWith("/cancel") && request.method() === "POST") {
      log.cancelCount += 1;
      activeJob = { ...activeJob, state: "cancel_requested", updated_at: activeJob.updated_at + 1 };
      await fulfill(route, { job: activeJob });
      return;
    }
    if (url.pathname.endsWith("/artifact-manifest") && request.method() === "GET") {
      const requestedJobId = url.pathname.split("/")[3] ?? "";
      const published = publishedJobs.get(requestedJobId);
      if (published?.state !== "succeeded" || published.result === null) {
        await fulfill(route, { error: { code: "artifact_manifest_not_found", message: "artifact manifest does not exist" } }, 404);
        return;
      }
      const geqdsk = published.kind === "exact_geqdsk";
      const experimental = published.kind === "experimental_exact";
      const forward = published.kind === "forward";
      const manifest = {
        artifacts: forward ? published.result.artifacts : geqdsk ? [...geqdskArtifacts] : [exactArtifact],
        format_version: "1.0.0",
        kernel_version: "1.2.0",
        operation: forward ? "forward" : geqdsk ? "exact_geqdsk" : experimental ? "experimental_exact" : "exact",
        request_sha256: forward ? "d".repeat(64) : geqdsk ? "e".repeat(64) : "f".repeat(64),
      };
      const bytes = prettyJsonBytes(manifest);
      const body = new TextDecoder().decode(options.manifestTampered ? new TextEncoder().encode("{}\n") : bytes);
      await route.fulfill({ status: 200, headers: { ...originHeaders, "Content-Length": String(new TextEncoder().encode(body).length), "X-Content-SHA256": forward ? forwardManifestSha256 : geqdsk ? geqdskManifestSha256 : exactManifestSha256 }, body });
      return;
    }
    if (url.pathname.includes("/artifacts/") && request.method() === "GET") {
      const requestedJobId = url.pathname.split("/")[3] ?? "";
      if (!publishedJobs.has(requestedJobId)) {
        await fulfill(route, { error: { code: "artifact_not_found", message: "artifact does not exist" } }, 404);
        return;
      }
      const relative = decodeURIComponent(url.pathname.split("/artifacts/")[1] ?? "");
      const contents: Record<string, { body: string; media: string }> = {
        "result.json": { body: options.artifactTampered ? "[]\n" : "{}\n", media: "application/json" },
        "forward/result.json": { body: options.artifactTampered ? "[]\n" : "{}\n", media: "application/json" },
        [forwardCoilArtifact.relative_path]: { body: options.artifactTampered ? "bad\n" : "group_id,current_hat\n", media: forwardCoilArtifact.media_type },
        "geqdsk/gfile": { body: options.artifactTampered ? "bad-gfile\n" : "fixture-gfile\n", media: "application/x-geqdsk" },
        [forwardExperimentalArtifacts[0].relative_path]: { body: options.artifactTampered ? "bad-gfile\n" : "fixture-gfile\n", media: forwardExperimentalArtifacts[0].media_type },
        [forwardExperimentalArtifacts[1].relative_path]: { body: options.artifactTampered ? "[]\n" : "{}\n", media: forwardExperimentalArtifacts[1].media_type },
        [forwardExperimentalArtifacts[2].relative_path]: { body: options.artifactTampered ? "bad\n" : "npz\n", media: forwardExperimentalArtifacts[2].media_type },
      };
      const item = contents[relative];
      if (item === undefined) {
        await fulfill(route, { error: { code: "artifact_not_found", message: "artifact does not exist" } }, 404);
        return;
      }
      if (options.artifactDelayMs) {
        await new Promise((resolve) => setTimeout(resolve, options.artifactDelayMs));
      }
      await route.fulfill({ status: 200, headers: { ...originHeaders, "Content-Type": item.media, "Content-Length": String(new TextEncoder().encode(item.body).length) }, body: item.body });
      return;
    }
    if (url.pathname.startsWith("/v1/jobs/") && request.method() === "GET") {
      log.pollCount += 1;
      activePollCount += 1;
      const completionPollCount = activeOperation === "exact_geqdsk" ? 3 : 2;
      if (activeJob.state === "cancel_requested") {
        activeJob = { ...activeJob, state: "cancelled", finished_at: 4, updated_at: 4, progress: null };
      } else if (options.exactOutcome === "failed" && activePollCount >= completionPollCount) {
        activeJob = { ...activeJob, state: "failed", finished_at: 4, updated_at: 4, progress: null, error: { code: "nonlinear_nonconvergence", message: "Residual exceeded the accepted threshold; no result was published." } };
      } else if ((options.exactOutcome === "timed_out" || options.exactOutcome === "interrupted") && activePollCount >= completionPollCount) {
        activeJob = { ...activeJob, state: options.exactOutcome, finished_at: 4, updated_at: 4, progress: null, error: { code: options.exactOutcome, message: `The exact job was ${options.exactOutcome.replace("_", " ")}; no result was published.` } };
      } else if (options.exactOutcome !== "running" && activePollCount >= completionPollCount) {
        if (activeOperation === "forward") {
          const requestedPreset = log.forwardRequests.at(-1)?.payload.design.preset_id as string | undefined;
          const requestedExperimental = log.forwardRequests.at(-1)?.payload.export.experimental_geqdsk === true;
          const response = forwardResponse(
            exactRequestId,
            requestedPreset ?? "symmetric_baseline",
            requestedExperimental,
          );
          const submitted = log.forwardRequests.at(-1)!;
          const groups = [
            ...new Set(
              (submitted.payload.design.filaments as Array<{ group_id: string }>).map(
                (item) => item.group_id,
              ),
            ),
          ];
          const baseline = groups.map(
            (group, index) => response.data.pf_currents_hat[group] ?? (index % 2 === 0 ? -(index + 1) : index + 1),
          );
          response.data.pf_currents_hat = Object.fromEntries(
            [...groups].sort().map((group) => [group, baseline[groups.indexOf(group)] as number]),
          );
          response.data.response_baseline.group_ids = [...groups];
          response.data.response_baseline.baseline_currents_hat = [...baseline];
          response.data.response_baseline.per_group_scale_hat = groups.map(() => 0.1);
          response.data.numerics.coil_unknown_count = groups.length;
          response.data.numerics.response_matrix_shape[1] = groups.length;
          response.data.numerics.matching_point_count = submitted.payload.numerics.matching_point_count;
          response.data.numerics.matching_eta = submitted.payload.numerics.matching_eta;
          response.data.numerics.response_matrix_shape[0] = submitted.payload.numerics.matching_point_count;
          if (requestedExperimental && response.data.physical_export !== null) {
            const physical = submitted.payload.export.physical_export;
            response.data.physical_export.request!.scale_mode = physical.scale_mode;
            response.data.physical_export.request!.target_plasma_current_a = physical.target_plasma_current_a;
          }
          if (options.forwardWarning) {
            response.status = "success_with_warnings";
            response.warnings = [
              "PF matching condition number exceeds the preferred review threshold.",
              ...response.warnings,
            ];
          }
          activeJob = {
            ...forwardJob(
              "succeeded",
              exactRequestId,
              requestedPreset ?? "symmetric_baseline",
              requestedExperimental,
            ),
            id: activeJob.id,
            result: response,
          };
        } else {
          const response = activeOperation === "exact_geqdsk"
            ? exactGEQDSKResponse(exactRequestId)
            : activeOperation === "experimental_exact"
              ? experimentalExactResponse(
                  exactRequestId,
                  activeExperimentalPreset,
                  activeExperimentalGroups,
                  activeExperimentalBaseline.map(
                    (baseline, index) => baseline + (exactDeltas[index] as number),
                  ),
                )
              : exactResponse(exactRequestId);
          if (activeOperation !== "experimental_exact") {
            response.data.currents_hat = interactive.baseline_currents_hat.map(
              (baseline, index) => baseline + (exactDeltas[index] as number),
            );
          }
          if (options.exactWarning) response.warnings = ["Exact state is inside the accepted domain but close to a qualification margin."];
          activeJob = {
            ...job("succeeded", exactRequestId),
            id: activeJob.id,
            kind: activeOperation,
            result: response,
            artifact_manifest_sha256: response.artifact_manifest_sha256,
          };
        }
        publishedJobs.set(activeJob.id, activeJob);
      } else {
        activeJob = { ...activeJob, state: "running", attempt_count: 1, started_at: 2, updated_at: 3, progress: 42 };
      }
      await fulfill(route, { job: activeJob });
      return;
    }
    await fulfill(route, { error: { code: "not_found", message: "mock endpoint not found" } }, 404);
  });
  return log;
}
