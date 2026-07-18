import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ApiError, idempotencyKey, requestId } from "@/api/client";
import type {
  ArtifactDescriptorV1,
  ForwardSuccessV1,
  PhysicalExportRequestV1,
  ServiceCapabilitiesV1,
  ServiceJobV1,
  TargetDesignCapabilityV1,
  TargetDesignRequestV1,
} from "@/api/types";
import { useAuth } from "@/app/AuthContext";
import { EquilibriumPlot, type PlotGrid } from "@/components/EquilibriumPlot";
import { TruthBanner, type TruthBannerProps } from "@/components/TruthBanner";
import { saveBlob, verifyArtifactDownload } from "@/data/artifacts";
import {
  addCoil,
  currentGroupIds,
  draftFromPreset,
  forwardFromJob,
  makeForwardRequest,
  matchingPointCountMinimum,
  physicalExportDefaults,
  physicalExportWithMode,
  removeCoil,
  validatePhysicalExport,
  validateTargetDesign,
  type TargetDesignDraft,
} from "@/domain/targetDesign";
import { useI18n } from "@/i18n";
import { PhysicalExportPanel } from "./PhysicalExportPanel";
import { clientPollingBudgetMs } from "./polling";
import { isJobActive } from "./state";

function format(value: number | undefined, digits = 6): string {
  return value === undefined || !Number.isFinite(value) ? "—" : value.toExponential(digits);
}

function technicalValue(value: unknown): string {
  if (typeof value === "number") return format(value);
  if (typeof value === "boolean") return String(value);
  if (typeof value === "string") return value;
  if (value === null || value === undefined) return "—";
  if (Array.isArray(value)) return value.map((item) => technicalValue(item)).join(" · ");
  return JSON.stringify(value);
}

function TechnicalMetrics({ value }: { value: Record<string, unknown> }) {
  return <dl className="metric-list technical-metrics">{Object.entries(value).map(([name, item]) => <div key={name}><dt>{name}</dt><dd>{technicalValue(item)}</dd></div>)}</dl>;
}

function errorDetail(error: unknown): { code: string; message: string } {
  if (error instanceof ApiError) return { code: error.code, message: error.message };
  if (error instanceof Error) return { code: "forward_request_failed", message: error.message };
  return { code: "forward_request_failed", message: "The target-design request failed." };
}

const VALIDATION_MESSAGE_IDS: Record<string, string> = {
  "Reference major radius is outside the published range.": "validation.r0",
  "Reference-field mode requires a positive reference field and no target plasma current.": "validation.modeA",
  "Target-current mode requires a signed negative target current and no reference-field input.": "validation.modeB",
  "RCENTR/R0 is outside the published range.": "validation.rcentr",
  "BCENTR/Bref is outside the published range.": "validation.bcentr",
  "Reference pressure is outside the published range.": "validation.pressure",
  "Pressure reference surface is invalid.": "validation.pressureSurface",
  "Negative-pressure policy is invalid.": "validation.pressurePolicy",
  "GEQDSK normalized grid bounds or counts are invalid.": "validation.grid",
  "Limiter points must be empty when limiter mode is none.": "validation.limiterNone",
  "User limiter points are outside the published range or count.": "validation.limiterUser",
  "Preset identity differs from the published capability.": "validation.presetIdentity",
  "Matching-point count is outside the published range.": "validation.matchingCount",
  "Matching eta is not one of the validated options.": "validation.matchingEta",
  "Source parameters are outside the published range.": "validation.source",
  "Magnetic-axis coordinates are outside the published range.": "validation.axis",
  "Midplane constraints must bracket the axis by at least 0.005 R₀.": "validation.midplane",
  "X-point coordinates are outside the published topology or range.": "validation.xPoint",
  "PF filament topology or coordinates are outside the published capability.": "validation.filament",
  "A PF filament enters the protected plasma envelope.": "validation.envelope",
  "PF filament coordinates must remain distinct.": "validation.distinct",
  "A symmetric family requires magnetic-axis Ẑ = 0.": "validation.symmetricAxis",
  "A symmetric family requires mirrored X points.": "validation.symmetricX",
  "A symmetric family requires mirrored PF filament pairs.": "validation.symmetricFilaments",
};

function localizedValidation(error: string, t: ReturnType<typeof useI18n>["t"]): string {
  const id = VALIDATION_MESSAGE_IDS[error];
  return id === undefined ? error : t(id);
}

export function InputGeometryPreview({
  draft,
  envelope,
}: {
  draft: TargetDesignDraft;
  envelope: TargetDesignCapabilityV1["protected_plasma_envelope"];
}) {
  const { t } = useI18n();
  const width = 680;
  const height = 520;
  const margin = 54;
  const rMin = 0.5;
  const rMax = 1.65;
  const zMin = -0.95;
  const zMax = 0.95;
  const p = (r: number, z: number): [number, number] => [
    margin + ((r - rMin) / (rMax - rMin)) * (width - 2 * margin),
    margin + ((zMax - z) / (zMax - zMin)) * (height - 2 * margin),
  ];
  const [innerX, midY] = p(draft.inner_midplane_R_hat, 0);
  const [outerX] = p(draft.outer_midplane_R_hat, 0);
  const [axisX, axisY] = p(draft.magnetic_axis.R_hat, draft.magnetic_axis.Z_hat);
  const [envelopeLeft, envelopeTop] = p(envelope.R_min_hat, envelope.Z_max_hat);
  const [envelopeRight, envelopeBottom] = p(envelope.R_max_hat, envelope.Z_min_hat);
  const labelPlacement = (id: string, r: number, z: number) => {
    const number = Number(id.match(/\d+/)?.[0] ?? 0);
    const anchor = r > 1.18 ? "end" as const : "start" as const;
    return { x: anchor === "end" ? -10 : 10, y: z >= 0 ? -11 - (number % 2) * 9 : 15 + (number % 2) * 9, anchor };
  };
  return (
    <figure className="geometry-preview">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-labelledby="draft-title draft-description">
        <title id="draft-title">{t("target.preview.title")}</title>
        <desc id="draft-description">{t("target.preview.description")}</desc>
        <rect className="plot-bg" x={margin} y={margin} width={width - 2 * margin} height={height - 2 * margin} />
        <line className="grid-line" x1={margin} x2={width - margin} y1={midY} y2={midY} />
        <rect className="protected-envelope" data-r-min-hat={envelope.R_min_hat} data-r-max-hat={envelope.R_max_hat} data-z-min-hat={envelope.Z_min_hat} data-z-max-hat={envelope.Z_max_hat} x={envelopeLeft} y={envelopeTop} width={envelopeRight - envelopeLeft} height={envelopeBottom - envelopeTop} />
        <path className="target-span" d={`M${innerX},${midY}H${outerX}`} />
        <circle className="target-midpoint" cx={innerX} cy={midY} r="5" />
        <circle className="target-midpoint" cx={outerX} cy={midY} r="5" />
        <g className="axis-mark" transform={`translate(${axisX},${axisY})`}><path d="M-8 0H8M0-8V8" /><text x="14" y="4">{t("target.preview.axis")}</text></g>
        <g className="x-marks">{draft.x_points.map((item, index) => {
          const [x, y] = p(item.R_hat, item.Z_hat);
          return <g key={index} transform={`translate(${x},${y})`}><path d="M-7-7L7 7M7-7L-7 7" /><text x="-11" y={index === 0 ? -9 : 14} textAnchor="end">{t("target.preview.xPoint", { index: index + 1 })}</text></g>;
        })}</g>
        <g className="pf-filaments">{draft.filaments.map((item) => {
          const [x, y] = p(item.R_hat, item.Z_hat);
          const placement = labelPlacement(item.id, item.R_hat, item.Z_hat);
          return <g key={item.id} className="unsigned" transform={`translate(${x},${y})`}><circle r="7" /><text x={placement.x} y={placement.y} textAnchor={placement.anchor}>{item.id}</text></g>;
        })}</g>
        <text className="axis-label" x={width / 2} y={height - 10} textAnchor="middle">R / R₀</text>
        <text className="axis-label" transform={`translate(16 ${height / 2}) rotate(-90)`} textAnchor="middle">Z / R₀</text>
      </svg>
      <figcaption><strong>{t("target.preview.inputOnly")}</strong><span>{t("target.preview.noInference")}</span></figcaption>
    </figure>
  );
}

function NumberField({
  label,
  value,
  range,
  disabled,
  onChange,
}: {
  label: string;
  value: number;
  range: readonly [number, number];
  disabled: boolean;
  onChange: (value: number) => void;
}) {
  return <label className="design-number"><span>{label}</span><input type="number" inputMode="decimal" min={range[0]} max={range[1]} step="0.001" value={value} disabled={disabled} onChange={(event) => { const next = event.currentTarget.valueAsNumber; if (Number.isFinite(next)) onChange(next); }} /><small>{range[0]} … {range[1]}</small></label>;
}

export function targetTruthFor(
  capabilities: ServiceCapabilitiesV1 | null,
  capabilityError: string | null,
  validationErrors: string[],
  job: ServiceJobV1 | null,
  currentResult: ForwardSuccessV1 | null,
  hasStaleResult: boolean,
  runError: { code: string; message: string } | null,
  experimentalGeqdskRequested = false,
  translate?: ReturnType<typeof useI18n>["t"],
): TruthBannerProps {
  const m = (id: string, fallback: string, values?: Record<string, string | number>) => translate?.(id, values) ?? fallback;
  if (capabilityError) return { tone: "danger", eyebrow: m("target.truth.capabilityRejected", "Capability rejected"), title: m("target.truth.unavailable", "Target design is unavailable"), detail: capabilityError, badge: m("target.truth.noRequest", "No request") };
  if (capabilities === null) return { tone: "neutral", eyebrow: m("target.truth.initializing", "Initializing instrument"), title: m("target.truth.loadingPresets", "Loading trusted design presets"), detail: m("app.loading.detail", "No calculation has run."), badge: m("target.truth.loading", "Loading") };
  if (validationErrors.length) return { tone: "danger", eyebrow: m("target.truth.inputRejected", "Input rejected"), title: m("target.truth.invalid", "Target constraints are invalid"), detail: validationErrors[0] as string, badge: m("target.truth.noRequest", "No request") };
  if (job?.state === "queued") return { tone: "info", eyebrow: m("target.truth.queued", "Forward job queued"), title: m("target.truth.waitWorker", "Waiting for the single Python Kernel worker"), detail: experimentalGeqdskRequested ? m("target.truth.queuedGfile", "Inputs and the explicit SI scale request are locked. The experimental GEQDSK adds q-profile and serialization work.") : m("target.truth.queuedNoGfile", "Inputs are locked to the admitted request. No GEQDSK was requested."), badge: m("target.truth.queuedBadge", "Queued"), progress: job.progress };
  if (job?.state === "running") return { tone: "info", eyebrow: m("target.truth.running", "Forward equilibrium running"), title: experimentalGeqdskRequested ? m("target.truth.solvingGfile", "Solving the target and experimental GEQDSK") : m("target.truth.solving", "Solving coefficients, surfaces and PF matching"), detail: m("target.truth.attempt", `Kernel child attempt ${job.attempt_count}. No browser-side scientific fallback exists.`, { attempt: job.attempt_count }), badge: m("target.truth.runningBadge", "Running"), progress: job.progress };
  if (job?.state === "cancel_requested") return { tone: "warning", eyebrow: m("target.truth.cancelRequested", "Cancellation requested"), title: m("target.truth.stopping", "Stopping the Kernel child"), detail: m("target.truth.noInference", "No result is inferred until a terminal job state is published."), badge: m("target.truth.cancelling", "Cancelling"), progress: job.progress };
  if (runError) return { tone: "danger", eyebrow: m("target.truth.failed", "Forward computation failed"), title: m("target.truth.noPublished", "No new equilibrium was published"), detail: `${runError.code}: ${runError.message}`, badge: hasStaleResult ? m("target.truth.stale", "Prior result stale") : m("target.truth.noResult", "No result") };
  if (currentResult !== null) {
    if (currentResult.status === "success_with_warnings" || currentResult.warnings.length > 0) {
      return { tone: "warning", eyebrow: m("target.truth.validWarning", "Forward equilibrium validated with warnings"), title: m("target.truth.review", "Review the Kernel diagnostics"), detail: currentResult.warnings[0] ?? m("target.truth.warningNoText", "The Kernel returned a warning status without descriptive text."), badge: m("target.truth.reviewBadge", "Review warnings"), progress: 100 };
    }
    return { tone: "success", eyebrow: m("target.truth.valid", "Forward equilibrium validated"), title: m("target.truth.solved", "Target shape solved by the Python Kernel"), detail: m("target.truth.solvedDetail", "Coefficient, LCFS, matching-surface and PF-response diagnostics passed the Kernel gates. This forward-only result is not GEQDSK-qualified."), badge: m("target.truth.equilibrium", "Equilibrium"), progress: 100 };
  }
  if (hasStaleResult) return { tone: "warning", eyebrow: m("target.truth.inputsChanged", "Inputs changed"), title: m("target.truth.staleTitle", "Prior forward result is stale"), detail: m("target.truth.staleDetail", "Submit the edited target to compute a new equilibrium. The old field is not displayed as current."), badge: m("target.truth.exportBlocked", "Export blocked") };
  return { tone: "neutral", eyebrow: m("target.truth.ready", "Target design ready"), title: m("target.truth.define", "Define a constrained shape and PF geometry"), detail: m("target.truth.readyDetail", "The server reconstructs immutable numerical settings from the selected tracked preset."), badge: m("target.truth.noResult", "No result") };
}

export function TargetDesignPage() {
  const auth = useAuth();
  const navigate = useNavigate();
  const { path, t } = useI18n();
  const [capabilities, setCapabilities] = useState<ServiceCapabilitiesV1 | null>(null);
  const [capabilityError, setCapabilityError] = useState<string | null>(null);
  const [selected, setSelected] = useState("symmetric_baseline");
  const [draft, setDraft] = useState<TargetDesignDraft | null>(null);
  const [revision, setRevision] = useState(0);
  const [jobRevision, setJobRevision] = useState<number | null>(null);
  const [resultRevision, setResultRevision] = useState<number | null>(null);
  const [request, setRequest] = useState<TargetDesignRequestV1 | null>(null);
  const [job, setJob] = useState<ServiceJobV1 | null>(null);
  const [result, setResult] = useState<ForwardSuccessV1 | null>(null);
  const [runError, setRunError] = useState<{ code: string; message: string } | null>(null);
  const [artifactError, setArtifactError] = useState<{ code: string; message: string } | null>(null);
  const [experimentalGeqdsk, setExperimentalGeqdsk] = useState(false);
  const [physicalExport, setPhysicalExport] = useState<PhysicalExportRequestV1 | null>(null);
  const [plotView, setPlotView] = useState<"detail" | "machine">("machine");
  const [fluxComponent, setFluxComponent] = useState<"total" | "plasma" | "coils">("total");
  const pollStart = useRef<number | null>(null);

  useEffect(() => {
    let active = true;
    void auth.client.capabilities().then((value) => {
      if (!active) return;
      setCapabilities(value);
      const initial = value.target_design.presets[0];
      if (initial === undefined) throw new Error("No target-design preset was published.");
      setSelected(initial.preset_id);
      setDraft(draftFromPreset(initial));
      setExperimentalGeqdsk(value.target_design.experimental_geqdsk.requested_by_default);
      setPhysicalExport(physicalExportDefaults(value.target_design));
    }).catch((error: unknown) => {
      if (!active) return;
      if (error instanceof ApiError && error.status === 401) {
        auth.expireSession();
        navigate(`${path("/login")}?next=${encodeURIComponent(path("/explorer"))}`, { replace: true });
        return;
      }
      setCapabilityError(error instanceof Error ? error.message : "Capability request failed.");
    });
    return () => { active = false; };
  }, [auth.client, auth.expireSession, navigate, path]);

  const preset = capabilities?.target_design.presets.find((item) => item.preset_id === selected) ?? null;
  const validation = useMemo(() => {
    if (draft === null || preset === null || capabilities === null) return { valid: false, errors: [] as string[] };
    return validateTargetDesign(draft, preset, capabilities.target_design);
  }, [capabilities, draft, preset]);
  const physicalValidation = useMemo(() => {
    if (!experimentalGeqdsk || physicalExport === null || capabilities === null) return { valid: !experimentalGeqdsk, errors: [] as string[] };
    return validatePhysicalExport(physicalExport, capabilities.target_design);
  }, [capabilities, experimentalGeqdsk, physicalExport]);
  const requestErrors = [...validation.errors, ...physicalValidation.errors];
  const localizedRequestErrors = requestErrors.map((error) => localizedValidation(error, t));
  const localizedPhysicalErrors = physicalValidation.errors.map((error) => localizedValidation(error, t));
  const currentResult = result !== null && resultRevision === revision ? result : null;
  const locked = isJobActive(job);
  const presetLabel = (presetId: string, fallback: string) => {
    const translated = t(`target.preset.${presetId}`);
    return translated === `target.preset.${presetId}` ? fallback : translated;
  };

  const edit = (update: (value: TargetDesignDraft) => void) => {
    if (locked) return;
    setDraft((previous) => {
      if (previous === null) return previous;
      const next = structuredClone(previous);
      update(next);
      return next;
    });
    setRevision((value) => value + 1);
    setRunError(null);
  };

  const changePreset = (presetId: string) => {
    if (locked || capabilities === null) return;
    const next = capabilities.target_design.presets.find((item) => item.preset_id === presetId);
    if (next === undefined) return;
    setSelected(next.preset_id);
    setDraft(draftFromPreset(next));
    setRevision((value) => value + 1);
    setJob(null);
    setRequest(null);
    setRunError(null);
  };

  useEffect(() => {
    if (!isJobActive(job) || request === null || preset === null || jobRevision === null || capabilities === null) return;
    if (pollStart.current === null) pollStart.current = performance.now();
    const budget = clientPollingBudgetMs(capabilities.service.limits.deadline_seconds);
    let active = true;
    let timer = 0;
    const poll = async () => {
      if (pollStart.current !== null && performance.now() - pollStart.current > budget) {
        setRunError({ code: "client_polling_deadline", message: "Polling exceeded the service deadline and transport grace." });
        return;
      }
      try {
        const latest = await auth.client.job(job.id);
        if (!active) return;
        setJob(latest);
        if (latest.state === "succeeded") {
          setResult(forwardFromJob(latest, request, preset));
          setResultRevision(jobRevision);
          pollStart.current = null;
          return;
        }
        if (["cancelled", "failed", "timed_out", "interrupted"].includes(latest.state)) {
          setRunError(latest.error ?? { code: latest.state, message: `The forward job was ${latest.state}.` });
          pollStart.current = null;
          return;
        }
        timer = window.setTimeout(() => void poll(), document.visibilityState === "hidden" ? 5000 : 1200);
      } catch (error) {
        if (!active) return;
        if (error instanceof ApiError && error.status === 401) {
          auth.expireSession();
          navigate(`${path("/login")}?next=${encodeURIComponent(path("/explorer"))}`, { replace: true });
          return;
        }
        setRunError(errorDetail(error));
      }
    };
    timer = window.setTimeout(() => void poll(), 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [auth.client, auth.expireSession, capabilities, job, jobRevision, navigate, path, preset, request]);

  const submit = async () => {
    if (draft === null || preset === null || capabilities === null || !validation.valid || !physicalValidation.valid || locked) return;
    const nextRequest = makeForwardRequest(
      requestId("forward"),
      draft,
      capabilities.target_design,
      experimentalGeqdsk ? physicalExport : null,
    );
    try {
      const nextJob = await auth.client.submitForward(nextRequest, idempotencyKey());
      setRequest(nextRequest);
      setJob(nextJob);
      setJobRevision(revision);
      setResultRevision(null);
      setRunError(null);
      setArtifactError(null);
      pollStart.current = null;
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        auth.expireSession();
        navigate(`${path("/login")}?next=${encodeURIComponent(path("/explorer"))}`, { replace: true });
        return;
      }
      setRunError(errorDetail(error));
    }
  };

  const cancel = async () => {
    if (!isJobActive(job)) return;
    try {
      setJob(await auth.client.cancel(job.id));
    } catch (error) {
      setRunError(errorDetail(error));
    }
  };

  const download = async (artifact: ArtifactDescriptorV1) => {
    if (job?.state !== "succeeded" || capabilities === null) return;
    try {
      setArtifactError(null);
      const response = await auth.client.artifact(job.id, artifact.relative_path, capabilities.service.limits.artifact_bytes);
      const verified = await verifyArtifactDownload(response, artifact);
      saveBlob(
        verified.bytes,
        artifact.media_type,
        artifact.relative_path.split("/").at(-1) ?? "openfusionlab-artifact",
      );
    } catch (error) {
      setArtifactError({ code: "artifact_integrity_failed", message: errorDetail(error).message });
    }
  };

  const truth = targetTruthFor(capabilities, capabilityError, localizedRequestErrors, job, currentResult, result !== null && currentResult === null, runError, request?.payload.export.experimental_geqdsk ?? experimentalGeqdsk, t);
  const ranges = capabilities?.target_design.editable_ranges;
  const editableFilaments = preset?.symmetry === "up_down_mirrored"
    ? draft?.filaments.filter((item) => item.id.endsWith("U")) ?? []
    : draft?.filaments ?? [];
  const groupIds = draft === null ? [] : currentGroupIds(draft);
  const matchingMinimum = draft === null || preset === null
    ? 0
    : matchingPointCountMinimum(draft, preset.symmetry);
  const setFilament = (id: string, coordinate: "R_hat" | "Z_hat", value: number) => edit((next) => {
    const item = next.filaments.find((filament) => filament.id === id);
    if (item === undefined) return;
    item[coordinate] = value;
    if (preset?.symmetry === "up_down_mirrored") {
      const lower = next.filaments.find((filament) => filament.id === `${id.slice(0, -1)}L`);
      if (lower !== undefined) lower[coordinate] = coordinate === "Z_hat" ? -value : value;
    }
  });
  const addTopologyCoil = () => {
    if (preset === null || ranges === undefined || groupIds.length >= ranges.current_group_count[1]) return;
    edit((next) => addCoil(next, preset.symmetry));
  };
  const removeTopologyCoil = (groupId: string) => {
    if (preset === null || ranges === undefined || groupIds.length <= ranges.current_group_count[0]) return;
    edit((next) => removeCoil(next, preset.symmetry, groupId));
  };
  const setExperimentalExport = (checked: boolean) => {
    if (locked) return;
    setExperimentalGeqdsk(checked);
    setRevision((value) => value + 1);
    setRunError(null);
    setArtifactError(null);
  };
  const editPhysicalExport = (update: (value: PhysicalExportRequestV1) => void) => {
    if (locked) return;
    setPhysicalExport((previous) => {
      if (previous === null) return previous;
      const next = structuredClone(previous);
      update(next);
      return next;
    });
    setRevision((value) => value + 1);
    setRunError(null);
    setArtifactError(null);
  };
  const coilCurrentArtifact = currentResult?.artifacts.find(
    (artifact) => artifact.relative_path === "forward/coil_currents.csv",
  );
  const experimentalGfileArtifact = currentResult?.artifacts.find(
    (artifact) => artifact.relative_path === "experimental_geqdsk/gfile",
  );
  const primaryArtifacts = [coilCurrentArtifact, experimentalGfileArtifact].filter(
    (artifact): artifact is ArtifactDescriptorV1 => artifact !== undefined,
  );
  const fluxStatistics = useMemo(() => {
    if (currentResult === null) return [];
    return ([
      ["plasma", currentResult.data.grid.psi_plasma_hat],
      ["coils", currentResult.data.grid.psi_coils_hat],
      ["total", currentResult.data.grid.psi_total_hat],
    ] as const).map(([component, grid]) => {
      const values = grid.flat();
      let minimum = Number.POSITIVE_INFINITY;
      let maximum = Number.NEGATIVE_INFINITY;
      let squared = 0;
      for (const value of values) {
        minimum = Math.min(minimum, value);
        maximum = Math.max(maximum, value);
        squared += value * value;
      }
      return {
        component,
        minimum,
        maximum,
        rms: Math.sqrt(squared / values.length),
      };
    });
  }, [currentResult]);

  return (
    <>
      <section className="mode-context section-shell"><div><p className="eyebrow">{t("target.eyebrow")}</p><h2>{t("target.title")}</h2></div><div className="case-selector"><label htmlFor="target-preset">{t("target.preset")}</label><select id="target-preset" value={selected} disabled={locked || capabilities === null} onChange={(event) => changePreset(event.target.value)}>{capabilities?.target_design.presets.map((item) => <option value={item.preset_id} key={item.preset_id}>{presetLabel(item.preset_id, item.label)}</option>)}</select><p>{t("target.presetHelp")}</p></div></section>
      <TruthBanner {...truth} action={locked ? <button className="button button-secondary" type="button" onClick={() => void cancel()}>{t("target.cancel")}</button> : <button className="button button-primary" type="button" disabled={!validation.valid || !physicalValidation.valid || draft === null} onClick={() => void submit()}>{t("target.solve")}</button>} />
      <div className="target-layout section-shell">
        <section className="design-controls" aria-labelledby="target-inputs-heading">
          <div className="panel-heading"><div><p className="eyebrow">{t("target.explicit")}</p><h2 id="target-inputs-heading">{t("target.inputs")}</h2></div><button className="icon-button" type="button" aria-label={t("target.reset")} disabled={locked || preset === null} onClick={() => { if (preset) { setDraft(draftFromPreset(preset)); setRevision((value) => value + 1); setRunError(null); } }}>↺</button></div>
          {draft && preset && ranges ? <>
            <fieldset className="design-group"><legend>{t("target.sourceMidplane")}</legend><div className="design-grid"><NumberField label="â" value={draft.source.a_hat} range={ranges.source_hat} disabled={locked} onChange={(value) => edit((next) => { next.source.a_hat = value; })} /><NumberField label="b̂" value={draft.source.b_hat} range={ranges.source_hat} disabled={locked} onChange={(value) => edit((next) => { next.source.b_hat = value; })} /><NumberField label={t("target.innerR")} value={draft.inner_midplane_R_hat} range={ranges.midplane_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.inner_midplane_R_hat = value; })} /><NumberField label={t("target.outerR")} value={draft.outer_midplane_R_hat} range={ranges.midplane_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.outer_midplane_R_hat = value; })} /></div></fieldset>
            <fieldset className="design-group"><legend>{t("target.magneticAxis")}</legend><div className="design-grid"><NumberField label={t("target.axisR")} value={draft.magnetic_axis.R_hat} range={ranges.magnetic_axis_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.magnetic_axis.R_hat = value; })} /><NumberField label={t("target.axisZ")} value={draft.magnetic_axis.Z_hat} range={ranges.magnetic_axis_Z_hat} disabled={locked || preset.symmetry === "up_down_mirrored"} onChange={(value) => edit((next) => { next.magnetic_axis.Z_hat = value; })} /></div>{preset.symmetry === "up_down_mirrored" ? <p className="field-detail">{t("target.axisFrozen")}</p> : null}</fieldset>
            <fieldset className="design-group"><legend>{t("target.xPoints")}</legend><div className="coordinate-stack">{(preset.symmetry === "up_down_mirrored" ? draft.x_points.slice(0, 1) : draft.x_points).map((point, index) => <div className="coordinate-row" key={index}><strong>{preset.symmetry === "up_down_mirrored" ? t("target.mirroredX") : `X${index + 1}`}</strong><NumberField label="R̂" value={point.R_hat} range={ranges.x_point_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.x_points[index]!.R_hat = value; if (preset.symmetry === "up_down_mirrored") next.x_points[1]!.R_hat = value; })} /><NumberField label="Ẑ" value={point.Z_hat} range={ranges.x_point_Z_hat} disabled={locked} onChange={(value) => edit((next) => { next.x_points[index]!.Z_hat = value; if (preset.symmetry === "up_down_mirrored") next.x_points[1]!.Z_hat = -value; })} /></div>)}</div></fieldset>
            <fieldset className="design-group"><legend>{t("target.filaments")}</legend><div className="topology-heading"><p className="field-detail">{preset.symmetry === "up_down_mirrored" ? t("target.filamentsMirrored") : t("target.filamentsIndependent")}</p><span className="badge">{t("target.coils.groupCount", { count: groupIds.length })}</span></div><div className="coordinate-stack">{editableFilaments.map((filament) => <div className="coordinate-row coil-coordinate-row" key={filament.id}><strong>{filament.id}</strong><NumberField label="R̂" value={filament.R_hat} range={ranges.coil_R_hat} disabled={locked} onChange={(value) => setFilament(filament.id, "R_hat", value)} /><NumberField label="Ẑ" value={filament.Z_hat} range={ranges.coil_Z_hat} disabled={locked} onChange={(value) => setFilament(filament.id, "Z_hat", value)} /><button className="coil-remove" type="button" disabled={locked || groupIds.length <= ranges.current_group_count[0]} aria-label={t("target.coils.remove", { id: filament.group_id })} onClick={() => removeTopologyCoil(filament.group_id)}>−</button></div>)}</div><button className="button button-secondary coil-add" type="button" disabled={locked || groupIds.length >= ranges.current_group_count[1]} onClick={addTopologyCoil}>+ {preset.symmetry === "up_down_mirrored" ? t("target.coils.addPair") : t("target.coils.addFilament")}</button><small className="field-detail">{t("target.coils.bounds", { minimum: ranges.current_group_count[0], maximum: ranges.current_group_count[1] })}</small></fieldset>
            <fieldset className="design-group matching-controls"><legend>{t("target.matching.title")}</legend>
              <div className="design-grid">
                <label className="design-number" htmlFor="matching-point-count"><span>{t("target.matching.count")}</span><input id="matching-point-count" type="number" inputMode="numeric" min={matchingMinimum} max={ranges.matching_point_count_max} step="1" value={draft.matching_point_count} disabled={locked} onChange={(event) => { const value = event.currentTarget.valueAsNumber; if (Number.isInteger(value)) edit((next) => { next.matching_point_count = value; }); }} /><small>{matchingMinimum} … {ranges.matching_point_count_max}</small></label>
                <label className="design-number" htmlFor="matching-eta"><span>η</span><select id="matching-eta" value={draft.matching_eta} disabled={locked} onChange={(event) => { const value = Number(event.currentTarget.value); edit((next) => { next.matching_eta = value; }); }}>{ranges.matching_eta_options.map((eta) => <option value={eta} key={eta}>{eta.toExponential(0)}</option>)}</select><small>{t("target.matching.etaHelp")}</small></label>
              </div>
              <div className="preset-buttons" aria-label={t("target.matching.recommended")}>{[14, 28, 50, 100, 140, 200].filter((count) => count >= matchingMinimum).map((count) => <button type="button" key={count} disabled={locked} aria-pressed={draft.matching_point_count === count} onClick={() => edit((next) => { next.matching_point_count = count; })}>{count}</button>)}</div>
              <p className="field-detail">{t("target.matching.explanation")}</p>
            </fieldset>
            <fieldset className="design-group export-options"><legend>{t("target.export.title")}</legend><label className="export-choice"><input type="checkbox" checked={experimentalGeqdsk} disabled={locked} aria-describedby="target-geqdsk-detail" onChange={(event) => setExperimentalExport(event.currentTarget.checked)} /><span><strong>{t("target.export.generate")}</strong><small>{t("target.export.runtime", { minimum: capabilities.target_design.experimental_geqdsk.estimated_additional_runtime_s[0], maximum: capabilities.target_design.experimental_geqdsk.estimated_additional_runtime_s[1] })}</small></span></label><p className="field-detail" id="target-geqdsk-detail">{t("target.export.experimental")}</p>{experimentalGeqdsk && physicalExport ? <PhysicalExportPanel capability={capabilities.target_design} value={physicalExport} disabled={locked} errors={localizedPhysicalErrors} onMode={(mode) => { setPhysicalExport(physicalExportWithMode(physicalExport, capabilities.target_design, mode)); setRevision((value) => value + 1); setRunError(null); }} onChange={editPhysicalExport} /> : null}</fieldset>
            {validation.errors.length ? <div className="design-errors" role="alert"><strong>{t("target.requestBlocked")}</strong><ul>{validation.errors.map((error) => <li key={error}>{localizedValidation(error, t)}</li>)}</ul></div> : null}
          </> : <p className="rail-note">{t("target.waitCapability")}</p>}
        </section>
        <section className="target-visual" aria-labelledby="target-plot-heading">
          <div className="panel-heading plot-heading"><div><p className="eyebrow">R–Z</p><h2 id="target-plot-heading">{currentResult ? t("target.computed") : t("target.geometry")}</h2></div>{currentResult ? <div className="view-switch"><button type="button" aria-pressed={plotView === "detail"} onClick={() => setPlotView("detail")}>{t("target.plasmaDetail")}</button><button type="button" aria-pressed={plotView === "machine"} onClick={() => setPlotView("machine")}>{t("target.machineView")}</button></div> : <span className="badge">{t("target.inputsOnly")}</span>}</div>
          {currentResult ? <div className="view-switch flux-switch" role="group" aria-label={t("target.flux.component")}><button type="button" aria-pressed={fluxComponent === "total"} onClick={() => setFluxComponent("total")}>{t("target.flux.total")}</button><button type="button" aria-pressed={fluxComponent === "plasma"} onClick={() => setFluxComponent("plasma")}>{t("target.flux.plasma")}</button><button type="button" aria-pressed={fluxComponent === "coils"} onClick={() => setFluxComponent("coils")}>{t("target.flux.coils")}</button></div> : null}
          {currentResult && draft && preset ? <EquilibriumPlot grid={{ ...currentResult.data.grid, psi_hat: fluxComponent === "plasma" ? currentResult.data.grid.psi_plasma_hat : fluxComponent === "coils" ? currentResult.data.grid.psi_coils_hat : currentResult.data.grid.psi_total_hat } satisfies PlotGrid} boundary={currentResult.data.geometry.lcfs_points_hat} matchingSurface={currentResult.data.geometry.matching_surface_points_hat} matchingPoints={currentResult.data.geometry.matching_points_hat} criticalPoints={currentResult.data.critical_points} filaments={draft.filaments} currents={currentResult.data.pf_currents_hat} view={plotView} label={t("target.plot.forwardComponent", { caseId: currentResult.data.case_id, component: t(`target.flux.${fluxComponent}`) })} /> : draft && preset && capabilities ? <InputGeometryPreview draft={draft} envelope={capabilities.target_design.protected_plasma_envelope} /> : <div className="plot-empty" role="status"><span>ψ</span><p>{t("target.waitPresets")}</p></div>}
        </section>
        <aside className="target-results" aria-labelledby="target-results-heading">
          <div className="panel-heading"><div><p className="eyebrow">{t("target.kernelEvidence")}</p><h2 id="target-results-heading">{t("target.results")}</h2></div><span className="badge">{t("target.forwardOnly")}</span></div>
          {currentResult ? <>
            <div className="metric-feature"><span>{t("target.qualification")}</span><strong>{currentResult.truth.qualification_status}</strong><small>{currentResult.elapsed_time_s.toFixed(3)} s Kernel</small></div>
            {currentResult.warnings.length ? <div className="state-diagnostic" role="status"><p className="eyebrow">{t("target.kernelWarnings")}</p><ul>{currentResult.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul></div> : null}
            <dl className="metric-list"><div><dt>{t("current.metric.axisR")}</dt><dd>{format(currentResult.data.critical_points.magnetic_axis.R_hat)}</dd></div><div><dt>{t("current.metric.axisZ")}</dt><dd>{format(currentResult.data.critical_points.magnetic_axis.Z_hat)}</dd></div>{currentResult.data.critical_points.x_points.flatMap((point, index) => [<div key={`result-x-${index}-r`}><dt>X{index + 1} R̂</dt><dd>{format(point.R_hat)}</dd></div>, <div key={`result-x-${index}-z`}><dt>X{index + 1} Ẑ</dt><dd>{format(point.Z_hat)}</dd></div>])}<div><dt>{t("target.results.condition")}</dt><dd>{format(currentResult.data.diagnostics.condition_number)}</dd></div><div><dt>{t("target.results.rank")}</dt><dd>{currentResult.data.diagnostics.matrix_rank}</dd></div><div><dt>{t("target.results.relativeResidual")}</dt><dd>{format(currentResult.data.diagnostics.relative_residual)}</dd></div><div><dt>{t("target.results.maxMatching")}</dt><dd>{format(currentResult.data.diagnostics.maximum_matching_error_hat)}</dd></div><div><dt>{t("target.results.lcfsFluxError")}</dt><dd>{format(currentResult.data.diagnostics.lcfs_flux_error_hat)}</dd></div></dl>
            <p className="field-detail">{t("target.conditionHelp")}</p>
            <details open><summary>{t("target.results.matching")}</summary><dl className="metric-list">
              <div><dt>{t("target.results.method")}</dt><dd>{currentResult.data.numerics.pf_method}</dd></div>
              <div><dt>M × N</dt><dd>{currentResult.data.numerics.response_matrix_shape.join(" × ")}</dd></div>
              <div><dt>{t("target.results.unknowns")}</dt><dd>{currentResult.data.numerics.coil_unknown_count}</dd></div>
              <div><dt>{t("target.results.pointMode")}</dt><dd>{currentResult.data.numerics.matching_point_mode}</dd></div>
              <div><dt>{t("target.matching.count")}</dt><dd>{currentResult.data.numerics.matching_point_count}</dd></div>
              <div><dt>η</dt><dd>{format(currentResult.data.numerics.matching_eta)}</dd></div>
              <div><dt>{t("target.results.rankTolerance")}</dt><dd>{format(currentResult.data.numerics.rank_tolerance)}</dd></div>
              <div><dt>{t("target.results.fitNorm")}</dt><dd>{format(currentResult.data.numerics.fit_residual_norm)}</dd></div>
              <div><dt>{t("target.results.fitRelative")}</dt><dd>{format(currentResult.data.numerics.fit_relative_residual)}</dd></div>
              <div><dt>{t("target.results.fitMax")}</dt><dd>{format(currentResult.data.numerics.fit_maximum_error_hat)}</dd></div>
              <div><dt>{t("target.results.fitRms")}</dt><dd>{format(currentResult.data.numerics.fit_rms_error_hat)}</dd></div>
              <div><dt>{t("target.results.holdoutMax")}</dt><dd>{format(currentResult.data.numerics.holdout_maximum_error_hat)}</dd></div>
              <div><dt>{t("target.results.holdoutRms")}</dt><dd>{format(currentResult.data.numerics.holdout_rms_error_hat)}</dd></div>
              <div><dt>{t("target.results.holdoutRelative")}</dt><dd>{format(currentResult.data.numerics.holdout_relative_error)}</dd></div>
              <div><dt>{t("target.results.currentNorm")}</dt><dd>{format(currentResult.data.numerics.current_vector_norm_hat)}</dd></div>
            </dl><div className="singular-values"><strong>{t("target.results.singularValues")}</strong><code>{currentResult.data.numerics.singular_values.map((value) => format(value, 4)).join(" · ")}</code></div><p className="field-detail">{t("target.results.conditionWarning")}</p></details>
            <details><summary>{t("target.results.coefficientDiagnostics")}</summary><dl className="metric-list"><div><dt>{t("target.results.rank")}</dt><dd>{currentResult.data.numerics.coefficient_matrix_rank}</dd></div><div><dt>{t("target.results.condition")}</dt><dd>{format(currentResult.data.numerics.coefficient_condition_number)}</dd></div><div><dt>{t("target.results.maxResidual")}</dt><dd>{format(currentResult.data.numerics.coefficient_maximum_residual_hat)}</dd></div><div><dt>{t("target.results.independentDifference")}</dt><dd>{format(currentResult.data.numerics.coefficient_independent_maximum_difference_hat)}</dd></div></dl><div className="singular-values"><strong>{t("target.results.singularValues")}</strong><code>{currentResult.data.numerics.coefficient_singular_values.map((value) => format(value, 4)).join(" · ")}</code></div></details>
            <details><summary>{t("target.results.geometryNumerics")}</summary><dl className="metric-list"><div><dt>{t("target.results.psiAxis")}</dt><dd>{format(currentResult.data.geometry.psi_axis_hat)}</dd></div><div><dt>{t("target.results.psiBoundary")}</dt><dd>{format(currentResult.data.geometry.psi_boundary_hat)}</dd></div><div><dt>{t("target.results.psiMatch")}</dt><dd>{format(currentResult.data.geometry.psi_match_hat)}</dd></div><div><dt>{t("target.results.limitingX")}</dt><dd>X{currentResult.data.critical_points.limiting_x_point_index + 1}</dd></div><div><dt>{t("target.results.axisOrder")}</dt><dd>{currentResult.data.grid.axis_order.join(" × ")}</dd></div><div><dt>Ip hat</dt><dd>{format(currentResult.data.summary.plasma_current_hat)}</dd></div><div><dt>{t("target.results.plasmaArea")}</dt><dd>{format(currentResult.data.summary.plasma_area_hat2)}</dd></div><div><dt>{t("target.results.sourcePoints")}</dt><dd>{currentResult.data.summary.plasma_source_point_count}</dd></div><div><dt>{t("target.results.lcfsArea")}</dt><dd>{format(currentResult.data.summary.lcfs_area_hat2)}</dd></div><div><dt>{t("target.results.lcfsPerimeter")}</dt><dd>{format(currentResult.data.summary.lcfs_perimeter_hat)}</dd></div><div><dt>{t("target.results.matchArea")}</dt><dd>{format(currentResult.data.summary.matching_area_hat2)}</dd></div><div><dt>{t("target.results.matchPerimeter")}</dt><dd>{format(currentResult.data.summary.matching_perimeter_hat)}</dd></div><div><dt>{t("target.results.analyticMax")}</dt><dd>{format(currentResult.data.summary.maximum_interior_analytic_error_hat)}</dd></div><div><dt>{t("target.results.analyticRms")}</dt><dd>{format(currentResult.data.summary.rms_interior_analytic_error_hat)}</dd></div><div><dt>{t("target.results.decompositionError")}</dt><dd>{format(currentResult.data.diagnostics.maximum_decomposition_error_hat)}</dd></div><div><dt>{t("target.results.integrationGrid")}</dt><dd>{currentResult.data.numerics.integration_grid_shape.join(" × ")}</dd></div><div><dt>{t("target.results.contourGrid")}</dt><dd>{currentResult.data.numerics.contour_grid_shape.join(" × ")}</dd></div><div><dt>{t("target.results.outputGrid")}</dt><dd>{currentResult.data.numerics.output_grid_shape.join(" × ")}</dd></div><div><dt>Green ε²</dt><dd>{format(currentResult.data.numerics.green_epsilon_hat2)}</dd></div><div><dt>{t("target.results.curvePoints")}</dt><dd>{currentResult.data.numerics.canonical_curve_points}</dd></div><div><dt>{t("target.results.rays")}</dt><dd>{currentResult.data.numerics.ray_count}</dd></div></dl><div className="flux-statistics">{fluxStatistics.map((item) => <section key={item.component}><strong>{t(`target.flux.${item.component}`)}</strong><span>min {format(item.minimum, 3)}</span><span>max {format(item.maximum, 3)}</span><span>RMS {format(item.rms, 3)}</span></section>)}</div><div className="timing-list">{Object.entries(currentResult.data.summary.stage_elapsed_time_s).map(([stage, seconds]) => <span key={stage}><b>{stage}</b>{seconds.toFixed(3)} s</span>)}</div></details>
            <details><summary>{t("target.results.frozenConfiguration")}</summary><pre className="json-preview" data-testid="frozen-numerical-configuration">{JSON.stringify(currentResult.data.numerics.frozen_configuration, null, 2)}</pre></details>
            <details><summary>{t("target.coefficients")}</summary><ol className="numeric-list">{currentResult.data.coefficients_hat.map((value, index) => <li key={index}><span>c{index + 1}</span><code>{format(value, 9)}</code></li>)}</ol></details>
            <details open><summary>{t("target.pfCurrents")}</summary><dl className="metric-list">{groupIds.map((group) => { const value = currentResult.data.pf_currents_hat[group]; return <div key={group}><dt>{group}</dt><dd className={value !== undefined && value < 0 ? "negative-value" : "positive-value"}>{format(value, 9)} Î</dd></div>; })}</dl></details>
            {currentResult.data.physical_export ? <details open className="resolved-export">
              <summary>{t("target.results.resolvedExport")}</summary>
              <dl className="metric-list">
                <div><dt>{t("target.export.scaleMode")}</dt><dd>{currentResult.data.physical_export.request?.scale_mode}</dd></div>
                <div><dt>R₀</dt><dd>{format(currentResult.data.physical_export.unit_conversion.reference_major_radius_m)} m</dd></div>
                <div><dt>Bref</dt><dd>{format(currentResult.data.physical_export.unit_conversion.reference_magnetic_field_t)} T</dd></div>
                <div><dt>{t("target.results.targetIp")}</dt><dd>{format(currentResult.data.physical_export.request?.target_plasma_current_a ?? undefined)} A</dd></div>
                <div><dt>{t("target.results.calculatedIp")}</dt><dd>{format(currentResult.data.physical_export.request?.calculated_plasma_current_a)} A</dd></div>
                <div><dt>{t("target.results.currentTargetError")}</dt><dd>{format(currentResult.data.physical_export.request?.current_target_relative_error ?? undefined)}</dd></div>
                <div><dt>{t("target.results.currentScale")}</dt><dd>{format(currentResult.data.physical_export.unit_conversion.current_scale_a)} A</dd></div>
                <div><dt>{t("target.results.fluxScale")}</dt><dd>{format(currentResult.data.physical_export.unit_conversion.flux_scale_wb_per_rad)} Wb/rad</dd></div>
                <div><dt>{t("target.results.pressureScale")}</dt><dd>{format(currentResult.data.physical_export.unit_conversion.pressure_scale_pa)} Pa</dd></div>
                <div><dt>RCENTR</dt><dd>{format(currentResult.data.physical_export.geqdsk.RCENTR_m)} m</dd></div>
                <div><dt>BCENTR</dt><dd>{format(currentResult.data.physical_export.geqdsk.BCENTR_t)} T</dd></div>
                <div><dt>CURRENT</dt><dd>{format(currentResult.data.physical_export.geqdsk.CURRENT_a)} A</dd></div>
                <div><dt>{t("target.results.pressureReference")}</dt><dd>{format(currentResult.data.physical_export.resolved_physical_config.pressure.reference_pressure_pa)} Pa · {currentResult.data.physical_export.resolved_physical_config.pressure.reference_surface}</dd></div>
                <div><dt>{t("target.results.fReference")}</dt><dd>{format(currentResult.data.physical_export.resolved_physical_config.f_profile.reference_f_m_t)} m·T · branch {currentResult.data.physical_export.resolved_physical_config.f_profile.branch_sign > 0 ? "+" : "−"}</dd></div>
                <div><dt>SIMAG</dt><dd>{format(currentResult.data.physical_export.geqdsk.SIMAG_wb_per_rad)} Wb/rad</dd></div>
                <div><dt>SIBRY</dt><dd>{format(currentResult.data.physical_export.geqdsk.SIBRY_wb_per_rad)} Wb/rad</dd></div>
                <div><dt>NW × NH</dt><dd>{currentResult.data.physical_export.geqdsk.NW} × {currentResult.data.physical_export.geqdsk.NH}</dd></div>
                <div><dt>{t("target.results.limiter")}</dt><dd>{currentResult.data.physical_export.resolved_physical_config.limiter.mode} · {currentResult.data.physical_export.resolved_physical_config.limiter.points_m.length} {t("target.results.points")}</dd></div>
                <div><dt>QPSI</dt><dd>{currentResult.data.physical_export.geqdsk.q_validation_status}</dd></div>
                <div><dt>{t("target.results.buildStatus")}</dt><dd>{currentResult.data.physical_export.geqdsk.build_status}</dd></div>
                <div><dt>{t("target.results.externalCompatibility")}</dt><dd>{currentResult.data.physical_export.geqdsk.external_compatibility_status}</dd></div>
                <div><dt>{t("target.results.production")}</dt><dd>false</dd></div>
              </dl>
              <details><summary>{t("target.results.unitScales")}</summary><TechnicalMetrics value={{ ...currentResult.data.physical_export.unit_conversion }} /></details>
              <details><summary>{t("target.results.pfAmperes")}</summary><dl className="metric-list">{Object.entries(currentResult.data.physical_export.pf_currents_a).map(([group, value]) => <div key={group}><dt>{group}</dt><dd>{format(value)} A</dd></div>)}</dl></details>
              <details><summary>{t("target.results.geqdskValidation")}</summary><TechnicalMetrics value={currentResult.data.physical_export.diagnostics} /></details>
              <details><summary>{t("target.results.currentValidation")}</summary><TechnicalMetrics value={currentResult.data.physical_export.current_diagnostics} /></details>
              <details><summary>{t("target.results.profileConsistency")}</summary><TechnicalMetrics value={currentResult.data.physical_export.profile_consistency} /></details>
              <details><summary>{t("target.results.qDiagnostics")}</summary><TechnicalMetrics value={currentResult.data.physical_export.q_diagnostics} /></details>
              <details><summary>{t("target.results.resolvedConfig")}</summary><pre className="json-preview">{JSON.stringify(currentResult.data.physical_export.resolved_physical_config, null, 2)}</pre></details>
              <p className="hash-line">config SHA-256 <code>{currentResult.data.physical_export.physical_config_sha256}</code></p>
              <p className="hash-line">request SHA-256 <code>{currentResult.data.physical_export.request?.physical_export_request_sha256 ?? "—"}</code></p>
            </details> : null}
            {primaryArtifacts.length ? <div className="target-primary-downloads" aria-label={t("target.keyDownloads")}>{primaryArtifacts.map((artifact) => <button className="artifact-button ready" type="button" key={`primary-${artifact.relative_path}`} onClick={() => void download(artifact)}><span><strong>{artifact.relative_path === "forward/coil_currents.csv" ? t("target.downloadCurrents") : t("target.downloadGfile")}</strong><small>{artifact.relative_path}</small></span><span>↓</span></button>)}</div> : null}
            <details><summary>{t("target.allArtifacts", { count: currentResult.artifacts.length })}</summary><div className="target-downloads">{currentResult.artifacts.map((artifact) => <button className="artifact-button ready" type="button" key={artifact.relative_path} onClick={() => void download(artifact)}><span><strong>{artifact.relative_path}</strong><small>{artifact.media_type}</small></span><span>↓</span></button>)}</div></details>
            {artifactError ? <div className="state-diagnostic" data-tone="danger" role="alert"><p className="eyebrow">{t("target.artifactBlocked")}</p><h3>{artifactError.code}</h3><p>{artifactError.message}</p></div> : null}
            <div className="export-note"><strong>{experimentalGfileArtifact ? t("target.export.ready") : t("target.export.notRequested")}</strong><span>{experimentalGfileArtifact ? t("target.export.readyDetail") : t("target.export.notRequestedDetail")}</span></div>
          </> : <p className="rail-note">{t("target.noResult")}</p>}
          {runError ? <div className="state-diagnostic" data-tone="danger"><p className="eyebrow">{t("target.attemptedRun")}</p><h3>{runError.code}</h3><p>{runError.message}</p></div> : null}
          {result && !currentResult ? <div className="state-diagnostic"><p className="eyebrow">{t("target.retainedResult")}</p><h3>{result.request_id}</h3><p>{t("target.retainedDetail")}</p></div> : null}
        </aside>
      </div>
    </>
  );
}
