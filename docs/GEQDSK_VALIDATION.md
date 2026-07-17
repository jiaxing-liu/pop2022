# GEQDSK validation

## Validated reference export

The canonical Stage 2.5 export is generated from
`output/symmetric_baseline/result.json` with the explicit configuration
`reference/inputs/geqdsk_physical_scale.json`:

```text
python -m solver.geqdsk.cli export \
  --result output/symmetric_baseline/result.json \
  --config reference/inputs/geqdsk_physical_scale.json \
  --output output/symmetric_baseline/gfile
```

The command first verifies the saved normalized input SHA-256, reruns the full
forward equilibrium, and compares coefficients and PF currents with the saved
Stage-2 result. It then builds and validates physical fields. The accepted run
completed in `39.70 s` wall time (`27.09 s` inside the physical build) and has
g-file SHA-256:

```text
878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

The stable numerical summary is frozen in
`reference/expected_outputs/symmetric_baseline_geqdsk_summary.json`.

## Explicit scales and fields

| Quantity | Value |
|---|---:|
| `R_ref` | `1.7 m` |
| `B_ref` | `3.2 T` |
| flux scale | `9.248 Wb/rad` |
| pressure scale | `8.148733087e6 Pa` |
| F scale | `5.44 m T` |
| current scale | `4.329014453e6 A` |
| `NW, NH` | `65, 67` |
| grid | `R=[1.53,1.87] m`, `Z=[-0.17,0.17] m` |
| axis | `(1.7,0.0) m` |
| `SIMAG` | `0 Wb/rad` |
| `SIBRY` | `9.508602309906528e-4 Wb/rad` |
| `BCENTR` | `+3.2 T` |
| `CURRENT` | `-6030.577904881337 A` |
| `NBBBS` | `722` |
| `LIMITR` | `0` |

The negative current is not a sign correction: the normalized source integral is
`-1.393060238262845e-3`, and the explicit configuration asserts current sign
`-1`. Direct SI quadrature equals converted normalized current exactly at stored
precision. The independent analytic Ampere-loop result is
`-6029.578861516139 A`, a `1.656629565e-4` relative difference.

## Flux and boundary checks

The physical constructor recomputes all three components on the non-square
GEQDSK grid. `PSIRZ` is total flux only, while the NPZ sidecar retains plasma,
coil, total, and analytic fields separately.

| Check | Result |
|---|---:|
| decomposition `total-(plasma+coil)` | exactly `0` |
| axis total-flux error/span | `5.94357e-6` |
| direct LCFS max error/span | `3.06012e-3` |
| post-read bilinear boundary error/span | `3.24186e-3` |
| interior total/analytic max error/span | `9.91318e-4` |
| boundary signed area | `2.284053471e-2 m2` |
| boundary contains axis | yes |
| boundary orientation | counter-clockwise |

The LCFS duplicate terminal point is removed. Every boundary radius is physical
meters. No limiter was supplied, so the file correctly uses `LIMITR=0`; the
rectangular computation box is not exported as device hardware.

## Profiles and QPSI

Pressure is explicitly anchored to zero at the boundary. F is explicitly
anchored to `RCENTR*BCENTR=5.44 m T` at the boundary on the positive branch.
The exported ranges are:

- `PRES = 0 ... 1005.403057 Pa`;
- `FPOL = 5.439440642 ... 5.44 m T`;
- `QPSI = 10.129329 ... 19.81746982`.

Before text formatting, relative derivative reconstruction errors are
`7.49e-15` for pressure and `8.73e-11` for F. After `e16.9` quantization,
finite-differencing FPOL amplifies its rounding to `1.11656e-4` relative in
FFPRIM. The conservative edge-stencil bound derived from field width and flux
spacing is `2.40288e-4`, so the parsed file passes without relaxing the original
physical-array gate. A deliberately inconsistent FFPRIM remains a failing test.

Q validation status is `success_with_warnings`:

- axis Hessian limit: `10.129329002311723`;
- last directly integrated index: `63` of `0...64`;
- boundary held value: `19.817469818985213`;
- maximum arclength/field-line difference: `6.00781e-4` relative;
- maximum ray/marching difference: `3.63164e-5` relative;
- axis/first-interior difference: `3.30564e-3` relative;
- maximum adjacent jump: `8.47155e-2`.

Index 64 is explicitly `hold_last_valid`; it is not an integral through the X
point and is not a zero or fabricated profile.

## Format, order, and round-trip

Validation command:

```text
python -m solver.geqdsk.cli validate output/symmetric_baseline/gfile
```

Results:

- production reader: passed;
- independent fixed-width parser that shares no reader tokenization: passed;
- first line `6a8,3i4`: passed;
- floats `5e16.9`: passed;
- counts `2i5`: passed;
- `NW != NH`: passed (`65 != 67`);
- R-fastest PSIRZ order: passed;
- writer/reader all-field round-trip: passed;
- maximum absolute round-trip change: `2.18736e-4`, occurring in a large
  dimensional scalar and within `e16.9` relative precision;
- independent parser PSIRZ maximum difference from the preformatted array:
  `4.99870e-13`.

The independent method proves the project writer is not validated solely by its
own production reader. A maintained third-party parser and externally known
g-file sample were not present in the supplied project, so external ecosystem
compatibility remains separately marked unavailable.

## External compatibility review

The follow-up review exercises the unchanged canonical file with FreeQDSK 0.5.2
and eqdsk 0.8.0. Both parse every scalar, profile, PSIRZ value, boundary point,
and empty limiter identically to the project reader. Both third-party writers
round-trip all semantic fields within the value-dependent half-unit bound of a
literal Fortran `E16.9` record.

The project `(Z,R)=(67,65)` PSIRZ array maps to both external APIs' native
`(R,Z)=(65,67)` representation without transposition error. Twelve canonical
spot checks, an independent `psi_test=R+10 Z` file, and FreeQDSK's official
non-square `(69,175)` fixture pass. The external fixture also passes
project-reader/writer -> both-third-party-reader round-trips.

The frozen right-handed coordinates, Wb/rad unit, negative CURRENT, positive
BCENTR/FPOL/QPSI, and increasing axis-to-boundary flux uniquely identify COCOS
3 with eqdsk. Raw comparisons explicitly disable eqdsk's default conversion to
COCOS 11. No sign or `2*pi` change was made.

Complete field tables, package versions, API calls, round-trip behaviour,
fixture provenance, and commands are in `EXTERNAL_GEQDSK_VALIDATION.md`; the
derivation is in `COCOS_CONVENTION.md`.

## Target-design experimental exports

The target-shape service can attach the same generic Stage-2.5 output to any of
the four trusted forward presets when the user explicitly requests it. The
complete demonstration configuration is tracked at
`reference/inputs/target_design_geqdsk_physical_scale.json`, published by the
service capability and bound to the compact request by its canonical SHA-256.
The default is off; no browser or server code invents an SI scale.

All four real presets passed build, project writer/reader round-trip, independent
fixed-width and non-square R-fastest checks in 199.95 seconds total. The
asymmetric preset also passed semantic comparison with FreeQDSK 0.5.2 and eqdsk
0.8.0. Each artifact set contains `gfile`, `gfile.metadata.json` and
`gfile.components.npz`; metadata reports `production_ready=false` and the
forward response retains `geqdsk_export_allowed=false`. A failed optional build
publishes neither result data nor an artifact directory.

## Status

External format compatibility now passes and the canonical g-file hash remains
`878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5`.
Overall assessment is **PASS_WITH_LIMITATIONS**, `production_ready=false`: the
last QPSI element remains the explicitly documented last-interior hold rather
than a direct integral through the exact X-point separatrix. Third-party tools
validate that value's format and transport, not its independent physics.
