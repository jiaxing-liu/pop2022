# OFL-OPS-004 — manual deployment update and operator handoff specification

## Goal

Provide one durable, secret-safe and executable operator runbook so a new
maintainer can update either the accepted Cloudflare Pages client or the
campus-host Python service, validate the result and recover from failure without
changing frozen science, unrelated infrastructure or persistent data.

## Context and baseline

- Base ref: `2876ce70eebf8d6e2c0abe52656dfcc7fb65132c` on `main`.
- The public client is a static Vite/React bundle deployed by Cloudflare Pages
  Direct Upload. A Git push alone does not publish the site.
- `api.openfusionlab.com` reaches the local `api:8000` container through an
  outbound-only Cloudflare Tunnel. The API publishes no host port and the
  worker has no network.
- The scientific implementation remains one independently callable Python
  Kernel. The browser contains transport, visualization and verified-download
  code, not a second solver.
- Current accepted identities are web `1.2.0`, service `1.3.0`, Kernel `1.1.0`,
  application image `openfusionlab-equilibrium-service:1.3.0-ui003` and Pages
  bundle `a40f15fd3a96610e0551cfa1b4295bdd678b25ee5f3e486732237106a290dc99`.
- Private state, secrets, data, artifacts and backups are outside Git. Release
  identifiers are a point-in-time inventory, not defaults to reuse blindly.

## Scope

In scope:

- Explain the deployed architecture, ownership boundaries and persistent-state
  locations.
- Document a front-end-only release from version bump through preview,
  production validation and Pages rollback.
- Document a service/Kernel release from pre-upgrade backup through unique
  image build, optional migration, replacement, validation and compatible
  rollback/restore.
- Record safe rules for `.env`, Git staging, Cloudflare state, immutable assets,
  Docker volumes and schema changes.
- Link the runbook from the primary README, Cloudflare reference and handoff.
- Add a focused executable documentation contract test.

Out of scope:

- Executing a live Pages, DNS, Tunnel, container, database or credential change.
- Modifying physics, numerics, COCOS, signs, units, `2*pi`, QPSI, GEQDSK or
  accepted scientific artifacts.
- M15 capacity/availability qualification, reverse LCFS, registration, a
  browser Kernel or any new product feature.
- Converting the existing Direct Upload Pages project to Git integration.

## Requirements and constraints

- `.env` is parsed as strict data. Never `source` it, print it, interpolate it
  into command lines or copy secret values into Git, logs, screenshots or
  evidence.
- Do not use `git add .`; the working tree intentionally contains untracked
  historical POP source trees. Stage exact intended paths only.
- Do not use `docker compose down -v`, volume prune, recursive runtime-root
  deletion or destructive Git commands.
- Every deployable frontend-byte change bumps the web semantic version because
  immutable asset URLs include the version namespace.
- A front-end-only release leaves the API, Tunnel and DNS unchanged. A routine
  service release leaves Pages, DNS and the connector unchanged.
- Database migration requires a verified online backup and fresh-root restore
  drill. Rolling an older image over a newer schema is forbidden unless explicit
  compatibility evidence exists; restoration may require the pre-migration
  backup.
- Any current deployment ID, image tag, source commit, bundle hash or private
  state filename must be re-inventoried before it is used as a future mutation
  precondition.
- The manual sequence must reuse repository CLIs and pinned dependencies rather
  than inventing dashboard-only or untracked steps.

## Physics/numerical contract

Not applicable as an implementation surface: this task changes documentation
and its regression check only. Frozen COCOS 3, `psi=Phi_p/(2*pi)`, signs,
normalization, `2*pi`, QPSI policy, array order and accepted scientific outputs
must remain unchanged. Source checksums and the single-Kernel guard provide the
baseline integrity path if a later release includes application bytes.

## Design contract

Not applicable: this task does not alter a page, component or visual asset. The
runbook is structured for keyboard/search-friendly Markdown with copyable
commands, explicit preconditions, stop conditions and recovery steps.

## Capabilities considered

| Skill/plugin/tool | Decision | Reason | Version/source if installed |
|---|---|---|---|
| `openfusionlab-delivery` | used | Required repository workflow and evidence gates | `.agents/skills/openfusionlab-delivery/SKILL.md` |
| `deployment.cloudflare_release` | used | Check commands against the actual Direct Upload and rollback CLI | repository module |
| Docker Compose | used | Accepted API/worker/connector lifecycle | host Compose v2 |
| Figma/image generation | skipped | No UI or image deliverable | not applicable |

## Risks and mitigations

| Risk | Impact | Mitigation/evidence |
|---|---|---|
| Stale IDs presented as reusable truth | Wrong deployment is promoted or rolled back | Label all identities as accepted snapshot values and require fresh inventory before mutation |
| Secret leakage in examples | Credential compromise | No literal values, no shell sourcing, automated forbidden-pattern and tracked-secret scans |
| Frontend update accidentally touches infrastructure | Unnecessary outage or DNS drift | Separate release lanes and list components that must remain unchanged |
| Schema rollback destroys or corrupts data | Persistent scientific/user data loss | Verified backup/restore before migration and data-aware rollback semantics |
| Historical untracked POP trees are staged | Original reference material enters or changes Git | Exact-path staging only; explicitly forbid `git add .` |
| Instructions drift from CLI | Handoff commands fail | Exercise CLI help, path/link checks and a documentation contract regression |

## Done when

- [ ] One runbook identifies the deployed topology, public endpoints, persistent
  roots, accepted identities and responsibility boundaries.
- [ ] Frontend update includes version bump, tests, build, asset freeze, preview,
  production validation, protocol/browser checks and Pages rollback.
- [ ] Service/Kernel update includes backup, optional migration, unique image,
  controlled replacement, readiness, protocol/browser checks and safe rollback.
- [ ] Dangerous operations and secret-handling rules are prominent and
  machine-checked.
- [ ] README, Cloudflare deployment reference and HANDOFF link to the runbook.
- [ ] Role-separated adversarial review has zero open Critical/Major finding.
- [ ] Workflow acceptance gate passes without touching live state or science.

## Decisions needed

None. The task records the already accepted Direct Upload plus campus-host
container architecture and does not authorize an architectural or physical
change.
