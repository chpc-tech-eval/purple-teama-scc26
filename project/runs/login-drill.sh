#!/usr/bin/env bash
# Scripted SSH login drill with recorded ground truth.
#
# RUN ON: k8s-cp-01, against edge-01 only (team-owned hosts). Never point it anywhere else.
#
# Re-creation of the drill used for rehearsal runs 2 and 3, written from their retained
# truth.txt and results.txt. It produces truth.txt and times.txt in the same format. The
# original script was not committed; if it is, prefer it and delete this one.
#
#   ./login-drill.sh -t <edge-01 private address> -u <user for failed logins> \
#       -b <key offered on failed logins> -g <user for good logins> -k <right key> \
#       -n 15 -G 3,8,13 -w 600 -o ./evidence
#
# -w waits that many seconds first, recording a quiet baseline (run 3 used 600, the course asks
# for 10 to 15 minutes). -s is the gap between attempts in seconds (default 4).
#
# Failed logins:  run 2 used a user that does not exist; run 3 used a real user with a wrong key.
# Good logins:    attempt numbers listed in -G use the good user and the right key.
set -euo pipefail

TARGET="" BAD_USER="" BAD_KEY="" GOOD_USER="" GOOD_KEY=""
COUNT=10 GOOD_AT="3,6,9" GAP=4 WAIT=0 OUTDIR="./evidence"
while getopts "t:u:b:g:k:n:G:s:w:o:" opt; do
  case "$opt" in
    t) TARGET=$OPTARG ;;   u) BAD_USER=$OPTARG ;;  b) BAD_KEY=$OPTARG ;;
    g) GOOD_USER=$OPTARG ;; k) GOOD_KEY=$OPTARG ;; n) COUNT=$OPTARG ;;
    G) GOOD_AT=$OPTARG ;;   s) GAP=$OPTARG ;;      w) WAIT=$OPTARG ;;
    o) OUTDIR=$OPTARG ;;
    *) sed -n '2,24p' "$0"; exit 2 ;;
  esac
done
for v in TARGET BAD_USER BAD_KEY GOOD_USER GOOD_KEY; do
  [ -n "${!v}" ] || { echo "missing $v (see the usage at the top of this file)" >&2; exit 2; }
done

mkdir -p "$OUTDIR"
truth="$OUTDIR/truth.txt"; times="$OUTDIR/times.txt"
[ -e "$truth" ] && { echo "$truth already exists; use a new -o folder for each run" >&2; exit 1; }

utc() { date -u +%Y-%m-%dT%H:%M:%SZ; }
opts=(-o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new)

if (( WAIT > 0 )); then
  echo "baseline_start=$(utc)" > "$times"
  echo "baseline: waiting $WAIT s with no activity"
  sleep "$WAIT"
fi
echo "scenario_start=$(utc)" >> "$times"
for ((i = 1; i <= COUNT; i++)); do
  if [[ ",$GOOD_AT," == *",$i,"* ]]; then
    kind=good expected=SUCCESS user=$GOOD_USER key=$GOOD_KEY
  else
    kind=bad expected=FAILED user=$BAD_USER key=$BAD_KEY
  fi
  stamp=$(utc)
  if ssh "${opts[@]}" -i "$key" "$user@$TARGET" true </dev/null >/dev/null 2>&1; then got=SUCCESS; else got=FAILED; fi
  echo "$stamp attempt=$i type=$kind expected=$expected got=$got" | tee -a "$truth"
  (( i < COUNT )) && sleep "$GAP"
done
echo "scenario_end=$(utc)" >> "$times"

if grep -q 'expected=SUCCESS got=FAILED\|expected=FAILED got=SUCCESS' "$truth"; then
  echo "WARNING: at least one attempt did not behave as intended; the run is not valid as recorded" >&2
  exit 1
fi
echo "done: $(grep -c type=bad "$truth") failed and $(grep -c type=good "$truth") good logins in $truth"
