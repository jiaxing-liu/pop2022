# Deployment and secrets policy

## Current secret boundary

The repository-local `.env` exists and may contain the Cloudflare API token for
`openfusionlab.com`. It is ignored by Git. Agents must not print, quote, commit,
copy into evidence, or expose its values in command arguments, screenshots,
browser bundles, generated downloads, or final messages.

Root `.dev.vars`, its variants, and `.wrangler/` are also ignored because
Wrangler/Workers tooling can place local secrets or account/deployment state
there. If another tool introduces a secret-bearing path, add and test its ignore
rule before the first credential is written.

`.env.example` documents names and non-secret policy values only. This
single-operator deployment may keep the Cloudflare token and protected password
in the ignored mode-`0600` `.env`; production containers still receive neither
raw value. A future CI deployment must use its secret store, never a tracked
dotenv file.

## Safe loading

- Do not run `source .env`; dotenv values are data, not shell code.
- Parse only named keys with a maintained dotenv library or a minimal parser that
  rejects commands, interpolation, duplicates, and malformed lines.
- Disable command tracing and redact request headers and environment dumps.
- Pass secrets through process environment/stdin, not literal command text.
- Verify presence and token status without displaying the token.
- Request/use the smallest Cloudflare permissions and resource scope that covers
  Pages deployment, custom-domain association, and only the required zone DNS.

Expected variables:

- `CLOUDFLARE_API_TOKEN`;
- `CLOUDFLARE_ACCOUNT_ID` when not safely discoverable;
- `CLOUDFLARE_ZONE` with the exact expected zone name;
- `OPENFUSIONLAB_PROTECTED_USERNAME` and
  `OPENFUSIONLAB_PROTECTED_PASSWORD` only if a protected surface is required.

The owner supplied the protected-surface credentials out of band and explicitly
authorized the ignored `.env`. Do not repeat the password in tracked files,
logs, evidence, argv or browser assets. Release runners parse it as literal data
and pass it only in child-process memory. The public documentation remains
public; only compute routes require the existing application login.

## External-change protocol

1. Read and save a redacted snapshot of current Pages projects, custom domains,
   relevant DNS records, redirects, and zone settings.
2. Verify token identity/status and permissions; stop deployment only if the
   account/zone cannot be identified unambiguously.
3. Build/test locally and deploy a preview URL first.
4. Run numerical parity, import/export, E2E, accessibility, visual, header, TLS,
   caching, and failure-state smoke checks against preview.
5. Produce an exact proposed external-state diff and rollback commands/data.
6. Apply only scoped Pages/custom-domain/DNS changes; preserve mail and unrelated
   records.
7. Poll deployment, certificate, DNS, redirect, and production smoke state with
   bounded retries; do not block indefinitely.
8. If verification fails, roll back and preserve evidence; never return an old
   deployment as new success.
9. Store only redacted IDs/status/hashes in the repository.

## Deployment choice gate

Cloudflare currently documents that Direct Upload projects cannot later switch
to Git integration. M14 therefore records the choice before creating the Pages
project. Because this repository has a GitHub remote and requires automatic
tests, Git integration or a GitHub Actions + Wrangler Direct Upload pipeline are
both candidates; the accepted M14 specification chooses one from actual account
and repository capabilities.

ADR-002 has already selected the service topology: Pages serves the static site
and `api.openfusionlab.com` reaches the local Compose API only through an
outbound Cloudflare Tunnel. The API container has no public host binding. M14
uses Pages Direct Upload and reads/diffs actual account/Tunnel/DNS state before
every external write.

M14 has now frozen Direct Upload, Wrangler `4.111.0`, cloudflared `2026.7.2`
by image digest, exact `api.openfusionlab.com -> http://api:8000` ingress and a
404 catch-all. The executable runbook is
[`CLOUDFLARE_DEPLOYMENT.md`](CLOUDFLARE_DEPLOYMENT.md). Private before/apply/
rollback state is hash-bound and must stay outside Git. Production Compose has
no host port; a separate maintenance override binds only `127.0.0.1` during
operator drills.

DNS promotion additionally consumes a fresh, self-digesting container evidence
record from outside Git. It verifies the live image IDs/build commit, complete
API readiness, zero host ports, the networkless worker, exact API/worker/
connector mounts and networks, mounted-secret type/owner/mode, and the main
immutable Pages deployment as the sole CORS origin. A previous smoke or a
restarted/different container cannot authorize promotion. The executable details
and ten-minute/four-hour freshness limits are in the Cloudflare runbook.

`SameSite=Strict` remains frozen. A `pages.dev` document is cross-site to
`api.openfusionlab.com`, so pre-apex evidence is limited to static validation,
public readiness, an exact protected-route OPTIONS preflight and a Python
protocol client. Complete browser authentication and downloads run only after
the final apex and API are same-site; no temporary DNS host or weaker cookie is
permitted.

The replacement account token passed token/Zone/DNS/Pages/Tunnel/config probes
and the live M14 sequence completed. The Pages project, healthy Tunnel, apex and
API records were created, rolled back and restored with unrelated DNS intact.
The API token was exposed in the operator conversation and is broader than
least privilege. It is not used by Pages delivery or Tunnel runtime after
configuration; revoke/rotate it and issue a resource-scoped Pages/Tunnel/DNS/
Zone token before M15.

## Authentication

- Production documentation/static examples are public.  Initial live compute is
  a protected beta because one exact solve consumes about 110 seconds of the
  single local worker.
- Protect preview, live compute and administrative endpoints without credentials
  embedded in JavaScript.  Tunnel connectivity is not authorization.
- Store only a strong one-way verifier or platform secret where a password check
  is unavoidable; use constant-time comparison and HTTPS-only transport.
- Never reuse the deployment API token for user authentication.
- The supplied password is read only from the protected local secret boundary
  and converted to an Argon2id verifier.  Never place the literal in Compose,
  database fixtures, docs, tests or final output.
- Use Secure/HttpOnly/SameSite sessions, CSRF protection, strict accepted-origin
  CORS and rate limits.  If Cloudflare Access is added, validate its signed
  application token at the connector/origin as an additional gate.
- The executable cookie/origin/CSRF/proxy contract is frozen in
  `LOCAL_CONTAINER_ARCHITECTURE.md`; implementations may tighten it but may not
  broaden origins, cookie scope or trusted proxy sources silently.

## Local data boundary

- Persistent state resides under an explicit host data root outside Git and
  outside container writable layers.
- Same-host SQLite WAL may be shared by API and one worker only on the local
  filesystem; never place it on NFS/network storage.
- Scientific artifacts are immutable/content-addressed and are published only
  after Kernel success and checksum manifest completion.
- Backups use SQLite online backup plus artifact SHA-256 manifests and are
  restored into a fresh root during drills.
- A same-NVMe copy is not disaster recovery.  A physically separate/off-host
  target is a final-release blocker, to be supplied/configured without putting
  credentials in Git.

## Incident response

If a token appears in Git, logs, terminal output, screenshots, or build artifacts,
stop the affected operation, revoke/rotate the token, purge exposed artifacts,
audit use, and record a redacted incident. Git history rewriting requires explicit
coordination and is never the first silent response.
