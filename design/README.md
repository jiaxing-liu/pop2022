# OpenFusionLab M10 design evidence

This directory freezes the product language and responsive compositions that
M11 must implement. It is deliberately a static, disposable composition source:
there is no API client, authentication, persistence, export code, or scientific
algorithm.

## Sources of truth

- `tokens.json`: semantic visual tokens; `prototype/tokens.css` is generated.
- `PRODUCT_CONTRACT.md`: information architecture, journeys, state matrix and
  responsive/content rules.
- `fixtures/explorer-states.json`: display-only values copied from accepted
  Kernel contracts plus explicit job/service failure states.
- `fixtures/plot-geometry.json`: generated display-only coordinate samples with
  source paths and SHA-256 provenance; browser code only maps them linearly.
- `prototype/`: high-fidelity static home and Explorer compositions.
- `evidence/`: deterministic screenshots, hashes and manual review.

## Reproduce

From the repository root:

```bash
npm install --prefix design --ignore-scripts --no-audit --no-fund
PLAYWRIGHT_BROWSERS_PATH=design/.browsers npm --prefix design exec playwright install chromium
node design/scripts/build-tokens.mjs
MPLCONFIGDIR=/tmp/openfusionlab-matplotlib python design/scripts/build-plot-fixture.py --check
npm --prefix design run validate
npm --prefix design run capture
```

The Playwright commands start only a loopback static file server. `node_modules`,
the project-local browser binary and transient reports are ignored. The pinned
dependency versions and licenses are documented in `PRODUCT_CONTRACT.md` and
locked in `package-lock.json`.

The official Figma skills are installed for a future session, but no Figma MCP
was callable during M10. Therefore no Figma file is claimed and repository
tokens/evidence remain the implementation source.
