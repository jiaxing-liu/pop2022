# OFL-KERNEL-001 — fix and focused re-review report

## Outcome

All six original Major findings, both Minor findings and the additional
fix-time Jacobian Major are resolved in
`41a7eb57b04453f7417df8ccf948cc03400d4149`.  No scientific equation,
normalization, sign, COCOS value, `2*pi` rule, qualified exact domain or solver
tolerance changed.

## Finding resolution

| Finding | Resolution | Regression evidence |
|---|---|---|
| F001 | recursively immutable request, response, outcome and frozen convention/capability values; serialization returns a copy | mutations of current/hash, global `B_R`, failed truth and stale data raise |
| F002 | explicit finite non-boolean number, integer, string, array and nested structure checks match request schema | string eta/current/config and boolean current rejected by runtime and schema |
| F003 | six-branch operation/success response schema, exact conventions, strict data/provenance/truth/error/artifact rules and discriminated TypeScript unions | `jsonschema` validates all live operations and rejects stale failure/COCOS mutations |
| F004 | generic client forward remains an equilibrium but is `numerically_validated_forward_only`, never GEQDSK-authorized | facade assertion and regenerated forward golden |
| F005 | CLI accepts `--artifacts` with `--output` alias and separates request exit 2 from execution exit 1 | subprocess parser/error check and injected topology exit-code check |
| F006 | domain certificate and both IDs are checked before numerical preparation | preparation-bomb regression for certificate and anchor mismatch |
| F007 | output/verification paths require canonical real parents and reject traversal/symlink resolution | detached symlink-parent attack and artifact test |
| F008 | manifests require at least one descriptor and runtime/schema enforce descriptor/manifest correlation | empty manifest and orphan manifest-hash regressions |
| F009 | only analytically unavailable masked Jacobian cells serialize as `null`; every other non-finite value remains fatal | live Jacobian response, mask/null assertions and strict schema validation |

The F004 clarification was applied to the task specification because the
original truth matrix was unsafe.  It narrows authorization metadata only and
does not alter the numerical forward result.

## Tests

| Command | Result |
|---|---|
| `python -m pytest tests/kernel -q` | 33 passed in 86.85 s |
| `python scripts/generate_kernel_contracts.py --check` | passed; schemas and TypeScript byte exact |
| `python scripts/generate_kernel_goldens.py --check` | passed; live scientific corpus byte exact |
| `python -m compileall -q solver/kernel` | passed |
| `sha256sum -c --quiet reference/original_checksums.sha256` | passed |
| `sha256sum output/symmetric_baseline/gfile` | unchanged: `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

The project test extra now explicitly includes `jsonschema>=4.22`; no new
runtime dependency was added.

## Detached focused re-review

A clean detached worktree at `41a7eb5` replayed the original attacks.  Nested
request/convention/failure mutation was blocked; three schema-invalid numerical
types were rejected; stale response schema validation failed; forward truth was
non-exportable; a symlink parent was rejected.  The quick contract/artifact/
schema/CLI suite passed 20 tests, and the preparation-bomb plus CLI suite passed
4 tests.  The fix diff had no whitespace errors and the detached tree remained
clean.

No Critical or Major finding remains open.
