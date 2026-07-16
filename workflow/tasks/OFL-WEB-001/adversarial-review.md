# OFL-WEB-001 — detached adversarial review

## Review target and independence

- Immutable implementation: `418b3e131bf1dc9aeed74fd34861b67dd5527d11`.
- Review worktree: detached checkout under `/tmp`, not the implementation branch.
- Dependency state: fresh `npm ci --ignore-scripts --no-audit --no-fund`.
- Reviewer role: scientific-transport, security, asynchronous-state,
  accessibility and production-visual adversary.
- The detached tree was clean before and after temporary fault-injection tests.

The review did not trust the implementation report. It re-read the task spec,
service startup path, browser adapter/reducer/plot, generated contract boundary,
authentication flow, production CSP and test fixtures directly from the
immutable ref.

## Replayed evidence

| Check | Detached result |
|---|---|
| `npm run test:unit` | 22 passed at the reviewed ref |
| `npm run build` | passed with strict CSP/build-origin policy |
| Playwright JSON run | 27 passed, 0 skipped/unexpected/flaky in 35.17 s |
| `pytest tests/kernel tests/service tests/workflow -q` | 119 passed in 95.86 s |
| single-Kernel architecture checker | passed; no browser Kernel, reviewed dependency set |
| detached worktree status | clean after attacks |

The canonical gfile is intentionally not tracked into a detached worktree; its
unchanged SHA-256 and original-source checksum were separately rechecked in the
source workspace before freezing the implementation.

## Adversarial attacks

1. Reversed all seven browser capability group IDs and associated vectors and
   replaced the certificate and exact-anchor IDs with other valid SHA-256 text.
   `parseCapabilities` accepted the forged capability.
2. Copied the accepted domain into an isolated service repository, changed one
   baseline current by `+1` and left the old certificate field unchanged.
   `load_interactive_capability` published the modified value rather than
   recomputing the content identifier.
3. Supplied a schema-valid preview whose request ID matched but whose domain
   certificate and exact-anchor provenance disagreed with the submitted
   request. `ApiClient.preview` accepted it.
4. Supplied a succeeded exact job with an invalid result hash and different
   state IDs in response provenance and response data. `exactFromJob` accepted
   and returned the inconsistent state.
5. Counted production screenshot baselines and compared them with the required
   state/viewport matrix. Only desktop home, desktop preview and mobile preview
   existed; exact, stale and failure states plus tablet/reflow production
   compositions had no deterministic image evidence.
6. Traced displayed identity semantics. Exact uses a content-addressed state ID,
   but preview copied a random request ID under the common `Visible result
   identity`/`immutable identity` language.
7. Traced structured service errors from `ApiError` into reducer/UI state. The
   code retained the message but discarded the error code for preview and job
   admission failures, producing a generic attempted-run code.
8. Replayed transposition, display-contour failure, response reordering,
   no-clipping boundary, preview truth, exact terminal state, no-script,
   session-expiry, API-offline, dependency, storage and CSP mutations already
   present in the accepted implementation tests.

## Findings

### OFL-WEB-001-F001 — Major — resolved at `e620b8d`

**Accepted capability identity is not verified end to end.** The service checks
the stored `certificate_id` field but does not recompute it from baseline/scales
and other identity fields. The browser checks only SHA syntax, uniqueness and
vector lengths, not the frozen certificate, anchor or PF-group order. The two
temporary attack tests above both passed.

Required repair: parse/recompute the accepted domain certificate in the service;
generate or otherwise freeze the accepted browser capability identity; compare
certificate, anchor, group order, baseline, scales, radius and definition; add
stale-content and well-formed-forgery regressions.

### OFL-WEB-001-F002 — Major — resolved at `e620b8d`

**Schema-valid scientific responses are not fully bound to the submitted
request and published result identity.** Preview accepts mismatched certificate/
anchor provenance. Exact accepts inconsistent provenance/data state IDs, the
wrong job kind and an arbitrary nonempty `result_sha256`.

Required repair: compare preview provenance, group order and signed deltas with
the request; retain the exact request identity through the job state; compare
exact certificate/anchor/group identity, require consistent state IDs, exact
job kind and a SHA-256 result identifier; reject every mutation before render.

### OFL-WEB-001-F003 — Major — resolved at `e620b8d`

**Production visual evidence does not cover the required truth/failure matrix.**
Three snapshots cannot detect layout or hierarchy regressions in exact success,
stale prior evidence and exact failure at desktop, tablet, mobile and 200-percent
reflow widths.

Required repair: add deterministic preview, exact, stale and failure production
screenshots at all four target viewports, inspect them, and keep functional
overflow/truth assertions. Add reduced-motion behavior evidence while updating
the production matrix.

### OFL-WEB-001-F004 — Minor — resolved at `e620b8d`

**A preview request ID is labelled as an immutable result identity.** A request
ID is useful for correlation but is not the exact state content identifier and
should not share that copy/label language.

Required repair: display/copy preview `request_sha256` with a preview-specific
label, retain the random request ID separately for correlation/stale tests, and
keep exact state ID semantics explicit.

### OFL-WEB-001-F005 — Minor — resolved at `e620b8d`

**Structured API error codes are discarded before diagnostics.** Admission and
preview messages are visible, but their stable `ApiError.code` is replaced by a
generic UI code, limiting operator diagnosis.

Required repair: preserve an explicit code and message in preview/exact reducer
state, render the code separately from the message and regress queue/preview
failure codes.

## Review decision

The initial decision was `CHANGES_REQUIRED`: open Critical 0, Major 3, Minor 2.

M12-M15 remain out of scope. The absence of a real-service cross-browser run,
Firefox/WebKit qualification and deployment response headers is not reclassified
here because the accepted plan assigns them to M13-M14.

## Detached repair re-review

Repair commit `e620b8d95a432e9d9f7c1a5d5fe2bcd75fd33d28` was checked out in a fresh
detached worktree. A fresh lockfile install, temporary independent attack tests,
the formal unit/browser/Python suites, production build, architecture audit and
manual cross-viewport image inspection were replayed. The attack-augmented web
run reported 26 passing tests, the focused service attack run 8 passing tests,
the formal browser run 33 passing tests and the Kernel/service/workflow run 120
passing tests. The detached worktree was clean after temporary attacks were
removed.

**RE-REVIEW VERDICT: PASS.** OFL-WEB-001-F001 through F005 are resolved. No
Critical or Major finding remains; no M12-M15 scope entered the repair.
