import { describe, expect, it } from "vitest";

import { clientPollingBudgetMs } from "@/explorer/polling";

describe("exact-job polling budget", () => {
  it("adds bounded transport grace without trusting an oversized service value", () => {
    expect(clientPollingBudgetMs(900)).toBe(930_000);
    expect(clientPollingBudgetMs(60)).toBe(90_000);
    expect(clientPollingBudgetMs(10_000)).toBe(930_000);
  });

  it("rejects an invalid service deadline", () => {
    expect(() => clientPollingBudgetMs(0)).toThrow(/positive/);
    expect(() => clientPollingBudgetMs(Number.POSITIVE_INFINITY)).toThrow(/finite/);
  });
});
