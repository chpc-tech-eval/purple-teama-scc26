# Wazuh indexer and dashboard (issue #20, Week 3 Part B step 7)

**Status: DRAFT, not deployed, not tested on the cluster.** The Application is staged in
`gitops/staged/wazuh.application.yaml`, so nothing here runs until someone moves it to
`gitops/applications/`.

## Design
- Wazuh **manager stays on edge-01**. Only a single-node **indexer** (StatefulSet, 5Gi on `cinder-default`)
  and the **dashboard** (Deployment) run in the `wazuh` namespace.
- Manifests are vendored from `wazuh/wazuh-kubernetes` tag `v4.14.10` (matches the manager, 4.14.10),
  trimmed to indexer + dashboard, sized like upstream's single-node "local-env" variant
  (indexer 500m/1Gi request, 1 CPU/2Gi limit, 1g heap; dashboard 250m/512Mi, 500m/1Gi limit).
- Upstream default passwords and demo users are **not** used. Certificates and passwords are generated
  privately by `gitops/templates/wazuh-secrets.sh` and committed only as SealedSecrets.
- Dashboard: TLS ends at Traefik (`scc26-ca`) at `wazuh.purple-teama.scc26.lan`. Indexer REST is exposed
  as NodePort `30920` for Filebeat on edge-01.

## Gates before activating (do not skip)
1. Team approval from Ayush. The paper and frozen baseline (`d8d9404`) say no indexer or dashboard is deployed.
2. Worker headroom: free memory of at least 4 GiB on one worker (Grafana Explore:
   `node_memory_MemAvailable_bytes / 1024^3`). Also confirm the Cinder quota allows another 5Gi volume.
3. Set `vm.max_map_count=262144` on the workers (the indexer will not start below it). Both workers were
   measured at the Linux default of 65530. Use the ad-hoc Ansible command in "Kernel setting" below, and commit
   the matching line in `roles/kube_prereqs/defaults/main.yml`.
4. Images exist: `wazuh/wazuh-indexer:4.14.10` and `wazuh/wazuh-dashboard:4.14.10` on Docker Hub.

## Steps
1. **Secrets** (workstation):
   ```bash
   bash gitops/templates/wazuh-secrets.sh generate
   bash gitops/templates/wazuh-secrets.sh api      # the Wazuh API user/password already set on edge-01
   bash gitops/templates/wazuh-secrets.sh seal
   bash gitops/templates/wazuh-secrets.sh status
   ```
   Back up `~/.config/scc26-secrets/` privately. Never paste anything from it in chat.
2. Replace `REPLACE_EDGE01_ADDRESS` in `dashboard-deployment.yaml` with edge-01's management address.
3. `git add` the named files only (the six `*-sealed.yaml`, the manifests, the script, the staged app), check
   `git diff --cached` shows **no plaintext**, then PR into `dev`.
4. **Activate** in a second small PR: move `gitops/staged/wazuh.application.yaml` to `gitops/applications/`.
5. **Verify** (`k8s-cp-01`): `kubectl -n wazuh get pods,pvc,svc,ingress` and
   `kubectl -n wazuh get events --sort-by=.lastTimestamp | tail -n 40`. The indexer can take several minutes.
6. **Indexer health** (workstation, VPN up; password read from the private file, not typed or printed):
   ```bash
   curl -sk -u admin:"$(cat ~/.config/scc26-secrets/wazuh-indexer-admin.password)" \
     "https://10.20.20.21:30920/_cluster/health?pretty"
   ```
   Expect `green` or `yellow` (single node). This also proves the NodePort path Filebeat will use.
7. **Dashboard** (until DNS exists): on `k8s-cp-01` run
   `kubectl -n wazuh port-forward svc/dashboard 5601:5601`, tunnel with `ssh -L 5601:127.0.0.1:5601`,
   open `http://localhost:5601`, log in as `admin`.

## Kernel setting (do this right before activating)
Do NOT re-run the whole `kubernetes-prereqs.yml` playbook for this: the role pins `kubelet-1.36.4` and the
workers report v1.36.6 (issue #16), so a full run could try to change packages. Use this one setting only,
writing to the same file the role uses so a later full run changes nothing:
```bash
cd infrastructure/ansible
ansible workers -i inventories/private/hosts.yml -b -m ansible.posix.sysctl \
  -a "name=vm.max_map_count value=262144 sysctl_file=/etc/sysctl.d/99-kubernetes.conf state=present reload=true"
ansible workers -i inventories/private/hosts.yml -b -m command -a "sysctl vm.max_map_count"
```
Expect `CHANGED` then `vm.max_map_count = 262144` on both workers.

## Phase 2 (not drafted): Filebeat on edge-01
New Ansible tasks to install Filebeat (use the Wazuh-documented version for 4.14.10, not guessed) and ship
alerts to `https://<worker>:30920` using the private `filebeat.pem`, `filebeat-key.pem` and `root-ca.pem`
from `~/.config/scc26-secrets/wazuh-certs/`. Also needed: DNS for the dashboard name via Pi-hole (#14).
**Done means** a real drill alert (for example your failed-login test) is visible in the dashboard, with a
timestamped screenshot as evidence. Pods running is not enough.

## Open decisions and things I could not verify
- Busybox init images need digest pins like the other platform images.
- Dashboard variable names (`WAZUH_API_URL`, `API_PORT`, `API_USERNAME`) are copied from upstream and the
  manager-on-edge-01 setup is not covered by upstream docs. Check the 4.14.10 image before activating.
- edge-01's firewall must allow the Wazuh API (port 55000) from the Kubernetes network.
- Plain HTTP between Traefik and the dashboard is acceptable for the POC, not for production.
- Anything exposed by NodePort is reachable from every node address on the private networks. Auth and TLS
  protect it; consider a NetworkPolicy later.

## Rollback
Delete the Application (or move the file back to `gitops/staged/`) and Argo prunes the resources. Check the
PVC reclaim policy before assuming the volume is deleted.
