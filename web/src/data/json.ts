import { ContractValidationError } from "@/api/errors";

export function sortedJsonValue(value: unknown): unknown {
  if (value === null || typeof value === "boolean" || typeof value === "string") return value;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new ContractValidationError("JSON contains a non-finite number");
    return value;
  }
  if (Array.isArray(value)) return value.map(sortedJsonValue);
  if (typeof value === "object") {
    const record = value as Record<string, unknown>;
    const output: Record<string, unknown> = {};
    for (const key of Object.keys(record).sort()) {
      const item = record[key];
      if (item === undefined || typeof item === "function" || typeof item === "symbol") {
        throw new ContractValidationError(`JSON field ${key} is not serializable`);
      }
      output[key] = sortedJsonValue(item);
    }
    return output;
  }
  throw new ContractValidationError("JSON contains an unsupported value");
}

export function canonicalJsonBytes(value: unknown): Uint8Array {
  return new TextEncoder().encode(JSON.stringify(sortedJsonValue(value)));
}

export function prettyJsonBytes(value: unknown): Uint8Array {
  return new TextEncoder().encode(`${JSON.stringify(sortedJsonValue(value), null, 2)}\n`);
}

export async function sha256(bytes: Uint8Array): Promise<string> {
  const copy = new Uint8Array(bytes.byteLength);
  copy.set(bytes);
  const digest = await crypto.subtle.digest("SHA-256", copy.buffer);
  return [...new Uint8Array(digest)].map((item) => item.toString(16).padStart(2, "0")).join("");
}

export async function canonicalSha256(value: unknown): Promise<string> {
  return sha256(canonicalJsonBytes(value));
}

export function decodeUtf8(bytes: Uint8Array, label: string): string {
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch (error) {
    throw new ContractValidationError(`${label} is not valid UTF-8: ${error instanceof Error ? error.message : "decode failed"}`);
  }
}

export function parseCanonicalJson(bytes: Uint8Array, label: string): unknown {
  const text = decodeUtf8(bytes, label);
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch (error) {
    throw new ContractValidationError(`${label} is not valid JSON: ${error instanceof Error ? error.message : "parse failed"}`);
  }
  const canonicalPretty = prettyJsonBytes(value);
  if (canonicalPretty.length !== bytes.length || canonicalPretty.some((item, index) => item !== bytes[index])) {
    throw new ContractValidationError(
      `${label} is not the deterministic canonical document (duplicate keys or altered encoding)`,
    );
  }
  return value;
}

export function exactKeys(value: Record<string, unknown>, expected: readonly string[], label: string): void {
  const actual = Object.keys(value).sort();
  const wanted = [...expected].sort();
  if (actual.length !== wanted.length || actual.some((key, index) => key !== wanted[index])) {
    throw new ContractValidationError(`${label} fields are invalid`);
  }
}

export function asObject(value: unknown, label: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new ContractValidationError(`${label} must be an object`);
  }
  return value as Record<string, unknown>;
}
