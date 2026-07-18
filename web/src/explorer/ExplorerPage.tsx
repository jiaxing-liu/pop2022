import { lazy, Suspense, useEffect, useMemo, useReducer, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ApiError, idempotencyKey, requestId } from "@/api/client";
import type {
  ArtifactDescriptorV1,
  ExactRequestV1,
  ExperimentalExactRequestV1,
  ForwardSuccessV1,
  PreviewRequestV1,
  PreviewSuccessV1,
  ServiceJobV1,
  TargetDesignRequestV1,
} from "@/api/types";
import { useAuth } from "@/app/AuthContext";
import { EquilibriumPlot, type PlotGrid } from "@/components/EquilibriumPlot";
import { TruthBanner, type TruthBannerProps } from "@/components/TruthBanner";
import { domainFromCapability, individualRange, type CurrentDomainV1 } from "@/domain/currentDomain";
import { saveBlob, verifyArtifactDownload } from "@/data/artifacts";
import {
  addCoil,
  currentGroupIds,
  draftFromPreset,
  forwardFromJob,
  makeExperimentalExactRequest,
  makeForwardRequest,
  matchingPointCountMinimum,
  removeCoil,
  validateTargetDesign,
  type TargetDesignDraft,
} from "@/domain/targetDesign";
import { useI18n } from "@/i18n";
import { clientPollingBudgetMs } from "./polling";
import {
  exactFromJob,
  experimentalExactFromJob,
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

type ResponseJacobian = NonNullable<
  PreviewSuccessV1["data"]["response_jacobian"]
>;

function ResponseJacobianPanel({
  jacobian,
  onDownload,
}: {
  jacobian: ResponseJacobian;
  onDownload: () => void;
}) {
  const { t } = useI18n();
  return (
    <details className="diagnostic-details jacobian-results" open>
      <summary>{t("current.responseJacobian")}</summary>
      <dl>
        <div><dt>model</dt><dd>{jacobian.model}</dd></div>
        <div><dt>status</dt><dd>{jacobian.status}</dd></div>
        <div><dt>{t("current.jacobian.success")}</dt><dd>{String(jacobian.success)}</dd></div>
        <div><dt>{t("current.jacobian.anchor")}</dt><dd>{jacobian.anchor_id}</dd></div>
        <div><dt>{t("current.jacobian.analyticDifference")}</dt><dd>{format(jacobian.maximum_analytic_absolute_difference)}</dd></div>
        <div><dt>{t("current.jacobian.analyticScaledDifference")}</dt><dd>{format(jacobian.maximum_analytic_scaled_difference)}</dd></div>
        <div><dt>{t("current.jacobian.fdError")}</dt><dd>{format(jacobian.maximum_finite_difference_scaled_error)}</dd></div>
      </dl>
      <div className="matrix-scroll">
        <table data-testid="complete-response-jacobian">
          <thead><tr>
            <th>{t("current.jacobian.observable")}</th>
            <th>{t("current.jacobian.group")}</th>
            <th>{t("current.jacobian.analyticRow")}</th>
            <th>{t("current.jacobian.implicit")}</th>
            <th>{t("current.jacobian.finiteDifference")}</th>
            <th>{t("current.jacobian.richardsonError")}</th>
            <th>{t("current.jacobian.step")}</th>
            <th>{t("current.jacobian.trustRadius")}</th>
          </tr></thead>
          <tbody>{jacobian.observable_names.flatMap((observable, row) =>
            jacobian.group_ids.map((group, column) => (
              <tr key={`${observable}-${group}`}>
                <th>{observable}</th>
                <td>{group}</td>
                <td>{String(jacobian.analytic_mask[row])}</td>
                <td>{format(jacobian.implicit_hat_per_current[row]?.[column])}</td>
                <td>{format(jacobian.finite_difference_hat_per_current[row]?.[column])}</td>
                <td>{format(jacobian.richardson_error_hat_per_current[row]?.[column])}</td>
                <td>{format(jacobian.finite_difference_steps_hat[column])}</td>
                <td>{format(jacobian.per_group_trust_radii_hat[column])}</td>
              </tr>
            )),
          )}</tbody>
        </table>
      </div>
      {jacobian.warnings.length ? <div className="state-diagnostic" data-tone="warning"><strong>{t("current.jacobian.warnings")}</strong><ul>{jacobian.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul></div> : null}
      {jacobian.errors.length ? <div className="state-diagnostic" data-tone="danger"><strong>{t("current.jacobian.errors")}</strong><ul>{jacobian.errors.map((error) => <li key={error}>{error}</li>)}</ul></div> : null}
      <button className="button button-secondary" type="button" onClick={onDownload}>{t("current.downloadJacobian")}</button>
    </details>
  );
}

function handleAuthentication(error: unknown, expire: () => void, navigate: ReturnType<typeof useNavigate>, loginUrl = "/login?next=/explorer"): boolean {
  if (error instanceof ApiError && error.status === 401) {
    expire();
    navigate(loginUrl, { replace: true });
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

function truthFor(state: ExplorerState, translate?: ReturnType<typeof useI18n>["t"]): TruthBannerProps {
  const m = (id: string, fallback: string, values?: Record<string, string | number>) => translate?.(id, values) ?? fallback;
  const job = state.exact.job;
  if (state.phase === "loading") return { tone: "neutral", eyebrow: m("current.truth.initializing", "Initializing instrument"), title: m("current.truth.validating", "Validating the Kernel and service capability"), detail: m("app.loading.detail", "No calculation has run."), badge: m("current.truth.loading", "Loading") };
  if (state.phase === "failed") return { tone: "danger", eyebrow: m("current.truth.capabilityRejected", "Capability rejected"), title: m("current.truth.unavailable", "Explorer is unavailable"), detail: state.capabilityError ?? m("current.truth.capabilityFailed", "The service capability could not be validated."), badge: m("current.truth.noResult", "No result") };
  if (state.validation !== null && !state.validation.valid) return { tone: "danger", eyebrow: m("current.truth.inputRejected", "Input rejected"), title: m("current.truth.invalidCurrent", "A signed current is invalid"), detail: m("current.truth.correctFields", "Correct every field before preview or exact computation."), badge: m("current.truth.noRequest", "No request") };
  if (state.exact.error) return { tone: "danger", eyebrow: m("current.truth.exactFailed", "Exact computation failed"), title: m("current.truth.noPublished", "No new equilibrium was published"), detail: state.exact.error, badge: state.exact.result ? m("current.truth.stale", "Prior result stale") : m("current.truth.noResult", "No result") };
  if (job?.state === "queued") return { tone: "info", eyebrow: m("current.truth.queued", "Exact job queued"), title: m("current.truth.waitWorker", "Waiting for the single Python Kernel worker"), detail: m("current.truth.queuedDetail", "The visible field is still a non-equilibrium preview. Inputs are locked to this job."), badge: m("current.truth.exportBlocked", "Export blocked"), progress: job.progress };
  if (job?.state === "running") return { tone: "info", eyebrow: m("current.truth.running", "Exact solve running"), title: m("current.truth.reequilibrating", "Re-equilibrating from the accepted anchor"), detail: m("current.truth.attempt", `Attempt ${job.attempt_count}. Cancellation preserves any prior exact result as stale.`, { attempt: job.attempt_count }), badge: m("current.truth.exportBlocked", "Export blocked"), progress: job.progress };
  if (job?.state === "cancel_requested") return { tone: "warning", eyebrow: m("current.truth.cancelRequested", "Cancellation requested"), title: m("current.truth.stopping", "Stopping the exact Kernel child"), detail: m("current.truth.cancelDetail", "No result is eligible until the worker confirms a terminal state."), badge: m("current.truth.cancelling", "Cancelling"), progress: job.progress };
  if (job && ["cancelled", "timed_out", "interrupted", "failed"].includes(job.state)) return { tone: "danger", eyebrow: m("current.truth.terminal", `Exact job ${job.state.replace("_", " ")}`, { state: job.state.replace("_", " ") }), title: m("current.truth.noProduced", "No new equilibrium was produced"), detail: job.error?.message ?? m("current.truth.retry", "Review the attempted-run status, reduce the perturbation, and submit a new job."), badge: state.exact.result ? m("current.truth.stale", "Prior result stale") : m("current.truth.noResult", "No result") };
  const exactCurrent = state.exact.result?.revision === state.revision ? state.exact.result.response : null;
  if (exactCurrent) {
    if (exactCurrent.operation === "experimental_exact") {
      return {
        tone: "warning",
        eyebrow: m("current.truth.experimentalExact", "Experimental exact equilibrium"),
        title: m("current.truth.experimentalConverged", "Converged outside the frozen production certificate"),
        detail: exactCurrent.warnings.join(" ") || m("current.truth.experimentalDetail", "The Python Kernel converged and passed its numerical gates. This result remains experimental and is not production-GEQDSK qualified."),
        badge: m("current.truth.experimentalBadge", "Experimental"),
        progress: 100,
      };
    }
    const warning = exactCurrent.warnings.length > 0;
    return { tone: warning ? "warning" : "success", eyebrow: warning ? m("current.truth.qualifiedWarning", "Exact equilibrium qualified with warning") : m("current.truth.qualified", "Exact equilibrium qualified"), title: warning ? m("current.truth.reviewWarning", "Converged; review the published warning") : m("current.truth.converged", "Converged inside the accepted current domain"), detail: warning ? exactCurrent.warnings.join(" ") : m("current.truth.passed", "Kernel truth, residual and topology gates passed. Scientific files are independently hash-verified before download."), badge: m("current.truth.exact", "Exact equilibrium"), progress: 100 };
  }
  if (state.validation?.valid && !state.validation.qualified) return {
    tone: "warning",
    eyebrow: m("current.truth.experimentalReady", "Experimental exact input ready"),
    title: state.validation.tier === "exploratory"
      ? m("current.truth.highRiskReady", "High-risk exact exploration is ready to submit")
      : m("current.truth.outsideCertificateReady", "Outside the frozen production certificate"),
    detail: m("current.truth.noExperimentalPreview", "No frozen-source preview is run here. Submit to the Python Kernel to learn whether a new equilibrium converges; production GEQDSK remains blocked."),
    badge: m("current.truth.experimentalBadge", "Experimental"),
  };
  if (state.exact.result && state.exact.result.revision !== state.revision && state.preview.phase !== "ready") return { tone: "warning", eyebrow: m("current.truth.inputsChanged", "Inputs changed"), title: m("current.truth.staleTitle", "Prior exact result is stale"), detail: m("current.truth.staleDetail", "The retained result does not represent these currents. Waiting for a new frozen-source preview."), badge: m("current.truth.exportBlocked", "Export blocked") };
  if (state.preview.phase === "pending") return { tone: "preview", eyebrow: m("current.truth.preview", "Frozen-source preview"), title: m("current.truth.updating", "Updating — not an equilibrium"), detail: m("current.truth.superposing", "Changed coil flux is being superposed on the frozen accepted source."), badge: m("current.truth.exportBlocked", "Export blocked") };
  if (state.preview.phase === "failed") return { tone: "danger", eyebrow: m("current.truth.previewUnavailable", "Preview unavailable"), title: m("current.truth.noField", "No current field response is displayed"), detail: state.preview.error ?? m("current.truth.previewFailed", "The preview request failed."), badge: m("current.truth.noResult", "No result") };
  if (state.preview.response) return { tone: state.preview.response.warnings.length ? "warning" : "preview", eyebrow: m("current.truth.preview", "Frozen-source preview"), title: m("current.truth.notEquilibrium", "Not an equilibrium"), detail: state.preview.response.warnings.length ? state.preview.response.warnings.join(" ") : m("current.truth.previewDetail", "Coil deltas are superposed on the frozen accepted source. Request an exact solve before equilibrium reuse."), badge: m("current.truth.exportBlocked", "Export blocked") };
  return { tone: "neutral", eyebrow: m("current.truth.ready", "Explorer ready"), title: m("current.truth.waitPreview", "Waiting for a validated preview"), detail: m("current.truth.empty", "No equilibrium is implied while the field is empty."), badge: m("current.truth.noResult", "No result") };
}

function CurrentResponseMode() {
  const auth = useAuth();
  const navigate = useNavigate();
  const { path, t } = useI18n();
  const loginUrl = `${path("/login")}?next=${encodeURIComponent(path("/explorer"))}`;
  const [state, dispatch] = useReducer(explorerReducer, initialExplorerState);
  const [copyStatus, setCopyStatus] = useState("");
  const [plotView, setPlotView] = useState<"detail" | "machine">("machine");
  const [includeJacobian, setIncludeJacobian] = useState(false);
  const [responsePresetId, setResponsePresetId] = useState("symmetric_baseline");
  const [responseDraft, setResponseDraft] = useState<TargetDesignDraft | null>(null);
  const [topologyRevision, setTopologyRevision] = useState(0);
  const [baselineRequest, setBaselineRequest] = useState<TargetDesignRequestV1 | null>(null);
  const [baselineJob, setBaselineJob] = useState<ServiceJobV1 | null>(null);
  const [baselineJobRevision, setBaselineJobRevision] = useState<number | null>(null);
  const [baselineResult, setBaselineResult] = useState<ForwardSuccessV1 | null>(null);
  const [baselineResultRevision, setBaselineResultRevision] = useState<number | null>(0);
  const [baselineError, setBaselineError] = useState<{ code: string; message: string } | null>(null);
  const [artifactError, setArtifactError] = useState<{ code: string; message: string } | null>(null);
  const previewAbort = useRef<AbortController | null>(null);
  const pollingWindow = useRef<{ jobId: string; started: number } | null>(null);
  const baselinePollingWindow = useRef<{ jobId: string; started: number } | null>(null);

  useEffect(() => {
    let active = true;
    void auth.client.capabilities().then((capabilities) => {
      if (active) {
        dispatch({ type: "CAPABILITIES_READY", capabilities });
        const preset = capabilities.target_design.presets.find((item) => item.preset_id === "symmetric_baseline")
          ?? capabilities.target_design.presets[0];
        if (preset === undefined) throw new Error("No PF topology preset was published.");
        setResponsePresetId(preset.preset_id);
        setResponseDraft(draftFromPreset(preset));
      }
    }).catch((error: unknown) => {
      if (!active || handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
      dispatch({ type: "CAPABILITIES_FAILED", error: error instanceof Error ? error.message : "Capability request failed." });
    });
    return () => { active = false; };
  }, [auth.client, auth.expireSession, loginUrl, navigate]);

  useEffect(() => {
    if (
      state.capabilities === null ||
      state.activeDomain?.source !== "accepted_baseline" ||
      state.validation?.valid !== true ||
      !state.validation.qualified ||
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
          include_response_jacobian: includeJacobian,
        },
      };
      void auth.client.preview(payload, controller.signal).then((response) => {
        dispatch({ type: "PREVIEW_READY", revision, requestId: request, response });
      }).catch((error: unknown) => {
        if (controller.signal.aborted || handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
        const detail = errorDetail(error, "preview_request_failed", "Preview failed.");
        dispatch({ type: "PREVIEW_FAILED", revision, requestId: request, code: detail.code, error: detail.message });
      });
    }, 180);
    return () => { window.clearTimeout(timer); previewAbort.current?.abort(); };
  }, [auth.client, auth.expireSession, includeJacobian, loginUrl, navigate, state.activeDomain?.source, state.capabilities, state.exact.job, state.revision, state.validation]);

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
    const activeDomain = state.activeDomain;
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
            const response = exactRequest.operation === "exact"
              ? exactFromJob(latest, exactRequest, interactiveCapability)
              : activeDomain === null
                ? (() => { throw new Error("Experimental current baseline is unavailable."); })()
                : experimentalExactFromJob(latest, exactRequest, activeDomain);
            dispatch({ type: "EXACT_READY", revision: exactRevision, job: latest, response });
          } catch (error) {
            const detail = errorDetail(error, "exact_response_rejected", "Exact response was rejected.");
            dispatch({ type: "EXACT_FAILED", job: latest, code: detail.code, error: detail.message });
          }
          return;
        }
        if (["cancelled", "failed", "timed_out", "interrupted"].includes(latest.state)) return;
        timer = window.setTimeout(() => void poll(), document.visibilityState === "hidden" ? 5000 : 1200);
      } catch (error) {
        if (!active || handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
        const detail = errorDetail(error, "job_polling_failed", "Job polling failed.");
        dispatch({ type: "EXACT_FAILED", job, code: detail.code, error: detail.message });
      }
    };
    timer = window.setTimeout(() => void poll(), 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [auth.client, auth.expireSession, loginUrl, navigate, state.activeDomain, state.capabilities, state.exact.job, state.exact.request, state.exact.revision]);

  const responsePreset = state.capabilities?.target_design.presets.find(
    (item) => item.preset_id === responsePresetId,
  ) ?? null;
  const topologyValidation = useMemo(() => {
    if (responseDraft === null || responsePreset === null || state.capabilities === null) {
      return { valid: false, errors: [] as string[] };
    }
    return validateTargetDesign(responseDraft, responsePreset, state.capabilities.target_design);
  }, [responseDraft, responsePreset, state.capabilities]);
  const topologyLocked = isJobActive(baselineJob) || isJobActive(state.exact.job);
  const currentBaselineResult = baselineResult !== null && baselineResultRevision === topologyRevision
    ? baselineResult
    : null;

  useEffect(() => {
    if (
      !isJobActive(baselineJob) ||
      baselineRequest === null ||
      baselineJobRevision === null ||
      responsePreset === null ||
      state.capabilities === null
    ) return;
    const jobId = baselineJob.id;
    if (baselinePollingWindow.current?.jobId !== jobId) {
      baselinePollingWindow.current = { jobId, started: performance.now() };
    }
    const budget = clientPollingBudgetMs(state.capabilities.service.limits.deadline_seconds);
    let active = true;
    let timer = 0;
    const poll = async () => {
      const windowState = baselinePollingWindow.current;
      if (windowState === null || windowState.jobId !== jobId || performance.now() - windowState.started > budget) {
        setBaselineError({ code: "client_polling_deadline", message: "Baseline polling exceeded the accepted service deadline and transport grace." });
        return;
      }
      try {
        const latest = await auth.client.job(jobId);
        if (!active) return;
        setBaselineJob(latest);
        if (latest.state === "succeeded") {
          const forward = forwardFromJob(latest, baselineRequest, responsePreset);
          const published = forward.data.response_baseline;
          const expectedGroups = new Set(
            baselineRequest.payload.design.filaments.map((item) => item.group_id),
          );
          if (
            !published.available ||
            published.anchor_id === null ||
            published.group_ids.length !== expectedGroups.size ||
            new Set(published.group_ids).size !== expectedGroups.size ||
            published.group_ids.some((item) => !expectedGroups.has(item)) ||
            published.baseline_currents_hat.length !== expectedGroups.size ||
            published.per_group_scale_hat.length !== expectedGroups.size ||
            published.baseline_currents_hat.some((value) => !Number.isFinite(value)) ||
            published.per_group_scale_hat.some((value) => !Number.isFinite(value) || value <= 0)
          ) {
            throw new Error("The Python Kernel did not publish a usable response baseline for this PF topology.");
          }
          const domain: CurrentDomainV1 = {
            group_ids: [...published.group_ids],
            baseline_currents_hat: [...published.baseline_currents_hat],
            per_group_scale_hat: [...published.per_group_scale_hat],
            normalized_radius: published.qualified_normalized_radius,
            qualification_eligible: false,
            source: "custom_forward",
          };
          setBaselineResult(forward);
          setBaselineResultRevision(baselineJobRevision);
          setBaselineError(null);
          baselinePollingWindow.current = null;
          dispatch({ type: "DOMAIN_CHANGED", domain });
          return;
        }
        if (["cancelled", "failed", "timed_out", "interrupted"].includes(latest.state)) {
          setBaselineError(latest.error ?? { code: latest.state, message: `The response-baseline job was ${latest.state}.` });
          baselinePollingWindow.current = null;
          return;
        }
        timer = window.setTimeout(() => void poll(), document.visibilityState === "hidden" ? 5000 : 1200);
      } catch (error) {
        if (!active || handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
        setBaselineError(errorDetail(error, "response_baseline_failed", "Response baseline failed."));
      }
    };
    timer = window.setTimeout(() => void poll(), 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [auth.client, auth.expireSession, baselineJob, baselineJobRevision, baselineRequest, loginUrl, navigate, responsePreset, state.capabilities]);

  const editResponseTopology = (update: (draft: TargetDesignDraft) => void) => {
    if (topologyLocked) return;
    setResponseDraft((previous) => {
      if (previous === null) return previous;
      const next = structuredClone(previous);
      update(next);
      return next;
    });
    setTopologyRevision((value) => value + 1);
    setBaselineResultRevision(null);
    setBaselineError(null);
    setArtifactError(null);
    dispatch({ type: "DOMAIN_CHANGED", domain: null });
  };

  const selectResponsePreset = (presetId: string) => {
    if (topologyLocked || state.capabilities === null) return;
    const preset = state.capabilities.target_design.presets.find((item) => item.preset_id === presetId);
    if (preset === undefined) return;
    setResponsePresetId(preset.preset_id);
    setResponseDraft(draftFromPreset(preset));
    setTopologyRevision((value) => value + 1);
    setBaselineJob(null);
    setBaselineRequest(null);
    setBaselineResultRevision(null);
    setBaselineError(null);
    dispatch({ type: "DOMAIN_CHANGED", domain: null });
  };

  const restoreAcceptedBaseline = () => {
    if (topologyLocked || state.capabilities === null) return;
    const preset = state.capabilities.target_design.presets.find((item) => item.preset_id === "symmetric_baseline");
    if (preset === undefined) return;
    setResponsePresetId(preset.preset_id);
    setResponseDraft(draftFromPreset(preset));
    setTopologyRevision((value) => value + 1);
    setBaselineJob(null);
    setBaselineRequest(null);
    setBaselineResult(null);
    setBaselineResultRevision(null);
    setBaselineError(null);
    dispatch({ type: "DOMAIN_CHANGED", domain: domainFromCapability(state.capabilities.interactive) });
  };

  const submitResponseBaseline = async () => {
    if (
      responseDraft === null || responsePreset === null || state.capabilities === null ||
      !topologyValidation.valid || topologyLocked
    ) return;
    const request = makeForwardRequest(
      requestId("response-baseline"),
      responseDraft,
      state.capabilities.target_design,
    );
    try {
      const job = await auth.client.submitForward(request, idempotencyKey());
      setBaselineRequest(request);
      setBaselineJob(job);
      setBaselineJobRevision(topologyRevision);
      setBaselineResultRevision(null);
      setBaselineError(null);
      baselinePollingWindow.current = null;
    } catch (error) {
      if (handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
      setBaselineError(errorDetail(error, "response_baseline_admission_failed", "Response baseline admission failed."));
    }
  };

  const submitExact = async () => {
    if (
      state.capabilities === null || state.activeDomain === null ||
      state.validation?.valid !== true || responseDraft === null || isJobActive(state.exact.job)
    ) return;
    const qualified = state.activeDomain.source === "accepted_baseline" && state.validation.qualified;
    const payload: ExactRequestV1 | ExperimentalExactRequestV1 = qualified
      ? {
          contract_version: "1.0.0",
          operation: "exact",
          request_id: requestId("exact"),
          payload: {
            domain_certificate_id: state.capabilities.interactive.domain_certificate_id,
            exact_anchor_id: state.capabilities.interactive.exact_anchor_id,
            delta_currents_hat: state.validation.deltas,
          },
        }
      : makeExperimentalExactRequest(
          requestId("experimental-exact"),
          responseDraft,
          state.validation.deltas,
        );
    try {
      const job = payload.operation === "exact"
        ? await auth.client.submitExact(payload, idempotencyKey())
        : await auth.client.submitExperimentalExact(payload, idempotencyKey());
      dispatch({ type: "JOB_STARTED", revision: state.revision, request: payload, job });
    } catch (error) {
      if (handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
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
      if (handleAuthentication(error, auth.expireSession, navigate, loginUrl)) return;
      const detail = errorDetail(error, "job_cancellation_failed", "Cancellation failed.");
      dispatch({ type: "EXACT_FAILED", job: activeJob, code: detail.code, error: detail.message });
    }
  };

  const cancelBaseline = async () => {
    if (!isJobActive(baselineJob)) return;
    try {
      setBaselineJob(await auth.client.cancel(baselineJob.id));
    } catch (error) {
      setBaselineError(errorDetail(error, "baseline_cancellation_failed", "Response-baseline cancellation failed."));
    }
  };

  const exactCurrent = state.exact.result?.revision === state.revision ? state.exact.result.response : null;
  const displayed = exactCurrent ?? state.preview.response;
  const plot = useMemo(() => {
    if (displayed === null) {
      if (currentBaselineResult === null) return null;
      return {
        grid: { ...currentBaselineResult.data.grid, psi_hat: currentBaselineResult.data.grid.psi_total_hat } satisfies PlotGrid,
        boundary: currentBaselineResult.data.geometry.lcfs_points_hat,
        critical: currentBaselineResult.data.critical_points,
        label: t("current.plot.baselineLabel"),
      };
    }
    if (displayed.operation === "preview") return {
      grid: { ...displayed.data.grid, psi_hat: displayed.data.grid.psi_preview_hat } satisfies PlotGrid,
      boundary: displayed.data.boundary.points_hat,
      critical: displayed.data.critical_points,
      label: t("current.plot.previewLabel"),
    };
    return {
      grid: { ...displayed.data.grid, psi_hat: displayed.data.grid.psi_total_hat } satisfies PlotGrid,
      boundary: displayed.data.lcfs.points_hat,
      critical: displayed.data.critical_points,
      label: t("current.plot.exactLabel"),
    };
  }, [currentBaselineResult, displayed, t]);
  const truth = truthFor(state, t);
  const currentLocked = isJobActive(state.exact.job) || isJobActive(baselineJob);
  const domain = state.activeDomain;
  const baselineGeometry = responseDraft;
  const currentValues = state.validation?.values ?? {};
  const identity = exactCurrent?.data.state_id ?? state.preview.response?.request_sha256 ?? currentBaselineResult?.request_sha256 ?? null;
  const identityLabel = exactCurrent
    ? t("current.identity.exact")
    : state.preview.response
      ? t("current.identity.preview")
      : t("current.identity.visible");
  const attemptedExactDiagnostic = state.exact.error !== null
    ? { code: state.exact.errorCode ?? "exact_request_failed", message: state.exact.error }
    : state.exact.job?.error ?? null;
  const exactBundle = useMemo(() => {
    if (
      exactCurrent === null || state.exact.request === null || state.exact.job === null ||
      exactCurrent.operation !== "exact" || state.exact.request.operation !== "exact" ||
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
  const downloadJacobian = () => {
    const jacobian = state.preview.response?.data.response_jacobian;
    if (jacobian === null || jacobian === undefined) return;
    const header = [
      "observable",
      "group_id",
      "analytic_row",
      "implicit_hat_per_current",
      "finite_difference_hat_per_current",
      "richardson_error_hat_per_current",
      "finite_difference_step_hat",
      "trust_radius_hat",
    ];
    const rows = jacobian.observable_names.flatMap((observable, row) =>
      jacobian.group_ids.map((group, column) => [
        observable,
        group,
        String(jacobian.analytic_mask[row]),
        jacobian.implicit_hat_per_current[row]?.[column] === null
          ? ""
          : String(jacobian.implicit_hat_per_current[row]?.[column]),
        String(jacobian.finite_difference_hat_per_current[row]?.[column]),
        String(jacobian.richardson_error_hat_per_current[row]?.[column]),
        String(jacobian.finite_difference_steps_hat[column]),
        String(jacobian.per_group_trust_radii_hat[column]),
      ]),
    );
    const cell = (value: string) => /[",\n]/.test(value)
      ? `"${value.replaceAll('"', '""')}"`
      : value;
    const csv = [header, ...rows]
      .map((items) => items.map(cell).join(","))
      .join("\n") + "\n";
    saveBlob(new TextEncoder().encode(csv), "text/csv", `openfusionlab-response-jacobian-${jacobian.anchor_id.slice(0, 12)}.csv`);
  };
  const downloadExperimentalArtifact = async (artifact: ArtifactDescriptorV1) => {
    if (state.exact.job?.state !== "succeeded" || state.capabilities === null) return;
    try {
      setArtifactError(null);
      const response = await auth.client.artifact(
        state.exact.job.id,
        artifact.relative_path,
        state.capabilities.service.limits.artifact_bytes,
      );
      const verified = await verifyArtifactDownload(response, artifact);
      saveBlob(
        verified.bytes,
        artifact.media_type,
        artifact.relative_path.split("/").at(-1) ?? "openfusionlab-experimental-artifact",
      );
    } catch (error) {
      setArtifactError(errorDetail(error, "artifact_integrity_failed", "Artifact integrity verification failed."));
    }
  };
  const experimentalArtifacts = exactCurrent?.operation === "experimental_exact"
    ? exactCurrent.artifacts
    : [];
  const topologyGroups = responseDraft === null ? [] : currentGroupIds(responseDraft);
  const topologyRanges = state.capabilities?.target_design.editable_ranges;
  const editableTopologyFilaments = responsePreset?.symmetry === "up_down_mirrored"
    ? responseDraft?.filaments.filter((item) => item.id.endsWith("U")) ?? []
    : responseDraft?.filaments ?? [];
  const topologyMatchingMinimum = responseDraft === null || responsePreset === null
    ? 0
    : matchingPointCountMinimum(responseDraft, responsePreset.symmetry);
  const setTopologyFilament = (id: string, coordinate: "R_hat" | "Z_hat", value: number) => {
    editResponseTopology((next) => {
      const item = next.filaments.find((filament) => filament.id === id);
      if (item === undefined) return;
      item[coordinate] = value;
      if (responsePreset?.symmetry === "up_down_mirrored") {
        const lower = next.filaments.find((filament) => filament.id === `${id.slice(0, -1)}L`);
        if (lower !== undefined) lower[coordinate] = coordinate === "Z_hat" ? -value : value;
      }
    });
  };

  return (
    <>
      <section className="mode-context section-shell"><div><p className="eyebrow">{t("current.domain")}</p><h2>{t("explorer.currentMode")}</h2></div><div className="case-selector"><label htmlFor="case">{t("current.case")}</label><select id="case" value={responsePresetId} disabled={topologyLocked || state.capabilities === null} onChange={(event) => selectResponsePreset(event.target.value)}>{state.capabilities?.target_design.presets.map((preset) => <option value={preset.preset_id} key={preset.preset_id}>{preset.label}</option>)}</select><p>{t("current.caseHelp")}</p></div></section>
      <section className="response-topology section-shell" aria-labelledby="response-topology-heading">
        <div className="panel-heading"><div><p className="eyebrow">{t("current.topology.eyebrow")}</p><h2 id="response-topology-heading">{t("current.topology.title")}</h2></div><div className="topology-actions"><span className="badge">{t("current.topology.groupCount", { count: topologyGroups.length })}</span><button className="button button-secondary" type="button" disabled={topologyLocked || state.capabilities === null} onClick={restoreAcceptedBaseline}>{t("current.topology.restoreAccepted")}</button></div></div>
        <p className="rail-note">{t("current.topology.help")}</p>
        {responseDraft && responsePreset && topologyRanges ? <>
          <div className="topology-toolbar"><button className="button button-secondary" type="button" disabled={topologyLocked || topologyGroups.length >= topologyRanges.current_group_count[1]} onClick={() => editResponseTopology((next) => addCoil(next, responsePreset.symmetry))}>{responsePreset.symmetry === "up_down_mirrored" ? t("target.coils.addPair") : t("target.coils.addFilament")}</button><span>{t("target.coils.bounds", { minimum: topologyRanges.current_group_count[0], maximum: topologyRanges.current_group_count[1] })}</span></div>
          <div className="response-topology-grid">{editableTopologyFilaments.map((filament) => <fieldset className="design-group" key={filament.group_id} disabled={topologyLocked}><legend>{filament.group_id}</legend><div className="design-grid"><label><span>R̂</span><input type="number" min={topologyRanges.coil_R_hat[0]} max={topologyRanges.coil_R_hat[1]} step="0.01" value={filament.R_hat} onChange={(event) => setTopologyFilament(filament.id, "R_hat", Number(event.currentTarget.value))} /></label><label><span>Ẑ</span><input type="number" min={responsePreset.symmetry === "up_down_mirrored" ? 0 : topologyRanges.coil_Z_hat[0]} max={topologyRanges.coil_Z_hat[1]} step="0.01" value={filament.Z_hat} onChange={(event) => setTopologyFilament(filament.id, "Z_hat", Number(event.currentTarget.value))} /></label></div><button className="button button-secondary topology-remove" type="button" disabled={topologyGroups.length <= topologyRanges.current_group_count[0]} onClick={() => editResponseTopology((next) => removeCoil(next, responsePreset.symmetry, filament.group_id))}>{t("target.coils.remove", { id: filament.group_id })}</button></fieldset>)}</div>
          <div className="response-baseline-controls"><label><span>{t("target.matching.count")}</span><input type="number" min={topologyMatchingMinimum} max={topologyRanges.matching_point_count_max} step="1" value={responseDraft.matching_point_count} disabled={topologyLocked} onChange={(event) => editResponseTopology((next) => { next.matching_point_count = Number(event.currentTarget.value); })} /></label><span>{t("current.topology.minimumPoints", { count: topologyMatchingMinimum })}</span>{isJobActive(baselineJob) ? <button className="button button-secondary" type="button" onClick={() => void cancelBaseline()}>{t("current.cancel")}</button> : <button className="button button-primary" type="button" disabled={!topologyValidation.valid || topologyLocked} onClick={() => void submitResponseBaseline()}>{t("current.topology.buildBaseline")}</button>}</div>
          {topologyValidation.errors.length ? <div className="state-diagnostic" data-tone="danger"><strong>{t("current.topology.invalid")}</strong><ul>{topologyValidation.errors.map((error) => <li key={error}>{error}</li>)}</ul></div> : null}
          {baselineError ? <div className="state-diagnostic" data-tone="danger"><strong>{baselineError.code}</strong><p>{baselineError.message}</p></div> : null}
          {state.activeDomain ? <div className="state-diagnostic" data-tone={state.activeDomain.source === "accepted_baseline" ? "success" : "warning"}><strong>{state.activeDomain.source === "accepted_baseline" ? t("current.topology.acceptedActive") : t("current.topology.experimentalActive")}</strong><p>{state.activeDomain.source === "accepted_baseline" ? t("current.topology.acceptedDetail") : t("current.topology.experimentalDetail")}</p></div> : <div className="state-diagnostic" data-tone="warning"><strong>{t("current.topology.baselineRequired")}</strong><p>{t("current.topology.baselineRequiredDetail")}</p></div>}
        </> : null}
      </section>
      <TruthBanner {...truth} action={isJobActive(state.exact.job) ? <button className="button button-secondary" type="button" onClick={() => void cancel()}>{t("current.cancel")}</button> : <button className="button button-primary" type="button" disabled={state.validation?.valid !== true || state.phase !== "ready" || state.activeDomain === null || isJobActive(baselineJob)} onClick={() => void submitExact()}>{state.validation?.qualified ? t("current.solve") : t("current.solveExperimental")}</button>} />
      <div className="instrument-grid section-shell">
        <section className="control-rail" aria-labelledby="current-heading">
          <div className="panel-heading"><div><p className="eyebrow">{t("current.signed")}</p><h2 id="current-heading">{t("current.groups")}</h2></div><button className="icon-button" type="button" aria-label={t("current.reset")} disabled={currentLocked || domain === null} onClick={() => dispatch({ type: "RESET_CURRENTS" })}>↺</button></div>
          <p className="rail-note">{t("current.note")}</p>
          <div className="coil-list">{domain?.group_ids.map((id, index) => {
            const baseline = domain.baseline_currents_hat[index] as number;
            const scale = domain.per_group_scale_hat[index] as number;
            const [minimum, maximum] = individualRange(domain, index);
            const numeric = currentValues[id];
            const inputError = state.validation?.errors[id];
            return <fieldset className={`coil-field ${inputError ? "invalid" : ""}`} key={id} disabled={currentLocked}>
              <legend><span className={`polarity ${numeric !== undefined && numeric < 0 ? "negative" : ""}`} aria-hidden="true" />{id.replace("_", " ")}</legend>
              <label htmlFor={`${id}-number`}>{t("current.total")}</label><div className="value-wrap"><input id={`${id}-number`} inputMode="decimal" value={state.currentText[id] ?? ""} aria-describedby={`${id}-detail${inputError ? ` ${id}-error` : ""}`} onChange={(event) => dispatch({ type: "CURRENT_CHANGED", id, value: event.target.value })} /><span>Î</span></div>
              <label className="range-label" htmlFor={`${id}-range`}>{t("current.slider")}</label><input id={`${id}-range`} type="range" min={minimum} max={maximum} step={(maximum - minimum) / 200} value={numeric !== undefined && numeric >= minimum && numeric <= maximum ? numeric : baseline} onChange={(event) => dispatch({ type: "CURRENT_CHANGED", id, value: event.target.value })} />
              <p id={`${id}-detail`} className="field-detail">Δ {format((numeric ?? baseline) - baseline, 3)} · scale {format(scale, 3)} Î</p>
              {inputError ? <p id={`${id}-error`} className="field-error">{inputError}</p> : null}
            </fieldset>;
          })}</div>
          <div className={`domain-meter ${state.validation?.valid === false ? "invalid" : ""}`}><span>{t("current.coupledNorm")}</span><strong>{state.validation?.normalizedNorm === null || state.validation?.normalizedNorm === undefined ? "—" : state.validation.normalizedNorm.toExponential(5)}</strong><small>{state.validation?.tier === "qualified" ? t("current.tier.qualified", { radius: domain?.normalized_radius.toExponential(5) ?? "—" }) : state.validation?.tier === "experimental" ? t("current.tier.experimental") : state.validation?.tier === "exploratory" ? t("current.tier.exploratory") : t("current.tier.unavailable")}</small></div>
          <label className="export-choice jacobian-choice"><input type="checkbox" checked={includeJacobian} disabled={currentLocked || domain?.source !== "accepted_baseline"} onChange={(event) => setIncludeJacobian(event.currentTarget.checked)} /><span><strong>{t("current.jacobian")}</strong><small>{domain?.source === "accepted_baseline" ? t("current.jacobianHelp") : t("current.jacobianAcceptedOnly")}</small></span></label>
          <details className="convention-disclosure"><summary>{t("current.frozen")}</summary><dl><div><dt>COCOS</dt><dd>3</dd></div><div><dt>ψ</dt><dd>Φp / (2π)</dd></div><div><dt>2π</dt><dd>{t("current.noExtra")}</dd></div><div><dt>Array</dt><dd>(NZ, NR)</dd></div></dl></details>
        </section>
        <section className="plot-panel" aria-labelledby="plot-heading">
          <div className="panel-heading plot-heading"><div><p className="eyebrow">{t("current.field")}</p><h2 id="plot-heading">{t("current.returned")}</h2></div><div className="plot-tools"><div className="view-switch" aria-label={t("current.plotExtent")}><button type="button" aria-pressed={plotView === "detail"} onClick={() => setPlotView("detail")}>{t("target.plasmaDetail")}</button><button type="button" aria-pressed={plotView === "machine"} onClick={() => setPlotView("machine")}>{t("target.machineView")}</button></div><span className="badge">{t("current.displayContours")}</span></div></div>
          <div className="plot-truth-row"><span>{displayed ? `${displayed.model} · ${displayed.status}` : currentBaselineResult ? `${currentBaselineResult.model} · response baseline` : t("current.noResponse")}</span><span>{displayed ? `${displayed.data.grid.shape[1]} R × ${displayed.data.grid.shape[0]} Z` : currentBaselineResult ? `${currentBaselineResult.data.grid.shape[1]} R × ${currentBaselineResult.data.grid.shape[0]} Z` : "—"}</span></div>
          {plot ? <EquilibriumPlot grid={plot.grid} boundary={plot.boundary} criticalPoints={plot.critical} label={plot.label} filaments={baselineGeometry?.filaments ?? []} currents={currentValues} view={plotView} /> : <div className="plot-empty" role="status"><span aria-hidden="true">ψ</span><p>{t("current.waitResponse")}</p><small>{t("current.noGeometry")}</small></div>}
          {domain ? <div className="polarity-key" aria-label={t("current.polarityKey")}>{domain.group_ids.map((id) => <span key={id}><i className={`polarity ${currentValues[id] !== undefined && (currentValues[id] as number) < 0 ? "negative" : ""}`} />{id.replace("_", " ")} {currentValues[id] !== undefined && (currentValues[id] as number) < 0 ? "−" : "+"}</span>)}</div> : null}
        </section>
        <aside className="diagnostic-rail" aria-labelledby="diagnostic-heading">
          <div className="panel-heading"><div><p className="eyebrow">{t("current.evidence")}</p><h2 id="diagnostic-heading">{t("current.diagnostics")}</h2></div><span className="badge">{t("current.liveContract")}</span></div>
          {displayed ? <>
            <div className="metric-feature"><span>{displayed.operation !== "preview" ? t("current.metric.exactStatus") : t("current.metric.previewTrust")}</span><strong>{displayed.operation !== "preview" ? displayed.truth.qualification_status : format(displayed.data.diagnostics.normalized_trust_norm, 3)}</strong><small>{displayed.operation !== "preview" ? t("current.metric.pdeResidual", { value: format(displayed.data.diagnostics.pde_relative_residual, 3) }) : t("current.metric.withinTrust", { value: String(displayed.data.diagnostics.within_linear_trust_region) })}</small></div>
            <dl className="metric-list"><div><dt>{t("current.metric.axisR")}</dt><dd>{format(displayed.data.critical_points.magnetic_axis.R_hat)}</dd></div><div><dt>{t("current.metric.axisZ")}</dt><dd>{format(displayed.data.critical_points.magnetic_axis.Z_hat)}</dd></div>{displayed.data.critical_points.x_points.flatMap((point, index) => [<div key={`x-${index}-r`}><dt>X{index + 1} R̂</dt><dd>{format(point.R_hat)}</dd></div>, <div key={`x-${index}-z`}><dt>X{index + 1} Ẑ</dt><dd>{format(point.Z_hat)}</dd></div>])}{Object.entries(displayed.data.observables).map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{format(value)}</dd></div>)}<div><dt>{t("current.metric.warnings")}</dt><dd>{displayed.warnings.length}</dd></div></dl>
            <details className="diagnostic-details"><summary>{t("current.completeDiagnostics", { operation: displayed.operation })}</summary><dl>{Object.entries(displayed.data.diagnostics).map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{Array.isArray(value) ? value.map((item) => format(item)).join(" · ") : typeof value === "number" ? format(value) : String(value)}</dd></div>)}</dl></details>
            {displayed.operation === "preview" && displayed.data.response_jacobian ? <ResponseJacobianPanel jacobian={displayed.data.response_jacobian} onDownload={downloadJacobian} /> : null}
          </> : <p className="rail-note">{t("current.diagnosticsAfterValidation")}</p>}
          {baselineGeometry ? <details className="diagnostic-details"><summary>{t("current.coilGeometry")}</summary><dl>{baselineGeometry.filaments.map((filament) => <div key={filament.id}><dt>{filament.id}</dt><dd>{filament.group_id} · R̂ {filament.R_hat.toFixed(6)} · Ẑ {filament.Z_hat.toFixed(6)}</dd></div>)}</dl></details> : null}
          {state.exact.result && state.exact.result.revision !== state.revision ? <div className="state-diagnostic"><p className="eyebrow">{t("current.retained.eyebrow")}</p><h3>{state.exact.result.response.data.state_id}</h3><p>{t("current.retained.detail", { old: state.exact.result.revision, current: state.revision })}</p></div> : null}
          {state.preview.phase === "failed" ? <div className="state-diagnostic" data-tone="danger"><p className="eyebrow">{t("current.previewDiagnostic")}</p><h3>{state.preview.errorCode ?? "preview_request_failed"}</h3><p>{state.preview.error}</p></div> : null}
          {attemptedExactDiagnostic ? <div className="state-diagnostic" data-tone="danger"><p className="eyebrow">{t("current.attemptedDiagnostic")}</p><h3>{attemptedExactDiagnostic.code}</h3><p>{attemptedExactDiagnostic.message}</p></div> : null}
          <details className="diagnostic-details"><summary>{t("current.identityTransport")}</summary><dl><div><dt>Kernel</dt><dd>{displayed?.kernel_version ?? state.capabilities?.kernel.kernel_version ?? "—"}</dd></div><div><dt>Service</dt><dd>{state.capabilities?.service.service_version ?? "—"}</dd></div><div><dt>Contract</dt><dd>{displayed?.contract_version ?? "1.0.0"}</dd></div><div><dt>COCOS</dt><dd>{displayed?.conventions.cocos ?? 3}</dd></div><div><dt>Axis order</dt><dd>{displayed?.conventions.array_order.shape ?? "(NZ,NR)"}</dd></div><div><dt>Request ID</dt><dd>{displayed?.request_id ?? state.exact.requestId ?? state.preview.requestId ?? "—"}</dd></div><div><dt>Request SHA-256</dt><dd>{displayed?.request_sha256 ?? "—"}</dd></div><div><dt>Exact state ID</dt><dd>{exactCurrent?.data.state_id ?? "—"}</dd></div><div><dt>Job</dt><dd>{state.exact.job?.id ?? "—"}</dd></div></dl></details>
        </aside>
      </div>
      <section className="result-band section-shell" aria-labelledby="result-heading"><div className="result-identity"><p className="eyebrow">{identityLabel}</p><h2 id="result-heading">{exactCurrent ? t("current.result.exact") : displayed ? t("current.result.preview") : currentBaselineResult ? t("current.result.baseline") : t("current.truth.noResult")}</h2><div className="result-id-row" data-request-id={displayed?.request_id ?? currentBaselineResult?.request_id ?? undefined}><p className="hash" title={identity ?? undefined}>{identity ?? t("current.identity.none")}</p><button className="icon-button" type="button" disabled={!identity} aria-label={t("current.identity.copy", { label: identityLabel })} onClick={() => { if (!identity) return; void navigator.clipboard.writeText(identity).then(() => setCopyStatus(t("current.identity.copied", { label: identityLabel })), () => setCopyStatus(t("current.identity.copyFailed"))); }}>⧉</button></div><p className="copy-status" role="status">{copyStatus}</p></div><div className="artifact-list"><p className="eyebrow">{t("current.scientificDownloads")}</p>{experimentalArtifacts.length ? experimentalArtifacts.map((artifact) => <button className="artifact-button ready" type="button" key={artifact.relative_path} onClick={() => void downloadExperimentalArtifact(artifact)}><span><strong>{artifact.relative_path}</strong><small>{artifact.media_type}</small></span><span>↓</span></button>) : <a className={`artifact-button ${exactBundle ? "ready" : "disabled"}`} href={exactBundle ? "#verified-data" : undefined} aria-disabled={!exactBundle}><span><strong>{t("current.verifiedWorkspace")}</strong><small>{t("current.workspaceFiles")}</small></span><span>{exactBundle ? t("current.ready") : t("current.blocked")}</span></a>}{artifactError ? <p className="field-error">{artifactError.code}: {artifactError.message}</p> : null}</div><div className={`export-note ${exactBundle ? "success" : ""}`}><strong>{exactBundle ? t("current.exportEligible") : t("current.truth.exportBlocked")}</strong><span>{exactBundle ? t("current.exportVerify") : exactCurrent?.operation === "experimental_exact" ? t("current.experimentalExportIneligible") : t("current.exportIneligible")}</span></div></section>
      {exactBundle && state.capabilities ? <div id="verified-data"><Suspense fallback={<section className="data-workspace section-shell" role="status"><p className="eyebrow">{t("data.eyebrow")}</p><h2>{t("current.integrityLoading")}</h2><p>{t("current.integrityBlocked")}</p></section>}><DataWorkspace client={auth.client} capability={state.capabilities.interactive} exact={exactBundle} maxArtifactBytes={state.capabilities.service.limits.artifact_bytes} onRestoreDeltas={restoreDeltas} onUnauthorized={() => { auth.expireSession(); navigate(loginUrl, { replace: true }); }} /></Suspense></div> : null}
    </>
  );
}

export function ExplorerPage() {
  const [mode, setMode] = useState<"current" | "target">("current");
  const { t } = useI18n();
  return (
    <>
      <header className="explorer-top section-shell">
        <div><p className="eyebrow">{t("explorer.eyebrow")}</p><h1>{t("explorer.title")}</h1><p className="explorer-lede">{t("explorer.lede")}</p></div>
        <div className="mode-switch" role="tablist" aria-label={t("explorer.mode")}>
          <button type="button" role="tab" aria-selected={mode === "current"} onClick={() => setMode("current")}><span>01</span> {t("explorer.currentMode")}</button>
          <button type="button" role="tab" aria-selected={mode === "target"} onClick={() => setMode("target")}><span>02</span> {t("explorer.targetMode")}</button>
        </div>
      </header>
      {mode === "current" ? <CurrentResponseMode /> : <TargetDesignPage />}
    </>
  );
}
