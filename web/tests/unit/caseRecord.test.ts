import { expect, test } from "vitest";

import {
  caseRecordBytes,
  createCaseRecord,
  parseCaseRecord,
} from "@/data/caseRecord";
import { canonicalSha256 } from "@/data/json";
import { exactRequest, exactResponse, interactive, job } from "../fixtures";

async function record() {
  const request = exactRequest();
  const response = exactResponse();
  const completed = { ...job("succeeded"), result: response };
  return createCaseRecord({
    capability: interactive,
    request,
    job: completed,
    response,
    sourceServiceOrigin: "https://api.openfusionlab.com",
    savedAtUtc: "2026-07-16T00:00:00.000Z",
  });
}

async function rehash(value: any) {
  const { record_sha256: _ignored, ...body } = value;
  value.record_sha256 = await canonicalSha256(body);
  return value;
}

test("case record exports and strictly imports with identity preserved", async () => {
  const value = await record();
  const imported = await parseCaseRecord(caseRecordBytes(value), interactive);
  expect(imported.record_sha256).toBe(value.record_sha256);
  expect(imported.response.data.state_id).toBe("1".repeat(64));
  expect(imported.evidence_label).toContain("not recomputed");
});

test.each([
  ["record_sha256", "0".repeat(64)],
  ["source_service_origin", "https://api.openfusionlab.com/path"],
])("case import rejects mutated %s", async (field, replacement) => {
  const value = await record() as unknown as Record<string, unknown>;
  value[field] = replacement;
  await expect(parseCaseRecord(caseRecordBytes(value as never), interactive)).rejects.toThrow();
});

test("case import rejects request, state, artifact and secret forgeries", async () => {
  const mutations: Array<(value: any) => void> = [
    (value) => { value.request.payload.delta_currents_hat.PF1_pair = 1; },
    (value) => { value.response.data.state_id = "0".repeat(64); },
    (value) => { value.artifacts[0].sha256 = "0".repeat(64); },
    (value) => { value.password = "forbidden"; },
  ];
  for (const mutate of mutations) {
    const value = structuredClone(await record()) as any;
    mutate(value);
    await expect(parseCaseRecord(caseRecordBytes(value), interactive)).rejects.toThrow();
  }
});

test.each(["csrfToken", "csrf_token", "csrf-token", "cloudflareApiToken", "sessionToken"])(
  "case import rejects re-hashed secret alias %s",
  async (key) => {
    const value = structuredClone(await record()) as any;
    value.request.payload[key] = "forbidden";
    await rehash(value);
    await expect(parseCaseRecord(caseRecordBytes(value), interactive)).rejects.toThrow("secret");
  },
);

test("case import rejects re-hashed unknown nested fields", async () => {
  const mutations: Array<(value: any) => void> = [
    (value) => { value.request.extra = true; },
    (value) => { value.request.payload.extra = true; },
    (value) => { value.request.payload.delta_currents_hat.extra = 0; },
    (value) => { value.artifacts[0].extra = true; },
  ];
  for (const mutate of mutations) {
    const value = structuredClone(await record()) as any;
    mutate(value);
    await rehash(value);
    await expect(parseCaseRecord(caseRecordBytes(value), interactive)).rejects.toThrow("fields are invalid");
  }
});

test("case import rejects noncanonical JSON and unsupported capability", async () => {
  const value = await record();
  const compact = new TextEncoder().encode(JSON.stringify(value));
  await expect(parseCaseRecord(compact, interactive)).rejects.toThrow("canonical");
  const changed = structuredClone(interactive);
  changed.exact_anchor_id = "0".repeat(64);
  await expect(parseCaseRecord(caseRecordBytes(value), changed)).rejects.toThrow("capability");
});
