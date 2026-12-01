# Student Platform: build, deploy and verify (Week 3, Part C)

Stack: Astro static frontend (nginx) -> FastAPI API -> PostgreSQL on a Cinder PVC.
Auth: server-side sessions in PostgreSQL, `HttpOnly` + `Secure` + `SameSite=Lax` cookie, scrypt password hashes.
Safe status view: `/api/status` returns API/DB health, counts and Prometheus target counts. No cluster credentials anywhere.

## 0. Test locally (optional)
```bash
# RUN ON: WORKSTATION
docker run -d --name pg -e POSTGRES_USER=platform -e POSTGRES_PASSWORD=testpw -e POSTGRES_DB=platform -p 5432:5432 postgres:17.5-alpine
cd platform/api && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
TEST_DB_HOST=localhost TEST_DB_PASSWORD=testpw python -m pytest -q
cd ../frontend && npm ci && npm run build
```

## 1. Build images in GitHub
Push your branch. The `platform` workflow tests, builds and pushes `ghcr.io/chpc-tech-eval/purple-teama-scc26/student-platform-{api,web}:sha-<commit>`.
Open the run's **Summary** and copy both `...@sha256:<digest>` lines.
If the packages are private, give the cluster a read-only pull secret (see the comment in `api.yaml`), or make the packages public.

## 2. Pin the digests
```bash
# RUN ON: WORKSTATION
sed -i '' 's|student-platform-api@sha256:REPLACE_WITH_DIGEST_FROM_CI|student-platform-api@sha256:<API_DIGEST>|' gitops/resources/student-platform/api.yaml
sed -i '' 's|student-platform-web@sha256:REPLACE_WITH_DIGEST_FROM_CI|student-platform-web@sha256:<WEB_DIGEST>|' gitops/resources/student-platform/web.yaml
grep -rn REPLACE_WITH gitops/resources/student-platform   # must print nothing
```

## 3. Seal the credentials (never commit the plain file)
```bash
# RUN ON: WORKSTATION
cp gitops/templates/student-platform-secret.example.yaml ~/.config/scc26-secrets/student-platform-secret.yaml
chmod 600 ~/.config/scc26-secrets/student-platform-secret.yaml
$EDITOR ~/.config/scc26-secrets/student-platform-secret.yaml     # real password + invite code
kubeseal --cert ~/.config/scc26-secrets/<team>-sealed-secrets.cert --format yaml \
  < ~/.config/scc26-secrets/student-platform-secret.yaml \
  > gitops/resources/student-platform/student-platform-sealed.yaml
grep -c 'kind: SealedSecret' gitops/resources/student-platform/student-platform-sealed.yaml   # 1
grep -n -E 'stringData|password' gitops/resources/student-platform/student-platform-sealed.yaml # nothing plain
```

## 4. PR into `dev`, then verify
After merge Argo creates the `student-platform` application.
```bash
# RUN ON: k8s-cp-01
kubectl -n argocd get application student-platform
kubectl -n student-platform get pod,svc,pvc,ingress,certificate
kubectl -n student-platform get events --sort-by=.lastTimestamp | tail -n 40
kubectl -n student-platform get deploy api web -o jsonpath='{range .items[*]}{.metadata.name}{"  "}{.spec.template.spec.containers[0].image}{"\n"}{end}'
```
Expected: `postgres-0`, `api` and `web` Ready, PVC `data-postgres-0` Bound, certificate `platform-tls` Ready.

## 5. Browser path
Add a name record (Pi-hole -> Local DNS, or `/etc/hosts` for a quick test) mapping `platform.purple-teama.scc26.lan` to a worker IP, e.g. `10.20.20.21`, with the VPN up. Trust the team CA in your browser (public certificate only):
```bash
# RUN ON: k8s-cp-01
kubectl -n cert-manager get secret scc26-ca-root -o jsonpath='{.data.ca\.crt}' | base64 -d
```
Open `https://platform.purple-teama.scc26.lan:30443/`, register (invite code), sign out, sign in, edit your display name.

## 6. Prove persistence
```bash
# RUN ON: k8s-cp-01
kubectl -n student-platform exec postgres-0 -- psql -U platform -d platform -c "select email, display_name, created_at from users"
kubectl -n student-platform delete pod postgres-0
kubectl -n student-platform get pods -w          # wait for postgres-0 Running 1/1
kubectl -n student-platform exec postgres-0 -- psql -U platform -d platform -c "select email, display_name, created_at from users"
```
The same rows must come back, and signing in through the browser must still work.

## Known limits (POC)
- Login throttling is in-memory, so the API runs one replica.
- The schema is created at API start-up (idempotent, advisory-locked) instead of a migration Job.
- Postgres has no backup job yet; the PVC is the only copy.
- Base images are pinned by tag, not digest. Pin digests once the accepted deployment is chosen.
