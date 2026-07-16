import { ContractValidationError } from "@/api/errors";
import type { InteractiveCapabilityV1 } from "@/api/types";
import {
  caseRecordBytes,
  MAX_CASE_BYTES,
  parseCaseRecord,
  type CaseRecordV1,
} from "./caseRecord";

const DATABASE = "openfusionlab-equilibrium";
const VERSION = 1;
const STORE = "cases";
const MAX_RECORDS = 20;
const MAX_TOTAL_BYTES = 50 * 1024 * 1024;

interface StoredCaseV1 {
  record_sha256: string;
  saved_at_utc: string;
  state_id: string;
  byte_size: number;
  record: CaseRecordV1;
}

export interface HistorySummaryV1 {
  record_sha256: string;
  saved_at_utc: string;
  state_id: string;
  byte_size: number;
  label: string;
  operation: "exact" | "exact_geqdsk";
}

function requestResult<T>(request: IDBRequest<T>, label: string): Promise<T> {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(new ContractValidationError(`${label}: ${request.error?.message ?? "IndexedDB request failed"}`));
  });
}

function transactionDone(transaction: IDBTransaction, label: string): Promise<void> {
  return new Promise((resolve, reject) => {
    transaction.oncomplete = () => resolve();
    transaction.onabort = () => reject(new ContractValidationError(`${label}: ${transaction.error?.message ?? "IndexedDB transaction aborted"}`));
    transaction.onerror = () => reject(new ContractValidationError(`${label}: ${transaction.error?.message ?? "IndexedDB transaction failed"}`));
  });
}

export function openCaseHistory(factory: IDBFactory = indexedDB): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    let settled = false;
    const fail = (error: ContractValidationError) => {
      if (settled) return;
      settled = true;
      reject(error);
    };
    let request: IDBOpenDBRequest;
    try {
      request = factory.open(DATABASE, VERSION);
    } catch (error) {
      fail(new ContractValidationError(`local_history_unavailable: ${error instanceof Error ? error.message : "open failed"}`));
      return;
    }
    request.onupgradeneeded = (event) => {
      if ((event as IDBVersionChangeEvent).oldVersion !== 0) {
        request.transaction?.abort();
        return;
      }
      const store = request.result.createObjectStore(STORE, { keyPath: "record_sha256" });
      store.createIndex("saved_at_utc", "saved_at_utc", { unique: false });
      store.createIndex("state_id", "state_id", { unique: false });
    };
    request.onblocked = () => fail(new ContractValidationError("local_history_upgrade_blocked"));
    request.onerror = () => fail(new ContractValidationError(`local_history_open_failed: ${request.error?.message ?? "unknown error"}`));
    request.onsuccess = () => {
      const database = request.result;
      if (settled) {
        database.close();
        return;
      }
      if (!database.objectStoreNames.contains(STORE)) {
        database.close();
        fail(new ContractValidationError("local_history_schema_invalid"));
        return;
      }
      settled = true;
      database.onversionchange = () => database.close();
      resolve(database);
    };
  });
}

function stored(record: CaseRecordV1): StoredCaseV1 {
  const byteSize = caseRecordBytes(record).length;
  if (byteSize > MAX_CASE_BYTES) throw new ContractValidationError("local_history_record_too_large");
  return {
    record_sha256: record.record_sha256,
    saved_at_utc: record.saved_at_utc,
    state_id: record.response.data.state_id,
    byte_size: byteSize,
    record: structuredClone(record),
  };
}

export async function saveHistoryCase(
  database: IDBDatabase,
  record: CaseRecordV1,
  capability: InteractiveCapabilityV1,
): Promise<{ trimmed: number }> {
  const entry = stored(await parseCaseRecord(caseRecordBytes(record), capability));
  const transaction = database.transaction(STORE, "readwrite", { durability: "strict" });
  const store = transaction.objectStore(STORE);
  const existing = await requestResult(store.getAll(), "local_history_read_failed") as StoredCaseV1[];
  const byIdentity = new Map(existing.map((item) => [item.record_sha256, item]));
  byIdentity.set(entry.record_sha256, entry);
  const ordered = [...byIdentity.values()].sort((a, b) =>
    a.saved_at_utc.localeCompare(b.saved_at_utc) || a.record_sha256.localeCompare(b.record_sha256));
  let total = ordered.reduce((sum, item) => sum + item.byte_size, 0);
  let trimmed = 0;
  while (ordered.length > MAX_RECORDS || total > MAX_TOTAL_BYTES) {
    const removed = ordered.shift();
    if (removed === undefined || removed.record_sha256 === entry.record_sha256) {
      transaction.abort();
      throw new ContractValidationError("local_history_quota_exceeded");
    }
    store.delete(removed.record_sha256);
    total -= removed.byte_size;
    trimmed += 1;
  }
  store.put(entry);
  await transactionDone(transaction, "local_history_save_failed");
  return { trimmed };
}

export async function listHistoryCases(database: IDBDatabase): Promise<HistorySummaryV1[]> {
  const transaction = database.transaction(STORE, "readonly");
  const rows = await requestResult(transaction.objectStore(STORE).getAll(), "local_history_list_failed") as StoredCaseV1[];
  await transactionDone(transaction, "local_history_list_failed");
  return rows
    .sort((a, b) => b.saved_at_utc.localeCompare(a.saved_at_utc) || b.record_sha256.localeCompare(a.record_sha256))
    .map((item) => ({
      record_sha256: item.record_sha256,
      saved_at_utc: item.saved_at_utc,
      state_id: item.state_id,
      byte_size: item.byte_size,
      label: item.record.label,
      operation: item.record.request.operation,
    }));
}

export async function loadHistoryCase(
  database: IDBDatabase,
  recordSha256: string,
  capability: InteractiveCapabilityV1,
): Promise<CaseRecordV1> {
  const transaction = database.transaction(STORE, "readonly");
  const row = await requestResult(transaction.objectStore(STORE).get(recordSha256), "local_history_load_failed") as StoredCaseV1 | undefined;
  await transactionDone(transaction, "local_history_load_failed");
  if (row === undefined) throw new ContractValidationError("local_history_record_not_found");
  return parseCaseRecord(caseRecordBytes(row.record), capability);
}

export async function deleteHistoryCase(database: IDBDatabase, recordSha256: string): Promise<void> {
  const transaction = database.transaction(STORE, "readwrite", { durability: "strict" });
  transaction.objectStore(STORE).delete(recordSha256);
  await transactionDone(transaction, "local_history_delete_failed");
}

export async function clearHistoryCases(database: IDBDatabase): Promise<void> {
  const transaction = database.transaction(STORE, "readwrite", { durability: "strict" });
  transaction.objectStore(STORE).clear();
  await transactionDone(transaction, "local_history_clear_failed");
}

export function closeCaseHistory(database: IDBDatabase): void {
  database.close();
}
