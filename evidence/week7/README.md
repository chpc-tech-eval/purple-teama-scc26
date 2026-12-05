# Week 7 evidence

Recorded 5 December 2026 on the tree that results from merging the Week 4, 5 and 6 branches into `dev`.

## 1. Fix what the rebuild exposed
The Week 6 rebuild was not executed, so the inputs were the manual steps found while bringing a second
workstation up to the team state. Each has a disposition in
[docs/KNOWN-LIMITATIONS.md](../../docs/KNOWN-LIMITATIONS.md): 1 automated, 7 documented, 2 tracked.

| Change | Kind |
| --- | --- |
| `scripts/check_gitops.py` and the `gitops-check` workflow | automation |
| `docs/WORKSTATION-SETUP.md` | documentation |
| `evidence/week6/rebuild-runbook.md`, item 6 corrected | correction (see below) |

**Correction.** The runbook proposed pinning the kubelet package. The role already pins it
(`kubelet-{{ kube_version }}`), so that proposal was wrong; the cause of the v1.36.6 report is not established.

Check script, tested against the two real defects before committing:
```
$ python3 scripts/check_gitops.py
OK: 41 YAML files parsed, 6 active directories checked.

# with the original bad web digest (a 40-character Git SHA) restored:
gitops/resources/student-platform/web.yaml: image digest is not 64 hex characters: ...@sha256:eb0c98aa6f88afcbacba60373b6e59df5031ca8d
1 finding(s).

# with the staged ACP Application copied into gitops/applications/:
8 finding(s).        (REPLACE_ placeholders and placeholder digests in the now-active directory)
```

## 2. Repository hygiene
`git grep -nE '(password|token|secret|BEGIN .*PRIVATE KEY)' -- . ':!paper/*'` matches variable names,
documentation and SealedSecret ciphertext only. A narrower search found no literal credential:

| Pattern | Matches |
| --- | --- |
| `BEGIN ... PRIVATE KEY` as file content | 0 (appears only inside check and documentation strings) |
| GitHub tokens (`ghp_`, `github_pat_`) | 0 |
| plaintext `kind: Secret` under `gitops/` | 0 (enforced by `check_gitops.py`) |

Manual grep is not a complete secret audit; no scanner was supplied.

| Other check | Result |
| --- | --- |
| Relative links in all Markdown files | 0 dead |
| Largest tracked files | `evidence/week2/cilium.png` (207 kB), `package-lock.json` (195 kB), `paper/paper.pdf` (160 kB): all intended |
| Stale binaries or generated results | none found |
| `.gitignore` | one unprofessional personal entry removed |

Noted, not changed (other members' files): retained run evidence under `project/runs/` contains private
(RFC 1918) addresses and a public-key fingerprint; `evidence/week2/README.md` names two provider subnets.
None is a credential. Redact if the repository is to stay public long term.

## 3. Issues and pull requests
Merge commits for pull requests up to #11 are on `dev`. The Week 4, 5, 6 and 7 branches are to be reviewed into `dev`.
The issue list itself could not be read while writing this record; triage it with `gh issue list --state all`.
Each item in `docs/KNOWN-LIMITATIONS.md` that is not done is to be opened as an issue and labelled
deferred, with the rationale given there. Merged feature branches can be deleted after the release.

## 4. Upstream boundary review
[docs/UPSTREAM-PROPOSALS.md](../../docs/UPSTREAM-PROPOSALS.md): six findings, each with where it belongs.
No upstream pull request or issue has been opened yet.

## 5. Release `dev` to `main`
[docs/RELEASE-NOTES.md](../../docs/RELEASE-NOTES.md). `main` was last updated on 3 October 2026; the
release is a reviewed pull request from `dev`, then the tag `scc26-release` on the merge commit.

## 6. Resource cleanup
Not instructed, not performed. The procedure, including the Cinder volume check, is in the release notes.

## Final handover test
[docs/HANDOVER.md](../../docs/HANDOVER.md) answers the seven questions from the repository alone.
