#!/usr/bin/env python3
"""Probe a normal Ctrip page with local cookies without printing secrets."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
COOKIE_PATH = PROJECT_ROOT / "secrets" / "ctrip_cookies.json"

BLOCK_MARKERS = (
    "验证码",
    "安全验证",
    "访问异常",
    "操作频繁",
    "请登录",
    "登录后查看",
    "captcha",
)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title_parts: list[str] = []
        self.in_title = False
        self.links: list[tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_text: list[str] = []
        self.visible_text_parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag == "title":
            self.in_title = True
        if tag in {"script", "style", "noscript"}:
            self._ignored_depth += 1
        if tag == "a":
            attributes = dict(attrs)
            self._current_href = attributes.get("href")
            self._current_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag in {"script", "style", "noscript"} and self._ignored_depth:
            self._ignored_depth -= 1
        if tag == "a" and self._current_href:
            text = " ".join("".join(self._current_text).split())
            self.links.append((self._current_href, text))
            self._current_href = None
            self._current_text = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._ignored_depth == 0:
            self.visible_text_parts.append(data)
        if self._current_href is not None:
            self._current_text.append(data)

    @property
    def title(self) -> str:
        return " ".join("".join(self.title_parts).split())

    @property
    def visible_text(self) -> str:
        return " ".join(" ".join(self.visible_text_parts).split())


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
        name = str(cookie.get("name") or "").strip()
        value = str(cookie.get("value") or "")
        domain = str(cookie.get("domain") or "").lower()
        if name and ("ctrip.com" in domain or "trip.com" in domain):
            pairs.append(f"{name}={value}")
    if not pairs:
        raise ValueError("no Ctrip cookies found")
    return "; ".join(pairs)


def fetch(url: str, cookies: list[dict[str, Any]], timeout: float) -> tuple[str, str]:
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
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        body = response.read().decode(charset, errors="replace")
        return response.geturl(), body


def find_relevant_links(
    links: list[tuple[str, str]], keyword: str
) -> list[dict[str, str]]:
    results = []
    seen: set[str] = set()
    for href, text in links:
        if keyword not in text and keyword not in urllib.parse.unquote(href):
            continue
        absolute = urllib.parse.urljoin("https://you.ctrip.com/", href)
        if absolute in seen:
            continue
        seen.add(absolute)
        results.append({"url": absolute, "text": text[:100]})
    return results[:10]


def find_embedded_sight_links(body: str, keyword: str) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()
    patterns = (
        r'https?:\\?/\\?/you\.ctrip\.com\\?/sight\\?/[^"\'<> ]+?\.html',
        r'\\?/sight\\?/[^"\'<> ]+?\.html',
    )
    for pattern in patterns:
        for match in re.findall(pattern, body, flags=re.IGNORECASE):
            value = match.replace("\\/", "/")
            absolute = urllib.parse.urljoin("https://you.ctrip.com/", value)
            if absolute in seen:
                continue
            seen.add(absolute)
            nearby_start = max(0, body.find(match) - 300)
            nearby_end = min(len(body), body.find(match) + len(match) + 300)
            nearby = body[nearby_start:nearby_end]
            candidates.append(
                {
                    "url": absolute,
                    "keyword_nearby": keyword in nearby,
                }
            )
    candidates.sort(key=lambda item: not item["keyword_nearby"])
    return candidates[:10]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keyword", default="甲秀楼")
    parser.add_argument("--timeout", type=float, default=30)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    query = urllib.parse.quote(args.keyword)
    urls = [
        f"https://you.ctrip.com/globalsearch/?keyword={query}",
    ]
    try:
        cookies = load_cookies(COOKIE_PATH)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Cookie error: {exc}", file=sys.stderr)
        return 1

    for url in urls:
        try:
            final_url, body = fetch(url, cookies, args.timeout)
        except urllib.error.HTTPError as exc:
            print(f"HTTP {exc.code}: {url}")
            continue
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"Request failed: {exc}")
            continue

        parser = PageParser()
        parser.feed(body)
        lower_visible_text = parser.visible_text.lower()
        markers = [
            marker for marker in BLOCK_MARKERS if marker.lower() in lower_visible_text
        ]
        relevant_links = find_relevant_links(parser.links, args.keyword)
        embedded_links = find_embedded_sight_links(body, args.keyword)
        result = {
            "requested_url": url,
            "final_url": final_url,
            "status": "blocked" if markers else "ok",
            "title": parser.title,
            "html_bytes": len(body.encode("utf-8")),
            "block_markers": markers,
            "keyword_present": args.keyword in parser.visible_text,
            "relevant_links": relevant_links,
            "embedded_sight_links": embedded_links,
            "script_count": len(re.findall(r"<script\b", body, flags=re.IGNORECASE)),
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if markers:
            return 2
        if (
            args.keyword in parser.visible_text
            or relevant_links
            or embedded_links
        ):
            return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
