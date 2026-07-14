# Current handoff

## Current milestone

Completed the frozen Stage 1/2/2.5 external GEQDSK compatibility and COCOS
review. Work stops here. Do not begin inverse/free-boundary, browser,
TypeScript, or WebAssembly work from this handoff.

## Branch and baseline

- Review branch: `codex/geqdsk-external-validation`.
- Frozen source branch: `codex/solovev-stage-1-2-2.5`.
- Frozen source commit:
  `6a9859698c6c5a0113638c946823cce4e8c9227d`.
- Local annotated tag: `stage-2.5-review-candidate` at the frozen source commit.
- External-validation implementation commit:
  `bc89b961b7b2924385e8a08ce3377c2dc35de639`.
- Original untracked POP paper/case directories remain authorised immutable
  inputs. They were not added, deleted, or modified.

## Completed

- Reconfirmed the frozen branch/HEAD, required documents, original-source
  checksums, canonical g-file hash, and initial 198-test baseline.
- Installed FreeQDSK 0.5.2 and eqdsk 0.8.0 as project-environment validation
  dependencies, not solver runtime dependencies.
- Compared all canonical scalars, profiles, PSIRZ, QPSI, LCFS, and limiter fields
  through both independent readers. All direct numerical differences are zero.
- Verified file R-fastest PSIRZ order with the non-square canonical grid, twelve
  asymmetric point checks, `psi_test(R,Z)=R+10 Z`, and a non-square external
  fixture.
- Completed FreeQDSK and eqdsk semantic write-back round-trips through the
  project reader without COCOS conversion, sign reversal, point-order change,
  boundary duplication, or invented limiter.
- Retained FreeQDSK 0.5.2's randomised `(NW,NH)=(69,175)` official fixture,
  source hash, provenance, and MIT license. Both direct-reader and project-
  writer round-trips pass.
- Derived the literal Fortran `E16.9` half-output-unit tolerance. Third-party
  writer changes stay below `5e-9` relative; byte equality is deliberately not
  used as a semantic criterion.
- Uniquely identified the frozen convention as COCOS 3 and tested eqdsk's
  conversion factors/default COCOS-11 behaviour.
- Added a deterministic machine report, external test marker, seven test files,
  COCOS documentation, external validation report, and updated limitations,
  discrepancies, README, and work log.
- Did not modify any scientific solver module, GEQDSK writer/reader, canonical
  physical field, or g-file.

## Tests

Frozen pre-branch suite:

```text
python -m pytest
```

Result: `198 passed in 52.49 s`.

External-only suite:

```text
python -m pytest -m external_geqdsk
```

Result: `13 passed, 198 deselected in 1.32 s`; no external test skipped.

Complete installed-environment suite:

```text
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python -m pytest
```

Result: `211 passed in 54.21 s`; no failures or skips.

Integrity:

```text
sha256sum -c --quiet reference/original_checksums.sha256
```

Result: exit status zero.

## Third-party tools

| Tool | Version | Validation API | COCOS option |
|---|---:|---|---|
| FreeQDSK | 0.5.2 | `freeqdsk.geqdsk.read/write` | raw `cocos=3`; sign support partial |
| eqdsk | 0.8.0 | `EQDSKInterface.from_file/write/identify` | `from_cocos=3,to_cocos=None` |
| fortranformat | 2.0.3 | transitive formatted-I/O dependency | N/A |

Python is 3.14.4 and NumPy is 2.5.1. Packages came from PyPI and are pinned in
the optional `external-geqdsk` dependency group.

## External reader results

- FreeQDSK: PASS, every requested field parsed, maximum direct difference zero.
- eqdsk: PASS, every requested field parsed, maximum direct difference zero.
- Both native APIs expose PSIRZ as `(R,Z)=(65,67)`; the project exposes the
  same values as `(Z,R)=(67,65)`.
- Third-party writer round-trip largest absolute change: `5.00e-6` in CURRENT.
- Third-party writer round-trip largest relative change: `4.93e-9` in PSIRZ.
- Counts remain `NW=65`, `NH=67`, `NBBBS=722`, `LIMITR=0`.

## External fixture

- Path: `reference/external/freeqdsk-0.5.2/test_2.geqdsk`.
- SHA-256:
  `ed1b332fe2073f7ee8b63ea680904eab55901418de0f5e521c59bd0c12a86abd`.
- Grid: `NW=69`, `NH=175`; boundary/limiter counts `501/500`.
- FreeQDSK, eqdsk, project reader, and project-writer round-trips all agree.
- Data are randomised and must never be used for physics.

## COCOS status

Canonical convention: **COCOS 3**.

- right-handed `(R,phi,Z)`, `phi` counter-clockwise from `+Z`;
- `psi=Phi_p/(2*pi)` in Wb/rad, `e_Bp=0`;
- `B_R=-psi_Z/R`, `B_Z=+psi_R/R`, `sigma_Bp=-1`;
- `CURRENT<0`, `BCENTR>0`, `FPOL>0`, `SIBRY>SIMAG`, `QPSI>0`;
- `sigma_(R,phi,Z)=+1`, `sigma_(rho,theta,phi)=-1`;
- no unexplained sign or `2*pi` factor.

eqdsk's default target is COCOS 11, so raw tests explicitly use
`to_cocos=None`. FreeQDSK is not used as the COCOS conversion authority.

## GEQDSK status

- Canonical file: `output/symmetric_baseline/gfile`.
- SHA-256 remains
  `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
- The project GEQDSK writer and reader were not modified.
- External-format compatibility blocker: resolved.
- Final assessment: **PASS_WITH_LIMITATIONS**.
- `production_ready=false` remains conservative because the exact X-point Q
  value is not directly integrated.

## QPSI status

- Both external readers preserve the complete positive QPSI array exactly.
- Internal physical validation remains unchanged: axis value
  `10.129329002311723`, direct integration through index 63, and index 64 holds
  the last interior value `19.817469818985213`.
- External parsers validate file semantics, not the mathematical X-point limit.
  This is the only reason for `PASS_WITH_LIMITATIONS` rather than PASS.

## Discrepancies and decisions

- D-020 records the compatible Python/Fortran `E16.9` mantissa spellings and
  derived serialization tolerance.
- D-021 records FreeQDSK's partial COCOS support and eqdsk's default COCOS-11
  conversion.
- Both are resolved by explicit validation policy; neither changes physics.
- `docs/DECISIONS_NEEDED.md` contains no required human decision. COCOS 3 is
  uniquely established.

## Key files

- `docs/EXTERNAL_GEQDSK_VALIDATION.md`
- `docs/COCOS_CONVENTION.md`
- `reference/expected_outputs/external_geqdsk_validation.json`
- `reference/external/freeqdsk-0.5.2/`
- `scripts/validate_external_geqdsk.py`
- `tests/geqdsk/test_*compatibility.py` and external validation tests
- `docs/GEQDSK_VALIDATION.md`, `docs/GEQDSK_LIMITATIONS.md`

## Do not change

- Frozen normalization, COCOS 3, psi/F/q/Ip/B0 signs, and single-`2*pi`
  convention.
- Original reference code/data and canonical g-file.
- Validated scientific core or expected outputs without a documented new review.

## Remaining limitation

The exact separatrix/X-point Q limit is not independently resolved. The current
last-interior hold is explicit, tested, and externally transport-compatible, but
it remains a production qualification limitation rather than a hidden value.

## Next recommended milestone

Independent read-only scientific review of the frozen equilibrium and Q-boundary
policy. After that review, obtain explicit approval before any PF-current-change
inverse LCFS milestone. Browser, TypeScript, and WebAssembly development remains
later and was not started here.
