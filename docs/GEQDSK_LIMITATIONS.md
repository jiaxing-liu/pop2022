# GEQDSK limitations

## Release qualification

- The missing external-parser qualification has been resolved: FreeQDSK 0.5.2
  and eqdsk 0.8.0 both parse and semantically round-trip the canonical file, and
  the project reader/writer passes FreeQDSK's known non-square test fixture.
  Details are in `EXTERNAL_GEQDSK_VALIDATION.md`.
- Overall status remains `PASS_WITH_LIMITATIONS`, not production-ready, because
  third-party file compatibility does not independently validate the exact
  separatrix Q limit. The final QPSI element remains an explicitly labelled
  last-interior hold.
- FreeQDSK's COCOS option is partial and is not used for sign conversion. eqdsk
  independently identifies COCOS 3; its default COCOS-11 conversion is
  explicitly disabled during raw comparison and write-back.
- The physical scale (`R_ref=1.7 m`, `B_ref=3.2 T`), vacuum toroidal field,
  pressure reference, and F reference are demonstration inputs stored in a
  checked-in configuration. They were not specified by the POP paper and must
  not be represented as machine design values.

## Physics and numerics

- Q at an exact X-point separatrix is singular. The final QPSI element repeats
  the last strictly interior result (index 63 for `NW=65`). This is explicit in
  metadata and is not the mathematical boundary limit.
- M2 independently confirms this limitation: direct interior q rises from
  `15.35045` at normalized flux 0.90 to `26.50194` at 0.999, while a coarea
  weighted-area derivative agrees with direct arclength integration within
  `1.73e-5` relative. No exact-X finite value is claimed.
- Literal Fortran `E16.9` output from the third-party writers retains nine
  significant digits, while the canonical Python spelling retains ten within
  the same 16-character field. Both external readers accept both spellings;
  semantic round-trip changes remain below the derived `5e-9` relative bound.
  The canonical writer and g-file were not modified merely to obtain bytewise
  third-party output identity.
- The PF system is highly conditioned (about `1.05e9` in the symmetric baseline).
  It passes rank/residual/holdout checks, but PF currents are sensitive to source
  grid and matching resolution as documented in `CONVERGENCE_REPORT.md`.
- The Green-function total flux approximates the analytic fixed-boundary solution.
  The canonical maximum LCFS mismatch is `3.06e-3` of the axis-boundary flux
  span; it is accepted by the explicit `1e-2` export gate and not hidden.
- CURRENT is a grid-integrated Solov'ev current. Its independent Ampere-loop
  difference is `1.66e-4` relative; the source-grid convergence limits apply.
- Text `e16.9` quantization is visible when differentiating nearly constant FPOL.
  The reader validation uses a derived quantization bound, while preformat
  profiles retain the tighter physical consistency threshold.

## Geometry and hardware

- No real limiter contour was supplied. The canonical file uses `LIMITR=0`.
  Future user or demonstration limiters must be explicitly labelled; a numerical
  rectangle is never substituted.
- The LCFS is the validated fixed-boundary Solov'ev separatrix. The exporter does
  not recompute a new LCFS after changing PF currents.
- The asymmetric case has unequal upper/lower saddle fluxes and the lower saddle
  is limiting. All four tracked target families can now produce an explicitly
  requested generic forward GEQDSK with the complete demonstration SI
  configuration. All four pass project writer/reader and fixed-width checks;
  the downloaded production asymmetric output (`NW=65`, `NH=67`, 99,573 bytes)
  also passes FreeQDSK 0.5.2 and eqdsk 0.8.0 semantic reads with no compared
  field difference. These files remain `production_ready=false` because they are not
  certificate-bound free-boundary exact states.

## Deliberate exclusions

The original Stage-2.5 milestone did not include a browser, service or
free-boundary solver. Later accepted milestones added a thin browser/service and
a separately qualified bounded changed-current path without modifying this
reference format. Target-design GEQDSK remains a generic fixed-boundary research
artifact; only certificate-bound `exact_geqdsk` is production qualified.
