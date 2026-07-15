# Development workflow

## Purpose

Every material change follows a versioned, evidence-producing loop:

```text
intake -> specification -> implementation -> adversarial review
                                      ^              |
                                      |              v
                               regression fix <- findings
                                      |
                                      v
                                  re-review -> acceptance -> stop
```

The workflow combines specification-driven development with a deliberately
separate attempt to falsify the result. It is designed for a project where a
convincing plot or internally consistent reader/writer pair is not sufficient
evidence.

## Why this shape

- GitHub Spec Kit's core workflow is `Spec -> Plan -> Tasks -> Implement`; this
  project adds explicit adversarial review, repair, and acceptance artifacts.
- Google's engineering review guidance asks reviewers to assess design,
  functionality, tests, complexity, context, and user-facing UI rather than
  merely style.
- Codex supports durable repository instructions/skills and local or detached
  code review. High-risk review therefore uses a fresh context or detached
  worktree instead of asking the implementation context to confirm itself.
- Browser quality requires pixel-level regression in a stable environment plus
  accessibility automation and manual evaluation; none is a substitute for the
  others.

Primary references:

- <https://github.github.com/spec-kit/>
- <https://google.github.io/eng-practices/review/reviewer/>
- <https://developers.openai.com/codex/use-cases>
- <https://playwright.dev/docs/test-snapshots>
- <https://playwright.dev/docs/accessibility-testing>
- <https://www.w3.org/TR/WCAG22/>

## One task, one evidence directory

Use `workflow/tasks/<task-id>/` and create:

```text
manifest.json
task-spec.md
implementation-report.md
adversarial-review.md
fix-report.md
acceptance.md
```

Copy structures from `docs/templates/`. The JSON manifest is the machine-readable
index; Markdown carries reasoning and evidence. Relative artifact paths must stay
inside the repository.

## Gate 1 — specification

Write the task in the form Codex can execute without guessing:

- goal and user-visible outcome;
- source context and frozen baseline;
- in-scope and out-of-scope work;
- physical and technical constraints;
- observable done conditions;
- risks and reversible/irreversible decisions;
- skills, plugins, tools, and dependencies considered;
- independent validation strategy.

Physics/numerics tasks additionally freeze assumptions, units, normalization,
signs, COCOS, `2*pi`, array axes, topology, conservation conditions, and failure
semantics. UI tasks additionally define tokens/components, all interaction
states, viewports, WCAG target, and visual validation.

Command:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate spec
```

## Gate 2 — implementation

Implement one coherent scope on a dedicated branch. Use worktrees when multiple
independent tasks or detached reviews run concurrently. Never mix a scientific
convention change, broad reformat, and product feature in one diff.

Tests are part of the implementation. For every acceptance claim, ask whether
the test would fail after a realistic mutation. Store the implementation commit,
commands, results, and relevant artifact hashes.

Command:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate implementation
```

## Gate 3 — adversarial review

Freeze the implementation diff. The reviewer is read-only and receives the
specification, base ref, implementation ref, and raw artifacts—not the builder's
conclusion. Review every changed line in its repository context and execute
targeted attacks from `ADVERSARIAL_REVIEW_PROTOCOL.md`.

Review modes:

| Mode | Permitted risk | Meaning |
|---|---|---|
| `role_separated` | low/medium only | Same agent, explicit read-only second pass; limitation disclosed |
| `fresh_context` | all | New context reconstructs intent from versioned artifacts |
| `detached` | all; preferred high/critical | Review a commit/branch in a separate worktree or Codex review task |

Classify findings by impact, not repair effort:

- `critical`: can silently corrupt physics, data, security, or release claims;
- `major`: violates a requirement or creates a credible wrong-result/user path;
- `minor`: localized quality or maintainability defect without a false-success path;
- `nit`: optional polish.

Command:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate review
```

## Gate 4 — fix and re-review

Resolve all critical and major findings. Add a regression for every blocking
finding when executable validation is possible. Update the specification if the
review exposed ambiguity. The reviewer then checks the fix diff and reruns the
attack that originally failed.

An `accepted_limitation` is never sufficient for a critical or major finding;
the machine gate requires those severities to be `resolved`.

Command:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate fix
```

## Gate 5 — acceptance and stop

Acceptance requires:

- zero open critical/major findings;
- every required command passing in the final tree;
- specification-to-code traceability;
- preserved original data and frozen baselines;
- updated README/roadmap/work log/handoff as applicable;
- explicit limitations and next milestone;
- no work from the next milestone.

Use `pass_with_limitations` only for a non-blocking, named limitation. It is not
a synonym for “tests failed” or “review was skipped.”

Commands:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate acceptance
python3 scripts/workflow_gate.py status <manifest>
```

## Commit and merge policy

Recommended sequence:

1. specification;
2. implementation and tests;
3. review evidence only;
4. fixes and regression tests;
5. acceptance/handoff;
6. fast-forward or reviewed merge to `main`.

Record actual commit IDs; do not use placeholders that merely satisfy syntax.
Preserve unrelated files and never clean user-owned untracked sources. Tag only
meaningful frozen or reviewed milestones. Do not treat a failed remote push as a
local validation failure.

## Failure and escalation

Stop the affected physical subtask when definitions, normalization, signs,
`2*pi`, COCOS, required inputs, or multiple physically reasonable solutions
cannot be resolved from evidence. Record the issue in `DECISIONS_NEEDED.md`.
Continue independent non-blocked work. Any false-success path, rank deficiency,
non-convergence, non-finite value, severe ill-conditioning, unexplained topology
change, or failed gate prevents acceptance.

## Milestone-specific adversarial attack matrix

The generic review loop is applied with different independent attacks at each
product boundary.  Passing one column never substitutes for another.

| Milestone class | Builder evidence | Detached reviewer must try to falsify | Required repair evidence |
|---|---|---|---|
| Python Kernel/contracts | transport-free imports, versioned schema, rectangular goldens, named failures | hidden web dependency; convention/version loss; stale success; shared-oracle or transposition mutation | focused regression plus complete Kernel/golden suite |
| API/job/storage | state-transition tests, atomic artifact publication, auth and recovery fixtures | duplicate claim; crash/lease race; partial download; disk full; CSRF/CORS/auth bypass; secret/log leak; backup that cannot restore | deterministic failure injection, security regression and fresh-root restore drill |
| Container/operations | pinned images, health/readiness, bounded resources, localhost maintenance | public origin port; false readiness; destructive shutdown; WAL/network mount; host migration/rollback failure | Compose inspection, outage drill, verified backup restore and migration replay |
| Product design | tokens, complete state matrix, responsive compositions, WCAG annotations | misleading truth hierarchy; inaccessible contrast/focus; long scientific values; failure/offline/mobile omissions; generic visual quality | revised design evidence, keyboard/contrast checks and independent aesthetic re-review |
| Thin browser | API golden consumption, E2E states, import/export manifests | browser-side scientific mutation; version mismatch; cached result presented as fresh; cross-browser grid/order/render defects | transport golden, stale-cache mutation, Playwright/axe/screenshot regression |
| Cloudflare release | redacted state snapshot, proposed diff, preview smoke, rollback | credential exposure; DNS overwrite; origin bypass; bad CORS/CSP/cache; Tunnel/offline false-success; rollback failure | scoped external diff, production smoke, outage test and executed rollback rehearsal |

For scientific, security/data and visual findings, use separate finding IDs and
review verdicts even if one detached review session executes all attacks.  A
visual pass cannot waive a scientific or security failure, and a numerically
correct response cannot waive misleading presentation.
