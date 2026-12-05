#!/usr/bin/env python3
"""Assemble the documentation site's source tree from files that already live in the repository.

    python3 website/build.py && mkdocs build --strict        (from the repository root)

Nothing is written twice by hand: evidence, handover documents and run results are COPIED from
their real locations into website/_build/ (ignored by Git), which mkdocs.yml uses as docs_dir.

While copying, relative Markdown links are rewritten:
  * to another copied page          -> the page inside the site;
  * to an image or PDF in the repo  -> a copy under _repo/;
  * to anything else in the repo    -> the file or folder on GitHub (branch SITE_REF, default dev).
GitHub alert blocks (> [!NOTE]) become admonitions. The Run 2 timeline and the home page
plate are drawn as inline SVG from the retained evidence, so they are generated, not pasted.
"""
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "website" / "src"
OUT = ROOT / "website" / "_build"
REPO_URL = "https://github.com/chpc-tech-eval/purple-teama-scc26"
REF = os.environ.get("SITE_REF", "dev")

# repository path -> path inside the site
PAGES = {
    "docs/HANDOVER.md": "handover/index.md",
    "docs/RELEASE-NOTES.md": "handover/release-notes.md",
    "docs/KNOWN-LIMITATIONS.md": "handover/known-limitations.md",
    "docs/WORKSTATION-SETUP.md": "handover/workstation-setup.md",
    "docs/UPSTREAM-PROPOSALS.md": "handover/upstream-proposals.md",
    "evidence/week1/architecture.md": "architecture/index.md",
    "infrastructure/terraform/environment/README.md": "architecture/terraform.md",
    "gitops/applications/README.md": "architecture/gitops.md",
    "platform/DEPLOY.md": "architecture/platform.md",
    "gitops/resources/agent-control-plane/README.md": "architecture/agent-control-plane.md",
    "gitops/staged/README.md": "architecture/staged.md",
    "docs/SECRETS-AND-LOCAL-FILES.md": "architecture/secrets.md",
    "docs/COMMAND-LOCATIONS.md": "architecture/command-locations.md",
    "evidence/week1/README.md": "evidence/week1.md",
    "evidence/week1/troubleshooting.md": "evidence/week1-troubleshooting.md",
    "evidence/week2/README.md": "evidence/week2.md",
    "evidence/week3/README.md": "evidence/week3.md",
    "evidence/week3/part-c.md": "evidence/week3-platform.md",
    "evidence/week4/README.md": "evidence/week4.md",
    "evidence/week6/README.md": "evidence/week6.md",
    "evidence/week6/status.md": "evidence/week6-status.md",
    "evidence/week6/rebuild-runbook.md": "evidence/week6-rebuild-runbook.md",
    "evidence/week7/README.md": "evidence/week7.md",
    "docs/EXPERIMENT-PROVENANCE.md": "process/provenance.md",
    "CONTRIBUTING.md": "process/contributing.md",
    "docs/REPOSITORY-MODEL.md": "process/repository-model.md",
    "docs/UPSTREAM-REFERENCE-MAP.md": "process/upstream-reference-map.md",
    "project/README.md": "programme/project.md",
    **{f"week{n}/README.md": f"programme/week{n}.md" for n in range(1, 8)},
}
ASSET_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf"}
LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]+)((?:\s+\"[^\"]*\")?)\)")
ALERT = re.compile(r"^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*$", re.I)
ALERT_KIND = {"note": "note", "tip": "tip", "important": "info", "warning": "warning", "caution": "danger"}


def rel_link(from_site_path: str, to_site_path: str) -> str:
    return os.path.relpath(OUT / to_site_path, (OUT / from_site_path).parent).replace(os.sep, "/")


def rewrite_target(source: Path, dest: str, target: str) -> str:
    if re.match(r"^(https?:|mailto:|#|tel:)", target):
        return target
    path, _, anchor = target.partition("#")
    if not path:
        return target
    resolved = (source.parent / path).resolve()
    try:
        repo_rel = resolved.relative_to(ROOT).as_posix()
    except ValueError:
        return target
    anchor = f"#{anchor}" if anchor else ""
    if repo_rel in PAGES:
        return rel_link(dest, PAGES[repo_rel]) + anchor
    if resolved.is_dir() and f"{repo_rel}/README.md" in PAGES:
        return rel_link(dest, PAGES[f"{repo_rel}/README.md"]) + anchor
    if resolved.is_file() and resolved.suffix.lower() in ASSET_SUFFIXES:
        copy = OUT / "_repo" / repo_rel
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(resolved, copy)
        return rel_link(dest, f"_repo/{repo_rel}")
    kind = "tree" if resolved.is_dir() else "blob"
    return f"{REPO_URL}/{kind}/{REF}/{repo_rel}{anchor}"


def convert(text: str, source: Path, dest: str) -> str:
    out, fenced, alert = [], False, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced or line.lstrip().startswith("```"):
            out.append(line)
            alert = False
            continue
        match = ALERT.match(line)
        if match:
            out.append(f"!!! {ALERT_KIND[match.group(1).lower()]}")
            out.append("")
            alert = True
            continue
        if alert:
            if line.startswith(">"):
                line = "    " + line[1:].lstrip()
            else:
                alert = False
        line = LINK.sub(lambda m: f"{m.group(1)}[{m.group(2)}]({rewrite_target(source, dest, m.group(3))}{m.group(4)})", line)
        out.append(line)
    return "\n".join(out) + "\n"


def source_note(repo_rel: str) -> str:
    return (f'\n\n---\n<small>Source: <a href="{REPO_URL}/blob/{REF}/{repo_rel}">'
            f"<code>{repo_rel}</code></a> in the repository.</small>\n")


def run_page(run_id: str, title: str) -> None:
    folder = ROOT / "project" / "runs" / run_id
    results = folder / "evidence" / "results.txt"
    if not results.is_file():
        return
    files = sorted(p for p in (folder / "evidence").iterdir() if p.is_file())
    lines = [f"# {title}", "",
             f"Retained result summary for `{run_id}`, exactly as written by the team after the run.", "",
             "```text", results.read_text().rstrip(), "```", "", "## Evidence files", "",
             "| File | Size |", "| --- | --- |"]
    for item in files:
        lines.append(f"| [`{item.name}`]({REPO_URL}/blob/{REF}/{item.relative_to(ROOT).as_posix()}) | {item.stat().st_size:,} bytes |")
    lines += ["", f"Manifest: [`manifest.yaml`]({REPO_URL}/blob/{REF}/project/runs/{run_id}/manifest.yaml)", ""]
    target = OUT / "results" / f"{run_id}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines))


def timeline_svg() -> str:
    """Inline SVG of Run 2: ground truth, Suricata ssh events and Wazuh alerts on one UTC axis."""
    evid = ROOT / "project/runs/run-002-dryrun/evidence"
    if not (evid / "truth.txt").is_file():
        return "<p><em>Run 2 evidence is not present in this checkout.</em></p>"
    t0 = datetime(2026, 12, 5, 10, 23, 0, tzinfo=timezone.utc)

    def secs(stamp: str) -> float:
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
            try:
                return (datetime.strptime(stamp.replace("Z", "+0000"), fmt) - t0).total_seconds()
            except ValueError:
                continue
        raise ValueError(stamp)

    def jsonl(name: str):
        return [json.loads(row) for row in (evid / name).read_text().splitlines() if row.strip()]

    truth = []
    for row in (evid / "truth.txt").read_text().splitlines():
        parts = row.split()
        if parts:
            truth.append((secs(parts[0]), dict(p.split("=") for p in parts[1:])["type"]))
    ssh = sorted(secs(e["timestamp"]) for e in jsonl("suricata.json") if e["event_type"] == "ssh")
    wazuh = sorted((secs(e["timestamp"]), e["rule"]["id"]) for e in jsonl("wazuh.json")
                   if e["rule"]["id"] in ("5710", "5715"))

    left, scale = 150, 13.0
    x = lambda s: left + (s - 10) * scale          # noqa: E731
    rows = {"truth": 50, "suricata": 105, "wazuh": 160}
    width, height = int(x(57)) + 20, 235
    p = [f'<svg class="tx-timeline" viewBox="0 0 {width} {height}" role="img" '
         'aria-label="Run 2 timeline: ground truth, Suricata ssh events and Wazuh alerts on one UTC axis">']
    for key, label in (("truth", "Ground truth"), ("suricata", "Suricata ssh event"), ("wazuh", "Wazuh alert")):
        y = rows[key]
        p.append(f'<line x1="{left}" y1="{y}" x2="{x(56):.1f}" y2="{y}" class="tl-rail"/>')
        p.append(f'<text x="0" y="{y + 4}" class="tl-label">{label}</text>')
    p.append(f'<line x1="{left}" y1="195" x2="{x(56):.1f}" y2="195" class="tl-axis"/>')
    for tick in range(10, 57, 10):
        p.append(f'<line x1="{x(tick):.1f}" y1="195" x2="{x(tick):.1f}" y2="201" class="tl-axis"/>')
        p.append(f'<text x="{x(tick):.1f}" y="215" text-anchor="middle" class="tl-tick">{tick}</text>')
    p.append(f'<text x="{x(33):.1f}" y="232" text-anchor="middle" class="tl-tick">seconds after 10:23:00 UTC, 5 December 2026</text>')
    for sec, kind in truth:
        cx, y = x(sec), rows["truth"]
        if kind == "bad":
            p.append(f'<path d="M{cx - 6:.1f} {y - 6} L{cx + 6:.1f} {y + 6} M{cx - 6:.1f} {y + 6} L{cx + 6:.1f} {y - 6}" class="tl-bad"><title>failed attempt at {sec:.0f} s</title></path>')
        else:
            p.append(f'<circle cx="{cx:.1f}" cy="{y}" r="6" class="tl-good"><title>legitimate login at {sec:.0f} s</title></circle>')
    for sec in ssh:
        p.append(f'<line x1="{x(sec):.1f}" y1="{rows["suricata"] - 9}" x2="{x(sec):.1f}" y2="{rows["suricata"] + 9}" class="tl-net"><title>Suricata ssh event at {sec:.2f} s</title></line>')
    for sec, rule in wazuh:
        cx, y = x(sec), rows["wazuh"]
        if rule == "5710":
            p.append(f'<path d="M{cx:.1f} {y - 8} L{cx - 7:.1f} {y + 6} L{cx + 7:.1f} {y + 6} Z" class="tl-alert"><title>Wazuh rule 5710 (attack alert) at {sec:.2f} s</title></path>')
        else:
            p.append(f'<circle cx="{cx:.1f}" cy="{y}" r="6" class="tl-good"><title>Wazuh rule 5715 (authentication success) at {sec:.2f} s</title></circle>')
    p.append("</svg>")
    return "\n".join(p)


def score_svg() -> str:
    """The home page plate: Run 2 as a three-line score.

    Top line: what the script did (filled square = failed login, open circle = legitimate login).
    Middle: the connection as Suricata recorded it. Bottom: the Wazuh event (filled triangle =
    attack alert, open circle = authentication success). One slanted stroke joins the three
    records of each login, so its lean is the delay between them. A reading line crosses the
    plate once and each mark is inked as the line reaches its timestamp.
    """
    evid = ROOT / "project/runs/run-002-dryrun/evidence"
    if not (evid / "truth.txt").is_file():
        return ""
    t0 = datetime(2026, 12, 5, 10, 23, 0, tzinfo=timezone.utc)

    def secs(stamp: str) -> float:
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
            try:
                return (datetime.strptime(stamp.replace("Z", "+0000"), fmt) - t0).total_seconds()
            except ValueError:
                continue
        raise ValueError(stamp)

    def jsonl(name: str):
        return [json.loads(row) for row in (evid / name).read_text().splitlines() if row.strip()]

    truth = []
    for row in (evid / "truth.txt").read_text().splitlines():
        parts = row.split()
        if parts:
            truth.append((secs(parts[0]), dict(p.split("=") for p in parts[1:])["type"]))
    ssh = sorted(secs(e["timestamp"]) for e in jsonl("suricata.json") if e["event_type"] == "ssh")
    host = sorted((secs(e["timestamp"]), e["rule"]["id"]) for e in jsonl("wazuh.json")
                  if e["rule"]["id"] in ("5710", "5715"))
    if not (len(truth) == len(ssh) == len(host)):
        return ""

    first, lastsec, sweep = 11.0, 57.0, 10.0                 # seconds shown; sweep duration
    width, height, left, right = 1200, 330, 96, 1176
    x = lambda s: left + (s - first) / (lastsec - first) * (right - left)   # noqa: E731
    delay = lambda s: f"{(s - first) / (lastsec - first) * sweep:.2f}s"      # noqa: E731
    ya, yn, yh = 70, 165, 260
    p = [f'<svg class="score" viewBox="0 0 {width} {height}" role="img" aria-labelledby="score-title score-desc">',
         '<title id="score-title">Rehearsal run 2 as recorded by three sources</title>',
         '<desc id="score-desc">Ten SSH logins. For each, a mark on the top line shows what was attempted, '
         'a tick on the middle line shows the connection seen by Suricata, and a mark on the bottom line '
         'shows the Wazuh event. All seven failed logins have an attack alert; the three legitimate logins do not.</desc>']
    for y, label in ((ya, "attempt"), (yn, "network"), (yh, "host")):
        p.append(f'<line class="score__rail" x1="{left}" y1="{y}" x2="{right}" y2="{y}"/>')
        p.append(f'<text class="score__label" x="0" y="{y + 4}">{label}</text>')
    for tick in range(15, 56, 5):
        p.append(f'<line class="score__tick" x1="{x(tick):.1f}" y1="{yh + 34}" x2="{x(tick):.1f}" y2="{yh + 40}"/>')
        if tick % 10 == 0:
            p.append(f'<text class="score__time" x="{x(tick):.1f}" y="{yh + 56}" text-anchor="middle">10:23:{tick:02d}</text>')
    for (ts, kind), tn, (th, rule) in zip(truth, ssh, host):
        xa, xn, xh = x(ts), x(tn), x(th)
        p.append(f'<g class="score__login" style="--d:{delay(ts)}">')
        p.append(f'<polyline class="score__trace" points="{xa:.1f},{ya} {xn:.1f},{yn} {xh:.1f},{yh}"/>')
        if kind == "bad":
            p.append(f'<rect class="score__solid" x="{xa - 9:.1f}" y="{ya - 9}" width="18" height="18"/>')
        else:
            p.append(f'<circle class="score__open" cx="{xa:.1f}" cy="{ya}" r="9"/>')
        p.append(f'<line class="score__net" x1="{xn:.1f}" y1="{yn - 16}" x2="{xn:.1f}" y2="{yn + 16}"/>')
        if rule == "5710":
            p.append(f'<path class="score__solid" d="M{xh:.1f} {yh - 12} L{xh - 11:.1f} {yh + 9} L{xh + 11:.1f} {yh + 9} Z"/>')
        else:
            p.append(f'<circle class="score__open" cx="{xh:.1f}" cy="{yh}" r="9"/>')
        p.append("</g>")
    p.append(f'<line class="score__reader" x1="{left}" y1="{ya - 34}" x2="{left}" y2="{yh + 28}" style="--travel:{right - left}px;--sweep:{sweep}s"/>')
    p.append("</svg>")
    return "\n".join(p)


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC, OUT)

    for repo_rel, dest in PAGES.items():
        source = ROOT / repo_rel
        if not source.is_file():
            print(f"skip (not in this checkout): {repo_rel}")
            continue
        target = OUT / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(convert(source.read_text(encoding="utf-8"), source, dest) + source_note(repo_rel))

    run_page("run-001-dryrun", "Rehearsal run 1")
    run_page("run-002-dryrun", "Rehearsal run 2")

    includes = OUT / "_includes"
    includes.mkdir(exist_ok=True)
    (includes / "timeline-run002.svg").write_text(timeline_svg())
    (includes / "score-run002.svg").write_text(score_svg())

    paper = ROOT / "paper" / "paper.pdf"
    if paper.is_file():
        shutil.copyfile(paper, OUT / "assets" / "paper.pdf")
    posters = sorted((ROOT / "poster").glob("*.pdf"))
    block = ('The poster has not been added to the repository yet. It will appear here once it is in '
             f'[`poster/`]({REPO_URL}/tree/{REF}/poster).')
    if posters:
        shutil.copyfile(posters[0], OUT / "assets" / "poster.pdf")
        block = ('<a class="btn btn--solid" href="../assets/poster.pdf">Open the poster (PDF)</a>\n\n'
                 '<object class="tx-pdf" data="../assets/poster.pdf" type="application/pdf">'
                 '<p>Your browser cannot show the PDF inline. Use the button above.</p></object>')
    (includes / "poster.md").write_text(block + "\n")
    print(f"site source written to {OUT.relative_to(ROOT)} ({sum(1 for _ in OUT.rglob('*.md'))} pages)")


if __name__ == "__main__":
    main()
