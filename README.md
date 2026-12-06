# UPTime: a cloud security range you can rebuild from Git

**Purple Team A, University of Pretoria. Student Cluster Competition 2026 (SCC26), Centre for High Performance Computing, South Africa.**

[Project site](https://chpc-tech-eval.github.io/purple-teama-scc26/) | [Technical paper (PDF)](paper/paper.pdf) | [Poster (PDF)](poster/SCC_2026_UPTime.pdf) | [Handover](docs/HANDOVER.md) | [Known limitations](docs/KNOWN-LIMITATIONS.md)

## The project in one minute

When a security team says "we detected the attack in two seconds", that claim is only worth something if
someone else can rebuild the environment and check the evidence. We set out to make that possible on a
small scale.

In seven weeks, four students built a private five-node cloud on the CHPC Sebowa OpenStack platform, with
a Kubernetes cluster, monitoring, and two independent security sensors: Wazuh watching the hosts and
Suricata watching the network. Every layer is declared in this repository, so the range can be recreated
from Git plus a short list of private inputs.

We then ran scripted SSH login attempts against our own hosts, recorded exactly what the script did, and
asked one question:

> Can host and network evidence of the same activity be put back on a single timeline, using only the
> files we kept?

For the cases we tested, yes. And testing it honestly exposed a detection gap we did not expect.

## What we found

| Rehearsal | What the script did | Host sensor (Wazuh) | Network sensor (Suricata) |
| --- | --- | --- | --- |
| [Run 1](project/runs/run-001-dryrun/), 3 Dec | 5 failed logins, user does not exist | 5 of 5 raised an attack alert | saw all 5 connections |
| [Run 2](project/runs/run-002-dryrun/), 5 Dec | 7 failed logins (user does not exist) mixed with 3 legitimate logins | 7 of 7 failed logins alerted; 0 of 3 legitimate logins alerted | saw all 10 connections |
| [Run 3](project/runs/run-003-dryrun/), 5 Dec | 12 failed logins (real user, wrong key) mixed with 3 legitimate logins | **0 of 12 failed logins alerted**; 0 of 3 legitimate logins alerted | saw all 15 connections |

Three things follow from this.

1. **The two sensors answer different questions, and joined on time they reconstruct the incident.**
   Suricata shows that a connection happened and when, but SSH is encrypted, so it cannot tell a failed
   login from a good one. Wazuh gives the outcome. In runs 1 and 2 every one of the 12 failed logins
   raised a Wazuh alert about 1.1 seconds after the matching Suricata event.
2. **No false alarms.** Across all three runs, none of the 6 legitimate logins raised an attack alert.
3. **A blind spot in the default rules.** When the attacker used a real username with the wrong key
   (run 3), the SSH daemon logged all 12 attempts, but Wazuh's default ruleset raised no attack alert for
   any of them. The evidence was collected; no rule turned it into a detection. That is the case closest
   to a stolen or guessed username, and we only found it because every run has recorded ground truth to
   compare against.

Every number above can be recomputed from the files in [`project/runs/`](project/runs/). The paper covers
runs 1 and 2; run 3 was done after the paper was written and is reported in its
[run folder](project/runs/run-003-dryrun/).

These are small rehearsals on our own hosts (30 login attempts in total), not an assigned scenario, and
they do not support a general detection rate.

## What we built

```mermaid
flowchart LR
    WS["Team laptops<br/>Terraform, Ansible, kubeseal"] -->|"WireGuard VPN<br/>the only public port"| EDGE

    subgraph CLOUD["Sebowa OpenStack project: 28 of 50 vCPU, 56 of 100 GB RAM"]
        EDGE["edge-01<br/>VPN, firewall, DNS<br/>Wazuh manager, Suricata"]
        LB["api-lb-01<br/>HAProxy"]
        subgraph K8S["Kubernetes cluster"]
            CP["k8s-cp-01<br/>control plane"]
            W1["k8s-worker-01"]
            W2["k8s-worker-02"]
        end
        EDGE --> LB --> CP
        CP --- W1
        CP --- W2
    end

    GIT["This repository"] -->|"Argo CD pulls and applies"| K8S
    K8S -.->|"Wazuh agents report host events"| EDGE
```

| Layer | What it does | Built with | Where in this repository |
| --- | --- | --- | --- |
| Cloud | Five Rocky Linux 9 instances, two private networks, one public address | OpenStack, Terraform | [`infrastructure/terraform/`](infrastructure/terraform/) |
| Hosts | VPN, firewall, DNS, cluster prerequisites, sensors | Ansible, WireGuard, nftables, Pi-hole | [`infrastructure/ansible/`](infrastructure/ansible/) |
| Cluster | One control plane and two workers, networking, storage, ingress with TLS | kubeadm, Cilium, Cinder CSI, Traefik, cert-manager | [`gitops/`](gitops/) |
| Delivery | The cluster applies whatever is merged to Git; credentials are committed only in encrypted form | Argo CD, Sealed Secrets, GitHub Actions | [`gitops/applications/`](gitops/applications/), [`.github/workflows/`](.github/workflows/) |
| Monitoring | Metrics and dashboards for every node and workload | Prometheus, Grafana | [`gitops/resources/`](gitops/resources/) |
| Security sensors | Host events from all five nodes; network events for all traffic crossing the edge | Wazuh, Suricata | [`infrastructure/ansible/`](infrastructure/ansible/) |
| Application | A web platform with login and a persistent database, built and published by CI | Astro, FastAPI, PostgreSQL | [`platform/`](platform/) |

Design choices we would defend:

- **One way in.** The only port open to the internet is the WireGuard VPN on `edge-01`. Everything else,
  including SSH, is reachable only through it.
- **The sensors sit where the traffic must pass.** Every administrative connection crosses `edge-01`, so
  that is where the Wazuh manager and Suricata run.
- **Git is the source of truth.** Terraform owns the cloud, Ansible owns the hosts, Argo CD owns the
  cluster. Manual fixes on a live system are diagnosed there and then repaired in Git.
- **No secrets in Git.** Credentials are sealed against the cluster's public certificate before they are
  committed. A CI check rejects plaintext secrets, unpinned images and leftover placeholders.

## Can it be reproduced?

- The cloud and host layers **were rebuilt from this repository once**, after a provider incident in
  week 1.
- The rebuild procedure for the finished range is written out step by step in the
  [rebuild runbook](evidence/week6/rebuild-runbook.md), with a frozen baseline commit and the list of
  running images in [`evidence/week6/`](evidence/week6/README.md).
- Each rehearsal keeps its raw evidence (SSH daemon log, Wazuh alerts, Suricata events, the script's own
  record of what it did) and a [manifest](project/runs/run-003-dryrun/manifest.yaml) with the commit,
  times and findings.
- The paper's timeline figure is generated from that evidence by a
  [script in the repository](paper/figures/make_timeline.py), not drawn by hand.

## What is not finished

We would rather say this here than have it found.

| Item | State | Why |
| --- | --- | --- |
| AI agent layer (Agent Control Plane and Hermes, week 4) | Written, reviewed and [staged in Git](gitops/staged/README.md), but not deployed | The approved container images and model endpoint were not issued to us, and we chose not to substitute unapproved ones |
| Full teardown and rebuild of the finished range (week 6) | Runbook written, not executed | The cluster was in use for the rehearsals up to the deadline, and Kubernetes storage volumes are not owned by Terraform |
| Assigned security scenario (week 5) | Not run | No scenario was issued, so we designed and ran three rehearsals of our own |
| Fix for the run 3 blind spot | Identified, not built | The next step is a custom Wazuh rule for repeated rejected keys, followed by a fourth run to test it |

The full list, including every manual step we found and what became of it, is in
[Known limitations](docs/KNOWN-LIMITATIONS.md).

## Where to look, by judging criterion

| Criterion | Start with | What you will find |
| --- | --- | --- |
| Presentation and communication | [Paper](paper/paper.pdf), [poster](poster/SCC_2026_UPTime.pdf), [project site](https://chpc-tech-eval.github.io/purple-teama-scc26/) | The research question, method, results and limits |
| Repository and documentation | [Handover](docs/HANDOVER.md) | Seven questions a newcomer can answer from the repository alone |
| Infrastructure and architecture | [Architecture and trust path](evidence/week1/architecture.md), [release notes](docs/RELEASE-NOTES.md) | Networks, nodes, firewall rules, pinned versions and image digests |
| Technical achievement | [Rehearsal runs](project/runs/) | Detection measured against recorded ground truth, including the case that failed |
| Reporting and reproducibility | [Rebuild runbook](evidence/week6/rebuild-runbook.md), [week-by-week evidence](evidence/) | How the range is rebuilt, what was rebuilt once, and what was not |
| Teamwork and ownership | [Git workflow](CONTRIBUTING.md), [pull request history](https://github.com/chpc-tech-eval/purple-teama-scc26/pulls?q=is%3Apr) | Commits and pull requests from all four members; open work tracked as issues |

## Seven weeks at a glance

| Week | Goal | State | Evidence |
| --- | --- | --- | --- |
| 1 | Cloud foundation: OpenStack, Terraform, Ansible, private access | Complete | [evidence/week1](evidence/week1/README.md) |
| 2 | Kubernetes and GitOps: Cilium, Argo CD, Sealed Secrets, storage, ingress | Complete | [evidence/week2](evidence/week2/README.md) |
| 3 | Monitoring, security sensors and the web platform | Complete | [evidence/week3](evidence/week3/README.md), [platform/DEPLOY.md](platform/DEPLOY.md) |
| 4 | Agent Control Plane and Hermes | Staged, not deployed | [evidence/week4](evidence/week4/README.md) |
| 5 | Detection and forensics | Three rehearsals with ground truth | [project/runs](project/runs/) |
| 6 | Reproducibility, paper and poster | Paper and poster done; full rebuild not executed | [evidence/week6](evidence/week6/status.md) |
| 7 | Consolidation and handover | Complete | [evidence/week7](evidence/week7/README.md) |

## Repository map

| Path | Contents |
| --- | --- |
| [`paper/`](paper/), [`poster/`](poster/) | The technical paper (LaTeX source and PDF) and the poster |
| [`project/runs/`](project/runs/) | The three rehearsals: manifests, raw evidence, results |
| [`evidence/`](evidence/) | Acceptance evidence for each week |
| [`docs/`](docs/) | Handover, release notes, limitations, workstation setup, secrets handling |
| [`infrastructure/`](infrastructure/) | Terraform for the cloud, Ansible for the hosts |
| [`gitops/`](gitops/) | Everything Argo CD applies to the cluster, plus the staged agent layer |
| [`platform/`](platform/) | Source of the web platform |
| [`website/`](website/) | Source of the project site |
| `week1/` to `week7/` | The weekly instructions we were given ([programme brief](docs/PROGRAMME-BRIEF.md)) |

## Team

Ayush Beekum, Shavir Vallabh, Diya Narotam, Tafara Katsande. University of Pretoria.

To work on the range yourself, start with [workstation setup](docs/WORKSTATION-SETUP.md) and the
[Git workflow](CONTRIBUTING.md).
