# GEQDSK limitations

## Release qualification

- The supplied repository contains no known external GEQDSK sample and no
  maintained third-party GEQDSK parser. A separately implemented project parser
  accepts the generated file, but external ecosystem compatibility is not yet
  demonstrated. Therefore the canonical file is explicitly experimental and
  not production-ready.
- The physical scale (`R_ref=1.7 m`, `B_ref=3.2 T`), vacuum toroidal field,
  pressure reference, and F reference are demonstration inputs stored in a
  checked-in configuration. They were not specified by the POP paper and must
  not be represented as machine design values.

## Physics and numerics

- Q at an exact X-point separatrix is singular. The final QPSI element repeats
  the last strictly interior result (index 63 for `NW=65`). This is explicit in
  metadata and is not the mathematical boundary limit.
- The PF system is highly conditioned (about `1.05e9` in the symmetric baseline).
  It passes rank/residual/holdout checks, but PF currents are sensitive to source
  grid and matching resolution as documented in `CONVERGENCE_REPORT.md`.
- The Green-function total flux approximates the analytic fixed-boundary solution.
  The canonical maximum LCFS mismatch is `3.06e-3` of the axis-boundary flux
  span; it is accepted by the explicit `1e-2` export gate and not hidden.
- CURRENT is a grid-integrated Solov'ev current. Its independent Ampere-loop
  difference is `1.66e-4` relative; the source-grid convergence limits apply.
- Text `e16.9` quantization is visible when differentiating nearly constant FPOL.
  The reader validation uses a derived quantization bound, while preformat
  profiles retain the tighter physical consistency threshold.

## Geometry and hardware

- No real limiter contour was supplied. The canonical file uses `LIMITR=0`.
  Future user or demonstration limiters must be explicitly labelled; a numerical
  rectangle is never substituted.
- The LCFS is the validated fixed-boundary Solov'ev separatrix. The exporter does
  not recompute a new LCFS after changing PF currents.
- The asymmetric case has unequal upper/lower saddle fluxes and the lower saddle
  is limiting. Only the symmetric baseline has received a complete physical
  GEQDSK export in this milestone; all four paper cases have forward-equilibrium
  regression coverage.

## Deliberate exclusions

This milestone does not include a browser UI, TypeScript, WebAssembly, a PF-current
perturbation inverse problem, a general free-boundary Grad-Shafranov solver,
servers, databases, or deployment. These exclusions remain in force after the
GEQDSK file is generated.
