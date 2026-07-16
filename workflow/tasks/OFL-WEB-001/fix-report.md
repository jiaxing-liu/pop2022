# OFL-WEB-001 — fix and detached re-review

## Fixed outcome

All three Major and two Minor findings from the detached M11 review are
resolved at immutable repair commit
`e620b8d95a432e9d9f7c1a5d5fe2bcd75fd33d28`. The browser remains a thin
transport and visualization client; no scientific algorithm or browser Kernel
was added.

## Finding resolution

| Finding | Correction | Regression/evidence | Status |
|---|---|---|---|
| OFL-WEB-001-F001 | the service recomputes the current-domain certificate; build generation freezes certificate, anchor, group order, baseline, scales, radius and definition into the browser validator | stale baseline with old certificate and well-formed replacement SHA/group attacks | resolved |
| OFL-WEB-001-F002 | preview binds request/provenance/case/groups/deltas/currents; exact state retains its full request and binds job kind, result SHA syntax, certificate, anchor, groups, currents and equal provenance/data state IDs | forged preview provenance plus exact kind/hash/state/certificate mutations | resolved |
| OFL-WEB-001-F003 | deterministic home, preview, exact, stale and failure images exist at desktop, tablet, mobile and reflow; each state asserts no overflow; reduced motion is executable evidence | 20-state production matrix plus three representative legacy baselines, visually inspected | resolved |
| OFL-WEB-001-F004 | preview displays and copies `request_sha256` under a preview-specific label; correlation request ID remains separate; exact uses the state ID | rapid reorder checks correlation ID while copy/identity tests check semantic label | resolved |
| OFL-WEB-001-F005 | reducer state preserves stable error code and message independently for preview, admission, polling and cancellation; terminal job errors also render | `preview_unavailable`, `queue_full` and `nonlinear_nonconvergence` browser assertions | resolved |

## Repair verification

| Check | Result |
|---|---|
| `npm --prefix web run test:unit` | 24 passed across 9 files |
| `npm --prefix web run build` | passed; strict CSP/build checks; 290.83 kB initial JS and 339.00 kB lazy schema chunk |
| pinned Chromium Playwright run | 33 passed in 53.7 s; no skips; all 23 image baselines matched exactly |
| `pytest tests/kernel tests/service tests/workflow -q` | 120 passed in 95.42 s |
| single-Kernel architecture checker | passed; 24 browser runtime source files; no browser scientific implementation |
| original checksums | passed |
| canonical gfile | unchanged `878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5` |

## Detached repair re-review

- Worktree: `/tmp/openfusionlab-m11-rereview-e620b8d`.
- Reviewed ref: exact detached repair commit above.
- Installed 129 packages from `web/package-lock.json` with fresh `npm ci`.
- Temporary independent attacks changed accepted capability identities, changed a
  baseline under a stale certificate, forged exact job/hash/state identity, and
  replayed the committed preview-provenance attack. They were rejected; temporary
  tests were removed and the worktree returned clean.
- Formal unit run: 24 passed; attack-augmented run: 26 passed; focused service
  attack run: 8 passed.
- Production build and architecture audit passed from the detached ref.
- All 33 Chromium tests and all 120 Kernel/service/workflow tests passed again
  from the detached ref (53.6 s and 95.94 s respectively).
- Representative desktop, tablet, mobile and reflow images were manually
  inspected after deterministic scroll normalization.

**Re-review verdict: PASS.** F001–F005 are resolved and no new Critical or
Major finding was found.

## Deferred milestone boundaries

- Scientific downloads, import, IndexedDB history and ZIP packaging remain M12.
- Real-service parity, Firefox/WebKit and performance qualification remain M13.
- Container deployment, Cloudflare headers/DNS and release operations remain
  M14–M15.
