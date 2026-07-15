# OFL-FB-005 — adversarial review

## Review identity

- Reviewer: Codex, independent falsification pass.
- Initial detached base: `5eec75f` at `/tmp/openfusionlab-m6-review`.
- Repair re-review ref: `4c2cb5ea968a6c5c8383a582ca64ad94fb651c31` at
  `/tmp/openfusionlab-m6-export-rereview-4c`.
- Mode: read-only detached worktree; source and tests were not edited during
  the re-review.

## Attack surface

The review attacked M6 grid-transfer evidence, current-domain representation
roundoff, report/checkpoint lineage, exact-state GEQDSK origin, COCOS/PSIRZ
meaning, and production-export authorization.  It deliberately did not alter
the frozen physical signs, normalization, COCOS 3 or the Stage-2.5 artifact.

## Finding

### M6-F010 — Major — production GEQDSK authorization could be forged in memory

The original production writer accepted a caller-provided
`SupportedCurrentDomain` whose two export booleans had been set to true.  A
local-only certificate could be cloned with those flags flipped and produce
metadata claiming `qualified_exact`; report/third-party status was not verified
at the write boundary.  This was a release/provenance bypass, not a changed
physics result.

## Required repair

Require a persisted export certificate, M6 report and external validation
artifact for every production write.  Reload and compare the certificate; bind
byte SHA-256, model/anchor/currents/scales/radius/commit and required mesh gate;
require validation-only two-reader PASS evidence that identifies frozen COCOS 3;
record all evidence hashes in metadata.  Add attacks for missing evidence and a
local-only certificate with export flags changed in memory.

## Re-review command and result

```text
PYTHONDONTWRITEBYTECODE=1 \
  /home/cloud/software/openfusionlab/equilibrium/.venv/bin/python -m pytest -q \
  -p no:cacheprovider \
  tests/free_boundary/test_grid_compare.py \
  tests/free_boundary/test_m6_qualification_report.py \
  tests/free_boundary/test_supported_domain.py \
  tests/geqdsk/test_m6_exact_validation_artifact.py \
  tests/geqdsk/test_m6_export_certificate.py \
  tests/geqdsk/test_free_boundary_exact.py
```

Result: `18 passed in 64.86s`.  The detached worktree was clean.  No open
Critical/Major finding remains within M6's declared domain and limitations.
