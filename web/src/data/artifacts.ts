import { strFromU8, strToU8, zipSync, type Zippable } from "fflate";

import { ContractValidationError } from "@/api/errors";
import type { ArtifactDescriptorV1 } from "@/api/types";
import { asObject, exactKeys, parseCanonicalJson, prettyJsonBytes, sha256 } from "./json";

export interface KernelArtifactManifestV1 {
  format_version: "1.0.0";
  kernel_version: string;
  request_sha256: string;
  operation: "forward" | "exact" | "exact_geqdsk";
  artifacts: ArtifactDescriptorV1[];
}

export interface VerifiedManifest {
  manifest: KernelArtifactManifestV1;
  bytes: Uint8Array;
  sha256: string;
}

export interface DownloadResponse {
  bytes: Uint8Array;
  contentType: string | null;
  contentLength: string | null;
}

export interface VerifiedArtifact {
  descriptor: ArtifactDescriptorV1;
  bytes: Uint8Array;
}

const SHA256 = /^[0-9a-f]{64}$/;
export const MAX_MANIFEST_BYTES = 5 * 1024 * 1024;
export const MAX_PACKAGE_BYTES = 512 * 1024 * 1024;
const RESERVED_PACKAGE_PATHS = new Set([
  "manifest.json",
  "openfusionlab-case.json",
  "package-manifest.json",
]);

function comparePath(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

export function canonicalArtifactPath(path: string): string {
  if (
    path.length === 0 ||
    path.length > 512 ||
    path.startsWith("/") ||
    path.includes("\\") ||
    path.includes("?") ||
    path.includes("#") ||
    /[\u0000-\u001f\u007f]/.test(path)
  ) {
    throw new ContractValidationError("artifact path is not canonical POSIX relative form");
  }
  const parts = path.split("/");
  if (parts.some((part) => part === "" || part === "." || part === "..")) {
    throw new ContractValidationError("artifact path contains an unsafe segment");
  }
  return path;
}

function descriptor(value: unknown, index: number, maxBytes: number): ArtifactDescriptorV1 {
  const raw = asObject(value, `artifact descriptor ${index}`);
  exactKeys(raw, ["relative_path", "media_type", "size_bytes", "sha256"], `artifact descriptor ${index}`);
  if (
    typeof raw.relative_path !== "string" ||
    typeof raw.media_type !== "string" ||
    raw.media_type.length === 0 ||
    typeof raw.size_bytes !== "number" ||
    !Number.isSafeInteger(raw.size_bytes) ||
    raw.size_bytes < 0 ||
    raw.size_bytes > maxBytes ||
    typeof raw.sha256 !== "string" ||
    !SHA256.test(raw.sha256)
  ) {
    throw new ContractValidationError(`artifact descriptor ${index} is invalid`);
  }
  return {
    relative_path: canonicalArtifactPath(raw.relative_path),
    media_type: raw.media_type,
    size_bytes: raw.size_bytes,
    sha256: raw.sha256,
  };
}

function sameDescriptors(actual: readonly ArtifactDescriptorV1[], expected: readonly ArtifactDescriptorV1[]): boolean {
  return actual.length === expected.length && actual.every((item, index) => {
    const accepted = expected[index];
    return accepted !== undefined && item.relative_path === accepted.relative_path &&
      item.media_type === accepted.media_type && item.size_bytes === accepted.size_bytes &&
      item.sha256 === accepted.sha256;
  });
}

export async function verifyKernelManifest(
  bytes: Uint8Array,
  expected: {
    manifestSha256: string;
    requestSha256: string;
    operation: "exact" | "exact_geqdsk";
    kernelVersion: string;
    descriptors: readonly ArtifactDescriptorV1[];
    maxArtifactBytes: number;
  },
): Promise<VerifiedManifest> {
  if (bytes.length === 0 || bytes.length > MAX_MANIFEST_BYTES) {
    throw new ContractValidationError("artifact manifest size is invalid");
  }
  if (!SHA256.test(expected.manifestSha256) || await sha256(bytes) !== expected.manifestSha256) {
    throw new ContractValidationError("artifact manifest SHA-256 mismatch");
  }
  const raw = asObject(parseCanonicalJson(bytes, "artifact manifest"), "artifact manifest");
  exactKeys(raw, ["artifacts", "format_version", "kernel_version", "operation", "request_sha256"], "artifact manifest");
  if (
    raw.format_version !== "1.0.0" ||
    raw.kernel_version !== expected.kernelVersion ||
    raw.request_sha256 !== expected.requestSha256 ||
    raw.operation !== expected.operation ||
    !Array.isArray(raw.artifacts) ||
    raw.artifacts.length === 0
  ) {
    throw new ContractValidationError("artifact manifest identity is invalid");
  }
  const descriptors = raw.artifacts.map((item, index) => descriptor(item, index, expected.maxArtifactBytes));
  if (new Set(descriptors.map((item) => item.relative_path)).size !== descriptors.length) {
    throw new ContractValidationError("artifact manifest contains duplicate paths");
  }
  if (!sameDescriptors(descriptors, expected.descriptors)) {
    throw new ContractValidationError("manifest and Kernel response descriptors differ");
  }
  return {
    manifest: {
      format_version: "1.0.0",
      kernel_version: expected.kernelVersion,
      request_sha256: expected.requestSha256,
      operation: expected.operation,
      artifacts: descriptors,
    },
    bytes: bytes.slice(),
    sha256: expected.manifestSha256,
  };
}

export async function verifyArtifactDownload(
  response: DownloadResponse,
  expected: ArtifactDescriptorV1,
): Promise<VerifiedArtifact> {
  canonicalArtifactPath(expected.relative_path);
  const media = response.contentType?.split(";", 1)[0]?.trim().toLowerCase() ?? null;
  if (media !== expected.media_type.toLowerCase()) {
    throw new ContractValidationError(`media type mismatch for ${expected.relative_path}`);
  }
  if (response.contentLength !== null) {
    const length = Number(response.contentLength);
    if (!Number.isSafeInteger(length) || length !== expected.size_bytes) {
      throw new ContractValidationError(`Content-Length mismatch for ${expected.relative_path}`);
    }
  }
  if (response.bytes.length !== expected.size_bytes) {
    throw new ContractValidationError(`byte length mismatch for ${expected.relative_path}`);
  }
  if (await sha256(response.bytes) !== expected.sha256) {
    throw new ContractValidationError(`SHA-256 mismatch for ${expected.relative_path}`);
  }
  return { descriptor: expected, bytes: response.bytes.slice() };
}

export interface PackageManifestV1 {
  format: "openfusionlab_verified_package";
  format_version: "1.0.0";
  kernel_manifest_sha256: string;
  state_id: string;
  entries: Array<{ path: string; size_bytes: number; sha256: string }>;
}

export async function createVerifiedZip(
  manifest: VerifiedManifest,
  artifacts: readonly VerifiedArtifact[],
  caseRecordBytes: Uint8Array,
  stateId: string,
): Promise<{ bytes: Uint8Array; packageManifest: PackageManifestV1 }> {
  if (!SHA256.test(stateId)) throw new ContractValidationError("package state ID is invalid");
  if (artifacts.length !== manifest.manifest.artifacts.length) {
    throw new ContractValidationError("complete package requires every manifested artifact");
  }
  const files = new Map<string, Uint8Array>();
  for (const [index, item] of artifacts.entries()) {
    const expected = manifest.manifest.artifacts[index];
    if (expected === undefined || !sameDescriptors([item.descriptor], [expected])) {
      throw new ContractValidationError("package artifact order or identity mismatch");
    }
    const path = canonicalArtifactPath(item.descriptor.relative_path);
    if (RESERVED_PACKAGE_PATHS.has(path)) {
      throw new ContractValidationError("Kernel artifact collides with a reserved package path");
    }
    files.set(path, item.bytes);
  }
  files.set("manifest.json", manifest.bytes);
  files.set("openfusionlab-case.json", caseRecordBytes);
  if (files.size !== artifacts.length + 2) throw new ContractValidationError("package contains a duplicate reserved path");
  let total = 0;
  const entries: PackageManifestV1["entries"] = [];
  for (const [path, bytes] of [...files.entries()].sort(([a], [b]) => comparePath(a, b))) {
    total += bytes.length;
    if (total > MAX_PACKAGE_BYTES) throw new ContractValidationError("verified package exceeds browser memory ceiling");
    entries.push({ path, size_bytes: bytes.length, sha256: await sha256(bytes) });
  }
  const packageManifest: PackageManifestV1 = {
    format: "openfusionlab_verified_package",
    format_version: "1.0.0",
    kernel_manifest_sha256: manifest.sha256,
    state_id: stateId,
    entries,
  };
  files.set("package-manifest.json", prettyJsonBytes(packageManifest));
  // ZIP stores local DOS fields, so construct the epoch in local time. Using a
  // UTC Date would produce different bytes (or 1979) in other time zones.
  const fixedTime = new Date(1980, 0, 1, 0, 0, 0, 0);
  const zippable: Zippable = {};
  for (const [path, bytes] of [...files.entries()].sort(([a], [b]) => comparePath(a, b))) {
    // fflate deliberately uses an instanceof guard.  Re-homing the bytes via
    // its own Latin-1 helpers also makes this safe when tests or embedded
    // clients provide Uint8Arrays from another JavaScript realm.
    const owned = strToU8(strFromU8(bytes, true), true);
    zippable[path] = [owned, { level: 6, mtime: fixedTime }];
  }
  return { bytes: zipSync(zippable), packageManifest };
}

export function artifactRequestPath(jobId: string, relativePath: string): string {
  const safe = canonicalArtifactPath(relativePath).split("/").map(encodeURIComponent).join("/");
  return `/v1/jobs/${encodeURIComponent(jobId)}/artifacts/${safe}`;
}

export function saveBlob(bytes: Uint8Array, mediaType: string, filename: string): void {
  const url = URL.createObjectURL(new Blob([bytes as BlobPart], { type: mediaType }));
  try {
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.rel = "noopener";
    anchor.click();
  } finally {
    // Keep the object URL alive long enough for browsers that begin download
    // navigation asynchronously after the synthetic click.
    globalThis.setTimeout(() => URL.revokeObjectURL(url), 1_000);
  }
}
