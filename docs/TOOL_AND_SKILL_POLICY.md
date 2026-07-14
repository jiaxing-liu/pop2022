# Tool, skill, and plugin policy

## Principle

Use specialist capabilities when they materially improve correctness, design,
artifact quality, or reproducibility. Selection is evidence-based, task-scoped,
and recorded in each manifest; installing more tools is not itself progress.

## Required decision record

For every material task, record each relevant capability with:

- exact name and kind (`skill`, `plugin`, `tool`, or `dependency`);
- `used`, `skipped`, or `unavailable`;
- why it improves the result or why it is inappropriate;
- version/source/permissions when installed;
- whether it is development-only or runtime.

Never say a plugin was used merely because it was mentioned in a plan. Verify its
callable skill/tool in the active session.

## Routing guide

| Work | Preferred capability | Boundary |
|---|---|---|
| Repeated repository delivery | `openfusionlab-delivery` | Mandatory for material changes |
| Codex/OpenAI workflow facts | `openai-docs` | Use current official documentation |
| New reusable skill | `skill-creator` | Validate generated skill; no redundant docs |
| Figma design system/components | `figma:figma-generate-library` + `figma:figma-use` | Establish variables/tokens before components |
| Full Figma page/panel | `figma:figma-generate-design` + `figma:figma-use` | Reuse library tokens/components |
| Figma motion | motion skills + `figma-use` | Only intentional, accessible motion |
| Raster illustration/texture | `imagegen` | Not for charts, icons, SVG, or UI primitives |
| PDF source/output | `pdf` | Render pages for formula/layout verification |
| Research notebook | `jupyter-notebook` | Keep production algorithms in importable modules |
| Browser validation | Playwright + axe | Pin environment; combine automation and manual review |

## Installing a new plugin or dependency

Before installation, confirm:

1. exact package identity and official or auditable source;
2. license and compatibility with repository use;
3. active maintenance and pinned version;
4. requested filesystem/network/account permissions;
5. no unnecessary data exfiltration or cloud dependency;
6. no existing installed capability already covers the need;
7. development-only isolation unless an ADR approves runtime use.

Install only in the project environment. Record commands and versions. Do not
copy a third-party implementation into the repository and call it independent.

## UI-specific policy

At M6, inventory the actually available design skills/plugins again because the
catalogue can change. The current Figma suite is the planned default. The owner's
example “Opendesign” remains a candidate name, not an installed dependency; use it
only if an exact, trustworthy plugin is discoverable and better for a defined
task.

Design tools create source artifacts, not acceptance. Coded output still requires
responsive screenshots, visual regression, accessibility checks, scientific
parity, and adversarial review.

## Supply-chain and provenance

- Pin validation and build dependencies at release qualification.
- Retain license/provenance/checksum for external fixtures and material assets.
- Do not commit credentials, personal tokens, plugin caches, or generated private
  account data.
- Treat tool output as untrusted until inspected and tested.
