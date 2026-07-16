import { describe, expect, it, vi } from "vitest";

import {
  legacyRedirectTarget,
  PRIMARY_SITE_ORIGIN,
  redirectLegacyOrigin,
} from "@/legacyOrigin";

const location = (origin: string, pathname = "/", search = "", hash = "") => ({
  origin,
  pathname,
  search,
  hash,
});

describe("legacy production origin", () => {
  it("preserves path, query and fragment on the exact old origin", () => {
    expect(legacyRedirectTarget(location(
      "https://openfusionlab.com",
      "/explorer",
      "?case=symmetric",
      "#downloads",
    ))).toBe(`${PRIMARY_SITE_ORIGIN}/explorer?case=symmetric#downloads`);
  });

  it("does not redirect the primary host, development or lookalike origins", () => {
    for (const origin of [
      PRIMARY_SITE_ORIGIN,
      "http://localhost:5173",
      "https://openfusionlab.com.attacker.invalid",
      "https://www.openfusionlab.com",
    ]) {
      expect(legacyRedirectTarget(location(origin))).toBeNull();
    }
  });

  it("invokes replace once and otherwise leaves navigation untouched", () => {
    const replace = vi.fn();
    expect(redirectLegacyOrigin(location("https://openfusionlab.com", "/model"), replace)).toBe(true);
    expect(replace).toHaveBeenCalledWith(`${PRIMARY_SITE_ORIGIN}/model`);
    expect(redirectLegacyOrigin(location(PRIMARY_SITE_ORIGIN), replace)).toBe(false);
    expect(replace).toHaveBeenCalledTimes(1);
  });
});
