# Week 3 Part C evidence: Student Project Platform

Source commit (Git SHA): `<git rev-parse --short HEAD>`   CI run URL: `<paste>`
Images (immutable digests from the CI job summary):
- api: `ghcr.io/chpc-tech-eval/purple-teama-scc26/student-platform-api@sha256:<paste>`
- web: `ghcr.io/chpc-tech-eval/purple-teama-scc26/student-platform-web@sha256:<paste>`

## Deployment (paste output, RUN ON k8s-cp-01)
```
kubectl -n argocd get application student-platform
kubectl -n student-platform get pod,svc,pvc,ingress,certificate
```

## Browser path (DNS -> TLS -> Traefik -> web/api -> PostgreSQL)
Screenshot: login page over https with the team CA certificate, then the dashboard showing platform status.

## Persistence
Start (UTC): `<fill>`   End (UTC): `<fill>`
Paste the `select ... from users` output before and after `kubectl delete pod postgres-0`. Do not paste password hashes.

## Troubleshooting note (at least one real problem encountered)
`<fill>`
