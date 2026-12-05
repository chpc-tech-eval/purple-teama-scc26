# Upstream boundary review (Week 7, section 4)

Where each reusable finding belongs. These are proposals to raise as small focused issues, not changes
we have made to anyone else's repository.

| Finding | Evidence here | Belongs in | Proposal |
| --- | --- | --- | --- |
| The reference migration Job reads `acp1.schema_version` before migrating, which cannot succeed on a new, empty database | `gitops/resources/agent-control-plane/migrate-job.yaml`, `evidence/week4/README.md` | `infra-hpc-qc-k8s` | Treat a missing schema as version 0, or document that the gate is for upgrades only |
| The fixed diagnostic queries the namespace `quantum-platform`, and the API expects issuer and subject values with the same name | `evidence/week4/README.md` ("Open question") | `agent-control-plane` | Make the diagnostic namespace and the issuer configurable so a student platform in another namespace can use unmodified images |
| A hand-pasted image digest can be syntactically invalid and is only caught when the pod fails | `scripts/check_gitops.py` | `infra-hpc-qc-k8s` (as an optional CI step) | Offer the digest and placeholder check as a reusable lint |
| Suricata wrote no events until its log files were owned by the `suricata` user | pull request #9 (`fix/suricata-log-perms`) | `infra-hpc-qc-k8s` if its role has the same package default | Check whether the upstream role is affected |
| `terraform destroy` leaves Cinder volumes created by the CSI driver | `evidence/week6/rebuild-runbook.md` | student programme documentation (Week 6 README) | Add a "delete PVCs or check `openstack volume list`" step to the rebuild order |
| Catching a second workstation up needs steps no README lists | [WORKSTATION-SETUP.md](WORKSTATION-SETUP.md) | student programme documentation | Add a short "second workstation" section to Week 1 |

Student-only material that stays here: the rehearsal runs, the paper and poster, the team runbook.
Nothing in this repository was copied into an upstream repository.
