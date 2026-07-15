# OFL-SCI-001 — detached adversarial review

## Identity and isolation

- Mode: `detached` read-only review.
- Reviewed ref: `f5708a4d67fb03b671c3106f2a55db3527ff086d`.
- Worktree: detached HEAD under `/tmp/ofl-m2-review/pop2022`.
- Raw POP trees, paper, format note, and ignored canonical output were exposed
  through read-only source links; the review did not inspect the later
  implementation report or edit the reviewed worktree.
- Reviewer: Codex adversarial physics/numerics review in a filesystem- and
  ref-isolated worktree. This isolates artifacts and ref but does not claim a
  different model vendor or hidden human review.

## Claim reconstructed

The commit claims that an implementation independent of production helpers can
qualify the frozen forward oracle across analytic constraints, LCFS/matching
topology, Green/current/PF matching, convergence, SI/COCOS/GEQDSK, Q, and named
common-mode mutations, while preserving the exact-X Q limitation.

## Attacks and evidence

| Attack | Evidence | Outcome |
|---|---|---|
| Rebuild report in detached worktree | regenerated JSON differs from tracked JSON at eight `directory` fields because `Path.resolve()` follows raw-source symlinks outside the worktree | F-004 |
| Run targeted suite | `20 passed in 1.07s` | pass, but does not cover findings below |
| Run complete suite | `248 passed in 53.99s` | pass, proving regressions are green rather than proving qualification completeness |
| Verify sources and g-file | original checksum manifest passes; g-file remains `878f...78b5` | pass, but report does not record/gate canonical hash |
| Trace final verdict dependencies | `qualification_pass` omits critical-point classification/gradient, finite-difference gates, COCOS/sign/profile gates, q-to-gfile gate, polar/eta gates, and target topology | F-001 |
| Challenge Q endpoint evidence | report hard-codes `hold_last_valid_strictly_interior` rather than reading and checking the configured/serialized method and last direct index | F-001 |
| Add a constant-target attack to PF audit | audit minimizes variation around `mean(total)` but never compares that mean with `psi_axis+(1-eta)(psi_boundary-psi_axis)` | F-002 |
| Trace geometry independence | plasma-current path consumes production `output/.../lcfs.csv`; no four-case raw LCFS/matching flux/closure/containment table is gated | F-002 |
| Compare stated versus emitted convergence scope | spec includes grid, matching-point and epsilon scans; report contains eta only and no independent recomputation of the tracked convergence metrics | F-003 |
| Push Green kernel to small `m` | at `Z=1000`, direct elliptic subtraction is wrong by `4.57e-5` relative while angular quadrature follows the asymptotic result within `2.64e-6`; no far-field/symmetry/epsilon gate exists | F-003 |
| Inspect nonfinite mutation | report merely evaluates `isfinite(NaN)`; production rejection exists in a pytest but is not linked honestly into report evidence | F-005 |

## Findings

### OFL-SCI-001-F001 — major — qualification verdict under-gates critical claims

- Status: open.
- Evidence: the final `summary` aggregates only 12 coarse booleans. It can remain
  true when COCOS is not 3, a sign combination is wrong, PPRIME/FFPRIM or q-to-
  gfile comparisons fail, a supplied critical point is not a saddle/minimum, or
  finite-difference errors exceed their documented bounds. The Q endpoint method
  is a literal string rather than evidence read from the frozen configuration
  and GEQDSK summary.
- Impact: a materially wrong field/sign/profile/topology result could receive a
  machine `qualification_pass=true` despite the prose and fixed-value tests.
- Required action: turn every critical claim into a computed summary gate; load
  and cross-check the configured and serialized Q endpoint method/index; add
  mutation/regression assertions proving a bad field flips the overall verdict.

### OFL-SCI-001-F002 — major — geometry and PF target checks are incomplete

- Status: open.
- Evidence: archived PF checks only assess scatter around their own mean and do
  not check the required matching flux. The independent current boundary is the
  production LCFS CSV. The report does not evaluate all four raw analytic and
  matching contours for flux level, closure, orientation, axis containment, and
  the explicit middle-root triangularity topology.
- Impact: a response system that enforces the wrong constant or a shared LCFS
  geometry error can pass.
- Required action: compare every legacy constant with the gauge-invariant target;
  add four-case raw contour and independently traced interior-surface geometry
  evidence; gate flux, containment, orientation, target roots, and current using
  an independently constructed boundary where numerically possible.

### OFL-SCI-001-F003 — major — declared convergence and Green attacks are absent

- Status: open.
- Evidence: there is no grid, matching-point, curve-count, or epsilon section in
  the qualification report, although all are in scope. The Green samples avoid
  the small-`m` cancellation branch and do not gate exchange/Z symmetry,
  regularization response, or far-field asymptotics.
- Impact: a broken production small-`m` series or a corrupted convergence
  summarizer could survive the qualification.
- Required action: independently recompute every tracked convergence metric from
  its raw rows and compare it with the declared threshold; add direct angular,
  symmetry, epsilon, finite-output, and far-field-asymptotic Green evidence.

### OFL-SCI-001-F004 — major — report is not detached-worktree deterministic

- Status: open.
- Evidence: regenerating the report at the exact commit changes eight source
  directory strings from repository-relative paths to `/tmp/...` absolute paths
  because symlink targets are resolved. `cmp` fails at JSON line 434. The report
  also reads ignored canonical output but does not record/gate its known SHA-256.
- Impact: a handoff cannot reproduce the frozen report byte-for-byte, and a
  mutated ignored g-file is not necessarily rejected by the report itself.
- Required action: derive display paths lexically within the repository, record
  and gate hashes for every ignored frozen artifact consumed by the report, and
  add a relocated/symlink-source determinism test.

### OFL-SCI-001-F005 — minor — two mutation claims overstate their evidence

- Status: open.
- Evidence: `nonfinite_success` is a tautological NumPy check, and the axis-Q test
  name says it tests F *or flux orientation* while it mutates only F.
- Impact: mutation coverage is less independent than the report states.
- Required action: label the standalone finite detector honestly, link the
  production nonfinite regression in evidence, and test both F and flux-
  orientation sign changes.

## Verdict

**FAIL** for M2 acceptance until F-001 through F-004 are resolved and re-reviewed.
F-005 should be fixed in the same patch. No frozen physics convention, original
source, production solver, or canonical g-file was changed during review.

## Detached re-review

- Exact reviewed fix ref:
  `f4a9f20defe61c0fa6b397d0caca21053287df37`.
- Fresh detached worktree: `/tmp/ofl-m2-finalreview/pop2022`.
- Raw directories and ignored output were linked read-only exactly as in the
  failing review.
- Report regeneration is now byte-identical (`cmp` passes).
- All 32 consumed raw/format files and four frozen/derived artifacts match their
  expected hashes and control the final verdict.
- Independent gate mutations force both their local gate and
  `qualification_pass` false.
- Legacy stored-matrix target errors are below `4.20e-10` of the flux span;
  high-accuracy independent re-solves are below `1.50e-9`.
- Far-field angular/series Green difference is `2.66e-12`; independently
  recomputed convergence-summary difference is exactly zero.
- Qualification/full tests: `26 passed in 4.64s`; `254 passed in 58.98s`.
- Original checksum manifest passes and the canonical g-file hash is unchanged.

Re-review verdict: **PASS_WITH_LIMITATIONS**. F-001 through F-005 are resolved;
there are no open Critical or Major findings. The limitation is not a review
defect: exact-separatrix q is singular, so the finite GEQDSK endpoint remains the
explicit last-strictly-interior hold.
