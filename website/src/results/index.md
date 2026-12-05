# Results

Two rehearsal runs were executed by the team against its own hosts, from `k8s-cp-01` to `edge-01`.
They are **not** instructor-assigned scenarios. Every number below is recomputed from the evidence
files kept under `project/runs/`.

## Detection against recorded ground truth

| | Run 1 (3 Dec) | Run 2 (5 Dec) |
| --- | ---: | ---: |
| SSH attempts (bad / good) | 5 / 0 | 7 / 3 |
| Attack alerts on bad attempts | 5 | 7 |
| False negatives | 0 | 0 |
| Attack alerts on good logins | n/a | 0 |
| Suricata `ssh` events | 5 | 10 |
| Suricata alerts (one signature) | 10 | 20 |
| Mean delay, Suricata event to Wazuh alert | 1.27 s | 1.05 s |
| Minimum / maximum delay | 0.40 / 2.05 s | 0.28 / 1.72 s |

An *attack alert* is Wazuh rule 5710 (login attempt with a non-existent user). In Run 2 the first
alert was raised 1.8 s after the recorded scenario start. Over all twelve bad attempts the mean
delay is 1.14 s.

## Run 2 on one timeline

<div class="tx-figure">
--8<-- "timeline-run002.svg"
</div>

Top row: a cross is a failed attempt, a circle a legitimate login. Middle row: one Suricata `ssh`
event per connection. Bottom row: a filled triangle is the attack alert (rule 5710), a circle is
an authentication-success event (rule 5715). Hover over a mark for its time. The figure is drawn
by `website/build.py` from the retained evidence each time the site is built.

## What each layer could say

- **Network (Suricata)** saw every connection, with endpoints and time. SSH is encrypted, so it
  could not tell a failed login from a successful one. Its only alert, about the server's version
  string, fired on legitimate and failed logins alike.
- **Host (Wazuh)** established the outcome of each login.
- Joined on time and connection, the two reconstruct the incident. Neither does alone.

## What these results do not show

- Fifteen attempts, one source, one target and one kind of failure: no general detection rate.
- A valid username with a wrong password triggers different rules and was not tested.
- The team ran both sides, so the time for an analyst to recognise unannounced activity was not measured.
- The agent-assisted explanation stage was not deployed, so it is not evaluated.
- The runs have not been repeated on a rebuilt range.

## Per-run records

- [Rehearsal run 1](run-001-dryrun.md)
- [Rehearsal run 2](run-002-dryrun.md)
- [The paper](../paper.md), which states the method and limits in full
