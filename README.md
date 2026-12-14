# Bounty Ledger Agent

An agent that does the unglamorous part of bug-bounty hunting: keeping the
ledger. It scans a folder of Markdown findings, ranks them by severity and
evidence completeness, flags likely duplicates that share a root cause (so you
file once, not twice), and writes a submission-readiness report with the next
action for every finding.

Built for the Archil Holiday Hackathon. The findings and the report live on an
**Archil disk**, and the triage itself runs in **Archil serverless exec** with
that disk mounted — so the ledger persists between runs and the agent process
itself can be ephemeral.

## Run it on Archil

```bash
pip install archil
export ARCHIL_API_KEY=...          # from the Archil console
export ARCHIL_REGION=aws-us-east-1
python3 agent.py --archil
```

This creates a `bounty-ledger` disk (or reuses `ARCHIL_DISK_ID=dsk-...`),
uploads `sample_findings/` and the triage core, executes the triage on Archil,
and downloads `reports/triage.md` from the disk.

Point it at your own notes:

```bash
python3 agent.py --archil --findings ~/my-findings
```

## Run it locally (no account)

```bash
python3 agent.py --local
```

Same triage core, no network. Useful for the demo and for CI.

## Finding format

Plain Markdown with a few fields the agent reads:

```markdown
# Refresh token survives logout
Severity: medium
Affected: web app 2.4.1
Root cause: logout does not revoke refresh token server-side
Impact: a stolen refresh cookie keeps working after logout.

## Proof of concept
...
```

Readiness = impact + PoC + affected version + root cause, 25% each.
Duplicates are grouped by a root-cause fingerprint.

## Why Archil

A bounty ledger is exactly the kind of state an agent should not keep in its
own process: findings accumulate over weeks, runs are bursty, and the report
must survive. An Archil disk gives the agent a durable filesystem, and exec
runs the work next to the data — no server to babysit.
