#!/usr/bin/env python3
"""QianTour AI mobile web prototype using only the Python standard library."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import mimetypes
import os
import re
import urllib.parse
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from recent_insight_store import DEFAULT_DB_PATH, database_stats, get_recent_insight


ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
L1_PATH = ROOT / "data" / "processed" / "guiyang_poi_l1.csv"
L2_PATH = ROOT / "data" / "processed" / "poi_l2.csv"
REVIEW_DIR = ROOT / "data" / "raw" / "reviews" / "ctrip"
RECENT_INSIGHT_DB = DEFAULT_DB_PATH
ENV_PATH = ROOT / ".env"

INTEREST_MARKERS = {
    "culture": ["博物馆", "纪念馆", "古镇", "遗址", "故居", "寺", "祠", "阁", "文化"],
    "nature": ["公园", "湿地", "森林", "峡谷", "湖", "瀑布", "花海", "天坑", "景区"],
    "family": ["动物园", "乐园", "科技馆", "植物园", "博物馆"],
    "photography": ["古镇", "湿地", "花海", "湖", "瀑布", "楼", "阁", "森林"],
    "relax": ["温泉", "公园", "湿地", "古镇", "湖"],
    "adventure": ["峡谷", "天坑", "漂流", "森林", "山"],
}

TOPIC_MARKERS = {
    "景色与拍照": ["景色", "风景", "拍照", "夜景", "漂亮", "出片", "灯光"],
    "人流与排队": ["人多", "拥挤", "排队", "游客", "错峰"],
    "交通与停车": ["停车", "交通", "地铁", "公交", "打车", "自驾"],
    "体力与步行": ["爬山", "台阶", "走路", "步行", "累", "坡"],
    "亲子体验": ["孩子", "小朋友", "亲子", "儿童", "表演"],
    "门票与性价比": ["门票", "免费", "收费", "性价比", "价格"],
    "文化与历史": ["历史", "文化", "古建筑", "博物馆", "文物"],
    "服务与设施": ["厕所", "服务", "设施", "休息", "餐饮"],
}

CORE_POI_BONUS = {
    "甲秀楼": 30,
    "黔灵山公园": 28,
    "青岩古镇": 27,
    "天河潭旅游度假区": 25,
    "贵州省博物馆": 22,
    "贵州省地质博物馆": 18,
    "贵阳阿哈湖国家湿地公园": 18,
    "花溪十里河滩国家城市湿地公园": 16,
    "红枫湖": 4,
}

TRANSPORT_SPEED_KMH = {
    "walk": 4.5,
    "transit": 16,
    "taxi": 24,
    "drive": 28,
}

BASE_CENTERS = {
    "贵阳老城区": {"longitude": 106.713, "latitude": 26.578},
    "观山湖区": {"longitude": 106.598, "latitude": 26.647},
    "花溪区": {"longitude": 106.672, "latitude": 26.409},
    "暂未确定": {"longitude": 106.63, "latitude": 26.65},
}

ZODIAC_PREFERENCES = {
    "白羊座": ["adventure", "nature"],
    "金牛座": ["relax", "culture"],
    "双子座": ["culture", "family"],
    "巨蟹座": ["family", "relax"],
    "狮子座": ["photography", "culture"],
    "处女座": ["culture", "nature"],
    "天秤座": ["photography", "culture"],
    "天蝎座": ["culture", "adventure"],
    "射手座": ["adventure", "nature"],
    "摩羯座": ["culture", "nature"],
    "水瓶座": ["culture", "adventure"],
    "双鱼座": ["photography", "relax"],
}

WEATHER_CACHE: dict[str, Any] = {
    "expires_at": None,
    "value": None,
}
ROUTE_CACHE: dict[tuple[str, float, float, float, float], dict[str, Any]] = {}
AMAP_SEARCH_CACHE: dict[str, tuple[datetime, list[dict[str, Any]]]] = {}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def read_amap_json(url: str, timeout: int = 5) -> dict[str, Any]:
    candidates = [url]
    if url.startswith("https://restapi.amap.com/"):
        candidates.append(url.replace("https://", "http://", 1))
    last_error: Exception | None = None
    for candidate in candidates:
        try:
            request = urllib.request.Request(
                candidate,
                headers={"User-Agent": "QianTour-AI/0.1"},
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError) as exc:
            last_error = exc
    if last_error:
        raise last_error
    raise OSError("AMap request failed")


def read_json_url(url: str, timeout: int = 5) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "QianTour-AI/0.1"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def weather_name(code: int) -> str:
    if code == 0:
        return "晴"
    if code in (1, 2):
        return "多云"
    if code == 3:
        return "阴"
    if code in (45, 48):
        return "雾"
    if 51 <= code <= 57:
        return "小雨"
    if 61 <= code <= 67:
        return "雨"
    if 71 <= code <= 77:
        return "雪"
    if 80 <= code <= 82:
        return "阵雨"
    if code in (85, 86):
        return "阵雪"
    if 95 <= code <= 99:
        return "雷雨"
    return "天气变化"


def extended_weather_forecast() -> list[dict[str, Any]]:
    params = {
        "latitude": "26.647",
        "longitude": "106.630",
        "daily": (
            "weather_code,temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max"
        ),
        "timezone": "Asia/Shanghai",
        "forecast_days": "16",
    }
    payload = read_json_url(
        "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params),
        timeout=5,
    )
    daily = payload.get("daily") or {}
    dates = daily.get("time") or []
    codes = daily.get("weather_code") or []
    highs = daily.get("temperature_2m_max") or []
    lows = daily.get("temperature_2m_min") or []
    rain_probabilities = daily.get("precipitation_probability_max") or []
    result = []
    for index, value in enumerate(dates):
        code = int(codes[index]) if index < len(codes) else -1
        high = highs[index] if index < len(highs) else ""
        low = lows[index] if index < len(lows) else ""
        rain_probability = (
            rain_probabilities[index] if index < len(rain_probabilities) else 0
        )
        result.append(
            {
                "date": value,
                "day_weather": weather_name(code),
                "night_weather": weather_name(code),
                "day_temp": str(round(float(high))) if high != "" else "",
                "night_temp": str(round(float(low))) if low != "" else "",
                "rain": bool(rain_probability and float(rain_probability) >= 40),
                "rain_probability": rain_probability,
                "source": "extended",
            }
        )
    return result


def amap_place_search(keywords: str) -> list[dict[str, Any]]:
    cache_key = keywords.strip().lower()
    cached = AMAP_SEARCH_CACHE.get(cache_key)
    if cached and cached[0] > datetime.now(timezone.utc):
        return cached[1]
    env = read_env(ENV_PATH)
    api_key = env.get("AMAP_WEB_SERVICE_KEY", "")
    if not api_key or not keywords.strip():
        return []
    params = {
        "key": api_key,
        "keywords": keywords.strip(),
        "region": "贵阳市",
        "city_limit": "true",
        "page_size": "10",
        "show_fields": "business",
    }
    secret = env.get("AMAP_WEB_SERVICE_SECURITY_SECRET", "")
    if secret:
        signature_source = urllib.parse.urlencode(sorted(params.items()))
        params["sig"] = hashlib.md5(
            (signature_source + secret).encode("utf-8")
        ).hexdigest()
    url = (
        env.get("AMAP_WEB_SERVICE_BASE_URL", "https://restapi.amap.com").rstrip("/")
        + "/v5/place/text?"
        + urllib.parse.urlencode(params)
    )
    try:
        payload = read_amap_json(url, timeout=5)
    except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError):
        return []
    items = []
    for poi in payload.get("pois") or []:
        location = str(poi.get("location") or "").split(",")
        if len(location) != 2:
            continue
        try:
            longitude, latitude = map(float, location)
        except ValueError:
            continue
        items.append(
            {
                "id": poi.get("id", ""),
                "name": poi.get("name", ""),
                "address": poi.get("address", ""),
                "district": poi.get("adname", ""),
                "type": poi.get("type", ""),
                "longitude": longitude,
                "latitude": latitude,
            }
        )
    if items:
        AMAP_SEARCH_CACHE[cache_key] = (
            datetime.now(timezone.utc) + timedelta(minutes=30),
            items,
        )
    return items


def load_pois() -> list[dict[str, Any]]:
    l1 = {row["map_poi_id"]: row for row in read_csv(L1_PATH)}
    pois = []
    for row in read_csv(L2_PATH):
        base = l1.get(row["map_poi_id"], {})
        try:
            longitude = float(base.get("longitude") or 0)
            latitude = float(base.get("latitude") or 0)
        except ValueError:
            continue
        if not longitude or not latitude:
            continue
        name = row.get("canonical_name") or row["name"]
        text = f"{name} {row.get('category', '')} {row.get('suggested_category', '')}"
        tags = [
            interest
            for interest, markers in INTEREST_MARKERS.items()
            if any(marker in text for marker in markers)
        ]
        pois.append(
            {
                **row,
                "name": name,
                "longitude": longitude,
                "latitude": latitude,
                "tags": tags or ["culture"],
                "duration": infer_duration(name, row.get("category", "")),
                "indoor": any(
                    marker in text
                    for marker in ("博物馆", "纪念馆", "美术馆", "科技馆", "温泉")
                ),
                "rain_suitable": any(
                    marker in text
                    for marker in ("博物馆", "纪念馆", "美术馆", "科技馆", "温泉", "古镇")
                ),
            }
        )
    return pois


def infer_duration(name: str, category: str) -> int:
    if any(x in name for x in ("古镇", "旅游度假区", "森林公园", "大峡谷", "动物园")):
        return 180
    if any(x in name for x in ("景区", "湿地公园", "风景区", "游乐园")):
        return 150
    if any(x in name for x in ("博物馆", "纪念馆", "温泉", "公园")):
        return 120
    if any(x in category for x in ("博物馆", "国家级景点")):
        return 120
    return 90


def haversine(a: dict[str, Any], b: dict[str, Any]) -> float:
    lat1, lon1 = math.radians(a["latitude"]), math.radians(a["longitude"])
    lat2, lon2 = math.radians(b["latitude"]), math.radians(b["longitude"])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    value = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 6371 * 2 * math.asin(math.sqrt(value))


def recent_insight(poi: dict[str, Any], window_days: int = 10) -> dict[str, Any]:
    stored = get_recent_insight(
        str(poi["map_poi_id"]),
        window_days=window_days,
        db_path=RECENT_INSIGHT_DB,
    )
    if stored:
        return stored
    return {
        "available": False,
        "fresh": False,
        "window_days": window_days,
        "review_count": 0,
        "latest_review_at": "",
        "source_type": "none",
        "source_label": "",
        "summary": "",
        "topics": [],
        "advice": "",
        "platforms": {"xiaohongshu": "no_recent_content"},
    }


def trip_dates(payload: dict[str, Any]) -> list[date]:
    today = datetime.now().date()
    try:
        start = date.fromisoformat(str(payload.get("start_date") or ""))
    except ValueError:
        start = today
    try:
        end = date.fromisoformat(str(payload.get("end_date") or ""))
    except ValueError:
        end = start + timedelta(days=max(0, int(payload.get("days") or 2) - 1))
    if end < start:
        end = start
    end = min(end, start + timedelta(days=6))
    return [start + timedelta(days=index) for index in range((end - start).days + 1)]


def start_point(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        longitude = float(payload.get("start_longitude") or 0)
        latitude = float(payload.get("start_latitude") or 0)
    except (TypeError, ValueError):
        longitude = latitude = 0
    if longitude and latitude:
        return {
            "name": str(payload.get("start_name") or "住宿地"),
            "longitude": longitude,
            "latitude": latitude,
        }
    base = str(payload.get("base") or "暂未确定")
    center = BASE_CENTERS.get(base, BASE_CENTERS["暂未确定"])
    return {"name": str(payload.get("start_name") or base), **center}


def lodging_points(
    payload: dict[str, Any],
    dates: list[date],
) -> list[dict[str, Any]]:
    fallback = start_point(payload)
    raw_items = payload.get("lodgings") or []
    by_date = {
        str(item.get("date") or ""): item
        for item in raw_items
        if isinstance(item, dict)
    }
    points = []
    previous = fallback
    for target in dates:
        item = by_date.get(target.isoformat()) or {}
        try:
            longitude = float(item.get("longitude") or 0)
            latitude = float(item.get("latitude") or 0)
        except (TypeError, ValueError):
            longitude = latitude = 0
        if longitude and latitude:
            previous = {
                "name": str(item.get("name") or "住宿地"),
                "longitude": longitude,
                "latitude": latitude,
            }
        elif item.get("name"):
            previous = {**previous, "name": str(item["name"])}
        points.append({**previous, "date": target.isoformat()})
    return points


def segment_transport(
    origin: dict[str, Any],
    destination: dict[str, Any],
) -> tuple[str, int, float, str]:
    distance_km = haversine(origin, destination)
    if distance_km <= 1.2:
        mode, speed, buffer = "walk", 4.5, 2
    elif distance_km <= 8:
        mode, speed, buffer = "transit", 16, 8
    else:
        mode, speed, buffer = "taxi", 24, 5
    estimate = max(5, round(distance_km / speed * 60 + buffer))
    return mode, estimate, round(distance_km, 1), "estimated"


def segment_transport_estimate(distance_km: float) -> tuple[str, int]:
    if distance_km <= 1.2:
        mode, speed, buffer = "walk", 4.5, 2
    elif distance_km <= 8:
        mode, speed, buffer = "transit", 16, 8
    else:
        mode, speed, buffer = "taxi", 24, 5
    return mode, max(5, round(distance_km / speed * 60 + buffer))


def amap_route_segment(
    origin: dict[str, Any],
    destination: dict[str, Any],
    mode: str,
) -> dict[str, Any] | None:
    env = read_env(ENV_PATH)
    api_key = env.get("AMAP_WEB_SERVICE_KEY", "")
    if not api_key:
        return None
    cache_key = (
        mode,
        round(float(origin["longitude"]), 5),
        round(float(origin["latitude"]), 5),
        round(float(destination["longitude"]), 5),
        round(float(destination["latitude"]), 5),
    )
    if cache_key in ROUTE_CACHE:
        return ROUTE_CACHE[cache_key]
    endpoint = {
        "walk": "walking",
        "transit": "transit/integrated",
        "taxi": "driving",
    }[mode]
    params = {
        "key": api_key,
        "origin": f"{origin['longitude']:.6f},{origin['latitude']:.6f}",
        "destination": (
            f"{destination['longitude']:.6f},{destination['latitude']:.6f}"
        ),
        "show_fields": "cost",
    }
    if mode == "transit":
        params.update({"city1": "520100", "city2": "520100"})
    if mode == "taxi":
        params["strategy"] = "32"
    security_secret = env.get("AMAP_WEB_SERVICE_SECURITY_SECRET", "")
    if security_secret:
        signature_source = urllib.parse.urlencode(sorted(params.items()))
        params["sig"] = hashlib.md5(
            (signature_source + security_secret).encode("utf-8")
        ).hexdigest()
    base_url = env.get("AMAP_WEB_SERVICE_BASE_URL", "https://restapi.amap.com")
    url = (
        base_url.rstrip("/")
        + f"/v5/direction/{endpoint}?"
        + urllib.parse.urlencode(params)
    )
    try:
        payload = read_amap_json(url, timeout=3)
        if str(payload.get("status")) != "1":
            return None
        route = payload.get("route") or {}
        options = route.get("transits") if mode == "transit" else route.get("paths")
        option = (options or [])[0]
        distance = float(option.get("distance") or 0)
        duration = float((option.get("cost") or {}).get("duration") or 0)
        if not distance or not duration:
            return None
        result = {
            "minutes": max(1, round(duration / 60)),
            "distance_km": round(distance / 1000, 1),
        }
        ROUTE_CACHE[cache_key] = result
        return result
    except (
        OSError,
        KeyError,
        IndexError,
        TypeError,
        ValueError,
        json.JSONDecodeError,
        urllib.error.URLError,
    ):
        return None


def forecast_for_date(weather: dict[str, Any], target: date) -> dict[str, Any] | None:
    days = weather.get("days") or []
    exact = next(
        (item for item in days if str(item.get("date") or "") == target.isoformat()),
        None,
    )
    if exact:
        return exact
    today = datetime.now().date()
    offset = (target - today).days
    if 0 <= offset < len(days):
        return days[offset]
    return None


def weather_forecast() -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    if (
        WEATHER_CACHE["value"] is not None
        and WEATHER_CACHE["expires_at"] is not None
        and WEATHER_CACHE["expires_at"] > now
    ):
        return WEATHER_CACHE["value"]
    env = read_env(ENV_PATH)
    key = env.get("AMAP_WEB_SERVICE_KEY", "")
    if not key:
        return {"available": False, "summary": "天气服务未配置", "days": []}
    params = {"city": "520100", "extensions": "all", "key": key}
    security_secret = env.get("AMAP_WEB_SERVICE_SECURITY_SECRET", "")
    if security_secret:
        signature_source = urllib.parse.urlencode(sorted(params.items()))
        params["sig"] = hashlib.md5(
            (signature_source + security_secret).encode("utf-8")
        ).hexdigest()
    query = urllib.parse.urlencode(params)
    try:
        payload = read_amap_json(
            f"https://restapi.amap.com/v3/weather/weatherInfo?{query}",
            timeout=5,
        )
        forecasts = (payload.get("forecasts") or [{}])[0].get("casts") or []
        amap_days = [
            {
                "date": item.get("date", ""),
                "day_weather": item.get("dayweather", ""),
                "night_weather": item.get("nightweather", ""),
                "day_temp": item.get("daytemp", ""),
                "night_temp": item.get("nighttemp", ""),
                "rain": any(
                    marker in f"{item.get('dayweather', '')}{item.get('nightweather', '')}"
                    for marker in ("雨", "雪", "雷")
                ),
                "source": "amap",
            }
            for item in forecasts[:4]
        ]
        merged = {item["date"]: item for item in amap_days}
        try:
            for item in extended_weather_forecast():
                merged.setdefault(item["date"], item)
        except (
            OSError,
            ValueError,
            TypeError,
            KeyError,
            json.JSONDecodeError,
            urllib.error.URLError,
        ):
            pass
        days = [merged[key] for key in sorted(merged)][:16]
        result = {
            "available": bool(days),
            "summary": (
                f"{days[0]['day_weather']}，{days[0]['night_temp']}–{days[0]['day_temp']}℃"
                if days
                else "暂无天气预报"
            ),
            "days": days,
        }
        WEATHER_CACHE.update(
            {"value": result, "expires_at": now + timedelta(minutes=30)}
        )
        return result
    except (
        OSError,
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
    ) as exc:
        result = {
            "available": False,
            "summary": "暂未获取到天气数据",
            "days": [],
        }
        WEATHER_CACHE.update(
            {"value": result, "expires_at": now + timedelta(minutes=5)}
        )
        return result


def zodiac_from_birthdate(value: str) -> str:
    try:
        date = datetime.strptime(value, "%Y-%m-%d")
    except (TypeError, ValueError):
        return ""
    signs = [
        (1, 20, "水瓶座"), (2, 19, "双鱼座"), (3, 21, "白羊座"),
        (4, 20, "金牛座"), (5, 21, "双子座"), (6, 22, "巨蟹座"),
        (7, 23, "狮子座"), (8, 23, "处女座"), (9, 23, "天秤座"),
        (10, 24, "天蝎座"), (11, 23, "射手座"), (12, 22, "摩羯座"),
    ]
    month, day = date.month, date.day
    current = signs[month - 1]
    return current[2] if day >= current[1] else signs[(month + 10) % 12][2]


def travel_persona(payload: dict[str, Any]) -> dict[str, Any]:
    enabled = bool(payload.get("persona_enabled", True))
    raw_dimensions = payload.get("travel_profile") or {}
    dimensions = {}
    if isinstance(raw_dimensions, dict):
        for key, value in raw_dimensions.items():
            try:
                dimensions[str(key)] = max(0, min(100, round(float(value))))
            except (TypeError, ValueError):
                continue
    planning = dimensions.get("planning", 50)
    zodiac = (
        zodiac_from_birthdate(str(payload.get("birth_date") or ""))
        if enabled
        else ""
    )
    return {
        "enabled": enabled,
        "code": str(payload.get("persona_code") or ("FLEX" if enabled else "FREE"))[:8],
        "name": str(payload.get("persona_name") or ("临时改道天选之人" if enabled else "自由旅行模式"))[:30],
        "secondary": str(payload.get("secondary_persona") or "ROAM")[:8],
        "dimensions": dimensions,
        "structured": planning >= 58 if enabled else payload.get("pace") != "relaxed",
        "zodiac": zodiac,
        "tone": (
            "精确、按时间执行"
            if planning >= 58
            else "留有弹性、允许临时调整"
        ),
    }


def score_poi(poi: dict[str, Any], payload: dict[str, Any]) -> float:
    interests = list(payload.get("interests") or ["culture", "nature"])
    interests.extend(purpose_interests(str(payload.get("purpose_text") or "")))
    score = sum(18 for tag in interests if tag in poi["tags"])
    profile = payload.get("_profile") or {}
    dimensions = profile.get("dimensions") or {}
    dimension_tags = {
        "nature": "nature",
        "history": "culture",
        "cultureDepth": "culture",
        "ethnic": "culture",
        "photography": "photography",
        "adventure": "adventure",
        "comfort": "relax",
        "participation": "family",
    }
    for dimension, tag in dimension_tags.items():
        if tag in poi["tags"]:
            score += (float(dimensions.get(dimension, 50)) - 50) * 0.16
    score += 14 if poi["l2_status"] == "verified" else 2
    score += min(float(poi.get("confidence") or 0), 1) * 10
    if poi["l2_status"] == "verified":
        score += (float(dimensions.get("popular", 50)) - 50) * 0.08
    else:
        score += (float(dimensions.get("novelty", 50)) - 50) * 0.08
    group = payload.get("group", "couple")
    if group == "family" and "family" in poi["tags"]:
        score += 14
    if group == "elderly" and any(
        x in poi["name"] for x in ("博物馆", "温泉", "古镇", "公园")
    ):
        score += 12
    if payload.get("pace") == "relaxed" and poi["duration"] <= 120:
        score += 6
    priority = payload.get("priority")
    if priority == "classic":
        score += 12 if poi["l2_status"] == "verified" else -3
        score += CORE_POI_BONUS.get(poi["name"], 0) * 0.8
    elif priority == "hidden":
        score += 10 if poi["l2_status"] != "verified" else -2
    elif priority == "comfort":
        score += 10 if poi["duration"] <= 120 or poi["rain_suitable"] else -5
    elif priority == "atmosphere":
        score += 11 if any(tag in poi["tags"] for tag in ("photography", "relax")) else 0
    zodiac = str(profile.get("zodiac") or "")
    score += sum(
        1 for tag in ZODIAC_PREFERENCES.get(zodiac, []) if tag in poi["tags"]
    )
    weather = payload.get("_weather") or {}
    rainy = bool((weather.get("days") or [{}])[0].get("rain"))
    if rainy:
        weather_flex = float(dimensions.get("weatherFlex", 50))
        score += 18 if poi["rain_suitable"] else -(30 - weather_flex * 0.12)
    score += CORE_POI_BONUS.get(poi["name"], 0)
    city_center = payload.get("_start_point") or start_point(payload)
    distance_penalty = 0.45 if int(payload.get("days") or 2) <= 2 else 0.2
    score -= haversine(poi, city_center) * distance_penalty
    return score


def purpose_interests(text: str) -> list[str]:
    mapping = {
        "culture": ["文化", "历史", "博物馆", "非遗", "建筑"],
        "nature": ["自然", "山水", "公园", "森林", "湖"],
        "family": ["孩子", "亲子", "家庭", "互动"],
        "photography": ["摄影", "拍照", "出片", "夜景"],
        "relax": ["放松", "休闲", "度假", "温泉", "慢"],
        "adventure": ["徒步", "探险", "刺激", "户外", "漂流"],
    }
    return [
        interest
        for interest, markers in mapping.items()
        if any(marker in text for marker in markers)
    ]


def route_plan(payload: dict[str, Any]) -> dict[str, Any]:
    dates = trip_dates(payload)
    days = len(dates)
    profile = travel_persona(payload)
    weather = weather_forecast()
    origins = lodging_points(payload, dates)
    origin = origins[0]
    payload = {
        **payload,
        "days": days,
        "_weather": weather,
        "_profile": profile,
        "_start_point": origin,
        "_trip_dates": dates,
    }
    eligible = [
        poi
        for poi in POIS
        if poi["route_eligible"] == "true" or poi["l2_status"] == "verified"
    ]
    ranked = sorted(
        eligible,
        key=lambda poi: score_poi(poi, payload),
        reverse=True,
    )
    profile_pace = float(profile["dimensions"].get("pace", 50))
    stops_per_day = 3 if payload.get("pace") == "relaxed" or profile_pace < 42 else 4
    selected_count = days * stops_per_day
    must_visit_ids = {
        str(item) for item in (payload.get("must_visit_ids") or []) if str(item)
    }
    must_visits = [
        {**POI_BY_ID[poi_id], "_must_visit": True}
        for poi_id in must_visit_ids
        if poi_id in POI_BY_ID
    ]
    ranked_extras = [
        {**poi, "_must_visit": False}
        for poi in ranked
        if poi["map_poi_id"] not in must_visit_ids
    ]
    selected = must_visits + ranked_extras[: max(0, selected_count - len(must_visits))]
    day_groups = geographic_clusters(selected, days)
    day_groups = match_groups_to_origins(day_groups, origins)

    result_days = []
    for day_index, group in enumerate(day_groups, start=1):
        if not group:
            continue
        origin = origins[day_index - 1]
        required = [item for item in group if item.get("_must_visit")]
        ordered = [
            min(required or group, key=lambda item: haversine(origin, item))
        ]
        group.remove(ordered[0])
        while group:
            current = ordered[-1]
            next_poi = min(
                group,
                key=lambda item: (
                    not item.get("_must_visit"),
                    haversine(current, item) + haversine(item, origin) * 0.35,
                ),
            )
            group.remove(next_poi)
            ordered.append(next_poi)

        day_start = str(payload.get("day_start") or "09:00")
        day_end = str(payload.get("day_end") or "19:00")
        try:
            start_hour, start_minute = (int(part) for part in day_start.split(":", 1))
            end_hour, end_minute = (int(part) for part in day_end.split(":", 1))
        except ValueError:
            start_hour, start_minute, end_hour, end_minute = 9, 0, 19, 0
        clock = start_hour * 60 + start_minute
        end_limit = end_hour * 60 + end_minute
        stops = []
        visited_pois = []
        previous = origin
        lunch_added = False
        for poi in ordered:
            transport, travel, distance_from_previous, traffic_source = (
                segment_transport(previous, poi)
            )
            clock += travel
            if not lunch_added and clock >= 12 * 60:
                clock += 60
                lunch_added = True
            start = clock
            end = start + poi["duration"]
            return_mode, return_estimate = segment_transport_estimate(
                haversine(poi, origin)
            )
            if (
                end + return_estimate > end_limit
                and len(stops) >= 2
                and not poi.get("_must_visit")
            ):
                continue
            insight = recent_insight(poi)
            weather_tip = poi_weather_tip(poi, weather, dates[day_index - 1])
            guide = play_guide(poi, profile, insight)
            stops.append(
                {
                    "id": poi["map_poi_id"],
                    "name": poi["name"],
                    "district": poi["district"],
                    "address": poi["address"],
                    "longitude": poi["longitude"],
                    "latitude": poi["latitude"],
                    "start": minutes_text(start, profile["structured"]),
                    "end": minutes_text(end, profile["structured"]),
                    "duration": poi["duration"],
                    "travel_minutes": travel,
                    "travel_distance_km": round(distance_from_previous, 1),
                    "transport": transport,
                    "traffic_source": traffic_source,
                    "must_visit": bool(poi.get("_must_visit")),
                    "tags": poi["tags"],
                    "play_tips": guide["overview"],
                    "play_guide": guide,
                    "weather_tip": weather_tip,
                    "insight": insight,
                }
            )
            visited_pois.append(poi)
            clock = end + 15
            if not lunch_added and end >= 11 * 60 + 30:
                clock += 60
                lunch_added = True
            previous = poi
        return_trip = None
        if stops:
            return_mode, return_minutes, return_distance, return_source = (
                segment_transport(previous, origin)
            )
            return_departure = clock
            return_arrival = return_departure + return_minutes
            return_trip = {
                "from": stops[-1]["name"],
                "to": origin["name"],
                "depart": minutes_text(return_departure, True),
                "arrive": minutes_text(return_arrival, True),
                "travel_minutes": return_minutes,
                "travel_distance_km": return_distance,
                "transport": return_mode,
                "traffic_source": return_source,
            }
        route_distance = round(
            sum(float(stop["travel_distance_km"]) for stop in stops)
            + float((return_trip or {}).get("travel_distance_km") or 0),
            1,
        )
        result_days.append(
            {
                "day": day_index,
                "date": dates[day_index - 1].isoformat(),
                "date_label": dates[day_index - 1].strftime("%m月%d日"),
                "departure_time": f"{start_hour:02d}:{start_minute:02d}",
                "weather": forecast_for_date(weather, dates[day_index - 1]),
                "theme": day_theme(stops, str(payload.get("group") or "")),
                "stops": stops,
                "origin": origin,
                "return_trip": return_trip,
                "distance_km": route_distance,
            }
        )
    plan = {
        "plan_id": f"GY-{datetime.now().strftime('%H%M%S')}",
        "city": "贵阳",
        "profile": profile,
        "weather": weather,
        "start_point": origins[0],
        "lodgings": origins,
        "trip_start": dates[0].isoformat(),
        "trip_end": dates[-1].isoformat(),
        "summary": (
            f"为 {payload.get('people', 2)} 人安排 {days} 天贵阳行程。"
        ),
        "days": result_days,
    }
    if payload.get("ai_enabled"):
        ai_enrich_plan(plan, payload)
    return plan


def ai_enrich_plan(plan: dict[str, Any], payload: dict[str, Any]) -> None:
    env = read_env(ENV_PATH)
    api_key = env.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        plan["ai_status"] = "not_configured"
        return
    stops = [
        {
            "id": stop["id"],
            "name": stop["name"],
            "duration": stop["duration"],
            "weather_tip": stop["weather_tip"],
        }
        for day in plan["days"]
        for stop in day["stops"]
    ]
    prompt = {
        "profile": {
            "qianbti": plan["profile"]["code"],
            "persona_name": plan["profile"]["name"],
            "dimensions": plan["profile"]["dimensions"],
            "group": payload.get("group_text"),
            "purpose": payload.get("purpose_text"),
            "zodiac": plan["profile"]["zodiac"],
        },
        "weather": plan["weather"].get("summary"),
        "stops": stops,
        "rules": [
            "不得修改路线顺序、时间和事实",
            "每个建议不超过45字",
            "规划需求分高时建议更具体，分低时保留替代方案",
            "星座仅用于轻松表达，不宣称科学预测",
        ],
    }
    body = {
        "model": env.get("DEEPSEEK_MODEL", "deepseek-chat"),
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是旅游路线讲解助手。只返回JSON："
                    '{"summary":"string","tips":{"poi_id":"string"}}'
                ),
            },
            {
                "role": "user",
                "content": json.dumps(prompt, ensure_ascii=False),
            },
        ],
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "stream": False,
    }
    request = urllib.request.Request(
        env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/")
        + "/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "QianTour-AI/0.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            response_body = json.loads(response.read().decode("utf-8"))
        content = response_body["choices"][0]["message"]["content"]
        enriched = json.loads(content)
        tips = enriched.get("tips") or {}
        for day in plan["days"]:
            for stop in day["stops"]:
                if tips.get(stop["id"]):
                    stop["play_tips"] = str(tips[stop["id"]])
                    stop["play_guide"]["overview"] = stop["play_tips"]
        if enriched.get("summary"):
            plan["summary"] = str(enriched["summary"])
        plan["ai_status"] = "completed"
    except (
        OSError,
        KeyError,
        IndexError,
        ValueError,
        json.JSONDecodeError,
        urllib.error.URLError,
    ) as exc:
        plan["ai_status"] = "fallback"
        plan["ai_error"] = str(exc)


def poi_weather_tip(
    poi: dict[str, Any],
    weather: dict[str, Any],
    target_date: date,
) -> str:
    forecast = forecast_for_date(weather, target_date)
    if not forecast:
        return "暂无实时天气，出发前请再次确认"
    if forecast.get("rain"):
        if poi["rain_suitable"]:
            return f"{forecast['day_weather']}：该目的地雨天仍可考虑"
        return f"{forecast['day_weather']}：户外体验可能受影响，建议准备替代点"
    return f"{forecast['day_weather']}，约 {forecast['night_temp']}–{forecast['day_temp']}℃"


def geographic_clusters(
    pois: list[dict[str, Any]],
    cluster_count: int,
) -> list[list[dict[str, Any]]]:
    if cluster_count <= 1:
        return [pois]
    longitude_span = max(p["longitude"] for p in pois) - min(
        p["longitude"] for p in pois
    )
    latitude_span = max(p["latitude"] for p in pois) - min(
        p["latitude"] for p in pois
    )
    axis = "longitude" if longitude_span > latitude_span * 1.2 else "latitude"
    ordered = sorted(pois, key=lambda poi: poi[axis])
    groups = []
    for index in range(cluster_count):
        start = round(index * len(ordered) / cluster_count)
        end = round((index + 1) * len(ordered) / cluster_count)
        groups.append(ordered[start:end])
    return groups


def match_groups_to_origins(
    groups: list[list[dict[str, Any]]],
    origins: list[dict[str, Any]],
) -> list[list[dict[str, Any]]]:
    remaining = [group for group in groups if group]
    matched = []
    for origin in origins:
        if not remaining:
            matched.append([])
            continue
        nearest_index = min(
            range(len(remaining)),
            key=lambda index: sum(
                haversine(origin, poi) for poi in remaining[index]
            )
            / len(remaining[index]),
        )
        matched.append(remaining.pop(nearest_index))
    matched.extend(remaining)
    return matched


def minutes_text(value: int, structured: bool) -> str:
    hour, minute = divmod(value, 60)
    if structured:
        return f"{hour:02d}:{minute:02d}"
    end = value + 30
    end_hour, end_minute = divmod(end, 60)
    return f"{hour:02d}:{minute:02d}–{end_hour:02d}:{end_minute:02d}"


def play_guide(
    poi: dict[str, Any],
    profile: dict[str, Any],
    insight: dict[str, Any],
) -> dict[str, Any]:
    highlights = [
        item
        for item in (insight.get("highlights") or [])
        if isinstance(item, dict) and str(item.get("text") or "").strip()
    ]
    return {
        "overview": "",
        "steps": highlights,
        "highlight_tip": "",
        "best_for": "",
        "reminder": insight.get("advice") or "",
    }
def day_theme(stops: list[dict[str, Any]], group: str = "") -> str:
    tags = Counter(tag for stop in stops for tag in stop["tags"])
    if group != "family":
        tags.pop("family", None)
    labels = {
        "culture": "人文贵阳",
        "nature": "山水慢游",
        "family": "亲子探索",
        "photography": "城市光影",
        "relax": "松弛度假",
        "adventure": "户外探索",
    }
    if not tags:
        return "城市探索" if group == "solo" else "贵阳精选"
    return labels.get(tags.most_common(1)[0][0], "贵阳精选")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/health":
            self.send_json(
                {
                    "status": "ok",
                    "poi_count": len(POIS),
                    "recent_insights": database_stats(RECENT_INSIGHT_DB),
                }
            )
            return
        if path == "/api/pois":
            self.send_json({"items": POIS})
            return
        if path == "/api/amap/search":
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            keywords = str((query.get("keywords") or [""])[0])
            self.send_json({"items": amap_place_search(keywords)})
            return
        poi_match = re.fullmatch(r"/api/pois/([^/]+)", path)
        if poi_match:
            poi = POI_BY_ID.get(urllib.parse.unquote(poi_match.group(1)))
            if not poi:
                self.send_json({"error": "POI not found"}, status=404)
                return
            self.send_json(
                {
                    **poi,
                    "recent_insight": recent_insight(poi),
                }
            )
            return
        insight_match = re.fullmatch(
            r"/api/recent-insights/([^/]+)",
            path,
        )
        if insight_match:
            poi = POI_BY_ID.get(
                urllib.parse.unquote(insight_match.group(1))
            )
            if not poi:
                self.send_json({"error": "POI not found"}, status=404)
                return
            self.send_json(recent_insight(poi))
            return
        if path == "/config.js":
            env = read_env(FRONTEND / ".env.local")
            payload = {
                "amapKey": env.get("VITE_AMAP_JS_API_KEY", ""),
                "amapSecurityCode": env.get(
                    "VITE_AMAP_JS_SECURITY_CODE",
                    "",
                ),
            }
            content = (
                "window.QIANTOUR_CONFIG = "
                + json.dumps(payload, ensure_ascii=False)
                + ";\n"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header(
                "Content-Type",
                "application/javascript; charset=utf-8",
            )
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return
        if path == "/":
            path = "/index.html"
        target = (FRONTEND / path.lstrip("/")).resolve()
        if FRONTEND.resolve() not in target.parents or not target.is_file():
            self.send_error(404)
            return
        content = target.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type",
            mimetypes.guess_type(target.name)[0] or "application/octet-stream",
        )
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path != "/api/plans":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            self.send_json(route_plan(payload))
        except (ValueError, json.JSONDecodeError) as exc:
            self.send_json({"error": str(exc)}, status=400)

    def send_json(self, payload: Any, status: int = 200) -> None:
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[web] {format % args}")


POIS = load_pois()
POI_BY_ID = {poi["map_poi_id"]: poi for poi in POIS}


def main() -> None:
    host = os.getenv("QIANTOUR_HOST", "127.0.0.1")
    port = int(os.getenv("QIANTOUR_PORT", "8000"))
    print(f"QianTour AI running at http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
