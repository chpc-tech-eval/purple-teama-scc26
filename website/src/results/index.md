# Results

Three rehearsal runs were executed by the team against its own hosts, from `k8s-cp-01` to `edge-01`.
They are **not** instructor-assigned scenarios. Every number below is recomputed from the evidence
files kept under `project/runs/`.

## Detection against recorded ground truth

| | Run 1 (3 Dec) | Run 2 (5 Dec) | Run 3 (5 Dec) |
| --- | ---: | ---: | ---: |
| Kind of failed login | user does not exist | user does not exist | real user, wrong key |
| SSH attempts (bad / good) | 5 / 0 | 7 / 3 | 12 / 3 |
| Attack alerts on bad attempts | 5 | 7 | **0** |
| False negatives | 0 | 0 | **12** |
| Attack alerts on good logins | n/a | 0 | 0 |
| Suricata `ssh` events | 5 | 10 | 15 |
| Suricata alerts (one signature) | 10 | 20 | 30 |
| Mean delay, Suricata event to Wazuh alert | 1.27 s | 1.05 s | no alert |
| Minimum / maximum delay | 0.40 / 2.05 s | 0.28 / 1.72 s | no alert |
| Quiet baseline before the run | about 5 min | 5 min | 10 min, 0 alerts |

An *attack alert* is Wazuh rule 5710 (login attempt with a non-existent user). In Run 2 the first
alert was raised 1.8 s after the recorded scenario start. Over the twelve bad attempts of runs 1
and 2 the mean delay is 1.14 s.

## The blind spot found in run 3

Run 3 changed one thing: the failed logins used a real username and offered the wrong key. The SSH
daemon logged all twelve, each as a connection closed by an authenticating user before
authentication, but Wazuh's default ruleset turned none of them into an attack alert, and no
repeated-failure alert fired either. The gap sits between the log and the rules, not in log
collection. It is the case closest to a stolen or guessed username, and it was found only because
the alerts were compared attempt by attempt with the script's own record. Run 3 was done after the
paper was written, so the paper reports runs 1 and 2 only.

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

- Thirty attempts, one source and one target: no general detection rate.
- Password failures were not tested, because password login is disabled on `edge-01`.
- The team ran both sides, so the time for an analyst to recognise unannounced activity was not measured.
- The agent-assisted explanation stage was not deployed, so it is not evaluated.
- The runs have not been repeated on a rebuilt range.

## Per-run records

- [Rehearsal run 1](run-001-dryrun.md)
- [Rehearsal run 2](run-002-dryrun.md)
- [Rehearsal run 3](run-003-dryrun.md)
- [How to run another one](../handover/operations.md#2-run-a-rehearsal)
- [The paper](../paper.md), which states the method and limits in full
