# Known limitations and manual steps

Week 7 asks that every undocumented manual step becomes automation, documentation, an explicit
prerequisite or a tracked limitation. This is that list, as of 5 December 2026. The source of items 1-8 is
`evidence/week6/rebuild-runbook.md`, section F.

## Manual interventions and what became of each

| # | Manual step found | Disposition | Where |
| --- | --- | --- | --- |
| 1 | `wazuh_manager_address` missing from an existing private `all.yml` | **Documented** | [WORKSTATION-SETUP.md](WORKSTATION-SETUP.md) step 4 |
| 2 | Team hostnames do not resolve on a workstation (client config sets no DNS) | **Documented**; automation deferred | [WORKSTATION-SETUP.md](WORKSTATION-SETUP.md) step 7 |
| 3 | Team CA exported and trusted by hand on each workstation | **Documented**; an export task next to `--tags cert` is deferred | [WORKSTATION-SETUP.md](WORKSTATION-SETUP.md) step 7 |
| 4 | Image digests pasted by hand into manifests (a Git SHA was pasted once) | **Automated check** | `scripts/check_gitops.py`, workflow `gitops-check` |
| 5 | `ghcr-pull` created by hand (the token was pasted twice once) | **Prerequisite** documented; the scripted pattern exists for the ACP secrets only | `gitops/templates/acp-secrets.sh`, `platform/DEPLOY.md` |
| 6 | Nodes reported kubelet v1.36.6 on 2 December while the control-plane images are v1.36.4 | **Tracked, cause not established.** The role already pins `kubelet-{{ kube_version }}` (1.36.4), so the earlier proposed fix ("pin the package") was wrong. Check `rpm -q kubelet` on each node and any `kube_version` override in the private inventory. | `infrastructure/ansible/roles/kube_prereqs` |
| 7 | Cilium connectivity-test pods still running since Week 2 | **Tracked**; remove the test namespace from `k8s-cp-01` once the team agrees | `evidence/week6/README.md` (image list) |
| 8 | Week 3 README runs `wazuh-agents.yml` before the edge play; the playbook comment requires the edge play first | **Documented**: run `edge.yml --tags wazuh,suricata` first, then `wazuh-agents.yml` | `infrastructure/ansible/playbooks/wazuh-agents.yml` |
| 9 | A plain `ssh` to a private host fails; the team key is not the default key | **Documented** | [WORKSTATION-SETUP.md](WORKSTATION-SETUP.md) step 6 |
| 10 | `terraform destroy` does not remove Cinder volumes created for PVCs | **Documented** in the rebuild procedure | `evidence/week6/rebuild-runbook.md`, stage 2 |

## Incomplete work (not hidden)

| Item | State | Why | To finish |
| --- | --- | --- | --- |
| Week 4: Agent Control Plane and Hermes | staged in Git, not deployed | approved images and model endpoint were not issued | [gitops/staged/README.md](../gitops/staged/README.md), then platform integration and the three acceptance tests |
| Week 5: assigned scenario | not run | no scenario was issued; two team rehearsals exist | run with an analyst who does not know the scenario |
| Week 6: teardown and rebuild of the finished range | not executed | cluster in use, backups of four secret originals unconfirmed | `evidence/week6/rebuild-runbook.md` |
| Wazuh indexer and dashboard | not deployed | alerts are read from the manager log | Week 3 README step 7 |
| Run manifests | `status: planned`, blank times and commit | results were written to `evidence/results.txt` instead | copy the values into `manifest.yaml` |
| `evidence/week2`, `evidence/week3` | unfilled rows and sections | systems are deployed; the write-up was not finished | fill from the live cluster |

## Design limitations
- Single control plane; at build time all five instances shared one hypervisor.
- Suricata sees only traffic crossing `edge-01`; node-to-node traffic is visible through host telemetry only.
- Terraform state is a local file shared out of band, without locking (Sebowa has no object storage).
- `StrictHostKeyChecking=accept-new` is used for private hosts.
- Two layers of secret handling exist by design: Ansible private inventory for hosts, SealedSecrets for Kubernetes.
