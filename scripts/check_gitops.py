#!/usr/bin/env python3
"""Static checks for the GitOps tree. RUN ON: WORKSTATION or CI, from the repository root.

    python3 scripts/check_gitops.py

Exists because of two real defects (evidence/week6/rebuild-runbook.md, section F): an image
"digest" that was a 40-character Git SHA, and placeholders that must never reach the cluster.

Checks
  1. every YAML file under gitops/ parses;
  2. in ACTIVE directories (those an Application in gitops/applications/ points at):
       - any image pinned with @sha256: has exactly 64 hex characters;
       - images built by this team (ghcr.io/chpc-tech-eval/...) are pinned by digest;
       - no REPLACE_ placeholder is present;
  3. no plaintext Kubernetes Secret (kind: Secret) is committed under gitops/resources or
     gitops/staged; only SealedSecrets belong there;
  4. gitops/staged/ contains nothing an Application points at.
Exit status 0 = clean, 1 = findings. Needs only PyYAML.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
GITOPS = ROOT / "gitops"
DIGEST = re.compile(r"@sha256:([^\s\"']*)")
TEAM_REGISTRY = "ghcr.io/chpc-tech-eval/"
findings = []


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def load(path: Path):
    try:
        return [d for d in yaml.safe_load_all(path.read_text()) if d is not None]
    except yaml.YAMLError as exc:
        findings.append(f"{rel(path)}: YAML does not parse ({str(exc).splitlines()[0]})")
        return []


def images(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "image" and isinstance(value, str):
                yield value
            else:
                yield from images(value)
    elif isinstance(node, list):
        for item in node:
            yield from images(item)


yaml_files = sorted(p for p in GITOPS.rglob("*") if p.suffix in (".yaml", ".yml"))
docs = {p: load(p) for p in yaml_files}

active = set()
for path in sorted((GITOPS / "applications").glob("*.y*ml")):
    for doc in docs.get(path, []):
        if not isinstance(doc, dict) or doc.get("kind") != "Application":
            continue
        spec = doc.get("spec", {})
        for source in [spec.get("source")] + list(spec.get("sources") or []):
            if isinstance(source, dict) and source.get("path"):
                active.add((ROOT / source["path"]).resolve())

for directory in sorted(active):
    if not directory.is_dir():
        findings.append(f"{directory.relative_to(ROOT)}: Application path does not exist")
        continue
    if (GITOPS / "staged").resolve() in [directory, *directory.parents]:
        findings.append(f"{directory.relative_to(ROOT)}: an Application points into gitops/staged/")
    for path in sorted(p for p in directory.rglob("*") if p.suffix in (".yaml", ".yml")):
        if "REPLACE_" in path.read_text():
            findings.append(f"{rel(path)}: REPLACE_ placeholder in an active directory")
        for doc in docs.get(path, []):
            for image in images(doc):
                match = DIGEST.search(image)
                if match and not re.fullmatch(r"[0-9a-f]{64}", match.group(1)):
                    findings.append(f"{rel(path)}: image digest is not 64 hex characters: {image}")
                if image.startswith(TEAM_REGISTRY) and not match:
                    findings.append(f"{rel(path)}: team-built image is not pinned by digest: {image}")

for base in ("resources", "staged"):
    for path in sorted(p for p in (GITOPS / base).rglob("*") if p.suffix in (".yaml", ".yml")):
        for doc in docs.get(path, []):
            if isinstance(doc, dict) and doc.get("kind") == "Secret":
                findings.append(f"{rel(path)}: plaintext kind: Secret committed (seal it with kubeseal)")

if findings:
    print("\n".join(findings))
    print(f"\n{len(findings)} finding(s).")
    sys.exit(1)
print(f"OK: {len(yaml_files)} YAML files parsed, {len(active)} active directories checked.")
