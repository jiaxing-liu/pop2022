# OFL-PLAN-001 — complete program plan specification

## Goal

Turn the owner's requested 1–45 list into a truthful, dependency-ordered,
continuously executable plan that starts from the accepted scientific baseline
and ends only after a deployed, independently qualified browser product.

## Baseline

- Base: `main` at `d239cb02b59a51b1fd5f71e38c6d3948a5dc7018`.
- Frozen evidence: Stage 1/2/2.5, external GEQDSK/COCOS, and workflow tags.
- Existing tests: 224 passed at the workflow handoff.
- Existing qualifications: exact-X-point Q is a documented last-interior hold;
  the separate paper coil-position/polar-error evidence must be audited in M2.
- `.env` exists but is untracked; no value is required for planning.

## Scope

In scope:

- classify all 45 requested tasks from repository evidence;
- expand remaining work into individually accepted scientific, browser, design,
  deployment, and release milestones;
- define automatic successor activation after each accepted milestone;
- define the M3 physical decision gate without guessing its answer;
- plan Figma/plugin use and adversarial aesthetic review;
- protect dotenv secrets and define reversible Cloudflare deployment.

Out of scope:

- reading `.env`, verifying tokens, or changing Cloudflare/DNS;
- modifying scientific or GEQDSK code;
- beginning M2 calculations before this plan is accepted;
- selecting browser technology without benchmarks;
- creating Figma or website artifacts.

## Requirements

- Status must distinguish frozen, qualified-with-limit, next, blocked, and
  unstarted work.
- Every remaining item maps to exactly one primary acceptance milestone.
- Preview/frozen-source field response must never be named equilibrium.
- Exact equilibrium work must pause at M3 if the governing problem remains
  physically non-unique.
- Every critical milestone requires fresh-context or detached review.
- Deployment uses preview-first, DNS snapshot/diff, verification, and rollback.
- Public production does not receive authentication without a real requirement;
  any required credentials stay in secret stores.
- No secret literal is stored in plan, example environment, logs, or Git.

## Capabilities

- Used: `$openfusionlab-delivery`.
- Used: current official Cloudflare documentation through web search.
- Deferred to M10: installed Figma library, design, and use skills.
- Unavailable/unverified: Opendesign.
- Not applicable: image generation, PDF editing, and notebook creation.

## Done when

- [x] `PROGRAM_EXECUTION_PLAN.md` covers all 45 items and the finish line.
- [x] `.env` and dotenv variants are ignored; `.env.example` contains names only.
- [x] Deployment/secrets policy avoids secret output and shell sourcing.
- [x] Stage 2.5's stale checklist is corrected.
- [x] Project entry/rules/roadmap point to the controlling plan.
- [x] A role-separated adversarial review attacks missing work, dependency cycles,
  false completion, secret leakage, physical conflation, and irreversible deploys.
- [x] Blocking findings are fixed and the planning task is accepted for merge.
- [x] M2 is activated next; no M2 implementation is mixed into this diff.
