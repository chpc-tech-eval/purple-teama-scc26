# Bringing a workstation up to the team state

For a team member (or a reviewer with access) whose laptop was not used for the original build. Written
after doing exactly this on 2 December 2026; each step below was a manual intervention that nothing
previously documented. Nothing here changes the servers.

All commands **RUN ON: WORKSTATION**. Private values (addresses, keys) come from your own private
inventory; none are written here.

## 0. What you need from a team member, by direct message
- your own WireGuard client config (never someone else's: two devices on one config knock each other off);
- `inventories/private/hosts.yml` and `inventories/private/group_vars/{all,edge_nodes}.yml`;
- `terraform.tfvars` and `terraform.tfstate` (Terraform owners only);
- the Student Platform invite code and the Grafana admin password, if you need to log in.

Your public SSH key and WireGuard public key must already be in the private `group_vars` and applied.

## 1. Code and tools
```bash
git switch dev && git pull --ff-only
brew install kubeseal          # or the Linux package; also needed: git, ssh, terraform, ansible, openstack CLI
```

## 2. Private network first
Every host is reachable only through the tunnel. If all five hosts time out, the tunnel is down.
```bash
sudo wg-quick up <path-to-your-own>.conf
sudo wg show                   # expect a recent "latest handshake"
cd infrastructure/ansible
ansible all -i inventories/private/hosts.yml -m ping      # expect 5 x SUCCESS
```

## 3. Terraform agrees with the cloud (Terraform owners only)
```bash
cd infrastructure/terraform/environment
terraform init && terraform plan       # must say "No changes"; if not, your state file is stale: stop
```

## 4. Inventory variables added after Week 1
`group_vars/all.yml` must contain the Wazuh manager address (the private address of `edge-01`):
```yaml
wazuh_manager_address: "<edge-01 private address>"
```
Compare your private files with a teammate's before running `edge.yml`: an older copy can undo their changes.

## 5. Sealing certificate (public)
```bash
cd infrastructure/ansible
ansible-playbook -i inventories/private/hosts.yml playbooks/argocd.yml --tags cert
grep -c 'PRIVATE KEY' ~/.config/scc26-secrets/purple-teama-sealed-secrets.cert     # must print 0
```

## 6. SSH with the inventory's key
Plain `ssh user@host` fails with `Permission denied (publickey)` because the team key is not your default.
Take the user and key from the inventory:
```bash
eval $(ansible-inventory -i inventories/private/hosts.yml --host k8s-cp-01 | python3 -c \
  'import sys,json,os; d=json.load(sys.stdin); print("CPKEY=" + os.path.expanduser(d["ansible_ssh_private_key_file"]), "CPUSER=" + d["ansible_user"], "CPHOST=" + d["ansible_host"])')
ssh -i "$CPKEY" "$CPUSER@$CPHOST" "kubectl get nodes"
```
`kubectl` stays on `k8s-cp-01`; do not copy a kubeconfig to the workstation ([COMMAND-LOCATIONS.md](COMMAND-LOCATIONS.md)).

## 7. Team hostnames and the team CA
The WireGuard client config sets no DNS server, so `*.purple-teama.scc26.lan` does not resolve on a
workstation. Until that is automated, add one line to `/etc/hosts` pointing the three names at a worker node:
```
<worker private address> platform.purple-teama.scc26.lan grafana.purple-teama.scc26.lan smoke.purple-teama.scc26.lan
```
Export the team CA (a public certificate) and trust it:
```bash
ssh -i "$CPKEY" "$CPUSER@$CPHOST" "kubectl -n cert-manager get secret scc26-ca-root -o jsonpath='{.data.ca\.crt}' | base64 -d" \
  > ~/.config/scc26-secrets/scc26-ca.crt
head -1 ~/.config/scc26-secrets/scc26-ca.crt       # must print -----BEGIN CERTIFICATE-----
# macOS:
sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ~/.config/scc26-secrets/scc26-ca.crt
curl -s https://smoke.purple-teama.scc26.lan:30443/        # expect: scc26-smoke-ok
```

## 8. Done when
- `ansible ... -m ping` returns five `SUCCESS`;
- `terraform plan` says "No changes" (owners);
- the smoke URL answers over TLS without a certificate warning;
- `kubectl -n argocd get applications` on `k8s-cp-01` lists the applications as `Synced`.

## What not to do while catching up
- Do not re-run playbooks "to be safe": the servers are already converged.
- Do not re-seal existing secrets: that rewrites files other members own, and a new database password
  would no longer match an initialised database.
