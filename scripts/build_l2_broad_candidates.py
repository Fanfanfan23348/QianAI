#!/usr/bin/env python3
"""Build a broad, explainable L2 candidate pool from L1 and Ctrip evidence."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_L1 = PROJECT_ROOT / "data" / "processed" / "guiyang_poi_l1.csv"
DEFAULT_METRICS = (
    PROJECT_ROOT / "data" / "processed" / "reviews" / "ctrip_l1_metrics.csv"
)
DEFAULT_OUTPUT = (
    PROJECT_ROOT / "data" / "processed" / "reviews" / "poi_l2_broad_candidates.csv"
)

OUTPUT_FIELDS = [
    "map_poi_id",
    "name",
    "district",
    "category",
    "address",
    "candidate_tier",
    "candidate_score",
    "candidate_reasons",
    "requires_human_review",
    "ctrip_evidence_status",
    "ctrip_review_count",
    "ctrip_average_rating",
    "ctrip_latest_review_at",
]

CATEGORY_SCORES = [
    ("国家级景点", 45, "national_scenic_category"),
    ("博物馆;博物馆", 38, "museum_category"),
    ("纪念馆", 36, "memorial_category"),
    ("动物园", 36, "zoo_category"),
    ("植物园", 34, "botanical_garden_category"),
    ("科技馆", 32, "science_museum_category"),
    ("美术馆", 30, "art_museum_category"),
    ("游乐场", 28, "amusement_category"),
    ("水上活动中心", 25, "water_activity_category"),
    ("度假村", 22, "resort_category"),
    ("寺庙道观", 16, "temple_category"),
    ("教堂", 14, "church_category"),
    ("观景点", 10, "viewpoint_category"),
    ("公园广场;公园", 15, "park_category"),
    ("旅游景点", 8, "tourist_attraction_category"),
    ("风景名胜;风景名胜;风景名胜", 12, "scenic_category"),
]

NAME_SCORES = [
    ("国家", 12, "national_name"),
    ("景区", 20, "scenic_area_name"),
    ("风景区", 20, "scenic_area_name"),
    ("旅游度假区", 20, "tourism_resort_name"),
    ("古镇", 18, "ancient_town_name"),
    ("古寨", 18, "ancient_village_name"),
    ("博物馆", 18, "museum_name"),
    ("纪念馆", 18, "memorial_name"),
    ("科技馆", 16, "science_museum_name"),
    ("美术馆", 14, "art_museum_name"),
    ("动物园", 18, "zoo_name"),
    ("植物园", 18, "botanical_garden_name"),
    ("森林公园", 18, "forest_park_name"),
    ("湿地公园", 16, "wetland_park_name"),
    ("峡谷", 16, "canyon_name"),
    ("天坑", 16, "sinkhole_name"),
    ("溶洞", 15, "cave_name"),
    ("温泉", 14, "hot_spring_name"),
    ("乐园", 14, "amusement_name"),
    ("遗址", 14, "heritage_site_name"),
    ("故居", 14, "former_residence_name"),
    ("公园", 10, "park_name"),
    ("瀑布", 10, "waterfall_name"),
    ("花海", 10, "flower_field_name"),
    ("古道", 8, "ancient_trail_name"),
    ("寺", 6, "temple_name"),
    ("祠", 6, "shrine_name"),
    ("阁", 5, "pavilion_name"),
    ("楼", 5, "tower_name"),
]

HARD_EXCLUDE_TERMS = [
    "停车场",
    "停车区",
    "售票处",
    "售票点",
    "游客中心",
    "服务中心",
    "卫生间",
    "厕所",
    "出入口",
    "入口",
    "出口",
    "办公室",
    "管理处",
    "住宅",
    "小区",
    "社区服务",
]

SUB_POI_TERMS = [
    "观景平台",
    "观景台",
    "大雄宝殿",
    "长廊",
    "步道",
    "栈道",
    "牌坊",
    "雕塑",
    "凉亭",
    "水洞",
]

GENERIC_TERMS = [
    "社区公园",
    "文化广场",
    "休闲广场",
    "市民广场",
    "行政中心广场",
]

CATEGORY_NAME_REQUIREMENTS = {
    "museum_category": ("博物馆",),
    "memorial_category": ("纪念馆",),
    "zoo_category": ("动物园", "野生动物"),
    "botanical_garden_category": ("植物园",),
    "science_museum_category": ("科技馆",),
    "art_museum_category": ("美术馆", "艺术馆"),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def score_l1(row: dict[str, str]) -> tuple[int, list[str], bool]:
    name = row.get("name", "")
    category = row.get("category", "")
    score = 0
    reasons: list[str] = []
    requires_review = False

    category_matches = [
        (points, reason)
        for marker, points, reason in CATEGORY_SCORES
        if marker in category
        and (
            reason not in CATEGORY_NAME_REQUIREMENTS
            or any(
                term in name
                for term in CATEGORY_NAME_REQUIREMENTS[reason]
            )
        )
    ]
    if category_matches:
        points, reason = max(category_matches)
        score += points
        reasons.append(reason)
    for marker, points, reason in NAME_SCORES:
        if marker in name:
            score += points
            reasons.append(reason)

    if any(term in name for term in HARD_EXCLUDE_TERMS):
        return -100, ["service_or_access_facility"], True
    if row.get("is_service_poi", "").lower() == "true":
        return -100, ["service_poi_flag"], True
    if any(term in name for term in SUB_POI_TERMS):
        score -= 30
        reasons.append("possible_sub_poi")
        requires_review = True
    if any(term in name for term in GENERIC_TERMS):
        score -= 25
        reasons.append("generic_local_place")
        requires_review = True
    if "-" in name:
        score -= 18
        reasons.append("parent_child_name_pattern")
        requires_review = True
    if not row.get("address"):
        score -= 5
        reasons.append("missing_address")
        requires_review = True

    return score, reasons, requires_review


def float_value(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--l1", type=Path, default=DEFAULT_L1)
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--minimum-score", type=int, default=28)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    l1_rows = read_csv(args.l1)
    metrics = {
        row["map_poi_id"]: row
        for row in read_csv(args.metrics)
        if row.get("map_poi_id")
    }
    output_rows: list[dict[str, Any]] = []

    for poi in l1_rows:
        metric = metrics.get(poi.get("map_poi_id", ""), {})
        score, reasons, requires_review = score_l1(poi)
        ctrip_status = metric.get("l2_evidence_status", "")

        if ctrip_status == "l2_candidate":
            score += 50
            reasons.append("ctrip_evidence_passed")
            tier = "A"
            requires_review = False
        elif score >= 45:
            tier = "B"
        elif score >= args.minimum_score:
            tier = "C"
            requires_review = True
        else:
            continue

        if ctrip_status == "needs_review":
            reasons.append("ctrip_mapping_requires_review")
            requires_review = True
        elif ctrip_status == "platform_not_found":
            reasons.append("ctrip_not_found_neutral")

        output_rows.append(
            {
                "map_poi_id": poi.get("map_poi_id", ""),
                "name": poi.get("name", ""),
                "district": poi.get("district", ""),
                "category": poi.get("category", ""),
                "address": poi.get("address", ""),
                "candidate_tier": tier,
                "candidate_score": score,
                "candidate_reasons": "|".join(dict.fromkeys(reasons)),
                "requires_human_review": str(requires_review).lower(),
                "ctrip_evidence_status": ctrip_status,
                "ctrip_review_count": metric.get("unique_review_count", "0"),
                "ctrip_average_rating": metric.get("average_rating", ""),
                "ctrip_latest_review_at": metric.get("latest_review_at", ""),
            }
        )

    output_rows.sort(
        key=lambda row: (
            row["candidate_tier"],
            -int(row["candidate_score"]),
            row["district"],
            row["name"],
        )
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(output_rows)

    tier_counts: dict[str, int] = {}
    for row in output_rows:
        tier = str(row["candidate_tier"])
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
    print(f"Saved broad candidates: {args.output}")
    print(f"Total: {len(output_rows)}")
    for tier in sorted(tier_counts):
        print(f"Tier {tier}: {tier_counts[tier]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
