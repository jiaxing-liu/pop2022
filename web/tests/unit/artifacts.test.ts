import { unzipSync } from "fflate";
import { expect, test } from "vitest";

import {
  canonicalArtifactPath,
  createVerifiedZip,
  verifyArtifactDownload,
  verifyKernelManifest,
} from "@/data/artifacts";
import { prettyJsonBytes, sha256 } from "@/data/json";
import { exactArtifact, exactManifestSha256 } from "../fixtures";

const resultBytes = new TextEncoder().encode("{}\n");

function manifestValue() {
  return {
    artifacts: [exactArtifact],
    format_version: "1.0.0",
    kernel_version: "1.2.0",
    operation: "exact",
    request_sha256: "f".repeat(64),
  };
}

async function verifiedManifest() {
  return verifyKernelManifest(prettyJsonBytes(manifestValue()), {
    manifestSha256: exactManifestSha256,
    requestSha256: "f".repeat(64),
    operation: "exact",
    kernelVersion: "1.2.0",
    descriptors: [exactArtifact],
    maxArtifactBytes: 1024,
  });
}

test("verifies the exact Kernel manifest and artifact bytes", async () => {
  const manifest = await verifiedManifest();
  expect(manifest.manifest.artifacts).toEqual([exactArtifact]);
  await expect(verifyArtifactDownload({
    bytes: resultBytes,
    contentType: "application/json",
    contentLength: "3",
  }, exactArtifact)).resolves.toEqual({ descriptor: exactArtifact, bytes: resultBytes });
});

test.each([
  ["../result.json", "unsafe segment"],
  ["/result.json", "relative"],
  ["folder\\result.json", "canonical"],
  ["folder//result.json", "unsafe segment"],
  ["folder/\0result.json", "canonical"],
  ["folder/result\n.json", "canonical"],
  ["folder/result\t.json", "canonical"],
  ["folder/result\u007f.json", "canonical"],
])("rejects unsafe artifact path %s", (path, message) => {
  expect(() => canonicalArtifactPath(path)).toThrow(message);
});

test("fails closed on manifest reorder, duplicate, identity and byte mutation", async () => {
  const cases = [
    { ...manifestValue(), operation: "exact_geqdsk" },
    { ...manifestValue(), request_sha256: "0".repeat(64) },
    { ...manifestValue(), artifacts: [{ ...exactArtifact, size_bytes: 4 }] },
    { ...manifestValue(), artifacts: [exactArtifact, exactArtifact] },
    { ...manifestValue(), artifacts: [{ ...exactArtifact, relative_path: "../result.json" }] },
  ];
  for (const value of cases) {
    const bytes = prettyJsonBytes(value);
    await expect(verifyKernelManifest(bytes, {
      manifestSha256: await sha256(bytes),
      requestSha256: "f".repeat(64),
      operation: "exact",
      kernelVersion: "1.2.0",
      descriptors: [exactArtifact],
      maxArtifactBytes: 1024,
    })).rejects.toThrow();
  }
  const noncanonical = new TextEncoder().encode(JSON.stringify(manifestValue()));
  await expect(verifyKernelManifest(noncanonical, {
    manifestSha256: await sha256(noncanonical), requestSha256: "f".repeat(64), operation: "exact",
    kernelVersion: "1.2.0", descriptors: [exactArtifact], maxArtifactBytes: 1024,
  })).rejects.toThrow("canonical");
});

test.each([
  [{ bytes: resultBytes, contentType: "text/plain", contentLength: "3" }, "media type"],
  [{ bytes: resultBytes, contentType: "application/json", contentLength: "4" }, "Content-Length"],
  [{ bytes: new TextEncoder().encode("x\n"), contentType: "application/json", contentLength: "3" }, "byte length"],
  [{ bytes: new TextEncoder().encode("[]\n"), contentType: "application/json", contentLength: "3" }, "SHA-256"],
])("rejects artifact response mutation", async (response, message) => {
  await expect(verifyArtifactDownload(response, exactArtifact)).rejects.toThrow(message);
});

test("creates a deterministic complete ZIP with unchanged Kernel bytes", async () => {
  const manifest = await verifiedManifest();
  const artifact = await verifyArtifactDownload({ bytes: resultBytes, contentType: "application/json", contentLength: "3" }, exactArtifact);
  const record = new TextEncoder().encode("case-record\n");
  const first = await createVerifiedZip(manifest, [artifact], record, "1".repeat(64));
  const second = await createVerifiedZip(manifest, [artifact], record, "1".repeat(64));
  expect(first.bytes).toEqual(second.bytes);
  const files = unzipSync(first.bytes);
  expect(Object.keys(files).sort()).toEqual([
    "manifest.json", "openfusionlab-case.json", "package-manifest.json", "result.json",
  ]);
  expect(Array.from(files["result.json"] ?? [])).toEqual(Array.from(resultBytes));
  expect(Array.from(files["manifest.json"] ?? [])).toEqual(Array.from(manifest.bytes));
  expect(first.packageManifest.entries.map((item) => item.path)).toEqual([
    "manifest.json", "openfusionlab-case.json", "result.json",
  ]);
});

test("rejects every reserved package-path collision before ZIP creation", async () => {
  for (const relativePath of ["manifest.json", "openfusionlab-case.json", "package-manifest.json"]) {
    const reserved = { ...exactArtifact, relative_path: relativePath };
    const value = { ...manifestValue(), artifacts: [reserved] };
    const bytes = prettyJsonBytes(value);
    const manifest = await verifyKernelManifest(bytes, {
      manifestSha256: await sha256(bytes), requestSha256: "f".repeat(64), operation: "exact",
      kernelVersion: "1.2.0", descriptors: [reserved], maxArtifactBytes: 1024,
    });
    const artifact = await verifyArtifactDownload({
      bytes: resultBytes, contentType: "application/json", contentLength: "3",
    }, reserved);
    await expect(createVerifiedZip(manifest, [artifact], new Uint8Array(), "1".repeat(64)))
      .rejects.toThrow("reserved package path");
  }
});
