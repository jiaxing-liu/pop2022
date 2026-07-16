import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { ApiClient, ApiError, idempotencyKey, requestId } from "@/api/client";
import type {
  ExactGEQDSKRequestV1,
  ExactGEQDSKSuccessV1,
  ExactRequestV1,
  ExactSuccessV1,
  InteractiveCapabilityV1,
  ServiceJobV1,
} from "@/api/types";
import {
  createVerifiedZip,
  saveBlob,
  verifyArtifactDownload,
  verifyKernelManifest,
  type VerifiedManifest,
} from "@/data/artifacts";
import {
  caseRecordBytes,
  createCaseRecord,
  parseCaseRecord,
  type CaseRecordV1,
} from "@/data/caseRecord";
import {
  acceptedPhysicalConfig,
  acceptedPhysicalConfigSha256,
  exactGEQDSKFromJob,
  makeExactGEQDSKRequest,
} from "@/data/geqdsk";
import {
  clearHistoryCases,
  closeCaseHistory,
  deleteHistoryCase,
  listHistoryCases,
  loadHistoryCase,
  openCaseHistory,
  saveHistoryCase,
  type HistorySummaryV1,
} from "@/data/history";

interface PublishedBundle {
  request: ExactRequestV1 | ExactGEQDSKRequestV1;
  job: ServiceJobV1;
  response: ExactSuccessV1 | ExactGEQDSKSuccessV1;
}

type ManifestState =
  | { phase: "idle" | "loading"; value: null; error: null }
  | { phase: "verified"; value: VerifiedManifest; error: null }
  | { phase: "failed"; value: null; error: string };

function detail(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback;
}

function useVerifiedManifest(
  client: ApiClient,
  bundle: PublishedBundle | null,
  maxArtifactBytes: number,
  onUnauthorized: () => void,
): ManifestState {
  const [state, setState] = useState<ManifestState>({ phase: "idle", value: null, error: null });
  useEffect(() => {
    if (bundle === null) {
      setState({ phase: "idle", value: null, error: null });
      return;
    }
    const controller = new AbortController();
    setState({ phase: "loading", value: null, error: null });
    void client.artifactManifest(bundle.job.id, controller.signal).then(async (download) => {
      const media = download.contentType?.split(";", 1)[0]?.trim().toLowerCase();
      if (media !== "application/json" || (download.contentLength !== null && Number(download.contentLength) !== download.bytes.length)) {
        throw new Error("artifact manifest transport metadata is invalid");
      }
      if (bundle.job.artifact_manifest_sha256 === null) throw new Error("job lacks artifact manifest identity");
      const verified = await verifyKernelManifest(download.bytes, {
        manifestSha256: bundle.job.artifact_manifest_sha256,
        requestSha256: bundle.response.request_sha256,
        operation: bundle.response.operation,
        kernelVersion: bundle.response.kernel_version,
        descriptors: bundle.response.artifacts,
        maxArtifactBytes,
      });
      if (!controller.signal.aborted) setState({ phase: "verified", value: verified, error: null });
    }).catch((error: unknown) => {
      if (controller.signal.aborted) return;
      if (error instanceof ApiError && error.status === 401) onUnauthorized();
      setState({ phase: "failed", value: null, error: detail(error, "Manifest verification failed.") });
    });
    return () => controller.abort();
  }, [bundle?.job.id, bundle?.job.artifact_manifest_sha256, client, maxArtifactBytes, onUnauthorized]);
  return state;
}

function safeFilename(path: string): string {
  return path.split("/").at(-1) ?? "artifact.bin";
}

function BundleDownloads({
  title,
  bundle,
  client,
  capability,
  maxArtifactBytes,
  sourceOrigin,
  onRecord,
  onUnauthorized,
}: {
  title: string;
  bundle: PublishedBundle;
  client: ApiClient;
  capability: InteractiveCapabilityV1;
  maxArtifactBytes: number;
  sourceOrigin: string;
  onRecord(record: CaseRecordV1): Promise<void>;
  onUnauthorized(): void;
}) {
  const manifest = useVerifiedManifest(client, bundle, maxArtifactBytes, onUnauthorized);
  const [record, setRecord] = useState<CaseRecordV1 | null>(null);
  const [active, setActive] = useState<string | null>(null);
  const [status, setStatus] = useState("Waiting for the Kernel manifest verification.");
  const downloadAbort = useRef<AbortController | null>(null);

  useEffect(() => () => downloadAbort.current?.abort(), []);

  useEffect(() => {
    if (manifest.phase !== "verified") {
      setRecord(null);
      return;
    }
    let current = true;
    void createCaseRecord({
      capability,
      request: bundle.request,
      job: bundle.job,
      response: bundle.response,
      sourceServiceOrigin: sourceOrigin,
    }).then(async (value) => {
      if (!current) return;
      setRecord(value);
      await onRecord(value);
      if (current) setStatus("Manifest verified; case saved to bounded local history.");
    }).catch((error: unknown) => {
      if (current) setStatus(`Case record failed: ${detail(error, "unknown error")}`);
    });
    return () => { current = false; };
  }, [bundle.job.id, capability, manifest.phase, onRecord, sourceOrigin]);

  const fetchArtifact = useCallback(async (relativePath: string, signal?: AbortSignal) => {
    if (manifest.phase !== "verified") throw new Error("manifest is not verified");
    const descriptor = manifest.value.manifest.artifacts.find((item) => item.relative_path === relativePath);
    if (descriptor === undefined) throw new Error("artifact is not present in the verified manifest");
    return verifyArtifactDownload(
      await client.artifact(bundle.job.id, relativePath, descriptor.size_bytes, signal),
      descriptor,
    );
  }, [bundle.job.id, client, manifest]);

  const downloadOne = async (relativePath: string) => {
    const controller = new AbortController();
    downloadAbort.current = controller;
    setActive(relativePath);
    setStatus(`Verifying ${relativePath}…`);
    try {
      const item = await fetchArtifact(relativePath, controller.signal);
      saveBlob(item.bytes, item.descriptor.media_type, safeFilename(item.descriptor.relative_path));
      setStatus(`${relativePath} verified and downloaded.`);
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        setStatus("Download cancelled; no file was created.");
        return;
      }
      if (error instanceof ApiError && error.status === 401) onUnauthorized();
      setStatus(`Download blocked: ${detail(error, "verification failed")}`);
    } finally {
      if (downloadAbort.current === controller) downloadAbort.current = null;
      setActive(null);
    }
  };

  const downloadZip = async () => {
    if (manifest.phase !== "verified" || record === null) return;
    const controller = new AbortController();
    downloadAbort.current = controller;
    setActive("__zip__");
    try {
      const files = [];
      for (const descriptor of manifest.value.manifest.artifacts) {
        setStatus(`Verifying package file ${files.length + 1}/${manifest.value.manifest.artifacts.length}: ${descriptor.relative_path}`);
        files.push(await fetchArtifact(descriptor.relative_path, controller.signal));
      }
      const packaged = await createVerifiedZip(
        manifest.value,
        files,
        caseRecordBytes(record),
        bundle.response.data.state_id,
      );
      saveBlob(packaged.bytes, "application/zip", `openfusionlab-${bundle.response.operation}-${bundle.response.data.state_id.slice(0, 12)}.zip`);
      setStatus("Complete package verified and downloaded.");
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") {
        setStatus("Package download cancelled; no ZIP was created.");
        return;
      }
      if (error instanceof ApiError && error.status === 401) onUnauthorized();
      setStatus(`Package blocked: ${detail(error, "verification failed")}`);
    } finally {
      if (downloadAbort.current === controller) downloadAbort.current = null;
      setActive(null);
    }
  };

  return <article className="data-bundle" data-phase={manifest.phase}>
    <header><div><p className="eyebrow">Python Kernel files</p><h3>{title}</h3></div><span className="badge">{manifest.phase}</span></header>
    {manifest.phase === "failed" ? <p className="data-error" role="alert">{manifest.error}</p> : null}
    <p className="data-status" role="status" aria-live="polite">{status}</p>
    <div className="artifact-grid">
      {bundle.response.artifacts.map((item) => <button key={item.relative_path} className="artifact-button" type="button" disabled={manifest.phase !== "verified" || active !== null} onClick={() => void downloadOne(item.relative_path)}>
        <span><strong>{item.relative_path}</strong><small>{item.media_type} · {item.size_bytes.toLocaleString()} B</small></span><span>{active === item.relative_path ? "Verifying" : "SHA ✓"}</span>
      </button>)}
    </div>
    <div className="data-actions">
      <button className="button button-primary" type="button" disabled={manifest.phase !== "verified" || record === null || active !== null} onClick={() => void downloadZip()}>{active === "__zip__" ? "Building verified ZIP…" : "Download complete verified ZIP"}</button>
      <button className="button button-secondary" type="button" disabled={record === null || active !== null} onClick={() => record && saveBlob(caseRecordBytes(record), "application/json", `openfusionlab-case-${record.record_sha256.slice(0, 12)}.json`)}>Download case JSON</button>
      {active !== null ? <button className="button button-secondary" type="button" onClick={() => downloadAbort.current?.abort()}>Cancel download</button> : null}
    </div>
    <details><summary>Manifest identity</summary><dl><div><dt>Job</dt><dd>{bundle.job.id}</dd></div><div><dt>Request SHA</dt><dd>{bundle.response.request_sha256}</dd></div><div><dt>Manifest SHA</dt><dd>{bundle.job.artifact_manifest_sha256}</dd></div><div><dt>State ID</dt><dd>{bundle.response.data.state_id}</dd></div></dl></details>
  </article>;
}

function presentationSvg(): Uint8Array {
  const source = document.querySelector<SVGSVGElement>(".equilibrium-plot");
  if (source === null) throw new Error("No validated plot is available.");
  const clone = source.cloneNode(true) as SVGSVGElement;
  clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  const style = document.createElementNS("http://www.w3.org/2000/svg", "style");
  style.textContent = ".plot-bg{fill:#f6f1e6}.grid-line{stroke:#d8d4c9;stroke-width:1}.display-isoline{fill:none;stroke:#80a9a4;stroke-width:1}.returned-boundary{fill:none;stroke:#e45a3a;stroke-width:3}.axis-mark path,.x-marks path{stroke:#102f2c;stroke-width:2}.tick-label,.axis-label,.axis-mark text,.x-marks text{font-family:monospace;font-size:12px;fill:#102f2c}";
  clone.prepend(style);
  return new TextEncoder().encode(`${new XMLSerializer().serializeToString(clone)}\n`);
}

async function presentationPng(): Promise<Uint8Array> {
  const svg = new TextDecoder().decode(presentationSvg());
  const image = new Image();
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await new Promise<void>((resolve, reject) => { image.onload = () => resolve(); image.onerror = () => reject(new Error("SVG rasterization failed")); });
  const canvas = document.createElement("canvas");
  canvas.width = 1360;
  canvas.height = 1240;
  const context = canvas.getContext("2d");
  if (context === null) throw new Error("Canvas is unavailable");
  context.fillStyle = "#f6f1e6";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  const blob = await new Promise<Blob>((resolve, reject) => canvas.toBlob((value) => value ? resolve(value) : reject(new Error("PNG encoding failed")), "image/png"));
  return new Uint8Array(await blob.arrayBuffer());
}

export function DataWorkspace({
  client,
  capability,
  exact,
  maxArtifactBytes,
  onRestoreDeltas,
  onUnauthorized,
}: {
  client: ApiClient;
  capability: InteractiveCapabilityV1;
  exact: { request: ExactRequestV1; job: ServiceJobV1; response: ExactSuccessV1 };
  maxArtifactBytes: number;
  onRestoreDeltas(deltas: Record<string, number>): void;
  onUnauthorized(): void;
}) {
  const [database, setDatabase] = useState<IDBDatabase | null>(null);
  const [history, setHistory] = useState<HistorySummaryV1[]>([]);
  const [historyStatus, setHistoryStatus] = useState("Opening private local history…");
  const [inspected, setInspected] = useState<CaseRecordV1 | null>(null);
  const [importStatus, setImportStatus] = useState("No imported record.");
  const [geqdsk, setGeqdsk] = useState<{ request: ExactGEQDSKRequestV1; job: ServiceJobV1; response: ExactGEQDSKSuccessV1 | null; error: string | null } | null>(null);
  const currentStateId = exact.response.data.state_id;
  const fileInput = useRef<HTMLInputElement | null>(null);

  const refreshHistory = useCallback(async (db: IDBDatabase) => {
    const rows = await listHistoryCases(db);
    setHistory(rows);
    setHistoryStatus(rows.length === 0 ? "No saved local cases." : `${rows.length} validated local case${rows.length === 1 ? "" : "s"}.`);
  }, []);

  useEffect(() => {
    let active = true;
    let opened: IDBDatabase | null = null;
    void openCaseHistory().then(async (db) => {
      opened = db;
      if (!active) { closeCaseHistory(db); return; }
      setDatabase(db);
      await refreshHistory(db);
    }).catch((error: unknown) => {
      if (active) setHistoryStatus(`Local history unavailable; computation and downloads remain enabled. ${detail(error, "")}`);
    });
    return () => { active = false; if (opened) closeCaseHistory(opened); };
  }, [refreshHistory]);

  useEffect(() => {
    setGeqdsk(null);
  }, [currentStateId]);

  const recordSaved = useCallback(async (record: CaseRecordV1) => {
    if (database === null) return;
    try {
      const result = await saveHistoryCase(database, record, capability);
      await refreshHistory(database);
      if (result.trimmed > 0) setHistoryStatus(`Saved; trimmed ${result.trimmed} oldest record to enforce the local bound.`);
    } catch (error) {
      setHistoryStatus(`Local history save failed; downloads remain enabled. ${detail(error, "")}`);
    }
  }, [capability, database, refreshHistory]);

  useEffect(() => {
    const active = geqdsk?.job;
    if (active === undefined || !["queued", "running", "cancel_requested"].includes(active.state)) return;
    let current = true;
    let timer = 0;
    const poll = async () => {
      try {
        const job = await client.job(active.id);
        if (!current) return;
        if (job.state === "succeeded" && geqdsk !== null) {
          const response = exactGEQDSKFromJob(job, geqdsk.request, capability, exact.response);
          setGeqdsk({ request: geqdsk.request, job, response, error: null });
          return;
        }
        if (["failed", "cancelled", "timed_out", "interrupted"].includes(job.state)) {
          setGeqdsk((previous) => previous ? { ...previous, job, error: job.error?.message ?? `GEQDSK job ${job.state}` } : previous);
          return;
        }
        setGeqdsk((previous) => previous ? { ...previous, job } : previous);
        timer = window.setTimeout(() => void poll(), 1200);
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) onUnauthorized();
        if (current) setGeqdsk((previous) => previous ? { ...previous, error: detail(error, "GEQDSK polling failed") } : previous);
      }
    };
    timer = window.setTimeout(() => void poll(), 250);
    return () => { current = false; window.clearTimeout(timer); };
  }, [capability, client, exact.response, geqdsk?.job.id, geqdsk?.job.state, geqdsk?.request, onUnauthorized]);

  const requestGeqdsk = async () => {
    const request = makeExactGEQDSKRequest(requestId("geqdsk"), capability, exact.request.payload.delta_currents_hat);
    try {
      const job = await client.submitExactGEQDSK(request, idempotencyKey());
      setGeqdsk({ request, job, response: null, error: null });
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) onUnauthorized();
      setGeqdsk({ request, job: { ...exact.job, id: "not-admitted", kind: "exact_geqdsk", state: "failed", result: null, result_sha256: null, artifact_manifest_sha256: null }, response: null, error: detail(error, "GEQDSK admission failed") });
    }
  };

  const cancelGeqdsk = async () => {
    if (geqdsk === null) return;
    try {
      const job = await client.cancel(geqdsk.job.id);
      setGeqdsk((previous) => previous ? { ...previous, job } : previous);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) onUnauthorized();
      setGeqdsk((previous) => previous ? { ...previous, error: detail(error, "GEQDSK cancellation failed") } : previous);
    }
  };

  const importFile = async (file: File | undefined) => {
    if (file === undefined) return;
    setImportStatus("Validating imported record…");
    try {
      const record = await parseCaseRecord(new Uint8Array(await file.arrayBuffer()), capability);
      setInspected(record);
      setImportStatus("Imported record verified — not recomputed. Review before restoring inputs.");
      await recordSaved(record);
    } catch (error) {
      setInspected(null);
      setImportStatus(`Import rejected: ${detail(error, "invalid record")}`);
    } finally {
      if (fileInput.current) fileInput.current.value = "";
    }
  };

  const loadHistory = async (sha: string) => {
    if (database === null) return;
    try {
      const record = await loadHistoryCase(database, sha, capability);
      setInspected(record);
      setImportStatus("Saved record loaded — not recomputed.");
    } catch (error) {
      setImportStatus(`Saved record rejected: ${detail(error, "load failed")}`);
    }
  };

  const geqdskBundle = useMemo<PublishedBundle | null>(() => geqdsk?.response ? {
    request: geqdsk.request, job: geqdsk.job, response: geqdsk.response,
  } : null, [geqdsk]);

  return <section className="data-workspace section-shell" aria-labelledby="data-heading">
    <div className="data-heading"><div><p className="eyebrow">Verified local data</p><h2 id="data-heading">Downloads, GEQDSK and recent cases</h2></div><span className="badge">browser integrity layer</span></div>
    <p className="data-intro">Scientific files come unchanged from the single Python Kernel. The browser checks path, size, media type, request identity and SHA-256 before creating any download.</p>
    <div className="data-columns">
      <div className="bundle-stack">
        <BundleDownloads title="Normalized exact equilibrium" bundle={exact} client={client} capability={capability} maxArtifactBytes={maxArtifactBytes} sourceOrigin={client.origin} onRecord={recordSaved} onUnauthorized={onUnauthorized} />
        <article className="geqdsk-card">
          <header><div><p className="eyebrow">Explicit SI preset</p><h3>Production-qualified GEQDSK</h3></div><span className="badge">COCOS 3</span></header>
          <dl className="preset-grid"><div><dt>R₀ / B₀</dt><dd>{acceptedPhysicalConfig.reference_major_radius_m} m / {acceptedPhysicalConfig.reference_magnetic_field_t} T</dd></div><div><dt>RCENTR / BCENTR</dt><dd>{acceptedPhysicalConfig.rcentr_m} m / {acceptedPhysicalConfig.bcentr_t} T</dd></div><div><dt>Signs</dt><dd>Bφ {acceptedPhysicalConfig.toroidal_field_sign > 0 ? "+" : "−"} · Ip {acceptedPhysicalConfig.plasma_current_sign > 0 ? "+" : "−"}</dd></div><div><dt>Flux</dt><dd>Wb/rad · no extra 2π</dd></div><div><dt>Grid</dt><dd>{acceptedPhysicalConfig.grid.NW} R × {acceptedPhysicalConfig.grid.NH} Z</dd></div><div><dt>Limiter</dt><dd>{acceptedPhysicalConfig.limiter.mode}</dd></div><div><dt>p / F refs</dt><dd>{acceptedPhysicalConfig.pressure.reference_pressure_pa} Pa / {acceptedPhysicalConfig.f_profile.reference_f_m_t} m·T</dd></div><div><dt>Preset SHA</dt><dd>{acceptedPhysicalConfigSha256.slice(0, 16)}…</dd></div></dl>
          <details><summary>Full accepted physical configuration</summary><pre>{JSON.stringify(acceptedPhysicalConfig, null, 2)}</pre></details>
          <div className="data-actions"><button className="button button-primary" type="button" disabled={geqdsk !== null && ["queued", "running", "cancel_requested"].includes(geqdsk.job.state)} onClick={() => void requestGeqdsk()}>{geqdsk === null ? "Compute exact GEQDSK" : ["queued", "running", "cancel_requested"].includes(geqdsk.job.state) ? `GEQDSK ${geqdsk.job.state}…` : "Recompute exact GEQDSK"}</button>{geqdsk && ["queued", "running"].includes(geqdsk.job.state) ? <button className="button button-secondary" type="button" onClick={() => void cancelGeqdsk()}>Cancel</button> : null}</div>
          {geqdsk?.error ? <p className="data-error" role="alert">{geqdsk.error}</p> : null}
          {geqdsk?.response ? <p className="data-status" role="status">Same exact state verified · CURRENT {geqdsk.response.data.geqdsk.CURRENT_a.toExponential(7)} A · q {geqdsk.response.data.geqdsk.q_validation_status}</p> : null}
        </article>
        {geqdskBundle ? <BundleDownloads title="SI equilibrium with GEQDSK" bundle={geqdskBundle} client={client} capability={capability} maxArtifactBytes={maxArtifactBytes} sourceOrigin={client.origin} onRecord={recordSaved} onUnauthorized={onUnauthorized} /> : null}
      </div>
      <div className="local-data-stack">
        <article className="presentation-card"><p className="eyebrow">Presentation only</p><h3>Plot snapshot</h3><p>These SVG/PNG files render the validated response; they are not Kernel scientific artifacts.</p><div className="data-actions"><button className="button button-secondary" type="button" onClick={() => saveBlob(presentationSvg(), "image/svg+xml", `openfusionlab-${currentStateId.slice(0, 12)}-presentation.svg`)}>Download SVG</button><button className="button button-secondary" type="button" onClick={() => void presentationPng().then((bytes) => saveBlob(bytes, "image/png", `openfusionlab-${currentStateId.slice(0, 12)}-presentation.png`), (error) => setImportStatus(`PNG export failed: ${detail(error, "")}`))}>Download PNG</button></div></article>
        <article className="import-card"><p className="eyebrow">Strict case import</p><h3>Inspect, then restore inputs</h3><label className="file-button">Choose case JSON<input ref={fileInput} type="file" accept="application/json,.json" onChange={(event) => void importFile(event.target.files?.[0])} /></label><p className="data-status" role="status" aria-live="polite">{importStatus}</p>{inspected ? <div className="imported-evidence"><strong>Imported record — not recomputed</strong><span>{inspected.label}</span><code>{inspected.response.data.state_id}</code><button className="button button-secondary" type="button" onClick={() => onRestoreDeltas(inspected.request.payload.delta_currents_hat)}>Restore inputs and request a new preview</button></div> : null}</article>
        <article className="history-card"><header><div><p className="eyebrow">IndexedDB v1</p><h3>Recent local cases</h3></div><span className="badge">max 20</span></header><p className="data-status" role="status">{historyStatus}</p><ul className="history-list">{history.map((item) => <li key={item.record_sha256}><button type="button" onClick={() => void loadHistory(item.record_sha256)}><strong>{item.label}</strong><span>{item.operation} · {new Date(item.saved_at_utc).toLocaleString()}</span><code>{item.state_id.slice(0, 16)}…</code></button><button className="history-delete" type="button" aria-label={`Delete ${item.label}`} onClick={() => database && void deleteHistoryCase(database, item.record_sha256).then(() => refreshHistory(database))}>×</button></li>)}</ul><button className="button button-secondary" type="button" disabled={database === null || history.length === 0} onClick={() => database && void clearHistoryCases(database).then(() => refreshHistory(database))}>Clear local history</button><p className="history-note">Records contain no password, cookie, CSRF token or binary artifact. Removing them never deletes Kernel output on the local service.</p></article>
      </div>
    </div>
  </section>;
}
