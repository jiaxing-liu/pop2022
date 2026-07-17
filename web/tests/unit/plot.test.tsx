import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EquilibriumPlot, gridValueZR, validatePlotGrid, type PlotGrid } from "@/components/EquilibriumPlot";
import { draftFromPreset } from "@/domain/targetDesign";
import { InputGeometryPreview } from "@/explorer/TargetDesignPage";
import { LocaleBoundary } from "@/i18n";
import { previewResponse, targetDesign } from "../fixtures";

function grid(): PlotGrid {
  const response = previewResponse();
  return { ...response.data.grid, psi_hat: response.data.grid.psi_preview_hat };
}

function renderLocalized(element: React.ReactNode) {
  return render(<LocaleBoundary locale="en">{element}</LocaleBoundary>);
}

describe("R-Z display transport", () => {
  it("reads at least ten asymmetric points as (Z,R), never transposed", () => {
    const value = grid();
    const indices: Array<[number, number]> = [[0, 0], [0, 1], [0, 4], [1, 0], [1, 2], [1, 4], [2, 0], [2, 1], [2, 3], [2, 4]];
    for (const [z, r] of indices) {
      const expected = (value.R_hat[r] as number) + 10 * (value.Z_hat[z] as number);
      expect(gridValueZR(value, z, r)).toBeCloseTo(expected, 14);
    }
  });

  it("rejects a non-square transposition mutation", () => {
    const value = grid();
    value.psi_hat = value.R_hat.map((_, r) => value.Z_hat.map((_, z) => r + 10 * z));
    expect(validatePlotGrid(value).valid).toBe(false);
    expect(validatePlotGrid(value).error).toMatch(/shape|sized row/);
  });

  it("maps R horizontally and increasing Z upward with returned marks", () => {
    const response = previewResponse();
    const { container } = renderLocalized(<EquilibriumPlot grid={grid()} boundary={response.data.boundary.points_hat} criticalPoints={response.data.critical_points} label="test" />);
    const axis = container.querySelector(".axis-mark") as SVGGElement;
    const xs = [...container.querySelectorAll(".x-marks > g")] as SVGGElement[];
    expect(axis.dataset.rHat).toBe("1");
    expect(axis.dataset.zHat).toBe("-0.05");
    const transform = axis.getAttribute("transform") as string;
    const coordinates = transform.match(/translate\(([^,]+),([^\)]+)\)/);
    expect(Number(coordinates?.[1])).toBeCloseTo(337, 6);
    expect(Number(coordinates?.[2])).toBeCloseTo(299, 6);
    const upperY = Number(xs[0]?.getAttribute("transform")?.match(/,([^\)]+)\)/)?.[1]);
    const lowerY = Number(xs[1]?.getAttribute("transform")?.match(/,([^\)]+)\)/)?.[1]);
    expect(upperY).toBeLessThan(lowerY);
  });

  it("renders all PF filaments in machine view with numeric polarity", () => {
    const response = previewResponse();
    const filaments = [
      { id: "PF1U", group_id: "PF1_pair", R_hat: 0.6, Z_hat: 0.8 },
      { id: "PF1L", group_id: "PF1_pair", R_hat: 0.6, Z_hat: -0.8 },
      { id: "PF2U", group_id: "PF2_pair", R_hat: 1.5, Z_hat: 0.7 },
    ];
    const { container } = renderLocalized(<EquilibriumPlot grid={grid()} boundary={response.data.boundary.points_hat} criticalPoints={response.data.critical_points} label="machine" filaments={filaments} currents={{ PF1_pair: -1, PF2_pair: 2 }} view="machine" />);
    expect(container.querySelectorAll(".pf-filaments > g")).toHaveLength(3);
    expect(container.querySelectorAll(".pf-filaments > .negative")).toHaveLength(2);
    expect(container.textContent).toContain("PF2U");
    expect(container.textContent).toContain("3 PF filaments");
  });

  it("draws the protected envelope from the published capability", () => {
    const preset = targetDesign.presets[0]!;
    const envelope = {
      R_min_hat: 0.72,
      R_max_hat: 1.26,
      Z_min_hat: -0.24,
      Z_max_hat: 0.21,
    };
    const { container } = renderLocalized(
      <InputGeometryPreview draft={draftFromPreset(preset)} envelope={envelope} />,
    );
    const element = container.querySelector(".protected-envelope") as SVGRectElement;
    expect(element.dataset).toMatchObject({
      rMinHat: "0.72",
      rMaxHat: "1.26",
      zMinHat: "-0.24",
      zMaxHat: "0.21",
    });
    expect(Number(element.getAttribute("width"))).toBeGreaterThan(0);
    expect(Number(element.getAttribute("height"))).toBeGreaterThan(0);
  });
});
