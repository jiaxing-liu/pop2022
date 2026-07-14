# MATLAB contour analysis

## Scope

There are 60 `.m` paths and one autosave path in the frozen sources, reducing to
seven unique `.m` contents plus one unique `.asv`. Every unique file was read in
full. MATLAB is not installed and was not required; its numerical contour logic
will be reproduced and independently checked in Python.

The active contour-producing sources are:

- `up-down-symm-Rx0.95-Zx0.06/script/updownsymm4terms.m`;
- `up-down-symm-Rx0.95-Zx0.08/script/updownsymm4terms.m`;
- `up-down-asymm-reply-ZhipengChen/script/UpDownAsymme7terms.m`;
- `6terms-triangularity-not-1/script/triangularity6terms.m`.

`psi_sep.m` only plots already reshaped numerical fields. The two
`contourtriangularity22.m` files are experiments for a boundary-level contour and
raw-index sampling; the build copy is stale (D-003). The `.asv` is an autosave
with a malformed output format and is not authoritative.

## Grid construction and array order

| Case | R vector | Z vector | `meshgrid` array shape | Spacing |
|---|---|---|---|---|
| symmetric 0.06 | `0.85:0.001:1.10` (251) | `-0.1:0.001:0.1` (201) | `(201, 251)` | (10^{-3}) both axes |
| symmetric 0.08 | same | same | `(201, 251)` | (10^{-3}) |
| triangularity | same | same | `(201, 251)` | (10^{-3}) |
| asymmetric | `0.85:0.0002:1.10` (1251) | `-0.1:0.0002:0.1` (1001) | `(1001, 1251)` | (2\times10^{-4}) |

MATLAB `meshgrid(R,Z)` makes the first array axis Z and the second R. R varies
along columns. This is not the GEQDSK serialization order and must be converted
explicitly rather than inferred from a square grid.

Each script evaluates the same particular and homogeneous functions documented
in `MATHEMATICA_ANALYSIS.md` using element-wise operations. Coefficients and
(psi_X) are hard-coded from Mathematica; MATLAB does not solve for them.

## LCFS and matching levels

The stored cases use the axis-zero gauge, so the original scripts define

\[
\psi_{\rm match}=(1-10^{-6})\psi_{X0}.
\]

For these cases (psi_{\rm axis}=0) and (psi_X>0), so this lies just inside the
LCFS. The gauge-invariant definition for the new implementation is

\[
\psi_{\rm match}
=\psi_{\rm axis}+(1-\eta)(\psi_X-\psi_{\rm axis}),
\qquad \eta=10^{-6}\text{ in the legacy baseline}.
\]

This reduces to the original formula only in the axis-zero gauge. It also makes
the meaning of “inside” independent of flux sign.

The scripts use these LCFS levels:

| Case | LCFS contour level passed to MATLAB | Reason/effect |
|---|---:|---|
| symmetric 0.06 | exactly `psiX0` | contour crosses a grid-resolved X point |
| symmetric 0.08 | exactly `psiX0` | same |
| asymmetric | `(1-1e-12)*psiX0` | infinitesimal interior offset avoids saddle branching |
| triangularity | `(1-1e-10)*psiX0` | small interior offset avoids double-X branching |

Thus `Ana-LCFS.txt` is an exact-level polygon only in the two basic symmetric
scripts; the other two are explicit approximations to the separatrix. The offset
must be recorded in diagnostics and must not silently replace the physical
(psi_X).

## MATLAB contour matrix format

The call is of the form

```matlab
c = contour(r, z, psi, [level, 100]);
```

The value `100` is a second requested contour level far outside these small
normalized flux ranges; it is not a request for 100 contour lines. MATLAB returns
a packed (2\times N) contour matrix. At header column (k):

- `c(1,k)` is the contour value;
- `c(2,k)` is the integer point count (n);
- columns `k+1:k+n` contain R in row 1 and Z in row 2;
- the next header is at `k+n+1`.

Every active file includes the same local `getcontourlines` loop implementing
this parse and produces a structure array with fields `psi`, `r`, and `z`.
Multiple disconnected components at the same level become separate structure
elements.

## What the original selector actually does

The original scripts do not contain a physical candidate selector. They select a
hard-coded structure index:

| Source | LCFS segment | Matching segment |
|---|---:|---:|
| symmetric 0.06 and 0.08 | `s0(3)` | `s(3)` |
| asymmetric | `s0(3)` | `s(3)` |
| primary triangularity | `s0(4)` | `s(4)` |
| stale build triangularity experiment | `s(5)` | N/A |

These indices depend on MATLAB's traversal order, grid domain, level perturbation,
and topology. They are evidence about the saved runs, not a reusable algorithm.
The code does not test closure, magnetic-axis containment, X-point proximity,
midplane intersections, area, or orientation.

The task explicitly forbids replacing this with “first contour” or “longest
contour”. The Python selector will score/reject candidates using all of:

1. finite coordinates and nonzero area;
2. closedness at a grid-scaled tolerance;
3. winding/point-in-polygon containment of the magnetic axis;
4. correct inner and outer midplane crossings when prescribed;
5. correct flux level under direct analytic re-evaluation;
6. proximity to the limiting target X point for the LCFS, allowing an explicitly
   recorded interior-level offset;
7. expected symmetry or asymmetric bounding box;
8. absence of self-intersection away from the intended separatrix saddle;
9. topology consistent with a single plasma boundary around the axis.

If more than one candidate survives with physically comparable scores, the case
will fail with an ambiguity diagnostic rather than silently choose by length.

## X-point topology

At an exact separatrix level, the X point is a saddle and marching-squares output
can split, cross, or connect branches according to grid/tie-breaking details.
The legacy (10^{-12}) and (10^{-10}) offsets show that the authors encountered
this issue. The new workflow separates two purposes:

- select and validate a closed, strictly interior contour at a declared offset;
- reconstruct/validate the physical LCFS at (psi_X) with analytic flux and
  target geometry, retaining the target X point explicitly.

Ray root finding from the magnetic axis provides an independent contour for all
star-shaped interior surfaces. A ray exactly through an X point has a tangential
root and cannot rely only on sign changes; it will use a bracketed minimum/root
check or the supplied X coordinate. Exact-LCFS topology is therefore tested
separately from ordinary closed matching surfaces.

For the asymmetric case, the lower saddle is the limiting X point. The upper
stationary saddle is at a different flux and must not be required to lie on this
LCFS (D-007).

## Coordinate order, closure, and orientation

`getcontourlines` preserves MATLAB's connected marching order and arbitrary
starting vertex. It neither sorts by polar angle nor resamples by arc length.
Saved files commonly repeat the first vertex as the last, but this is not
consistent in every legacy LCFS artifact. The main saved matching contours are
clockwise in the examined baseline files; this is an incidental MATLAB result,
not a declared convention.

The Python representation will:

- remove consecutive duplicates;
- retain a separate `is_closed` flag;
- use a single repeated endpoint only during algorithms that require it;
- normalize exported LCFS and matching-surface orientation to counter-clockwise
  in ((R,Z));
- choose a deterministic starting point (outboard-midplane maximum R, with a
  documented tie-break);
- store raw contour order as a separate artifact for regression.

## Matching-point generation in the original files

The four primary scripts write every selected matching-contour vertex as two
whitespace-separated decimal columns in `match-LCFS.txt`. They do not generate
the final Fortran point set consistently.

Observed main-case Fortran inputs are:

| Case | Fixed points | Symmetry treatment | Provenance inferred from stored indices |
|---|---:|---|---|
| symmetric 0.06 | 7 | one half-surface; seven unknown mirrored coil pairs | exact contour vertices, roughly uniform raw-index steps with wraparound |
| symmetric 0.08 | 7 | one half-surface | exact contour vertices at raw-index step 38 |
| asymmetric | 14 | full surface; 14 independent coils | raw indices `0,142,...,1846`, i.e. `floor(1973/14)` |
| triangularity | 7 | one half-surface; mirrored pairs | selected stored vertices, not a reproducible uniform-arc rule |

The experimental primary `contourtriangularity22.m` requests 12 points with
`floor(n/12)` raw-index spacing; its stale build counterpart requests 8. Other
reply directories include 14- and 100-point experiments. There is no general
angle- or arc-length-resampling routine in the MATLAB material.

Raw contour index is not proportional to physical arc length and changes with
grid aspect ratio. The new implementation will resample the closed matching
surface at fixed cumulative arc length. For an up-down symmetric response with
paired coils, it may select a deterministic nonredundant half-surface, while an
overdetermined least-squares mode may use the full surface. Both the requested
count and the effective independent row count will be emitted.

The matching-point CSV will contain at least:

- `index`, `R`, `Z`;
- cumulative and normalized arc length;
- normalized poloidal coordinate;
- orientation and starting-point metadata;
- source method (`contour_arclength` or `ray_root`);
- direct flux residual.

## Outputs and formatting defects

- `Ana-LCFS.txt`: selected LCFS-like polygon, two columns.
- `match-LCFS.txt`: selected inner matching polygon, two columns.
- `coe.txt`: a partial decimal coefficient dump. The triangularity version omits
  its two high-order coefficients; it is not a complete case schema.
- `updownsymm4terms.asv` contains malformed `fprintf` formats for the LCFS and is
  an editor autosave, not the primary script.
- Several scripts use `%d`-style conversion specifiers for floating-point
  coefficient output. The checked-in data, full-precision source assignments, and
  Fortran constants are more reliable than those formatting statements.
- `psi_sep.m` expects separate `Rmycoil.dat`, `Zmycoil.dat`, and `psimycoil.dat`
  arrays and only plots 20/30 unspecified levels; it does not extract an LCFS.

## Independent geometry validation

The Python implementation must compare at least two independent constructions:

1. a marching-contour path using Matplotlib's contour engine and the physical
   candidate rules above;
2. radial rays from the magnetic axis, solving
   (psi(R_a+\rho\cos\theta,Z_a+\rho\sin\theta)=\psi_{\rm level}) with a
   bracketed scalar root method.

Comparisons will include enclosed area, perimeter, Hausdorff/nearest-curve
distance, midplane crossings, axis containment, orientation, and maximum direct
flux error. The exact separatrix gets a dedicated X-point test rather than being
forced through an interior-surface algorithm.
