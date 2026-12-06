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

```
[rocky@edge-01 ~]$ sudo systemctl is-active wazuh-manager
sudo /var/ossec/bin/agent_control -l
sudo systemctl is-active suricata
sudo suricata -T -c /etc/suricata/suricata.yaml
sudo tail -n 20 /var/log/suricata/eve.json
active

Wazuh agent_control. List of available agents:
   ID: 000, Name: edge-01 (server), IP: 127.0.0.1, Active/Local
   ID: 001, Name: api-lb-01, IP: any, Active
   ID: 002, Name: k8s-cp-01, IP: any, Active
   ID: 003, Name: k8s-worker-01, IP: any, Active
   ID: 004, Name: k8s-worker-02, IP: any, Active

List of agentless devices:

active
i: suricata: This is Suricata version 7.0.17 RELEASE running in SYSTEM mode
i: suricata: Configuration provided was successfully loaded. Exiting.
[rocky@edge-01 ~]$ sudo grep -a nosuchuser /var/ossec/logs/alerts/alerts.json | tail -n 2
{"timestamp":"2026-12-01T13:42:04.768+0200","rule":{"level":5,"description":"sshd: Attempt to login using a non-existent user","id":"5710","mitre":{"id":["T1110.001","T1021.004"],"tactic":["Credential Access","Lateral Movement"],"technique":["Password Guessing","SSH"]},"firedtimes":1,"mail":false,"groups":["syslog","sshd","authentication_failed","invalid_login"],"gdpr":["IV_35.7.d","IV_32.2"],"gpg13":["7.1"],"hipaa":["164.312.b"],"nist_800_53":["AU.14","AC.7","AU.6"],"pci_dss":["10.2.4","10.2.5","10.6.1"],"tsc":["CC6.1","CC6.8","CC7.2","CC7.3"]},"agent":{"id":"003","name":"k8s-worker-01","ip":"10.20.20.21"},"manager":{"name":"edge-01"},"id":"1796125324.3126267","full_log":"Dec 01 11:42:04 k8s-worker-01 sshd[96170]: Invalid user nosuchuser from 10.20.99.13 port 51671","predecoder":{"program_name":"sshd","timestamp":"Dec 01 11:42:04","hostname":"k8s-worker-01"},"decoder":{"parent":"sshd","name":"sshd"},"data":{"srcip":"10.20.99.13","srcport":"51671","srcuser":"nosuchuser"},"location":"journald"}
{"timestamp":"2026-12-01T13:53:10.361+0200","rule":{"level":3,"description":"Successful sudo to ROOT executed.","id":"5402","mitre":{"id":["T1548.003"],"tactic":["Privilege Escalation","Defense Evasion"],"technique":["Sudo and Sudo Caching"]},"firedtimes":2,"mail":false,"groups":["syslog","sudo"],"pci_dss":["10.2.5","10.2.2"],"gpg13":["7.6","7.8","7.13"],"gdpr":["IV_32.2"],"hipaa":["164.312.b"],"nist_800_53":["AU.14","AC.7","AC.6"],"tsc":["CC6.8","CC7.2","CC7.3"]},"agent":{"id":"000","name":"edge-01"},"manager":{"name":"edge-01"},"id":"1796125990.3133413","full_log":"Dec 01 11:53:09 edge-01 sudo[76515]:    rocky : TTY=pts/0 ; PWD=/home/rocky ; USER=root ; COMMAND=/bin/grep -a nosuchuser /var/ossec/logs/alerts/alerts.json","predecoder":{"program_name":"sudo","timestamp":"Dec 01 11:53:09","hostname":"edge-01"},"decoder":{"parent":"sudo","name":"sudo","ftscomment":"First time user executed the sudo command"},"data":{"srcuser":"rocky","dstuser":"root","tty":"pts/0","pwd":"/home/rocky","command":"/bin/grep -a nosuchuser /var/ossec/logs/alerts/alerts.json"},"location":"journald"}
[rocky@edge-01 ~]$ 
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
