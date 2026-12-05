#!/usr/bin/env bash
# Week 4 Part B (README steps 4-5): generate the ACP secrets privately and seal them offline.
# RUN ON: WORKSTATION, from anywhere inside the repository.
#
#   bash gitops/templates/acp-secrets.sh generate   # DB passwords + signing key pair -> private dir
#   bash gitops/templates/acp-secrets.sh model      # prompts (hidden) for the model API key
#   bash gitops/templates/acp-secrets.sh seal       # kubeseal every plaintext file that exists
#   bash gitops/templates/acp-secrets.sh status     # which files exist (names only, no contents)
#
# Plaintext goes to ~/.config/scc26-secrets (never the repo). Nothing secret is printed.
# `generate` refuses to run twice: the PostgreSQL init script only runs on an empty data
# directory, so new passwords would no longer match an initialised database.
set -euo pipefail
umask 077

DIR="${SCC26_SECRETS_DIR:-$HOME/.config/scc26-secrets}"
CERT="${SEALED_SECRETS_CERT:-$DIR/purple-teama-sealed-secrets.cert}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
ACP_NS="agent-control-plane"
PLATFORM_NS="student-platform"
ACP_OUT="$REPO/gitops/resources/agent-control-plane"
# acp-signing is kept in gitops/staged/ until Week 4 is activated; it then moves to
# gitops/resources/student-platform/ (see gitops/staged/README.md).
PLATFORM_OUT="$REPO/gitops/staged"
DB_HOST="agent-control-plane-postgres.${ACP_NS}.svc.cluster.local:5432/agent_control_plane"
ACP_SECRETS="acp-db-owner acp-db-app acp-verification acp-model"

die() { echo "ERROR: $*" >&2; exit 1; }

# macOS ships LibreSSL as /usr/bin/openssl, and older builds cannot create Ed25519 keys.
pick_openssl() {
  local c
  for c in openssl /opt/homebrew/opt/openssl@3/bin/openssl /usr/local/opt/openssl@3/bin/openssl; do
    if "$c" genpkey -algorithm ED25519 >/dev/null 2>&1; then OPENSSL="$c"; return 0; fi
  done
  die "no openssl with Ed25519 support found (brew install openssl@3)"
}

private_dir() {
  mkdir -p "$DIR"
  chmod 700 "$DIR"
  if git -C "$DIR" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    die "$DIR is inside a Git working tree; choose a private directory outside every repository"
  fi
}

generate() {
  private_dir
  pick_openssl
  local name
  for name in acp-db-owner acp-db-app; do
    [ ! -e "$DIR/$name-secret.yaml" ] || die "$DIR/$name-secret.yaml already exists; not regenerating database passwords"
  done

  # README step 4, verbatim: Ed25519 signing key pair (skipped if you already made it).
  if [ ! -e "$DIR/acp-signing-private.pem" ]; then
    "$OPENSSL" genpkey -algorithm ED25519 -out "$DIR/acp-signing-private.pem"
  fi
  "$OPENSSL" pkey -in "$DIR/acp-signing-private.pem" -pubout -out "$DIR/acp-signing-public.pem"
  chmod 600 "$DIR/acp-signing-private.pem"

  local owner_pw app_pw
  owner_pw="$("$OPENSSL" rand -hex 32)"   # hex: safe inside a database URL without escaping
  app_pw="$("$OPENSSL" rand -hex 32)"

  cat > "$DIR/acp-db-owner-secret.yaml" <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: acp-db-owner
  namespace: $ACP_NS
type: Opaque
stringData:
  POSTGRES_PASSWORD: "$owner_pw"
  ACP_MIGRATION_DATABASE_URL: "postgresql://acp_owner:$owner_pw@$DB_HOST"
YAML

  cat > "$DIR/acp-db-app-secret.yaml" <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: acp-db-app
  namespace: $ACP_NS
type: Opaque
stringData:
  ACP_APP_PASSWORD: "$app_pw"
  ACP_DATABASE_URL: "postgresql://acp_app:$app_pw@$DB_HOST"
YAML

  {
    cat <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: acp-verification
  namespace: $ACP_NS
type: Opaque
stringData:
  public.pem: |
YAML
    sed 's/^/    /' "$DIR/acp-signing-public.pem"
  } > "$DIR/acp-verification-secret.yaml"

  {
    cat <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: acp-signing
  namespace: $PLATFORM_NS
type: Opaque
stringData:
  private.pem: |
YAML
    sed 's/^/    /' "$DIR/acp-signing-private.pem"
  } > "$DIR/acp-signing-secret.yaml"

  echo "Created in $DIR: acp-db-owner, acp-db-app, acp-verification, acp-signing (plaintext, mode 600)."
  echo "Keep these files. Next: '$0 seal' (and '$0 model' once you have the model API key)."
}

model() {
  private_dir
  local key
  printf 'Paste the model API key (input hidden), then press Enter: ' >&2
  IFS= read -r -s key
  echo >&2
  [ -n "$key" ] || die "empty key; nothing written"
  {
    cat <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: acp-model
  namespace: $ACP_NS
type: Opaque
stringData:
  ACP_MODEL_API_KEY: |-
YAML
    printf '    %s\n' "$key"
  } > "$DIR/acp-model-secret.yaml"
  echo "Created $DIR/acp-model-secret.yaml (${#key} characters). Next: '$0 seal'."
}

seal_one() {  # name, output directory, sync wave ("" = none)
  local name="$1" out="$2" wave="$3" src tmp
  src="$DIR/$name-secret.yaml"
  if [ ! -e "$src" ]; then
    echo "skip   $name (no $src yet)"
    return 0
  fi
  tmp="$(mktemp)"
  kubeseal --cert "$CERT" --format yaml < "$src" > "$tmp"
  grep -q '^kind: SealedSecret' "$tmp" || { rm -f "$tmp"; die "kubeseal did not produce a SealedSecret for $name"; }
  if grep -q -E 'stringData|PRIVATE KEY|postgresql://' "$tmp"; then
    rm -f "$tmp"; die "plaintext detected in sealed output for $name; nothing written"
  fi
  if [ -n "$wave" ] && ! grep -q '^  annotations:' "$tmp"; then
    # README step 6: encrypted secrets are applied before the workloads that mount them.
    awk -v w="$wave" '{print} /^metadata:[[:space:]]*$/ && !done {print "  annotations:"; print "    argocd.argoproj.io/sync-wave: \"" w "\""; done=1}' "$tmp" > "$tmp.w"
    mv "$tmp.w" "$tmp"
  fi
  mkdir -p "$out"
  mv "$tmp" "$out/$name-sealed.yaml"
  chmod 644 "$out/$name-sealed.yaml"
  echo "sealed $name -> ${out#$REPO/}/$name-sealed.yaml"
}

seal() {
  command -v kubeseal >/dev/null 2>&1 || die "kubeseal is not installed"
  [ -e "$CERT" ] || die "sealing certificate not found: $CERT (playbooks/argocd.yml --tags cert)"
  ! grep -q 'PRIVATE KEY' "$CERT" || die "$CERT contains a private key; refusing to use it"
  local name
  for name in $ACP_SECRETS; do
    seal_one "$name" "$ACP_OUT" "-3"
  done
  seal_one acp-signing "$PLATFORM_OUT" ""
}

status() {
  local name
  for name in $ACP_SECRETS; do
    printf '%-18s plaintext: %-3s sealed: %s\n' "$name" \
      "$([ -e "$DIR/$name-secret.yaml" ] && echo yes || echo no)" \
      "$([ -e "$ACP_OUT/$name-sealed.yaml" ] && echo yes || echo no)"
  done
  printf '%-18s plaintext: %-3s sealed: %s\n' acp-signing \
    "$([ -e "$DIR/acp-signing-secret.yaml" ] && echo yes || echo no)" \
    "$([ -e "$PLATFORM_OUT/acp-signing-sealed.yaml" ] && echo yes || echo no)"
}

case "${1:-}" in
  generate) generate ;;
  model)    model ;;
  seal)     seal ;;
  status)   status ;;
  *) sed -n '2,12p' "$0"; exit 2 ;;
esac
