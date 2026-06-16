#!/usr/bin/env python3
"""Review one Guiyang POI with DeepSeek using only supplied evidence."""

from __future__ import annotations

import argparse
import csv
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "guiyang_poi_l1.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "deepseek_reviews"

SYSTEM_PROMPT = """\
你是旅游POI数据审核器。你只能依据用户提供的记录判断，不能使用模型记忆补充事实。

任务：
1. 判断该记录是否是游客可独立到访的旅游POI。
2. 判断高德分类是否合理。
3. 给出规范名称建议。
4. 标记是否需要人工审核。

规则：
- 酒店、餐馆、售票处、游客中心、停车场、办公楼和普通商业设施不是独立旅游POI。
- 景区内可独立游览且有明确名称的子景点可以保留，但应标记可能存在父级POI。
- 没有输入证据的开放时间、票价、预约、停留时长必须为null。
- 不得编造来源、评价、历史背景或设施情况。
- confidence表示本次分类判断的置信度，不表示信息真实性。
- 只返回JSON，不使用Markdown。

JSON结构：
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


class DeepSeekError(RuntimeError):
    pass


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip())


def load_poi(path: Path, name: str | None, poi_id: str | None) -> dict[str, str]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = csv.DictReader(handle)
        for row in rows:
            if poi_id and row.get("map_poi_id") == poi_id:
                return dict(row)
            if name and row.get("name") == name:
                return dict(row)
    lookup = f"ID={poi_id}" if poi_id else f"name={name}"
    raise DeepSeekError(f"POI not found: {lookup}")


def build_evidence(poi: dict[str, str]) -> dict[str, Any]:
    return {
        "map_poi_id": poi.get("map_poi_id"),
        "name": poi.get("name"),
        "district": poi.get("district"),
        "address": poi.get("address"),
        "longitude": poi.get("longitude"),
        "latitude": poi.get("latitude"),
        "amap_category": poi.get("category"),
        "collection_queries": poi.get("notes"),
        "verification_level": poi.get("verification_level"),
        "source_type": poi.get("source_type"),
    }


def extract_json(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DeepSeekError(f"Model did not return valid JSON: {exc}") from exc
    if not isinstance(result, dict):
        raise DeepSeekError("Model JSON response must be an object")
    return result


def validate_result(result: dict[str, Any]) -> None:
    required = {
        "is_tourist_poi",
        "canonical_name",
        "poi_role",
        "category_valid",
        "suggested_category",
        "possible_parent_poi",
        "opening_hours",
        "ticket_info",
        "reservation_required",
        "recommended_minutes",
        "review_reasons",
        "confidence",
        "requires_human_review",
    }
    missing = sorted(required - result.keys())
    if missing:
        raise DeepSeekError(f"Model JSON is missing fields: {', '.join(missing)}")
    if result["poi_role"] not in {
        "standalone",
        "sub_poi",
        "service",
        "non_tourism",
        "uncertain",
    }:
        raise DeepSeekError(f"Invalid poi_role: {result['poi_role']}")
    confidence = result["confidence"]
    if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        raise DeepSeekError("confidence must be between 0 and 1")


def call_deepseek(
    api_key: str,
    base_url: str,
    model: str,
    timeout: float,
    evidence: dict[str, Any],
    retries: int,
    system_prompt: str = SYSTEM_PROMPT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    url = f"{base_url.rstrip('/')}/chat/completions"
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": json.dumps(evidence, ensure_ascii=False),
            },
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "stream": False,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "QianTour-AI/0.1 DeepSeek reviewer",
        },
        method="POST",
    )

    last_error: Exception | None = None
    for attempt in range(1, retries + 2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            choices = payload.get("choices") or []
            if not choices:
                raise DeepSeekError("DeepSeek response has no choices")
            content = choices[0].get("message", {}).get("content", "")
            result = extract_json(content)
            validate_result(result)
            return result, payload.get("usage") or {}
        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise DeepSeekError(
                f"DeepSeek HTTP {exc.code}: {error_body[:500]}"
            ) from exc
        except (
            urllib.error.URLError,
            TimeoutError,
            socket.timeout,
            json.JSONDecodeError,
        ) as exc:
            last_error = exc
            if attempt > retries:
                break
            wait_seconds = 2 ** (attempt - 1)
            print(
                f"Request failed, retrying in {wait_seconds}s "
                f"({attempt}/{retries}): {exc}",
                file=sys.stderr,
            )
            time.sleep(wait_seconds)
    raise DeepSeekError(f"DeepSeek request failed: {last_error}") from last_error


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    lookup = parser.add_mutually_exclusive_group()
    lookup.add_argument("--name", default="甲秀楼")
    lookup.add_argument("--poi-id")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--retries", type=int, default=2)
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

    try:
        poi = load_poi(args.input, args.name, args.poi_id)
        poi_id = poi.get("map_poi_id") or poi.get("name") or "unknown"
        output_path = args.output_dir / f"{poi_id}.json"
        if output_path.exists() and not args.refresh:
            cached = json.loads(output_path.read_text(encoding="utf-8"))
            print(json.dumps(cached, ensure_ascii=False, indent=2))
            print(f"Loaded cached review: {output_path}", file=sys.stderr)
            return 0

        evidence = build_evidence(poi)
        review, usage = call_deepseek(
            api_key=api_key,
            base_url=base_url,
            model=model,
            timeout=timeout,
            evidence=evidence,
            retries=args.retries,
        )
        record = {
            "map_poi_id": poi.get("map_poi_id"),
            "name": poi.get("name"),
            "model": model,
            "evidence": evidence,
            "review": review,
            "usage": usage,
        }
        args.output_dir.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(json.dumps(record, ensure_ascii=False, indent=2))
        print(f"Saved review: {output_path}", file=sys.stderr)
        return 0
    except (DeepSeekError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
