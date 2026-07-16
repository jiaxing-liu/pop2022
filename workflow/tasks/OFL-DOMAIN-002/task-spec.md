# OFL-DOMAIN-002 — equilibrium subdomain migration and two-mode release

## Outcome

Make `https://equilibrium.openfusionlab.com` the primary address for the
accepted two-mode Equilibrium Explorer. Cloudflare Pages serves the static
client; `https://api.openfusionlab.com` continues through the existing outbound
Tunnel to the campus-host API and one networkless Python Kernel worker. Local
SQLite, artifacts, secrets and backups remain bind-mounted outside Git.

## Ordered release

1. Freeze `bf07ab4`, pass the specification gate, and capture current Git,
   Pages, domains, DNS, Tunnel, container, data and backup state without secrets.
2. Add a fail-closed domain-migration tool with redacted plan/apply/rollback
   journals and mutation tests. It may create only the exact Pages association
   and proxied `equilibrium.openfusionlab.com -> openfusionlab.pages.dev` CNAME.
3. Update browser canonical/legacy-origin behavior, production host validators,
   headers and live target-design qualification. The root host remains a
   compatibility alias and redirects path/query/hash to the new origin.
4. Build and freeze a preview asset bundle, upload a non-production Pages branch,
   and validate hashes, headers, CSP, SPA routes, responsive layout and API-offline
   truth before production changes.
5. Take an online database/artifact backup, verify it, and prove no active job.
   Build a versioned service image at the accepted code ref. Recreate API/worker
   with schema v3 and exact root/new CORS; leave cloudflared ingress unchanged.
6. Add/activate the new Pages domain, upload the exact main bundle, and run public
   readiness plus protected preflight and protocol checks.
7. Run real same-site Chromium at the new origin: login, current preview/exact,
   target forward solve, warning/failure truth, manifest and artifact verification,
   exact GEQDSK, desktop/mobile/reflow and axe checks.
8. Stop only the connector, verify the static site remains truthful with no stale
   result, restart it, and requalify.
9. Rehearse Pages rollback and the task-created domain/DNS inverse, verify all
   unrelated records unchanged, then restore the accepted deployment and repeat
   live tests.
10. Perform fresh-context adversarial review, repair every Critical/Major issue,
    run complete gates, accept, merge to main, tag and stop.

## Failure and rollback

- No Cloudflare mutation without a current before snapshot and private pre-write
  journal outside Git.
- If domain activation, TLS, CORS, container readiness, migration, asset hash,
  auth, exact/forward solve, download integrity or outage truth fails, do not
  declare success. Restore the previous Pages production ref and previous
  container image/environment; delete only a task-created equilibrium CNAME and
  Pages association whose live projection still exactly matches the journal.
- Never delete volumes, raw POP material, database rows, artifact bundles,
  backups, historical deployments, the existing root domain, API DNS or Tunnel.

## Acceptance evidence

Evidence must include versions, commit/image/bundle hashes, redacted before and
after state hashes, exact DNS/domain projections, backup manifest, schema/data
integrity, container security/readiness, remote header/TLS/CORS results, both
scientific workflows, verified downloads, outage behavior, rollback/restoration,
all tests, source checksums and the canonical gfile SHA-256.

Registration and multi-user management are deliberately not part of this task;
the existing protected single-operator account remains unchanged.
