# Fortran matching analysis

## Scope and run status

The immutable source tree contains 227 `.f90` paths and 62 distinct SHA-256
contents. All unique contents were decoded/profiled and statically reviewed.
Eighteen distinct primary `constants.f90`/`mycoil.f90` pairs were compiled with

```text
gfortran -std=legacy -fsyntax-only constants.f90 mycoil.f90
```

and all passed syntax checking without writing module files into the source
directories. This establishes parser compatibility, not end-to-end
reproducibility. Legacy Makefiles contain author-specific absolute paths, and QR
variants require absent external `r8lib.o` and `qr_solve.o`; therefore no original
source was patched or treated as failed merely because it cannot link unchanged.

The primary implementation family is represented by:

- `up-down-symm-Rx0.95-Zx0.06/src/{constants.f90,mycoil.f90}`;
- `up-down-symm-Rx0.95-Zx0.08/src/{constants.f90,mycoil.f90}`;
- `up-down-asymm-reply-ZhipengChen/src/{constants.f90,mycoil.f90}`;
- `6terms-triangularity-not-1/src/{constants.f90,mycoil.f90}`.

`src-grid400` variants mainly change integration/output-grid dimensions. The
`reply-data/.../convergence-grid` tree scans `nxn2`; closer-coil directories alter
coil coordinates; QR directories explore overdetermined matching. The
`xu-equation` programs implement a distinct Xu/Fitzpatrick cubic-flux/multipole
comparison and are not the POP paper's primary coefficient pipeline.

## Main program and call graph

The primary executable is misleadingly named `updownsymm` even in the asymmetric
case. Its effective call graph is:

```text
program updownsymm
  -> constants.initialize
       -> read coil coordinates, matching points, boundary polygons
  -> for each matching point
       -> Greenfunc for each coil unknown
            -> ellipke -> ellf/elle -> Carlson rf/rd
       -> calc_psi_p
            -> boundary intersections
            -> ellipke -> ellf/elle -> Carlson rf/rd
  -> doolittle (square cases) or external qr_solve (selected variants)
  -> for each boundary/output-grid point
       -> psis and/or calc_psi_p + sum(current * Greenfunc)
  -> finite-difference vacuum operator diagnostic
```

`multipol` remains in most files but is not called by the primary Green-function
matching path. Support programs include `trans` (reshape/reformat flat R-Z data),
`transcoil`, `coilrz` (translated/scaled coil sets), `readAna`, `logmy`, and an
empty `process`. Reply-era `F.f90` and `P.f90` are experimental post-processors;
their profiles do not determine the missing absolute GEQDSK references.

## Hard-coded case model

The `constants` modules mix physics, numerical configuration, and file-shape
metadata at compile time:

- `Nh`, `Mh`, `Nhcoil`: unknown and matching-point counts;
- `nxn`: square output grid size;
- `nxn2`: plasma quadrature points in each nested direction;
- exact file row counts `N_lcfs`, `N_lcfs2`;
- axis/X/midplane coordinates and R bounds;
- (a,b,c_i,psi_X);
- `eta=1e-6`, `epsil=1e-12`, `I0_con=1`;
- output domain (R\in[0.9,1.1]), (Z\in[-0.1,0.1]);
- arrays and input filenames.

Important stale labels are not used to infer the new cases:

- the (Z_X=0.08) module still declares `Zx=0.06`, although its coefficients and
  LCFS are the (0.08) case;
- the triangularity module declares `Rx=0.95`, although its coefficients have a
  saddle at (R_X=0.98); `Ri=0.95` is the inner midplane point (D-011).

The new implementation separates validated physical inputs from array sizes and
derives polygon lengths from the files.

## Input files

`constants.initialize` uses list-directed reads from the current working
directory. The common logical inputs are:

| Legacy filename | Shape | Meaning |
|---|---:|---|
| `coil.plt` | (N_c\times2) | normalized ((R_c,Z_c)); symmetric cases store only upper members |
| `matchpoints.txt` | (M\times2) | selected matching points |
| `halfseparatrix.txt` | case-specific | usually one monotone half of the plasma boundary for symmetric vertical integration |
| `match-LCFS.txt` | case-specific | full matching-surface polygon; in the asymmetric code also used as the plasma-integration boundary |
| `Ana-LCFS.txt` | case-specific | analytic LCFS-like polygon, sometimes infinitesimally offset from (psi_X) |

The exact filename assigned to `LCFSEm9`/`LCFSEm12` is inconsistent across
cases. For example, symmetric 0.06 evaluates `LCFS.dat` on `Ana-LCFS.txt`, while
symmetric 0.08 and triangularity evaluate it on `match-LCFS.txt`. Therefore the
basename `LCFS.dat` is not sufficient evidence that its geometry is the physical
LCFS. The Python schema gives every surface an explicit role and level.

## Plasma current density

Every primary `calc_psi_p` uses

\[
J_\phi(R,Z)=-aR-\frac{b}{R}
\]

inside the chosen plasma polygon and zero outside. This agrees with the paper
and analytic particular solution. The primary Fortran calls it `j_phi` and uses
normalized coordinates/current density; multiplication by `mu0` is present only
as a commented line.

For (a=1.2,b=-1), (J_\phi=1/R-1.2R), so its sign can change across the plasma.
The new code will integrate and report both signed plasma current and quadrature
convergence rather than infer a sign from (a) alone.

## Green function and elliptic-integral argument

For field point ((R,Z)) and ring/source point ((R',Z')), the implementation is

\[
m=k^2=\frac{4RR'}{(R+R')^2+(Z-Z')^2+\epsilon},
\]

\[
G=\frac{1}{2\pi}\frac{\sqrt{RR'}}{\sqrt m}
\left[(2-m)K(m)-2E(m)\right].
\]

The Fortran variable is named `k11` but contains (k^2). `ellipke` explicitly
documents that its argument is `k2=kappa**2`, takes `sqrt(k2)`, and passes the
modulus to Carlson-based `ellf`/`elle`. SciPy's `ellipk` and `ellipe` instead take
the parameter (m=k^2) directly. The Python code must therefore pass `m`, not
`sqrt(m)`, to SciPy. This will have a formula-by-formula regression test.

The paper's Eq. (8) is symmetric under exchanging field and source locations, and
so is the Fortran formula. It is even in (Z-Z'). No R-Jacobian appears in Eq.
(6) or the code: `calc_psi_p` accumulates `G*j_phi*dR*dZ`.

### Regularization and numerical hazards

- Plasma integration adds `epsil` to the denominator, including at coincident
  quadrature/field points.
- Coil response does **not** add epsilon. The supplied coils lie outside the
  output domain; evaluating exactly on a filament would be singular.
- The code does not clip a roundoff value of (m) into ([0,1)), check for
  cancellation as (m\to0), or reject NaN/Inf.
- Carlson `rf`/`rd` use legacy `pause` error paths and fixed tolerances.
- `epsilon` is dimensionless here and is added to a squared normalized length;
  the new API names and validates it as `green_epsilon_hat2`.

The Python Green function will use stable SciPy special functions, explicit
domain validation, small-(m) handling where required, finite checks, and an
epsilon scan. Exact filament evaluation will be an error unless a declared
regularization model is selected.

## Plasma-flux quadrature

### Symmetric cases

The code assumes a single-valued upper boundary (Z_m(R)\ge0). It sets

\[
\Delta R=(R_o-R_i)/N,
\quad R_i^{(q)}=R_i+(i-\tfrac12)\Delta R,
\]

linearly interpolates (Z_m) from `halfseparatrix.txt`, then uses

\[
\Delta Z_i=2Z_m(R_i^{(q)})/N,
\quad Z_{ij}=-Z_m+(j-\tfrac12)\Delta Z_i.
\]

It is a nested midpoint rectangle rule, not a trapezoidal rule. A flag is not
reset for each R in the baseline symmetric routine, so a missing later
intersection can reuse stale state without triggering the intended stop. The
provided monotone half-curves avoid that path in the saved cases, but the new
implementation must never rely on it.

### Asymmetric case

For each midpoint R, the code scans the full polygon for two segment crossings,
sorts them as (Z_{min},Z_{max}), and applies the same midpoint rule between
them. A one-crossing/tangency row is skipped with `CYCLE`; in the grid-output mask
another one-crossing branch can write still-zero flux. These behaviors are not
valid generic singularity handling.

The asymmetric code loads `match-LCFS.txt`, not `Ana-LCFS.txt`, as its plasma
quadrature boundary. At `eta=1e-6` this is close but conceptually inside the
physical LCFS. The Python model always masks/integrates the plasma source on the
validated LCFS and uses the matching surface only for boundary matching.

### New integration rule

The reference solver will support explicit rectangular R-Z grids with
trapezoidal weights and a validated polygon mask. Boundary-cell treatment will
be declared (center mask initially, with convergence and optional fractional
coverage checks). An independent nested-boundary quadrature will be retained as
a regression method for the star-shaped paper cases.

## Coil response and symmetry

`Greenfunc(i,R,Z)` returns the flux per normalized current unknown.

- In the up-down symmetric programs, `coil.plt` contains seven upper coil
  locations. `Greenfunc` evaluates both ((R_c,+Z_c)) and ((R_c,-Z_c)) and adds
  them. One unknown therefore represents equal current in a mirrored pair, and
  the physical configuration has 14 filaments.
- In the asymmetric program, `coil.plt` contains 14 individual locations.
  `Greenfunc` computes a mirror value but deliberately leaves it out of the
  returned expression. Each unknown is one filament current.

`I0_con=1` fixes the unit response. `mu0` multiplication is commented out in both
plasma and coil kernels, which is consistent with the dimensionless paper
equations but does not by itself settle the SI current scale. That scale and
current direction are derived in `NORMALIZATION_TO_SI.md` and tested before
GEQDSK export.

## Matching matrix and RHS

At matching point (j), the code constructs

\[
A_{ji}=G_i(R_j,Z_j),\qquad
b_j=(1-\eta)\psi_X-\psi_p(R_j,Z_j),
\]

then solves (A I=b). In gauge-invariant form, the target is
(psi_a+(1-\eta)(psi_X-psi_a)).

The file named `B.dat` does **not** contain (b_j); it contains
`R, Z, psi_p`. Reconstructing (b) from those columns, `eta`, and `psiX` makes
the saved current vectors satisfy the stored matrices as follows:

| Case | Matrix | Numerical rank | 2-norm condition | max (|AI-b|) from saved data |
|---|---:|---:|---:|---:|
| symmetric 0.06 | (7\times7) | 7 | (1.72\times10^9) | (2.95\times10^{-15}) |
| symmetric 0.08 | (7\times7) | 7 | (4.48\times10^8) | (3.15\times10^{-15}) |
| asymmetric | (14\times14) | 14 | (2.68\times10^{10}) | (3.87\times10^{-14}) |
| triangularity | (7\times7) | 7 | (4.10\times10^9) | (1.65\times10^{-14}) |

These systems reproduce internally but are highly ill-conditioned. Raw current
digits are much less stable than the matching flux. The new solver emits singular
values, numerical rank, condition number, residuals, and sensitivity warnings.

## Linear solvers and failure handling

The primary square programs use a hand-written Doolittle LU factorization without
pivoting. They do not test zero/small pivots, rank, condition number, residual
tolerance, NaN, or Inf. Selected reply variants call an external `qr_solve(M,N)`;
the routine source/object is not in this repository. The 100-point source uses a
proper (100\times7) matrix, while a stale grid copy in the same experiment
retains a (7\times7) square loop.

The new default is SVD-backed least squares for (M\ge N), with a direct solve
cross-check for well-conditioned square matrices. Success requires:

- all finite inputs/outputs;
- full required numerical rank;
- condition number below a declared fatal threshold (with a lower warning
  threshold);
- absolute, RMS, and relative residuals within declared tolerances;
- independent evaluation on more surface points than were used to fit.

No previous current vector will be returned as a successful result after a failed
solve.

## Total flux and plasma/vacuum treatment

The physical decomposition calculated by the Green path is

\[
\psi_{coil}=\sum_i I_iG_i,\qquad
\psi_{total}=\psi_p+\psi_{coil}.
\]

Legacy `psito_mycoil.dat` is often a hybrid: outside the LCFS it writes this
Green sum, while inside it writes the analytic `psis` directly. Reply-era files
add a `psito_pure_green.dat` comparison. The new solver always preserves and
exports `psi_plasma`, `psi_coils`, and their arithmetic sum on the same grid;
the analytic Solov'ev field is a fourth validation array, not a replacement that
hides component error.

## Grid order and sampling inconsistency

Most programs loop R index `i` outside and Z index `j` inside, so flat text has Z
varying fastest and Fortran arrays are addressed as `(R_index,Z_index)`. This is
the opposite of GEQDSK's required outer-Z/inner-R serialization.

The analytic file often samples cell centers

```text
R = Rmin + (i-0.5)*dR; Z = Zmin + (j-0.5)*dZ
```

while the Green/total file samples

```text
R = Rmin + i*dR; Z = Zmin + j*dZ
```

on the same nominal dimensions. Direct row subtraction is therefore invalid
without interpolation (D-009). The legacy code only supports square `nxn` grids
and statically allocates up to (1000\times1000). The Python grid is one explicit
node-centered non-square grid, represented internally as `(NZ, NR)` with R along
axis 1, and tested with `NR != NZ`.

## Outputs

Common legacy outputs and their actual content are:

| File | Content |
|---|---|
| `A.dat` | coil-response matrix in selected square runs |
| `B.dat` | matching R, Z, and **plasma flux**, not RHS |
| `current_coil.txt` | three long rows: all R, all Z, all solved currents |
| `LCFS.dat` | normalized index, R, Z, plasma flux, coil flux, total, `psiX`, relative error; evaluated on a case-dependent polygon |
| `psito_so.dat` | analytic Solov'ev flux on a cell-centered grid |
| `psito_mycoil.dat` | hybrid analytic-inside/Green-outside total flux |
| `psito_pure_green.dat` | reply-only pure Green total flux |
| `psito_check.dat` | finite-difference (Delta^*\psi) diagnostic on interior output points |
| `psitoz0_*.dat` | normalized midplane profiles |
| `lcfserr-eta.txt`, `lcfserr-grid.txt` | append-only experiment logs, sometimes mixing failed runs |
| `Jphi.dat`, `BR*.dat`, `BZ*.dat`, `pres.dat` | reply-era diagnostics, not core matching inputs |

Several `open(...,status='new')` statements make a rerun fail when output exists.
Some files open unit 606 but call `close(666)`. Neither behavior is reproduced;
the new CLI writes to a new/explicit output directory and fails safely on
conflicting policy.

## LCFS error metric

The baseline writes pointwise

\[
e_j=\frac{\psi_p+\psi_c-\psi_X}{\psi_X}
\]

and, in some programs, appends the mean absolute value. This metric is not gauge
invariant and can be unstable if (psi_X\approx0). New diagnostics report both
absolute flux error and a relative error normalized by
(|\psi_X-\psi_a|), plus maximum and RMS values.

Saved 100-grid polygons show mean absolute legacy relative errors of roughly
`5.12e-4` (symmetric 0.06), `4.30e-4` (symmetric 0.08), `5.49e-4`
(asymmetric), and `2.74e-3` (triangularity), but polygon-role inconsistencies mean
these are provenance targets, not universal acceptance tolerances.

## Known failure paths and defects

- no pivoting/rank/condition/nonfinite checks in Doolittle;
- unregularized field-on-coil singularity;
- no explicit (m\in[0,1)) validation;
- symmetric integration flag can retain stale state;
- asymmetric tangent/one-intersection rows can be skipped or write zeros;
- compile-time polygon lengths and unlabeled file-role swaps;
- `B.dat` naming mismatch (D-005);
- inconsistent grid nodes (D-009);
- append-only logs contain failed experiments (D-010);
- stale `Rx`/`Zx` constants;
- inconsistent `close` unit and `status='new'` rerun behavior;
- finite-difference `BR/BZ` reply code likely applies an extra (2\pi) (D-008).
- unsuffixed default-`REAL` constants inside `rf`/`rd` introduce a reproducible
  response-matrix bias up to (7.21\times10^{-8}) relative (D-016).

All are recorded and tested around; none is corrected by editing the originals.

## Distinct Xu-equation comparison branch

The `up-down-*-xu-equation` programs use a different analytic parameterization,
including cubic-root routines and flux-angle/multipole expressions. They share
the Green, elliptic, and coil-matching scaffolding, but their coefficient model is
not the paper notebook expansion used for the primary Stage 2 implementation.
They remain useful qualitative/Green-function cross-checks and are explicitly
excluded from claims of one-to-one source translation.
