import type { PhysicalExportRequestV1, TargetDesignCapabilityV1 } from "@/api/types";
import { useI18n } from "@/i18n";

function NumericInput({
  id,
  label,
  value,
  range,
  step = "any",
  unit,
  disabled,
  onChange,
}: {
  id: string;
  label: string;
  value: number;
  range: readonly [number, number];
  step?: string;
  unit: string;
  disabled: boolean;
  onChange(value: number): void;
}) {
  return <label className="design-number" htmlFor={id}>
    <span>{label}</span>
    <span className="physical-value"><input id={id} type="number" inputMode="decimal" min={range[0]} max={range[1]} step={step} value={value} disabled={disabled} onChange={(event) => { const next = event.currentTarget.valueAsNumber; if (Number.isFinite(next)) onChange(next); }} /><b>{unit}</b></span>
    <small>{range[0]} … {range[1]}</small>
  </label>;
}

export function PhysicalExportPanel({
  capability,
  value,
  disabled,
  errors,
  onMode,
  onChange,
}: {
  capability: TargetDesignCapabilityV1;
  value: PhysicalExportRequestV1;
  disabled: boolean;
  errors: string[];
  onMode(mode: PhysicalExportRequestV1["scale_mode"]): void;
  onChange(update: (draft: PhysicalExportRequestV1) => void): void;
}) {
  const { t } = useI18n();
  const ranges = capability.experimental_geqdsk.editable_ranges;
  const set = (update: (draft: PhysicalExportRequestV1) => void) => onChange(update);
  return <div className="physical-export-panel">
    <div className="scale-mode" role="radiogroup" aria-label={t("target.export.scaleMode")}>
      <label data-selected={value.scale_mode === "reference_field"}><input type="radio" name="scale-mode" value="reference_field" checked={value.scale_mode === "reference_field"} disabled={disabled} onChange={() => onMode("reference_field")} /><span><strong>{t("target.export.modeA")}</strong><small>{t("target.export.modeA.copy")}</small></span></label>
      <label data-selected={value.scale_mode === "target_plasma_current"}><input type="radio" name="scale-mode" value="target_plasma_current" checked={value.scale_mode === "target_plasma_current"} disabled={disabled} onChange={() => onMode("target_plasma_current")} /><span><strong>{t("target.export.modeB")}</strong><small>{t("target.export.modeB.copy")}</small></span></label>
    </div>
    <div className="design-grid physical-primary-grid">
      <NumericInput id="export-r0" label={t("target.export.r0")} value={value.reference_major_radius_m} range={ranges.reference_major_radius_m} unit="m" disabled={disabled} onChange={(next) => set((draft) => { draft.reference_major_radius_m = next; })} />
      {value.scale_mode === "reference_field" ? <NumericInput id="export-bref" label={t("target.export.bref")} value={value.reference_magnetic_field_t ?? 0} range={ranges.reference_magnetic_field_t} unit="T" disabled={disabled} onChange={(next) => set((draft) => { draft.reference_magnetic_field_t = next; })} /> : <NumericInput id="export-ip" label={t("target.export.ipTarget")} value={value.target_plasma_current_a ?? capability.experimental_geqdsk.target_current_default_a} range={ranges.target_plasma_current_a} unit="A" disabled={disabled} onChange={(next) => set((draft) => { draft.target_plasma_current_a = next; })} />}
      <NumericInput id="export-rcentr" label={t("target.export.rcentr")} value={value.rcentr_over_r0} range={ranges.rcentr_over_r0} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.rcentr_over_r0 = next; })} />
      <NumericInput id="export-bcentr" label={t("target.export.bcentr")} value={value.bcentr_over_bref} range={ranges.bcentr_over_bref} unit="Bref" disabled={disabled} onChange={(next) => set((draft) => { draft.bcentr_over_bref = next; })} />
    </div>
    <p className="field-detail">{value.scale_mode === "target_plasma_current" ? t("target.export.modeB.rule") : t("target.export.modeA.rule")}</p>

    <details className="advanced-controls"><summary>{t("target.export.profilesGrid")}</summary>
      <fieldset className="design-group"><legend>{t("target.export.pressure")}</legend><div className="design-grid">
        <label className="design-number"><span>{t("target.export.pressureSurface")}</span><select value={value.pressure.reference_surface} disabled={disabled} onChange={(event) => { const surface = event.currentTarget.value as "axis" | "boundary"; set((draft) => { draft.pressure.reference_surface = surface; }); }}><option value="boundary">{t("target.export.boundary")}</option><option value="axis">{t("target.export.axis")}</option></select></label>
        <NumericInput id="export-pressure" label={t("target.export.pressureValue")} value={value.pressure.reference_pressure_pa} range={ranges.reference_pressure_pa} unit="Pa" disabled={disabled} onChange={(next) => set((draft) => { draft.pressure.reference_pressure_pa = next; })} />
        <label className="design-number"><span>{t("target.export.negativePolicy")}</span><select value={value.pressure.negative_policy} disabled={disabled} onChange={(event) => { const policy = event.currentTarget.value as "error" | "warn_experimental"; set((draft) => { draft.pressure.negative_policy = policy; }); }}><option value="error">{t("target.export.negativeError")}</option><option value="warn_experimental">{t("target.export.negativeWarn")}</option></select></label>
      </div></fieldset>
      <fieldset className="design-group"><legend>{t("target.export.grid")}</legend><div className="design-grid">
        <NumericInput id="export-rmin" label="R̂ min" value={value.grid_hat.R_min_hat} range={ranges.R_hat} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.grid_hat.R_min_hat = next; })} />
        <NumericInput id="export-rmax" label="R̂ max" value={value.grid_hat.R_max_hat} range={ranges.R_hat} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.grid_hat.R_max_hat = next; })} />
        <NumericInput id="export-zmin" label="Ẑ min" value={value.grid_hat.Z_min_hat} range={ranges.Z_hat} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.grid_hat.Z_min_hat = next; })} />
        <NumericInput id="export-zmax" label="Ẑ max" value={value.grid_hat.Z_max_hat} range={ranges.Z_hat} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.grid_hat.Z_max_hat = next; })} />
        <NumericInput id="export-nr" label="NW / NR" value={value.grid_hat.NR} range={ranges.grid_count} step="1" unit="" disabled={disabled} onChange={(next) => set((draft) => { draft.grid_hat.NR = Math.round(next); })} />
        <NumericInput id="export-nz" label="NH / NZ" value={value.grid_hat.NZ} range={ranges.grid_count} step="1" unit="" disabled={disabled} onChange={(next) => set((draft) => { draft.grid_hat.NZ = Math.round(next); })} />
      </div><p className="field-detail">{t("target.export.gridRule")}</p></fieldset>
      <fieldset className="design-group"><legend>{t("target.export.limiter")}</legend>
        <label className="export-choice"><input type="checkbox" checked={value.limiter_hat.mode === "user"} disabled={disabled} onChange={(event) => { const checked = event.currentTarget.checked; set((draft) => { draft.limiter_hat = checked ? { mode: "user", points_hat: [] } : { mode: "none", points_hat: [] }; }); }} /><span><strong>{t("target.export.userLimiter")}</strong><small>{t("target.export.noFakeLimiter")}</small></span></label>
        {value.limiter_hat.mode === "user" ? <div className="limiter-editor"><div className="coordinate-stack">{value.limiter_hat.points_hat.map((point, index) => <div className="coordinate-row" key={index}><strong>L{index + 1}</strong><NumericInput id={`limiter-${index}-r`} label="R̂" value={point.R_hat} range={ranges.R_hat} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.limiter_hat.points_hat[index]!.R_hat = next; })} /><NumericInput id={`limiter-${index}-z`} label="Ẑ" value={point.Z_hat} range={ranges.Z_hat} unit="R₀" disabled={disabled} onChange={(next) => set((draft) => { draft.limiter_hat.points_hat[index]!.Z_hat = next; })} /><button type="button" className="icon-button" disabled={disabled} aria-label={t("target.export.removeLimiter", { index: index + 1 })} onClick={() => set((draft) => { draft.limiter_hat.points_hat.splice(index, 1); })}>×</button></div>)}</div><button type="button" className="button button-secondary" disabled={disabled || value.limiter_hat.points_hat.length >= ranges.limiter_point_count[1]} onClick={() => set((draft) => { draft.limiter_hat.points_hat.push({ R_hat: draft.grid_hat.R_min_hat, Z_hat: draft.grid_hat.Z_min_hat }); })}>{t("target.export.addLimiter")}</button></div> : null}
      </fieldset>
    </details>

    <details className="frozen-conventions"><summary>{t("target.export.frozen")}</summary><dl className="metric-list"><div><dt>COCOS</dt><dd>3</dd></div><div><dt>ψ</dt><dd>Φp / 2π (Wb/rad)</dd></div><div><dt>Ip sign</dt><dd>−</dd></div><div><dt>Bφ / F branch</dt><dd>+</dd></div><div><dt>F reference</dt><dd>{t("target.export.fPolicy")}</dd></div><div><dt>PSIRZ</dt><dd>{t("target.export.rFastest")}</dd></div><div><dt>Q endpoint</dt><dd>hold_last_valid</dd></div></dl></details>
    {errors.length ? <div className="design-errors" role="alert"><strong>{t("target.export.invalid")}</strong><ul>{errors.map((error) => <li key={error}>{error}</li>)}</ul></div> : null}
  </div>;
}
