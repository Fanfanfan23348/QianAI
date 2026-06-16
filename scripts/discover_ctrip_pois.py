#!/usr/bin/env python3
"""Discover Ctrip sight IDs for offline collection targets."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
COOKIE_PATH = PROJECT_ROOT / "secrets" / "ctrip_cookies.json"
DEFAULT_TARGETS = (
    PROJECT_ROOT / "data" / "processed" / "guiyang_poi_l1.csv"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT / "data" / "processed" / "reviews" / "ctrip_poi_mapping.csv"
)
GUIYANG_SIGHT_URL = "https://you.ctrip.com/sight/guiyang33.html"

OUTPUT_FIELDS = [
    "map_poi_id",
    "name",
    "district",
    "ctrip_sight_id",
    "ctrip_url",
    "match_method",
    "match_confidence",
    "candidate_count",
    "status_reason",
    "status",
]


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


def fetch(url: str, cookies: list[dict[str, Any]], timeout: float) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "Cookie": cookie_header(cookies),
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/137.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode(
            response.headers.get_content_charset() or "utf-8",
            errors="replace",
        )


def load_targets(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def extract_sight_links(body: str) -> dict[str, str]:
    links: dict[str, str] = {}
    patterns = (
        r'https?:\\?/\\?/you\.ctrip\.com\\?/sight\\?/[^"\'<> ]+?/(?P<id>\d+)\.html',
        r'\\?/sight\\?/[^"\'<> ]+?/(?P<id>\d+)\.html',
        r'https?://you\.ctrip\.com/sight/[^"\'<> ]+?/(?P<id>\d+)\.html',
        r'/sight/[^"\'<> ]+?/(?P<id>\d+)\.html',
    )
    for pattern in patterns:
        for match in re.finditer(pattern, body, flags=re.IGNORECASE):
            if int(match.group("id")) <= 0:
                continue
            raw_url = match.group(0).replace("\\/", "/")
            url = urllib.parse.urljoin(GUIYANG_SIGHT_URL, raw_url)
            links[match.group("id")] = url
    return links


def extract_list_page_urls(body: str) -> list[str]:
    urls = {GUIYANG_SIGHT_URL}
    patterns = (
        r'https?:\\?/\\?/you\.ctrip\.com\\?/sight\\?/guiyang33\\?/[^"\'<> ]+?\.html',
        r'\\?/sight\\?/guiyang33\\?/[^"\'<> ]+?\.html',
        r'https?://you\.ctrip\.com/sight/guiyang33/[^"\'<> ]+?\.html',
        r'/sight/guiyang33/[^"\'<> ]+?\.html',
    )
    for pattern in patterns:
        for match in re.findall(pattern, body, flags=re.IGNORECASE):
            value = match.replace("\\/", "/")
            url = urllib.parse.urljoin(GUIYANG_SIGHT_URL, value)
            if re.search(r"/s\d+-p\d+\.html$", url):
                urls.add(url)
    return sorted(urls)


def candidate_near_name(
    body: str,
    name: str,
    known_links: dict[str, str],
) -> list[tuple[str, str]]:
    candidates: list[tuple[str, str]] = []
    search_values = [name, json.dumps(name, ensure_ascii=True).strip('"')]
    for search_value in search_values:
        start = 0
        while True:
            index = body.find(search_value, start)
            if index < 0:
                break
            nearby = body[max(0, index - 1800) : index + 1800]
            normalized_nearby = nearby.replace("\\/", "/")
            for sight_id, url in known_links.items():
                if (
                    int(sight_id) > 0
                    and (
                        url in normalized_nearby
                        or urllib.parse.urlparse(url).path in normalized_nearby
                    )
                    and (sight_id, url) not in candidates
                ):
                    candidates.append((sight_id, url))
            for match in re.finditer(
                r'(?:https?:\\?/\\?/you\.ctrip\.com)?\\?/sight\\?/[^"\'<> ]+?/(?P<id>\d+)\.html',
                nearby,
                flags=re.IGNORECASE,
            ):
                sight_id = match.group("id")
                if int(sight_id) <= 0:
                    continue
                url = urllib.parse.urljoin(
                    GUIYANG_SIGHT_URL,
                    match.group(0).replace("\\/", "/"),
                )
                if (sight_id, url) not in candidates:
                    candidates.append((sight_id, url))
            start = index + len(search_value)
    return candidates


def verify_candidate(
    name: str,
    sight_id: str,
    url: str,
    cookies: list[dict[str, Any]],
    timeout: float,
) -> tuple[bool, str]:
    try:
        body = fetch(url, cookies, timeout)
    except (urllib.error.URLError, TimeoutError):
        return False, "request_failed"
    if any(marker in body for marker in ("安全验证", "访问异常", "验证码")):
        return False, "blocked"
    normalized = re.sub(r"\s+", "", body)
    if name in normalized or json.dumps(name, ensure_ascii=True).strip('"') in body:
        return True, "detail_page_name_match"
    if sight_id in body:
        return False, "id_only"
    return False, "name_not_found"


def write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targets", type=Path, default=DEFAULT_TARGETS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--max-list-pages", type=int, default=100)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        cookies = load_cookies(COOKIE_PATH)
        targets = load_targets(args.targets)
        first_body = fetch(GUIYANG_SIGHT_URL, cookies, args.timeout)
    except (
        OSError,
        ValueError,
        json.JSONDecodeError,
        urllib.error.URLError,
        TimeoutError,
    ) as exc:
        print(f"Discovery failed: {exc}", file=sys.stderr)
        return 1

    if any(marker in first_body for marker in ("安全验证", "访问异常", "验证码")):
        print("Ctrip returned a verification or access-restriction page.", file=sys.stderr)
        return 2

    page_urls = extract_list_page_urls(first_body)
    if len(page_urls) == 1:
        page_urls.extend(
            f"https://you.ctrip.com/sight/guiyang33/s0-p{page}.html"
            for page in range(2, args.max_list_pages + 1)
        )
    page_urls = page_urls[: args.max_list_pages]
    page_bodies: list[str] = []
    known_links: dict[str, str] = {}
    for index, page_url in enumerate(page_urls, start=1):
        try:
            body = first_body if page_url == GUIYANG_SIGHT_URL else fetch(
                page_url, cookies, args.timeout
            )
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
            continue
        if any(marker in body for marker in ("安全验证", "访问异常", "验证码")):
            print(
                f"Ctrip blocked list page {index}; stopping pagination.",
                file=sys.stderr,
            )
            break
        page_bodies.append(body)
        known_links.update(extract_sight_links(body))
        print(f"list_page={index}, discovered_sight_links={len(known_links)}")

    rows: list[dict[str, str]] = []
    for target in targets:
        name = target["name"].strip()
        candidates: list[tuple[str, str]] = []
        for body in page_bodies:
            for candidate in candidate_near_name(body, name, known_links):
                if candidate not in candidates:
                    candidates.append(candidate)
        matched: tuple[str, str] | None = None
        match_method = ""
        for sight_id, url in candidates[:5]:
            verified, method = verify_candidate(
                name,
                sight_id,
                url,
                cookies,
                args.timeout,
            )
            if verified:
                matched = (sight_id, url)
                match_method = method
                break

        if matched:
            sight_id, url = matched
            status = "matched"
            confidence = "0.95"
            status_reason = "detail_page_name_verified"
        elif candidates:
            sight_id = ""
            url = ""
            status = "needs_review"
            confidence = "0.00"
            match_method = "candidate_not_verified"
            status_reason = "candidate_found_but_detail_name_not_verified"
        else:
            sight_id = ""
            url = ""
            status = "not_found"
            confidence = "0.00"
            match_method = "no_candidate"
            status_reason = "no_candidate_found_on_ctrip_guiyang_sight_pages"

        rows.append(
            {
                "map_poi_id": target["map_poi_id"],
                "name": name,
                "district": target["district"],
                "ctrip_sight_id": sight_id,
                "ctrip_url": url,
                "match_method": match_method,
                "match_confidence": confidence,
                "candidate_count": str(len(candidates)),
                "status_reason": status_reason,
                "status": status,
            }
        )
        print(
            f"{name}: status={status}, "
            f"ctrip_sight_id={sight_id or 'not_found'}"
        )

    write_rows(args.output, rows)
    print(f"Saved mapping: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
