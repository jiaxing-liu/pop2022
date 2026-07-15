# OFL-ARCH-001 — adversarial review

## Review identity

- Reviewer/context: Codex role-separated architecture, operations and security review
- Mode: detached worktree `/tmp/openfusionlab-arch-review`
- Base ref: `f99c744`
- Reviewed ref: `6ff197250aec5b62f19bba2ab65e918d8b2340f6`
- Review is read-only: yes
- Known independence limitation: same model family performed the review, but it
  reconstructed the task from the committed specification in a detached tree,
  did not read the builder report and made no implementation edits.

## Claim reconstructed from specification

The accepted architecture must be implementable as exactly one independently
callable Python scientific Kernel, a bounded and recoverable local service, and
a thin Pages client reached through an outbound Tunnel.  It must retain all
requested tasks, preserve frozen physics, prevent duplicate/partial/stale
success, protect credentials and data, and provide executable documentation
guards before the Kernel facade or service is built.

## Attacks performed

| Attack | Method/input | Evidence | Outcome |
|---|---|---|---|
| Single source/task preservation | Run checker and parse all numbered crosswalk rows | 45 exact rows; obsolete-port phrase mutations rejected | pass |
| Workload/resource plausibility | Compare M7 110.408 s/345.5 MiB data to API/worker limits and examine deadline mechanics | only cooperative stage-boundary cancellation is specified | F001 |
| Network reachability/bypass | Reconstruct Compose networks from diagram and service prose | one “private network only” must both isolate services and give `cloudflared` internet egress | F002 |
| Duplicate work/admission exhaustion | Simulate client timeout/retry and worker crash against stated job schema | request hash exists but no idempotency-key conflict rule or numeric queue/attempt limits | F003 |
| Cross-origin session attack | Treat Pages and API as separate origins; inspect cookie, CORS, preflight and CSRF contract | attributes are named but host scope, credentials/wildcard/null-origin and CSRF binding are absent | F004 |
| Container escape/blast radius | Search for UID, root filesystem, capability, privilege, Docker socket and mount requirements | no mandatory least-privilege container contract except `cloudflared` socket exclusion | F005 |
| Secret mutation | Append `OPENFUSIONLAB_PROTECTED_PASSWORD=sentinel-not-real` to supplied architecture text and run checker | checker still returned `success=true` | F006 |
| Backup atomicity | Interleave artifact rename, DB success, SQLite snapshot and artifact copy | immutable files precede DB success; snapshot enumerates referenced complete manifests | pass |
| SQLite/WAL portability | Check same-host writer model, local filesystem rule, online backup and restore | one writer, bounded transactions, local WAL and restore drill are explicit | pass |
| Offline/stale-result truth | Trace campus/Tunnel/API loss and client reconnect | Pages stays available, API state is explicit, no old-result substitution | pass |
| Frozen science/baseline | Inspect changed paths and convention statements | no solver/output/reference implementation changed; COCOS/sign/2*pi are inherited unchanged | pass |

## Findings

### OFL-ARCH-001-F001 — major — hard deadlines and cancellation are unenforceable

- Status: open
- Evidence: `LOCAL_CONTAINER_ARCHITECTURE.md` says the worker executes the
  scientific job and supports cooperative cancellation only between stages,
  while also promising a 15-minute deadline.  A blocked native/Python call in
  that process cannot observe either condition.
- Violated requirement and impact: bounded runtime and restart/cancel behavior;
  one hung solve can permanently consume the sole worker and make timeout a
  false operational claim.
- Required correction: supervise each exact job in a disposable child process,
  define graceful terminate/forced kill/lease/state behavior, resource limits
  and private-output cleanup.
- Required regression: architecture mutation/assertion for subprocess hard
  deadline and no publication after timeout/cancel.

### OFL-ARCH-001-F002 — major — Docker network model is internally ambiguous

- Status: open
- Evidence: the topology labels a “private Docker network only”, but
  `cloudflared` must also make outbound connections to Cloudflare.  An internal
  network blocks that egress; an ordinary shared bridge needlessly gives the
  worker the same edge adjacency.
- Violated requirement and impact: an implementation can either fail to connect
  or weaken isolation while still claiming conformity.
- Required correction: freeze distinct edge/backend network membership, no
  published ports, worker isolation and the narrow API listening interfaces.
- Required regression: document checker rejects a single ambiguous network and
  requires explicit edge/backend memberships.

### OFL-ARCH-001-F003 — major — admission and retry semantics permit duplicate expensive jobs

- Status: open
- Evidence: jobs have a request hash and “finite” limits, but no client
  idempotency-key behavior, numeric queue/per-owner bound or attempt ceiling is
  specified.  A POST retry after a lost response can enqueue the same 110-second
  solve twice.
- Violated requirement and impact: bounded capacity, reconnect semantics and
  deterministic job identity are not executable requirements.
- Required correction: define idempotency key plus canonical request hash
  uniqueness/conflict behavior and initial queue, active-job, attempt and retry
  limits with `429/409` responses.
- Required regression: mutations removing idempotency or numeric admission
  defaults must fail.

### OFL-ARCH-001-F004 — major — cross-origin session security is underspecified

- Status: open
- Evidence: Secure/HttpOnly/SameSite, CORS and CSRF are named, but the cookie
  domain/path, credentialed CORS response, wildcard/null-origin rejection,
  preflight and CSRF/session binding are not frozen for
  `openfusionlab.com -> api.openfusionlab.com`.
- Violated requirement and impact: two plausible implementations have different
  CSRF/subdomain and credential-leak properties.
- Required correction: define host-only cookie attributes, exact origin
  allowlist, credential rules, CSRF token binding/header, login/logout behavior
  and trusted-proxy header handling.
- Required regression: checker assertions and later API security tests for every
  rejected origin/credential path.

### OFL-ARCH-001-F005 — major — container privilege and mount boundaries are missing

- Status: open
- Evidence: no requirement for non-root UID/GID, read-only root filesystem,
  dropped capabilities, `no-new-privileges`, bounded writable mounts, secret
  files or absence of Docker socket across API/worker/backup.
- Violated requirement and impact: a web compromise can gain a larger host/data
  blast radius while still satisfying the current architecture.
- Required correction: freeze least-privilege defaults and per-service mount,
  network and secret access; document explicit exceptions.
- Required regression: architecture assertions plus later Compose inspection.

### OFL-ARCH-001-F006 — major — secret-literal guard has a false-pass path

- Status: open
- Evidence: injecting a sentinel password assignment into the architecture
  document leaves `.env.example` unchanged and
  `validate_documents(...)["success"]` remains true.
- Violated requirement and impact: the task explicitly claims documentation
  tests reject secret literals; a credential assignment can be committed outside
  the one checked file.
- Required correction: scan all supplied architecture/plan text for non-empty
  protected token/password assignments and add the demonstrated mutation.
- Required regression: the exact detached sentinel mutation must fail without
  embedding any real credential.

## Scope and baseline audit

- Next milestone was not started: yes; no Kernel facade, API, Compose or UI code.
- Frozen conventions/artifacts remain unchanged: yes; no scientific source or
  frozen output path is in the implementation diff.
- Dependency/provenance review: no dependency added; primary Cloudflare, Docker
  and SQLite documentation is linked directly.

## Review verdict

FAIL for acceptance while F001–F006 remain open.  The single-Kernel decision and
storage choice are sound, but their operational/security contract needs the six
repairs above and a focused detached re-review.
