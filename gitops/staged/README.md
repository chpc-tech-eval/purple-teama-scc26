# Staged, not active

Files here are **not** read by Argo CD. The root Application watches only `gitops/applications/`, and each
child Application watches one directory under `gitops/resources/`. Nothing in this directory reaches the cluster.

| File | Becomes | When |
| --- | --- | --- |
| `agent-control-plane.application.yaml` | `gitops/applications/agent-control-plane.yaml` | Week 4 activation |
| `acp-signing-sealed.yaml` | `gitops/resources/student-platform/acp-signing-sealed.yaml` | Week 4 activation |

## Why Week 4 is staged

The Week 4 README requires instructor-approved ACP and Hermes images, pinned by digest, and an approved
model endpoint. Neither had been issued to the team when this was written. The desired state is complete
apart from those values, so it is kept in Git, reviewed, and inert.

## Activation (one pull request)

```bash
# RUN ON: WORKSTATION, from the repository root, on a feature branch.

# 1. Fill the placeholders in gitops/resources/agent-control-plane (images, model ID, base URL,
#    endpoint IP and port). This must then print nothing:
grep -rn "REPLACE_" gitops/resources/agent-control-plane --include='*.yaml'

# 2. Seal the model API key (prompts, input hidden), then seal:
bash gitops/templates/acp-secrets.sh model
bash gitops/templates/acp-secrets.sh seal
ls gitops/resources/agent-control-plane/acp-*-sealed.yaml | wc -l      # must print 4

# 3. Move the two staged files into place:
git mv gitops/staged/agent-control-plane.application.yaml gitops/applications/agent-control-plane.yaml
git mv gitops/staged/acp-signing-sealed.yaml gitops/resources/student-platform/acp-signing-sealed.yaml
```

Remove the "STAGED, NOT ACTIVE" comment from the Application, open the PR into `dev`, and after merge verify
on `k8s-cp-01` in the Week 4 deployment order (namespace, secrets, PostgreSQL, migration Job, API, worker).

If the cluster was rebuilt since the secrets were sealed, the sealing key has changed: fetch the new
certificate (`playbooks/argocd.yml --tags cert`) and run `acp-secrets.sh seal` again before step 3.
