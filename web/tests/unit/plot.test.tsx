import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EquilibriumPlot, gridValueZR, validatePlotGrid, type PlotGrid } from "@/components/EquilibriumPlot";
import { previewResponse } from "../fixtures";

function grid(): PlotGrid {
  const response = previewResponse();
  return { ...response.data.grid, psi_hat: response.data.grid.psi_preview_hat };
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
    const { container } = render(<EquilibriumPlot grid={grid()} boundary={response.data.boundary.points_hat} criticalPoints={response.data.critical_points} label="test" />);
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
});
