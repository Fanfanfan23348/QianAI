#!/usr/bin/env python3
"""Convert cookie header strings into local browser-cookie JSON files."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
COOKIE_FILES = {
    "ctrip": (
        PROJECT_ROOT / "secrets" / "ctrip_cookies.json",
        ".ctrip.com",
    ),
    "xiaohongshu": (
        PROJECT_ROOT / "secrets" / "xiaohongshu_cookies.json",
        ".xiaohongshu.com",
    ),
}


def parse_cookie_header(text: str, domain: str) -> list[dict[str, object]]:
    value = text.strip()
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1].strip()
    if value.lower().startswith("cookie:"):
        value = value.split(":", 1)[1].strip()

    cookies: list[dict[str, object]] = []
    seen: set[str] = set()
    for part in value.split(";"):
        item = part.strip()
        if not item or "=" not in item:
            continue
        name, cookie_value = item.split("=", 1)
        name = name.strip()
        cookie_value = cookie_value.strip()
        if not name or name in seen:
            continue
        seen.add(name)
        cookies.append(
            {
                "name": name,
                "value": cookie_value,
                "domain": domain,
                "path": "/",
                "httpOnly": False,
                "secure": True,
                "sameSite": "Lax",
            }
        )
    if not cookies:
        raise ValueError("no name=value cookie pairs were found")
    return cookies


def normalize_file(path: Path, domain: str) -> tuple[str, int]:
    text = path.read_text(encoding="utf-8-sig").strip()
    try:
        payload = json.loads(text)
        if isinstance(payload, list):
            return "already_json", len(payload)
        if isinstance(payload, dict) and isinstance(payload.get("cookies"), list):
            return "already_json", len(payload["cookies"])
    except json.JSONDecodeError:
        pass

    cookies = parse_cookie_header(text, domain)
    backup_path = path.with_suffix(path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(path, backup_path)
    path.write_text(
        json.dumps(cookies, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return "converted", len(cookies)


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
    platforms = COOKIE_FILES if args.platform == "all" else [args.platform]
    failed = False
    for platform in platforms:
        path, domain = COOKIE_FILES[platform]
        try:
            status, count = normalize_file(path, domain)
            print(f"{platform}: {status}; cookies={count}")
        except (OSError, ValueError) as exc:
            failed = True
            print(f"{platform}: failed; {exc}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
