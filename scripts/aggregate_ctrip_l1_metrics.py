#!/usr/bin/env python3
"""Aggregate Ctrip review metrics and create a conservative L1-to-L2 shortlist."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_L1 = PROJECT_ROOT / "data" / "processed" / "guiyang_poi_l1.csv"
DEFAULT_MAPPING = (
    PROJECT_ROOT / "data" / "processed" / "reviews" / "ctrip_poi_mapping.csv"
)
DEFAULT_REVIEWS = PROJECT_ROOT / "data" / "raw" / "reviews" / "ctrip"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "reviews"
ALLOWED_CTRIP_DESTINATIONS = {
    "guiyang33",
    "kaiyang2342",
    "qingzhen1782",
    "xiuwen2347",
}

METRIC_FIELDS = [
    "map_poi_id",
    "name",
    "district",
    "category",
    "address",
    "ctrip_mapping_status",
    "ctrip_sight_id",
    "ctrip_source_poi_id",
    "ctrip_url",
    "ctrip_destination",
    "ctrip_destination_allowed",
    "ctrip_match_confidence",
    "mapping_duplicate_count",
    "source_poi_collision_count",
    "collected_review_count",
    "unique_review_count",
    "invalid_json_count",
    "nonempty_text_count",
    "short_text_count",
    "average_text_length",
    "rated_review_count",
    "average_rating",
    "earliest_review_at",
    "latest_review_at",
    "recent_review_count",
    "has_recent_review",
    "l2_evidence_status",
    "l2_evidence_reasons",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def parse_datetime(value: Any) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def load_review_file(path: Path) -> tuple[list[dict[str, Any]], int]:
    rows: list[dict[str, Any]] = []
    invalid = 0
    if not path.exists():
        return rows, invalid
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                invalid += 1
                continue
            if isinstance(payload, dict):
                rows.append(payload)
            else:
                invalid += 1
    return rows, invalid


def rounded_mean(values: list[float], digits: int = 2) -> str:
    if not values:
        return ""
    return str(round(statistics.fmean(values), digits))


def ctrip_destination(url: str) -> str:
    parts = [part for part in urlparse(url).path.split("/") if part]
    if len(parts) >= 2 and parts[0] == "sight":
        return parts[1]
    return ""


def classify(
    mapping_status: str,
    match_confidence: float,
    destination_allowed: bool,
    mapping_duplicate_count: int,
    source_collision_count: int,
    collected_count: int,
    unique_count: int,
    nonempty_count: int,
    invalid_count: int,
    has_recent: bool,
    minimum_reviews: int,
    minimum_confidence: float,
    require_recent: bool,
) -> tuple[str, list[str]]:
    reasons: list[str] = []
    if mapping_status == "not_found":
        return "platform_not_found", ["ctrip_not_found"]
    if mapping_status == "needs_review":
        return "needs_review", ["mapping_needs_review"]
    if mapping_status != "matched":
        return "pending_mapping", ["mapping_not_completed"]
    if match_confidence < minimum_confidence:
        reasons.append("low_match_confidence")
    if not destination_allowed:
        reasons.append("unexpected_ctrip_destination")
    if mapping_duplicate_count > 1:
        reasons.append("duplicate_ctrip_sight_mapping")
    if source_collision_count > 1:
        reasons.append("source_poi_shared_by_multiple_l1_pois")
    if invalid_count:
        reasons.append("invalid_json_records")
    if collected_count == 0:
        reasons.append("not_collected")
    if unique_count < minimum_reviews:
        reasons.append("insufficient_unique_reviews")
    if nonempty_count < minimum_reviews:
        reasons.append("insufficient_nonempty_reviews")
    if require_recent and not has_recent:
        reasons.append("no_recent_review")

    review_reasons = {
        "low_match_confidence",
        "unexpected_ctrip_destination",
        "duplicate_ctrip_sight_mapping",
        "source_poi_shared_by_multiple_l1_pois",
        "invalid_json_records",
    }
    if review_reasons.intersection(reasons):
        return "needs_review", reasons
    if "not_collected" in reasons:
        return "pending_collection", reasons
    if reasons:
        return "insufficient_evidence", reasons
    return "l2_candidate", ["ctrip_evidence_passed"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--l1", type=Path, default=DEFAULT_L1)
    parser.add_argument("--mapping", type=Path, default=DEFAULT_MAPPING)
    parser.add_argument("--reviews-dir", type=Path, default=DEFAULT_REVIEWS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--minimum-reviews", type=int, default=10)
    parser.add_argument("--minimum-confidence", type=float, default=0.85)
    parser.add_argument("--recent-months", type=int, default=12)
    parser.add_argument(
        "--allow-no-recent-review",
        action="store_true",
        help="Do not require a review within the recent-month cutoff.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.minimum_reviews < 1:
        raise SystemExit("--minimum-reviews must be at least 1")
    if not 0 <= args.minimum_confidence <= 1:
        raise SystemExit("--minimum-confidence must be between 0 and 1")
    if args.recent_months < 1:
        raise SystemExit("--recent-months must be at least 1")

    l1_rows = read_csv(args.l1)
    mapping_rows = read_csv(args.mapping)
    mapping_by_id = {row.get("map_poi_id", ""): row for row in mapping_rows}
    sight_counts = Counter(
        row.get("ctrip_sight_id", "")
        for row in mapping_rows
        if row.get("status") == "matched" and row.get("ctrip_sight_id")
    )

    file_data: dict[str, tuple[list[dict[str, Any]], int]] = {}
    source_to_map_ids: dict[str, set[str]] = defaultdict(set)
    for path in args.reviews_dir.glob("*.jsonl"):
        rows, invalid = load_review_file(path)
        file_data[path.stem] = (rows, invalid)
        for row in rows:
            source_id = str(row.get("source_poi_id") or "")
            map_poi_id = str(row.get("map_poi_id") or path.stem)
            if source_id:
                source_to_map_ids[source_id].add(map_poi_id)

    now = datetime.now(timezone.utc)
    recent_cutoff = now - timedelta(days=round(args.recent_months * 30.4375))
    output_rows: list[dict[str, Any]] = []

    for poi in l1_rows:
        map_poi_id = poi.get("map_poi_id", "")
        mapping = mapping_by_id.get(map_poi_id, {})
        reviews, invalid_count = file_data.get(map_poi_id, ([], 0))
        hashes = [
            str(row.get("review_id_hash"))
            for row in reviews
            if row.get("review_id_hash")
        ]
        texts = [str(row.get("text") or "").strip() for row in reviews]
        nonempty_texts = [text for text in texts if text]
        ratings = [
            float(row["rating"])
            for row in reviews
            if isinstance(row.get("rating"), (int, float))
        ]
        dates = [
            parsed
            for parsed in (parse_datetime(row.get("published_at")) for row in reviews)
            if parsed is not None
        ]
        recent_count = sum(date >= recent_cutoff for date in dates)
        source_ids = {
            str(row.get("source_poi_id"))
            for row in reviews
            if row.get("source_poi_id")
        }
        source_id = sorted(source_ids)[0] if len(source_ids) == 1 else ""
        source_collision_count = max(
            (len(source_to_map_ids[item]) for item in source_ids),
            default=0,
        )
        sight_id = mapping.get("ctrip_sight_id", "")
        destination = ctrip_destination(mapping.get("ctrip_url", ""))
        destination_allowed = (
            not destination or destination in ALLOWED_CTRIP_DESTINATIONS
        )
        try:
            confidence = float(mapping.get("match_confidence") or 0)
        except ValueError:
            confidence = 0.0
        mapping_duplicate_count = sight_counts.get(sight_id, 0) if sight_id else 0
        status, reasons = classify(
            mapping_status=mapping.get("status", ""),
            match_confidence=confidence,
            destination_allowed=destination_allowed,
            mapping_duplicate_count=mapping_duplicate_count,
            source_collision_count=source_collision_count,
            collected_count=len(reviews),
            unique_count=len(set(hashes)),
            nonempty_count=len(nonempty_texts),
            invalid_count=invalid_count,
            has_recent=recent_count > 0,
            minimum_reviews=args.minimum_reviews,
            minimum_confidence=args.minimum_confidence,
            require_recent=not args.allow_no_recent_review,
        )
        output_rows.append(
            {
                "map_poi_id": map_poi_id,
                "name": poi.get("name", ""),
                "district": poi.get("district", ""),
                "category": poi.get("category", ""),
                "address": poi.get("address", ""),
                "ctrip_mapping_status": mapping.get("status", ""),
                "ctrip_sight_id": sight_id,
                "ctrip_source_poi_id": source_id,
                "ctrip_url": mapping.get("ctrip_url", ""),
                "ctrip_destination": destination,
                "ctrip_destination_allowed": str(destination_allowed).lower(),
                "ctrip_match_confidence": confidence,
                "mapping_duplicate_count": mapping_duplicate_count,
                "source_poi_collision_count": source_collision_count,
                "collected_review_count": len(reviews),
                "unique_review_count": len(set(hashes)),
                "invalid_json_count": invalid_count,
                "nonempty_text_count": len(nonempty_texts),
                "short_text_count": sum(len(text) < 8 for text in nonempty_texts),
                "average_text_length": rounded_mean(
                    [float(len(text)) for text in nonempty_texts],
                    1,
                ),
                "rated_review_count": len(ratings),
                "average_rating": rounded_mean(ratings),
                "earliest_review_at": min(dates).isoformat() if dates else "",
                "latest_review_at": max(dates).isoformat() if dates else "",
                "recent_review_count": recent_count,
                "has_recent_review": str(recent_count > 0).lower(),
                "l2_evidence_status": status,
                "l2_evidence_reasons": "|".join(reasons),
            }
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = args.output_dir / "ctrip_l1_metrics.csv"
    candidates_path = args.output_dir / "poi_l2_candidates.csv"
    review_queue_path = args.output_dir / "poi_l2_review_queue.csv"
    audit_path = args.output_dir / "ctrip_l1_metrics_audit.json"

    with metrics_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=METRIC_FIELDS)
        writer.writeheader()
        writer.writerows(output_rows)

    candidates = [
        row for row in output_rows if row["l2_evidence_status"] == "l2_candidate"
    ]
    review_queue = [
        row for row in output_rows if row["l2_evidence_status"] == "needs_review"
    ]
    for path, rows in (
        (candidates_path, candidates),
        (review_queue_path, review_queue),
    ):
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=METRIC_FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    status_counts = Counter(row["l2_evidence_status"] for row in output_rows)
    audit = {
        "generated_at": now.isoformat(timespec="seconds"),
        "recent_cutoff": recent_cutoff.isoformat(timespec="seconds"),
        "l1_count": len(l1_rows),
        "mapping_count": len(mapping_rows),
        "review_file_count": len(file_data),
        "review_record_count": sum(len(rows) for rows, _ in file_data.values()),
        "invalid_json_count": sum(invalid for _, invalid in file_data.values()),
        "unique_source_poi_count": len(source_to_map_ids),
        "source_poi_collision_group_count": sum(
            len(map_ids) > 1 for map_ids in source_to_map_ids.values()
        ),
        "duplicate_sight_mapping_group_count": sum(
            count > 1 for count in sight_counts.values()
        ),
        "status_counts": dict(sorted(status_counts.items())),
        "rules": {
            "minimum_reviews": args.minimum_reviews,
            "minimum_confidence": args.minimum_confidence,
            "recent_months": args.recent_months,
            "require_recent": not args.allow_no_recent_review,
        },
    }
    audit_path.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Saved metrics: {metrics_path}")
    print(f"Saved candidates: {candidates_path}")
    print(f"Saved review queue: {review_queue_path}")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
