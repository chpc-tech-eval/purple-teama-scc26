---
hide:
  - toc
  - navigation
---

<div class="home" markdown>

<div class="home__top">
<h1>A five-node security range, rebuilt from Git</h1>
<div>
<p class="home__say">UPTime (Purple Team A), University of Pretoria. SCC26. We asked whether host and network evidence of the same activity can be put back on one timeline using only the files we kept.</p>
<a class="btn btn--solid" href="handover/">Start with the handover</a><a class="btn" href="paper/">Read the paper</a>
</div>
</div>

<figure class="plate">
<div class="plate__scroll">
--8<-- "score-run002.svg"
</div>
<figcaption>
<p>Ten SSH logins from our second rehearsal, drawn from the three records we kept. Each stroke is one login, running from what the script did, through the connection the network sensor saw, to the event the host sensor raised. The lean of a stroke is the delay. All seven failed logins end in an alert and the three legitimate ones do not. <a href="results/">How to read this, and what it does not prove</a></p>
<ul class="key">
<li><svg viewBox="0 0 16 16" aria-hidden="true"><rect class="score__solid" x="2" y="2" width="12" height="12"/></svg>failed login</li>
<li><svg viewBox="0 0 16 16" aria-hidden="true"><circle class="score__open" cx="8" cy="8" r="6"/></svg>legitimate login, or its success event</li>
<li><svg viewBox="0 0 16 16" aria-hidden="true"><line class="score__net" x1="8" y1="1" x2="8" y2="15"/></svg>connection seen by Suricata</li>
<li><svg viewBox="0 0 16 16" aria-hidden="true"><path class="score__solid" d="M8 1 15 14H1Z"/></svg>Wazuh attack alert</li>
</ul>
</figcaption>
</figure>

## The range

<div class="cores">
<div class="cores__node"><div class="cores__cells" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div><span class="cores__name">edge-01</span><span class="cores__role">The only public address. VPN, firewall, DNS, Wazuh manager, Suricata</span></div>
<div class="cores__node"><div class="cores__cells" aria-hidden="true"><i></i><i></i></div><span class="cores__name">api-lb-01</span><span class="cores__role">HAProxy in front of the Kubernetes API</span></div>
<div class="cores__node"><div class="cores__cells" aria-hidden="true"><i></i><i></i><i></i><i></i></div><span class="cores__name">k8s-cp-01</span><span class="cores__role">Control plane. The only place kubectl runs</span></div>
<div class="cores__node"><div class="cores__cells" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div><span class="cores__name">k8s-worker-01</span><span class="cores__role">Worker</span></div>
<div class="cores__node"><div class="cores__cells" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div><span class="cores__name">k8s-worker-02</span><span class="cores__role">Worker</span></div>
<div class="cores__node cores__node--free"><div class="cores__cells" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div><span class="cores__name">unallocated</span><span class="cores__role">Left in the project quota</span></div>
</div>

One square is one vCPU. 28 of the project's 50 are in use, with 56 of 100 GB of memory, on the
Sebowa OpenStack cloud. Terraform owns the cloud layer, Ansible the hosts, Argo CD the cluster.
[Diagrams](architecture/diagrams.md)

<p class="stackline">OpenStack, Terraform, Ansible, Rocky Linux, WireGuard, kubeadm, Cilium, Argo CD, Sealed Secrets, Cinder CSI, Traefik, Prometheus, Grafana, Wazuh, Suricata, PostgreSQL.</p>

## Where to look, by judging criterion

<table class="ruled">
<tr><td class="ruled__dim">Presentation and communication</td><td class="ruled__lead"><a href="paper/">Paper and poster</a></td><td>The technical paper and the poster, in the browser, with the <a href="https://www.canva.com/design/DAHczkhIeB8/NK0g4rXlArhqmecvZXnMdw/edit">poster in Canva</a></td></tr>
<tr><td class="ruled__dim">Repository and documentation</td><td class="ruled__lead"><a href="handover/">Handover</a></td><td>Seven questions a newcomer can answer from the repository alone, and how to operate the range</td></tr>
<tr><td class="ruled__dim">Infrastructure and architecture</td><td class="ruled__lead"><a href="architecture/diagrams/">Diagrams</a></td><td>The trust boundary, what runs where, and the order the range was deployed in</td></tr>
<tr><td class="ruled__dim">Technical achievement</td><td class="ruled__lead"><a href="results/">Results</a></td><td>Detection against recorded ground truth in three rehearsals, including the case that failed</td></tr>
<tr><td class="ruled__dim">Reporting and reproducibility</td><td class="ruled__lead"><a href="evidence/week6-rebuild-runbook/">Rebuild runbook</a></td><td>How the range is rebuilt, and an <a href="evidence/">index of every evidence file</a></td></tr>
<tr><td class="ruled__dim">Operations</td><td class="ruled__lead"><a href="handover/operations/">Operating the range</a></td><td>Health check, running a rehearsal, changing the cluster, rotating a secret, fixing what broke</td></tr>
<tr><td class="ruled__dim">Teamwork and ownership</td><td class="ruled__lead"><a href="handover/known-limitations/">Known limitations</a></td><td>What failed or is unfinished, and every manual step we found</td></tr>
</table>

## Seven weeks

<table class="ruled">
<tr><td class="ruled__n">1</td><td class="ruled__lead"><a href="evidence/week1/">Cloud foundation</a></td><td><span class="state state--done">Completed</span></td><td>OpenStack through Terraform, hosts through Ansible, one WireGuard entry point</td></tr>
<tr><td class="ruled__n">2</td><td class="ruled__lead"><a href="evidence/week2/">Kubernetes and GitOps</a></td><td><span class="state state--done">Completed</span></td><td>kubeadm, Cilium, Argo CD, Sealed Secrets, Cinder storage, ingress</td></tr>
<tr><td class="ruled__n">3</td><td class="ruled__lead"><a href="evidence/week3/">Telemetry and platform</a></td><td><span class="state state--done">Completed</span></td><td>Prometheus, Grafana, Wazuh, Suricata, Student Project Platform</td></tr>
<tr><td class="ruled__n">4</td><td class="ruled__lead"><a href="evidence/week4/">Agent Control Plane</a></td><td><span class="state">Pending</span></td><td>Staged in Git, not deployed. Approved images and endpoint were not issued</td></tr>
<tr><td class="ruled__n">5</td><td class="ruled__lead"><a href="results/">Detection and forensics</a></td><td><span class="state state--partial">Partial</span></td><td>Three rehearsals with ground truth. No assigned scenario was run</td></tr>
<tr><td class="ruled__n">6</td><td class="ruled__lead"><a href="evidence/week6-status/">Reproducibility</a></td><td><span class="state state--partial">Partial</span></td><td>Baseline frozen, runbook, paper and poster done. Full rebuild not executed</td></tr>
<tr><td class="ruled__n">7</td><td class="ruled__lead"><a href="evidence/week7/">Handover and release</a></td><td><span class="state state--done">Completed</span></td><td>Handover, operations guide, release notes, limitations, a CI check on the GitOps tree</td></tr>
</table>

## Team

<p class="names">Ayush Beekum, Shavir Vallabh, Diya Narotam, Tafara Katsande</p>

Team UPTime, University of Pretoria. Competing as Purple Team A in the Student Cluster Competition 2026, run by the Centre for High Performance Computing (CHPC), South Africa.

Source and history: [chpc-tech-eval/purple-teama-scc26](https://github.com/chpc-tech-eval/purple-teama-scc26)

</div>
