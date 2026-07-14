---
name: openfusionlab-delivery
description: Run the repository's specification-first, evidence-gated delivery loop for any OpenFusionLab feature, bug fix, scientific model, numerical method, GEQDSK change, browser/UI work, portable compute work, or release task. Use whenever Codex plans, implements, reviews, fixes, or accepts a material change in this repository.
---

# OpenFusionLab delivery

Deliver one explicitly authorized milestone through specification, implementation,
adversarial review, repair, and acceptance. Treat the task manifest and versioned
evidence as part of the product, not as optional narration.

## Start the task

1. Read `AGENTS.md`, `docs/PROJECT_RULES.md`, `docs/ROADMAP.md`,
   `docs/DEVELOPMENT_WORKFLOW.md`, `docs/ADVERSARIAL_REVIEW_PROTOCOL.md`, and
   `HANDOFF.md`.
2. Confirm the active milestone, branch, clean tracked state, frozen baseline,
   and explicit out-of-scope work.
3. Create a task directory under `workflow/tasks/<task-id>/` from the templates
   in `docs/templates/`.
4. Initialize `manifest.json` with:

   ```bash
   python3 scripts/workflow_gate.py init \
     --id <task-id> --title "<title>" --kind <kind> --risk <risk> \
     --output workflow/tasks/<task-id>/manifest.json
   ```

5. Record every relevant skill or plugin considered. Mark it `used`, `skipped`,
   or `unavailable` and state why. Never claim a capability is installed without
   verifying it in the current session.

## Specify before editing product code

Write the goal, source context, scope in/out, constraints, and observable done
conditions. For physics or numerical work, freeze definitions, units,
normalization, signs, COCOS, `2*pi`, topology, and at least two genuinely
independent validation paths. For UI/browser work, define the design system,
all interaction states, target viewports, WCAG target, and visual validation.

Run:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate spec
```

Do not implement until this gate passes. Pause only for the unresolved physical
choices listed in `docs/PROJECT_RULES.md`; record other uncertainties and keep
working within scope.

## Implement and preserve evidence

Implement the smallest coherent change that satisfies the specification. Keep
the scientific Python solver as the reference oracle for any later portable
implementation. Add tests that would fail under realistic defects, including
rectangular-grid, sign, unit, conditioning, topology, error-state, responsive,
keyboard, and visual cases when relevant.

Record the implementation commit and commands/results, then run:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate implementation
```

## Review adversarially

Review the diff without editing it. Reconstruct intent from the specification,
inspect surrounding code, and try to disprove correctness. Use
`docs/ADVERSARIAL_REVIEW_PROTOCOL.md` as the attack catalogue.

- Use a detached or fresh-context review for every high/critical-risk task.
- Permit a clearly disclosed role-separated same-context review only for
  low/medium-risk work when the environment cannot provide an independent
  reviewer.
- Classify findings as `critical`, `major`, `minor`, or `nit`.
- Cite file/line or reproducible evidence and describe the failure mode.
- Do not implement fixes during the review pass.

Run:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate review
```

## Fix and re-review

Resolve every critical and major finding. Add a regression test for each such
finding unless the review explains why no executable regression is possible.
Update the specification if the defect exposes an ambiguity. Re-run affected
tests and then the full relevant suite.

Perform a focused re-review of the fixes. Do not mark a finding resolved from a
promise or code inspection alone when an executable check is feasible.

Run:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate fix
```

## Accept and hand off

Accept only when no critical or major finding remains open, all required tests
pass, limitations are explicit, and frozen conventions are unchanged or have an
approved migration record. Update `docs/WORK_LOG.md`, `HANDOFF.md`, and the
roadmap state. Run:

```bash
python3 scripts/workflow_gate.py validate <manifest> --gate acceptance
python3 scripts/workflow_gate.py status <manifest>
```

Stop at the authorized milestone boundary. Do not begin the next roadmap item
merely because the current one passed.

## Select specialist capabilities

- Use `skill-creator` only when creating or materially updating a reusable skill.
- Use official OpenAI documentation guidance for Codex product/workflow facts.
- For future interface work, use the installed Figma library/design skills with
  `figma-use`; use motion skills only for intentional motion. Validate rendered
  code with browser screenshots, Playwright, and accessibility checks.
- Use `imagegen` for bespoke raster assets, not for code-native charts, icons, or
  design-system primitives.
- Use the PDF or notebook skills when their artifact types are the task output.
- Install a new plugin only after checking provenance, license, maintenance,
  permissions, version pinning, and whether the same result is already possible.

Follow `docs/TOOL_AND_SKILL_POLICY.md` for the full decision record.
