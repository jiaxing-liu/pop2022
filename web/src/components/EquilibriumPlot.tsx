import { contours } from "d3-contour";
import { useId, useMemo } from "react";

import type { CriticalPointsV1 } from "@/generated/kernel-contracts";
import { useI18n } from "@/i18n";

export interface PlotGrid {
  axis_order: ["Z", "R"];
  shape: [number, number];
  R_hat: number[];
  Z_hat: number[];
  psi_hat: number[][];
}

export interface PlotValidation {
  valid: boolean;
  error: string | null;
}

export function validatePlotGrid(grid: PlotGrid): PlotValidation {
  const [nz, nr] = grid.shape;
  if (grid.axis_order[0] !== "Z" || grid.axis_order[1] !== "R") {
    return { valid: false, error: "Grid axis order is not (Z,R)." };
  }
  if (!Number.isInteger(nz) || !Number.isInteger(nr) || nz < 2 || nr < 2) {
    return { valid: false, error: "Grid shape must contain at least two points per axis." };
  }
  if (grid.Z_hat.length !== nz || grid.R_hat.length !== nr || grid.psi_hat.length !== nz) {
    return { valid: false, error: "Grid shape does not match its coordinate arrays." };
  }
  if (
    grid.psi_hat.some((row) => row.length !== nr || row.some((value) => !Number.isFinite(value))) ||
    grid.R_hat.some((value) => !Number.isFinite(value)) ||
    grid.Z_hat.some((value) => !Number.isFinite(value))
  ) {
    return { valid: false, error: "Grid contains a non-finite or incorrectly sized row." };
  }
  if (
    grid.R_hat.some((value, index) => index > 0 && value <= (grid.R_hat[index - 1] ?? value)) ||
    grid.Z_hat.some((value, index) => index > 0 && value <= (grid.Z_hat[index - 1] ?? value))
  ) {
    return { valid: false, error: "Grid coordinates must increase strictly." };
  }
  return { valid: true, error: null };
}

export function gridValueZR(grid: PlotGrid, zIndex: number, rIndex: number): number {
  const validation = validatePlotGrid(grid);
  if (!validation.valid) throw new Error(validation.error ?? "Plot grid is invalid");
  const value = grid.psi_hat[zIndex]?.[rIndex];
  if (value === undefined) throw new Error("Grid index is outside (Z,R) shape");
  return value;
}

interface PhysicalTransform {
  x: number;
  y: number;
  width: number;
  height: number;
  rMin: number;
  rMax: number;
  zMin: number;
  zMax: number;
}

function fitTransform(
  grid: PlotGrid,
  filaments: PlotFilament[],
  view: "detail" | "machine",
): PhysicalTransform {
  let rMin = grid.R_hat[0] as number;
  let rMax = grid.R_hat.at(-1) as number;
  let zMin = grid.Z_hat[0] as number;
  let zMax = grid.Z_hat.at(-1) as number;
  if (view === "machine" && filaments.length > 0) {
    rMin = Math.min(rMin, ...filaments.map((item) => item.R_hat));
    rMax = Math.max(rMax, ...filaments.map((item) => item.R_hat));
    zMin = Math.min(zMin, ...filaments.map((item) => item.Z_hat));
    zMax = Math.max(zMax, ...filaments.map((item) => item.Z_hat));
    const margin = Math.max(rMax - rMin, zMax - zMin) * 0.06;
    rMin -= margin;
    rMax += margin;
    zMin -= margin;
    zMax += margin;
  }
  const available = 530;
  const ratio = (rMax - rMin) / (zMax - zMin);
  const width = ratio >= 1 ? available : available * ratio;
  const height = ratio >= 1 ? available / ratio : available;
  return { x: 72 + (available - width) / 2, y: 34 + (available - height) / 2, width, height, rMin, rMax, zMin, zMax };
}

function point(transform: PhysicalTransform, r: number, z: number): [number, number] {
  return [
    transform.x + ((r - transform.rMin) / (transform.rMax - transform.rMin)) * transform.width,
    transform.y + transform.height - ((z - transform.zMin) / (transform.zMax - transform.zMin)) * transform.height,
  ];
}

function linePath(points: number[][], transform: PhysicalTransform, close = false): string {
  const commands = points
    .filter((item) => item.length === 2 && Number.isFinite(item[0]) && Number.isFinite(item[1]))
    .map((item, index) => {
      const [x, y] = point(transform, item[0] as number, item[1] as number);
      return `${index === 0 ? "M" : "L"}${x.toFixed(3)},${y.toFixed(3)}`;
    });
  return commands.length > 1 ? `${commands.join(" ")}${close ? " Z" : ""}` : "";
}

function isolinePaths(grid: PlotGrid, transform: PhysicalTransform): string[] {
  const [nz, nr] = grid.shape;
  const flat = grid.psi_hat.flat();
  const minimum = Math.min(...flat);
  const maximum = Math.max(...flat);
  if (!Number.isFinite(minimum) || !Number.isFinite(maximum) || maximum <= minimum) return [];
  const thresholds = Array.from({ length: 11 }, (_, index) => minimum + ((index + 1) / 12) * (maximum - minimum));
  const generated = contours().size([nr, nz]).thresholds(thresholds)(flat);
  const dr = ((grid.R_hat.at(-1) as number) - (grid.R_hat[0] as number)) / (nr - 1);
  const dz = ((grid.Z_hat.at(-1) as number) - (grid.Z_hat[0] as number)) / (nz - 1);
  const paths: string[] = [];
  for (const contour of generated) {
    for (const polygon of contour.coordinates) {
      for (const ring of polygon) {
        const physical = ring.map((coordinate) => {
          const x = coordinate[0] as number;
          const y = coordinate[1] as number;
          return [
            (grid.R_hat[0] as number) + (x - 0.5) * dr,
            (grid.Z_hat[0] as number) + (y - 0.5) * dz,
          ];
        });
        const path = linePath(physical, transform, true);
        if (path) paths.push(path);
      }
    }
  }
  return paths;
}

function displayIsolines(grid: PlotGrid, transform: PhysicalTransform): string[] {
  try {
    return isolinePaths(grid, transform);
  } catch {
    // Contours are explicitly display-only. A renderer failure must never
    // suppress or reinterpret Kernel-returned geometry and truth.
    return [];
  }
}

function ticks(minimum: number, maximum: number): number[] {
  return Array.from({ length: 5 }, (_, index) => minimum + (index / 4) * (maximum - minimum));
}

function filamentLabel(item: PlotFilament): {
  x: number;
  y: number;
  anchor: "start" | "end";
} {
  const number = Number(item.id.match(/\d+/)?.[0] ?? 0);
  const anchor = item.R_hat > 1.18 ? "end" : "start";
  const upper = item.Z_hat >= 0;
  return {
    x: anchor === "end" ? -10 : 10,
    y: upper ? -11 - (number % 2) * 9 : 15 + (number % 2) * 9,
    anchor,
  };
}

export function EquilibriumPlot({
  grid,
  boundary,
  criticalPoints,
  label,
  matchingSurface = [],
  matchingPoints = [],
  filaments = [],
  currents = {},
  view = "detail",
}: {
  grid: PlotGrid;
  boundary: number[][];
  criticalPoints: CriticalPointsV1;
  label: string;
  matchingSurface?: number[][];
  matchingPoints?: number[][];
  filaments?: PlotFilament[];
  currents?: Record<string, number>;
  view?: "detail" | "machine";
}) {
  const { t } = useI18n();
  const clipId = useId().replaceAll(":", "");
  const validation = validatePlotGrid(grid);
  const drawing = useMemo(() => {
    if (!validation.valid) return null;
    const transform = fitTransform(grid, filaments, view);
    return {
      transform,
      isolines: displayIsolines(grid, transform),
      boundary: linePath(boundary, transform, true),
      matching: linePath(matchingSurface, transform, true),
      rTicks: ticks(transform.rMin, transform.rMax),
      zTicks: ticks(transform.zMin, transform.zMax),
    };
  }, [boundary, filaments, grid, matchingSurface, validation.valid, view]);

  if (!validation.valid || drawing === null) {
    return <div className="plot-error" role="alert"><strong>{t("plot.rejected")}</strong><p>{validation.error}</p><p>{t("plot.noGeometry")}</p></div>;
  }
  const { transform } = drawing;
  const axis = point(transform, criticalPoints.magnetic_axis.R_hat, criticalPoints.magnetic_axis.Z_hat);
  const summary = t("plot.summary", {
    label,
    rMin: transform.rMin.toFixed(3),
    rMax: transform.rMax.toFixed(3),
    zMin: transform.zMin.toFixed(3),
    zMax: transform.zMax.toFixed(3),
    axisR: criticalPoints.magnetic_axis.R_hat.toPrecision(6),
    axisZ: criticalPoints.magnetic_axis.Z_hat.toPrecision(6),
    xCount: criticalPoints.x_points.length,
    coilCount: filaments.length,
  });

  return (
    <figure className="equilibrium-frame">
      <svg className="equilibrium-plot" viewBox="0 0 680 620" role="img" aria-labelledby="equilibrium-title equilibrium-description">
        <title id="equilibrium-title">{label}</title>
        <desc id="equilibrium-description">{summary}</desc>
        <defs><clipPath id={clipId}><rect x={transform.x} y={transform.y} width={transform.width} height={transform.height} /></clipPath></defs>
        <rect className="plot-bg" x={transform.x} y={transform.y} width={transform.width} height={transform.height} />
        {drawing.rTicks.map((value) => {
          const [x] = point(transform, value, transform.zMin);
          return <g key={`r-${value}`}><line className="grid-line" x1={x} x2={x} y1={transform.y} y2={transform.y + transform.height} /><text className="tick-label" x={x} y={transform.y + transform.height + 22} textAnchor="middle">{value.toFixed(2)}</text></g>;
        })}
        {drawing.zTicks.map((value) => {
          const [, y] = point(transform, transform.rMin, value);
          return <g key={`z-${value}`}><line className="grid-line" x1={transform.x} x2={transform.x + transform.width} y1={y} y2={y} /><text className="tick-label" x={transform.x - 10} y={y + 4} textAnchor="end">{value.toFixed(2)}</text></g>;
        })}
        <g clipPath={`url(#${clipId})`}>
          {drawing.isolines.map((path, index) => <path className="display-isoline" d={path} key={index} />)}
          {drawing.matching ? <path className="returned-matching" d={drawing.matching} /> : null}
          {drawing.boundary ? <path className="returned-boundary" d={drawing.boundary} /> : null}
          {matchingPoints.map((item, index) => {
            const [x, y] = point(transform, item[0] as number, item[1] as number);
            return <circle className="matching-point" cx={x} cy={y} r="1.6" key={`match-${index}`} />;
          })}
        </g>
        <g className="pf-filaments">{filaments.map((item) => {
          const [x, y] = point(transform, item.R_hat, item.Z_hat);
          const current = currents[item.group_id];
          const negative = current !== undefined && current < 0;
          const placement = filamentLabel(item);
          return <g key={item.id} className={negative ? "negative" : "positive"} data-filament-id={item.id} data-r-hat={item.R_hat} data-z-hat={item.Z_hat} transform={`translate(${x},${y})`}><circle r="7" /><text x={placement.x} y={placement.y} textAnchor={placement.anchor}>{item.id}</text></g>;
        })}</g>
        <g className="axis-mark" data-r-hat={criticalPoints.magnetic_axis.R_hat} data-z-hat={criticalPoints.magnetic_axis.Z_hat} transform={`translate(${axis[0]},${axis[1]})`}><path d="M-8 0H8M0-8V8" /><text x="11" y="-9">{t("plot.axis")}</text></g>
        <g className="x-marks">{criticalPoints.x_points.map((item, index) => { const [x, y] = point(transform, item.R_hat, item.Z_hat); return <g key={item.id ?? index} data-r-hat={item.R_hat} data-z-hat={item.Z_hat} transform={`translate(${x},${y})`}><path d="M-7-7L7 7M7-7L-7 7" /><text x="11" y="4">X{index + 1}</text></g>; })}</g>
        <text className="axis-label" x={transform.x + transform.width / 2} y={608} textAnchor="middle">R / R₀</text>
        <text className="axis-label" transform={`translate(18 ${transform.y + transform.height / 2}) rotate(-90)`} textAnchor="middle">Z / R₀</text>
      </svg>
      <figcaption><span><i className="legend-line display" />{t("plot.isolines")}</span><span><i className="legend-line boundary" />{t("plot.lcfs")}</span>{drawing.matching ? <span><i className="legend-line matching" />{t("plot.matching")}</span> : null}{filaments.length ? <span><i className="legend-coil" />{t("plot.coils")}</span> : null}<span>{t("plot.axes")}</span></figcaption>
      <p className="plot-summary">{summary}</p>
    </figure>
  );
}

export interface PlotFilament {
  id: string;
  group_id: string;
  R_hat: number;
  Z_hat: number;
}
