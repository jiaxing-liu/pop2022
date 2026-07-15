# OFL-PLAN-001 — adversarial review

## Identity

- Mode: `role_separated` read-only review.
- Base: `d239cb02b59a51b1fd5f71e38c6d3948a5dc7018`.
- Reviewed implementation: `0f627042e485c2844de8339a0458cbd89db9b18f`.
- Independence limitation: same Codex context; permitted for this medium-risk plan
  only. The plan itself requires detached/fresh review for critical milestones.

## Claim reconstructed

Every requested item must have a truthful state, a dependency-correct acceptance
milestone, and a safe path through physics, browser, design, Cloudflare, and
release. The plan must not leak secrets, call a field preview an equilibrium, or
make an irreversible external choice before evidence exists.

## Attacks

| Attack | Evidence | Outcome |
|---|---|---|
| Map 1–45 exactly once | executable regex test | pass |
| Search for missing later milestones/finish line | M2–M15 test | pass |
| Compare plan diff with scientific paths | no solver/reference/output change | pass |
| Verify `.env` and `.env.local` ignore | `git check-ignore -v` | pass |
| Try future Wrangler secret paths | `.dev.vars` and `.wrangler/state` not ignored | F-002 |
| Trace response dependencies | M4 requests geometry derivatives before M5 exact solver | F-001 |
| Check frozen-source naming | M3 distinguishes preview from equilibrium | pass with F-001 clarification |
| Check deployment irreversibility | preview, snapshot, Direct Upload decision, rollback present | pass |
| Search for credential literals | example secret values empty; no supplied password stored | pass |
| Check UI/plugin claims | Figma deferred; Opendesign explicitly unverified | pass |

## Findings

### OFL-PLAN-001-F001 — major — M4 response dependency is physically ambiguous

- Status: open.
- Evidence: M4 comes before the M5 re-equilibrated solver but broadly promises
  derivatives of axis, X points, and shape. Those can be derivatives of the
  frozen-source field topology or of a self-consistent equilibrium; they are not
  the same quantity.
- Impact: implementation could silently present a vacuum-superposition contour
  derivative as an equilibrium response, violating the central M3 distinction.
- Required fix: restrict M4 to explicitly labelled frozen-source preview
  derivatives unless M3 proves a reduced equilibrium derivative is already
  well-posed; add re-equilibrated local derivatives after M5 and compare them in
  M6. If M3 rejects the preview model, defer M4 rather than inventing results.
- Regression: plan test must require the preview/non-equilibrium and post-M5
  exact-response statements.

### OFL-PLAN-001-F002 — major — future Cloudflare local secret paths are unprotected

- Status: open.
- Evidence: `.env`/`.env.local` are ignored, but `git check-ignore .dev.vars
  .wrangler/state` returns no match. Wrangler/Workers development commonly uses
  these local paths.
- Impact: later deployment work could accidentally stage credentials or local
  account state despite the plan's “no secret enters Git” invariant.
- Required fix: ignore root `.dev.vars`, variants, and `.wrangler/`; document and
  test the protection without reading any value.
- Regression: executable ignore checks for all paths.

### OFL-PLAN-001-F003 — minor — plan review shares builder context

- Status: accepted limitation.
- Evidence: same-session role-separated review.
- Impact: possible shared planning blind spots.
- Required action: disclose at acceptance. M2 is critical and must use detached
  or fresh-context review as planned.

## Verdict

FAIL until F-001 and F-002 are resolved and their tests pass. No scientific or
external state was altered during review.
