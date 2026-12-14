#!/usr/bin/env python3
"""Bounty Ledger Agent — an agent that triages security findings on Archil.

Local demo (no account needed):
    python3 agent.py --local

On Archil (disk + serverless exec):
    pip install archil
    ARCHIL_API_KEY=... ARCHIL_REGION=aws-us-east-1 python3 agent.py --archil
    # reuse a disk: ARCHIL_DISK_ID=dsk-... python3 agent.py --archil

The agent uploads the findings and its triage core to an Archil disk, runs the
triage inside Archil exec with the disk mounted at /mnt/archil, then downloads
the report the run wrote back to the same disk. Findings persist on the disk
between runs, so the ledger survives the agent process.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run_local(findings: Path, report: Path) -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "triage.py"), str(findings), str(report)],
        check=True,
    )
    print(report.read_text(encoding="utf-8"))


def _text(value) -> str:
    if value is None:
        return ""
    return value.decode(errors="replace") if isinstance(value, (bytes, bytearray)) else str(value)


def run_archil(findings: Path, report: Path) -> None:
    import archil  # pip install archil

    region = os.environ.get("ARCHIL_REGION", "aws-us-east-1")
    archil.configure(api_key=os.environ["ARCHIL_API_KEY"], region=region)
    disk_id = os.environ.get("ARCHIL_DISK_ID")
    disk = archil.get_disk(disk_id) if disk_id else archil.create_disk(name="bounty-ledger").disk
    print(f"Archil disk: {getattr(disk, 'id', disk_id or '(new)')}")

    disk.put_object("triage.py", (ROOT / "triage.py").read_text(encoding="utf-8"))
    for path in sorted(findings.glob("*.md")):
        disk.put_object(f"findings/{path.name}", path.read_text(encoding="utf-8"))
        print(f"uploaded findings/{path.name}")

    proc = disk.exec(
        "python3 /mnt/archil/triage.py /mnt/archil/findings /mnt/archil/reports/triage.md"
        " && cat /mnt/archil/reports/triage.md"
    )
    print(_text(getattr(proc, "stdout", "")))
    exit_code = getattr(proc, "exit_code", 0)
    if exit_code:
        print(_text(getattr(proc, "stderr", "")), file=sys.stderr)
        raise SystemExit(f"Archil exec failed with exit code {exit_code}")

    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_bytes(disk.get_object("reports/triage.md"))
    print(f"report downloaded from Archil disk -> {report}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--local", action="store_true", help="run the triage core locally")
    mode.add_argument("--archil", action="store_true", help="run on an Archil disk via exec")
    ap.add_argument("--findings", type=Path, default=ROOT / "sample_findings")
    ap.add_argument("--report", type=Path, default=ROOT / "reports" / "triage.md")
    args = ap.parse_args()
    (run_archil if args.archil else run_local)(args.findings, args.report)


if __name__ == "__main__":
    main()
