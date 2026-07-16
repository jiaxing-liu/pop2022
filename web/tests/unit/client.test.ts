import { describe, expect, it, vi } from "vitest";

import { ApiClient } from "@/api/client";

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
});
