#!/usr/bin/env bash
# Week 3 Part B (issue #20): generate the Wazuh indexer/dashboard certificates and passwords
# privately, then seal them offline with kubeseal. RUN ON: WORKSTATION, from inside the repo.
#
#   bash gitops/templates/wazuh-secrets.sh generate   # certs + passwords -> private dir
#   bash gitops/templates/wazuh-secrets.sh api        # prompts (hidden) for the Wazuh API user on edge-01
#   bash gitops/templates/wazuh-secrets.sh seal       # kubeseal every plaintext file that exists
#   bash gitops/templates/wazuh-secrets.sh status     # which files exist (names only, no contents)
#
# Plaintext goes to ~/.config/scc26-secrets (never the repo). Nothing secret is printed.
# `generate` refuses to run twice: the indexer stores password hashes at first start, so new
# passwords would no longer match an initialised volume.
# The Filebeat key and certificate stay in the private directory for the edge-01 playbook.
set -euo pipefail
umask 077

DIR="${SCC26_SECRETS_DIR:-$HOME/.config/scc26-secrets}"
CERT="${SEALED_SECRETS_CERT:-$DIR/purple-teama-sealed-secrets.cert}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
NS="wazuh"
OUT="$REPO/gitops/resources/wazuh"
CERTS="$DIR/wazuh-certs"
SECRETS="indexer-certs dashboard-certs indexer-users indexer-cred dashboard-cred wazuh-api-cred"
# Subjects must match admin_dn / nodes_dn in gitops/resources/wazuh/indexer-config.yaml.
SUBJ="/C=US/L=California/O=Company"

die() { echo "ERROR: $*" >&2; exit 1; }

private_dir() {
  mkdir -p "$DIR"; chmod 700 "$DIR"
  if git -C "$DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    die "$DIR is inside a Git working tree; choose a private directory outside every repository"
  fi
}

rand() {  # 20 random alphanumerics plus fixed upper/lower/digit/symbol so password policies pass
  local r; r="$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 20)"
  printf '%sAa1.' "$r"
}

bcrypt_hash() {
  if command -v htpasswd >/dev/null 2>&1; then
    htpasswd -bnBC 12 "" "$1" | tr -d ':\n'
  elif python3 -c 'import bcrypt' >/dev/null 2>&1; then
    python3 -c 'import bcrypt,sys; print(bcrypt.hashpw(sys.argv[1].encode(), bcrypt.gensalt(12, b"2a")).decode(), end="")' "$1"
  else
    die "need htpasswd (sudo apt install apache2-utils) or python3-bcrypt to hash passwords"
  fi
}

mkcert() {  # name, common name, extra args for the CA
  local name="$1" cn="$2"
  openssl genrsa -out "$CERTS/$name-key-temp.pem" 2048 2>/dev/null
  openssl pkcs8 -inform PEM -outform PEM -in "$CERTS/$name-key-temp.pem" -topk8 -nocrypt \
    -v1 PBE-SHA1-3DES -out "$CERTS/$name-key.pem" 2>/dev/null
  openssl req -new -key "$CERTS/$name-key.pem" -out "$CERTS/$name.csr" -subj "$SUBJ/CN=$cn"
  openssl x509 -req -days 3650 -in "$CERTS/$name.csr" -CA "$CERTS/root-ca.pem" \
    -CAkey "$CERTS/root-ca-key.pem" -CAcreateserial -sha256 -out "$CERTS/$name.pem" 2>/dev/null
  rm -f "$CERTS/$name-key-temp.pem" "$CERTS/$name.csr"
}

indent() { sed 's/^/    /' "$1"; }

secret_yaml() {  # name, then key=file pairs ("-" prefix on value = literal string)
  local name="$1"; shift
  {
    printf 'apiVersion: v1\nkind: Secret\nmetadata:\n  name: %s\n  namespace: %s\ntype: Opaque\nstringData:\n' "$name" "$NS"
    local pair key val
    for pair in "$@"; do
      key="${pair%%=*}"; val="${pair#*=}"
      if [ "${val#-}" != "$val" ]; then
        printf '  %s: |-\n    %s\n' "$key" "${val#-}"
      else
        printf '  %s: |-\n' "$key"; indent "$val"
      fi
    done
  } > "$DIR/$name-secret.yaml"
}

generate() {
  private_dir
  command -v openssl >/dev/null 2>&1 || die "openssl not found"
  [ ! -e "$DIR/indexer-cred-secret.yaml" ] || die "$DIR/indexer-cred-secret.yaml exists; not regenerating passwords"
  mkdir -p "$CERTS"; chmod 700 "$CERTS"
  openssl genrsa -out "$CERTS/root-ca-key.pem" 2048 2>/dev/null
  openssl req -days 3650 -new -x509 -sha256 -key "$CERTS/root-ca-key.pem" -out "$CERTS/root-ca.pem" -subj "$SUBJ/CN=root-ca"
  mkcert admin admin
  mkcert node indexer
  mkcert filebeat filebeat
  chmod 600 "$CERTS"/*.pem

  local admin_pw kibana_pw
  admin_pw="$(rand)"; kibana_pw="$(rand)"
  {
    printf -- '---\n_meta:\n  type: "internalusers"\n  config_version: 2\n'
    printf 'admin:\n  hash: "%s"\n  reserved: true\n  backend_roles:\n  - "admin"\n  description: "Wazuh admin"\n' "$(bcrypt_hash "$admin_pw")"
    printf 'kibanaserver:\n  hash: "%s"\n  reserved: true\n  description: "Dashboard to indexer"\n' "$(bcrypt_hash "$kibana_pw")"
  } > "$DIR/wazuh-internal_users.yml"

  secret_yaml indexer-certs root-ca.pem="$CERTS/root-ca.pem" node.pem="$CERTS/node.pem" \
    node-key.pem="$CERTS/node-key.pem" admin.pem="$CERTS/admin.pem" admin-key.pem="$CERTS/admin-key.pem"
  secret_yaml dashboard-certs root-ca.pem="$CERTS/root-ca.pem"
  secret_yaml indexer-users internal_users.yml="$DIR/wazuh-internal_users.yml"
  secret_yaml indexer-cred username="-admin" password="-$admin_pw"
  secret_yaml dashboard-cred username="-kibanaserver" password="-$kibana_pw"
  printf '%s' "$admin_pw" > "$DIR/wazuh-indexer-admin.password"   # needed by Filebeat on edge-01
  chmod 600 "$DIR"/wazuh-* "$DIR"/*-secret.yaml
  echo "Generated certificates and passwords in $DIR (names only: indexer-certs dashboard-certs indexer-users indexer-cred dashboard-cred)."
  echo "Next: '$0 api' then '$0 seal'. Back up $DIR somewhere private: it cannot be regenerated safely."
}

api() {
  private_dir
  local user pw
  printf 'Wazuh API user on edge-01 [wazuh-wui]: ' >&2; IFS= read -r user; user="${user:-wazuh-wui}"
  printf 'Wazuh API password (input hidden): ' >&2; IFS= read -r -s pw; echo >&2
  [ -n "$pw" ] || die "empty password; nothing written"
  secret_yaml wazuh-api-cred username="-$user" password="-$pw"
  chmod 600 "$DIR/wazuh-api-cred-secret.yaml"
  echo "Created $DIR/wazuh-api-cred-secret.yaml. Next: '$0 seal'."
}

seal_one() {
  local name="$1" src="$DIR/$1-secret.yaml" tmp
  if [ ! -e "$src" ]; then echo "skip   $name (no $src yet)"; return 0; fi
  tmp="$(mktemp)"
  kubeseal --cert "$CERT" --format yaml < "$src" > "$tmp"
  grep -q '^kind: SealedSecret' "$tmp" || { rm -f "$tmp"; die "kubeseal did not produce a SealedSecret for $name"; }
  if grep -q -E 'stringData|PRIVATE KEY' "$tmp"; then rm -f "$tmp"; die "plaintext detected in sealed output for $name; nothing written"; fi
  if ! grep -q '^  annotations:' "$tmp"; then   # sealed secrets apply before the workloads that mount them
    awk '{print} /^metadata:[[:space:]]*$/ && !d {print "  annotations:"; print "    argocd.argoproj.io/sync-wave: \"-3\""; d=1}' "$tmp" > "$tmp.w"; mv "$tmp.w" "$tmp"
  fi
  mv "$tmp" "$OUT/$name-sealed.yaml"; chmod 644 "$OUT/$name-sealed.yaml"
  echo "sealed $name -> ${OUT#$REPO/}/$name-sealed.yaml"
}

seal() {
  command -v kubeseal >/dev/null 2>&1 || die "kubeseal is not installed"
  [ -e "$CERT" ] || die "sealing certificate not found: $CERT (playbooks/argocd.yml --tags cert)"
  ! grep -q 'PRIVATE KEY' "$CERT" || die "$CERT contains a private key; refusing to use it"
  mkdir -p "$OUT"
  local n; for n in $SECRETS; do seal_one "$n"; done
}

status() {
  local n
  for n in $SECRETS; do
    printf '%-16s plaintext: %-3s sealed: %s\n' "$n" \
      "$([ -e "$DIR/$n-secret.yaml" ] && echo yes || echo no)" \
      "$([ -e "$OUT/$n-sealed.yaml" ] && echo yes || echo no)"
  done
}

case "${1:-}" in
  generate) generate ;; api) api ;; seal) seal ;; status) status ;;
  *) echo "usage: $0 generate | api | seal | status"; exit 2 ;;
esac
