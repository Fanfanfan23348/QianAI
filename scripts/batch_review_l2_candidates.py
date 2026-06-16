#!/usr/bin/env python3
"""Batch-review broad L2 candidates with DeepSeek and build formal L2 outputs."""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from pathlib import Path
from typing import Any

from review_poi_with_deepseek import (
    DeepSeekError,
    call_deepseek,
    load_env,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_INPUT = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "reviews"
    / "poi_l2_broad_candidates.csv"
)
DEFAULT_CACHE_DIR = (
    PROJECT_ROOT / "data" / "processed" / "deepseek_l2_reviews"
)
DEFAULT_L2_OUTPUT = PROJECT_ROOT / "data" / "processed" / "poi_l2.csv"
DEFAULT_QUEUE_OUTPUT = (
    PROJECT_ROOT / "data" / "processed" / "poi_l2_review_queue.csv"
)

SYSTEM_PROMPT = """\
你是贵阳市旅游目的地数据库审核器。只能根据输入证据判断，不得补充模型记忆中的事实。

目标：判断记录是否适合作为路线规划中的独立目的地L2。

判定原则：
- standalone：游客可把它作为一次独立到访目的地，名称和类别明确。
- sub_poi：通常属于更大景区内部的门、桥、亭、殿、观景台、单个小景观等。
- service：停车场、售票处、游客中心、酒店、餐馆、商店、交通或配套设施。
- non_tourism：普通住宅、办公、社区设施或不构成旅游目的地。
- uncertain：输入证据不足，或名称/类别疑似商业包装、重复、错误分类。
- 携程未找到是中性证据，不能据此否定。
- 携程评论通过是正向证据，但仍需判断是否独立目的地。
- 名称带父子结构、校园内部馆、小区店、服务区馆等应谨慎。
- 无法确认开放状态、票价、预约和停留时间时必须为null。

只返回JSON：
{
  "is_tourist_poi": true,
  "canonical_name": "string",
  "poi_role": "standalone|sub_poi|service|non_tourism|uncertain",
  "category_valid": true,
  "suggested_category": "string|null",
  "possible_parent_poi": "string|null",
  "opening_hours": null,
  "ticket_info": null,
  "reservation_required": null,
  "recommended_minutes": null,
  "review_reasons": ["string"],
  "confidence": 0.0,
  "requires_human_review": true
}
"""

OUTPUT_FIELDS = [
    "map_poi_id",
    "name",
    "canonical_name",
    "district",
    "category",
    "suggested_category",
    "address",
    "candidate_tier",
    "candidate_score",
    "l2_status",
    "route_eligible",
    "poi_role",
    "is_tourist_poi",
    "category_valid",
    "possible_parent_poi",
    "confidence",
    "requires_human_review",
    "review_reasons",
    "ctrip_evidence_status",
    "ctrip_review_count",
    "ctrip_average_rating",
    "ctrip_latest_review_at",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_evidence(row: dict[str, str]) -> dict[str, Any]:
    return {
        "map_poi_id": row.get("map_poi_id"),
        "name": row.get("name"),
        "district": row.get("district"),
        "address": row.get("address"),
        "amap_category": row.get("category"),
        "candidate_tier": row.get("candidate_tier"),
        "candidate_score": row.get("candidate_score"),
        "candidate_reasons": row.get("candidate_reasons"),
        "rule_requires_human_review": row.get("requires_human_review"),
        "ctrip_evidence_status": row.get("ctrip_evidence_status"),
        "ctrip_review_count": row.get("ctrip_review_count"),
        "ctrip_average_rating": row.get("ctrip_average_rating"),
        "ctrip_latest_review_at": row.get("ctrip_latest_review_at"),
    }


def load_cached(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    review = payload.get("review")
    if isinstance(review, dict):
        return payload
    return None


def output_row(
    source: dict[str, str],
    record: dict[str, Any],
    is_verified: bool,
) -> dict[str, Any]:
    review = record["review"]
    return {
        "map_poi_id": source.get("map_poi_id", ""),
        "name": source.get("name", ""),
        "canonical_name": review.get("canonical_name", ""),
        "district": source.get("district", ""),
        "category": source.get("category", ""),
        "suggested_category": review.get("suggested_category") or "",
        "address": source.get("address", ""),
        "candidate_tier": source.get("candidate_tier", ""),
        "candidate_score": source.get("candidate_score", ""),
        "l2_status": "verified" if is_verified else "provisional",
        "route_eligible": str(is_verified).lower(),
        "poi_role": review.get("poi_role", ""),
        "is_tourist_poi": str(bool(review.get("is_tourist_poi"))).lower(),
        "category_valid": str(bool(review.get("category_valid"))).lower(),
        "possible_parent_poi": review.get("possible_parent_poi") or "",
        "confidence": review.get("confidence", ""),
        "requires_human_review": str(
            bool(review.get("requires_human_review"))
        ).lower(),
        "review_reasons": "|".join(
            str(item) for item in review.get("review_reasons", [])
        ),
        "ctrip_evidence_status": source.get("ctrip_evidence_status", ""),
        "ctrip_review_count": source.get("ctrip_review_count", ""),
        "ctrip_average_rating": source.get("ctrip_average_rating", ""),
        "ctrip_latest_review_at": source.get("ctrip_latest_review_at", ""),
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--l2-output", type=Path, default=DEFAULT_L2_OUTPUT)
    parser.add_argument("--queue-output", type=Path, default=DEFAULT_QUEUE_OUTPUT)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--tier", choices=["A", "B", "C"])
    parser.add_argument("--delay", type=float, default=0.5)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--minimum-confidence", type=float, default=0.75)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    load_env(DEFAULT_ENV_PATH)
    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip()
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip()
    timeout = float(os.getenv("DEEPSEEK_TIMEOUT_SECONDS", "60"))
    if not api_key:
        raise SystemExit("DEEPSEEK_API_KEY is not configured in .env")

    candidates = read_csv(args.input)
    if args.tier:
        candidates = [
            row for row in candidates if row.get("candidate_tier") == args.tier
        ]
    if args.limit > 0:
        candidates = candidates[: args.limit]
    args.cache_dir.mkdir(parents=True, exist_ok=True)

    failures = 0
    consecutive_failures = 0
    for index, row in enumerate(candidates, start=1):
        poi_id = row["map_poi_id"]
        cache_path = args.cache_dir / f"{poi_id}.json"
        if not args.refresh:
            try:
                cached = load_cached(cache_path)
            except (OSError, json.JSONDecodeError):
                cached = None
            if cached:
                print(
                    f"[{index}/{len(candidates)}] {row['name']}: cached"
                )
                continue
        evidence = build_evidence(row)
        try:
            review, usage = call_deepseek(
                api_key=api_key,
                base_url=base_url,
                model=model,
                timeout=timeout,
                evidence=evidence,
                retries=args.retries,
                system_prompt=SYSTEM_PROMPT,
            )
            record = {
                "map_poi_id": poi_id,
                "name": row.get("name"),
                "model": model,
                "system_prompt_version": "l2-batch-v1",
                "evidence": evidence,
                "review": review,
                "usage": usage,
            }
            cache_path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print(
                f"[{index}/{len(candidates)}] {row['name']}: "
                f"{review['poi_role']} confidence={review['confidence']}"
            )
            consecutive_failures = 0
        except (DeepSeekError, OSError, ValueError, json.JSONDecodeError) as exc:
            failures += 1
            consecutive_failures += 1
            print(
                f"[{index}/{len(candidates)}] {row['name']}: failed: {exc}"
            )
            if consecutive_failures >= 3:
                print("Stopped after 3 consecutive failures.")
                break
        if index < len(candidates):
            time.sleep(max(args.delay, 0))

    all_candidates = read_csv(args.input)
    all_l2: list[dict[str, Any]] = []
    review_queue: list[dict[str, Any]] = []
    reviewed = 0
    for row in all_candidates:
        cache_path = args.cache_dir / f"{row['map_poi_id']}.json"
        try:
            record = load_cached(cache_path)
        except (OSError, json.JSONDecodeError):
            record = None
        if not record:
            continue
        reviewed += 1
        review = record["review"]
        confidence = float(review.get("confidence") or 0)
        is_formal = (
            review.get("is_tourist_poi") is True
            and review.get("poi_role") == "standalone"
            and review.get("requires_human_review") is False
            and confidence >= args.minimum_confidence
        )
        result = output_row(row, record, is_formal)
        all_l2.append(result)
        if not is_formal:
            review_queue.append(result)

    write_csv(args.l2_output, all_l2)
    write_csv(args.queue_output, review_queue)
    print(
        f"Reviewed={reviewed}, all_l2={len(all_l2)}, "
        f"verified_l2={len(all_l2) - len(review_queue)}, "
        f"review_queue={len(review_queue)}, failures={failures}"
    )
    print(f"Saved L2: {args.l2_output}")
    print(f"Saved review queue: {args.queue_output}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
