import { lazy, Suspense, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ApiError, idempotencyKey, requestId } from "@/api/client";
import type { ExactRequestV1, PreviewRequestV1 } from "@/api/types";
import { useAuth } from "@/app/AuthContext";
import { EquilibriumPlot, type PlotGrid } from "@/components/EquilibriumPlot";
import { TruthBanner, type TruthBannerProps } from "@/components/TruthBanner";
import { individualRange } from "@/domain/currentDomain";
import { clientPollingBudgetMs } from "./polling";
import {
  exactFromJob,
  explorerReducer,
  initialExplorerState,
  isJobActive,
  type ExplorerState,
} from "./state";
import { TargetDesignPage } from "./TargetDesignPage";

const DataWorkspace = lazy(() => import("@/components/DataWorkspace").then((module) => ({ default: module.DataWorkspace })));

function format(value: number | null | undefined, digits = 7): string {
  return value === null || value === undefined || !Number.isFinite(value) ? "—" : value.toExponential(digits);
}

function handleAuthentication(error: unknown, expire: () => void, navigate: ReturnType<typeof useNavigate>): boolean {
  if (error instanceof ApiError && error.status === 401) {
    expire();
    navigate("/login?next=/explorer", { replace: true });
    return true;
  }
  return false;
}

function errorDetail(
  error: unknown,
  fallbackCode: string,
  fallbackMessage: string,
): { code: string; message: string } {
  if (error instanceof ApiError) return { code: error.code, message: error.message };
  if (error instanceof Error) {
    const candidate = error as Error & { code?: unknown };
    return {
      code: typeof candidate.code === "string" ? candidate.code : fallbackCode,
      message: error.message,
    };
  }
  return { code: fallbackCode, message: fallbackMessage };
}

function truthFor(state: ExplorerState): TruthBannerProps {
  const job = state.exact.job;
  if (state.phase === "loading") return { tone: "neutral", eyebrow: "Initializing instrument", title: "Validating the Kernel and service capability", detail: "No calculation has run.", badge: "Loading" };
  if (state.phase === "failed") return { tone: "danger", eyebrow: "Capability rejected", title: "Explorer is unavailable", detail: state.capabilityError ?? "The service capability could not be validated.", badge: "No result" };
  if (state.validation?.domainError) return { tone: "danger", eyebrow: "Input rejected", title: "Currents are outside the qualified coupled domain", detail: state.validation.domainError, badge: "No clipping" };
  if (state.validation !== null && !state.validation.valid) return { tone: "danger", eyebrow: "Input rejected", title: "A signed current is invalid", detail: "Correct every field before preview or exact computation.", badge: "No request" };
  if (state.exact.error) return { tone: "danger", eyebrow: "Exact computation failed", title: "No new equilibrium was published", detail: state.exact.error, badge: state.exact.result ? "Prior result stale" : "No result" };
  if (job?.state === "queued") return { tone: "info", eyebrow: "Exact job queued", title: "Waiting for the single Python Kernel worker", detail: "The visible field is still a non-equilibrium preview. Inputs are locked to this job.", badge: "Export blocked", progress: job.progress };
  if (job?.state === "running") return { tone: "info", eyebrow: "Exact solve running", title: "Re-equilibrating from the accepted anchor", detail: `Attempt ${job.attempt_count}. Cancellation preserves any prior exact result as stale.`, badge: "Export blocked", progress: job.progress };
  if (job?.state === "cancel_requested") return { tone: "warning", eyebrow: "Cancellation requested", title: "Stopping the exact Kernel child", detail: "No result is eligible until the worker confirms a terminal state.", badge: "Cancelling", progress: job.progress };
  if (job && ["cancelled", "timed_out", "interrupted", "failed"].includes(job.state)) return { tone: "danger", eyebrow: `Exact job ${job.state.replace("_", " ")}`, title: "No new equilibrium was produced", detail: job.error?.message ?? "Review the attempted-run status, reduce the perturbation, and submit a new job.", badge: state.exact.result ? "Prior result stale" : "No result" };
  const exactCurrent = state.exact.result?.revision === state.revision ? state.exact.result.response : null;
  if (exactCurrent) {
    const warning = exactCurrent.warnings.length > 0;
    return { tone: warning ? "warning" : "success", eyebrow: warning ? "Exact equilibrium qualified with warning" : "Exact equilibrium qualified", title: warning ? "Converged; review the published warning" : "Converged inside the accepted current domain", detail: warning ? exactCurrent.warnings.join(" ") : "Kernel truth, residual and topology gates passed. Scientific files are independently hash-verified before download.", badge: "Exact equilibrium", progress: 100 };
  }
  if (state.exact.result && state.exact.result.revision !== state.revision && state.preview.phase !== "ready") return { tone: "warning", eyebrow: "Inputs changed", title: "Prior exact result is stale", detail: "The retained result does not represent these currents. Waiting for a new frozen-source preview.", badge: "Export blocked" };
  if (state.preview.phase === "pending") return { tone: "preview", eyebrow: "Frozen-source preview", title: "Updating — not an equilibrium", detail: "Changed coil flux is being superposed on the frozen accepted source.", badge: "Export blocked" };
  if (state.preview.phase === "failed") return { tone: "danger", eyebrow: "Preview unavailable", title: "No current field response is displayed", detail: state.preview.error ?? "The preview request failed.", badge: "No result" };
  if (state.preview.response) return { tone: state.preview.response.warnings.length ? "warning" : "preview", eyebrow: "Frozen-source preview", title: "Not an equilibrium", detail: state.preview.response.warnings.length ? state.preview.response.warnings.join(" ") : "Coil deltas are superposed on the frozen accepted source. Request an exact solve before equilibrium reuse.", badge: "Export blocked" };
  return { tone: "neutral", eyebrow: "Explorer ready", title: "Waiting for a validated preview", detail: "No equilibrium is implied while the field is empty.", badge: "No result" };
}

function CurrentResponseMode() {
  const auth = useAuth();
  const navigate = useNavigate();
  const [state, dispatch] = useReducer(explorerReducer, initialExplorerState);
  const [copyStatus, setCopyStatus] = useState("");
  const [plotView, setPlotView] = useState<"detail" | "machine">("machine");
  const previewAbort = useRef<AbortController | null>(null);
  const pollingWindow = useRef<{ jobId: string; started: number } | null>(null);

  useEffect(() => {
    let active = true;
    void auth.client.capabilities().then((capabilities) => {
      if (active) dispatch({ type: "CAPABILITIES_READY", capabilities });
    }).catch((error: unknown) => {
      if (!active || handleAuthentication(error, auth.expireSession, navigate)) return;
      dispatch({ type: "CAPABILITIES_FAILED", error: error instanceof Error ? error.message : "Capability request failed." });
    });
    return () => { active = false; };
  }, [auth.client, auth.expireSession, navigate]);

  useEffect(() => {
    if (
      state.capabilities === null ||
      state.validation?.valid !== true ||
      isJobActive(state.exact.job) ||
      state.exact.result?.revision === state.revision
    ) return;
    const capabilities = state.capabilities;
    const validation = state.validation;
    const revision = state.revision;
    const request = requestId("preview");
    const timer = window.setTimeout(() => {
      previewAbort.current?.abort();
      const controller = new AbortController();
      previewAbort.current = controller;
      dispatch({ type: "PREVIEW_STARTED", revision, requestId: request });
      const payload: PreviewRequestV1 = {
        contract_version: "1.0.0",
        operation: "preview",
        request_id: request,
        payload: {
          domain_certificate_id: capabilities.interactive.domain_certificate_id,
          exact_anchor_id: capabilities.interactive.exact_anchor_id,
          delta_currents_hat: validation.deltas,
          include_response_jacobian: false,
        },
      };
      void auth.client.preview(payload, controller.signal).then((response) => {
        dispatch({ type: "PREVIEW_READY", revision, requestId: request, response });
      }).catch((error: unknown) => {
        if (controller.signal.aborted || handleAuthentication(error, auth.expireSession, navigate)) return;
        const detail = errorDetail(error, "preview_request_failed", "Preview failed.");
        dispatch({ type: "PREVIEW_FAILED", revision, requestId: request, code: detail.code, error: detail.message });
      });
    }, 180);
    return () => { window.clearTimeout(timer); previewAbort.current?.abort(); };
  }, [auth.client, auth.expireSession, navigate, state.capabilities, state.exact.job, state.revision, state.validation]);

  useEffect(() => {
    const job = state.exact.job;
    if (!isJobActive(job) || state.exact.request === null || state.exact.revision === null || state.capabilities === null) {
      if (job !== null && pollingWindow.current?.jobId === job.id) pollingWindow.current = null;
      return;
    }
    const jobId = job.id;
    if (pollingWindow.current?.jobId !== jobId) {
      pollingWindow.current = { jobId, started: performance.now() };
    }
    const pollBudget = clientPollingBudgetMs(state.capabilities?.service.limits.deadline_seconds ?? 900);
    const exactRequest = state.exact.request;
    const exactRevision = state.exact.revision;
    const interactiveCapability = state.capabilities.interactive;
    let active = true;
    let timer = 0;
    const poll = async () => {
      const activeWindow = pollingWindow.current;
      if (activeWindow === null || activeWindow.jobId !== jobId || performance.now() - activeWindow.started > pollBudget) {
        dispatch({ type: "EXACT_FAILED", job, code: "client_polling_deadline", error: "Client polling stopped after the accepted service deadline and transport grace. Query this job again after reconnecting; no result was inferred." });
        return;
      }
      try {
        const latest = await auth.client.job(jobId);
        if (!active) return;
        dispatch({ type: "JOB_UPDATED", job: latest });
        if (latest.state === "succeeded") {
          try {
            dispatch({ type: "EXACT_READY", revision: exactRevision, job: latest, response: exactFromJob(latest, exactRequest, interactiveCapability) });
          } catch (error) {
            const detail = errorDetail(error, "exact_response_rejected", "Exact response was rejected.");
            dispatch({ type: "EXACT_FAILED", job: latest, code: detail.code, error: detail.message });
          }
          return;
        }
        if (["cancelled", "failed", "timed_out", "interrupted"].includes(latest.state)) return;
        timer = window.setTimeout(() => void poll(), document.visibilityState === "hidden" ? 5000 : 1200);
      } catch (error) {
        if (!active || handleAuthentication(error, auth.expireSession, navigate)) return;
        const detail = errorDetail(error, "job_polling_failed", "Job polling failed.");
        dispatch({ type: "EXACT_FAILED", job, code: detail.code, error: detail.message });
      }
    };
    timer = window.setTimeout(() => void poll(), 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [auth.client, auth.expireSession, navigate, state.capabilities, state.exact.job, state.exact.request, state.exact.revision]);

  const submitExact = async () => {
    if (state.capabilities === null || state.validation?.valid !== true || isJobActive(state.exact.job)) return;
    const request = requestId("exact");
    const payload: ExactRequestV1 = {
      contract_version: "1.0.0",
      operation: "exact",
      request_id: request,
      payload: {
        domain_certificate_id: state.capabilities.interactive.domain_certificate_id,
        exact_anchor_id: state.capabilities.interactive.exact_anchor_id,
        delta_currents_hat: state.validation.deltas,
      },
    };
    try {
      const job = await auth.client.submitExact(payload, idempotencyKey());
      dispatch({ type: "JOB_STARTED", revision: state.revision, request: payload, job });
    } catch (error) {
      if (handleAuthentication(error, auth.expireSession, navigate)) return;
      const detail = errorDetail(error, "exact_admission_failed", "Exact job admission failed.");
      dispatch({ type: "EXACT_FAILED", job: null, code: detail.code, error: detail.message });
    }
  };

  const cancel = async () => {
    const activeJob = state.exact.job;
    if (!isJobActive(activeJob)) return;
    try {
      const job = await auth.client.cancel(activeJob.id);
      dispatch({ type: "JOB_UPDATED", job });
    } catch (error) {
      if (handleAuthentication(error, auth.expireSession, navigate)) return;
      const detail = errorDetail(error, "job_cancellation_failed", "Cancellation failed.");
      dispatch({ type: "EXACT_FAILED", job: activeJob, code: detail.code, error: detail.message });
    }
  };

  const exactCurrent = state.exact.result?.revision === state.revision ? state.exact.result.response : null;
  const displayed = exactCurrent ?? state.preview.response;
  const plot = useMemo(() => {
    if (displayed === null) return null;
    if (displayed.operation === "preview") return {
      grid: { ...displayed.data.grid, psi_hat: displayed.data.grid.psi_preview_hat } satisfies PlotGrid,
      boundary: displayed.data.boundary.points_hat,
      critical: displayed.data.critical_points,
      label: "Frozen-source preview field; not an equilibrium",
    };
    return {
      grid: { ...displayed.data.grid, psi_hat: displayed.data.grid.psi_total_hat } satisfies PlotGrid,
      boundary: displayed.data.lcfs.points_hat,
      critical: displayed.data.critical_points,
      label: "Kernel-qualified exact equilibrium",
    };
  }, [displayed]);
  const truth = truthFor(state);
  const currentLocked = isJobActive(state.exact.job);
  const domain = state.capabilities?.interactive ?? null;
  const baselineGeometry = state.capabilities?.target_design.presets.find(
    (preset) => preset.preset_id === "symmetric_baseline",
  ) ?? null;
  const currentValues = state.validation?.values ?? {};
  const identity = exactCurrent?.data.state_id ?? state.preview.response?.request_sha256 ?? null;
  const identityLabel = exactCurrent
    ? "Exact equilibrium state ID"
    : state.preview.response
      ? "Preview request SHA-256"
      : "Visible identity";
  const attemptedExactDiagnostic = state.exact.error !== null
    ? { code: state.exact.errorCode ?? "exact_request_failed", message: state.exact.error }
    : state.exact.job?.error ?? null;
  const exactBundle = useMemo(() => {
    if (
      exactCurrent === null || state.exact.request === null || state.exact.job === null ||
      state.exact.job.state !== "succeeded" || state.exact.job.id !== state.exact.result?.jobId
    ) return null;
    return { request: state.exact.request, job: state.exact.job, response: exactCurrent };
  }, [exactCurrent, state.exact.job, state.exact.request, state.exact.result?.jobId]);

  const restoreDeltas = (deltas: Record<string, number>) => {
    if (domain === null) return;
    const values = Object.fromEntries(domain.group_ids.map((group, index) => [
      group,
      String((domain.baseline_currents_hat[index] as number) + (deltas[group] as number)),
    ]));
    dispatch({ type: "RESTORE_CURRENTS", values });
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <>
      <section className="mode-context section-shell"><div><p className="eyebrow">Qualified current domain</p><h2>PF current response</h2></div><div className="case-selector"><label htmlFor="case">Qualified case</label><select id="case" value="symmetric_baseline" disabled><option>symmetric_baseline</option></select><p>One accepted anchor; coupled perturbations are never clipped.</p></div></section>
      <TruthBanner {...truth} action={isJobActive(state.exact.job) ? <button className="button button-secondary" type="button" onClick={() => void cancel()}>Cancel exact job</button> : <button className="button button-primary" type="button" disabled={state.validation?.valid !== true || state.phase !== "ready"} onClick={() => void submitExact()}>Request exact solve</button>} />
      <div className="instrument-grid section-shell">
        <section className="control-rail" aria-labelledby="current-heading">
          <div className="panel-heading"><div><p className="eyebrow">Signed inputs</p><h2 id="current-heading">PF current groups</h2></div><button className="icon-button" type="button" aria-label="Reset all currents to accepted anchor" disabled={currentLocked || domain === null} onClick={() => dispatch({ type: "RESET_CURRENTS" })}>↺</button></div>
          <p className="rail-note">Total normalized current Î = μ₀I/(R₀B₀). The seven-dimensional limit is coupled; values are never clipped.</p>
          <div className="coil-list">{domain?.group_ids.map((id, index) => {
            const baseline = domain.baseline_currents_hat[index] as number;
            const scale = domain.per_group_scale_hat[index] as number;
            const [minimum, maximum] = individualRange(domain, index);
            const numeric = currentValues[id];
            const inputError = state.validation?.errors[id];
            return <fieldset className={`coil-field ${inputError ? "invalid" : ""}`} key={id} disabled={currentLocked}>
              <legend><span className={`polarity ${numeric !== undefined && numeric < 0 ? "negative" : ""}`} aria-hidden="true" />{id.replace("_", " ")}</legend>
              <label htmlFor={`${id}-number`}>Total Î</label><div className="value-wrap"><input id={`${id}-number`} inputMode="decimal" value={state.currentText[id] ?? ""} aria-describedby={`${id}-detail${inputError ? ` ${id}-error` : ""}`} onChange={(event) => dispatch({ type: "CURRENT_CHANGED", id, value: event.target.value })} /><span>Î</span></div>
              <label className="range-label" htmlFor={`${id}-range`}>Local slider</label><input id={`${id}-range`} type="range" min={minimum} max={maximum} step={(maximum - minimum) / 200} value={numeric !== undefined && numeric >= minimum && numeric <= maximum ? numeric : baseline} onChange={(event) => dispatch({ type: "CURRENT_CHANGED", id, value: event.target.value })} />
              <p id={`${id}-detail`} className="field-detail">Δ {format((numeric ?? baseline) - baseline, 3)} · scale {format(scale, 3)} Î</p>
              {inputError ? <p id={`${id}-error`} className="field-error">{inputError}</p> : null}
            </fieldset>;
          })}</div>
          <div className={`domain-meter ${state.validation?.valid === false ? "invalid" : ""}`}><span>Coupled norm</span><strong>{state.validation?.normalizedNorm === null || state.validation?.normalizedNorm === undefined ? "—" : state.validation.normalizedNorm.toExponential(5)}</strong><small>qualified ≤ {domain?.normalized_radius.toExponential(5) ?? "—"}</small></div>
          <details className="convention-disclosure"><summary>Frozen conventions</summary><dl><div><dt>COCOS</dt><dd>3</dd></div><div><dt>ψ</dt><dd>Φp / (2π)</dd></div><div><dt>2π</dt><dd>No extra factor</dd></div><div><dt>Array</dt><dd>(NZ, NR)</dd></div></dl></details>
        </section>
        <section className="plot-panel" aria-labelledby="plot-heading">
          <div className="panel-heading plot-heading"><div><p className="eyebrow">R–Z field</p><h2 id="plot-heading">Returned geometry</h2></div><div className="plot-tools"><div className="view-switch" aria-label="Plot extent"><button type="button" aria-pressed={plotView === "detail"} onClick={() => setPlotView("detail")}>Plasma detail</button><button type="button" aria-pressed={plotView === "machine"} onClick={() => setPlotView("machine")}>Machine view</button></div><span className="badge">display-only contours</span></div></div>
          <div className="plot-truth-row"><span>{displayed ? `${displayed.model} · ${displayed.status}` : "No validated response"}</span><span>{displayed ? `${displayed.data.grid.shape[1]} R × ${displayed.data.grid.shape[0]} Z` : "—"}</span></div>
          {plot ? <EquilibriumPlot grid={plot.grid} boundary={plot.boundary} criticalPoints={plot.critical} label={plot.label} filaments={baselineGeometry?.filaments ?? []} currents={currentValues} view={plotView} /> : <div className="plot-empty" role="status"><span aria-hidden="true">ψ</span><p>Waiting for a schema-valid Kernel response.</p><small>No geometry has been inferred.</small></div>}
          {domain ? <div className="polarity-key" aria-label="Current polarity key derived from numeric values">{domain.group_ids.map((id) => <span key={id}><i className={`polarity ${currentValues[id] !== undefined && (currentValues[id] as number) < 0 ? "negative" : ""}`} />{id.replace("_", " ")} {currentValues[id] !== undefined && (currentValues[id] as number) < 0 ? "−" : "+"}</span>)}</div> : null}
        </section>
        <aside className="diagnostic-rail" aria-labelledby="diagnostic-heading">
          <div className="panel-heading"><div><p className="eyebrow">Evidence</p><h2 id="diagnostic-heading">Diagnostics</h2></div><span className="badge">live contract</span></div>
          {displayed ? <><div className="metric-feature"><span>{displayed.operation === "exact" ? "Exact status" : "Preview trust norm"}</span><strong>{displayed.operation === "exact" ? displayed.truth.qualification_status : format(displayed.data.diagnostics.normalized_trust_norm, 3)}</strong><small>{displayed.operation === "exact" ? `PDE residual ${format(displayed.data.diagnostics.pde_relative_residual, 3)}` : `within trust: ${String(displayed.data.diagnostics.within_linear_trust_region)}`}</small></div><dl className="metric-list"><div><dt>Axis R̂</dt><dd>{format(displayed.data.critical_points.magnetic_axis.R_hat)}</dd></div><div><dt>Axis Ẑ</dt><dd>{format(displayed.data.critical_points.magnetic_axis.Z_hat)}</dd></div>{displayed.data.critical_points.x_points.flatMap((point, index) => [<div key={`x-${index}-r`}><dt>X{index + 1} R̂</dt><dd>{format(point.R_hat)}</dd></div>, <div key={`x-${index}-z`}><dt>X{index + 1} Ẑ</dt><dd>{format(point.Z_hat)}</dd></div>])}<div><dt>Area</dt><dd>{format(displayed.data.observables.area_hat2)} R₀²</dd></div><div><dt>Elongation</dt><dd>{format(displayed.data.observables.elongation)}</dd></div><div><dt>Warnings</dt><dd>{displayed.warnings.length}</dd></div></dl></> : <p className="rail-note">Diagnostics appear only after contract validation.</p>}
          {baselineGeometry ? <details className="diagnostic-details"><summary>Read-only PF filament coordinates</summary><dl>{baselineGeometry.filaments.map((filament) => <div key={filament.id}><dt>{filament.id}</dt><dd>R̂ {filament.R_hat.toFixed(6)} · Ẑ {filament.Z_hat.toFixed(6)}</dd></div>)}</dl></details> : null}
          {state.exact.result && state.exact.result.revision !== state.revision ? <div className="state-diagnostic"><p className="eyebrow">Retained prior result</p><h3>{state.exact.result.response.data.state_id}</h3><p>Produced for input revision {state.exact.result.revision}; current revision is {state.revision}. This evidence is stale and not displayed as current.</p></div> : null}
          {state.preview.phase === "failed" ? <div className="state-diagnostic" data-tone="danger"><p className="eyebrow">Preview diagnostic</p><h3>{state.preview.errorCode ?? "preview_request_failed"}</h3><p>{state.preview.error}</p></div> : null}
          {attemptedExactDiagnostic ? <div className="state-diagnostic" data-tone="danger"><p className="eyebrow">Attempted-run diagnostic</p><h3>{attemptedExactDiagnostic.code}</h3><p>{attemptedExactDiagnostic.message}</p></div> : null}
          <details className="diagnostic-details"><summary>Identity and transport</summary><dl><div><dt>Kernel</dt><dd>{displayed?.kernel_version ?? state.capabilities?.kernel.kernel_version ?? "—"}</dd></div><div><dt>Service</dt><dd>{state.capabilities?.service.service_version ?? "—"}</dd></div><div><dt>Contract</dt><dd>{displayed?.contract_version ?? "1.0.0"}</dd></div><div><dt>COCOS</dt><dd>{displayed?.conventions.cocos ?? 3}</dd></div><div><dt>Axis order</dt><dd>{displayed?.conventions.array_order.shape ?? "(NZ,NR)"}</dd></div><div><dt>Request ID</dt><dd>{displayed?.request_id ?? state.exact.requestId ?? state.preview.requestId ?? "—"}</dd></div><div><dt>Request SHA-256</dt><dd>{displayed?.request_sha256 ?? "—"}</dd></div><div><dt>Exact state ID</dt><dd>{exactCurrent?.data.state_id ?? "—"}</dd></div><div><dt>Job</dt><dd>{state.exact.job?.id ?? "—"}</dd></div></dl></details>
        </aside>
      </div>
      <section className="result-band section-shell" aria-labelledby="result-heading"><div className="result-identity"><p className="eyebrow">{identityLabel}</p><h2 id="result-heading">{exactCurrent ? "Exact equilibrium" : displayed ? "Preview response" : "No result"}</h2><div className="result-id-row" data-request-id={displayed?.request_id ?? undefined}><p className="hash" title={identity ?? undefined}>{identity ?? "No validated identity"}</p><button className="icon-button" type="button" disabled={!identity} aria-label={`Copy ${identityLabel}`} onClick={() => { if (!identity) return; void navigator.clipboard.writeText(identity).then(() => setCopyStatus(`${identityLabel} copied.`), () => setCopyStatus("Copy failed; select the visible identity.")); }}>⧉</button></div><p className="copy-status" role="status">{copyStatus}</p></div><div className="artifact-list"><p className="eyebrow">Scientific downloads</p><a className={`artifact-button ${exactBundle ? "ready" : "disabled"}`} href={exactBundle ? "#verified-data" : undefined} aria-disabled={!exactBundle}><span><strong>Verified result workspace</strong><small>Kernel files · case JSON · ZIP · GEQDSK</small></span><span>{exactBundle ? "Ready" : "Blocked"}</span></a></div><div className={`export-note ${exactCurrent ? "success" : ""}`}><strong>{exactCurrent ? "Kernel says export-eligible" : "Export blocked"}</strong><span>{exactCurrent ? "The data workspace separately verifies the manifest and every downloaded byte." : "Preview, pending, stale and failed states cannot export an equilibrium."}</span></div></section>
      {exactBundle && domain ? <div id="verified-data"><Suspense fallback={<section className="data-workspace section-shell" role="status"><p className="eyebrow">Verified data</p><h2>Loading integrity tools</h2><p>No download is available until the verifier is ready.</p></section>}><DataWorkspace client={auth.client} capability={domain} exact={exactBundle} maxArtifactBytes={state.capabilities?.service.limits.artifact_bytes ?? 0} onRestoreDeltas={restoreDeltas} onUnauthorized={() => { auth.expireSession(); navigate("/login?next=/explorer", { replace: true }); }} /></Suspense></div> : null}
    </>
  );
}

export function ExplorerPage() {
  const [mode, setMode] = useState<"current" | "target">("current");
  return (
    <>
      <header className="explorer-top section-shell">
        <div><p className="eyebrow">Scientific instrument</p><h1>Equilibrium Explorer</h1><p className="explorer-lede">One maintained Python Kernel, two carefully separated scientific workflows.</p></div>
        <div className="mode-switch" role="tablist" aria-label="Explorer mode">
          <button type="button" role="tab" aria-selected={mode === "current"} onClick={() => setMode("current")}><span>01</span> PF current response</button>
          <button type="button" role="tab" aria-selected={mode === "target"} onClick={() => setMode("target")}><span>02</span> Target shape design</button>
        </div>
      </header>
      {mode === "current" ? <CurrentResponseMode /> : <TargetDesignPage />}
    </>
  );
}
