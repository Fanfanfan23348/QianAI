#!/usr/bin/env python3
"""Prepare XHS search tasks and aggregate recent public notes into SQLite."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import urllib.parse
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from recent_insight_store import (  # noqa: E402
    DEFAULT_DB_PATH,
    finish_run,
    start_run,
    upsert_insight,
)


DEFAULT_L2 = ROOT / "data" / "processed" / "poi_l2.csv"
DEFAULT_TASKS = (
    ROOT / "data" / "raw" / "reviews" / "xiaohongshu" / "recent_tasks.json"
)
DEFAULT_NOTES = (
    ROOT / "data" / "raw" / "reviews" / "xiaohongshu" / "recent_notes.jsonl"
)

TOPIC_MARKERS = {
    "拥挤排队": ["排队", "人多", "拥挤", "限流"],
    "交通停车": ["停车", "堵车", "打车", "公交", "地铁"],
    "步行体力": ["爬坡", "台阶", "走路", "徒步", "累"],
    "景色拍照": ["拍照", "出片", "机位", "景色", "夜景"],
    "天气影响": ["下雨", "雨天", "大雾", "晴", "天气"],
    "门票价格": ["门票", "价格", "收费", "性价比"],
    "餐饮小吃": ["小吃", "餐厅", "好吃", "酸汤", "丝娃娃"],
    "临时关闭": ["关闭", "闭馆", "停运", "暂停开放"],
}


def read_l2(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            row
            for row in csv.DictReader(handle)
            if row.get("route_eligible") == "true"
            or row.get("l2_status") == "verified"
        ]


def search_queries(name: str, district: str, profile: str) -> list[str]:
    if profile == "daily":
        candidates = [f"贵阳 {name}", f"{name} 最近"]
    else:
        candidates = [
            f"贵阳 {name}",
            f"{name} 攻略",
            f"{name} 避雷",
            f"{name} 最近",
        ]
        if district:
            candidates.append(f"{district} {name}")
    return list(dict.fromkeys(candidates))


def prepare_tasks(args: argparse.Namespace) -> int:
    rows = read_l2(args.l2)
    if args.name:
        rows = [
            row
            for row in rows
            if args.name in {row.get("name"), row.get("canonical_name")}
        ]
    rows = rows[: args.limit] if args.limit else rows
    tasks = []
    for row in rows:
        name = row.get("canonical_name") or row.get("name") or ""
        for keyword in search_queries(
            name,
            row.get("district") or "",
            args.query_profile,
        ):
            tasks.append(
                {
                    "poi_id": row["map_poi_id"],
                    "poi_name": name,
                    "district": row.get("district") or "",
                    "keyword": keyword,
                    "search_url": (
                        "https://www.xiaohongshu.com/search_result?keyword="
                        + urllib.parse.quote(keyword)
                        + "&source=web_search_result_notes"
                    ),
                    "window_days": args.window_days,
                }
            )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "window_days": args.window_days,
                "query_profile": args.query_profile,
                "tasks": tasks,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"prepared {len(tasks)} keyword tasks for {len(rows)} destinations")
    print(args.output)
    return 0


def parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, (int, float)):
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        try:
            return datetime.fromtimestamp(timestamp, tz=timezone.utc)
        except (OSError, OverflowError, ValueError):
            return None

    text = str(value or "").strip()
    if not text:
        return None
    text = re.sub(r"^(编辑于|发布于)\s*", "", text)
    relative = re.search(r"(\d+)\s*(分钟|小时|天)前", text)
    if relative:
        amount = int(relative.group(1))
        delta = {
            "分钟": timedelta(minutes=amount),
            "小时": timedelta(hours=amount),
            "天": timedelta(days=amount),
        }[relative.group(2)]
        return datetime.now(timezone.utc) - delta
    if text in {"今天", "刚刚"}:
        return datetime.now(timezone.utc)
    if text.startswith("昨天"):
        return datetime.now(timezone.utc) - timedelta(days=1)

    full_date = re.search(
        r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})",
        text,
    )
    if full_date:
        return datetime(
            int(full_date.group(1)),
            int(full_date.group(2)),
            int(full_date.group(3)),
            tzinfo=timezone.utc,
        )

    short_date = re.search(r"(?<!\d)(\d{1,2})[-/.月](\d{1,2})(?:日)?", text)
    if short_date:
        now = datetime.now(timezone.utc)
        parsed = datetime(
            now.year,
            int(short_date.group(1)),
            int(short_date.group(2)),
            tzinfo=timezone.utc,
        )
        if parsed > now + timedelta(days=1):
            parsed = parsed.replace(year=now.year - 1)
        return parsed

    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = datetime.strptime(text[:10], "%Y-%m-%d")
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def load_notes(path: Path) -> list[dict[str, Any]]:
    notes = []
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"invalid JSONL at line {line_number}: {exc}"
                ) from exc
            if isinstance(row, dict):
                notes.append(row)
    return notes


def note_key(note: dict[str, Any]) -> str:
    raw = (
        str(note.get("note_id") or "")
        or str(note.get("url") or "")
        or f"{note.get('title', '')}|{note.get('text', '')}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def topic_summary(notes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts = Counter()
    for note in notes:
        text = f"{note.get('title', '')} {note.get('text', '')}"
        for topic, markers in TOPIC_MARKERS.items():
            if any(marker in text for marker in markers):
                counts[topic] += 1
    return [
        {"name": name, "count": count}
        for name, count in counts.most_common(3)
        if count
    ]


def topic_advice(topics: list[dict[str, Any]]) -> str:
    names = {topic["name"] for topic in topics}
    advice = []
    if "拥挤排队" in names:
        advice.append("尽量早到并避开周末高峰")
    if "交通停车" in names:
        advice.append("优先公交或网约车")
    if "步行体力" in names:
        advice.append("穿防滑鞋并预留休息时间")
    if "天气影响" in names:
        advice.append("出发前再次确认天气")
    if "临时关闭" in names:
        advice.append("出发前确认开放状态")
    return "；".join(advice)


def note_highlights(notes: list[dict[str, Any]]) -> list[dict[str, str]]:
    highlights = []
    seen = set()
    ordered = sorted(notes, key=lambda item: item["_published"], reverse=True)
    for note in ordered:
        title = " ".join(str(note.get("title") or "").split()).strip(" -|")
        if len(title) < 6 or title in seen:
            continue
        seen.add(title)
        highlights.append(
            {
                "text": title[:70],
                "published_at": note["_published"].date().isoformat(),
                "url": str(note.get("url") or ""),
            }
        )
        if len(highlights) == 3:
            break
    return highlights


def aggregate(args: argparse.Namespace) -> int:
    if not args.input.exists():
        raise FileNotFoundError(f"missing notes file: {args.input}")

    destinations = {row["map_poi_id"]: row for row in read_l2(args.l2)}
    run_id = start_run(db_path=args.database)
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=args.window_days)
    grouped: dict[str, list[dict[str, Any]]] = {}
    seen = set()
    rejected = Counter()
    accepted_notes = 0
    written = 0

    try:
        for note in load_notes(args.input):
            poi_id = str(note.get("poi_id") or "")
            destination = destinations.get(poi_id)
            if not destination:
                rejected["unknown_poi"] += 1
                continue
            published = parse_datetime(note.get("published_at"))
            if not published:
                rejected["missing_published_at"] += 1
                continue
            if published < cutoff or published > now + timedelta(days=1):
                rejected["outside_window"] += 1
                continue
            text = f"{note.get('title', '')} {note.get('text', '')}".strip()
            name = destination.get("canonical_name") or destination.get("name") or ""
            if name not in text and not note.get("poi_match_verified"):
                rejected["poi_mismatch"] += 1
                continue
            key = note_key(note)
            if key in seen:
                rejected["duplicate"] += 1
                continue
            seen.add(key)
            grouped.setdefault(poi_id, []).append({**note, "_published": published})

        expires_at = now + timedelta(hours=args.valid_hours)
        for poi_id, notes in grouped.items():
            if len(notes) < args.minimum_samples:
                rejected["below_minimum"] += len(notes)
                continue
            destination = destinations[poi_id]
            topics = topic_summary(notes)
            latest = max(note["_published"] for note in notes)
            poi_name = (
                destination.get("canonical_name")
                or destination.get("name")
                or poi_id
            )
            upsert_insight(
                {
                    "poi_id": poi_id,
                    "poi_name": poi_name,
                    "window_start": cutoff.date().isoformat(),
                    "window_end": now.date().isoformat(),
                    "collected_at": now.isoformat(),
                    "expires_at": expires_at.isoformat(),
                    "source": "xiaohongshu",
                    "sample_count": len(notes),
                    "latest_review_at": latest.date().isoformat(),
                    "summary": f"近10天收录 {len(notes)} 条相关公开分享。",
                    "topics": topics,
                    "highlights": note_highlights(notes),
                    "advice": topic_advice(topics),
                    "status": "ready",
                },
                db_path=args.database,
            )
            accepted_notes += len(notes)
            written += 1
    except Exception as exc:
        finish_run(
            run_id,
            status="failed",
            destinations_scanned=len(destinations),
            destinations_updated=written,
            notes_accepted=accepted_notes,
            error=str(exc),
            db_path=args.database,
        )
        raise

    finish_run(
        run_id,
        status="completed",
        destinations_scanned=len(destinations),
        destinations_updated=written,
        notes_accepted=accepted_notes,
        db_path=args.database,
    )
    print(f"updated {written} destinations in {args.database}")
    print("rejected:", dict(rejected))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare = subparsers.add_parser("prepare", help="generate XHS keyword tasks")
    prepare.add_argument("--l2", type=Path, default=DEFAULT_L2)
    prepare.add_argument("--output", type=Path, default=DEFAULT_TASKS)
    prepare.add_argument("--name")
    prepare.add_argument("--limit", type=int, default=20)
    prepare.add_argument("--window-days", type=int, default=10)
    prepare.add_argument(
        "--query-profile",
        choices=("daily", "full"),
        default="daily",
    )
    prepare.set_defaults(handler=prepare_tasks)

    aggregate_parser = subparsers.add_parser(
        "aggregate",
        help="filter XHS notes and update the recent-insight database",
    )
    aggregate_parser.add_argument("--l2", type=Path, default=DEFAULT_L2)
    aggregate_parser.add_argument("--input", type=Path, default=DEFAULT_NOTES)
    aggregate_parser.add_argument("--database", type=Path, default=DEFAULT_DB_PATH)
    aggregate_parser.add_argument("--window-days", type=int, default=10)
    aggregate_parser.add_argument("--minimum-samples", type=int, default=2)
    aggregate_parser.add_argument("--valid-hours", type=int, default=36)
    aggregate_parser.set_defaults(handler=aggregate)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
