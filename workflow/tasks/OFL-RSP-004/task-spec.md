# OFL-RSP-004 — experimental PF response and dynamic coil topology specification

## Goal

Expand prescribed PF-current exploration to a useful range and let users add or
remove bounded PF coil groups in both Explorer modes without weakening the
accepted qualified response, changing frozen physics, or creating a second
scientific implementation.

## Baseline and truth boundary

- Base: `main@de775a63c663177d6bb5ee9acf58ccbbd57fbf4c`.
- The existing qualified current distance
  `tau=sqrt(sum((delta_I_hat/s_group_hat)^2)) <= 0.02` remains unchanged.
- `0.02 < tau <= 1` is an **experimental exact** calculation inside the M4
  per-group trust-scale neighborhood. It is not certificate-qualified.
- `tau > 1` is **high-risk exploration**. The Kernel may reject it, fail to
  converge, find no closed LCFS or report topology change; the UI must say so.
- Numeric server admission remains finite and bounded, but admission is not a
  physics certificate. A converged experimental state remains explicitly
  `experimental_unqualified`.
- The canonical qualified request, production GEQDSK, COCOS 3, signs,
  normalization, Q policy and no-extra-`2*pi` convention are frozen.

## Scope and topology contract

Target Shape Design and PF Current Response both support:

1. **Mirrored pairs** — one upper filament and its exact lower mirror share one
   current group; both multipliers are `+1`. Add/remove operates on the complete
   pair only.
2. **Independent filaments** — every filament has exactly one current group and
   multiplier `+1`. Add/remove operates on one filament.

Admission rules:

- `2 <= number_of_current_groups <= 16` and no more than 32 filaments;
- IDs and group IDs are unique, deterministic and transport-order independent;
- coordinates are finite, in the published coil bounds, distinct within the
  existing geometric tolerance, and outside the protected plasma envelope;
- mirrored lower coordinates equal `(R,+/-Z)` exactly after canonicalization;
- current-group topology is derived from filaments and cannot be supplied as an
  unrelated hidden circuit;
- PF matching count is at least `2*N_group` for mirrored pairs and `N_group` for
  independent filaments, and never exceeds the published limit of 200;
- add/remove automatically raises a now-insufficient matching count and cannot
  remove below the minimum group count.

## Scientific execution contract

### Frozen canonical topology

- Fast preview remains the existing frozen-source preview.
- `tau <= 0.02` calls the existing strict `exact`/`exact_geqdsk` operations and
  retains qualified truth and production GEQDSK eligibility.
- Outside the certificate, the browser submits a separate experimental
  operation; it must never relabel the result as qualified.

### Changed topology

1. Solve the target-shape forward problem with the submitted topology.
2. Publish its PF baseline currents, exact group order and per-group M4 trust
   scales as a topology-bound baseline.
3. Construct and independently bridge-check a fixed-Ip/fixed-axis-pressure
   free-boundary anchor from that forward result.
4. Continue to the requested currents with adaptive steps and atomic failure.
5. Publish diagnostics and artifacts only when response identity, case identity,
   topology and state identity all match the submitted request.

There is no fake browser preview for a custom topology. Before exact completion,
the plot may show only the clearly labeled solved target baseline. An
experimental changed-current GEQDSK may be generated only through a separate
non-production writer path with explicit SI configuration and
`production_ready=false`; the qualified production writer remains strict.

## Runtime and admission

- Current sliders default to at least
  `+/-max(10*s_group_hat, 0.1*abs(I0_group_hat), 0.01)` (at least 500 times
  the old single-axis qualified extent and normally a visible ten-percent
  baseline change), while allowing typed values with `abs(delta_I_hat)<=1000`.
- `tau` is computed from all groups together; simultaneous full-scale changes
  can therefore exceed one and enter high-risk exploration.
- Custom topology baseline and continuation run asynchronously through the
  existing one-worker queue, process timeout, memory, request-size and storage
  boundaries. No browser-side scientific calculation is added.
- Nonfinite values, impossible topology, rank deficiency, matrix failure,
  continuation failure, topology loss or artifact mismatch fail closed and
  cannot expose a previous result as current.

## API and artifact contract

- Add additive versioned experimental request/response operations; retain all
  old Kernel v1 requests and goldens.
- The service reconstructs the full case from admitted compact topology and
  binds the response to canonical request, case, topology and artifact hashes.
- Dynamic forward artifacts include group-ordered PF currents and topology; an
  experimental exact success includes state diagnostics, LCFS/axis/X points,
  fields and verified downloadable artifacts.
- Qualified exact GEQDSK remains production-ready. Any experimental GEQDSK is
  stored under an `experimental_` path, carries a metadata warning and cannot be
  presented as production-ready.

## Design contract

- Both modes get an accessible topology editor with count, add/remove, R/Z
  controls, mirroring explanation, minimum/maximum feedback and plot markers.
- PF current controls show current, delta, per-group scale, total `tau`, tier,
  qualification/export eligibility and expected slower exact behavior.
- Qualified, experimental and high-risk states use text and icons in addition to
  semantic color. English and Simplified Chinese catalogs stay complete.
- Results show topology, currents, axis/X points, LCFS, residuals, condition
  number, continuation/topology diagnostics, warnings and verified artifacts.
- Prior results become stale immediately after topology or current revision.
- Acceptance viewports: 1440x1024, 1024x1366, 390x844, 720x900 and 200% zoom;
  WCAG 2.2 AA applies.

## Verification and adversarial attacks

1. Replay frozen exact and production GEQDSK goldens; verify original checksums,
   one-Kernel guard and canonical gfile SHA-256.
2. Unit-test tier classification at `0`, `0.02`, just above `0.02`, `1`, just
   above `1`, nonfinite and multi-axis Euclidean cases.
3. Test add/remove limits, complete mirroring, ID uniqueness, order-independent
   group identity, coordinate collision and matching-count transitions.
4. Execute real dynamic forward and experimental zero/small/return paths; compare
   response columns and group membership with an independent reconstruction.
5. Mutate missing/extra/reordered filaments, forged groups, stale baseline,
   result identity, artifact set and qualification labels; all must fail closed.
6. Browser-test both modes, keyboard operation, add/remove, queued/running,
   success/failure/stale states, plot markers, downloads, narrow layouts and axe.
7. Deploy backend first, run authenticated real jobs and rollback probe, then
   deploy Pages and validate both live modes from the public domain.

## Capabilities considered

| Capability | Decision | Reason |
|---|---|---|
| `openfusionlab-delivery` | used | Critical cross-layer change requires all evidence gates |
| Figma design plugins | skipped | Existing accepted system/components are extended, not redesigned |
| Playwright + axe-core | used | Real responsive/accessibility/state validation |
| image generation | skipped | Scientific plots and controls are code-native |

## Done when

- Both modes add/remove admitted coils and submit through the real service and
  Python Kernel.  The target-shape forward baseline must succeed for admitted
  full-rank topology; experimental continuation publishes a new equilibrium
  only on convergence and otherwise exposes its named fail-closed diagnostic
  without retaining or publishing a stale result.
- The PF response range is useful and all three tiers are truthful.
- The frozen certificate and production GEQDSK path remain unchanged.
- Dynamic artifacts and results are bound to the submitted topology.
- Full relevant Python/web/browser/deployment tests pass.
- Adversarial review has no open Critical or Major finding.
- Changes are committed by function, pushed, merged to `main`, deployed and
  recorded in the handoff without starting M15.

## Decisions needed

None. This milestone adds an experimental calculation path authorized by the
owner; it does not select or change a physical convention.

## Owner clarification after adversarial execution

The requested wider PF-current range is exploratory: users may inspect whether
the resulting state remains physically useful, but the product must not turn a
failed nonlinear solve into a result.  A real added independent filament on the
asymmetric paper baseline produces a valid full-rank `100 x 15` forward match,
then reaches the fixed-Ip/fixed-axis-pressure nonlinear solver and currently
fails its unchanged 400-iteration convergence gate.  That is an accepted,
truthful runtime outcome for this experimental path, not permission to loosen
the convergence or PDE tolerances.
