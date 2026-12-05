# Week 4 evidence

**Status: desired state staged in Git, not deployed.** The Week 4 README requires instructor-approved ACP and
Hermes images and an approved model endpoint. They were requested on 2 December 2026 and had not been issued
when this record was written (5 December 2026). Nothing below claims a result that was not produced.

## Part A: upstream software record
| Item | Value |
| --- | --- |
| ACP API image digest | not issued (blocked) |
| Hermes worker image digest | not issued (blocked) |
| Student Platform image digest (api) | `sha256:c7b82033eb86d1752b50b6f44d7a94cda810ede2744747a6403190d9615ddd39` |
| Student Platform image digest (web) | `sha256:9dbe747a9ad651e4cf6d358f6e078f6965912063caaf3cd44d7af44786b70855` |
| ACP schema/migration version | unknown until the approved image is known |
| Approved model logical ID | not issued (blocked) |
| Model base URL (non-secret) | not issued (blocked) |
| Reference used for the manifests | `nyameko/infra-hpc-qc-k8s`, `argocd/resources/agent-control-plane` (named in `docs/UPSTREAM-REFERENCE-MAP.md`) |

## What was done (README deployment order)
| Step | Status | Where |
| --- | --- | --- |
| 1. Approved immutable image references | **blocked** | requested from the instructor |
| 2. Approved model endpoint and network path | **blocked** | requested from the instructor |
| 3. Prepare DB and signing secrets privately | done | `gitops/templates/acp-secrets.sh generate` (Ed25519 key pair, two DB passwords; plaintext outside Git) |
| 4. Seal on the workstation | done for 4 of 5 | `acp-db-owner`, `acp-db-app`, `acp-verification`, `acp-signing`; `acp-model` waits for the key |
| 5. Commit only non-secret desired state | done | `gitops/resources/agent-control-plane/`, `gitops/staged/` |
| 6-9. Namespace, storage, policies, PostgreSQL, migration, API, worker | manifests written, not applied | same directory; wave order in its README |
| 10. Student Platform server-side integration | not started | depends on the image contract (see "Open question") |
| 11-13. End-to-end, failure and restart tests | not run | need a deployed system |
| 14. Provenance record | partial | this file |
| 15. PR into `dev` | staged form only | Application kept in `gitops/staged/`, so the merge changes nothing on the cluster |

## Acceptance gate
| Gate | Result |
| --- | --- |
| GitOps: desired state and encrypted secrets reproducible from repo/private inputs | **partly met**: manifests, sealing script and four SealedSecrets are in Git; model secret and image values missing |
| DB: dedicated ACP PostgreSQL healthy and persistent | not met (not deployed) |
| API: health/readiness pass; authenticated task accepted | not met (not deployed) |
| Worker: singleton Hermes healthy with persistent profile | not met (not deployed) |
| Inference: approved A100/H200 endpoint used remotely | not met (no endpoint issued) |
| Evidence: fixed diagnostic persists deterministic evidence | not met (not deployed) |
| UI: Student Platform shows task/run/result | not met (integration not started) |
| Failure: controlled failure is explicit | not met (not deployed) |
| Restart: recreated worker preserves history | not met (not deployed) |
| Security: no forbidden privilege or secret exposure | **met for the manifests** (static review below); not verified at runtime |
| PR: reviewed and merged into `dev` | staged form |

## Security checklist (static review of the committed manifests)
Checked with `grep` against `gitops/resources/agent-control-plane/*.yaml`; none of this has been observed on a running pod.

| README requirement | Finding |
| --- | --- |
| ACP DB is not publicly exposed | `ClusterIP` Service only; `acp-database-ingress` admits only pods labelled api, worker or migration, port 5432 |
| ACP API is not directly public | `ClusterIP` Service, no Ingress; `acp-api-from-platform` admits only `student-platform` pods labelled `app=api`, port 8080 |
| Hermes has no ServiceAccount token unless explicitly needed | `automountServiceAccountToken: false` on the API, worker, PostgreSQL and migration pods |
| Hermes has no host path / runtime socket | no `hostPath` volume in any manifest; worker volumes are its own PVC and `emptyDir` |
| Hermes has no OpenStack credential | not mounted; the worker references only `acp-db-app` and `acp-model` |
| No shell-as-an-agent-tool path | not verifiable from manifests; property of the approved image |
| Migration/owner DB credential separate from the API/worker credential | `acp-db-owner` is referenced by PostgreSQL and the migration Job only; the API and worker reference `acp-db-app` |
| Model secret and signing private key are not in Git | `acp-model` not created yet; `acp-signing` exists in Git only as a SealedSecret; plaintext check in the sealing script refuses output containing `PRIVATE KEY`, `stringData` or a database URL |
| Raw user prompts are not logged by default | not verifiable from manifests |
| Containers | `runAsNonRoot`, `allowPrivilegeEscalation: false`, all capabilities dropped on every container; read-only root filesystem on API, worker and migration; no `privileged` |
| Egress | default-deny namespace policy; worker may reach DNS, ACP PostgreSQL, the Prometheus server pod on 9090 and one model endpoint as a single `/32` (placeholder until issued) |

## Open question raised with the instructor
In the public ACP source the fixed diagnostic queries the namespace `quantum-platform`, and the API expects
the issuer `quantum-platform`. This cluster's platform runs in `student-platform`. Whether the approved
images are a student build decides how the Student Platform must sign its assertions and whether the
diagnostic can return data here. The platform-side integration (README step 10) waits on that answer.

## Deviation from the upstream reference
The reference migration Job reads `acp1.schema_version` before migrating, to gate upgrades of an existing
database. On a new database that table does not exist, so the staged Job runs the image's own
checksum-checked migration driver directly (`python -m agent_control_plane.migrate`).

## Troubleshooting notes (real problems met while preparing Week 4)
- The Student Platform was `Degraded` on 2 December: `web.yaml` carried a Git commit SHA where the image
  digest belongs (`InvalidImageName`), and the `ghcr-pull` secret held the registry token pasted twice
  (`401 Unauthorized`). Both were corrected by pull request; the platform is the only caller ACP accepts,
  so it had to be healthy first.
- A second workstation could not reach the hosts until its own WireGuard tunnel was brought up, and plain
  `ssh` failed until the inventory's key was used: the catch-up steps are now listed as manual interventions
  in `evidence/week6/rebuild-runbook.md`.
