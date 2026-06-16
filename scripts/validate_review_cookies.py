#!/usr/bin/env python3
"""Validate local review-platform cookie files without printing cookie values."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILES = {
    "ctrip": PROJECT_ROOT / "secrets" / "ctrip_cookies.json",
    "xiaohongshu": PROJECT_ROOT / "secrets" / "xiaohongshu_cookies.json",
}

EXPECTED_DOMAINS = {
    "ctrip": ("ctrip.com", "trip.com"),
    "xiaohongshu": ("xiaohongshu.com", "xhscdn.com"),
}


def normalize_cookies(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("cookies"), list):
        return [item for item in payload["cookies"] if isinstance(item, dict)]
    raise ValueError("expected a cookie array or an object containing a cookies array")


def validate(platform: str, path: Path) -> tuple[bool, list[str]]:
    messages: list[str] = []
    if not path.exists():
        return False, [f"missing file: {path}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        cookies = normalize_cookies(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return False, [f"invalid JSON: {exc}"]

    if not cookies:
        return False, ["cookie file is empty"]

    required_missing = 0
    matching_domain_count = 0
    expired_count = 0
    now = time.time()
    expected_domains = EXPECTED_DOMAINS[platform]

    for cookie in cookies:
        if not cookie.get("name") or cookie.get("value") is None:
            required_missing += 1
        domain = str(cookie.get("domain") or "").lower()
        if any(expected in domain for expected in expected_domains):
            matching_domain_count += 1
        expires = cookie.get("expires", cookie.get("expirationDate"))
        if isinstance(expires, (int, float)) and expires > 0 and expires < now:
            expired_count += 1

    messages.append(f"cookies={len(cookies)}")
    messages.append(f"matching_domains={matching_domain_count}")
    messages.append(f"expired={expired_count}")
    messages.append(f"missing_name_or_value={required_missing}")
    usable = matching_domain_count > 0 and required_missing == 0
    return usable, messages


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--platform",
        choices=["ctrip", "xiaohongshu", "all"],
        default="all",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    platforms = DEFAULT_FILES if args.platform == "all" else [args.platform]
    success = True
    for platform in platforms:
        usable, messages = validate(platform, DEFAULT_FILES[platform])
        state = "OK" if usable else "NOT_READY"
        print(f"{platform}: {state}; " + "; ".join(messages))
        success = success and usable
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
