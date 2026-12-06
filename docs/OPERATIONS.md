# Operating the range

How to do the routine jobs on the UPTime range, and where the full procedure for each lives. Every
block says where it runs. Private values (addresses, keys, passwords) come from your own private
inventory and are never written here.

| I want to | Go to |
| --- | --- |
| Get a laptop ready to work on the range | [Workstation setup](WORKSTATION-SETUP.md) |
| Check that the range is healthy | [1. Health check](#1-health-check) |
| Run a login rehearsal and keep its evidence | [2. Run a rehearsal](#2-run-a-rehearsal) |
| Change something that runs in the cluster | [3. Change the cluster](#3-change-the-cluster) |
| Add or rotate a credential | [4. Add or rotate a secret](#4-add-or-rotate-a-secret) |
| Release a new version of the web platform | [Platform deployment](../platform/DEPLOY.md) |
| Change a host or the cloud | [5. Change a host or the cloud](#5-change-a-host-or-the-cloud) |
| Rebuild the whole range | [Rebuild runbook](../evidence/week6/rebuild-runbook.md) |
| Fix something that broke | [6. When something breaks](#6-when-something-breaks) |
| Know which machine a command belongs on | [Where commands run](COMMAND-LOCATIONS.md) |

## 0. Reaching a host

RUN ON: WORKSTATION, from `infrastructure/ansible/`, with your WireGuard tunnel up.

The team key is not your default SSH key, so take the user, key and address from the inventory. This
helper is used by every section below:

```bash
host() {   # usage: host k8s-cp-01 "command"
  eval "$(ansible-inventory -i inventories/private/hosts.yml --host "$1" | python3 -c \
    'import sys,json,os; d=json.load(sys.stdin); print("K=" + os.path.expanduser(d["ansible_ssh_private_key_file"]), "U=" + d["ansible_user"], "H=" + d["ansible_host"])')"
  ssh -i "$K" "$U@$H" "$2"
}
```

`kubectl` exists only on `k8s-cp-01`; there is no cluster credential on any laptop.

## 1. Health check

Run these in order. Stop at the first one that is wrong and use [section 6](#6-when-something-breaks).

| Check | Command | Healthy looks like |
| --- | --- | --- |
| Tunnel | `sudo wg show` | a `latest handshake` within the last two minutes |
| All five hosts | `ansible all -i inventories/private/hosts.yml -m ping` | five `SUCCESS` |
| Cluster nodes | `host k8s-cp-01 "kubectl get nodes"` | three nodes, all `Ready` |
| Argo CD | `host k8s-cp-01 "kubectl -n argocd get applications"` | every application `Synced` and `Healthy` |
| Anything not running | `host k8s-cp-01 "kubectl get pods -A --field-selector=status.phase!=Running,status.phase!=Succeeded"` | `No resources found` |
| Wazuh agents | `host edge-01 "sudo /var/ossec/bin/agent_control -l"` | the four private nodes listed as `Active` |
| Suricata | `host edge-01 "systemctl is-active suricata"` | `active` |
| Suricata is writing | `host edge-01 "sudo tail -n1 /var/log/suricata/eve.json"` | a timestamp from the last few minutes |
| Web platform | `curl -s -o /dev/null -w '%{http_code}\n' https://platform.purple-teama.scc26.lan:30443/` | `200` (needs the `/etc/hosts` line and team CA from [workstation setup](WORKSTATION-SETUP.md) step 7) |

The Argo CD application named `root` watches `gitops/applications/` on `dev`; every other application
comes from there.

## 2. Run a rehearsal

A rehearsal is a scripted set of SSH logins from `k8s-cp-01` to `edge-01`, with a record of what was
attempted, so the sensors can be graded against it. Only team-owned hosts are involved. The three
existing runs are in [`project/runs/`](../project/runs/); use them as worked examples.

**Before.** Pass the [health check](#1-health-check). Pick a new run id, for example `run-004-dryrun`,
and copy the template:

```bash
# RUN ON: WORKSTATION, repository root
cp -r project/runs/run-template project/runs/run-004-dryrun
mkdir -p project/runs/run-004-dryrun/evidence
git rev-parse HEAD        # goes in the manifest as source.commit
```

**Accounts.** Failed logins either use a username that does not exist (as in runs 1 and 2) or a real
account offered the wrong key (as in run 3). Good logins need a temporary account on `edge-01` whose
public key is authorised. Create it for the run and remove it afterwards; record both in the manifest.

**Run.** Copy [`login-drill.sh`](../project/runs/login-drill.sh) to `k8s-cp-01` and run it there. This
example repeats run 3 (real user, wrong key, good logins at attempts 3, 8 and 13, ten-minute baseline):

```bash
# RUN ON: k8s-cp-01
./login-drill.sh -t <edge-01 private address> \
  -u scc26-good -b ~/.ssh/scc26_wrong \
  -g scc26-good -k ~/.ssh/scc26_good \
  -n 15 -G 3,8,13 -w 600 -o ~/run-004
```

It writes `truth.txt` (one line per attempt) and `times.txt` (baseline start, scenario start and end,
in UTC), and refuses to finish cleanly if any attempt did not behave as intended.

**Collect.** Copy the two files back, then export each sensor's records for the run window. Take the
times from `times.txt`.

```bash
# RUN ON: WORKSTATION, from infrastructure/ansible/, with host() defined
R=../../project/runs/run-004-dryrun/evidence
START=<scenario_start>   END=<scenario_end>        # from times.txt, e.g. 2026-12-05T17:32:34Z

host k8s-cp-01 "cat ~/run-004/truth.txt" > $R/truth.txt
host k8s-cp-01 "cat ~/run-004/times.txt" > $R/times.txt

host edge-01 "sudo cat /var/ossec/logs/alerts/alerts.json" \
  | python3 ../../project/runs/export-window.py $START $END > $R/wazuh.json
host edge-01 "sudo cat /var/log/suricata/eve.json" \
  | python3 ../../project/runs/export-window.py $START $END --pad 30 > $R/suricata.json
host edge-01 "sudo journalctl -u sshd -o short-iso --since '$START' --until '$END'" > $R/sshd.txt
```

Suricata writes a connection's `flow` record when the flow closes, so its window is padded by 30
seconds. To check the baseline was quiet, export `alerts.json` again for `baseline_start` to
`scenario_start` into `wazuh-baseline.json`; run 3's was empty.

**Grade.** For every attempt in `truth.txt`, find the Suricata `ssh` event and the Wazuh event that
follow it. An attack alert is Wazuh rule 5710; a legitimate login gives rule 5715. Quick counts:

```bash
grep -c 'type=bad' $R/truth.txt; grep -c '"id":"5710"' $R/wazuh.json; grep -c '"event_type":"ssh"' $R/suricata.json
```

**Record.** Fill in `manifest.yaml` (times, commit, evidence, detections, false positives, false
negatives, telemetry gaps) and write `results.txt` in the style of
[run 3's](../project/runs/run-003-dryrun/evidence/results.tx). Remove the temporary account. Open a pull
request into `dev` with the run folder only.

## 3. Change the cluster

Everything in the cluster is applied by Argo CD from `dev`. A change made with `kubectl edit` is
reverted.

1. Branch from `dev` and change the manifest under `gitops/resources/`, or add an Application under
   `gitops/applications/`.
2. Pin every team image by digest (`@sha256:` and 64 hex characters), not by tag.
3. Open a pull request into `dev`. The `gitops-check` workflow ([`scripts/check_gitops.py`](../scripts/check_gitops.py))
   fails it if there is a plaintext secret, an unpinned team image or a leftover `REPLACE_` placeholder.
4. After the merge, watch it arrive: `host k8s-cp-01 "kubectl -n argocd get applications"`.
5. Check the outcome a user would see, not just `Synced`.

To diagnose, look on `k8s-cp-01` with `kubectl describe` and `kubectl logs`, then make the fix in Git.
Full rules: [Git workflow](../CONTRIBUTING.md).

## 4. Add or rotate a secret

Credentials reach Git only as SealedSecrets: encrypted on a laptop with the cluster's public
certificate, opened only by the controller inside the cluster.

```bash
# RUN ON: WORKSTATION
# 1. write the plain Secret OUTSIDE the repository
$EDITOR ~/.config/scc26-secrets/<name>-secret.yaml
# 2. seal it into the repository
kubeseal --cert ~/.config/scc26-secrets/purple-teama-sealed-secrets.cert --format yaml \
  < ~/.config/scc26-secrets/<name>-secret.yaml > gitops/resources/<app>/<name>-sealed.yaml
# 3. pull request into dev as in section 3
```

Keep the plain file: a rebuilt cluster has a new key, and every secret must be sealed again from the
originals. Rotating is the same procedure with the new value. Full rules:
[Secrets and local files](SECRETS-AND-LOCAL-FILES.md).

## 5. Change a host or the cloud

| Layer | Change it in | Apply with |
| --- | --- | --- |
| Cloud (instances, networks, security groups) | `infrastructure/terraform/` | `terraform plan`, then `terraform apply` (Terraform owners only; state is shared by direct message) |
| `edge-01` (VPN, firewall, DNS, Wazuh manager, Suricata) | `infrastructure/ansible/roles/` | `ansible-playbook -i inventories/private/hosts.yml playbooks/edge.yml` |
| Wazuh agents on the private nodes | `roles/wazuh_agent` | `playbooks/wazuh-agents.yml`, after `edge.yml` |
| Kubernetes nodes | `roles/kube_prereqs`, `roles/kubeadm` | `playbooks/kubernetes-prereqs.yml`, `playbooks/kubernetes.yml` |

Always run a plan or `--check --diff` first. Compare your private inventory with a teammate's before
running `edge.yml`: an older copy can undo their changes. Run a playbook twice; the second run should
report `changed=0`.

## 6. When something breaks

Symptoms the team has actually hit, and what fixed them.

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Every host times out | WireGuard tunnel down | `sudo wg-quick up <your own config>`; never use a teammate's config |
| `Permission denied (publickey)` | Plain `ssh` with your default key | Use the inventory key ([section 0](#0-reaching-a-host)) |
| `*.purple-teama.scc26.lan` does not resolve | The VPN config sets no DNS | `/etc/hosts` line from [workstation setup](WORKSTATION-SETUP.md) step 7 |
| Browser certificate warning | Team CA not trusted on this laptop | Workstation setup step 7 |
| Platform pods in `ImagePullBackOff` | Wrong digest (a Git hash pasted instead), or a bad registry credential | Check the digest against the CI run summary; re-seal `ghcr-pull` from a clean token ([platform deployment](../platform/DEPLOY.md)) |
| Argo CD shows `OutOfSync` that does not clear | A sealed secret was sealed against a different cluster, or a manifest is invalid | `kubectl -n argocd describe application <name>` on `k8s-cp-01` |
| No Wazuh alerts at all | Agents not enrolled, or the manager address missing from `all.yml` | `agent_control -l`; [workstation setup](WORKSTATION-SETUP.md) step 4; rerun `edge.yml` then `wazuh-agents.yml` |
| A failed login with a real username raised no alert | Not a fault: a known gap in Wazuh's default rules | See [run 3](../project/runs/run-003-dryrun/) |
| Ansible hangs at random | Disk stalls on the cloud host | [Week 1 troubleshooting](../evidence/week1/troubleshooting.md), item 1 |

The full list of manual steps found while building and rebuilding is in
[Known limitations](KNOWN-LIMITATIONS.md).
