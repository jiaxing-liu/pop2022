# Current handoff

## Current milestone

M13 `OFL-QA-001` is accepted after detached adversarial repair. Live Python
Kernel-to-browser parity, service/GEQDSK boundaries, Chromium/Firefox/WebKit,
accessibility, visual and performance budgets are frozen. M14 Cloudflare/static
site plus outbound Tunnel deployment is active next. There is one Python
scientific Kernel and no browser scientific implementation.

## Branch and refs

- Development branch: `codex/browser-qualification-m13`.
- Accepted predecessor: `local-data-v1-accepted` at `9d8f3b9`.
- M13 spec/amendment: `504f7c7`, `b377b94`.
- Initial implementation/report: `92df782`, `a39b5db`.
- Initial review: `e64a5eb`.
- Repair: `4d130c0`.
- Re-review record: `55a0e65`.
- Intended tag: `browser-qualification-v1-accepted`.

## Completed

- Regenerate eight live Kernel responses and real artifact bundles; compare 858
  semantic leaves and ten asymmetric rectangular-grid samples.
- Strictly bind response artifacts to the signed manifest and verify every byte.
- Split public/bootstrap, Explorer, validator, data and packaging modules; eager
  JavaScript is 251,570 B raw / 78,969 B gzip.
- Qualify actual login, preview, exact, stale, failure, cancel, verified data,
  import/history and exact-GEQDSK in Chromium, Firefox and WebKit.
- Run full A/AA axe states, keyboard, touch, reduced motion, 640x512 reflow and
  manually inspect six project-specific cross-engine images.
- Freeze cold-context page, preview, exact, cancel, ZIP/import/history and heap
  budgets with machine-readable PASS/FAIL evidence.
- Pin WebKit to the official Playwright 1.61.1 image digest and use a read-only
  repository mount.
- Keep COCOS 3, signs, normalization, `2*pi`, current domain, source files,
  accepted outputs and canonical gfile unchanged.

## Tests

```text
python scripts/run_browser_qualification.py: PASS, 12/12 gates
live parity: 8 responses / 858 leaves
web unit: 65 passed
strict Chromium: 41 passed
Chromium + Firefox qualification: 15 passed
digest-pinned WebKit: 7 passed
service / external GEQDSK: 62 / 13 passed
complete Python: 456 passed, 1 inherited FreeGS environment skip in 618.51 s
original checksums: all 3,618 passed
canonical gfile: 878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5
```

Final cold-context/runtime values: DCL p95 47.5 ms; FCP p95 152 ms; preview
dispatch p95 200.82 ms; response-visible p95 16.02 ms; exact admission 81.46 ms;
cancel terminal 353.51 ms; heap growth 2.74 MiB.

## Adversarial findings

- F001 resolved: response and signed manifest descriptor sets are identical.
- F002 resolved: actual login and all named full A/AA states run in every engine.
- F003 resolved: each Home timing sample uses a fresh browser context.
- F004 resolved: WebKit command uses exact tag plus SHA-256 digest.
- F005 resolved: a failed one-command gate atomically writes the failed step.
- Open Critical/Major/Minor: 0/0/0.

## Known limitations

- One qualified interactive case and bounded M6 current domain; no unrestricted
  free-boundary claim.
- Exact-X GEQDSK Q remains the documented last-interior hold.
- Imported hashes are integrity evidence, not server authorization.
- Automated axe is not complete WCAG certification.
- Campus desktop plus one exact worker remains one availability domain.
- Raw POP directories/PDF are immutable untracked inputs and must never be
  staged, edited, moved or deleted.

## Do not change

- Original sources/checksums, accepted outputs and canonical gfile.
- COCOS 3, `psi=Phi_p/(2*pi)`, signs, normalization, PF-current direction,
  `2*pi`, domain certificate and failure semantics.
- Single independently callable Python scientific Kernel.
- Secret values: never print, commit, log or embed them in browser assets.

## Next recommended milestone

M14 must first inventory current Cloudflare/account/DNS/Pages/Tunnel state using
redacted `.env` parsing, freeze rollback and least-privilege scope, then deploy
immutable static/API previews. Promote only after HTTPS, headers, auth, outage,
exact-job, backup/restore and rollback evidence passes. M15 performs a separate
production adversarial release review.
