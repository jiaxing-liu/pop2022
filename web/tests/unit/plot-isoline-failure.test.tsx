import { render } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

vi.mock("d3-contour", () => ({
  contours: () => {
    throw new Error("injected display contour failure");
  },
}));

import { EquilibriumPlot, type PlotGrid } from "@/components/EquilibriumPlot";
import { LocaleBoundary } from "@/i18n";
import { previewResponse } from "../fixtures";

describe("display-only contour isolation", () => {
  it("retains authoritative Kernel geometry when display contours fail", () => {
    const response = previewResponse();
    const grid = {
      ...response.data.grid,
      psi_hat: response.data.grid.psi_preview_hat,
    } satisfies PlotGrid;

    const { container } = render(
      <LocaleBoundary locale="en">
        <EquilibriumPlot
          grid={grid}
          boundary={response.data.boundary.points_hat}
          criticalPoints={response.data.critical_points}
          label="frozen-source preview"
        />
      </LocaleBoundary>,
    );

    expect(container.querySelectorAll(".display-isoline")).toHaveLength(0);
    expect(container.querySelector(".returned-boundary")).not.toBeNull();
    expect(container.querySelector(".axis-mark")).not.toBeNull();
    expect(container.querySelectorAll(".x-marks > g")).toHaveLength(2);
  });
});
