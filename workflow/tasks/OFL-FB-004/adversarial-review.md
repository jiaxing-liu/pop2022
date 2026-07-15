# OFL-FB-004 — adversarial review

## Review identity

- Reviewer/context: Codex, explicit falsification pass reconstructed from the
  versioned specification rather than the implementation conclusion.
- Mode: detached worktree at `/tmp/openfusionlab-m5-review-9pgn6u`.
- Base ref: `d2a486b97fcb62aa3bffed53f6334f01d6c506bb`.
- Reviewed ref: `84899bce81b83f969558c0ce6aad1c69a7e1ecd1`.
- Review is read-only: yes; no reviewed source or test was edited during the
  review pass. Attack scripts lived outside the worktree under `/tmp`.
- Known independence limitation: role separation and detached filesystem state
  were used, but the reviewer is the same root Codex process. Executable attacks
  and immutable evidence are therefore required for every blocking finding.

## Claim reconstructed from specification

The reviewed ref must construct a bridge-qualified exact anchor of the frozen
COCOS-3 fixed-`Ip`/fixed-`p_axis` model and trace experimental prescribed-current
paths to exactly `s=1`. A successful state must solve the discrete GS equation
with the frozen signed current, independently checked Green boundary, valid
profiles and axis-connected topology. Content IDs, parent/anchor identity,
bridge evidence, failure payloads and atomic outputs must be truthful. A halved
maximum continuation step must constitute the path-refinement comparison. All
physical closure inputs must be explicit. M6 qualification, GEQDSK permission,
browser and deployment work must remain absent.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Re-run accepted tests without cache writes | `PYTHONDONTWRITEBYTECODE=1 ... pytest -p no:cacheprovider tests/free_boundary -m 'not slow' -q` in detached tree | `20 passed, 1 deselected in 44.88 s` | Existing tests pass but do not expose the findings below |
| Integrate the actual nodal PDE source | Reconstructed `J=-aR-b/R` from the frozen NPZ nodal fraction and trapezoid weights | target `-0.0013928392334833437`; discrete `-0.001392803008438497`; relative error `2.6008058917188476e-05` | F001 |
| Mutate the shared Green kernel | Multiplied module `ring_green_hat` by `1.25` before building a small cache | cache/direct relative difference `0`; both are wrong by `0.25` relative | F002 |
| Audit coarse/refined step histories | Read every attempt from frozen qualification JSON | both maximum steps are `0.125`; “refined” sequence is `0.0625,0.09375,0.125,...` | F003 |
| Mutate physical closure without changing ID | `dataclasses.replace(anchor, axis_pressure_target_hat=2*target)` | replacement accepted and `state_id` remained identical | F004 |
| Inject a foreign same-shape grid as starting state | Shifted `R_hat` by `1e-4`, then requested a zero path from that state | continuation returned success and the foreign object by identity | F004 |
| Forge forward identity and bridge | Replaced `forward_anchor_id` with 64 zeroes | `compare_anchor_bridge` returned success and reported the solver's different forward ID | F004 |
| Forge incomplete continuation success | Constructed `ContinuationResult` with `progress=0.5`, requested currents unequal to final currents | dataclass accepted `success=true` | F004 |
| Omit anchor evidence from success output | Called `result_mapping(anchor, bridge=None)` | produced `success=true`, `bridge=null` | F005 |
| Serialize invalid-input failure | Continued with all-NaN request, then called atomic writer | writer raised `ValueError: ... not JSON compliant: nan`; no machine failure bundle | F005 |
| Audit executable request for physical closure | Compared input JSON, CLI constructor and required I/O schema | request omits `p_axis`, boundary pressure and boundary `F`; constructor silently supplies all three | F006 |
| Attack anisotropic domain margin formula | Inspected distance normalization in topology boundary gate | all four physical distances are divided by `min(dR,dZ)`, so a radial margin of `3.95*dR` can report greater than four cells when `dZ<dR` | F007 |
| Trace required named failure mutations | Read all M5 tests and qualification runner | no executable profile/domain/source/current/multiple-critical/conditioning mutation matrix exists | F008 |
| Audit symmetry-enforcement precondition | Compared method claim with solver detection | implementation tests only total baseline flux, not plasma and every current-group response separately | F009 |

## Findings

### M5-F001 — major — the signed-current gate does not test the current carried by the discrete PDE source

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `solver/free_boundary/nonlinear.py:276` constructs the actual nodal
  RHS, while lines 605–607 report current from the independently stored cell
  weights used algebraically to solve `b`. The latter is guaranteed to equal the
  target. Direct integration of the former differs from the target by
  `2.6008058917188476e-05` relative, above the frozen `1e-8` gate.
- Violated requirement and impact: the accepted state claims fixed signed `Ip`,
  but the discretized GS problem it actually solves does not preserve that
  invariant to the advertised tolerance. A common source-projection error can
  silently pass.
- Required correction: construct a conservative nodal PDE source or otherwise
  make its independently integrated current meet the hard gate; retain a second
  boundary-moment/current route that cannot cancel through the same `b` solve.
- Required regression: integrate the production RHS on rectangular grids,
  mutate its projection/moments, and require both production and independent
  current checks to fail above `1e-8`.

### M5-F002 — major — the physical Green-boundary oracle shares the production kernel

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `solver/free_boundary/green_boundary.py:9`, 62 and 110 use the same
  imported `ring_green_hat` for cache and “direct” evaluation; the final physical
  check at `nonlinear.py:594` calls that same route. A 25% kernel mutation left
  cache/direct error exactly zero.
- Violated requirement and impact: the numerical specification explicitly says
  `Q_independent` uses a separately implemented Green evaluation and that cache
  agreement cannot substitute for `r_B`. A shared sign, `k/m`, coefficient or
  `2*pi` defect could therefore survive the physical boundary gate.
- Required correction: evaluate `r_B` with an independently arranged kernel
  (for example Carlson symmetric elliptic forms or direct angular quadrature),
  while retaining cache-versus-primary-direct as a separate test.
- Required regression: inject a production-kernel scale/formula mutation and
  prove cache agreement can pass but the independent physical boundary fails.

### M5-F003 — major — the reported path refinement does not halve the maximum step

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `continuation.py:153-158` always regrows toward the solver-wide
  `maximum_path_step`; the qualification runner passes only an initial step.
  Frozen “refined” attempts reach `0.125`, the same maximum as the coarse path.
- Violated requirement and impact: `INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md`
  requires repeating the path with halved maximum step. Endpoint agreement of
  two mostly identical partitions is not path-refinement evidence.
- Required correction: expose and enforce a per-run maximum-step cap; run the
  refined and return paths with `1/16` maximum, never merely initial, step.
- Required regression: assert every refined accepted/rejected attempt is at most
  half the coarse maximum and that the frozen report encodes the cap.

### M5-F004 — critical — content, anchor and continuation success invariants are forgeable

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `_state_id` at `nonlinear.py:37-55` omits grid coordinates, profile
  targets, source arrays and truth metadata. `FreeBoundaryState.__post_init__`
  and `ContinuationResult.__post_init__` do not revalidate decomposition,
  identity, completion or requested/final current equality. Continuation accepts
  a same-shaped foreign starting state, and bridge comparison does not check the
  state's forward ID or baseline currents. All four executable mutations in the
  attack table returned success.
- Violated requirement and impact: a physically different state can reuse a
  trusted ID, a partial path can claim completion, and bridge evidence can be
  attached across anchors. These are silent false-equilibrium paths.
- Required correction: content-address every physical/grid/source component;
  enforce immutable decomposition/finiteness/metadata; validate solver/start/
  parent compatibility; restrict anchor kind/current; require exact `s=1` and
  requested/final equality; bind bridge IDs and baseline currents.
- Required regression: repeat every mutation above and require construction or
  solve/output rejection with a stable failure status.

### M5-F005 — major — output permits unbridged success and cannot publish some failures

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `output.py:226-316` accepts a successful anchor with `bridge=None`
  and the public writer does not require invariant/bridge success or matching
  IDs. Conversely an invalid continuation contains NaNs and strict JSON writing
  raises instead of publishing the required machine-readable failure. M5 output
  also lacks the project-required solver version/content provenance.
- Violated requirement and impact: downstream users can receive a success bundle
  missing the evidence that makes an exact anchor meaningful, while malformed
  input can leave no atomic failure artifact.
- Required correction: require successful matching invariant and bridge for all
  successful M5 bundles, bind them to anchor/state IDs, encode invalid attempted
  values safely without relaxing strict JSON, and include solver/provenance IDs.
- Required regression: unbridged/mismatched/failed bridge writes must reject;
  invalid/nonfinite requests must atomically produce a loadable failure bundle.

### M5-F006 — major — physical closure values are hidden defaults rather than explicit request inputs

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `FreeBoundarySolver.__init__` supplies numeric defaults at
  `nonlinear.py:71-73`; the CLI never parses them, and
  `reference/inputs/free_boundary_anchor.json` omits them despite
  `INPUT_OUTPUT_SCHEMA.md` requiring `p_axis_hat`, boundary pressure and boundary
  `F` reference.
- Violated requirement and impact: two users can submit identical recorded
  inputs without seeing the physical closure that determines `a`, profile
  validity and later GEQDSK fields. This violates the no-hidden-physics rule.
- Required correction: make all three values mandatory explicit profile inputs
  to the CLI and solver construction; validate keys/types/signs and repeat them
  in result provenance.
- Required regression: missing/unknown/nonfinite/invalid profile inputs fail;
  the canonical request explicitly reproduces the same accepted values.

### M5-F007 — major — the LCFS box-margin gate is wrong on anisotropic grids

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `topology.py:124-131` takes the minimum physical distance and divides
  it by the smaller of `dR,dZ`. Correct cell margin is the minimum of each radial
  distance divided by `dR` and each vertical distance divided by `dZ`.
- Violated requirement and impact: a boundary fewer than four cells from the
  coarse-direction edge can be accepted, contaminating a supposed free-space
  solution with the numerical box.
- Required correction: normalize R and Z distances independently and gate their
  minimum.
- Required regression: use a strongly anisotropic rectangular grid whose radial
  margin is 3.95 cells and vertical margin is safely larger; require
  `domain_contact`.

### M5-F008 — major — the required failure/topology mutation matrix is not executable

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: the tests cover manufactured success, a NaN solve, mocked rejection,
  underflow, output overwrite and one slow positive path. They do not exercise
  domain contact, invalid profile, support/current gate mutation, no/multiple
  critical branches, conditioning, or validation failure termination, although
  these are explicit task done conditions.
- Violated requirement and impact: named statuses and stale-state guarantees can
  regress on precisely the paths that must never masquerade as success.
- Required correction: add a parameterized stable-status contract plus actual or
  controlled numerical mutations for each required defect class; assert no
  equilibrium payload and exact last-accepted semantics.
- Required regression: the new mutation suite itself is the evidence and must
  fail if a stable prefix collapses to generic success/non-convergence.

### M5-F009 — minor — symmetry projection is enabled from total-field cancellation alone

- Status: resolved at `a98141d`; see focused re-review below.
- Evidence: `nonlinear.py:135-146` checks only the baseline total flux, while
  `FREE_BOUNDARY_METHOD.md` says the frozen source and coil field are
  independently verified. Opposing asymmetric components could cancel at the
  anchor and become asymmetric after current changes.
- Violated requirement and impact: outside the canonical pair-symmetric case the
  solver could impose an unrequested Z symmetry. The current public domain is
  empty, limiting present impact, but the method claim is inaccurate.
- Required correction: require symmetry of the plasma field and every current-
  group response separately before enabling projection.
- Required regression: inject one asymmetric group whose baseline contribution
  cancels and require symmetry enforcement to remain false.

## Scope and baseline audit

- Next milestone was not started: the diff contains no M6 supported-domain,
  FreeGS, exact-GEQDSK qualification, browser/UI or deployment implementation.
- Frozen conventions/artifacts remain unchanged: no diff exists in original
  checksums, the qualified forward/reference solver, GEQDSK writer/reader or
  project dependencies. The only GEQDSK code change makes M5 rejection wording
  explicit.
- Dependency/provenance review: no dependency was added. Existing
  NumPy/SciPy/SymPy/Matplotlib usage stays project-local.

## Review verdict

**FAIL.** One Critical, seven Major and one Minor finding are open. M5 cannot be
accepted, merged, tagged or used to activate M6 until all blocking findings are
fixed with executable regressions and a detached focused re-review confirms the
original attacks no longer succeed.

## Focused re-review after repair

- Reviewed ref: `a98141d`, detached at
  `/tmp/openfusionlab-m5-rereview-a98141d` with no source edits or cache writes.
- Full non-slow M5 suite: `35 passed, 1 deselected in 47.83 s`.
- F001: actual nodal PDE current equals the target to machine precision; the
  independent boundary-moment route differs by only `5.10459e-9` relative.
- F002: the original 1.25 production-kernel mutation preserves cache/direct
  agreement but is detected as a `0.25` error by the Carlson oracle.
- F003: both frozen refined paths contain 16 attempts and have maximum step
  exactly `0.0625`.
- F004–F009: every original construction, identity, output, profile, anisotropic
  margin, named failure and symmetry attack is now an executable rejecting
  regression in `test_adversarial_regressions.py`.
- Canonical residuals are `6.85547e-9` nonlinear, `9.31397e-10` PDE,
  `1.53273e-9` independent Green and `4.77397e-16` cache/direct.
- Detached worktree status after review: clean.

**FOCUSED RE-REVIEW VERDICT: PASS.** All nine findings are resolved and no new
Critical/Major finding was found. This supersedes the blocking consequence of
the historical initial FAIL without erasing its evidence.
