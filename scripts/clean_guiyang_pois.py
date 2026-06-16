#!/usr/bin/env python3
"""Classify raw AMap candidates into accepted, review, and rejected POI sets."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = (
    PROJECT_ROOT / "data" / "processed" / "guiyang_poi_catalog_compact.csv"
)
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw" / "amap"

csv.field_size_limit(10 * 1024 * 1024)

PLANNING_ZONES = {
    "南明区": "中心城区",
    "云岩区": "中心城区",
    "花溪区": "花溪-青岩",
    "乌当区": "乌当-开阳-息烽",
    "白云区": "观山湖-白云",
    "观山湖区": "观山湖-白云",
    "开阳县": "乌当-开阳-息烽",
    "息烽县": "乌当-开阳-息烽",
    "修文县": "清镇-修文",
    "清镇市": "清镇-修文",
}

STRONG_INCLUDE_CATEGORY = (
    "风景名胜;",
    "科教文化服务;博物馆;",
    "科教文化服务;美术馆;",
    "科教文化服务;科技馆;",
    "科教文化服务;文化宫;",
    "体育休闲服务;度假疗养场所;度假村",
)

INCLUDE_NAME_WORDS = (
    "景区",
    "风景区",
    "旅游区",
    "度假区",
    "公园",
    "博物馆",
    "纪念馆",
    "美术馆",
    "科技馆",
    "文化馆",
    "古镇",
    "古村",
    "古寨",
    "遗址",
    "故居",
    "寺",
    "庙",
    "教堂",
    "湿地",
    "峡谷",
    "瀑布",
    "溶洞",
    "温泉",
    "动物园",
    "植物园",
    "游乐园",
    "主题乐园",
    "文化园",
)

STRONG_EXCLUDE_CATEGORY = (
    "住宿服务;",
    "餐饮服务;",
    "购物服务;",
    "汽车服务;",
    "汽车销售;",
    "汽车维修;",
    "交通设施服务;",
    "道路附属设施;",
    "地名地址信息;交通地名;",
    "生活服务;售票处;",
    "生活服务;信息咨询中心;",
    "商务住宅;楼宇;",
    "商务住宅;产业园区;",
    "公司企业;",
    "金融保险服务;",
    "医疗保健服务;",
    "政府机构及社会团体;",
)

EXCLUDE_NAME_WORDS = (
    "售票处",
    "游客中心",
    "服务中心",
    "停车场",
    "卫生间",
    "公厕",
    "出入口",
    "入口",
    "出口",
    "公交站",
    "地铁站",
    "收费站",
    "便利店",
    "酒店",
    "宾馆",
    "民宿",
    "饭店",
    "餐厅",
    "公司",
    "有限公司",
    "管理处",
    "派出所",
    "卫生院",
    "售楼部",
)

AMBIGUOUS_CATEGORY = (
    "地名地址信息;自然地名;",
    "体育休闲服务;休闲场所;",
    "科教文化服务;科教文化场所;",
    "风景名胜;公园广场;城市广场",
)

OUTPUT_FIELDS = [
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
    "cleaning_decision",
    "cleaning_reason",
]


def contains_any(value: str, words: Iterable[str]) -> bool:
    return any(word in value for word in words)


def starts_with_any(value: str, prefixes: Iterable[str]) -> bool:
    return any(value.startswith(prefix) for prefix in prefixes)


def classify(row: dict[str, str]) -> tuple[str, str]:
    name = row.get("name", "").strip()
    category = row.get("category", "").strip()

    if not name or not row.get("longitude") or not row.get("latitude"):
        return "review", "missing_name_or_location"

    if contains_any(name, EXCLUDE_NAME_WORDS):
        return "reject", "excluded_name"

    if starts_with_any(category, STRONG_EXCLUDE_CATEGORY):
        return "reject", "excluded_category"

    if starts_with_any(category, STRONG_INCLUDE_CATEGORY):
        return "accept", "tourism_category"

    if contains_any(name, INCLUDE_NAME_WORDS):
        return "accept", "tourism_name"

    if starts_with_any(category, AMBIGUOUS_CATEGORY):
        return "review", "ambiguous_category"

    return "review", "insufficient_evidence"


def load_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    for row in rows:
        notes = {
            note.strip()
            for note in row.get("notes", "").split(" | ")
            if note.strip()
        }
        row["notes"] = " | ".join(sorted(notes))
    return rows


def write_rows(
    path: Path,
    rows: list[dict[str, str]],
    fieldnames: list[str] = OUTPUT_FIELDS,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def audit_raw_pages(raw_dir: Path) -> dict[str, object]:
    pattern = re.compile(
        r"^(?P<adcode>\d{6})__(?P<category>.+?)__(?P<keyword>.+?)__page_(?P<page>\d{3})\.json$"
    )
    query_pages: dict[tuple[str, str, str], list[tuple[int, int]]] = {}
    malformed_files: list[str] = []

    for path in raw_dir.glob("*.json"):
        match = pattern.match(path.name)
        if not match:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            count = len(payload.get("pois") or [])
        except (OSError, json.JSONDecodeError, TypeError):
            malformed_files.append(path.name)
            continue
        key = (
            match.group("adcode"),
            match.group("category"),
            match.group("keyword"),
        )
        query_pages.setdefault(key, []).append((int(match.group("page")), count))

    saturated = []
    incomplete = []
    for (adcode, category, keyword), pages in sorted(query_pages.items()):
        pages.sort()
        page_numbers = [page for page, _ in pages]
        max_page, last_count = pages[-1]
        missing_pages = [
            page
            for page in range(1, max_page + 1)
            if page not in set(page_numbers)
        ]
        if missing_pages:
            incomplete.append(
                {
                    "adcode": adcode,
                    "category": category,
                    "keyword": keyword,
                    "missing_pages": missing_pages,
                }
            )
        if max_page >= 10 and last_count >= 20:
            saturated.append(
                {
                    "adcode": adcode,
                    "category": category,
                    "keyword": keyword,
                    "max_page": max_page,
                    "last_page_results": last_count,
                }
            )

    return {
        "raw_page_count": sum(len(pages) for pages in query_pages.values()),
        "query_count": len(query_pages),
        "saturated_queries": saturated,
        "incomplete_queries": incomplete,
        "malformed_files": malformed_files,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = load_rows(args.input)
    buckets: dict[str, list[dict[str, str]]] = {
        "accept": [],
        "review": [],
        "reject": [],
    }
    reason_counts: Counter[str] = Counter()

    for row in rows:
        decision, reason = classify(row)
        row["planning_zone"] = PLANNING_ZONES.get(row.get("district", ""), "")
        row["verification_level"] = "L1" if decision == "accept" else "L0"
        row["cleaning_decision"] = decision
        row["cleaning_reason"] = reason
        buckets[decision].append(row)
        reason_counts[f"{decision}:{reason}"] += 1

    compact_catalog_path = args.output_dir / "guiyang_poi_catalog_compact.csv"
    write_rows(
        compact_catalog_path,
        rows,
        fieldnames=[field for field in OUTPUT_FIELDS if not field.startswith("cleaning_")],
    )
    write_rows(args.output_dir / "guiyang_poi_l1.csv", buckets["accept"])
    write_rows(args.output_dir / "guiyang_poi_review.csv", buckets["review"])
    write_rows(args.output_dir / "guiyang_poi_rejected.csv", buckets["reject"])

    audit = audit_raw_pages(args.raw_dir)
    report = {
        "input_rows": len(rows),
        "accepted_l1": len(buckets["accept"]),
        "manual_review": len(buckets["review"]),
        "rejected": len(buckets["reject"]),
        "compact_catalog": str(compact_catalog_path),
        "decision_reasons": dict(sorted(reason_counts.items())),
        "districts": dict(sorted(Counter(row["district"] for row in rows).items())),
        **audit,
    }
    report_path = args.output_dir / "guiyang_collection_audit.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(
        f"Completed: input={len(rows)}, accepted={len(buckets['accept'])}, "
        f"review={len(buckets['review'])}, rejected={len(buckets['reject'])}"
    )
    print(
        f"Coverage audit: queries={audit['query_count']}, "
        f"saturated={len(audit['saturated_queries'])}, "
        f"incomplete={len(audit['incomplete_queries'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
