#!/usr/bin/env python3
"""Deterministic triage core for Bounty Ledger Agent.

Reads Markdown security findings, groups likely duplicates by root-cause
fingerprint, flags missing evidence, and writes a submission-readiness report.
No network, no LLM key: the same code runs locally and inside Archil exec.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

STOP = set("the a an and or of to in on for with via from by is are be can could allows allow".split())
SEVERITY = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


def field(text, name):
    m = re.search(rf"(?im)^{re.escape(name)}\s*:\s*(.+)$", text)
    return m.group(1).strip() if m else ""


def fingerprint(title, root):
    words = [w for w in re.findall(r"[a-z0-9]+", (root or title).lower()) if w not in STOP]
    return set(words)


def duplicate_groups(findings):
    """Union-find over root-cause word sets: Jaccard >= 0.5 means same bug."""
    parent = list(range(len(findings)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(findings)):
        for j in range(i + 1, len(findings)):
            a, b = findings[i]["fp"], findings[j]["fp"]
            if a and b and len(a & b) / len(a | b) >= 0.5:
                parent[find(j)] = find(i)
    groups = defaultdict(list)
    for i, f in enumerate(findings):
        groups[find(i)].append(f)
    return [g for g in groups.values() if len(g) > 1]


def parse(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    title = field(text, "Title") or next(
        (ln.lstrip("# ").strip() for ln in text.splitlines() if ln.startswith("#")), path.stem
    )
    sev = (field(text, "Severity") or "info").lower()
    checks = {
        "impact": bool(field(text, "Impact")),
        "proof of concept": bool(re.search(r"(?im)^#+\s*(poc|proof of concept|reproduction)", text)),
        "affected version": bool(field(text, "Affected")),
        "root cause": bool(field(text, "Root cause")),
    }
    return {
        "file": path.name, "title": title, "severity": sev if sev in SEVERITY else "info",
        "root": field(text, "Root cause"), "checks": checks,
        "score": sum(checks.values()) * 25,
        "fp": fingerprint(title, field(text, "Root cause")),
    }


def main(argv):
    src, out = Path(argv[1]), Path(argv[2])
    findings = [parse(p) for p in sorted(src.glob("*.md"))]
    dupes = duplicate_groups(findings)
    findings.sort(key=lambda f: (-SEVERITY[f["severity"]], -f["score"], f["title"]))
    ready = [f for f in findings if f["score"] == 100]

    lines = [
        "# Bounty Ledger — triage report", "",
        f"- Findings scanned: **{len(findings)}**",
        f"- Submission-ready (all evidence present): **{len(ready)}**",
        f"- Likely duplicate groups: **{len(dupes)}**", "",
        "## Ranked queue", "",
        "| Severity | Readiness | Finding | Missing |",
        "|---|---:|---|---|",
    ]
    for f in findings:
        missing = ", ".join(k for k, ok in f["checks"].items() if not ok) or "—"
        lines.append(f"| {f['severity']} | {f['score']}% | {f['title']} | {missing} |")
    if dupes:
        lines += ["", "## Likely duplicates (same root cause — file once)", ""]
        for group in dupes:
            lines.append("- " + "  ·  ".join(f"`{f['file']}` {f['title']}" for f in group))
    lines += ["", "## Next actions", ""]
    for f in findings:
        missing = [k for k, ok in f["checks"].items() if not ok]
        lines.append(
            f"- **{f['title']}**: " + ("ready to file." if not missing else "add " + ", ".join(missing) + ".")
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"scanned={len(findings)} ready={len(ready)} duplicate_groups={len(dupes)} report={out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
