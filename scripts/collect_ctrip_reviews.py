#!/usr/bin/env python3
"""Collect anonymized Ctrip reviews for mapped offline POI targets."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
COOKIE_PATH = PROJECT_ROOT / "secrets" / "ctrip_cookies.json"
DEFAULT_MAPPING = (
    PROJECT_ROOT / "data" / "processed" / "reviews" / "ctrip_poi_mapping.csv"
)
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "raw" / "reviews" / "ctrip"
COMMENT_API_URL = (
    "https://m.ctrip.com/restapi/soa2/13444/json/getCommentCollapseList"
)


class CtripError(RuntimeError):
    pass


class CtripAccessStopped(CtripError):
    pass


def load_cookies(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("cookies")
    if not isinstance(payload, list):
        raise ValueError("cookie file must contain a JSON array")
    return [item for item in payload if isinstance(item, dict)]


def cookie_header(cookies: list[dict[str, Any]]) -> str:
    pairs = []
    for cookie in cookies:
        domain = str(cookie.get("domain") or "").lower()
        name = str(cookie.get("name") or "").strip()
        value = str(cookie.get("value") or "")
        if name and ("ctrip.com" in domain or "trip.com" in domain):
            pairs.append(f"{name}={value}")
    if not pairs:
        raise ValueError("no Ctrip cookies found")
    return "; ".join(pairs)


def load_mapping(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            dict(row)
            for row in csv.DictReader(handle)
            if row.get("status") == "matched" and row.get("ctrip_url")
        ]


def request_bytes(
    request: urllib.request.Request,
    timeout: float,
    retries: int,
) -> bytes:
    last_error: Exception | None = None
    for attempt in range(1, retries + 2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code in {401, 403, 429}:
                raise CtripAccessStopped(
                    f"Ctrip access stopped with HTTP {exc.code}: {body[:200]}"
                ) from exc
            last_error = exc
        except (urllib.error.URLError, TimeoutError, socket.timeout) as exc:
            last_error = exc

        if attempt <= retries:
            wait_seconds = 2 ** (attempt - 1)
            print(
                f"Request failed; retrying in {wait_seconds}s "
                f"({attempt}/{retries})",
                file=sys.stderr,
            )
            time.sleep(wait_seconds)
    raise CtripError(f"Ctrip request failed: {last_error}") from last_error


def common_headers(cookies: list[dict[str, Any]], referer: str) -> dict[str, str]:
    return {
        "Cookie": cookie_header(cookies),
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/137.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Origin": "https://you.ctrip.com",
        "Referer": referer,
    }


def fetch_detail_data(
    url: str,
    cookies: list[dict[str, Any]],
    timeout: float,
    retries: int,
) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers=common_headers(cookies, "https://you.ctrip.com/"),
    )
    body = request_bytes(request, timeout, retries).decode("utf-8", errors="replace")
    if any(marker in body for marker in ("安全验证", "访问异常", "验证码")):
        raise CtripAccessStopped(
            "Ctrip returned a verification or access-restriction page"
        )
    match = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        body,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        raise CtripError("Ctrip detail page has no __NEXT_DATA__")
    payload = json.loads(match.group(1))
    initial_state = (
        payload.get("props", {})
        .get("pageProps", {})
        .get("initialState", {})
    )
    poi_detail = initial_state.get("poiDetail") or {}
    return {
        "internal_poi_id": poi_detail.get("poiId"),
        "poi_type": poi_detail.get("poiType"),
        "initial_comment_count": len(initial_state.get("commentList") or []),
        "total_count": (
            (initial_state.get("poiCommentInfo") or {}).get("commentCount")
            or (initial_state.get("poiCommentInfo") or {}).get("totalCount")
        ),
    }


def fetch_comment_page(
    internal_poi_id: int,
    page_index: int,
    page_size: int,
    detail_url: str,
    cookies: list[dict[str, Any]],
    timeout: float,
    retries: int,
) -> dict[str, Any]:
    body = {
        "arg": {
            "channelType": 2,
            "collapseType": 0,
            "commentTagId": 0,
            "pageIndex": page_index,
            "pageSize": page_size,
            "poiId": internal_poi_id,
            "sourceType": 1,
            "sortType": 6,
            "starType": 0,
        }
    }
    headers = common_headers(cookies, detail_url)
    headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        COMMENT_API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    payload = json.loads(
        request_bytes(request, timeout, retries).decode("utf-8", errors="replace")
    )
    if payload.get("code") not in (None, 200):
        raise CtripError(
            f"Ctrip comment API failed: {payload.get('code')} {payload.get('msg')}"
        )
    return payload.get("result") or {}


def clean_text(value: Any) -> str:
    text = str(value or "")
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return "\n".join(
        line.strip()
        for line in text.replace("\r", "\n").split("\n")
        if line.strip()
    )


def normalize_publish_time(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        try:
            return datetime.fromtimestamp(
                timestamp, tz=timezone.utc
            ).isoformat(timespec="seconds")
        except (OSError, OverflowError, ValueError):
            return str(value)
    text = str(value).strip()
    match = re.search(r"/Date\((\d+)", text)
    if match:
        return normalize_publish_time(int(match.group(1)))
    return text or None


def hash_review_id(source_id: Any, text: str, published_at: str | None) -> str:
    identity = f"ctrip|{source_id}|{published_at or ''}|{text}"
    return "sha256:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()


def normalize_review(
    item: dict[str, Any],
    mapping: dict[str, str],
    internal_poi_id: int,
    collected_at: str,
) -> dict[str, Any] | None:
    text = clean_text(item.get("content") or item.get("originContent"))
    if not text:
        return None
    published_at = normalize_publish_time(item.get("publishTime"))
    source_id = item.get("commentId") or item.get("resourceId")
    score = item.get("score")
    if not isinstance(score, (int, float)):
        score = None
    return {
        "review_id_hash": hash_review_id(source_id, text, published_at),
        "source": "ctrip",
        "source_poi_id": str(internal_poi_id),
        "map_poi_id": mapping["map_poi_id"],
        "poi_name": mapping["name"],
        "published_at": published_at,
        "collected_at": collected_at,
        "rating": score,
        "text": text,
        "source_url": mapping["ctrip_url"],
        "like_count": item.get("usefulCount")
        if isinstance(item.get("usefulCount"), int)
        else None,
        "reply_count": item.get("replyCount")
        if isinstance(item.get("replyCount"), int)
        else None,
        "content_type": "review",
        "is_anonymized": True,
    }


def load_existing(path: Path) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return records
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            record = json.loads(line)
            review_id = record.get("review_id_hash")
            if review_id:
                records[review_id] = record
    return records


def write_jsonl(path: Path, records: dict[str, dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for review_id in sorted(records):
            handle.write(
                json.dumps(records[review_id], ensure_ascii=False) + "\n"
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--max-items",
        type=int,
        default=30,
        help="Maximum reviews per POI; use 0 to collect all available reviews.",
    )
    parser.add_argument("--page-size", type=int, default=10)
    parser.add_argument("--delay", type=float, default=2.0)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--name", help="Collect only one mapped POI by exact name.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.max_items < 0:
        raise SystemExit("--max-items must be at least 0")
    if not 1 <= args.page_size <= 20:
        raise SystemExit("--page-size must be between 1 and 20")

    try:
        cookies = load_cookies(COOKIE_PATH)
        mappings = load_mapping(args.mapping)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    if args.name:
        mappings = [row for row in mappings if row["name"] == args.name]
    if not mappings:
        print("No matched Ctrip POIs to collect.", file=sys.stderr)
        return 1

    failed = False
    for mapping in mappings:
        name = mapping["name"]
        output_path = args.output_dir / f"{mapping['map_poi_id']}.jsonl"
        records = load_existing(output_path)
        try:
            detail = fetch_detail_data(
                mapping["ctrip_url"],
                cookies,
                args.timeout,
                args.retries,
            )
            internal_poi_id = int(detail["internal_poi_id"])
            page_index = 1
            total_count = None
            unlimited = args.max_items == 0
            while unlimited or len(records) < args.max_items:
                request_page_size = args.page_size
                if not unlimited:
                    request_page_size = min(
                        args.page_size,
                        args.max_items - len(records),
                    )
                result = fetch_comment_page(
                    internal_poi_id,
                    page_index,
                    request_page_size,
                    mapping["ctrip_url"],
                    cookies,
                    args.timeout,
                    args.retries,
                )
                items = result.get("items") or []
                total_count = result.get("totalCount")
                collected_at = datetime.now(timezone.utc).isoformat(
                    timespec="seconds"
                )
                before = len(records)
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    normalized = normalize_review(
                        item,
                        mapping,
                        internal_poi_id,
                        collected_at,
                    )
                    if normalized:
                        records[normalized["review_id_hash"]] = normalized
                write_jsonl(output_path, records)
                print(
                    f"{name}: page={page_index}, returned={len(items)}, "
                    f"new={len(records) - before}, saved={len(records)}, "
                    f"available={total_count}"
                )
                reached_requested_limit = (
                    not unlimited and len(records) >= args.max_items
                )
                reached_available_total = (
                    unlimited
                    and isinstance(total_count, int)
                    and page_index * request_page_size >= total_count
                )
                if (
                    not items
                    or reached_requested_limit
                    or reached_available_total
                ):
                    break
                page_index += 1
                time.sleep(max(args.delay, 0))
        except CtripAccessStopped as exc:
            failed = True
            print(f"{name}: access stopped: {exc}", file=sys.stderr)
            break
        except (
            CtripError,
            OSError,
            ValueError,
            TypeError,
            json.JSONDecodeError,
        ) as exc:
            failed = True
            print(f"{name}: stopped: {exc}", file=sys.stderr)
            continue

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
