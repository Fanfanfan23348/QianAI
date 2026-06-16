from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DEFAULT_DB_PATH = ROOT / "data" / "runtime" / "recent_insights.sqlite3"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def connect(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=5000")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS recent_insights (
            poi_id TEXT PRIMARY KEY,
            poi_name TEXT NOT NULL,
            window_start TEXT NOT NULL,
            window_end TEXT NOT NULL,
            collected_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            source TEXT NOT NULL,
            sample_count INTEGER NOT NULL DEFAULT 0,
            latest_review_at TEXT,
            summary TEXT NOT NULL DEFAULT '',
            topics_json TEXT NOT NULL DEFAULT '[]',
            highlights_json TEXT NOT NULL DEFAULT '[]',
            advice TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'ready',
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_recent_insights_status_expiry
        ON recent_insights(status, expires_at);

        CREATE TABLE IF NOT EXISTS recent_insight_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            source TEXT NOT NULL,
            status TEXT NOT NULL,
            destinations_scanned INTEGER NOT NULL DEFAULT 0,
            destinations_updated INTEGER NOT NULL DEFAULT 0,
            notes_accepted INTEGER NOT NULL DEFAULT 0,
            error TEXT
        );
        """
    )
    columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(recent_insights)").fetchall()
    }
    if "highlights_json" not in columns:
        connection.execute(
            "ALTER TABLE recent_insights "
            "ADD COLUMN highlights_json TEXT NOT NULL DEFAULT '[]'"
        )
    return connection


@contextmanager
def database(db_path: Path | str = DEFAULT_DB_PATH):
    connection = connect(db_path)
    try:
        yield connection
    except Exception:
        connection.rollback()
        raise
    else:
        connection.commit()
    finally:
        connection.close()


def upsert_insight(
    record: dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH
) -> None:
    now = utc_now().isoformat()
    with database(db_path) as connection:
        connection.execute(
            """
            INSERT INTO recent_insights (
                poi_id, poi_name, window_start, window_end, collected_at,
                expires_at, source, sample_count, latest_review_at, summary,
                topics_json, highlights_json, advice, status, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(poi_id) DO UPDATE SET
                poi_name = excluded.poi_name,
                window_start = excluded.window_start,
                window_end = excluded.window_end,
                collected_at = excluded.collected_at,
                expires_at = excluded.expires_at,
                source = excluded.source,
                sample_count = excluded.sample_count,
                latest_review_at = excluded.latest_review_at,
                summary = excluded.summary,
                topics_json = excluded.topics_json,
                highlights_json = excluded.highlights_json,
                advice = excluded.advice,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (
                record["poi_id"],
                record["poi_name"],
                record["window_start"],
                record["window_end"],
                record["collected_at"],
                record["expires_at"],
                record.get("source", "xiaohongshu"),
                int(record.get("sample_count", 0)),
                record.get("latest_review_at"),
                record.get("summary", ""),
                json.dumps(record.get("topics", []), ensure_ascii=False),
                json.dumps(record.get("highlights", []), ensure_ascii=False),
                record.get("advice", ""),
                record.get("status", "ready"),
                now,
            ),
        )


def get_recent_insight(
    poi_id: str,
    window_days: int = 10,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    with database(db_path) as connection:
        row = connection.execute(
            "SELECT * FROM recent_insights WHERE poi_id = ?",
            (poi_id,),
        ).fetchone()

    if row is None or row["status"] != "ready" or row["source"] != "xiaohongshu":
        return None
    expires_at = _parse_datetime(row["expires_at"])
    if expires_at is None or expires_at <= utc_now():
        return None

    try:
        topics = json.loads(row["topics_json"])
    except json.JSONDecodeError:
        topics = []
    try:
        highlights = json.loads(row["highlights_json"])
    except json.JSONDecodeError:
        highlights = []

    return {
        "available": True,
        "fresh": True,
        "window_days": window_days,
        "review_count": row["sample_count"],
        "latest_review_at": row["latest_review_at"],
        "source_type": "xiaohongshu_recent",
        "source_label": "小红书近10日公开内容",
        "summary": row["summary"],
        "topics": topics if isinstance(topics, list) else [],
        "highlights": highlights if isinstance(highlights, list) else [],
        "advice": row["advice"],
        "platforms": {"xiaohongshu": "ok"},
        "collected_at": row["collected_at"],
    }


def start_run(
    source: str = "xiaohongshu",
    db_path: Path | str = DEFAULT_DB_PATH,
) -> int:
    with database(db_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO recent_insight_runs(started_at, source, status)
            VALUES (?, ?, 'running')
            """,
            (utc_now().isoformat(), source),
        )
        return int(cursor.lastrowid)


def finish_run(
    run_id: int,
    *,
    status: str,
    destinations_scanned: int,
    destinations_updated: int,
    notes_accepted: int,
    error: str | None = None,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    with database(db_path) as connection:
        connection.execute(
            """
            UPDATE recent_insight_runs
            SET finished_at = ?, status = ?, destinations_scanned = ?,
                destinations_updated = ?, notes_accepted = ?, error = ?
            WHERE id = ?
            """,
            (
                utc_now().isoformat(),
                status,
                destinations_scanned,
                destinations_updated,
                notes_accepted,
                error,
                run_id,
            ),
        )


def database_stats(db_path: Path | str = DEFAULT_DB_PATH) -> dict[str, Any]:
    now = utc_now().isoformat()
    with database(db_path) as connection:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'ready' AND expires_at > ? THEN 1 ELSE 0 END)
                    AS fresh,
                MAX(collected_at) AS last_collected_at
            FROM recent_insights
            """,
            (now,),
        ).fetchone()
    return {
        "total": int(row["total"] or 0),
        "fresh": int(row["fresh"] or 0),
        "last_collected_at": row["last_collected_at"],
    }
