---
hide:
  - toc
---

# Diagrams

Four views of the same range, drawn by
[`scripts/make_readme_assets.py`](https://github.com/chpc-tech-eval/purple-teama-scc26/blob/main/scripts/make_readme_assets.py)
from what is declared in the repository. The same pictures appear in the repository README. Select a
diagram to open it at full size.

## Network and trust boundary

Who can reach what, and where the sensors sit. The only port open to the internet is WireGuard on
`edge-01`; every administrative connection crosses that node, so the Wazuh manager and Suricata run there.

[![Team laptops reach the range only through a WireGuard VPN on edge-01, the single public address. A private network behind it holds the load balancer, the control plane and two workers, whose Wazuh agents report to the manager on edge-01.](../assets/diagrams/architecture.svg){ .only-light }](../assets/diagrams/architecture.svg)
[![](../assets/diagrams/architecture-dark.svg){ .only-dark }](../assets/diagrams/architecture-dark.svg)

## What runs where

Every service on the hosts and every workload in the cluster, with the versions running at the frozen
baseline. Solid arrows are requests or data, the dotted arrow is Wazuh agent telemetry, and the dashed
box is the agent layer that is written but not deployed.

[![edge-01 runs WireGuard, nftables, Pi-hole, Suricata and the Wazuh manager; api-lb-01 runs HAProxy. The cluster runs Argo CD, Sealed Secrets, Cinder CSI, Cilium, cert-manager, Traefik, Prometheus, Grafana, two acceptance tests and the Student Project Platform. The Agent Control Plane is staged, not deployed.](../assets/diagrams/components.svg){ .only-light }](../assets/diagrams/components.svg)
[![](../assets/diagrams/components-dark.svg){ .only-dark }](../assets/diagrams/components-dark.svg)

A browser request crosses the VPN to `edge-01`, reaches Traefik on port 30443 of any cluster node, and
passes to the platform's web front end, its API and PostgreSQL, whose data sits on a Cinder volume.
Argo CD pulls the desired state from GitHub; the platform's images come from GitHub's container
registry, pinned by digest.

## How the range was deployed

The order the range was first built in, by tool and week. Terraform creates the cloud, Ansible
configures the machines and installs Argo CD, and from then on Argo CD applies everything in the
cluster from Git. The [rebuild runbook](../evidence/week6-rebuild-runbook.md) follows the same order.

[![Sixteen numbered steps by tool and week, from terraform apply in week 1 to the GitOps check and this site's build in week 7. The agent layer in week 4 is staged and not applied.](../assets/diagrams/deployment.svg){ .only-light }](../assets/diagrams/deployment.svg)
[![](../assets/diagrams/deployment-dark.svg){ .only-dark }](../assets/diagrams/deployment-dark.svg)

| Step | Playbook or source | What it does |
| --- | --- | --- |
| 1 | `infrastructure/terraform/environment` | Networks, router, security groups, five instances, one public address |
| 2 | `playbooks/bootstrap.yml` | Base configuration and team SSH keys on all five hosts |
| 3 | `playbooks/edge.yml` | WireGuard, Pi-hole and nftables on `edge-01` |
| 4 | `playbooks/api-lb.yml` | HAProxy on `api-lb-01` |
| 5 | `playbooks/kubernetes-prereqs.yml` | containerd and a pinned kubelet on the three cluster nodes |
| 6 | `playbooks/kubernetes.yml` | `kubeadm init` on the control plane, then the two workers join |
| 7 | `playbooks/cilium.yml` | The pod network |
| 8 | `playbooks/argocd.yml` | Argo CD, Sealed Secrets and the root application; the sealing certificate is copied to the laptop |
| 9 | `gitops/applications/` | Cinder CSI, cert-manager, Traefik and the two acceptance tests |
| 10 | `playbooks/edge.yml` | Wazuh manager and Suricata added on `edge-01` |
| 11 | `playbooks/wazuh-agents.yml` | Wazuh agents on the four private nodes |
| 12 | `.github/workflows/platform.yml` | Tests, builds and pushes the platform images |
| 13 | `gitops/applications/` | Prometheus, Grafana and the Student Project Platform |
| 14 | `gitops/staged/` | Agent Control Plane and Hermes, written and sealed but not applied |
| 15 | `.github/workflows/gitops-check.yml` | Checks every pull request for plaintext secrets, unpinned images and placeholders |
| 16 | `.github/workflows/pages.yml` | Builds this site |

## How a change reaches the cluster

After the first build, nothing is applied to the cluster by hand. A change travels as a pull request.

[![A change is written on a laptop with credentials sealed, reviewed in a pull request and checked by CI, merged to Git, pulled by Argo CD and applied.](../assets/diagrams/delivery.svg){ .only-light }](../assets/diagrams/delivery.svg)
[![](../assets/diagrams/delivery-dark.svg){ .only-dark }](../assets/diagrams/delivery-dark.svg)
