# M6 exact-state GEQDSK validation

## Scope

This record concerns a newly re-equilibrated, nonzero PF-current state, not the
frozen Stage-2.5 analytic-forward gfile.  The state is the certified local
endpoint obtained by decreasing `PF4_pair` by one radius-0.02 domain component:

- exact state ID:
  `f247ca9af13415531242a5c4a43dd6f4a41118ebf7e6a6173e5aefebd56f03d2`;
- current-domain norm: `0.020000001062644254` (inside after the documented
  subtraction/representation bound);
- local certificate ID:
  `6ce4ab281b86e8c78551740c71809765434d313a3e655e2dd9c78fa81a3b1ce8`;
- export-enabled successor certificate ID:
  `de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e`;
- validation gfile SHA-256:
  `170b07e529b049914503b80b3b85fe3053653346dcf8ae7ae03b285b3ca52297`.

Frozen artifacts are in
`reference/expected_outputs/free_boundary_m6_geqdsk_validation/`.  They are
explicitly `validation_only=true` and `production_ready=false`; the local domain
certificate is retained at
`reference/expected_outputs/supported_current_domain_local_only.json`.  The
reviewed successor at `supported_current_domain.json` is export-enabled only
because it is mechanically bound to this validation artifact and the passed M6
report.

## Exact-state builder checks

The builder consumes the actual nonlinear state's plasma field, coil field,
total field, source, LCFS, magnetic axis, saddle, `a`, `b`, signed current and
profiles.  It does not substitute the Stage-2.5 forward analytic field.

| Check | Result |
|---|---:|
| build status | `qualified_exact` (validation build) |
| LCFS maximum relative flux error | `2.983692389830482e-11` |
| independent Ampere current relative error | `8.634941290613465e-10` |
| PSIRZ internal order | `(Z,R)`; file order R-fastest |
| q status | `success_with_warnings` |
| q axis / boundary | `10.12585452458706` / `19.578927770678348` |

The q boundary value is explicitly held from the final strictly interior surface;
the X-point separatrix itself is not directly integrated.  That is the reason
the third-party validation grade below is `PASS_WITH_LIMITATIONS`, rather than
an unconditional production claim.

## Third-party compatibility

`scripts/validate_m6_exact_geqdsk.py` directly calls installed FreeQDSK and
eqdsk packages; no third-party reader implementation is copied into this
project.  It checks literal `E16.9` serialization using the field-wise derived
half-output-unit tolerance and performs both third-party writer round trips.

| Verification | Result |
|---|---|
| project reader → generated gfile | pass |
| FreeQDSK 0.5.2 direct read | pass |
| eqdsk 0.8.0 direct read | pass |
| FreeQDSK writer → project reader semantic comparison | pass |
| eqdsk writer → project reader semantic comparison | pass |
| external FreeQDSK non-square fixture in both directions | pass |
| asymmetric `PSIRZ` order fixture | pass |
| eqdsk COCOS identification with frozen orientation/units | uniquely COCOS 3 |

The sign combination remains `SIMAG < SIBRY`, negative `CURRENT`, positive
`BCENTR`/`FPOL`/`QPSI`, with `psi=Phi_p/(2π)` and no additional `2π` factor.

## Reproduction

```text
/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python \
  scripts/validate_m6_exact_geqdsk.py \
  --output reference/expected_outputs/free_boundary_m6_geqdsk_validation
```

The command intentionally uses only an in-memory export-enabled clone of the
local-only certificate.  It is not itself a production export.

After that evidence has passed, promote the content-addressed successor and
write an actual production artifact as follows:

```text
/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python \
  scripts/finalize_m6_exact_export_domain.py

/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python \
  scripts/export_m6_exact_geqdsk.py
```

The production writer requires the persisted export certificate plus **both**
JSON evidence paths explicitly.  Before every write it reloads and compares the
complete certificate, then verifies the report byte SHA-256, M6 model/anchor/current-scale/radius
identity, report commit and mandatory mesh gate; it also verifies the
local-only predecessor certificate, external reader PASS status, and COCOS 3
inside the validation artifact.  It records both evidence hashes in the
metadata sidecar.  A caller cannot obtain a `qualified_exact` output merely by
changing `production_ready` or `exact_geqdsk_qualified` on an in-memory object:
the unmodified persisted certificate must match it exactly.

The resulting production gfile for the endpoint above has the same deterministic
SHA-256 (`170b07e…52297`) as the independently externally-read validation
gfile, and its metadata reports `qualified_exact`, `production_ready=true`, the
export certificate ID, and both evidence SHA-256 values.
