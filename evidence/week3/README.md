# Week 3 evidence

## Week 2 carry-over check (done at the start of Week 3)
Nothing from Weeks 1-2 conflicts with the Week 3 instructions. Additions Week 3 needs (not rework):
- edge nftables input chain currently allows only WireGuard and SSH: Wazuh agent ports (1514/1515) must be added to the `firewall` role.
- `edge.yml` has no `wazuh` / `suricata` roles or tags yet; `playbooks/wazuh-agents.yml` does not exist.
- Filebeat on edge-01 needs a reachable Wazuh indexer endpoint in Kubernetes (NodePort on the workers).
- Wazuh indexer memory request must fit worker capacity (check before deploying).
- Part A depends on the Week 2 `cinder-default` StorageClass and `scc26-ca` issuer, so the Week 2 PR must be merged and synced first.

## Part A: Prometheus and Grafana
Pinned: Prometheus chart 29.37.0, Grafana chart 10.5.15. Git SHA used: `<git rev-parse --short HEAD>`
```
kubectl -n argocd get applications
kubectl -n monitoring get pods,pvc
kubectl -n monitoring get svc
kubectl -n monitoring exec deploy/prometheus-server -c prometheus-server -- wget -qO- 'http://127.0.0.1:9090/api/v1/query?query=up'
```
Paste output here. Record which jobs/labels the real scrape config uses (do not guess PromQL labels):
```
kubectl -n monitoring exec deploy/prometheus-server -c prometheus-server -- wget -qO- 'http://127.0.0.1:9090/api/v1/targets' | head -c 3000
```
Grafana: screenshot of the `SCC26 Platform Overview` dashboard showing live data (loaded from Git, not built in the GUI).

## Part B: Wazuh and Suricata
_Not started._

## Part C: Student Project Platform
_Not started._

## Part D: Provenance
_Not started._
