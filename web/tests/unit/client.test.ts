import { describe, expect, it, vi } from "vitest";

import { ApiClient } from "@/api/client";
import type { PreviewRequestV1 } from "@/api/types";
import {
  addCoil,
  currentGroupIds,
  draftFromPreset,
  makeExperimentalExactRequest,
  makeForwardRequest,
} from "@/domain/targetDesign";
import { forwardJob, interactive, previewResponse, responseJacobian, serviceCapabilities, targetDesign } from "../fixtures";

describe("API transport", () => {
  it("invokes a native-style fetch with globalThis rather than the ApiClient receiver", async () => {
    const nativeStyle = vi.fn(function (this: unknown) {
      if (this !== globalThis) throw new TypeError("Illegal invocation");
      return Promise.resolve(new Response(JSON.stringify({ authenticated: true, username: "jxliu", csrf_token: "csrf" }), { status: 200, headers: { "Content-Type": "application/json" } }));
    });
    const original = globalThis.fetch;
    globalThis.fetch = nativeStyle as typeof fetch;
    try {
      const client = new ApiClient("https://api.openfusionlab.com");
      await expect(client.restoreSession()).resolves.toMatchObject({ username: "jxliu" });
      expect(nativeStyle).toHaveBeenCalledOnce();
      expect(nativeStyle.mock.contexts[0]).toBe(globalThis);
    } finally {
      globalThis.fetch = original;
    }
  });

  it("uses credentialed requests and the one-use login challenge without persisting a password", async () => {
    const calls: Array<{ url: string; init: RequestInit | undefined }> = [];
    const responses = [
      { csrf_token: "login-csrf", expires_in: 300 },
      { authenticated: true, username: "jxliu", csrf_token: "session-csrf" },
    ];
    const transport = vi.fn((input: URL | RequestInfo, init?: RequestInit) => {
      calls.push({ url: String(input), init });
      return Promise.resolve(new Response(JSON.stringify(responses.shift()), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }));
    });
    const client = new ApiClient("https://api.openfusionlab.com", transport as typeof fetch);

    await expect(client.login("jxliu", "temporary-test-secret")).resolves.toMatchObject({ username: "jxliu" });
    expect(calls).toHaveLength(2);
    expect(calls.every(({ init }) => init?.credentials === "include")).toBe(true);
    expect(calls[0]?.url).toBe("https://api.openfusionlab.com/v1/auth/login-csrf");
    expect(calls[1]?.init?.headers).toMatchObject({
      "Content-Type": "application/json",
      "X-CSRF-Token": "login-csrf",
    });
    expect(calls[1]?.init?.body).toBe(JSON.stringify({ username: "jxliu", password: "temporary-test-secret" }));
    expect(Object.keys(localStorage)).toEqual([]);
    expect(Object.keys(sessionStorage)).toEqual([]);
  });

  it("binds preview responses to the accepted capability and submitted signed deltas", async () => {
    let mutation: "provenance" | "groups" = "provenance";
    const request: PreviewRequestV1 = {
      contract_version: "1.0.0",
      request_id: "preview-binding-test",
      operation: "preview",
      payload: {
        domain_certificate_id: interactive.domain_certificate_id,
        exact_anchor_id: interactive.exact_anchor_id,
        delta_currents_hat: Object.fromEntries(interactive.group_ids.map((group) => [group, 0])),
        include_response_jacobian: false,
      },
    };
    const transport = vi.fn((input: URL | RequestInfo) => {
      const pathname = new URL(String(input)).pathname;
      let value: unknown;
      if (pathname === "/v1/session") {
        value = { authenticated: true, username: "jxliu", csrf_token: "csrf" };
      } else if (pathname === "/v1/capabilities") {
        value = serviceCapabilities;
      } else {
        const response = previewResponse(request.request_id);
        if (mutation === "provenance") {
          response.provenance.domain_certificate_id = "0".repeat(64);
        } else {
          response.data.group_ids = [...response.data.group_ids].reverse();
        }
        value = response;
      }
      return Promise.resolve(new Response(JSON.stringify(value), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }));
    });
    const client = new ApiClient("https://api.openfusionlab.com", transport as typeof fetch);
    await client.restoreSession();
    await client.capabilities();

    await expect(client.preview(request)).rejects.toThrow(/capability or request identity/);
    mutation = "groups";
    await expect(client.preview(request)).rejects.toThrow(/capability or request identity/);
  });

  it("accepts an opt-in Jacobian and Kernel trust radii distinct from input scales", async () => {
    const request: PreviewRequestV1 = {
      contract_version: "1.0.0",
      request_id: "preview-distinct-radii",
      operation: "preview",
      payload: {
        domain_certificate_id: interactive.domain_certificate_id,
        exact_anchor_id: interactive.exact_anchor_id,
        delta_currents_hat: Object.fromEntries(interactive.group_ids.map((group) => [group, 0])),
        include_response_jacobian: true,
      },
    };
    const transport = vi.fn((input: URL | RequestInfo) => {
      const pathname = new URL(String(input)).pathname;
      const value = pathname === "/v1/session"
        ? { authenticated: true, username: "jxliu", csrf_token: "csrf" }
        : pathname === "/v1/capabilities"
          ? serviceCapabilities
          : (() => {
              const response = previewResponse(request.request_id);
              response.data.diagnostics.per_group_trust_radii_hat = response.data.diagnostics.per_group_trust_radii_hat.map((value) => value * 0.9);
              response.data.response_jacobian = structuredClone(responseJacobian);
              return response;
            })();
      return Promise.resolve(new Response(JSON.stringify(value), { status: 200, headers: { "Content-Type": "application/json" } }));
    });
    const client = new ApiClient("https://api.openfusionlab.com", transport as typeof fetch);
    await client.restoreSession();
    await client.capabilities();
    await expect(client.preview(request)).resolves.toMatchObject({ request_id: request.request_id });
  });

  it("streams downloads under the signed byte ceiling and rejects oversized bodies", async () => {
    const small = new ApiClient(
      "https://api.openfusionlab.com",
      vi.fn(() => Promise.resolve(new Response(new Uint8Array([1, 2, 3]), {
        status: 200,
        headers: { "Content-Type": "application/octet-stream" },
      }))) as typeof fetch,
    );
    await expect(small.artifact("job-1", "result.bin", 3)).resolves.toMatchObject({
      bytes: new Uint8Array([1, 2, 3]),
    });
    await expect(small.artifact("job-1", "result.bin", 2)).rejects.toMatchObject({
      code: "download_too_large",
      status: 413,
    });

    const declared = new ApiClient(
      "https://api.openfusionlab.com",
      vi.fn(() => Promise.resolve(new Response(new Uint8Array([1]), {
        status: 200,
        headers: {
          "Content-Length": "4",
          "Content-Type": "application/octet-stream",
        },
      }))) as typeof fetch,
    );
    await expect(declared.artifact("job-1", "result.bin", 3)).rejects.toMatchObject({
      code: "download_too_large",
      status: 413,
    });
  });

  it("admits a valid bounded dynamic topology and rejects a forged topology", async () => {
    const preset = targetDesign.presets[0]!;
    const request = makeForwardRequest(
      "forward-client-test",
      draftFromPreset(preset),
      targetDesign,
    );
    const calls: string[] = [];
    const transport = vi.fn((input: URL | RequestInfo) => {
      const pathname = new URL(String(input)).pathname;
      calls.push(pathname);
      const value = pathname === "/v1/session"
        ? { authenticated: true, username: "jxliu", csrf_token: "csrf" }
        : pathname === "/v1/capabilities"
          ? serviceCapabilities
          : { job: forwardJob("queued", request.request_id), created: true };
      return Promise.resolve(new Response(JSON.stringify(value), { status: pathname === "/v1/jobs" ? 201 : 200, headers: { "Content-Type": "application/json" } }));
    });
    const client = new ApiClient("https://api.openfusionlab.com", transport as typeof fetch);
    await client.restoreSession();
    await client.capabilities();

    await expect(client.submitForward(request, "forward-client-key-123")).resolves.toMatchObject({ kind: "forward" });
    const dynamicDraft = draftFromPreset(preset);
    addCoil(dynamicDraft, preset.symmetry);
    const dynamic = makeForwardRequest("forward-client-dynamic", dynamicDraft, targetDesign);
    await expect(client.submitForward(dynamic, "forward-client-key-234")).resolves.toMatchObject({ kind: "forward" });
    const forged = structuredClone(request);
    forged.payload.design.filaments[0]!.id = "PF2U";
    await expect(client.submitForward(forged, "forward-client-key-456")).rejects.toThrow(/topology/);
    expect(calls.filter((path) => path === "/v1/jobs")).toHaveLength(2);
  });

  it("validates experimental topology and typed currents without treating JSON key order as physics", async () => {
    const preset = targetDesign.presets[0]!;
    const draft = draftFromPreset(preset);
    addCoil(draft, preset.symmetry);
    const groups = currentGroupIds(draft);
    const request = makeExperimentalExactRequest(
      "experimental-client-test",
      draft,
      Object.fromEntries(groups.map((group, index) => [group, index === 0 ? 0.5 : 0])),
    );
    const calls: string[] = [];
    const transport = vi.fn((input: URL | RequestInfo) => {
      const pathname = new URL(String(input)).pathname;
      calls.push(pathname);
      const value = pathname === "/v1/session"
        ? { authenticated: true, username: "jxliu", csrf_token: "csrf" }
        : pathname === "/v1/capabilities"
          ? serviceCapabilities
          : { job: { ...forwardJob("queued", request.request_id), kind: "experimental_exact" }, created: true };
      return Promise.resolve(new Response(JSON.stringify(value), { status: pathname === "/v1/jobs" ? 201 : 200, headers: { "Content-Type": "application/json" } }));
    });
    const client = new ApiClient("https://api.openfusionlab.com", transport as typeof fetch);
    await client.restoreSession();
    await client.capabilities();

    await expect(client.submitExperimentalExact(request, "experimental-client-key-123")).resolves.toMatchObject({ kind: "experimental_exact" });

    const reordered = structuredClone(request);
    reordered.payload.delta_currents_hat = Object.fromEntries(
      [...groups].reverse().map((group) => [group, 0]),
    );
    await expect(client.submitExperimentalExact(reordered, "experimental-client-key-234"))
      .resolves.toMatchObject({ kind: "experimental_exact" });

    const missing = structuredClone(request);
    delete missing.payload.delta_currents_hat[groups[0]!];
    await expect(client.submitExperimentalExact(missing, "experimental-client-key-missing"))
      .rejects.toThrow(/incompatible/);

    const excessive = structuredClone(request);
    excessive.payload.delta_currents_hat[groups[0]!] = 1000.01;
    await expect(client.submitExperimentalExact(excessive, "experimental-client-key-345")).rejects.toThrow(/incompatible/);
    expect(calls.filter((path) => path === "/v1/jobs")).toHaveLength(2);
  });
});
