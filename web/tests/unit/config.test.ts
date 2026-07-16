import { describe, expect, it } from "vitest";

import { parseApiOrigin } from "@/config";

describe("API origin", () => {
  it("normalizes an exact HTTPS origin", () => expect(parseApiOrigin("https://api.openfusionlab.com/", true)).toBe("https://api.openfusionlab.com"));
  it("rejects HTTP in production", () => expect(() => parseApiOrigin("http://api.openfusionlab.com", true)).toThrow(/HTTPS/));
  it("rejects paths, queries and credentials", () => {
    for (const value of ["https://api.openfusionlab.com/v1", "https://api.openfusionlab.com?x=1", "https://u:p@api.openfusionlab.com"]) {
      expect(() => parseApiOrigin(value, true)).toThrow(/origin/);
    }
  });
});
