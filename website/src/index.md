---
hide:
  - toc
  - navigation
---

<div class="tx-hero" markdown>
  <div class="tx-hero__eyebrow">PURPLE TEAM A · SCC26 NATIONALS</div>
  <h1>A security range you can <em>rebuild from Git</em></h1>
  <p class="tx-hero__sub">
    Five nodes on an OpenStack cloud, one public port, and every layer declared in one repository.
    We tested whether host and network evidence of the same activity can be reconstructed on a
    single timeline from retained files alone.
  </p>
  <div class="tx-hero__badges">
    <span class="tx-status"><span class="tx-status__dot"></span>5 NODES · OPENSTACK</span>
    <span class="tx-status">TERRAFORM · ANSIBLE</span>
    <span class="tx-status">KUBERNETES · ARGO CD</span>
    <span class="tx-status">WAZUH · SURICATA</span>
  </div>
  <div class="tx-hero__actions">
    <a class="tx-btn tx-btn--primary" href="handover/">Start here</a>
    <a class="tx-btn tx-btn--secondary" href="paper/">Read the paper</a>
    <a class="tx-btn tx-btn--secondary" href="https://github.com/chpc-tech-eval/purple-teama-scc26">GitHub ↗</a>
  </div>
</div>

<div class="tx-divider">
  <div class="tx-divider__line"></div>
  <div class="tx-divider__label">Measured result</div>
  <div class="tx-divider__line"></div>
</div>

<div class="tx-grid tx-grid--3">
  <div class="tx-card tx-stat">
    <div class="tx-card__label">Failed logins detected</div>
    <div class="tx-stat__value">12<small>of 12</small></div>
    <p>Every scripted login with a non-existent user raised a Wazuh alert, across two rehearsal runs.</p>
  </div>
  <div class="tx-card tx-stat">
    <div class="tx-card__label">False alarms</div>
    <div class="tx-stat__value">0<small>of 3</small></div>
    <p>None of the three legitimate logins raised the attack alert.</p>
  </div>
  <div class="tx-card tx-stat">
    <div class="tx-card__label">Network event to host alert</div>
    <div class="tx-stat__value">1.1<small>s mean</small></div>
    <p>Delay from the Suricata connection event to the matching Wazuh alert.</p>
  </div>
</div>

These come from two small team rehearsals, not an assigned scenario. What they do and do not
show is set out on the [results page](results/index.md) and in the [paper](paper.md).

<div class="tx-divider">
  <div class="tx-divider__line"></div>
  <div class="tx-divider__label">For judges</div>
  <div class="tx-divider__line"></div>
</div>

<div class="tx-grid tx-grid--3">
  <a class="tx-card" href="paper/">
    <div class="tx-card__label">01 · Presentation and communication</div>
    <h3>Paper and poster</h3>
    <p>The technical paper and the poster, readable in the browser.</p>
    <span class="tx-card__link">Open →</span>
  </a>
  <a class="tx-card" href="handover/">
    <div class="tx-card__label">02 · Repository and documentation</div>
    <h3>Handover</h3>
    <p>Seven questions a newcomer should be able to answer from the repository alone.</p>
    <span class="tx-card__link">Open →</span>
  </a>
  <a class="tx-card" href="architecture/">
    <div class="tx-card__label">03 · Infrastructure and architecture</div>
    <h3>Architecture</h3>
    <p>Networks, nodes, trust boundary, and which tool owns which layer.</p>
    <span class="tx-card__link">Open →</span>
  </a>
  <a class="tx-card" href="results/">
    <div class="tx-card__label">04 · Technical achievement</div>
    <h3>Results</h3>
    <p>Detection against recorded ground truth, with a timeline generated from the evidence.</p>
    <span class="tx-card__link">Open →</span>
  </a>
  <a class="tx-card" href="evidence/week6-rebuild-runbook/">
    <div class="tx-card__label">05 · Reporting and reproducibility</div>
    <h3>Rebuild runbook</h3>
    <p>How the range is rebuilt, what was rebuilt once already, and what was not.</p>
    <span class="tx-card__link">Open →</span>
  </a>
  <a class="tx-card" href="handover/known-limitations/">
    <div class="tx-card__label">06 · Technical ownership</div>
    <h3>Known limitations</h3>
    <p>What failed or is incomplete, stated plainly, with every manual step we found.</p>
    <span class="tx-card__link">Open →</span>
  </a>
</div>

<div class="tx-divider">
  <div class="tx-divider__line"></div>
  <div class="tx-divider__label">Week by week</div>
  <div class="tx-divider__line"></div>
</div>

<div class="tx-grid tx-grid--4">
  <a class="tx-card" href="evidence/week1/">
    <span class="tx-state tx-state--done">Complete</span>
    <div class="tx-card__label">Week 1</div>
    <h3>Cloud foundation</h3>
    <p>OpenStack through Terraform, hosts through Ansible, one WireGuard entry point.</p>
    <span class="tx-card__link">Evidence →</span>
  </a>
  <a class="tx-card" href="evidence/week2/">
    <span class="tx-state tx-state--done">Deployed</span>
    <div class="tx-card__label">Week 2</div>
    <h3>Kubernetes and GitOps</h3>
    <p>kubeadm, Cilium, Argo CD, Sealed Secrets, Cinder storage and ingress.</p>
    <span class="tx-card__link">Evidence →</span>
  </a>
  <a class="tx-card" href="evidence/week3/">
    <span class="tx-state tx-state--done">Deployed</span>
    <div class="tx-card__label">Week 3</div>
    <h3>Telemetry and platform</h3>
    <p>Prometheus, Grafana, Wazuh, Suricata and the Student Project Platform.</p>
    <span class="tx-card__link">Evidence →</span>
  </a>
  <a class="tx-card" href="evidence/week4/">
    <span class="tx-state tx-state--open">Staged</span>
    <div class="tx-card__label">Week 4</div>
    <h3>Agent Control Plane</h3>
    <p>Manifests, policies and sealed secrets are in Git. Approved images and endpoint were not issued.</p>
    <span class="tx-card__link">Evidence →</span>
  </a>
  <a class="tx-card" href="results/">
    <span class="tx-state tx-state--partial">Rehearsals only</span>
    <div class="tx-card__label">Week 5</div>
    <h3>Detection and forensics</h3>
    <p>Two scripted runs with recorded ground truth. No assigned scenario was run.</p>
    <span class="tx-card__link">Results →</span>
  </a>
  <a class="tx-card" href="evidence/week6-status/">
    <span class="tx-state tx-state--partial">Partly done</span>
    <div class="tx-card__label">Week 6</div>
    <h3>Reproducibility</h3>
    <p>Baseline frozen, runbook written, paper done. The full teardown was not run.</p>
    <span class="tx-card__link">Status →</span>
  </a>
  <a class="tx-card" href="evidence/week7/">
    <span class="tx-state tx-state--done">Written</span>
    <div class="tx-card__label">Week 7</div>
    <h3>Handover and release</h3>
    <p>Handover, release notes, limitations and a CI check on the GitOps tree.</p>
    <span class="tx-card__link">Evidence →</span>
  </a>
</div>

<div class="tx-divider">
  <div class="tx-divider__line"></div>
  <div class="tx-divider__label">Team</div>
  <div class="tx-divider__line"></div>
</div>

<div class="tx-team">
  <div class="tx-member">
    <div class="tx-member__name">Ayush Beekum</div>
    <div class="tx-member__role">Purple Team A</div>
  </div>
  <div class="tx-member">
    <div class="tx-member__name">Shavir Vallabh</div>
    <div class="tx-member__role">Purple Team A</div>
  </div>
  <div class="tx-member">
    <div class="tx-member__name">Diya Narotam</div>
    <div class="tx-member__role">Purple Team A</div>
  </div>
  <div class="tx-member">
    <div class="tx-member__name">Tafara Katsande</div>
    <div class="tx-member__role">Purple Team A</div>
  </div>
</div>
