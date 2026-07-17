# Target-design GEQDSK physical inputs

## Status

Target-shape design may optionally create an internally validated, fixed-
boundary experimental GEQDSK. It is not the certificate-bound exact-current
export and remains `production_ready=false` and
`geqdsk_export_allowed=false`.

All physical choices are explicit. The browser submits compact request version
`1.0.0`; the sole Python Kernel resolves it into the complete Stage-2.5
configuration, builds the file, returns every resolved quantity and publishes
the gfile, metadata and component NPZ atomically.

## Mode A: reference field

The user supplies:

- reference major radius `R0` in metres;
- positive reference magnetic field `B_ref` in tesla;
- `RCENTR/R0` and `BCENTR/B_ref`;
- pressure reference, output grid and optional limiter.

The solved normalized current determines the physical `CURRENT` through the
frozen scale

`I_scale = R0 B_ref / mu0`, `Ip = Ip_hat I_scale`.

No current value is copied from a form into GEQDSK.

## Mode B: target plasma current

The user supplies `R0` and a signed target plasma current. Its sign must equal
the solved normalized-current sign. The Kernel derives

`B_ref = mu0 Ip_target / (R0 Ip_hat)`.

The derived field must remain inside the published capability range and must be
positive. The resolved configuration is then built normally. The output
displays requested current, calculated integrated current, relative difference,
derived `B_ref`, all conversion scales and the final `CURRENT`. This is a scale
selection, not a current override or a new equilibrium solve.

## Profiles, grid and limiter

Solov'ev `a` and `b` determine derivatives, not absolute pressure or F.
Therefore pressure reference surface/value/policy is explicit. The frozen
positive F branch uses boundary `F = RCENTR * BCENTR`; COCOS and field/current
signs are not editable.

GEQDSK bounds are entered in normalized coordinates and resolved with `R0`.
`NR/NZ` become `NW/NH`; non-square grids are supported and PSIRZ is serialized
with R varying fastest. Limiter choices are either no limiter (`LIMITR=0`) or
three or more explicit normalized points. The computation rectangle is never
presented as a physical limiter.

## Output and validation

The result view exposes:

- submitted mode and requested values;
- derived/resolved SI configuration and SHA-256 identities;
- length, field, flux, pressure, current-density and current scales;
- `RCENTR`, `BCENTR`, `SIMAG`, `SIBRY`, `CURRENT`, grid and limiter;
- PF current groups in amperes, both on the result page and in
  `forward/coil_currents.csv` alongside normalized currents;
- build, current, profile, boundary, QPSI, reader round-trip and external-
  compatibility diagnostics;
- all integrity-bound artifacts.

Publication is fail-atomic. Invalid sign, range, pressure/F profile, Q result,
file order, reader round-trip, provenance or missing artifact produces a failed
job with no newly published equilibrium or download.
