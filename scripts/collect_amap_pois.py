#!/usr/bin/env python3
"""Collect Guiyang tourism POIs from AMap Place Search 2.0."""

from __future__ import annotations

import argparse
import csv
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw" / "amap"
DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "processed" / "guiyang_poi_catalog_compact.csv"
)

DISTRICTS = {
    "南明区": "520102",
    "云岩区": "520103",
    "花溪区": "520111",
    "乌当区": "520112",
    "白云区": "520113",
    "观山湖区": "520115",
    "开阳县": "520121",
    "息烽县": "520122",
    "修文县": "520123",
    "清镇市": "520181",
}

CATEGORY_KEYWORDS = {
    "scenic_area": ["景区", "风景区", "旅游区", "度假区"],
    "museum": ["博物馆", "纪念馆", "美术馆", "科技馆", "文化馆"],
    "park": ["公园", "湿地公园", "森林公园", "植物园"],
    "heritage": ["古镇", "古村", "古建筑", "文物古迹", "历史建筑"],
    "natural": ["山", "湖", "峡谷", "瀑布", "洞穴", "温泉"],
    "rural_tourism": ["乡村旅游", "农业观光", "民族村寨"],
    "cultural_tourism": ["文旅街区", "非遗", "夜游", "文化园"],
    "family": ["动物园", "游乐园", "亲子乐园", "主题乐园"],
}

CATALOG_FIELDS = [
    "source_record_id",
    "source_type",
    "source_url",
    "collected_at",
    "map_poi_id",
    "name",
    "aliases",
    "poi_kind",
    "category",
    "district",
    "address",
    "longitude",
    "latitude",
    "planning_zone",
    "verification_level",
    "duplicate_group_id",
    "parent_poi_id",
    "is_service_poi",
    "is_active",
    "official_status",
    "last_verified_at",
    "notes",
]


class AMapError(RuntimeError):
    pass


@dataclass(frozen=True)
class Query:
    district_name: str
    district_adcode: str
    category: str
    keyword: str


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip())


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_component(value: str) -> str:
    return "".join(char if char.isalnum() or char in "-_" else "_" for char in value)


class AMapClient:
    def __init__(
        self,
        key: str,
        base_url: str,
        timeout: float = 30.0,
        retries: int = 3,
        retry_backoff: float = 1.0,
    ) -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries
        self.retry_backoff = retry_backoff

    def search_places(
        self,
        query: Query,
        page_num: int = 1,
        page_size: int = 20,
    ) -> tuple[dict[str, Any], str]:
        params = {
            "key": self.key,
            "keywords": query.keyword,
            "region": query.district_adcode,
            "city_limit": "true",
            "page_size": str(page_size),
            "page_num": str(page_num),
            "show_fields": "business",
        }
        url = f"{self.base_url}/v5/place/text?{urllib.parse.urlencode(params)}"
        public_url = f"{self.base_url}/v5/place/text?" + urllib.parse.urlencode(
            {**params, "key": "***"}
        )
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "QianTour-AI/0.1 POI collector"},
        )
        payload: dict[str, Any] | None = None
        last_error: Exception | None = None
        for attempt in range(1, self.retries + 2):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except (
                urllib.error.URLError,
                TimeoutError,
                socket.timeout,
                json.JSONDecodeError,
            ) as exc:
                last_error = exc
                if attempt > self.retries:
                    break
                wait_seconds = self.retry_backoff * (2 ** (attempt - 1))
                print(
                    f"Request failed, retrying in {wait_seconds:.1f}s "
                    f"({attempt}/{self.retries}): {exc}",
                    file=sys.stderr,
                )
                time.sleep(wait_seconds)

        if payload is None:
            raise AMapError(
                f"AMap request failed after {self.retries + 1} attempts: {last_error}"
            ) from last_error

        if str(payload.get("status")) != "1":
            info = payload.get("info", "unknown error")
            infocode = payload.get("infocode", "unknown")
            raise AMapError(f"AMap rejected request: {info} ({infocode})")
        return payload, public_url


def iter_queries(
    district: str | None,
    category: str | None,
    keyword: str | None,
    collect_all: bool,
) -> Iterable[Query]:
    if keyword:
        district_name = district or "南明区"
        yield Query(
            district_name,
            DISTRICTS[district_name],
            category or "custom",
            keyword,
        )
        return

    if not collect_all:
        yield Query("南明区", DISTRICTS["南明区"], "scenic_area", "景区")
        return

    district_items = (
        [(district, DISTRICTS[district])] if district else list(DISTRICTS.items())
    )
    category_items = (
        [(category, CATEGORY_KEYWORDS[category])]
        if category
        else list(CATEGORY_KEYWORDS.items())
    )
    for district_name, district_adcode in district_items:
        for category_name, keywords in category_items:
            for current_keyword in keywords:
                yield Query(
                    district_name,
                    district_adcode,
                    category_name,
                    current_keyword,
                )


def extract_location(poi: dict[str, Any]) -> tuple[str, str]:
    location = poi.get("location")
    if not isinstance(location, str) or "," not in location:
        return "", ""
    longitude, latitude = location.split(",", 1)
    return longitude.strip(), latitude.strip()


def normalize_poi(
    poi: dict[str, Any],
    query: Query,
    source_url: str,
    collected_at: str,
) -> dict[str, str]:
    longitude, latitude = extract_location(poi)
    poi_id = str(poi.get("id") or "")
    types = str(poi.get("type") or "")
    return {
        "source_record_id": f"amap:{poi_id}" if poi_id else "",
        "source_type": "amap_place_search_v2",
        "source_url": source_url,
        "collected_at": collected_at,
        "map_poi_id": poi_id,
        "name": str(poi.get("name") or ""),
        "aliases": "",
        "poi_kind": "tourism",
        "category": types or query.category,
        "district": str(poi.get("district") or query.district_name),
        "address": str(poi.get("address") or ""),
        "longitude": longitude,
        "latitude": latitude,
        "planning_zone": "",
        "verification_level": "L0",
        "duplicate_group_id": "",
        "parent_poi_id": "",
        "is_service_poi": "false",
        "is_active": "true",
        "official_status": "unverified",
        "last_verified_at": "",
        "notes": f"query={query.keyword}; category={query.category}",
    }


def deduplicate(rows: Iterable[dict[str, str]]) -> list[dict[str, str]]:
    unique: dict[str, dict[str, str]] = {}
    for row in rows:
        key = row["map_poi_id"]
        if not key:
            key = "|".join(
                [
                    row["name"].strip().casefold(),
                    row["longitude"],
                    row["latitude"],
                ]
            )
        existing = unique.get(key)
        if existing is None:
            unique[key] = row
            continue
        notes = {
            note.strip()
            for value in (existing["notes"], row["notes"])
            for note in value.split(" | ")
            if note.strip()
        }
        existing["notes"] = " | ".join(sorted(notes))
    return sorted(unique.values(), key=lambda row: (row["district"], row["name"]))


def write_raw(
    raw_dir: Path,
    query: Query,
    page_num: int,
    payload: dict[str, Any],
) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    filename = "__".join(
        [
            safe_component(query.district_adcode),
            safe_component(query.category),
            safe_component(query.keyword),
            f"page_{page_num:03d}.json",
        ]
    )
    (raw_dir / filename).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def raw_path(raw_dir: Path, query: Query, page_num: int) -> Path:
    filename = "__".join(
        [
            safe_component(query.district_adcode),
            safe_component(query.category),
            safe_component(query.keyword),
            f"page_{page_num:03d}.json",
        ]
    )
    return raw_dir / filename


def read_raw(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AMapError(f"Cannot read cached response {path}: {exc}") from exc
    if str(payload.get("status")) != "1":
        raise AMapError(f"Cached response is not successful: {path}")
    return payload


def build_public_url(
    base_url: str,
    query: Query,
    page_num: int,
    page_size: int,
) -> str:
    params = {
        "key": "***",
        "keywords": query.keyword,
        "region": query.district_adcode,
        "city_limit": "true",
        "page_size": str(page_size),
        "page_num": str(page_num),
        "show_fields": "business",
    }
    return f"{base_url.rstrip('/')}/v5/place/text?{urllib.parse.urlencode(params)}"


def read_catalog(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return [
                {field: str(row.get(field) or "") for field in CATALOG_FIELDS}
                for row in csv.DictReader(handle)
            ]
    except OSError as exc:
        raise AMapError(f"Cannot read existing catalog {path}: {exc}") from exc


def write_catalog(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CATALOG_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect and normalize Guiyang tourism POIs from AMap."
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run every configured district/category query. Default is one probe query.",
    )
    parser.add_argument("--district", choices=sorted(DISTRICTS))
    parser.add_argument("--category", choices=sorted(CATEGORY_KEYWORDS))
    parser.add_argument("--keyword", help="Use one custom keyword.")
    parser.add_argument("--max-pages", type=int, default=1)
    parser.add_argument("--page-size", type=int, default=20)
    parser.add_argument("--delay", type=float, default=0.25)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--retry-backoff", type=float, default=1.0)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--no-raw", action="store_true")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Ignore cached raw pages and request them again.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.max_pages < 1:
        raise SystemExit("--max-pages must be at least 1")
    if not 1 <= args.page_size <= 25:
        raise SystemExit("--page-size must be between 1 and 25")
    if args.timeout <= 0:
        raise SystemExit("--timeout must be greater than 0")
    if args.retries < 0:
        raise SystemExit("--retries cannot be negative")

    load_env(DEFAULT_ENV_PATH)
    key = os.getenv("AMAP_WEB_SERVICE_KEY", "").strip()
    base_url = os.getenv(
        "AMAP_WEB_SERVICE_BASE_URL", "https://restapi.amap.com"
    ).strip()
    if not key:
        raise SystemExit("AMAP_WEB_SERVICE_KEY is not configured in .env")

    client = AMapClient(
        key=key,
        base_url=base_url,
        timeout=args.timeout,
        retries=args.retries,
        retry_backoff=args.retry_backoff,
    )
    rows = read_catalog(args.output)
    request_count = 0
    cached_page_count = 0

    try:
        for query in iter_queries(
            args.district,
            args.category,
            args.keyword,
            args.all,
        ):
            for page_num in range(1, args.max_pages + 1):
                cached_path = raw_path(args.raw_dir, query, page_num)
                if cached_path.exists() and not args.refresh:
                    payload = read_raw(cached_path)
                    source_url = build_public_url(
                        base_url,
                        query,
                        page_num,
                        args.page_size,
                    )
                    cached_page_count += 1
                    source_label = "cache"
                else:
                    payload, source_url = client.search_places(
                        query,
                        page_num=page_num,
                        page_size=args.page_size,
                    )
                    request_count += 1
                    source_label = "api"
                collected_at = utc_now()
                if not args.no_raw and source_label == "api":
                    write_raw(args.raw_dir, query, page_num, payload)

                pois = payload.get("pois") or []
                if not isinstance(pois, list):
                    raise AMapError("AMap response field 'pois' is not a list")
                rows.extend(
                    normalize_poi(poi, query, source_url, collected_at)
                    for poi in pois
                    if isinstance(poi, dict)
                )
                print(
                    f"{query.district_name}/{query.keyword}: "
                    f"page={page_num}, results={len(pois)}, source={source_label}"
                )
                write_catalog(args.output, deduplicate(rows))
                if len(pois) < args.page_size:
                    break
                time.sleep(max(args.delay, 0))
    except AMapError as exc:
        write_catalog(args.output, deduplicate(rows))
        print(str(exc), file=sys.stderr)
        print(
            f"Checkpoint saved: rows={len(deduplicate(rows))}, "
            f"output={args.output}. Run the same command to resume.",
            file=sys.stderr,
        )
        return 1

    unique_rows = deduplicate(rows)
    write_catalog(args.output, unique_rows)
    print(
        f"Completed: requests={request_count}, cached_pages={cached_page_count}, "
        f"raw_rows={len(rows)}, "
        f"unique_rows={len(unique_rows)}, output={args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
