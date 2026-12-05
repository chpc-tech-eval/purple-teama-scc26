# Release notes: Purple Team A, SCC26

Release of `dev` to `main` (Week 7, section 5). Written 5 December 2026.

## Final Git SHA
The release commit is the merge commit of the reviewed `dev` to `main` pull request and is recorded by the
Git tag `scc26-release`. All measurements in the paper were taken at or after `dev` commit `d8d9404`
(frozen baseline, `evidence/week6/README.md`); rehearsal run 2 was executed at `de8ee1f`.

## Architecture summary
Five Rocky Linux 9 instances on the Sebowa OpenStack cloud, created by Terraform and converged by Ansible.
`edge-01` is the only instance with a public address and exposes one port (WireGuard); it also runs DNS,
the host firewall, the Wazuh manager and Suricata. `api-lb-01` runs HAProxy in front of a kubeadm cluster
of one control-plane node and two workers with Cilium. Argo CD reconciles the cluster from `dev`;
credentials are committed only as SealedSecrets. Workloads: Cinder CSI, cert-manager with a team CA,
Traefik, Prometheus, Grafana and the Student Project Platform. Diagram: `evidence/week1/architecture.md`
and Fig. 1 of the paper.

## Image digests
| Image | Reference |
| --- | --- |
| Student Platform API | `ghcr.io/chpc-tech-eval/purple-teama-scc26/student-platform-api@sha256:c7b82033eb86d1752b50b6f44d7a94cda810ede2744747a6403190d9615ddd39` |
| Student Platform web | `ghcr.io/chpc-tech-eval/purple-teama-scc26/student-platform-web@sha256:9dbe747a9ad651e4cf6d358f6e078f6965912063caaf3cd44d7af44786b70855` |
| ACP API, Hermes worker | none: not issued, not deployed |

Third-party images running at the baseline are listed with their tags in `evidence/week6/README.md`.

## Experiment and run IDs
| Run | Date (UTC) | What | Status |
| --- | --- | --- | --- |
| `run-001-dryrun` | 2026-12-03 | 5 failed SSH logins, team hosts only | team rehearsal |
| `run-002-dryrun` | 2026-12-05 | 7 failed and 3 legitimate SSH logins with recorded ground truth | team rehearsal |

No instructor-assigned scenario was run, so there is no accepted assessed run. Evidence: `project/runs/`.

## Known limitations
See [KNOWN-LIMITATIONS.md](KNOWN-LIMITATIONS.md). In brief: the agent path (Week 4) is staged but not
deployed; the full teardown and rebuild (Week 6) was planned but not executed; results come from two small
rehearsals and support no general detection rate.

## How to rebuild
1. Private inputs: OpenStack credentials, `terraform.tfvars`, SSH and WireGuard keys, the private Ansible
   inventory, and the plaintext originals of every sealed secret ([SECRETS-AND-LOCAL-FILES.md](SECRETS-AND-LOCAL-FILES.md)).
2. Follow `evidence/week6/rebuild-runbook.md`: pre-teardown checklist (section A), then the fifteen stages
   (section E), recording times.
3. A new cluster has a new sealing key: fetch the certificate and re-seal every secret before the
   applications that need them can become healthy (runbook, section C).
4. Check the result against the conformance list (runbook, section G).

The infrastructure layer has been rebuilt from Git once (Week 1, `evidence/week1/troubleshooting.md`).
The full range has not.

## How to clean up resources
Only when instructed. Use the same declarative path that built it:
```bash
# RUN ON: WORKSTATION (Terraform owner), after the runbook's pre-teardown checklist
cd infrastructure/terraform/environment
terraform plan -destroy -out=destroy.tfplan
terraform show destroy.tfplan          # review with a second person
terraform apply destroy.tfplan
terraform state list                   # must be empty
openstack server list; openstack network list; openstack floating ip list
openstack volume list                  # volumes created for PVCs are NOT in Terraform: delete leftovers
```
Then revoke what outlives the cloud resources: the GHCR token used by `ghcr-pull`, the OpenStack
application credential used by the Cinder CSI driver, and each member's WireGuard key pair.
