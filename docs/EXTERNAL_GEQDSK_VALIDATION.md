# External GEQDSK validation

## Result

External compatibility result: **PASS_WITH_LIMITATIONS**.

Both independent third-party readers parse the canonical g-file, all semantic
fields agree with the project reader, both third-party writers round-trip back
through the project reader, a known FreeQDSK fixture passes in both directions,
and COCOS 3 is uniquely identified.  No PSIRZ transpose, sign conflict, or
`2*pi` difference was found.  The limitation is the already documented QPSI
boundary treatment at an exact X-point; third-party parsing does not constitute
an independent physical derivation of that boundary value.

Machine-readable evidence is frozen in
`reference/expected_outputs/external_geqdsk_validation.json`.

## Protected baseline

| Item | Frozen result |
|---|---|
| source branch | `codex/solovev-stage-1-2-2.5` |
| source commit | `6a9859698c6c5a0113638c946823cce4e8c9227d` |
| review branch | `codex/geqdsk-external-validation` |
| annotated tag | `stage-2.5-review-candidate` at the source commit |
| initial complete tests | `198 passed in 52.49 s` |
| original checksums | all passed |
| canonical g-file | `output/symmetric_baseline/gfile` |
| canonical SHA-256 | `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

The original untracked POP paper/case directories were explicitly authorised as
read-only baseline material.  No tracked source modification existed at branch
creation.  The scientific solver, GEQDSK model, writer, reader, physical fields,
and canonical g-file were not changed in this review.

## Tools and environment

| Component | Version / API |
|---|---|
| Python | `3.14.4` |
| NumPy | `2.5.1` |
| FreeQDSK | `0.5.2`; `freeqdsk.geqdsk.read/write` |
| eqdsk | `0.8.0`; `EQDSKInterface.from_file/write/identify/to_cocos` |
| fortranformat | `2.0.3` (third-party transitive dependency) |
| installation source | PyPI |

Actual installation command:

```text
python -m pip install freeqdsk==0.5.2 eqdsk==0.8.0
```

They are pinned in the `external-geqdsk` optional dependency group and are not
runtime dependencies of `solver.reference` or `solver.geqdsk`.

## E16.9 tolerance

A literal Fortran `E16.9` record uses the default `0.dddddddddE+ee` scale and
therefore retains nine significant decimal digits.  For nonzero `x`, half one
output unit is

```text
atol(x) = 0.5 * 10**(floor(log10(abs(x))) - 8)
```

One binary64 spacing is added only for decimal parsing.  The conservative
relative bound is `5e-9`; integer counts and array shapes must agree exactly.
This bound is field-value dependent, rather than a single permissive absolute
tolerance.  Direct readers consume the same decimal records and in fact agree
bit-for-bit.  The bound becomes visible in third-party writer round-trips.

## Canonical field comparison

FreeQDSK was called with `cocos=3`; eqdsk was called with `no_cocos=True` so
neither tool converted fields during this raw comparison.  `FQ` and `EQ` columns
show `maximum absolute difference / maximum relative difference`.  Both tools
have the same zero differences.

| Field | Project shape | FQ max abs/rel | EQ max abs/rel | maximum E16.9 atol | Result |
|---|---:|---:|---:|---:|---|
| NW | scalar | `0 / 0` | `0 / 0` | `0` | PASS |
| NH | scalar | `0 / 0` | `0 / 0` | `0` | PASS |
| RDIM | scalar | `0 / 0` | `0 / 0` | `5.00e-10` | PASS |
| ZDIM | scalar | `0 / 0` | `0 / 0` | `5.00e-10` | PASS |
| RCENTR | scalar | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| RLEFT | scalar | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| ZMID | scalar | `0 / 0` | `0 / 0` | zero exact | PASS |
| RMAXIS | scalar | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| ZMAXIS | scalar | `0 / 0` | `0 / 0` | zero exact | PASS |
| SIMAG | scalar | `0 / 0` | `0 / 0` | zero exact | PASS |
| SIBRY | scalar | `0 / 0` | `0 / 0` | `5.00e-13` | PASS |
| BCENTR | scalar | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| CURRENT | scalar | `0 / 0` | `0 / 0` | `5.00e-6` | PASS |
| FPOL | `65` | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| PRES | `65` | `0 / 0` | `0 / 0` | `5.00e-6` | PASS |
| FFPRIM | `65` | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| PPRIME | `65` | `0 / 0` | `0 / 0` | `5.00e-3` | PASS |
| PSIRZ | `67x65 (Z,R)` | `0 / 0` | `0 / 0` | `5.00e-12` | PASS |
| QPSI | `65` | `0 / 0` | `0 / 0` | `5.00e-8` | PASS |
| NBBBS | scalar | `0 / 0` | `0 / 0` | `0` | PASS |
| LIMITR | scalar | `0 / 0` | `0 / 0` | `0` | PASS |
| RBBBS | `722` | `0 / 0` | `0 / 0` | `5.00e-9` | PASS |
| ZBBBS | `722` | `0 / 0` | `0 / 0` | `5.00e-10` | PASS |
| RLIM | `0` | `0 / 0` | `0 / 0` | `0` | PASS |
| ZLIM | `0` | `0 / 0` | `0 / 0` | `0` | PASS |

## PSIRZ order

The file sequence is

```text
((psirz(i,j), i=1,nw), j=1,nh)
```

so R varies fastest.  The representations are:

| Consumer | Native/API shape |
|---|---|
| file sequence | R-fastest flat records |
| project | `(NH,NW)=(67,65)` = `(Z,R)` |
| FreeQDSK | `(NW,NH)=(65,67)` = `(R,Z)` |
| eqdsk | `(NW,NH)=(65,67)` = `(R,Z)` |

The two external adapters transpose exactly once at their API boundary.  Ten of
the twelve frozen asymmetric spot checks are:

| Z index | R index | project | FreeQDSK | eqdsk |
|---:|---:|---:|---:|---:|
| 0 | 0 | `-1.407118400e-3` | same | same |
| 0 | 64 | `6.752303804e-3` | same | same |
| 1 | 3 | `-8.371233758e-4` | same | same |
| 5 | 47 | `4.563918891e-3` | same | same |
| 11 | 7 | `8.219198141e-4` | same | same |
| 19 | 52 | `2.358628545e-3` | same | same |
| 27 | 16 | `9.507146776e-4` | same | same |
| 38 | 43 | `6.767608391e-4` | same | same |
| 49 | 9 | `1.274129496e-3` | same | same |
| 57 | 60 | `4.156933443e-3` | same | same |

A separate `NW=11`, `NH=7` manufactured file uses
`psi_test(R,Z)=R+10 Z`.  Both readers pass ten non-symmetric point checks within
the derived serialization bound.  A transpose fails these checks.  The
FreeQDSK fixture adds an independent `NW=69`, `NH=175` non-square test.

## COCOS and signs

The full derivation is in `docs/COCOS_CONVENTION.md`.  With the frozen
right-handed coordinate direction and Wb/rad flux unit, eqdsk uniquely returns
COCOS 3.  Raw third-party reads preserve:

- `SIMAG=0 < SIBRY`;
- `CURRENT<0`;
- `BCENTR>0` and `FPOL>0`;
- `QPSI>0`;
- `PPRIME<0`, `FFPRIM>0`;
- the single `psi=Phi_p/(2*pi)` convention.

No sign or `2*pi` repair was performed.  The eqdsk default output COCOS is 11,
so every raw validation explicitly uses `to_cocos=None`; a regression test
proves that omitting it performs the documented conversion.

## Third-party writer round-trip

Pipeline:

```text
project writer gfile -> third-party reader -> third-party writer -> project reader
```

| Writer | Semantic fields | largest absolute change | largest relative change | COCOS change | boundary endpoint | limiter |
|---|---|---:|---:|---|---|---:|
| FreeQDSK 0.5.2 | all PASS | `5.00e-6` (CURRENT) | `4.93e-9` (PSIRZ) | none | no duplicate | 0 |
| eqdsk 0.8.0 | all PASS | `5.00e-6` (CURRENT) | `4.93e-9` (PSIRZ) | none | no duplicate | 0 |

Both tools rewrite the header, and their literal Fortran output uses nine
significant digits.  Byte hashes therefore differ from the canonical file and
are not compatibility criteria.  The frozen machine report hashes only each
third-party file's numeric body because eqdsk intentionally places the current
date in its header.  Neither tool reversed psi, q, F, current, boundary order,
or R/Z order.

## External known fixture

The retained fixture is FreeQDSK 0.5.2's own
`tests/data/geqdsk/test_2.geqdsk`:

- SHA-256: `ed1b332fe2073f7ee8b63ea680904eab55901418de0f5e521c59bd0c12a86abd`;
- grid: `NW=69`, `NH=175`;
- boundary/limiter counts: `501/500`;
- provenance and MIT license retained under
  `reference/external/freeqdsk-0.5.2/`;
- explicitly randomised and unsuitable for physics.

Results:

| Pipeline | Result |
|---|---|
| fixture -> FreeQDSK / project reader | all fields exact, PASS |
| fixture -> eqdsk / project reader | all fields exact, PASS |
| fixture -> project reader/writer -> FreeQDSK | all fields PASS |
| fixture -> project reader/writer -> eqdsk | all fields PASS |

The fixture's COCOS is not inferred because its data are randomised.  It is used
only to test external format semantics and array order.

## Reproduction and tests

Generate the frozen JSON evidence:

```bash
python scripts/validate_external_geqdsk.py \
  --gfile output/symmetric_baseline/gfile \
  --external-fixture reference/external/freeqdsk-0.5.2/test_2.geqdsk \
  --output reference/expected_outputs/external_geqdsk_validation.json
```

Core tests without optional readers:

```bash
python -m pytest -m 'not external_geqdsk'
```

External compatibility tests, which must run rather than skip in this review
environment:

```bash
python -m pytest -m external_geqdsk
```

Result: `13 passed, 198 deselected in 1.32 s`; no external test skipped.

Complete installed-environment suite:

```bash
python -m pytest
```

Result: `211 passed in 54.21 s`; no failures or skips.  The frozen original-file
checksum command also exits zero.

## Release assessment

There are no Critical or Major external-format findings.  The previous missing-
third-party-parser release blocker is resolved.  Overall status remains
`production_ready=false` and **PASS_WITH_LIMITATIONS**, because the final QPSI
element is still the documented last-interior hold at an exact separatrix/X
point, and third-party readers validate its transport rather than its physical
derivation.  No reader, writer, g-file, physical convention, or scientific-core
change was needed.
