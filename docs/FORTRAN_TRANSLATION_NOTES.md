# Fortran translation notes

The table maps logical routines, not every byte-identical grid copy. Exact source
hash groups and paths are in `reference/source_manifest.csv`.

| Fortran file/subprogram | Python module/function | Function | Equivalent? | Notes |
|---|---|---|:---:|---|
| `constants.f90:constants` | `solver.reference.model.CaseConfig` and validated I/O models | case parameters and array sizes | improved | separates physics from numerical/file dimensions; rejects stale labels and inferred row counts |
| `constants.f90:initialize` | `solver.reference.io.load_case` plus contour generation | read coils, points, boundary files | improved | Python normally regenerates contours/points from target geometry; legacy files remain optional regression inputs |
| `mycoil.f90:psis` | `solovev_basis.flux` / `symbolic_model.flux` | analytic plasma-region Solov'ev flux | yes, dual | independent NumPy and SymPy implementations; paper numbering retained |
| main program coefficient constants | `coefficient_solver.solve_coefficients` | values formerly supplied by Mathematica | newly implemented | emits matrix, RHS, rank, singular values, condition, and constraints |
| MATLAB-provided `LCFSEm9` | `contour_geometry.extract_lcfs` | analytic LCFS | improved | physical candidate selection and ray-root validation replace hard-coded contour index |
| MATLAB-provided `LCFSEm12` | `matching_surface.extract_matching_surface` | inner matching surface | improved | gauge-invariant level and explicit surface role |
| `Greenfunc` symmetric | `green_function.ring_green` + `coil_response.unit_response` | upper/lower pair unit flux | yes | pair grouping is metadata, not hidden inside the scalar kernel |
| `Greenfunc` asymmetric | same | one filament unit flux | yes | does not compute/discard an unused mirror response |
| `ellipke` | `scipy.special.ellipk`, `ellipe` wrapper | complete elliptic integrals | formula-equivalent | SciPy argument is (m=k^2); explicit tests prevent modulus/parameter confusion |
| `ellf`, `elle`, `rf`, `rd` | SciPy plus optional test-only direct formula | Carlson implementation details | independently replaced | original functions are regression evidence; Python uses maintained special functions and finite checks |
| `calc_psi_p` symmetric | `plasma_current.plasma_flux` | midpoint integration over symmetric boundary | independently replaced | rectangular-grid trapezoidal/polygon-mask method; nested midpoint retained only as cross-check |
| `calc_psi_p` asymmetric | same | integration between two intersections | independently replaced | robust polygon mask eliminates tangent-row skip/stale state |
| `j_phi=-r*a-b/r` | `plasma_current.current_density_hat` | normalized toroidal current density | yes | sign frozen by paper/operator tests |
| matching loops | `coil_response.response_matrix` | evaluate unit coil responses | yes | vectorized/chunked without changing formula |
| `bb=(1-eta)*psiX-psi_p` | `pf_current_solver.matching_rhs` | target minus plasma flux | improved | uses gauge-invariant axis-to-boundary interpolation |
| `doolittle` | `numpy.linalg.solve` cross-check | square linear solve | not primary | only used when diagnostics show a suitable square full-rank system |
| external `qr_solve` | `numpy.linalg.lstsq` / SciPy SVD | overdetermined least squares | functionally equivalent | emits numerical rank/singular values; no missing external object |
| boundary verification loop | `diagnostics.matching_diagnostics` | LCFS/matching residuals | improved | independent validation points and absolute/RMS/gauge-relative metrics |
| analytic/Green grid loops | `flux_grid.evaluate_flux_grid` | component and total 2-D fields | improved | one explicit `(NZ,NR)` node grid, including non-square tests |
| hybrid inside/outside `psito_mycoil` | `total_flux.compose_total_flux` | final flux | intentionally changed | always exports plasma + coil arithmetic sum; analytic field remains a separate validation array |
| finite-difference `psito_check` | `diagnostics.grad_shafranov_residual` | vacuum/source PDE check | improved | correct coordinates, boundary exclusion, analytic/SymPy comparison, no grid mismatch |
| `multipol` in primary files | no production mapping | unused legacy multipole basis | omitted from primary path | retained in source inventory; Xu comparison is outside primary implementation |
| `trans.f90` | `solver.reference.io.write_flux_csv` | reshape flat output | superseded | schema records axes/order directly |
| `transcoil.f90`, `coilrz.f90` | input preprocessing script/config | manipulate coil coordinates | partially replaced | original coil sets are preserved; transformations become explicit input provenance if used |
| `readAna.f90` | regression fixture helper | attach/evaluate LCFS flux | superseded | direct vectorized diagnostics provide labeled columns |
| `logmy.f90` | convergence report generation | log-transform plots | superseded | raw and transformed values retained in JSON/CSV |
| `F.f90`, `P.f90` | `solver.geqdsk.profiles` only after explicit references | experimental F/pressure profiles | **not equivalent** | originals do not supply unique absolute (F) or pressure references and cannot authorize hidden defaults |
| Xu `getCubicRoot` and Xu `calc_psi_p` | no Stage 2 primary mapping | alternate Xu/Fitzpatrick equilibrium | out of scope for primary translation | may be used as a read-only qualitative comparison |

## Equivalence policy

“Equivalent” means agreement in documented formula, inputs, units, sign, and
numerical tolerance. It does not require preserving legacy defects, file naming,
grid mismatch, missing diagnostics, or a particular unstable solver. Any
intentional algorithm replacement has an independent validation route specified
in `VALIDATION_PLAN.md`.
