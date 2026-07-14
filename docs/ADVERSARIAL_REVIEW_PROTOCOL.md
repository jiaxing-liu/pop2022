# Adversarial review protocol

## Reviewer contract

The reviewer's job is to try to make the claimed result fail. Reconstruct intent
from the task specification and frozen project documents, inspect the complete
diff and surrounding call paths, and report only reproducible or strongly
reasoned findings. Do not edit during the review pass.

For high/critical risk, use a fresh context or detached review. Do not provide the
reviewer with the builder's “everything is correct” summary; provide raw inputs,
commands, artifacts, base ref, and implementation ref.

## Universal attack sequence

1. Confirm the diff matches the stated scope and does not begin the next milestone.
2. Trace each done condition to code, tests, and durable evidence.
3. Read changed tests as critically as production code; mutate the implementation
   mentally or experimentally and ask whether they fail.
4. Exercise invalid, missing, boundary, non-finite, and resource-constrained inputs.
5. Inspect error handling for stale results, partial writes, and false success.
6. Check deterministic reproduction from a clean environment.
7. Audit new dependencies, licenses, provenance, permissions, and runtime scope.
8. Rank findings by user/scientific impact and cite exact evidence.

## Physics and numerical attack pack

| Surface | Adversarial checks |
|---|---|
| Definitions | Re-derive governing equations; compare paper, original code, frozen docs, and implementation |
| Units | Dimensional analysis; non-unit reference scales; SI/nondimensional round-trip |
| Signs | Reverse or independently derive psi, B, F, q, Ip, coil-current, toroidal-angle, and COCOS signs |
| `2*pi` | Derive Wb versus Wb/rad at every boundary; test a manufactured field with a non-unit scale |
| Arrays | Rectangular `NR != NZ`; asymmetric values at at least ten coordinates; flatten/read/write order |
| Operators | Symbolic residual plus independent numerical derivatives; avoid common generated expressions |
| Linear systems | Rank, singular values, conditioning, scaling, residual, perturbation sensitivity |
| Integrals | Grid/quadrature convergence, masks, boundary cells, singular kernels, epsilon sensitivity |
| Geometry | Multiple contours, axis containment, X-point topology, midplane intersections, orientation, closure |
| Profiles | Derivative/profile consistency, axis/boundary limits, positivity domains, reference constants |
| Solvers | Manufactured solutions, continuation failure, non-convergence, topology events, stale-state rejection |
| Claims | Compare scalar arrays and invariants; never approve from PNG similarity alone |

Any change to a frozen convention is automatically critical unless an explicitly
approved migration specification, updated independent tests, regenerated frozen
outputs, and discrepancy record accompany it.

## Software and data attack pack

- Attempt path traversal, overwrite, partial output, malformed JSON/CSV/GEQDSK,
  missing directories, incompatible versions, and interrupted execution.
- Confirm errors are actionable and machine-readable, and failure cannot reuse an
  old successful result.
- Verify timestamps, solver versions, hashes, inputs, warnings, and success status
  describe the artifact actually produced.
- Exercise large but in-scope grids, repeated runs, deterministic seeds, and memory
  pressure before claiming performance.
- Check dependency scope: design/test tools must not become solver runtime imports.
- Review every new external asset for source, license, and immutable checksum when
  it is part of validation.

## UI and visualization attack pack

Review the rendered interface, not only components and CSS.

- Compare desktop, tablet, and narrow mobile at deterministic viewports.
- Inspect all states: empty, editing, invalid, solving, success, warning,
  non-converged, error, download, and stale-result.
- Use realistic long numbers, negative signs, scientific notation, long labels,
  multiple X points, dense coils, and non-square domains.
- Confirm plots preserve aspect/axis direction, units, legends, accessible color
  distinction, hover/focus parity, and downloadable numerical truth.
- Navigate every action by keyboard; check focus order/visibility, labels, reduced
  motion, zoom/reflow, contrast, and screen-reader names.
- Run Playwright screenshot comparisons in the same pinned rendering environment;
  inspect diffs rather than auto-accepting new baselines.
- Run automated accessibility checks, then manual keyboard and semantic review;
  automation cannot establish WCAG conformance alone.
- Audit hierarchy, spacing rhythm, typography, alignment, density, color roles,
  state transitions, and consistency against design tokens and Figma source.
- Reject decorative “scientific” chrome that makes warnings, units, provenance, or
  convergence harder to read.

## Finding format

Each finding contains:

- stable ID and severity;
- concise failure statement;
- exact file/line, command, input, screenshot, or numerical evidence;
- violated requirement and user/scientific impact;
- smallest acceptable correction;
- required regression evidence;
- state: `open`, `resolved`, or `accepted_limitation`.

Critical and major findings may only become `resolved`. Minor findings can be
accepted limitations when the acceptance report explains why.

## Re-review

Review only after fixes and evidence are committed. Re-run the original failing
case, inspect new regression tests for false positives, search adjacent paths for
the same defect class, and verify the fix did not alter frozen results. Record the
fix commit and final state of every finding.
