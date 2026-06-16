#!/usr/bin/env python3
"""Run the daily XHS collection and refresh the shared recent-insight database."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREPARE_SCRIPT = ROOT / "scripts" / "collect_xiaohongshu_recent.py"
BROWSER_SCRIPT = ROOT / "scripts" / "collect_xiaohongshu_browser.mjs"


def run(command: list[str]) -> None:
    print(">", subprocess.list2cmdline(command))
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination-limit",
        type=int,
        default=0,
        help="number of L2 destinations; 0 means all",
    )
    parser.add_argument("--notes-per-task", type=int, default=5)
    parser.add_argument("--minimum-samples", type=int, default=2)
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args()

    run(
        [
            sys.executable,
            str(PREPARE_SCRIPT),
            "prepare",
            "--query-profile",
            "daily",
            "--limit",
            str(args.destination_limit),
        ]
    )

    task_limit = args.destination_limit * 2 if args.destination_limit else 0
    browser_command = [
        "node",
        str(BROWSER_SCRIPT),
        "--limit",
        str(task_limit),
        "--notes-per-task",
        str(args.notes_per_task),
    ]
    if args.headed:
        browser_command.append("--headed")
    run(browser_command)

    run(
        [
            sys.executable,
            str(PREPARE_SCRIPT),
            "aggregate",
            "--minimum-samples",
            str(args.minimum_samples),
        ]
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
