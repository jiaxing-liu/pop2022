# OFL-SCI-001 — fix report

## Fix commit

Primary fix: `bd0a83d414037419548ea849793838c435d50496`.

Complete fix after the source-integrity follow-up:
`f4a9f20defe61c0fa6b397d0caca21053287df37`.

## Findings resolved

### F-001 — verdict under-gated critical claims

The verdict now has 28 explicit computed gates. Artifact integrity, analytic
derivatives, critical-point class/gradient, four-case geometry, triangularity
roots, Green variants, exact PF target, all convergence scans, polar/eta data,
COCOS/signs/profiles/PSIRZ, q-to-gfile, and the endpoint policy all control
`qualification_pass`. Ten bad-field mutations each prove that its corresponding
gate and final verdict become false. The Q endpoint method/index are loaded from
the configuration and frozen GEQDSK summary and checked against serialized QPSI.

### F-002 — geometry and PF target incomplete

All four raw analytic LCFS and matching contours now record closure, orientation,
area, axis containment, and independent flux error. Independently ray-traced 90%
surfaces add a geometry path not sourced from production outputs. The current
boundary is the raw MATLAB analytic contour, not production `lcfs.csv`.

Every legacy PF system now checks the gauge-invariant expected target. The
stored legacy matrix/current hits that target, while the high-accuracy direct
angular matrix is independently re-solved to the target. The separately recorded
drift from reusing ill-conditioned archived currents with a higher-accuracy
matrix is documented as D-023, not hidden.

### F-003 — convergence and far-field attacks absent

The audit independently recomputes source-grid, eta, matching-count, curve-count,
and epsilon changes from raw JSON rows, checks every row finite/full-rank, and
compares every value to the stored summary and criterion. Green evidence now
includes direct angular versus elliptic results, field/source exchange, Z
reflection, five epsilon values, a `Z=1000` small-m asymptotic, and finite output.

### F-004 — detached-worktree nondeterminism

Source display paths are derived lexically and no longer follow worktree symlinks
to absolute paths. The canonical g-file and three tracked evidence artifacts
have expected/actual SHA-256 gates. A regression relocates a source through a
symlink, and another regenerates the complete report and requires byte identity.
After a first re-review audit noted that this did not yet cover ignored raw
inputs, the fix was extended: all 32 paper, format, A/B/current, contour, polar,
and eta files actually read by the report are now resolved against
`reference/original_checksums.sha256` and control the final verdict.

### F-005 — overstated mutation evidence

The finite guard now compares finite and NaN candidates, identifies the exact
production regression that rejects a nonfinite RHS, and no longer calls a single
`isfinite(NaN)` expression an end-to-end mutation. The axis-q regression now
reverses both F and a consistent flux/Hessian orientation.

## Regression evidence

- Qualification suite: `26 passed in 4.63s`.
- Full suite after the complete fix: `254 passed in 57.63s`.
- Report regeneration: byte-for-byte identical.
- Original-source checksum manifest: passed.
- Canonical g-file SHA-256 unchanged:
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- `git diff --check`: passed.

## Re-review request

Review this exact fix commit from a new detached worktree. Re-run byte
determinism with raw directories as symlinks, mutate the final gates, independently
recompute convergence and PF targets, attack small-m and epsilon Green behavior,
and confirm the original/frozen hashes remain unchanged.
