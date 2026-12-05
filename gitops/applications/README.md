# Argo CD Applications

The `root` Application (`gitops/bootstrap/root-application.yaml`) watches this directory on `dev`.
Every `Application` manifest added here is picked up and reconciled automatically.
Plain `.md` files are ignored by Argo CD, so this file is safe to keep.

| Application | Source | Namespace | Depends on |
| --- | --- | --- | --- |
| `cinder-csi` | upstream chart `openstack-cinder-csi` 2.36.2 + `gitops/resources/cinder-csi` | kube-system | SealedSecret `cinder-csi-cloud-config` (sealed by hand, committed) |
| `storage-test` | `gitops/resources/storage-test` | storage-test | `cinder-csi` |
| `cert-manager` | upstream chart `cert-manager` v1.20.2 | cert-manager | none |
| `cert-manager-config` | `gitops/resources/cert-manager-config` | cert-manager | cert-manager CRDs |
| `traefik` | upstream chart `traefik` 41.1.1 (NodePort 30080/30443) | traefik | none |
| `prometheus` | upstream chart `prometheus` 29.37.0 (10Gi PVC, `cinder-default`) | monitoring | `cinder-csi` |
| `grafana` | upstream chart `grafana` 10.5.15 + `gitops/resources/monitoring` | monitoring | `prometheus`, SealedSecret `grafana-admin`, `cert-manager-config` |
| `ingress-smoke` | `gitops/resources/ingress-smoke` | ingress-smoke | `traefik`, `cert-manager-config` |

Week 4 (`agent-control-plane`) is staged but not active: its Application lives in `gitops/staged/` until the
instructor-approved images and model endpoint are available. See `gitops/staged/README.md`.

Ordering is handled with retries rather than sync waves: the only real prerequisites are the CRDs and the credential.
Monitoring etc. arrive in Week 3.
