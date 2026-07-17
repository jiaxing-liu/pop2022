import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ApiError, idempotencyKey, requestId } from "@/api/client";
import type {
  ArtifactDescriptorV1,
  ForwardSuccessV1,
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
  draftFromPreset,
  forwardFromJob,
  makeForwardRequest,
  validateTargetDesign,
  type TargetDesignDraft,
} from "@/domain/targetDesign";
import { clientPollingBudgetMs } from "./polling";
import { isJobActive } from "./state";

function format(value: number | undefined, digits = 6): string {
  return value === undefined || !Number.isFinite(value) ? "—" : value.toExponential(digits);
}

function errorDetail(error: unknown): { code: string; message: string } {
  if (error instanceof ApiError) return { code: error.code, message: error.message };
  if (error instanceof Error) return { code: "forward_request_failed", message: error.message };
  return { code: "forward_request_failed", message: "The target-design request failed." };
}

export function InputGeometryPreview({
  draft,
  envelope,
}: {
  draft: TargetDesignDraft;
  envelope: TargetDesignCapabilityV1["protected_plasma_envelope"];
}) {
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
        <title id="draft-title">Target geometry inputs</title>
        <desc id="draft-description">Input constraints and PF filament positions only. This is not a computed equilibrium.</desc>
        <rect className="plot-bg" x={margin} y={margin} width={width - 2 * margin} height={height - 2 * margin} />
        <line className="grid-line" x1={margin} x2={width - margin} y1={midY} y2={midY} />
        <rect className="protected-envelope" data-r-min-hat={envelope.R_min_hat} data-r-max-hat={envelope.R_max_hat} data-z-min-hat={envelope.Z_min_hat} data-z-max-hat={envelope.Z_max_hat} x={envelopeLeft} y={envelopeTop} width={envelopeRight - envelopeLeft} height={envelopeBottom - envelopeTop} />
        <path className="target-span" d={`M${innerX},${midY}H${outerX}`} />
        <circle className="target-midpoint" cx={innerX} cy={midY} r="5" />
        <circle className="target-midpoint" cx={outerX} cy={midY} r="5" />
        <g className="axis-mark" transform={`translate(${axisX},${axisY})`}><path d="M-8 0H8M0-8V8" /><text x="14" y="4">target axis</text></g>
        <g className="x-marks">{draft.x_points.map((item, index) => {
          const [x, y] = p(item.R_hat, item.Z_hat);
          return <g key={index} transform={`translate(${x},${y})`}><path d="M-7-7L7 7M7-7L-7 7" /><text x="-11" y={index === 0 ? -9 : 14} textAnchor="end">target X{index + 1}</text></g>;
        })}</g>
        <g className="pf-filaments">{draft.filaments.map((item) => {
          const [x, y] = p(item.R_hat, item.Z_hat);
          const placement = labelPlacement(item.id, item.R_hat, item.Z_hat);
          return <g key={item.id} className="unsigned" transform={`translate(${x},${y})`}><circle r="7" /><text x={placement.x} y={placement.y} textAnchor={placement.anchor}>{item.id}</text></g>;
        })}</g>
        <text className="axis-label" x={width / 2} y={height - 10} textAnchor="middle">R / R₀</text>
        <text className="axis-label" transform={`translate(16 ${height / 2}) rotate(-90)`} textAnchor="middle">Z / R₀</text>
      </svg>
      <figcaption><strong>Input geometry only</strong><span>No flux, LCFS or equilibrium is inferred before the Python Kernel succeeds.</span></figcaption>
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
): TruthBannerProps {
  if (capabilityError) return { tone: "danger", eyebrow: "Capability rejected", title: "Target design is unavailable", detail: capabilityError, badge: "No request" };
  if (capabilities === null) return { tone: "neutral", eyebrow: "Initializing instrument", title: "Loading trusted design presets", detail: "No calculation has run.", badge: "Loading" };
  if (validationErrors.length) return { tone: "danger", eyebrow: "Input rejected", title: "Target constraints are invalid", detail: validationErrors[0] as string, badge: "No request" };
  if (job?.state === "queued") return { tone: "info", eyebrow: "Forward job queued", title: "Waiting for the single Python Kernel worker", detail: experimentalGeqdskRequested ? "Inputs and the explicit demonstration SI scale are locked. The experimental GEQDSK adds q-profile and serialization work." : "Inputs are locked to the admitted request. No GEQDSK was requested.", badge: "Queued", progress: job.progress };
  if (job?.state === "running") return { tone: "info", eyebrow: "Forward equilibrium running", title: experimentalGeqdskRequested ? "Solving the target and experimental GEQDSK" : "Solving coefficients, surfaces and PF matching", detail: `Kernel child attempt ${job.attempt_count}. No browser-side scientific fallback exists.`, badge: "Running", progress: job.progress };
  if (job?.state === "cancel_requested") return { tone: "warning", eyebrow: "Cancellation requested", title: "Stopping the Kernel child", detail: "No result is inferred until a terminal job state is published.", badge: "Cancelling", progress: job.progress };
  if (runError) return { tone: "danger", eyebrow: "Forward computation failed", title: "No new equilibrium was published", detail: `${runError.code}: ${runError.message}`, badge: hasStaleResult ? "Prior result stale" : "No result" };
  if (currentResult !== null) {
    if (currentResult.status === "success_with_warnings" || currentResult.warnings.length > 0) {
      return { tone: "warning", eyebrow: "Forward equilibrium validated with warnings", title: "Review the Kernel diagnostics", detail: currentResult.warnings[0] ?? "The Kernel returned a warning status without descriptive text.", badge: "Review warnings", progress: 100 };
    }
    return { tone: "success", eyebrow: "Forward equilibrium validated", title: "Target shape solved by the Python Kernel", detail: "Coefficient, LCFS, matching-surface and PF-response diagnostics passed the Kernel gates. This forward-only result is not GEQDSK-qualified.", badge: "Equilibrium", progress: 100 };
  }
  if (hasStaleResult) return { tone: "warning", eyebrow: "Inputs changed", title: "Prior forward result is stale", detail: "Submit the edited target to compute a new equilibrium. The old field is not displayed as current.", badge: "Export blocked" };
  return { tone: "neutral", eyebrow: "Target design ready", title: "Define a constrained shape and PF geometry", detail: "The server reconstructs immutable numerical settings from the selected tracked preset.", badge: "No result" };
}

export function TargetDesignPage() {
  const auth = useAuth();
  const navigate = useNavigate();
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
  const [plotView, setPlotView] = useState<"detail" | "machine">("machine");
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
    }).catch((error: unknown) => {
      if (!active) return;
      if (error instanceof ApiError && error.status === 401) {
        auth.expireSession();
        navigate("/login?next=/explorer", { replace: true });
        return;
      }
      setCapabilityError(error instanceof Error ? error.message : "Capability request failed.");
    });
    return () => { active = false; };
  }, [auth.client, auth.expireSession, navigate]);

  const preset = capabilities?.target_design.presets.find((item) => item.preset_id === selected) ?? null;
  const validation = useMemo(() => {
    if (draft === null || preset === null || capabilities === null) return { valid: false, errors: [] as string[] };
    return validateTargetDesign(draft, preset, capabilities.target_design);
  }, [capabilities, draft, preset]);
  const currentResult = result !== null && resultRevision === revision ? result : null;
  const locked = isJobActive(job);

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
          navigate("/login?next=/explorer", { replace: true });
          return;
        }
        setRunError(errorDetail(error));
      }
    };
    timer = window.setTimeout(() => void poll(), 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [auth.client, auth.expireSession, capabilities, job, jobRevision, navigate, preset, request]);

  const submit = async () => {
    if (draft === null || preset === null || capabilities === null || !validation.valid || locked) return;
    const nextRequest = makeForwardRequest(
      requestId("forward"),
      draft,
      capabilities.target_design,
      experimentalGeqdsk,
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
        navigate("/login?next=/explorer", { replace: true });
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

  const truth = targetTruthFor(capabilities, capabilityError, validation.errors, job, currentResult, result !== null && currentResult === null, runError, request?.payload.export.experimental_geqdsk ?? experimentalGeqdsk);
  const ranges = capabilities?.target_design.editable_ranges;
  const editableFilaments = preset?.symmetry === "up_down_mirrored"
    ? draft?.filaments.filter((item) => item.id.endsWith("U")) ?? []
    : draft?.filaments ?? [];
  const setFilament = (id: string, coordinate: "R_hat" | "Z_hat", value: number) => edit((next) => {
    const item = next.filaments.find((filament) => filament.id === id);
    if (item === undefined) return;
    item[coordinate] = value;
    if (preset?.symmetry === "up_down_mirrored") {
      const lower = next.filaments.find((filament) => filament.id === `${id.slice(0, -1)}L`);
      if (lower !== undefined) lower[coordinate] = coordinate === "Z_hat" ? -value : value;
    }
  });
  const setExperimentalExport = (checked: boolean) => {
    if (locked) return;
    setExperimentalGeqdsk(checked);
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

  return (
    <>
      <section className="mode-context section-shell"><div><p className="eyebrow">Constrained forward design</p><h2>Target shape design</h2></div><div className="case-selector"><label htmlFor="target-preset">Trusted preset family</label><select id="target-preset" value={selected} disabled={locked || capabilities === null} onChange={(event) => changePreset(event.target.value)}>{capabilities?.target_design.presets.map((item) => <option value={item.preset_id} key={item.preset_id}>{item.label}</option>)}</select><p>Editable shape and PF geometry; immutable numerical controls remain server-owned.</p></div></section>
      <TruthBanner {...truth} action={locked ? <button className="button button-secondary" type="button" onClick={() => void cancel()}>Cancel forward job</button> : <button className="button button-primary" type="button" disabled={!validation.valid || draft === null} onClick={() => void submit()}>Solve target shape</button>} />
      <div className="target-layout section-shell">
        <section className="design-controls" aria-labelledby="target-inputs-heading">
          <div className="panel-heading"><div><p className="eyebrow">Explicit inputs</p><h2 id="target-inputs-heading">Target constraints</h2></div><button className="icon-button" type="button" aria-label="Reset target to selected preset" disabled={locked || preset === null} onClick={() => { if (preset) { setDraft(draftFromPreset(preset)); setRevision((value) => value + 1); setRunError(null); } }}>↺</button></div>
          {draft && preset && ranges ? <>
            <fieldset className="design-group"><legend>Source and midplane</legend><div className="design-grid"><NumberField label="â" value={draft.source.a_hat} range={ranges.source_hat} disabled={locked} onChange={(value) => edit((next) => { next.source.a_hat = value; })} /><NumberField label="b̂" value={draft.source.b_hat} range={ranges.source_hat} disabled={locked} onChange={(value) => edit((next) => { next.source.b_hat = value; })} /><NumberField label="Inner R̂" value={draft.inner_midplane_R_hat} range={ranges.midplane_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.inner_midplane_R_hat = value; })} /><NumberField label="Outer R̂" value={draft.outer_midplane_R_hat} range={ranges.midplane_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.outer_midplane_R_hat = value; })} /></div></fieldset>
            <fieldset className="design-group"><legend>Magnetic axis</legend><div className="design-grid"><NumberField label="Axis R̂" value={draft.magnetic_axis.R_hat} range={ranges.magnetic_axis_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.magnetic_axis.R_hat = value; })} /><NumberField label="Axis Ẑ" value={draft.magnetic_axis.Z_hat} range={ranges.magnetic_axis_Z_hat} disabled={locked || preset.symmetry === "up_down_mirrored"} onChange={(value) => edit((next) => { next.magnetic_axis.Z_hat = value; })} /></div>{preset.symmetry === "up_down_mirrored" ? <p className="field-detail">Ẑ is frozen to zero by the selected symmetric family.</p> : null}</fieldset>
            <fieldset className="design-group"><legend>X points</legend><div className="coordinate-stack">{(preset.symmetry === "up_down_mirrored" ? draft.x_points.slice(0, 1) : draft.x_points).map((point, index) => <div className="coordinate-row" key={index}><strong>{preset.symmetry === "up_down_mirrored" ? "Mirrored X pair" : `X${index + 1}`}</strong><NumberField label="R̂" value={point.R_hat} range={ranges.x_point_R_hat} disabled={locked} onChange={(value) => edit((next) => { next.x_points[index]!.R_hat = value; if (preset.symmetry === "up_down_mirrored") next.x_points[1]!.R_hat = value; })} /><NumberField label="Ẑ" value={point.Z_hat} range={ranges.x_point_Z_hat} disabled={locked} onChange={(value) => edit((next) => { next.x_points[index]!.Z_hat = value; if (preset.symmetry === "up_down_mirrored") next.x_points[1]!.Z_hat = -value; })} /></div>)}</div></fieldset>
            <fieldset className="design-group"><legend>PF filaments</legend><p className="field-detail">{preset.symmetry === "up_down_mirrored" ? "Edit each upper filament; its lower partner follows exactly." : "All upper and lower filaments are independent in this family."}</p><div className="coordinate-stack">{editableFilaments.map((filament) => <div className="coordinate-row" key={filament.id}><strong>{filament.id}</strong><NumberField label="R̂" value={filament.R_hat} range={ranges.coil_R_hat} disabled={locked} onChange={(value) => setFilament(filament.id, "R_hat", value)} /><NumberField label="Ẑ" value={filament.Z_hat} range={ranges.coil_Z_hat} disabled={locked} onChange={(value) => setFilament(filament.id, "Z_hat", value)} /></div>)}</div></fieldset>
            <fieldset className="design-group export-options"><legend>Result artifacts</legend><label className="export-choice"><input type="checkbox" checked={experimentalGeqdsk} disabled={locked} aria-describedby="target-geqdsk-detail" onChange={(event) => setExperimentalExport(event.currentTarget.checked)} /><span><strong>Generate experimental GEQDSK</strong><small>Optional; adds about {capabilities?.target_design.experimental_geqdsk.estimated_additional_runtime_s.join("–")} seconds.</small></span></label><p className="field-detail" id="target-geqdsk-detail">Uses the explicit demonstration scale R₀ = {capabilities?.target_design.experimental_geqdsk.physical_config.reference_major_radius_m} m and B₀ = {capabilities?.target_design.experimental_geqdsk.physical_config.reference_magnetic_field_t} T. The file is internally validated but not production-ready or free-boundary-qualified.</p></fieldset>
            {validation.errors.length ? <div className="design-errors" role="alert"><strong>Request blocked</strong><ul>{validation.errors.map((error) => <li key={error}>{error}</li>)}</ul></div> : null}
          </> : <p className="rail-note">Waiting for the target-design capability.</p>}
        </section>
        <section className="target-visual" aria-labelledby="target-plot-heading">
          <div className="panel-heading plot-heading"><div><p className="eyebrow">R–Z instrument</p><h2 id="target-plot-heading">{currentResult ? "Computed equilibrium" : "Target geometry"}</h2></div>{currentResult ? <div className="view-switch"><button type="button" aria-pressed={plotView === "detail"} onClick={() => setPlotView("detail")}>Plasma detail</button><button type="button" aria-pressed={plotView === "machine"} onClick={() => setPlotView("machine")}>Machine view</button></div> : <span className="badge">inputs only</span>}</div>
          {currentResult && draft && preset ? <EquilibriumPlot grid={{ ...currentResult.data.grid, psi_hat: currentResult.data.grid.psi_total_hat } satisfies PlotGrid} boundary={currentResult.data.geometry.lcfs_points_hat} matchingSurface={currentResult.data.geometry.matching_surface_points_hat} matchingPoints={currentResult.data.geometry.matching_points_hat} criticalPoints={currentResult.data.critical_points} filaments={draft.filaments.map((item, index) => ({ ...item, group_id: preset.filaments[index]?.group_id ?? "unknown" }))} currents={currentResult.data.pf_currents_hat} view={plotView} label={`Forward equilibrium · ${currentResult.data.case_id}`} /> : draft && preset && capabilities ? <InputGeometryPreview draft={draft} envelope={capabilities.target_design.protected_plasma_envelope} /> : <div className="plot-empty" role="status"><span>ψ</span><p>Waiting for trusted target presets.</p></div>}
        </section>
        <aside className="target-results" aria-labelledby="target-results-heading">
          <div className="panel-heading"><div><p className="eyebrow">Kernel evidence</p><h2 id="target-results-heading">Results</h2></div><span className="badge">forward only</span></div>
          {currentResult ? <>
            <div className="metric-feature"><span>Qualification</span><strong>{currentResult.truth.qualification_status}</strong><small>{currentResult.elapsed_time_s.toFixed(3)} s Kernel elapsed</small></div>
            {currentResult.warnings.length ? <div className="state-diagnostic" role="status"><p className="eyebrow">Kernel warnings</p><ul>{currentResult.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul></div> : null}
            <dl className="metric-list"><div><dt>Axis R̂</dt><dd>{format(currentResult.data.critical_points.magnetic_axis.R_hat)}</dd></div><div><dt>Axis Ẑ</dt><dd>{format(currentResult.data.critical_points.magnetic_axis.Z_hat)}</dd></div>{currentResult.data.critical_points.x_points.flatMap((point, index) => [<div key={`result-x-${index}-r`}><dt>X{index + 1} R̂</dt><dd>{format(point.R_hat)}</dd></div>, <div key={`result-x-${index}-z`}><dt>X{index + 1} Ẑ</dt><dd>{format(point.Z_hat)}</dd></div>])}<div><dt>Condition number</dt><dd>{format(currentResult.data.diagnostics.condition_number)}</dd></div><div><dt>Rank</dt><dd>{currentResult.data.diagnostics.matrix_rank}</dd></div><div><dt>Relative residual</dt><dd>{format(currentResult.data.diagnostics.relative_residual)}</dd></div><div><dt>LCFS flux error</dt><dd>{format(currentResult.data.diagnostics.lcfs_flux_error_hat)}</dd></div></dl>
            <p className="field-detail">The condition number measures PF-response sensitivity: larger values mean small flux or geometry changes can cause larger changes in solved coil currents. The Kernel applies separate warning and failure thresholds.</p>
            <details><summary>Solov’ev coefficients</summary><ol className="numeric-list">{currentResult.data.coefficients_hat.map((value, index) => <li key={index}><span>c{index + 1}</span><code>{format(value, 9)}</code></li>)}</ol></details>
            <details open><summary>PF group currents</summary><dl className="metric-list">{preset?.current_group_ids.map((group) => { const value = currentResult.data.pf_currents_hat[group]; return <div key={group}><dt>{group}</dt><dd className={value !== undefined && value < 0 ? "negative-value" : "positive-value"}>{format(value, 9)} Î</dd></div>; })}</dl></details>
            {primaryArtifacts.length ? <div className="target-primary-downloads" aria-label="Key result downloads">{primaryArtifacts.map((artifact) => <button className="artifact-button ready" type="button" key={`primary-${artifact.relative_path}`} onClick={() => void download(artifact)}><span><strong>{artifact.relative_path === "forward/coil_currents.csv" ? "Download coil currents" : "Download experimental GEQDSK"}</strong><small>{artifact.relative_path}</small></span><span>↓</span></button>)}</div> : null}
            <details><summary>All artifact downloads ({currentResult.artifacts.length})</summary><div className="target-downloads">{currentResult.artifacts.map((artifact) => <button className="artifact-button ready" type="button" key={artifact.relative_path} onClick={() => void download(artifact)}><span><strong>{artifact.relative_path}</strong><small>{artifact.media_type}</small></span><span>↓</span></button>)}</div></details>
            {artifactError ? <div className="state-diagnostic" data-tone="danger" role="alert"><p className="eyebrow">Artifact download blocked</p><h3>{artifactError.code}</h3><p>{artifactError.message}</p></div> : null}
            <div className="export-note"><strong>{experimentalGfileArtifact ? "Experimental GEQDSK ready" : "Experimental GEQDSK not requested"}</strong><span>{experimentalGfileArtifact ? "This fixed-boundary gfile uses the displayed demonstration SI scale and passed internal format/physics checks. Metadata remains production_ready=false; it is not the certificate-bound exact export." : "Enable the explicit artifact option before solving when a non-production target-design gfile is needed. The forward result itself is not GEQDSK-qualified."}</span></div>
          </> : <p className="rail-note">Coefficients, PF currents, critical points and residuals appear only after a schema-valid Kernel result.</p>}
          {runError ? <div className="state-diagnostic" data-tone="danger"><p className="eyebrow">Attempted run</p><h3>{runError.code}</h3><p>{runError.message}</p></div> : null}
          {result && !currentResult ? <div className="state-diagnostic"><p className="eyebrow">Retained result</p><h3>{result.request_id}</h3><p>This result belongs to an earlier input revision and is intentionally hidden from the current geometry.</p></div> : null}
        </aside>
      </div>
    </>
  );
}
