#!/usr/bin/env python3
"""Keep only the JSON lines whose "timestamp" falls inside a run window.

RUN ON: WORKSTATION. Reads a Wazuh alerts.json or Suricata eve.json stream on stdin and writes the
matching lines, unchanged, to stdout. Times are UTC (RFC 3339, as in a run manifest); the sensors
write local time with an offset, and both are compared as absolute instants.

    ssh ... "sudo cat /var/ossec/logs/alerts/alerts.json" \
      | python3 project/runs/export-window.py 2026-12-05T17:32:34Z 2026-12-05T17:33:38Z \
      > project/runs/<run-id>/evidence/wazuh.json

Add --pad SECONDS to widen the window at the end, because an alert can follow its event by a
second or two.
"""
import argparse
import json
import sys
from datetime import datetime, timedelta


def when(stamp: str) -> datetime:
    stamp = stamp.replace("Z", "+00:00")
    if len(stamp) > 6 and stamp[-5] in "+-" and stamp[-3] != ":":      # +0200 -> +02:00
        stamp = stamp[:-2] + ":" + stamp[-2:]
    return datetime.fromisoformat(stamp)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("--pad", type=float, default=5.0, help="seconds added after END (default 5)")
    args = ap.parse_args()
    start, end = when(args.start), when(args.end) + timedelta(seconds=args.pad)
    kept = skipped = 0
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            t = when(json.loads(line)["timestamp"])
        except (ValueError, KeyError):
            skipped += 1
            continue
        if start <= t <= end:
            sys.stdout.write(line if line.endswith("\n") else line + "\n")
            kept += 1
    print(f"kept {kept} lines; {skipped} unreadable lines skipped", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
