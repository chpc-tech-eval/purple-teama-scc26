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
Pinned: Wazuh 4.14.10 (manager and agents), Suricata from EPEL. IDS mode only, no inline blocking. Git SHA used: `<git rev-parse --short HEAD>`
Run on `edge-01`, paste output:
```
sudo systemctl is-active wazuh-manager
sudo /var/ossec/bin/agent_control -l
sudo systemctl is-active suricata
sudo suricata -T -c /etc/suricata/suricata.yaml
sudo tail -n 20 /var/log/suricata/eve.json
```
### Fresh detection drill (authorised, benign)
Start time (UTC): `<fill>`   End time (UTC): `<fill>`
Action: one UDP packet with the marker text `SCC26-IDS-TEST` sent from `k8s-cp-01` to `edge-01` (private IP), port 9999.
```
sudo grep SCC26-IDS-TEST /var/log/suricata/eve.json | tail -n 3
sudo grep -i 'SCC26' /var/ossec/logs/alerts/alerts.json | tail -n 3
```
Paste output and the matching Grafana time window here.

## Part C: Student Project Platform
_Not started._

## Part D: Provenance
_Not started._
