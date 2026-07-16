import { IDBFactory } from "fake-indexeddb";
import { expect, test } from "vitest";

import { createCaseRecord } from "@/data/caseRecord";
import { canonicalSha256 } from "@/data/json";
import {
  clearHistoryCases,
  deleteHistoryCase,
  listHistoryCases,
  loadHistoryCase,
  openCaseHistory,
  saveHistoryCase,
} from "@/data/history";
import { exactRequest, exactResponse, interactive, job } from "../fixtures";

async function makeRecord(index: number) {
  const request = exactRequest(`exact-history-${index}`);
  const response = exactResponse(`exact-history-${index}`);
  const completed = { ...job("succeeded", `exact-history-${index}`), id: `job-${index}`, result: response };
  return createCaseRecord({
    capability: interactive, request, job: completed, response,
    sourceServiceOrigin: "https://api.openfusionlab.com",
    savedAtUtc: new Date(Date.UTC(2026, 0, 1, 0, 0, index)).toISOString(),
  });
}

test("IndexedDB history persists, loads, deletes and clears validated records", async () => {
  const database = await openCaseHistory(new IDBFactory());
  const first = await makeRecord(1);
  expect(await saveHistoryCase(database, first, interactive)).toEqual({ trimmed: 0 });
  expect(await listHistoryCases(database)).toHaveLength(1);
  expect((await loadHistoryCase(database, first.record_sha256, interactive)).record_sha256).toBe(first.record_sha256);
  await deleteHistoryCase(database, first.record_sha256);
  expect(await listHistoryCases(database)).toHaveLength(0);
  await saveHistoryCase(database, await makeRecord(2), interactive);
  await clearHistoryCases(database);
  expect(await listHistoryCases(database)).toHaveLength(0);
  database.close();
});

test("IndexedDB history atomically trims to the newest twenty records", async () => {
  const database = await openCaseHistory(new IDBFactory());
  let totalTrimmed = 0;
  for (let index = 0; index < 21; index += 1) {
    totalTrimmed += (await saveHistoryCase(database, await makeRecord(index), interactive)).trimmed;
  }
  const list = await listHistoryCases(database);
  expect(list).toHaveLength(20);
  expect(totalTrimmed).toBe(1);
  expect(list.some((item) => item.label.includes("exact"))).toBe(true);
  database.close();
});

test("IndexedDB repository rejects a forged record before opening a write transaction", async () => {
  const database = await openCaseHistory(new IDBFactory());
  const forged = structuredClone(await makeRecord(1)) as any;
  forged.password = "must-not-be-stored";
  await expect(saveHistoryCase(database, forged, interactive)).rejects.toThrow("forbidden secret");
  expect(await listHistoryCases(database)).toHaveLength(0);
  database.close();
});

test("IndexedDB repository rejects a re-hashed nested secret before writing", async () => {
  const database = await openCaseHistory(new IDBFactory());
  const forged = structuredClone(await makeRecord(1)) as any;
  forged.request.payload.csrfToken = "must-not-be-stored";
  const { record_sha256: _ignored, ...body } = forged;
  forged.record_sha256 = await canonicalSha256(body);
  await expect(saveHistoryCase(database, forged, interactive)).rejects.toThrow("forbidden secret");
  expect(await listHistoryCases(database)).toHaveLength(0);
  database.close();
});
