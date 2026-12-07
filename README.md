<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/banner-dark.svg"><img src="docs/assets/readme/banner.svg" alt="UPTime, University of Pretoria. A cloud security range you can rebuild from Git. Student Cluster Competition 2026, CHPC South Africa." width="100%"></picture></p>

<p align="center">
<a href="https://chpc-tech-eval.github.io/purple-teama-scc26/"><b>Project site</b></a>
&nbsp;&nbsp;|&nbsp;&nbsp;
<a href="paper/paper.pdf"><b>Technical paper</b></a>
&nbsp;&nbsp;|&nbsp;&nbsp;
<a href="poster/SCC_2026_UPTime.pdf"><b>Poster</b></a> (<a href="https://www.canva.com/design/DAHczkhIeB8/NK0g4rXlArhqmecvZXnMdw/edit">Canva</a>)
&nbsp;&nbsp;|&nbsp;&nbsp;
<a href="docs/HANDOVER.md"><b>Handover</b></a>
&nbsp;&nbsp;|&nbsp;&nbsp;
<a href="docs/OPERATIONS.md"><b>Operations</b></a>
&nbsp;&nbsp;|&nbsp;&nbsp;
<a href="docs/KNOWN-LIMITATIONS.md"><b>Known limitations</b></a>
</p>

<p align="center">
Team UPTime (Purple Team A), University of Pretoria<br>
Ayush Beekum, Shavir Vallabh, Diya Narotam, Tafara Katsande
</p>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-pitch-dark.svg"><img src="docs/assets/readme/icon-pitch.svg" alt="" width="22" height="22"></picture>&nbsp; The project in one minute

When a security team says "we detected the attack in two seconds", that claim is only worth something if
someone else can rebuild the environment and check the evidence. We set out to make that possible on a
small scale.

In seven weeks, four students built a private five-node cloud on the CHPC Sebowa OpenStack platform, with
a Kubernetes cluster, monitoring, and two independent security sensors: **Wazuh** watching the hosts and
**Suricata** watching the network. Every layer is declared in this repository, so the range can be
recreated from Git plus a short list of private inputs.

We then ran scripted SSH login attempts against our own hosts, recorded exactly what the script did, and
asked one question:

> Can host and network evidence of the same activity be put back on a single timeline, using only the
> files we kept?

For the cases we tested, yes. And testing it honestly exposed a detection gap we did not expect.

| | |
| --- | --- |
| **5** nodes, **1** public port | A private cloud reachable only through a VPN |
| **3** rehearsals, **30** login attempts | Each with a recorded ground truth to compare against |
| **12 of 12** | Failed logins detected when the username did not exist |
| **0 of 12** | Failed logins detected when the username was real and the key was wrong |
| **0 of 6** | Legitimate logins that raised a false alarm |
| **about 1.1 s** | From the network sensor seeing a connection to the host sensor raising the alert |

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-found-dark.svg"><img src="docs/assets/readme/icon-found.svg" alt="" width="22" height="22"></picture>&nbsp; What we found

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/results-dark.svg"><img src="docs/assets/readme/results.svg" alt="Three rehearsals, one column per SSH login. Runs 1 and 2: every failed login raised a Wazuh attack alert. Run 3: none of the twelve failed logins did. No legitimate login raised an alert." width="100%"></picture></p>

1. **The two sensors answer different questions, and joined on time they reconstruct the incident.**
   Suricata shows that a connection happened and when, but SSH is encrypted, so it cannot tell a failed
   login from a good one. Wazuh gives the outcome. In runs 1 and 2 every one of the 12 failed logins
   raised a Wazuh alert shortly after the matching Suricata event.
2. **No false alarms.** Across all three runs, none of the 6 legitimate logins raised an attack alert.
   They produced only an informational "authentication success" event.
3. **A blind spot in the default rules.** When the attacker used a real username with the wrong key
   (run 3), the SSH daemon logged all 12 attempts, but Wazuh's default ruleset raised no attack alert
   for any of them, and no repeated-failure alert either. The evidence was collected; no rule turned it
   into a detection. This is the case closest to a stolen or guessed username, and we only found it
   because every run has a recorded ground truth to compare against.
4. **The network sensor's only alert told us nothing.** One informational Suricata signature fired twice
   on every SSH connection, good or bad (10, 20 and 30 times in the three runs). An alert that fires on
   everything cannot separate an attack from normal use.

| | [Run 1](project/runs/run-001-dryrun/) | [Run 2](project/runs/run-002-dryrun/) | [Run 3](project/runs/run-003-dryrun/) |
| --- | ---: | ---: | ---: |
| Date | 3 Dec | 5 Dec | 5 Dec |
| Failed logins | 5, user does not exist | 7, user does not exist | 12, real user and wrong key |
| Legitimate logins | 0 | 3 | 3 |
| Failed logins that raised a Wazuh attack alert | 5 | 7 | **0** |
| Legitimate logins that raised an attack alert | n/a | 0 | 0 |
| Connections seen by Suricata | 5 of 5 | 10 of 10 | 15 of 15 |
| Delay from Suricata event to Wazuh alert, mean | 1.27 s | 1.05 s | no alert |
| Delay, shortest to longest | 0.40 to 2.05 s | 0.28 to 1.72 s | no alert |
| Quiet baseline before the run | about 5 min | 5 min | 10 min, 0 Wazuh alerts |

Over the 12 failed logins in runs 1 and 2 together, the mean delay is 1.14 s. In run 2 the first alert
came 1.8 s after the scenario started. Both sensors run on the same node and stamp events with the same
clock, so the delay does not depend on clocks agreeing between machines.

The paper covers runs 1 and 2. Run 3 was done after the paper was written and is reported in its
[run folder](project/runs/run-003-dryrun/). These are small rehearsals on our own hosts, not an assigned
scenario, and they do not support a general detection rate.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-method-dark.svg"><img src="docs/assets/readme/icon-method.svg" alt="" width="22" height="22"></picture>&nbsp; How a rehearsal works

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/method-dark.svg"><img src="docs/assets/readme/method.svg" alt="A script on k8s-cp-01 makes SSH login attempts against edge-01. The script, the network sensor and the host sensor each keep a record. The three are joined on one UTC timeline and compared with the script's record." width="100%"></picture></p>

1. Confirm the sensors are healthy and record a quiet baseline, so that anything unusual later can be
   told apart from normal noise.
2. A script on `k8s-cp-01` makes SSH login attempts against `edge-01`, a few seconds apart, mixing
   failed and legitimate logins. Only hosts the team owns are involved.
3. The script writes down what it did for every attempt: the time, whether it was meant to fail, and
   whether it did. This is the ground truth.
4. After the run, the SSH daemon's log, the Wazuh alerts and the Suricata events for that time window are
   exported and stored next to the ground truth.
5. All timestamps are converted to UTC and each attempt is matched across the three records.
6. Every attempt is classified as detected, missed or false alarm, and the gaps are written into the
   run's [manifest](project/runs/run-003-dryrun/manifest.yaml) along with the Git commit it ran from.

What stayed the same between runs: the range, the procedure and the evidence format. What changed: the
scripted activity. That is what lets run 2 and run 3 be compared directly.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-built-dark.svg"><img src="docs/assets/readme/icon-built.svg" alt="" width="22" height="22"></picture>&nbsp; What we built

**Network and trust boundary.** Who can reach what, and where the sensors sit.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/architecture-dark.svg"><img src="docs/assets/readme/architecture.svg" alt="Team laptops reach the range only through a WireGuard VPN on edge-01, the single public address. edge-01 carries the firewall, DNS, the Wazuh manager and Suricata. A private network behind it holds the load balancer, the Kubernetes control plane and two workers, whose Wazuh agents report to the manager on edge-01." width="100%"></picture></p>

**What runs where.** Every service on the hosts and every workload in the cluster, with the versions
that were running at the frozen baseline. Solid arrows are requests or data, the dotted arrow is Wazuh
agent telemetry, and the dashed box is the agent layer that is written but not deployed.

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/components-dark.svg"><img src="docs/assets/readme/components.svg" alt="What runs where. edge-01 runs WireGuard, nftables, Pi-hole, Suricata and the Wazuh manager; api-lb-01 runs HAProxy for the Kubernetes API. The cluster runs Argo CD, Sealed Secrets, Cinder CSI, Cilium, cert-manager, Traefik, Prometheus, Grafana, two acceptance tests and the Student Project Platform (web, api, PostgreSQL on a Cinder volume). Argo CD pulls from GitHub; Cinder CSI requests volumes from OpenStack. The Agent Control Plane is staged, not deployed." width="100%"></picture></p>

A request from a browser crosses the VPN to `edge-01`, reaches Traefik on port 30443 of any cluster node,
and is passed to the platform's web front end, its API and then PostgreSQL, whose data sits on a Cinder
volume that survives the pod being recreated. Argo CD pulls the desired state from GitHub, and the
platform's images come from GitHub's container registry, pinned by digest.

**Five nodes, 28 of our 50 vCPU quota**

| Node | Size | Job |
| --- | --- | --- |
| `edge-01` | 6 vCPU, 12 GB | The only public address. VPN, firewall, DNS, Wazuh manager, Suricata |
| `api-lb-01` | 2 vCPU, 4 GB | HAProxy, giving the Kubernetes API one stable address |
| `k8s-cp-01` | 4 vCPU, 8 GB | Kubernetes control plane, and the only place cluster commands are run |
| `k8s-worker-01` | 8 vCPU, 16 GB | Runs the workloads |
| `k8s-worker-02` | 8 vCPU, 16 GB | Runs the workloads |

**Layers, and where each lives in this repository**

| Layer | What it does | Built with | Where |
| --- | --- | --- | --- |
| Cloud | Five Rocky Linux 9 instances, two private networks, one public address | OpenStack, Terraform | [`infrastructure/terraform/`](infrastructure/terraform/) |
| Hosts | VPN, firewall, DNS, cluster prerequisites, sensors | Ansible, WireGuard, nftables, Pi-hole | [`infrastructure/ansible/`](infrastructure/ansible/) |
| Cluster | One control plane and two workers, networking, storage, ingress with TLS | kubeadm, Cilium, Cinder CSI, Traefik, cert-manager | [`gitops/`](gitops/) |
| Delivery | The cluster applies whatever is merged to Git; credentials are committed only in encrypted form | Argo CD, Sealed Secrets, GitHub Actions | [`gitops/applications/`](gitops/applications/), [`.github/workflows/`](.github/workflows/) |
| Monitoring | Metrics and dashboards for every node and workload | Prometheus, Grafana | [`gitops/resources/monitoring/`](gitops/resources/monitoring/) |
| Security sensors | Host events from all five nodes; network events for traffic crossing the edge | Wazuh, Suricata | [`infrastructure/ansible/`](infrastructure/ansible/) |
| Application | A web platform with login and a persistent database, built and published by CI | Astro, FastAPI, PostgreSQL | [`platform/`](platform/) |

**Defence in layers**

| Layer | What it allows | Owned by |
| --- | --- | --- |
| Cloud security group on `edge-01` | UDP 51820 (WireGuard) from the internet, and nothing else | Terraform |
| Cloud security group on the private nodes | Traffic from the team's own networks only | Terraform |
| Host firewall on `edge-01` (nftables) | WireGuard, then SSH and DNS only from team networks and the VPN | Ansible |
| Kubernetes administration | Only from `k8s-cp-01`; no cluster credentials on laptops | Team rule, documented in [where commands run](docs/COMMAND-LOCATIONS.md) |
| Web access to the platform and Grafana | HTTPS through Traefik, with certificates from a team certificate authority | Argo CD |

Design choices we would defend:

- **One way in.** The only port open to the internet is the WireGuard VPN on `edge-01`. SSH to the
  public address from outside times out.
- **The sensors sit where the traffic must pass.** Every administrative connection crosses `edge-01`, so
  that is where the Wazuh manager and Suricata run.
- **Suricata only observes.** It runs in detection mode and blocks nothing.
- **Separate evidence sources.** Prometheus records how the platform behaves, Wazuh records what happened
  on the hosts, and Suricata records what crossed the network. None of them depends on another.

<details>
<summary><b>Software versions at the frozen baseline</b> (commit <code>d8d9404</code>)</summary>

| Component | Version |
| --- | --- |
| Host operating system | Rocky Linux 9 |
| Terraform, OpenStack provider | 1.16.4, 3.4.0 |
| Ansible (core) | 2.21.4 |
| containerd | 2.4.2 |
| Kubernetes (kubeadm) | 1.36.4 |
| Cilium | 1.20.1 |
| Argo CD, Sealed Secrets | 3.5.7, 0.39.1 |
| cert-manager, Traefik | 1.20.2, 3.7.9 |
| Prometheus, Grafana | 3.15.0, 12.3.1 |
| Wazuh manager and agents | 4.14.10 |
| Suricata | 7.0.17 |
| PostgreSQL (platform) | 17.5 |

The web platform's own images are pinned by digest in the [release notes](docs/RELEASE-NOTES.md).

</details>

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-deploy-dark.svg"><img src="docs/assets/readme/icon-deploy.svg" alt="" width="22" height="22"></picture>&nbsp; How the range was deployed

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/deployment-dark.svg"><img src="docs/assets/readme/deployment.svg" alt="Sixteen numbered steps by tool and week. Week 1: terraform apply, then bootstrap.yml, edge.yml and api-lb.yml. Week 2: kubernetes-prereqs.yml, kubernetes.yml, cilium.yml, argocd.yml, then Argo CD applies cinder-csi, cert-manager, traefik, ingress-smoke and storage-test. Week 3: edge.yml adds the sensors, wazuh-agents.yml, platform.yml builds images, then Argo CD applies prometheus, grafana and student-platform. Week 4: agent-control-plane staged, not applied. Weeks 5 to 7: gitops-check.yml and pages.yml." width="100%"></picture></p>

Each tool hands over to the next, and each owns its layer from then on:

1. **Terraform** creates the cloud: two private networks joined by a router, two security groups, five
   instances and one public address. Nothing is configured inside the machines.
2. **Ansible** configures the machines, from `infrastructure/ansible/playbooks/`. It installs Kubernetes
   with `kubeadm`, then installs Argo CD and Sealed Secrets and applies one root application. That is
   the last thing Ansible does inside the cluster.
3. **Argo CD** takes over the cluster. The root application points at `gitops/applications/` on `dev`,
   and every workload since has arrived by merging a pull request there.
4. **GitHub Actions** builds the platform's images and pushes them to the registry. The resulting digest
   is written into the manifest by a pull request, so a running image can always be traced to a commit.

The [rebuild runbook](evidence/week6/rebuild-runbook.md) follows the same order, with the private inputs
each step needs.

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-delivery-dark.svg"><img src="docs/assets/readme/icon-delivery.svg" alt="" width="22" height="22"></picture>&nbsp; How a change reaches the range

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/delivery-dark.svg"><img src="docs/assets/readme/delivery.svg" alt="A change is written on a laptop with credentials sealed against the cluster's public certificate, reviewed in a pull request and checked by CI, merged to Git, pulled by Argo CD and applied. Only the controller inside the cluster can decrypt a sealed secret." width="100%"></picture></p>

- **Git is the source of truth.** Terraform owns the cloud, Ansible owns the hosts, Argo CD owns the
  cluster. A problem on a live system is diagnosed there and then repaired in Git.
- **No secrets in Git.** Credentials are encrypted on a laptop with the cluster's public certificate
  before they are committed. Only the cluster holds the key that opens them.
  [How secrets are handled](docs/SECRETS-AND-LOCAL-FILES.md).
- **A machine checks what people forget.** A [CI check](scripts/check_gitops.py) fails any pull request
  that contains a plaintext secret, a team image not pinned by digest, or a leftover placeholder. We
  wrote it after making exactly that mistake (see below).
- **Every change is a pull request** into `dev`, and `main` receives reviewed releases.
  [Git workflow](CONTRIBUTING.md).

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-repro-dark.svg"><img src="docs/assets/readme/icon-repro.svg" alt="" width="22" height="22"></picture>&nbsp; Can it be reproduced?

- The cloud and host layers **were rebuilt from this repository once**. In week 1 the original
  environment was lost in a provider incident. We recreated all 27 cloud resources on a new cloud by
  changing only the private variables file, and every Ansible playbook then reported no changes on a
  second run.
- The rebuild procedure for the finished range is written out step by step in the
  [rebuild runbook](evidence/week6/rebuild-runbook.md), with a frozen baseline commit and the list of
  running images in [`evidence/week6/`](evidence/week6/README.md).
- Each rehearsal keeps its raw evidence and a manifest with the commit, times and findings, and the
  [operations guide](docs/OPERATIONS.md#2-run-a-rehearsal) describes how to run another one.
- The paper's timeline figure is generated from that evidence by a
  [script](paper/figures/make_timeline.py), and so are the banner and results figure on this page
  ([script](scripts/make_readme_assets.py)). None of them is drawn by hand.

Every raw evidence file is also published on the project site, readable in the browser, in the
[index of all evidence](https://chpc-tech-eval.github.io/purple-teama-scc26/evidence/).

**Check our numbers yourself.** After cloning the repository:

```bash
cd project/runs

# Run 2: 7 failed logins, 7 attack alerts (Wazuh rule 5710), 10 connections seen by Suricata
grep -c 'type=bad'           run-002-dryrun/evidence/truth.txt       # 7
grep -c '"id":"5710"'        run-002-dryrun/evidence/wazuh.json      # 7
grep -c '"event_type":"ssh"' run-002-dryrun/evidence/suricata.json   # 10

# Run 3: 12 failed logins, all 12 in the SSH daemon's log, no attack alert
grep -c 'type=bad'           run-003-dryrun/evidence/truth.txt       # 12
grep -c 'preauth'            run-003-dryrun/evidence/sshd.txt        # 12
grep -c '"id":"5710"'        run-003-dryrun/evidence/wazuh.json      # 0
```

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-ops-dark.svg"><img src="docs/assets/readme/icon-ops.svg" alt="" width="22" height="22"></picture>&nbsp; Operating the range

The [operations guide](docs/OPERATIONS.md) ([on the site](https://chpc-tech-eval.github.io/purple-teama-scc26/handover/operations/)) covers the
routine jobs, each with the machine it runs on and what a good result looks like:

| Job | Section |
| --- | --- |
| Check the range is healthy: tunnel, nodes, Argo CD, Wazuh agents, Suricata, the web platform | [Health check](docs/OPERATIONS.md#1-health-check) |
| Run another rehearsal and keep its evidence | [Run a rehearsal](docs/OPERATIONS.md#2-run-a-rehearsal), with the [drill script](project/runs/login-drill.sh) and [evidence exporter](project/runs/export-window.py) |
| Change something that runs in the cluster | [Change the cluster](docs/OPERATIONS.md#3-change-the-cluster) |
| Add or rotate a credential | [Add or rotate a secret](docs/OPERATIONS.md#4-add-or-rotate-a-secret) |
| Change a host or the cloud | [Change a host or the cloud](docs/OPERATIONS.md#5-change-a-host-or-the-cloud) |
| Fix the problems we have already hit | [When something breaks](docs/OPERATIONS.md#6-when-something-breaks) |
| Get a new laptop ready | [Workstation setup](docs/WORKSTATION-SETUP.md) |
| Rebuild everything | [Rebuild runbook](evidence/week6/rebuild-runbook.md) |

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-lessons-dark.svg"><img src="docs/assets/readme/icon-lessons.svg" alt="" width="22" height="22"></picture>&nbsp; Problems we hit, and what they changed

| What happened | How we found the cause | What we changed |
| --- | --- | --- |
| Ansible runs hung at random on the first cloud | Load was high while the CPU was idle; processes were stuck waiting on disk; every affected node shared one hypervisor | Reported with evidence. When that environment was later lost, the range was rebuilt from Git. Lesson: "running" and a working ping say nothing about disk health |
| Nodes ignored the DNS server set in Terraform | The first-boot configuration wrote the resolver once and told the network service to ignore later updates | An Ansible role now corrects it, so Terraform stays the one place that names the DNS servers |
| The web platform would not start after a deployment | A Git commit hash had been pasted where an image digest belonged, and a registry token had been pasted twice | Fixed through a pull request, then turned into the CI check that now rejects it automatically |
| A whole class of failed login went undetected (run 3) | Comparing the alerts with the script's ground truth, attempt by attempt | Recorded as a finding. The proposed fix is a custom Wazuh rule, to be tested in a fourth run |

More in the [week 1 troubleshooting notes](evidence/week1/troubleshooting.md) and the list of
[manual steps we found](docs/KNOWN-LIMITATIONS.md).

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-open-dark.svg"><img src="docs/assets/readme/icon-open.svg" alt="" width="22" height="22"></picture>&nbsp; What is not finished

We would rather say this here than have it found.

| Item | State | Why |
| --- | --- | --- |
| AI agent layer (Agent Control Plane and Hermes, week 4) | Written, reviewed and [staged in Git](gitops/staged/README.md), but not deployed | The approved container images and model endpoint were not issued to us, and we chose not to substitute unapproved ones |
| Full teardown and rebuild of the finished range (week 6) | Runbook written, not executed | The cluster was in use for the rehearsals up to the deadline, and Kubernetes storage volumes are not owned by Terraform |
| Assigned security scenario (week 5) | Not run | No scenario was issued, so we designed and ran three rehearsals of our own |
| Fix for the run 3 blind spot | Identified, not built | The next step is a custom Wazuh rule for repeated rejected keys, followed by a fourth run to test it |
| Wazuh dashboard | Not deployed | Alerts are read from the manager's log |

What we would do next, in order: add and test the Wazuh rule, execute the rebuild runbook and time it,
deploy the agent layer once its inputs exist, then run a scenario with an analyst who does not know it in
advance. The full list is in [Known limitations](docs/KNOWN-LIMITATIONS.md).

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-judge-dark.svg"><img src="docs/assets/readme/icon-judge.svg" alt="" width="22" height="22"></picture>&nbsp; Where to look, by judging criterion

| Criterion | In this repository | On the project site | What you will find |
| --- | --- | --- | --- |
| Presentation and communication | [Paper](paper/paper.pdf), [poster](poster/SCC_2026_UPTime.pdf), [poster in Canva](https://www.canva.com/design/DAHczkhIeB8/NK0g4rXlArhqmecvZXnMdw/edit) | [Paper and poster](https://chpc-tech-eval.github.io/purple-teama-scc26/paper/) | The research question, method, results and limits |
| Repository and documentation | [Handover](docs/HANDOVER.md), [operations guide](docs/OPERATIONS.md) | [Start here](https://chpc-tech-eval.github.io/purple-teama-scc26/handover/) | Seven questions a newcomer can answer from the repository alone, and how to operate the range |
| Infrastructure and architecture | [architecture and trust path](evidence/week1/architecture.md), [release notes](docs/RELEASE-NOTES.md) | [Diagrams](https://chpc-tech-eval.github.io/purple-teama-scc26/architecture/diagrams/) | Networks, nodes, firewall rules, pinned versions and image digests |
| Technical achievement | [Rehearsal runs](project/runs/) | [Results](https://chpc-tech-eval.github.io/purple-teama-scc26/results/) | Detection measured against recorded ground truth, including the case that failed |
| Reporting and reproducibility | [Rebuild runbook](evidence/week6/rebuild-runbook.md), [week-by-week evidence](evidence/) | [Index of all evidence](https://chpc-tech-eval.github.io/purple-teama-scc26/evidence/) | How the range is rebuilt, and every evidence file readable in the browser |
| Teamwork and ownership | [Git workflow](CONTRIBUTING.md), [pull request history](https://github.com/chpc-tech-eval/purple-teama-scc26/pulls?q=is%3Apr) | [Known limitations](https://chpc-tech-eval.github.io/purple-teama-scc26/handover/known-limitations/) | Commits and pull requests from all four members; what is unfinished and why |

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-weeks-dark.svg"><img src="docs/assets/readme/icon-weeks.svg" alt="" width="22" height="22"></picture>&nbsp; Seven weeks at a glance

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/weeks-dark.svg"><img src="docs/assets/readme/weeks.svg" alt="Weeks 1, 2, 3 and 7 complete. Week 4 written and staged but not deployed. Weeks 5 and 6 partly complete." width="100%"></picture></p>

| Week | Goal | State | Evidence |
| --- | --- | --- | --- |
| 1 | Cloud foundation: OpenStack, Terraform, Ansible, private access | Complete | [evidence/week1](evidence/week1/README.md) |
| 2 | Kubernetes and GitOps: Cilium, Argo CD, Sealed Secrets, storage, ingress | Complete | [evidence/week2](evidence/week2/README.md) |
| 3 | Monitoring, security sensors and the web platform | Complete | [evidence/week3](evidence/week3/README.md), [platform/DEPLOY.md](platform/DEPLOY.md) |
| 4 | Agent Control Plane and Hermes | Staged, not deployed | [evidence/week4](evidence/week4/README.md) |
| 5 | Detection and forensics | Three rehearsals with ground truth; no assigned scenario | [project/runs](project/runs/) |
| 6 | Reproducibility, paper and poster | Paper and poster done; full rebuild not executed | [evidence/week6](evidence/week6/status.md) |
| 7 | Consolidation, handover and operations guide | Complete | [evidence/week7](evidence/week7/README.md) |

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-map-dark.svg"><img src="docs/assets/readme/icon-map.svg" alt="" width="22" height="22"></picture>&nbsp; Repository map

| Path | Contents |
| --- | --- |
| [`paper/`](paper/), [`poster/`](poster/) | The technical paper (LaTeX source and PDF) and the poster (PDF, with a [Canva link](https://www.canva.com/design/DAHczkhIeB8/NK0g4rXlArhqmecvZXnMdw/edit) for the editable design) |
| [`project/runs/`](project/runs/) | The three rehearsals (manifests, raw evidence, results), the drill script and the evidence exporter |
| [`evidence/`](evidence/) | Acceptance evidence for each week |
| [`docs/`](docs/) | Handover, operations guide, release notes, limitations, workstation setup, secrets handling |
| [`infrastructure/`](infrastructure/) | Terraform for the cloud, Ansible for the hosts |
| [`gitops/`](gitops/) | Everything Argo CD applies to the cluster, plus the staged agent layer |
| [`platform/`](platform/) | Source of the web platform |
| [`website/`](website/) | Source of the project site |
| [`scripts/`](scripts/) | The GitOps check and the generator for the figures on this page |
| `week1/` to `week7/` | The weekly instructions we were given ([programme brief](docs/PROGRAMME-BRIEF.md)) |

## <picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/icon-team-dark.svg"><img src="docs/assets/readme/icon-team.svg" alt="" width="22" height="22"></picture>&nbsp; Team

**UPTime**, University of Pretoria: Ayush Beekum, Shavir Vallabh, Diya Narotam, Tafara Katsande.
Competing as Purple Team A in the Student Cluster Competition 2026, run by the Centre for High
Performance Computing (CHPC), South Africa.

To work on the range yourself, start with [workstation setup](docs/WORKSTATION-SETUP.md) and the
[Git workflow](CONTRIBUTING.md).

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme/rule-dark.svg"><img src="docs/assets/readme/rule.svg" alt="" width="100%"></picture></p>
