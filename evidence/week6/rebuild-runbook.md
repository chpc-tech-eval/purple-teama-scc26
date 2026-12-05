# Week 6 rebuild runbook

Built from our own Week 1-3 READMEs, playbooks and evidence, not from memory.
Fill in the UTC times as each stage runs. Every surprise goes in the "Manual interventions" table.

Frozen baseline: `dev` at `d8d94049f4745a7c9ed6d0a760fbc1cd7854f939` (see `README.md` in this folder for the image list).

## A. Do not start the teardown until every box is ticked

- [ ] Whole team has agreed the teardown date and nobody has a run in progress.
- [ ] Week-5 run IDs and image digests are recorded (README: "before teardown").
- [ ] Each member has an encrypted backup of: SSH key, WireGuard key/config, `clouds.yaml`.
- [ ] Terraform owner has an encrypted backup of `terraform.tfstate`, `terraform.tfvars`, `inventories/private/`.
- [ ] Plaintext originals exist for EVERY sealed secret (see table B). Any that is lost is recreated first.
- [ ] Student Platform data: decided whether it must be preserved. If yes, `pg_dump` taken and stored privately.
- [ ] Sealed Secrets recovery path chosen and noted here: **fresh re-seal** (see C).
- [ ] `terraform plan` on the frozen commit says "No changes" (state matches reality before we destroy it).

## B. Sealed secrets and who holds the plaintext original

| SealedSecret | Namespace | Plaintext original | Holder |
| --- | --- | --- | --- |
| `cinder-csi-cloud-config` | kube-system | `cinder-csi-secret.yaml` | `<fill>` |
| `grafana-admin` | monitoring | `grafana-admin-secret.yaml` | `<fill>` |
| `student-platform` | student-platform | `student-platform-secret.yaml` | `<fill>` |
| `ghcr-pull` | student-platform | `ghcr-pull-secret.yaml` | Shav |
| `acp-db-owner`, `acp-db-app`, `acp-verification` | agent-control-plane | `acp-*-secret.yaml` | Ayush |
| `acp-signing` | student-platform | `acp-signing-secret.yaml` | Ayush |
| `acp-model` | agent-control-plane | not created yet (Week 4 blocked) | - |

## C. Sealed Secrets choice: fresh re-seal

The new cluster creates a new sealing key. We fetch the new public certificate
(`playbooks/argocd.yml --tags cert`) and re-seal every secret in table B from its plaintext original.
We do not export the controller's private key: it has never left the cluster and we keep it that way.
Consequence: between stage 10 and the re-seal PR being merged, Argo applications that need a secret
stay unhealthy. That is expected; record the duration.

## D. Things we already know will differ after a rebuild

| Item | Why | Action |
| --- | --- | --- |
| Edge floating IP | released by `terraform destroy`, a new one is allocated | update `Endpoint` in every WireGuard client config; update `hosts-bootstrap.yml` |
| SSH host keys | new VMs | remove old entries from `~/.ssh/known_hosts` for the five IPs |
| Sealing certificate | new controller key | re-fetch, re-seal (C) |
| Team CA (`scc26-ca`) | cert-manager creates a new root | re-export and re-trust on every laptop |
| Student Platform users | new empty database unless restored | register again or restore the dump |
| Cinder volumes | PVC volumes are created by the CSI driver, NOT by Terraform | delete the Argo apps' PVCs before destroy, or remove orphaned volumes afterwards (stage 2) |

## E. Stages (README "Rebuild order")

All commands RUN ON: WORKSTATION unless stated. Paths are relative to the repository root.

| # | Stage | Command / source | Start UTC | End UTC | Min |
| --- | --- | --- | --- | --- | --- |
| 1 | Terraform destroy | `cd infrastructure/terraform/environment` ; `terraform plan -destroy -out=destroy.tfplan` ; `terraform show destroy.tfplan` (review with a teammate) ; `terraform apply destroy.tfplan` | | | |
| 2 | Prove removal | `terraform state list` (empty) ; `openstack server list` ; `openstack network list` ; `openstack floating ip list` ; `openstack volume list` (delete orphaned PVC volumes) | | | |
| 3 | Terraform apply | set `bootstrap_ssh_cidrs` to your public IP in `terraform.tfvars` ; `terraform init` ; `terraform plan -out=tfplan` ; `terraform show tfplan` ; `terraform apply tfplan` ; `terraform plan` (No changes) ; `terraform output` | | | |
| 4 | Base bootstrap | fill `inventories/private/hosts-bootstrap.yml` from `terraform output` ; `ansible all -i inventories/private/hosts-bootstrap.yml -m ping` ; `ansible-playbook -i inventories/private/hosts-bootstrap.yml playbooks/bootstrap.yml` (run twice, second run `changed=0`) | | | |
| 5 | Edge private access | `ansible-playbook -i inventories/private/hosts-bootstrap.yml playbooks/edge.yml --tags wireguard,pihole,firewall` ; update client `Endpoint` ; `sudo wg-quick up ...` ; `ansible all -i inventories/private/hosts.yml -m ping` ; then set `bootstrap_ssh_cidrs = []` and `edge_fw_allow_public_ssh: false`, plan, apply, re-run firewall tag | | | |
| 6 | HAProxy | `ansible-playbook -i inventories/private/hosts.yml playbooks/api-lb.yml` | | | |
| 7 | Kubernetes prerequisites | `ansible-playbook -i inventories/private/hosts.yml playbooks/kubernetes-prereqs.yml` ; validate containerd/CRI on all nodes (week2 step 3) | | | |
| 8 | kubeadm + workers | `ansible-playbook -i inventories/private/hosts.yml playbooks/kubernetes.yml` ; on k8s-cp-01: `kubectl get nodes -o wide` | | | |
| 9 | Cilium | `ansible-playbook -i inventories/private/hosts.yml playbooks/cilium.yml` ; on k8s-cp-01: `cilium status` | | | |
| 10 | Argo + Sealed Secrets | `ansible-playbook -i inventories/private/hosts.yml playbooks/argocd.yml` ; `... playbooks/argocd.yml --tags cert` ; re-seal table B ; PR into `dev` | | | |
| 11 | Cinder persistence | on k8s-cp-01: `kubectl get storageclass` ; storage-test write / delete pod / read (evidence/week2) | | | |
| 12 | Monitoring + security | Argo: prometheus, grafana ; `ansible-playbook ... playbooks/edge.yml --tags wazuh,suricata` ; `ansible-playbook ... playbooks/wazuh-agents.yml` ; on edge-01: `agent_control -l`, Suricata smoke test | | | |
| 13 | Student Platform | on k8s-cp-01: `kubectl -n student-platform get pod,pvc,ingress,certificate` ; browser login ; persistence test (platform/DEPLOY.md step 6) | | | |
| 14 | ACP / Hermes | BLOCKED: Week 4 awaits instructor-approved images and model endpoint | | | |
| 15 | Week-5 workload | one accepted run from `project/runs/` | | | |
| | **Total** | | | | |

## F. Manual interventions (each one is a Week-7 fix)

Already known from catching a second laptop up to the team state on 2 December:

| # | What had to be done by hand | Proposed fix |
| --- | --- | --- |
| 1 | `wazuh_manager_address` missing from an existing private `all.yml` | role should fail early with a clear message; document in the Week-3 notes |
| 2 | Team hostnames do not resolve on laptops (WireGuard config sets no DNS) | add `DNS = <pi-hole>` to client configs, or document the `/etc/hosts` line |
| 3 | Team CA must be exported and trusted by hand on each laptop | add a `--tags ca` export task next to `--tags cert` |
| 4 | Image digests pasted by hand into `api.yaml` / `web.yaml` (a Git SHA was pasted once) | CI opens a PR with the digest, or a script validates 64 hex characters |
| 5 | `ghcr-pull` created by hand (token pasted twice once) | scripted template like `gitops/templates/acp-secrets.sh` |
| 6 | Kubelet reported v1.36.6 while the control plane images are v1.36.4 | cause not established: the role already pins `kubelet-{{ kube_version }}`; check `rpm -q kubelet` per node and any `kube_version` override in the private inventory |
| 7 | Cilium connectivity-test pods still running since Week 2 | delete the test namespace after the test |
| 8 | Week 3 README runs `wazuh-agents.yml` before the edge play; the playbook comment says the edge play must run first | settle one order and document it |
| | `<add during the rebuild>` | |

## G. Conformance test after rebuild (README, verbatim list)

- [ ] OpenStack topology matches documented design
- [ ] WireGuard/private admin path works
- [ ] Kubernetes API + nodes + Cilium healthy
- [ ] Cinder can provision a fresh PVC
- [ ] Argo reconciles team repo/dev
- [ ] Prometheus has live targets
- [ ] Wazuh/Suricata path passes a benign smoke test
- [ ] Student Platform login and DB persistence work
- [ ] ACP diagnostic reaches approved model and persists history (blocked, see stage 14)
- [ ] Week-5 project MVP produces at least one accepted run
