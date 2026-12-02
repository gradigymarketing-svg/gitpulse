#!/usr/bin/env python3
"""gitpulse - quick activity insights for any local git repository.

Shows who commits, when they commit, and which files change the most.
Uses only the standard library and the `git` executable.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable

__version__ = "0.1.0"

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MARK = "@@"


@dataclass
class Commit:
    sha: str
    author: str
    when: datetime
    files: list[tuple[str, int, int]] = field(default_factory=list)  # path, added, deleted


def run_git_log(repo: str, since: str | None, branch: str | None) -> str:
    cmd = [
        "git", "-C", repo, "log", "--no-merges", "--numstat",
        f"--pretty=format:{MARK}%H%x09%an%x09%aI",
    ]
    if since:
        cmd.append(f"--since={since}")
    if branch:
        cmd.append(branch)
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except FileNotFoundError:
        raise SystemExit("error: git is not installed or not on PATH")
    except subprocess.CalledProcessError as e:
        msg = (e.stderr or "").strip() or "git log failed"
        raise SystemExit(f"error: {msg}")
    return out.stdout


def parse_log(text: str) -> list[Commit]:
    commits: list[Commit] = []
    current: Commit | None = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith(MARK):
            sha, author, iso = line[len(MARK):].split("\t", 2)
            current = Commit(sha, author, datetime.fromisoformat(iso))
            commits.append(current)
        elif current is not None:
            parts = line.split("\t", 2)
            if len(parts) != 3:
                continue
            added, deleted, path = parts
            # binary files show "-" for both counts
            a = int(added) if added.isdigit() else 0
            d = int(deleted) if deleted.isdigit() else 0
            current.files.append((path, a, d))
    return commits


def analyze(commits: Iterable[Commit], top: int = 5) -> dict:
    commits = list(commits)
    by_author: dict[str, dict[str, int]] = defaultdict(lambda: {"commits": 0, "added": 0, "deleted": 0})
    weekday = Counter()
    hour = Counter()
    churn: Counter[str] = Counter()

    for c in commits:
        a = by_author[c.author]
        a["commits"] += 1
        weekday[c.when.weekday()] += 1
        hour[c.when.hour] += 1
        for path, added, deleted in c.files:
            a["added"] += added
            a["deleted"] += deleted
            churn[path] += added + deleted

    authors = sorted(by_author.items(), key=lambda kv: kv[1]["commits"], reverse=True)
    dates = [c.when for c in commits]
    return {
        "total_commits": len(commits),
        "total_authors": len(by_author),
        "first_commit": min(dates).date().isoformat() if dates else None,
        "last_commit": max(dates).date().isoformat() if dates else None,
        "top_authors": [{"author": n, **s} for n, s in authors[:top]],
        "by_weekday": {WEEKDAYS[i]: weekday.get(i, 0) for i in range(7)},
        "by_hour": {h: hour.get(h, 0) for h in range(24)},
        "hot_files": [{"path": p, "churn": n} for p, n in churn.most_common(top)],
    }


def bar(value: int, maximum: int, width: int = 30) -> str:
    if maximum <= 0:
        return ""
    return "█" * max(1 if value else 0, round(value / maximum * width))


def render(report: dict) -> str:
    if report["total_commits"] == 0:
        return "No commits found."
    out = [
        f"Commits: {report['total_commits']}   Authors: {report['total_authors']}   "
        f"Range: {report['first_commit']} → {report['last_commit']}",
        "",
        "Top authors",
    ]
    for a in report["top_authors"]:
        out.append(f"  {a['author'][:24]:<24} {a['commits']:>5} commits  +{a['added']} / -{a['deleted']}")

    out += ["", "Commits by weekday"]
    mx = max(report["by_weekday"].values())
    for day, n in report["by_weekday"].items():
        out.append(f"  {day}  {n:>5}  {bar(n, mx)}")

    out += ["", "Commits by hour (author local time)"]
    mx = max(report["by_hour"].values())
    for h, n in report["by_hour"].items():
        out.append(f"  {h:02d}h  {n:>5}  {bar(n, mx)}")

    out += ["", "Most changed files (lines added + deleted)"]
    for f in report["hot_files"]:
        out.append(f"  {f['churn']:>7}  {f['path']}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gitpulse", description="Activity insights for a git repository.")
    p.add_argument("repo", nargs="?", default=".", help="path to a git repository (default: current dir)")
    p.add_argument("--since", help='only commits after this date, e.g. "2 weeks ago" or 2026-01-01')
    p.add_argument("--branch", help="branch or ref to analyze (default: current HEAD)")
    p.add_argument("--top", type=int, default=5, help="how many authors/files to list (default: 5)")
    p.add_argument("--json", action="store_true", help="output machine-readable JSON")
    p.add_argument("--version", action="version", version=f"gitpulse {__version__}")
    args = p.parse_args(argv)

    commits = parse_log(run_git_log(args.repo, args.since, args.branch))
    report = analyze(commits, top=args.top)
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
