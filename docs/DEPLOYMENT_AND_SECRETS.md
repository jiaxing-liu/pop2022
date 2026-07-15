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

`.env.example` documents names only. Production/CI secrets use the deployment
platform or repository secret store, never a tracked dotenv file.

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
- `CLOUDFLARE_ZONE_ID` when not safely discoverable;
- `OPENFUSIONLAB_PROTECTED_USERNAME` and
  `OPENFUSIONLAB_PROTECTED_PASSWORD` only if a protected surface is required.

The owner supplied the protected-surface credentials out of band in the task
conversation. Do not repeat the password in repository files. Use the requested
username and load the password only from a secret store. The public site should
not acquire a login merely because credentials are available.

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

## Authentication

- Production is public unless a later accepted requirement says otherwise.
- Protect preview or administrative endpoints at the edge, not with credentials
  embedded in JavaScript.
- Store only a strong one-way verifier or platform secret where a password check
  is unavoidable; use constant-time comparison and HTTPS-only transport.
- Never reuse the deployment API token for user authentication.

## Incident response

If a token appears in Git, logs, terminal output, screenshots, or build artifacts,
stop the affected operation, revoke/rotate the token, purge exposed artifacts,
audit use, and record a redacted incident. Git history rewriting requires explicit
coordination and is never the first silent response.
