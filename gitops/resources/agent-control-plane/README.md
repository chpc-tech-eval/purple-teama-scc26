# Agent Control Plane (Week 4)

Adapted from the Week-4 upstream reference (`nyameko/infra-hpc-qc-k8s`, `argocd/resources/agent-control-plane`).
Plain `.md` files are ignored by Argo CD.

| Wave | Resource | File |
| --- | --- | --- |
| -4 | Namespace, retained StorageClass | `namespace.yaml`, `storage.yaml` |
| -3 | SealedSecrets `acp-db-owner`, `acp-db-app`, `acp-verification`, `acp-model` | `acp-*-sealed.yaml` |
| -2 | ConfigMap, PostgreSQL bootstrap script, NetworkPolicies | `configmap.yaml`, `postgres-bootstrap.yaml`, `networkpolicy.yaml` |
| 0 | ACP PostgreSQL (own PVC) | `postgres.yaml` |
| 1 | Migration Job (schema-owner credential) | `migrate-job.yaml` |
| 2 | ACP API, singleton Hermes worker (own PVC) | `api.yaml`, `hermes.yaml` |

**Status: staged, not deployed.** No Argo CD Application points at this directory yet; the Application
manifest and the Student Platform signing secret wait in `gitops/staged/` (see the README there).

The Student Platform signing key (`acp-signing`) is sealed into `gitops/staged/` and moves to
`gitops/resources/student-platform/` on activation.
Plaintext secrets are generated and sealed with `gitops/templates/acp-secrets.sh`; see that file.

## Do not activate until
```bash
# RUN ON: WORKSTATION, from the repository root. Both must print nothing / 4.
grep -rn "REPLACE_" gitops/resources/agent-control-plane --include='*.yaml'
ls gitops/resources/agent-control-plane/acp-*-sealed.yaml | wc -l
```
Values still required from the instructor: ACP API image + digest, Hermes image + digest,
model logical ID, model base URL, model endpoint IP + port, model API key (sealed into `acp-model`).

## Who receives which credential
| Credential | Mounted by |
| --- | --- |
| schema-owner DB URL (`acp-db-owner`) | PostgreSQL, migration Job only |
| restricted `acp_app` DB URL (`acp-db-app`) | API, worker |
| public verification key (`acp-verification`) | API only |
| model API key (`acp-model`) | worker only |
| signing PRIVATE key (`acp-signing`) | Student Platform backend only (other namespace) |

No pod here mounts a ServiceAccount token, a host path, the container runtime socket or any OpenStack credential.
