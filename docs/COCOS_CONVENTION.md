# COCOS convention

## Frozen coordinate and field definitions

The project uses a right-handed cylindrical basis `(R,phi,Z)`.  Viewed from
`+Z`, increasing `phi` is counter-clockwise, so `sigma_(R,phi,Z)=+1`.  The
frozen flux and magnetic field are

\[
\psi=R A_\phi=\frac{\Phi_p}{2\pi},\qquad
B_R=-\frac{1}{R}\frac{\partial\psi}{\partial Z},\qquad
B_Z=+\frac{1}{R}\frac{\partial\psi}{\partial R},\qquad
B_\phi=\frac{F}{R}.
\]

Thus `psi` is in Wb/rad and the COCOS poloidal-flux exponent is `e_Bp=0`.
Equivalently,

\[
\mathbf B=F\nabla\phi+\nabla\psi\times\nabla\phi
          =F\nabla\phi-\nabla\phi\times\nabla\psi,
\]

so the COCOS poloidal-field sign is `sigma_Bp=-1`.

## Identification

The canonical file has

| Sign input | Value |
|---|---:|
| `CURRENT` | negative (`-6030.5779049 A`) |
| `BCENTR` | positive (`+3.2 T`) |
| `FPOL` / `F` | positive |
| `SIBRY-SIMAG` | positive |
| `QPSI` | positive |
| toroidal angle clockwise from `+Z` | false |
| flux unit | Wb/rad |

The independent `eqdsk 0.8.0` identification equations give

\[
\sigma_{B_p}
=\operatorname{sign}(I_p)\operatorname{sign}(\psi_b-\psi_a)
=(-1)(+1)=-1,
\]

\[
\sigma_{\rho\theta\phi}
=\operatorname{sign}(I_p)\operatorname{sign}(B_0)\operatorname{sign}(q)
=(-1)(+1)(+1)=-1.
\]

Together with `e_Bp=0` and `sigma_(R,phi,Z)=+1`, these parameters uniquely map
to **COCOS 3**:

| COCOS parameter | Frozen value |
|---|---:|
| `e_Bp` | `0` |
| `sigma_Bp` | `-1` |
| `sigma_(R,phi,Z)` | `+1` |
| `sigma_(rho,theta,phi)` | `-1` |

With no external statement of toroidal-angle direction or flux unit, signs in
the g-file alone admit `[3,4,13,14]`; the already frozen right-handed coordinate
definition and Wb/rad unit remove that ambiguity.  Calling
`EQDSKInterface.identify(clockwise_phi=False,
volt_seconds_per_radian=True)` identifies COCOS 3, and requesting any other
COCOS through `as_cocos` is rejected by the package's sign audit.

## Sign consistency

`CURRENT<0`, `BCENTR>0`, `FPOL>0`, and `QPSI>0` are not contradictory.  The
negative current and increasing axis-to-boundary flux produce
`sigma_Bp=-1`; the positive toroidal field and signed-Q definition produce
`sigma_(rho,theta,phi)=-1`.  The project's direct Q formula also gives

\[
\operatorname{sign}(q)
=\operatorname{sign}(\psi_b-\psi_a)\operatorname{sign}(F)=+1.
\]

`PPRIME<0` and `FFPRIM>0` are the frozen Solov'ev derivatives for this case.
Together they reproduce the negative `J_phi`; they are not adjusted during file
I/O.

## Third-party behaviour

- FreeQDSK 0.5.2 was called with `geqdsk.read(..., cocos=3)`.  For values below
  10 its current implementation preserves the raw Wb/rad data.  Its COCOS
  support is explicitly partial: it does not identify or convert signs, and its
  `cocos>=10` path does not transform derivative fields.  It is used as an
  independent format reader/writer, not as the convention authority.
- `eqdsk 0.8.0` was first called with `no_cocos=True` for raw field comparison.
  For the sign audit and write-back it was called with `from_cocos=3` and
  `to_cocos=None`.  Its default target is COCOS 11; omitting `to_cocos=None`
  would intentionally convert the data and is protected by a regression test.

## Explicit conversion examples

The factors below are the independently queried `eqdsk 0.8.0` transforms.  A
factor multiplies the COCOS-3 value.

| Conversion | CURRENT | BCENTR | FPOL | psi fields | PPRIME/FFPRIM | QPSI |
|---|---:|---:|---:|---:|---:|---:|
| 3 -> 13 | `+1` | `+1` | `+1` | `+2*pi` | `+1/(2*pi)` | `+1` |
| 3 -> 1 | `+1` | `+1` | `+1` | `-1` | `-1` | `-1` |
| 3 -> 11 | `+1` | `+1` | `+1` | `-2*pi` | `-1/(2*pi)` | `-1` |
| 3 -> 4 | `-1` | `-1` | `-1` | `-1` | `-1` | `+1` |

The 3 -> 13 row is the same physical/sign convention expressed with total
poloidal flux in Wb.  Multiplying psi by exactly `2*pi` while dividing its
derivatives by exactly `2*pi` preserves the fields and current.  The canonical
file is not converted: it remains COCOS 3 and contains no hidden or additional
`2*pi`.

## Conclusion

Current convention: **COCOS 3, uniquely determined**.  No sign or normalization
change is required.  No COCOS issue remains in `DECISIONS_NEEDED.md`.
