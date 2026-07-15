# M6 adversarial review and repair record

## Review method

The implementation was reviewed read-only in a detached worktree at commit
`5eec75f`.  The review treated report JSON, domain JSON, flags, metadata, and
writer entry points as hostile caller-controlled inputs.  It re-ran focused
M6/grid/domain/exact-GEQDSK tests and attempted to turn a local-only certificate
into a production export by cloning it in memory.

## Finding F010 — Major: export authorization was boolean-only

`write_free_boundary_geqdsk_outputs` previously accepted an arbitrary
`SupportedCurrentDomain` object with `production_ready=true` and
`exact_geqdsk_qualified=true`.  It copied those booleans into an output marked
`qualified_exact`, while its metadata asserted third-party validation based only
on an unverified report field.  A local-only certificate could therefore be
cloned with its flags changed and passed to the API.  No physics array, sign,
COCOS or 2π convention was altered by the attack; this was a provenance and
release-gating defect.

## Repair

The production API now requires `domain_certificate_path`,
`qualification_report_path`, and `external_validation_path`.  It reloads the
certificate and rejects any object whose complete mapping differs; before
serializing it then verifies:

- byte SHA-256 of the report equals the domain's report hash;
- M6/model/success/required mesh gate/commit and exact/forward anchor match;
- baseline currents, group scales and domain radius match exactly;
- the external artifact is explicitly validation-only, passed, report/commit
  bound, and attached to the exact local-only predecessor certificate;
- FreeQDSK and eqdsk compatibility passed and the frozen signs identify COCOS 3;
- the export-enabled certificate ID is exactly the successor tested by the
  validation artifact.

The writer stores the two evidence paths and SHA-256 values in the production
metadata.  The deterministic promotion utility retains the local-only source at
`supported_current_domain_local_only.json` and creates the export-enabled
successor only after those checks pass.

## Regression and re-review evidence

`tests/geqdsk/test_free_boundary_exact.py` now includes attack cases for a
missing report and a local-only certificate cloned with export flags flipped.
Both are rejected before a gfile is written.  `tests/geqdsk/test_m6_export_certificate.py` independently rebuilds
the published successor from the local certificate/report/validation artifacts.

Focused re-review command:

```text
/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python -m pytest -q \
  tests/free_boundary/test_grid_compare.py \
  tests/free_boundary/test_m6_qualification_report.py \
  tests/free_boundary/test_supported_domain.py \
  tests/geqdsk/test_m6_exact_validation_artifact.py \
  tests/geqdsk/test_m6_export_certificate.py \
  tests/geqdsk/test_free_boundary_exact.py
```

The required nonzero endpoint was then exported through the repaired production
writer.  Its gfile SHA-256 is
`170b07e529b049914503b80b3b85fe3053653346dcf8ae7ae03b285b3ca52297`; metadata
is `qualified_exact`, `production_ready=true`, COCOS 3, and binds both evidence
hashes.  The previously executed two independent reader/writer checks remain
valid because the byte-identical gfile is re-used.

## Disposition

F010 is fixed.  The review found no reason to change physical signs,
normalization, COCOS, 2π convention, solver equations, or the frozen Stage-2.5
artifact.  M6 acceptance remains limited to its published local domain and
does not close the known high-resolution or X-point-q limitations.
