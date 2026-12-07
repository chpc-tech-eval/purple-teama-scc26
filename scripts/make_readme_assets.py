#!/usr/bin/env python3
"""Draws the banner, icons and diagrams used by the root README.

    python3 scripts/make_readme_assets.py

Every picture is written twice, for light and dark GitHub themes, into docs/assets/readme/.
The palette and the mark vocabulary are those of the project site (website/src/stylesheets):
ink on paper, neutral colours, no gradients. A filled square is a failed login, an open circle a
legitimate one, a vertical tick a connection seen by Suricata, a filled triangle a Wazuh attack
alert. The banner and the results figure are drawn from the retained evidence in project/runs/,
so they change only if the evidence does.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/assets/readme"
RUNS = ROOT / "project/runs"

THEMES = {
    "": dict(paper="#f3f3f1", panel="#e8e8e5", ink="#161616", grey="#5c5c5a", rule="#c9c9c5"),
    "-dark": dict(paper="#161616", panel="#222221", ink="#ecebe7", grey="#a3a29d", rule="#3a3a38"),
}
SANS = "Archivo, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


class Svg:
    def __init__(self, width: int, height: int, theme: dict, title: str, desc: str = "", plate: bool = True):
        self.t, self.w, self.h = theme, width, height
        self.p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
                  f"<title>{title}</title>"]
        if desc:
            self.p.append(f"<desc>{desc}</desc>")
        if plate:
            self.p.append(f'<rect width="{width}" height="{height}" fill="{theme["paper"]}"/>')

    def raw(self, s: str):
        self.p.append(s)

    def text(self, x, y, s, size=16, weight=400, fill="ink", anchor="start", mono=False, spacing=None):
        fam = MONO if mono else SANS
        extra = f' letter-spacing="{spacing}"' if spacing else ""
        self.p.append(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
                      f'fill="{self.t[fill]}" text-anchor="{anchor}"{extra}>{s}</text>')

    def lines(self, x, y, rows, size=14, lead=None, **kw):
        lead = lead or round(size * 1.45)
        for i, row in enumerate(rows):
            self.text(x, y + i * lead, row, size=size, **kw)

    def rect(self, x, y, w, h, fill="none", stroke=None, sw=1.5, dash=None):
        f = self.t.get(fill, fill)
        s = f' stroke="{self.t[stroke]}" stroke-width="{sw}"' if stroke else ""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}"{s}{d}/>')

    def line(self, x1, y1, x2, y2, stroke="ink", sw=1.5, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{self.t[stroke]}" stroke-width="{sw}"{d}/>')

    def path(self, d, fill="none", stroke=None, sw=1.5, dash=None):
        f = self.t.get(fill, fill)
        s = f' stroke="{self.t[stroke]}" stroke-width="{sw}"' if stroke else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.p.append(f'<path d="{d}" fill="{f}"{s}{da}/>')

    def arrow(self, x1, y1, x2, y2, stroke="ink", sw=1.5, dash=None, head=9):
        """Straight arrow; horizontal or vertical only."""
        self.line(x1, y1, x2, y2, stroke, sw, dash)
        if y1 == y2:
            s = 1 if x2 > x1 else -1
            self.path(f"M{x2} {y2} L{x2 - s * head} {y2 - head * 0.55} L{x2 - s * head} {y2 + head * 0.55} Z", fill=stroke)
        else:
            s = 1 if y2 > y1 else -1
            self.path(f"M{x2} {y2} L{x2 - head * 0.55} {y2 - s * head} L{x2 + head * 0.55} {y2 - s * head} Z", fill=stroke)

    def route(self, pts, stroke="ink", sw=1.5, dash=None, head=9):
        """Orthogonal polyline ending in an arrowhead; the last segment must be horizontal or vertical."""
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.p.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" '
                      f'stroke="{self.t[stroke]}" stroke-width="{sw}"{d}/>')
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        if y1 == y2:
            k = 1 if x2 > x1 else -1
            self.path(f"M{x2} {y2} L{x2 - k * head} {y2 - head * 0.55} L{x2 - k * head} {y2 + head * 0.55} Z", fill=stroke)
        else:
            k = 1 if y2 > y1 else -1
            self.path(f"M{x2} {y2} L{x2 - head * 0.55} {y2 - k * head} L{x2 + head * 0.55} {y2 - k * head} Z", fill=stroke)

    # the mark vocabulary
    def failed(self, x, y, r=9):
        self.rect(x - r, y - r, 2 * r, 2 * r, fill="ink")

    def legit(self, x, y, r=9):
        self.p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{self.t["paper"]}" stroke="{self.t["ink"]}" stroke-width="2"/>')

    def alert(self, x, y, r=11):
        self.path(f"M{x} {y - r - 1} L{x - r} {y + r - 2} L{x + r} {y + r - 2} Z", fill="ink")

    def tick(self, x, y, r=14):
        self.line(x, y - r, x, y + r, sw=2)

    def nothing(self, x, y, r=8):
        self.line(x - r, y, x + r, y, stroke="grey", sw=2)

    def cores(self, x, y, n, per_row=8, cell=9, gap=3):
        for i in range(n):
            self.rect(x + (i % per_row) * (cell + gap), y + (i // per_row) * (cell + gap), cell, cell, fill="ink")

    def mark(self, x, y, scale=1.0):
        """The site logo: square, bar, triangle and the stroke that joins them."""
        k = self.t["ink"]
        self.p.append(f'<g transform="translate({x} {y}) scale({scale})">'
                      f'<rect x="6" y="8" width="12" height="12" fill="{k}"/>'
                      f'<rect x="22.5" y="6" width="3" height="36" fill="{k}"/>'
                      f'<path d="M36 27 44 41H28Z" fill="{k}"/>'
                      f'<path d="M12 20 24 24 36 31" fill="none" stroke="{k}" stroke-width="1.6"/></g>')

    def save(self, name: str, suffix: str):
        self.p.append("</svg>")
        (OUT / f"{name}{suffix}.svg").write_text("\n".join(self.p) + "\n")


# ---------- evidence ----------

def _secs(stamp: str, t0: datetime) -> float:
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return (datetime.strptime(stamp.replace("Z", "+0000"), fmt) - t0).total_seconds()
        except ValueError:
            continue
    raise ValueError(stamp)


def _jsonl(path: Path):
    return [json.loads(r) for r in path.read_text().splitlines() if r.strip()]


def run_two():
    """(attempt second, kind), Suricata ssh seconds, (Wazuh second, rule) for rehearsal run 2."""
    evid = RUNS / "run-002-dryrun/evidence"
    t0 = datetime(2026, 12, 5, 10, 23, 0, tzinfo=timezone.utc)
    truth = []
    for row in (evid / "truth.txt").read_text().splitlines():
        parts = row.split()
        if parts:
            truth.append((_secs(parts[0], t0), dict(p.split("=") for p in parts[1:])["type"]))
    ssh = sorted(_secs(e["timestamp"], t0) for e in _jsonl(evid / "suricata.json") if e["event_type"] == "ssh")
    host = sorted((_secs(e["timestamp"], t0), e["rule"]["id"]) for e in _jsonl(evid / "wazuh.json")
                  if e["rule"]["id"] in ("5710", "5715"))
    assert len(truth) == len(ssh) == len(host) == 10
    return truth, ssh, host


def outcomes(run: str):
    """Per attempt, in order: (kind, host result) where host result is alert, success or nothing."""
    evid = RUNS / run / "evidence"
    wazuh = _jsonl(evid / "wazuh.json")
    alerts = sum(1 for e in wazuh if e["rule"]["id"] == "5710")
    truth_file = evid / "truth.txt"
    if truth_file.is_file():
        kinds = [dict(p.split("=") for p in row.split()[1:])["type"]
                 for row in truth_file.read_text().splitlines() if row.strip()]
    else:                                   # run 1 kept no truth file: every attempt was a failed login
        kinds = ["bad"] * sum(1 for row in (evid / "sshd.txt").read_text().splitlines() if row.strip().endswith("[preauth]"))
    bad = kinds.count("bad")
    assert alerts in (0, bad), f"{run}: {alerts} alerts for {bad} failed logins needs a per-attempt join"
    return [(k, ("alert" if alerts else "nothing") if k == "bad" else "success") for k in kinds]


# ---------- pictures ----------

def banner(theme, suffix):
    s = Svg(1200, 380, theme, "UPTime, University of Pretoria, Student Cluster Competition 2026",
            "Team wordmark beside rehearsal run 2 drawn from its evidence: ten SSH logins, each joined across the "
            "script's record, the network sensor and the host sensor.")
    s.rect(0, 0, 1200, 6, fill="ink")
    s.mark(52, 44, 1.25)
    s.text(52, 206, "UPTime", size=118, weight=800, spacing="-3")
    s.text(56, 252, "A cloud security range", size=27, weight=500)
    s.text(56, 286, "you can rebuild from Git", size=27, weight=500)
    s.text(56, 330, "University of Pretoria", size=15, mono=True, fill="grey")
    s.text(56, 352, "Student Cluster Competition 2026, CHPC South Africa", size=15, mono=True, fill="grey")

    truth, ssh, host = run_two()
    left, right, first, last = 716, 1150, 11.0, 57.0
    x = lambda v: left + (v - first) / (last - first) * (right - left)   # noqa: E731
    ya, yn, yh = 96, 178, 260
    for y, label in ((ya, "attempt"), (yn, "network"), (yh, "host")):
        s.line(left, y, right, y, stroke="rule", sw=1)
        s.text(left - 18, y + 4, label, size=13, mono=True, fill="grey", anchor="end")
    for (ts, kind), tn, (th, rule) in zip(truth, ssh, host):
        xa, xn, xh = round(x(ts), 1), round(x(tn), 1), round(x(th), 1)
        s.raw(f'<polyline points="{xa},{ya} {xn},{yn} {xh},{yh}" fill="none" stroke="{theme["grey"]}" stroke-width="1.2"/>')
        s.failed(xa, ya, 8) if kind == "bad" else s.legit(xa, ya, 8)
        s.tick(xn, yn, 13)
        s.alert(xh, yh, 10) if rule == "5710" else s.legit(xh, yh, 8)
    s.raw(f'<line x1="{left}" y1="{ya - 30}" x2="{left}" y2="{yh + 26}" stroke="{theme["ink"]}" stroke-width="1" opacity="0">'
          f'<animate attributeName="opacity" values="0;0.7;0.7;0" keyTimes="0;0.06;0.94;1" dur="9s" begin="0.6s" fill="freeze"/>'
          f'<animate attributeName="x1" from="{left}" to="{right}" dur="9s" begin="0.6s" fill="freeze"/>'
          f'<animate attributeName="x2" from="{left}" to="{right}" dur="9s" begin="0.6s" fill="freeze"/></line>')
    s.text(left, 322, "Rehearsal run 2: ten SSH logins, drawn from the", size=13, mono=True, fill="grey")
    s.text(left, 342, "files we kept. A triangle is an alert.", size=13, mono=True, fill="grey")
    s.save("banner", suffix)


def results(theme, suffix):
    rows = [("Run 1", "3 December", "user does not exist", "run-001-dryrun"),
            ("Run 2", "5 December", "user does not exist", "run-002-dryrun"),
            ("Run 3", "5 December", "real user, wrong key", "run-003-dryrun")]
    s = Svg(1200, 520, theme, "Detection against ground truth in three rehearsals",
            "Each column is one SSH login. Runs 1 and 2: every failed login raised a Wazuh attack alert. "
            "Run 3: none of the twelve failed logins did. No legitimate login raised an alert in any run.")
    x0, step = 356, 54
    for i, (name, date, what, run) in enumerate(rows):
        y = 78 + i * 138
        res = outcomes(run)
        bad = sum(1 for k, _ in res if k == "bad")
        hit = sum(1 for _, r in res if r == "alert")
        if i:
            s.line(56, y - 52, 1144, y - 52, stroke="rule", sw=1)
        s.text(56, y - 6, name, size=24, weight=700)
        s.text(56, y + 16, date, size=13, mono=True, fill="grey")
        s.text(56, y + 36, what, size=13, mono=True, fill="grey")
        s.text(56, y + 62, f"{hit} of {bad} failed logins alerted", size=15, weight=700)
        s.text(x0 - 30, y - 8, "attempt", size=12, mono=True, fill="grey", anchor="end")
        s.text(x0 - 30, y + 46, "host", size=12, mono=True, fill="grey", anchor="end")
        for n, (kind, result) in enumerate(res):
            x = x0 + n * step
            s.line(x, y - 2, x, y + 32, stroke="rule", sw=1)
            s.failed(x, y - 12) if kind == "bad" else s.legit(x, y - 12)
            {"alert": s.alert, "success": lambda a, b: s.legit(a, b, 6), "nothing": s.nothing}[result](x, y + 42)
    ly = 484
    s.line(56, ly - 30, 1144, ly - 30, stroke="ink", sw=1)
    s.failed(64, ly - 5, 7);  s.text(82, ly, "failed login", size=13, mono=True)
    s.legit(226, ly - 5, 7);  s.text(244, ly, "legitimate login", size=13, mono=True)
    s.alert(424, ly - 5, 9);  s.text(442, ly, "Wazuh attack alert", size=13, mono=True)
    s.legit(640, ly - 5, 5);  s.text(656, ly, "login recorded, no alert", size=13, mono=True)
    s.nothing(900, ly - 5, 8); s.text(918, ly, "logged, but no alert raised", size=13, mono=True)
    s.save("results", suffix)


def method(theme, suffix):
    s = Svg(1200, 430, theme, "How one login attempt becomes three records and one timeline",
            "A script on k8s-cp-01 makes an SSH login attempt against edge-01. The script, the network sensor and "
            "the host sensor each keep a record. The three are joined on one UTC timeline and compared with the "
            "script's record.")
    s.rect(40, 150, 220, 130, fill="panel", stroke="ink")
    s.text(58, 182, "The script", size=19, weight=700)
    s.lines(58, 208, ["runs on k8s-cp-01", "SSH logins to edge-01", "some valid, some not"], size=13, mono=True, fill="grey")
    rec = [("What was attempted", "truth.txt", ["written by the script itself:", "time, kind, expected outcome"], "failed"),
           ("What the network saw", "suricata.json", ["Suricata on edge-01: a connection", "happened, and when. Not the outcome."], "tick"),
           ("What the host saw", "sshd log, then wazuh.json", ["Wazuh reads the SSH daemon's log", "and decides whether to alert"], "alert")]
    for i, (head, fname, body, glyph) in enumerate(rec):
        y = 36 + i * 128
        s.rect(370, y, 410, 102, stroke="ink")
        getattr(s, glyph)(404, y + 34)
        s.text(432, y + 32, head, size=18, weight=700)
        s.text(432, y + 53, fname, size=13, mono=True)
        s.lines(432, y + 73, body, size=12.5, mono=True, fill="grey", lead=17)
        my = y + 51
        s.line(315, 215, 315, my) if my != 215 else None
        s.arrow(315, my, 368, my)
        s.line(782, my, 835, my)
        s.line(835, my, 835, 215) if my != 215 else None
    s.line(262, 215, 315, 215)
    s.arrow(835, 215, 888, 215)
    s.rect(890, 120, 270, 190, fill="ink")
    inv = dict(theme, ink=theme["paper"], grey=theme["rule"])
    t = Svg(0, 0, inv, "", plate=False); t.p = []
    t.text(910, 156, "One UTC timeline", size=19, weight=700)
    t.lines(910, 184, ["Each attempt is matched", "across the three records", "and classified:"], size=13, mono=True)
    t.lines(910, 256, ["detected", "missed", "false alarm"], size=14, weight=700, lead=19)
    s.p += t.p
    s.save("method", suffix)


def architecture(theme, suffix):
    s = Svg(1200, 640, theme, "Range architecture and trust boundary",
            "Team laptops reach the range only through a WireGuard VPN on edge-01, the single public address. "
            "edge-01 carries the firewall, DNS, the Wazuh manager and Suricata. Behind it a private network holds "
            "the load balancer, the Kubernetes control plane and two workers. Wazuh agents on those four nodes "
            "report to the manager on edge-01.")
    # outside
    s.rect(30, 232, 184, 138, fill="panel", stroke="ink")
    s.text(46, 264, "Team laptops", size=19, weight=700)
    s.lines(46, 290, ["Terraform, Ansible", "kubeseal, Git", "no kubectl here"], size=13, mono=True, fill="grey")
    s.text(286, 280, "WireGuard VPN", size=14, weight=700, anchor="middle")
    s.text(286, 322, "UDP 51820", size=13, mono=True, anchor="middle")
    s.text(286, 341, "the only open port", size=12, mono=True, fill="grey", anchor="middle")
    s.text(122, 474, "Internet", size=14, weight=700, anchor="middle")
    s.arrow(170, 470, 338, 470, stroke="grey", dash="5 5")
    s.line(348, 456, 348, 484, stroke="ink", sw=3)
    s.text(254, 500, "everything else is dropped", size=12, mono=True, fill="grey", anchor="middle")

    # the project
    s.rect(360, 40, 800, 560, stroke="ink", dash="7 6")
    s.text(380, 70, "Sebowa OpenStack project", size=15, weight=700)
    s.text(1140, 70, "28 of 50 vCPU, 56 of 100 GB RAM in use", size=13, mono=True, fill="grey", anchor="end")

    # management network
    s.rect(400, 100, 270, 470, fill="panel")
    s.text(418, 128, "Management network", size=13, mono=True, fill="grey")
    s.rect(418, 146, 234, 400, fill="paper", stroke="ink", sw=2)
    s.text(436, 182, "edge-01", size=22, weight=700)
    s.cores(436, 198, 6)
    s.text(436, 232, "6 vCPU, 12 GB", size=12, mono=True, fill="grey")
    s.text(436, 268, "Gateway", size=13, weight=700)
    s.lines(436, 289, ["WireGuard", "nftables firewall", "Pi-hole DNS"], size=13, mono=True)
    s.line(436, 356, 634, 356, stroke="rule", sw=1)
    s.text(436, 384, "Sensors", size=13, weight=700)
    s.lines(436, 405, ["Wazuh manager", "Suricata, detection only"], size=13, mono=True)
    s.line(436, 448, 634, 448, stroke="rule", sw=1)
    s.lines(436, 474, ["Every administrative", "connection crosses this", "node, so it is watched", "here."], size=12, mono=True, fill="grey", lead=17)

    s.arrow(216, 300, 416, 300, sw=2)

    # kubernetes network
    s.rect(740, 100, 390, 470, fill="panel")
    s.text(758, 128, "Kubernetes network, private", size=13, mono=True, fill="grey")
    nodes = [("api-lb-01", 2, "2 vCPU, 4 GB", "HAProxy for the Kubernetes API", 146),
             ("k8s-cp-01", 4, "4 vCPU, 8 GB", "control plane; kubectl runs only here", 250),
             ("k8s-worker-01", 8, "8 vCPU, 16 GB", "workloads", 354),
             ("k8s-worker-02", 8, "8 vCPU, 16 GB", "workloads", 458)]
    for name, n, size, role, y in nodes:
        s.rect(758, y, 354, 88, fill="paper", stroke="ink")
        s.text(774, y + 30, name, size=18, weight=700)
        s.cores(1096 - (n * 12 - 3), y + 17, n)
        s.text(774, y + 52, size, size=12, mono=True, fill="grey")
        s.text(774, y + 71, role, size=12.5, mono=True)

    # links between the networks
    s.arrow(654, 190, 756, 190, sw=2)
    s.text(705, 178, "router", size=12, mono=True, fill="grey", anchor="middle")
    s.arrow(738, 420, 654, 420, dash="2 5", sw=2)
    s.text(697, 400, "Wazuh", size=12, mono=True, fill="grey", anchor="middle")
    s.text(697, 442, "agents", size=12, mono=True, fill="grey", anchor="middle")
    s.text(380, 588, "One square is one vCPU. The dotted arrow is host telemetry from the four private nodes to the manager.",
           size=12, mono=True, fill="grey")
    s.save("architecture", suffix)


def components(theme, suffix):
    """What runs where: every host service and every cluster workload, as deployed."""
    s = Svg(1200, 990, theme, "What runs where: the range as deployed",
            "Team laptops reach edge-01 over WireGuard. edge-01 runs the firewall, DNS, Suricata and the Wazuh "
            "manager; api-lb-01 runs HAProxy in front of the Kubernetes API. The cluster runs Argo CD, Sealed "
            "Secrets, Cinder CSI, Cilium, cert-manager, Traefik, Prometheus, Grafana, two acceptance tests and the "
            "Student Project Platform. Argo CD pulls from GitHub; Cinder CSI asks OpenStack for volumes. The agent "
            "layer is staged in Git but not deployed.")
    def box(x, y, w, h, dashed=False, fill="paper"):
        s.rect(x, y, w, h, fill=fill, stroke="ink", sw=1.5, dash="6 5" if dashed else None)

    # outside the range
    box(560, 24, 296, 100, fill="panel")
    s.text(578, 54, "GitHub", size=18, weight=700)
    s.lines(578, 76, ["repository, branch dev", "Actions: tests, image builds", "GHCR: platform images"], size=12, mono=True, fill="grey", lead=16)
    box(880, 24, 280, 100, fill="panel")
    s.text(898, 54, "Sebowa OpenStack API", size=18, weight=700)
    s.lines(898, 76, ["instances and networks", "Cinder block volumes"], size=12, mono=True, fill="grey", lead=16)
    box(24, 260, 200, 170, fill="panel")
    s.text(40, 292, "Team laptop", size=18, weight=700)
    s.lines(40, 318, ["Terraform 1.16.4", "Ansible 2.21.4", "kubeseal", "browser"], size=12, mono=True, lead=18)
    s.text(40, 410, "no kubectl here", size=12, mono=True, fill="grey")

    # hosts outside the cluster
    box(264, 160, 240, 76)
    s.text(280, 190, "api-lb-01", size=18, weight=700)
    s.cores(476 - 21, 176, 2)
    s.text(280, 214, "HAProxy, Kubernetes API :6443", size=12, mono=True)
    box(264, 260, 240, 396)
    s.text(280, 290, "edge-01", size=18, weight=700)
    s.cores(488 - 69, 278, 6)
    s.text(280, 308, "the only public address", size=12, mono=True, fill="grey")
    rows = [("WireGuard", "UDP 51820"), ("nftables", "host firewall"), ("Pi-hole", "DNS, in Podman"),
            ("Suricata 7.0.17", "network IDS, alert only"), ("Wazuh manager", "4.14.10")]
    for i, (name, note) in enumerate(rows):
        y = 320 + i * 52
        s.rect(280, y, 208, 44, stroke="ink", sw=1)
        s.text(292, y + 19, name, size=14, weight=700)
        s.text(292, y + 36, note, size=12, mono=True, fill="grey")
    s.lines(280, 600, ["Wazuh reads the sshd log here,", "Suricata's eve.json, and the", "agents on the private nodes"], size=12, mono=True, fill="grey", lead=16)

    # the cluster
    s.rect(544, 148, 632, 784, stroke="ink", sw=1.5, dash="7 6")
    s.text(560, 176, "Kubernetes 1.36.4, kubeadm", size=15, weight=700)
    c1, c2, w = 560, 872, 288
    def ns(x, y, w, h, label, bold, mono, dashed=False):
        box(x, y, w, h, dashed)
        s.text(x + 16, y + 22, label, size=12, mono=True, fill="grey")
        s.lines(x + 16, y + 46, bold, size=15, weight=700, lead=21)
        s.lines(x + 16, y + 46 + 21 * len(bold) - 2, mono, size=12, mono=True, lead=17)
    ns(c1, 192, w, 120, "argocd", ["Argo CD 3.5.7"], ["root application watches", "gitops/applications on dev", "and applies 9 applications"])
    ns(c2, 192, w, 120, "kube-system", ["Sealed Secrets 0.39.1", "Cinder CSI", "Cilium 1.20.1"], ["pod network, storage, secrets"])
    ns(c1, 328, w, 96, "cert-manager", ["cert-manager 1.20.2"], ["team certificate authority", "issues every TLS certificate"])
    ns(c2, 328, w, 96, "monitoring", ["Prometheus 3.15.0", "Grafana 12.3.1"], ["scrapes every node and workload"])
    ns(c1, 440, w, 96, "traefik", ["Traefik 3.7.9"], ["HTTPS on NodePort 30443", "of every node, over the VPN"])
    ns(c2, 440, w, 96, "ingress-smoke, storage-test", ["Acceptance checks"], ["ingress and storage tests", "kept from week 2"])

    # student platform
    box(560, 552, 600, 124)
    s.text(606, 574, "student-platform", size=12, mono=True, fill="grey")
    s.text(1144, 574, "images from GHCR, pinned by digest", size=12, mono=True, fill="grey", anchor="end")
    parts = [(576, 130, "web", "Astro, nginx"), (734, 130, "api", "FastAPI"),
             (892, 130, "PostgreSQL", "17.5"), (1050, 96, "volume", "Cinder")]
    for i, (x, bw, name, note) in enumerate(parts):
        s.rect(x, 594, bw, 62, stroke="ink", sw=1.5, fill="panel" if name == "volume" else "paper")
        s.text(x + 12, 620, name, size=15, weight=700)
        s.text(x + 12, 640, note, size=12, mono=True, fill="grey")
        if i < len(parts) - 1:
            s.arrow(x + bw + 2, 625, parts[i + 1][0] - 2, 625)
    s.route([(592, 536), (592, 592)])

    # staged agent layer
    ns(560, 692, 600, 88, "agent-control-plane", ["Agent Control Plane and Hermes"],
       ["written and staged in Git, not deployed: approved", "images and model endpoint were not issued"], dashed=True)

    # nodes
    nodes = [(560, "k8s-cp-01", 4, "4 vCPU, 8 GB", "control plane, kubectl"),
             (766, "k8s-worker-01", 8, "8 vCPU, 16 GB", "workloads"),
             (972, "k8s-worker-02", 8, "8 vCPU, 16 GB", "workloads")]
    for x, name, n, size, role in nodes:
        box(x, 800, 188, 90, fill="panel")
        s.text(x + 14, 828, name, size=16, weight=700)
        s.cores(x + 14, 840, n)
        s.text(x + 14, 868, size, size=12, mono=True, fill="grey")
        s.text(x + 14, 884, role, size=12, mono=True)
    s.text(560, 918, "On every node: containerd 2.4.2, Cilium, a Wazuh agent and a Prometheus node exporter.", size=12, mono=True, fill="grey")

    # flows
    s.arrow(226, 342, 278, 342, sw=2)
    s.text(252, 332, "VPN", size=12, mono=True, anchor="middle")
    s.route([(504, 198), (526, 198), (526, 832), (558, 832)])
    s.route([(560, 874), (514, 874), (514, 550), (490, 550)], dash="2 5", sw=2)
    s.route([(810, 124), (810, 190)])
    s.text(800, 142, "Argo CD pulls", size=12, mono=True, fill="grey", anchor="end")
    s.route([(1030, 192), (1030, 126)])
    s.text(1040, 142, "volumes", size=12, mono=True, fill="grey")

    # key
    ky = 966
    s.arrow(24, ky - 4, 70, ky - 4); s.text(82, ky, "request or data", size=12, mono=True)
    s.route([(232, ky - 4), (278, ky - 4)], dash="2 5", sw=2); s.text(290, ky, "Wazuh agent telemetry", size=12, mono=True)
    s.rect(486, ky - 14, 26, 18, stroke="ink", dash="6 5"); s.text(524, ky, "staged, not deployed", size=12, mono=True)
    s.rect(708, ky - 14, 26, 18, fill="panel", stroke="ink"); s.text(746, ky, "machine or external service", size=12, mono=True)
    s.save("components", suffix)


def deployment(theme, suffix):
    """The order in which the range was first built: tool by week, numbered."""
    cols = ["Week 1", "Week 2", "Week 3", "Week 4", "Weeks 5 to 7"]
    lanes = [("Terraform", "the cloud"), ("Ansible", "the hosts"), ("Argo CD", "the cluster"), ("GitHub Actions", "images and checks")]
    # (lane, column, number, title, description lines, dashed)
    steps = [
        (0, 0, 1, "terraform apply", ["2 networks, router,", "2 security groups,", "5 instances, 1 public IP", "27 resources"], False),
        (1, 0, 2, "bootstrap.yml", ["all 5 hosts: base", "config, team SSH keys"], False),
        (1, 0, 3, "edge.yml", ["edge-01: WireGuard,", "Pi-hole, nftables"], False),
        (1, 0, 4, "api-lb.yml", ["api-lb-01: HAProxy"], False),
        (1, 1, 5, "kubernetes-prereqs.yml", ["containerd, kubelet", "pinned, swap off"], False),
        (1, 1, 6, "kubernetes.yml", ["kubeadm init on cp,", "join 2 workers"], False),
        (1, 1, 7, "cilium.yml", ["pod network"], False),
        (1, 1, 8, "argocd.yml", ["Argo CD, Sealed Secrets,", "root application;", "sealing cert to laptop"], False),
        (2, 1, 9, "week 2 applications", ["cinder-csi, cert-manager,", "traefik, ingress-smoke,", "storage-test"], False),
        (1, 2, 10, "edge.yml, sensors", ["Wazuh manager,", "Suricata on edge-01"], False),
        (1, 2, 11, "wazuh-agents.yml", ["agents on the 4", "private nodes"], False),
        (3, 2, 12, "platform.yml", ["test, build, push the", "platform images to GHCR"], False),
        (2, 2, 13, "week 3 applications", ["prometheus, grafana,", "student-platform", "(images by digest)"], False),
        (2, 3, 14, "agent-control-plane", ["written and sealed,", "kept in gitops/staged,", "not applied"], True),
        (3, 4, 15, "gitops-check.yml", ["every pull request: no", "plaintext secrets, images", "pinned, no placeholders"], False),
        (3, 4, 16, "pages.yml", ["builds the project site", "from the repository"], False),
    ]
    left, top, colw, gap = 184, 64, 198, 8
    bw = colw - 10
    height = lambda st: 34 + 16 * len(st[4])        # noqa: E731
    lane_h = []
    for li in range(len(lanes)):
        tallest = max((sum(height(st) + gap for st in steps if st[0] == li and st[1] == ci) - gap
                       for ci in range(len(cols))), default=0)
        lane_h.append(tallest + 28)
    total = top + sum(lane_h) + 70
    s = Svg(1200, total, theme, "How the range was first built, in order",
            "Sixteen numbered steps by tool and week: Terraform creates the cloud in week 1; Ansible configures the "
            "hosts in weeks 1 to 3; Argo CD applies the cluster workloads in weeks 2 and 3; the agent layer is staged "
            "in week 4 and not applied; GitHub Actions builds the platform images and, from week 7, checks every "
            "pull request and builds the project site.")
    for ci, name in enumerate(cols):
        x = left + ci * colw
        s.text(x + 2, 40, name, size=15, weight=700)
    s.line(24, 52, 1176, 52, stroke="ink", sw=2)
    y = top
    for li, (name, what) in enumerate(lanes):
        h = lane_h[li]
        if li:
            s.line(24, y - 8, 1176, y - 8, stroke="rule", sw=1)
        s.text(24, y + 22, name, size=16, weight=700)
        s.text(24, y + 40, what, size=12, mono=True, fill="grey")
        for ci in range(len(cols)):
            yy = y + 6
            for st in [st for st in steps if st[0] == li and st[1] == ci]:
                _, _, n, title, desc, dashed = st
                x, bh = left + ci * colw, height(st)
                s.rect(x, yy, bw, bh, fill="paper", stroke="ink", sw=1.5, dash="6 5" if dashed else None)
                s.text(x + 10, yy + 21, str(n), size=12, mono=True, fill="grey")
                s.text(x + 30, yy + 21, title, size=12, mono=True, weight=700)
                s.lines(x + 10, yy + 42, desc, size=12, mono=True, fill="grey", lead=16)
                yy += bh + gap
        y += h
    s.line(24, y - 8, 1176, y - 8, stroke="ink", sw=1)
    s.text(24, y + 18, "Numbers give the order the range was first built in. A rebuild follows the same order (see the rebuild runbook).",
           size=12, mono=True, fill="grey")
    s.rect(24, y + 34, 26, 18, stroke="ink", dash="6 5"); s.text(62, y + 48, "staged, not deployed", size=12, mono=True)
    s.save("deployment", suffix)


def delivery(theme, suffix):
    s = Svg(1200, 300, theme, "How a change reaches the cluster, and how a credential stays secret",
            "A change is written on a laptop, with credentials sealed against the cluster's public certificate. "
            "It is reviewed in a pull request and checked by CI, merged to Git, pulled by Argo CD and applied. "
            "Only the controller inside the cluster can decrypt a sealed secret.")
    steps = [("Laptop", ["Write the manifest.", "Seal any credential", "with the cluster's", "public certificate."]),
             ("Pull request", ["A teammate reviews.", "CI rejects plaintext", "secrets and images", "not pinned by digest."]),
             ("Git", ["The only description", "of what should run.", "Encrypted secrets", "only."]),
             ("Argo CD", ["Pulls from Git and", "applies it. Changes", "made by hand are", "reverted."]),
             ("Cluster", ["The controller", "decrypts with a", "private key that", "never leaves."])]
    w, gap, x0, y0, h = 196, 37, 36, 56, 196
    for i, (head, body) in enumerate(steps):
        x = x0 + i * (w + gap)
        last = i == len(steps) - 1
        s.rect(x, y0, w, h, fill="ink" if last else "paper", stroke="ink")
        col = dict(theme, ink=theme["paper"], grey=theme["rule"]) if last else theme
        t = Svg(0, 0, col, "", plate=False); t.p = []
        t.text(x + 18, y0 + 26, f"{i + 1}", size=13, mono=True, fill="grey")
        t.text(x + 18, y0 + 62, head, size=21, weight=700)
        t.lines(x + 18, y0 + 94, body, size=13, mono=True, lead=20)
        s.p += t.p
        if not last:
            s.arrow(x + w + 4, y0 + h / 2, x + w + gap - 3, y0 + h / 2, sw=2)
    s.text(36, 34, "A change travels left to right. Nothing is applied to the cluster by hand.", size=13, mono=True, fill="grey")
    s.text(36, 282, "Terraform owns the cloud and Ansible owns the hosts in the same way: change the repository, then apply.",
           size=13, mono=True, fill="grey")
    s.save("delivery", suffix)


def weeks(theme, suffix):
    data = [("1", "Cloud", "foundation", "done"), ("2", "Kubernetes", "and GitOps", "done"),
            ("3", "Sensors and", "platform", "done"), ("4", "Agent", "layer", "staged"),
            ("5", "Detection", "rehearsals", "part"), ("6", "Paper and", "rebuild", "part"),
            ("7", "Handover", "", "done")]
    s = Svg(1200, 236, theme, "Seven weeks and their state",
            "Weeks 1, 2, 3 and 7 complete. Week 4 staged but not deployed. Weeks 5 and 6 partly complete.")
    w = 1128 / 7
    s.line(36, 30, 1164, 30, stroke="ink", sw=2)
    for i, (n, a, b, state) in enumerate(data):
        x = 36 + i * w
        if i:
            s.line(x, 30, x, 168, stroke="rule", sw=1)
        s.text(x + 14, 84, n, size=44, weight=800)
        bx, by = x + w - 40, 54
        s.rect(bx, by, 22, 22, fill="ink" if state == "done" else "paper", stroke="ink", sw=2)
        if state == "part":
            s.rect(bx, by + 11, 22, 11, fill="ink")
        s.text(x + 14, 122, a, size=15, weight=700)
        s.text(x + 14, 142, b, size=15, weight=700)
    y = 208
    s.line(36, 180, 1164, 180, stroke="rule", sw=1)
    s.rect(38, y - 13, 14, 14, fill="ink", stroke="ink", sw=2); s.text(62, y, "complete", size=13, mono=True)
    s.rect(180, y - 13, 14, 14, fill="paper", stroke="ink", sw=2); s.rect(180, y - 6, 14, 7, fill="ink")
    s.text(204, y, "partly complete", size=13, mono=True)
    s.rect(376, y - 13, 14, 14, fill="paper", stroke="ink", sw=2); s.text(400, y, "written and staged, not deployed", size=13, mono=True)
    s.save("weeks", suffix)


ICONS = {
    # 24 x 24, built from the same few shapes as the logo
    "pitch": '<rect x="2" y="4" width="7" height="7" fill="K"/><rect x="11" y="2" width="2" height="20" fill="K"/><path d="M18 13 23 21H13Z" fill="K"/>',
    "found": '<path d="M12 3 22 20H2Z" fill="K"/>',
    "method": '<path d="M2 5H22M2 12H22M2 19H22" stroke="K" stroke-width="1.6" fill="none"/><path d="M6 5 11 12 17 19" stroke="K" stroke-width="2" fill="none"/>',
    "built": '<rect x="3" y="3" width="18" height="5" fill="K"/><rect x="3" y="10" width="18" height="5" fill="K"/><rect x="3" y="17" width="18" height="5" fill="K"/>',
    "delivery": '<rect x="2" y="8" width="8" height="8" fill="K"/><path d="M10 12H19" stroke="K" stroke-width="2"/><path d="M22 12 17 8V16Z" fill="K"/>',
    "repro": '<rect x="3" y="3" width="12" height="12" fill="none" stroke="K" stroke-width="2"/><rect x="9" y="9" width="12" height="12" fill="K"/>',
    "lessons": '<path d="M12 3 22 20H2Z" fill="none" stroke="K" stroke-width="2"/><rect x="11" y="9" width="2" height="6" fill="K"/><rect x="11" y="16.5" width="2" height="2" fill="K"/>',
    "open": '<rect x="3" y="3" width="18" height="18" fill="none" stroke="K" stroke-width="2"/><rect x="3" y="12" width="18" height="9" fill="K"/>',
    "judge": '<rect x="2" y="4" width="20" height="3" fill="K"/><rect x="2" y="10.5" width="14" height="3" fill="K"/><rect x="2" y="17" width="9" height="3" fill="K"/>',
    "weeks": '<rect x="2" y="9" width="2" height="6" fill="K"/><rect x="5.3" y="9" width="2" height="6" fill="K"/><rect x="8.6" y="9" width="2" height="6" fill="K"/><rect x="11.9" y="9" width="2" height="6" fill="K"/><rect x="15.2" y="9" width="2" height="6" fill="K"/><rect x="18.5" y="9" width="2" height="6" fill="K"/><path d="M2 19H22" stroke="K" stroke-width="1.6"/>',
    "map": '<rect x="3" y="3" width="8" height="8" fill="K"/><rect x="13" y="3" width="8" height="8" fill="none" stroke="K" stroke-width="2"/><rect x="3" y="13" width="8" height="8" fill="none" stroke="K" stroke-width="2"/><rect x="13" y="13" width="8" height="8" fill="K"/>',
    "deploy": '<rect x="2" y="16" width="20" height="5" fill="K"/><rect x="5" y="9" width="14" height="5" fill="K"/><rect x="8" y="2" width="8" height="5" fill="K"/>',
    "ops": '<rect x="2" y="3" width="20" height="18" fill="none" stroke="K" stroke-width="2"/><path d="M5 9 8 12 5 15" stroke="K" stroke-width="2" fill="none"/><rect x="10" y="14" width="8" height="2" fill="K"/>',
    "team": '<circle cx="7" cy="7" r="4" fill="K"/><circle cx="17" cy="7" r="4" fill="K"/><circle cx="7" cy="17" r="4" fill="K"/><circle cx="17" cy="17" r="4" fill="K"/>',
}


def icons(theme, suffix):
    for name, body in ICONS.items():
        (OUT / f"icon-{name}{suffix}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">'
            f'{body.replace("K", theme["ink"])}</svg>\n')


def rule(theme, suffix):
    """Closing strip: the mark vocabulary as a quiet row."""
    s = Svg(1200, 44, theme, "", plate=False)
    s.line(0, 22, 548, 22, stroke="rule", sw=1)
    s.line(652, 22, 1200, 22, stroke="rule", sw=1)
    s.failed(576, 22, 6)
    s.tick(600, 22, 9)
    s.alert(624, 22, 8)
    s.save("rule", suffix)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for suffix, theme in THEMES.items():
        for draw in (banner, results, method, architecture, components, deployment, delivery, weeks, icons, rule):
            draw(theme, suffix)
    print(f"wrote {len(list(OUT.glob('*.svg')))} files to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
