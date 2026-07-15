# OFL-FB-005 — repair and re-review

## Fixed outcome

M6-F010 is resolved by evidence-bound production export.  The generic GEQDSK
writer can no longer receive a free-standing success claim from the M6 wrapper:
the wrapper requires a persisted export certificate plus passed M6/report and
external-reader JSON artifacts.

## Correction map

| Finding | Correction | Regression |
|---|---|---|
| M6-F010 | reload/compare certificate; verify report SHA/identity/mesh gate; verify external validation/local predecessor/COCOS 3; persist SHA evidence | missing report and local-only certificate cloned with flags set true both reject before write |

## Verified production replay

`scripts/export_m6_exact_geqdsk.py` reconstructed the certified nonzero PF4
endpoint and wrote `output/free_boundary_m6_exact/gfile` with:

- state ID `f247ca9af13415531242a5c4a43dd6f4a41118ebf7e6a6173e5aefebd56f03d2`;
- certificate ID `de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e`;
- status `qualified_exact`, `production_ready=true`;
- gfile SHA-256 `170b07e529b049914503b80b3b85fe3053653346dcf8ae7ae03b285b3ca52297`.

This is byte-identical to the gfile already read and written by FreeQDSK 0.5.2
and eqdsk 0.8.0 in the stored validation artifact.
