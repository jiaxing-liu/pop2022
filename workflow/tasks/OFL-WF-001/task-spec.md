# OFL-WF-001 — gated Codex delivery workflow specification

## Goal

Merge the completed GEQDSK-validation baseline into `main`, then make all future
OpenFusionLab work follow a repository-native
specification → implementation → adversarial review → fix → acceptance loop with
machine-verifiable blocking gates and an explicit product roadmap.

## Context and baseline

- Base commit: `9737a05b8d4d2defe0722f25dca89c180b19d96e` after fast-forward into `main`.
- Baseline tag: `stage-2.5-external-validation-pass`.
- The Stage 1/2/2.5 solver, canonical g-file, COCOS 3, signs, normalization, and
  `2*pi` convention are frozen.
- The owner now wants future inverse and browser work executed by Codex, but asked
  this task to reorganize that work and establish the quality workflow first.
- Official workflow references are recorded in `docs/DEVELOPMENT_WORKFLOW.md`.

## Scope

In scope:

- merge the already accepted validation branch to `main` without altering it;
- create a new workflow branch and reviewed baseline tag;
- replace the former permanent Stage-2.5 stop rule with milestone authorization;
- create a dependency-ordered scientific/product/browser roadmap;
- create a repository-scoped Codex delivery skill;
- add a standard-library manifest gate, negative tests, and evidence templates;
- define physics, software, UI, accessibility, and aesthetic adversarial review;
- exercise the workflow on itself, repair findings, update handoff, and merge.

Out of scope:

- changes to solver, GEQDSK, canonical outputs, or frozen physics;
- implementing PF-current response, inverse LCFS, or free-boundary solving;
- choosing a browser numerical technology;
- designing or coding the browser UI;
- installing or claiming an unverified plugin named Opendesign;
- remote push or deployment.

## Requirements and constraints

- Preserve all untracked original POP paper/case trees as immutable user data.
- Use only project-local dependencies; the gate itself uses the standard library.
- High/critical-risk work must require fresh-context or detached review.
- Acceptance must fail with any unresolved critical/major finding.
- Science tasks must name at least two independent validation paths.
- Browser/UI tasks must carry design-system, state, viewport, WCAG, and visual
  validation commitments.
- Every capability considered must record used/skipped/unavailable with reason.
- Keep repository entry instructions concise and link detailed policy.
- Complete and stop at this workflow milestone.

## Physics/numerical contract

This is process infrastructure and must not touch the frozen scientific baseline.
The manifest nonetheless records that fact explicitly. Scientific task gates must
freeze assumptions, normalization, signs, and two independent validation paths;
the full attack catalogue lives in `docs/ADVERSARIAL_REVIEW_PROTOCOL.md`.

## Design contract

No interface is designed or implemented in this task. Future UI tasks must use a
design system before page composition, cover all solve/data states and desktop /
tablet / mobile / zoom layouts, target WCAG 2.2 AA, and combine deterministic
screenshots, automated accessibility, manual keyboard review, scientific parity,
and human aesthetic review.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openai-docs` | used | Consult current official Codex guidance for skills, AGENTS, worktrees, and review | Built-in system skill; official OpenAI manual |
| `skill-creator` | used | Scaffold and validate the reusable repository skill | Built-in system skill |
| Figma plugin skill suite | skipped | Required and planned for M6; no design artifact is in this task | Installed plugin skills visible in current session |
| Opendesign | unavailable | Name was illustrative; no exact callable capability is verified | Re-evaluate provenance and availability at M6 |
| `imagegen` | skipped | Raster generation does not improve a process/documentation task | Built-in system skill |
| `pdf` / `jupyter-notebook` | skipped | No PDF or notebook output is required | Installed skills |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Old Stage-2.5 scope conflicts with future roadmap | Agents either refuse authorized work or begin too much | Replace with one-active-milestone rule and explicit frozen foundation |
| Same agent confirms its own work | Review blind spots | Detached/fresh context mandatory for high/critical; disclose medium-risk role-separated bootstrap limitation |
| A checklist produces false confidence | Incorrect work can “pass” documentation | Deterministic negative tests and blocking finding semantics; domain tests remain authoritative |
| UI aesthetics become subjective/noisy | Inconsistent or inaccessible product | Figma design system, pinned screenshots, WCAG/manual checks, aesthetic rubric |
| New plugins expand supply-chain risk | Credentials/data/dependency exposure | Exact identity, provenance, license, permission, version, and scope audit |

## Done when

- [x] Accepted validation commit is fast-forwarded to `main` and tagged locally.
- [ ] Repository skill passes the official skill validator.
- [ ] Gate positive and negative tests pass.
- [ ] Roadmap separates diagnostic response, reduced re-equilibration, and a true
  free-boundary solve.
- [ ] Project entry/rules/README/handoff match the new milestone policy.
- [ ] Adversarial review is recorded without editing during the review pass.
- [ ] Every critical/major review finding is fixed with regression evidence.
- [ ] Full scientific tests and source/hash integrity checks still pass.
- [ ] Accepted workflow branch is fast-forwarded into `main`; next milestone is not
  started.

## Decisions needed

No decision blocks this process task. M3 intentionally requires a later physical
decision on the meaning of post-PF-current “new equilibrium/LCFS”; the roadmap
does not guess it now.
