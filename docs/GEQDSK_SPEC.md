# GEQDSK specification

## Authority and scope

The file contract is taken directly from the supplied two-page
`g_eqdsk_format.pdf`. The implementation is intentionally a classic plain
GEQDSK file with no private metadata records. Validation status, physical-scale
inputs, Q method, warnings, and solver provenance belong in a JSON sidecar.

The format note declares a right-handed cylindrical `(R, phi, Z)` system and
uses poloidal flux in Wb/rad. This agrees with the frozen project definition
`psi = R A_phi = Phi_p/(2*pi)`.

## Record order

The exact logical order is:

1. `(6a8,3i4)`: six eight-character label fields, `IDUM`, `NW`, `NH`;
2. `(5e16.9)`: `RDIM, ZDIM, RCENTR, RLEFT, ZMID`;
3. `(5e16.9)`: `RMAXIS, ZMAXIS, SIMAG, SIBRY, BCENTR`;
4. `(5e16.9)`: `CURRENT, SIMAG, 0, RMAXIS, 0`;
5. `(5e16.9)`: `ZMAXIS, 0, SIBRY, 0, 0`;
6. `FPOL(NW)`;
7. `PRES(NW)`;
8. `FFPRIM(NW)`;
9. `PPRIME(NW)`;
10. `PSIRZ(NW,NH)`;
11. `QPSI(NW)`;
12. `(2i5)`: `NBBBS, LIMITR`;
13. interleaved `(RBBBS(i), ZBBBS(i), i=1,NBBBS)`;
14. interleaved `(RLIM(i), ZLIM(i), i=1,LIMITR)`.

The repeated scalar fields are written from the same in-memory values and the
reader rejects inconsistent repeats. Dummy values are zero.

## Text formatting

- The first line is 60 characters before its newline: 48 label characters and
  three four-column integers.
- The label is printable ASCII and at most 48 bytes. Unicode case names remain
  in sidecar metadata rather than violating `6a8`.
- All physical numbers are uppercase scientific-notation `e16.9`, with at most
  five fields (80 characters) per line.
- Boundary counts are two five-column integers.
- Writer output uses LF and ends in one newline.
- The reader additionally accepts `D`/`d` exponents and arbitrary whitespace or
  line breaks between numeric fields. It does not accept nonnumeric extensions.

The format note declares `character*10 case(6)` but reads it with `6a8`.
The actual format statement controls the record width; this documentation conflict
is tracked as D-018.

## Array order

The authoritative loop is

```fortran
((psirz(i,j), i=1,nw), j=1,nh)
```

so R index `i` varies fastest in the file. Internally every project grid is stored
as `(NH,NW) == (Z,R)`. C-order flattening therefore produces exactly the required
file sequence. Reader reshape is the inverse operation. Tests use `NW=7`, `NH=4`
and a field `1000*j+i+constant`, so a transpose cannot pass accidentally.

The prose label `PSIZR` in the variable list is a typo relative to the executable
`psirz` read loop and common field name; tracked as D-019.

## Units

| Field | Unit |
|---|---|
| R/Z geometry | m |
| `SIMAG`, `SIBRY`, `PSIRZ` | Wb/rad |
| `BCENTR` | T |
| `CURRENT` | A |
| `FPOL = R B_phi` | m T |
| `PRES` | Pa = N/m2 |
| `FFPRIM = F dF/dpsi` | `(m T)^2/(Wb/rad)`, dimensionally T |
| `PPRIME = dp/dpsi` | Pa/(Wb/rad) |
| `QPSI` | dimensionless signed safety factor |

## Model and parser safeguards

`GEQDSKData` requires finite scalars and arrays, positive box dimensions/radii,
an axis inside the rectangular box, distinct axis/boundary fluxes, exact profile
lengths, and project-order `PSIRZ` shape `(NH,NW)`. Boundary and limiter arrays
must be paired. `LIMITR=0` is valid and does not synthesize a rectangular limiter.

The parser counts every expected field from `NW` and `NH`, validates integer
boundary counts, rejects truncation/trailing tokens, verifies repeated fields,
and then invokes the same physical/model validation as writer input.

## Current validation status

Fixed-format serialization, an independently implemented fixed-width test parser,
`D` exponents, varied line breaks, non-square ordering, malformed-input failure,
and writer/reader round-trip are tested. Writer/reader agreement alone is not
external compatibility. No independently sourced external g-file exists in the
supplied repository; that limitation is reported separately until an external
parser or sample is exercised.
