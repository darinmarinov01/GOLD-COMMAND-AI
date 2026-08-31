from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.config import settings


TRACKED_EVENT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("CPI", ["cpi", "consumer price index", "inflation"]),
    ("NFP", ["non-farm payroll", "nonfarm payroll", "nfp"]),
    ("FOMC", ["fomc", "federal open market committee"]),
    ("INTEREST RATE", ["interest rate", "federal funds rate", "rate decision"]),
    ("GDP", ["gdp", "gross domestic product"]),
    ("RETAIL SALES", ["retail sales"]),
]

NEWS_CATEGORIES = ["forex", "general"]


def _normalize_iso(iso_value: str) -> str:
    return iso_value.replace("Z", "+00:00")


def _parse_datetime(value: object) -> datetime | None:
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None

    if not isinstance(value, str) or not value:
        return None

    try:
        return datetime.fromisoformat(_normalize_iso(value)).astimezone(timezone.utc)
    except ValueError:
        pass

    for fmt in ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]:
        try:
            parsed = datetime.strptime(value, fmt)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue

    return None


def _extract_event_rows(payload: object) -> list[dict[str, object]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]

    if not isinstance(payload, dict):
        return []

    for key in ["data", "results", "events", "calendar"]:
        candidate = payload.get(key)
        if isinstance(candidate, list):
            return [item for item in candidate if isinstance(item, dict)]

    return []


def _classify_event(name: str) -> str | None:
    text = name.lower()
    for category, keywords in TRACKED_EVENT_KEYWORDS:
        if any(keyword in text for keyword in keywords):
            return category
    return None


def _finnhub_request(path: str, params: dict[str, object]) -> tuple[object | None, str | None]:
    base_url = settings.finnhub_base_url.rstrip("/")
    query = urlencode({**params, "token": settings.finnhub_api_key})
    url = f"{base_url}{path}?{query}"

    request = Request(
        url,
        headers={
            "accept": "application/json",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=settings.price_request_timeout_sec) as response:
            return json.loads(response.read().decode("utf-8")), None
    except HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        return None, f"Finnhub request failed: HTTP {exc.code} {body[:180]}"
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        return None, f"Finnhub request failed: {exc}"


def _fetch_news_payload() -> tuple[list[dict[str, object]] | None, str | None]:
    all_items: list[dict[str, object]] = []
    seen_ids: set[str] = set()

    for category in NEWS_CATEGORIES:
        payload, error = _finnhub_request("/news", {"category": category})
        if error:
            return None, error
        if not isinstance(payload, list):
            continue

        for item in payload:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("id") or item.get("headline") or item.get("datetime") or "")
            if not item_id or item_id in seen_ids:
                continue
            seen_ids.add(item_id)
            all_items.append(item)

    return all_items, None


def _fetch_calendar_payload() -> tuple[object | None, str | None]:
    if not settings.finnhub_api_key:
        return None, "Missing FINNHUB_API_KEY"

    now = datetime.now(timezone.utc)
    start_date = now.date().isoformat()
    end_date = (now + timedelta(days=3)).date().isoformat()

    payload, error = _finnhub_request(
        "/calendar/economic",
        {
            "from": start_date,
            "to": end_date,
        },
    )
    if error:
        if "HTTP 403" in error:
            news_payload, news_error = _fetch_news_payload()
            if news_error:
                return None, f"{error}; news fallback failed: {news_error}"
            return {"source": "finnhub_news", "items": news_payload}, None
        return None, error

    return payload, None


def build_economic_calendar_summary() -> dict[str, object]:
    payload, error = _fetch_calendar_payload()
    now = datetime.now(timezone.utc)

    if error:
        return {
            "generated_at": now.isoformat(),
            "source": "finnhub",
            "alert_level": "unavailable",
            "alert_message": "Economic calendar feed unavailable. Add API key or retry.",
            "high_impact_soon": False,
            "minutes_to_next_high_impact": None,
            "high_impact_today": False,
            "minutes_to_next_high_impact_today": None,
            "tracked_events_today": 0,
            "high_impact_events_today": 0,
            "tracked": ["CPI", "NFP", "FOMC", "INTEREST RATE", "GDP", "RETAIL SALES"],
            "events": [],
            "provider_note": error,
        }

    effective_source = "finnhub"
    rows = _extract_event_rows(payload)
    if isinstance(payload, dict) and payload.get("source") == "finnhub_news":
        effective_source = "finnhub_news"
        items = payload.get("items")
        if isinstance(items, list):
            rows = [item for item in items if isinstance(item, dict)]
    elif isinstance(payload, dict) and isinstance(payload.get("economicCalendar"), list):
        rows = [item for item in payload.get("economicCalendar", []) if isinstance(item, dict)]

    country_filter = settings.economic_calendar_country_code.strip().upper()

    events: list[dict[str, object]] = []

    for row in rows:
        name = str(row.get("name") or row.get("event") or row.get("headline") or "").strip()
        if not name:
            continue

        category = _classify_event(name)
        if category is None:
            continue

        event_time = _parse_datetime(
            row.get("dateUtc") or row.get("date") or row.get("time") or row.get("datetime") or row.get("updated")
        )
        if event_time is None:
            continue

        country_code = str(row.get("countryCode") or row.get("country") or "").strip().upper()
        if country_filter and country_code and country_code != country_filter:
            continue

        minutes_to_event = int((event_time - now).total_seconds() // 60)
        impact = str(row.get("impact") or row.get("volatility") or "").upper()
        if not impact and row.get("headline"):
            impact = "HIGH" if category in {"CPI", "NFP", "FOMC", "INTEREST RATE"} else "MED"

        if impact == "MEDIUM":
            impact = "MED"
        elif impact == "HIGH":
            impact = "HIGH"
        elif impact == "LOW":
            impact = "LOW"
        elif impact == "NONE":
            impact = "NONE"

        events.append(
            {
                "id": str(row.get("id") or row.get("eventId") or f"{category}-{event_time.isoformat()}"),
                "category": category,
                "name": name,
                "country_code": country_code,
                "date_utc": event_time.isoformat(),
                "minutes_to_event": minutes_to_event,
                "volatility": impact,
                "actual": row.get("actual"),
                "consensus": row.get("consensus") or row.get("estimate"),
                "previous": row.get("previous") or row.get("prev"),
                "unit": row.get("unit"),
            }
        )

    upcoming = [item for item in events if -(24 * 60) <= int(item["minutes_to_event"]) <= (24 * 60)]
    upcoming.sort(key=lambda item: int(item["minutes_to_event"]))
    upcoming = upcoming[: settings.economic_calendar_limit]

    high_impact_soon_candidates = [
        item
        for item in upcoming
        if item["volatility"] == "HIGH" and 0 <= int(item["minutes_to_event"]) <= 15
    ]
    high_impact_today_candidates = [
        item
        for item in upcoming
        if item["volatility"] == "HIGH" and 0 <= int(item["minutes_to_event"]) <= (24 * 60)
    ]

    high_impact_soon = len(high_impact_soon_candidates) > 0
    high_impact_today = len(high_impact_today_candidates) > 0
    minutes_to_next_high_impact = (
        min(int(item["minutes_to_event"]) for item in high_impact_soon_candidates)
        if high_impact_soon_candidates
        else None
    )
    minutes_to_next_high_impact_today = (
        min(int(item["minutes_to_event"]) for item in high_impact_today_candidates)
        if high_impact_today_candidates
        else None
    )

    if high_impact_soon:
        alert_level = "danger"
        alert_message = "High impact event in 15 minutes. Avoid opening positions."
    elif any(item["volatility"] == "HIGH" and 0 <= int(item["minutes_to_event"]) <= 60 for item in upcoming):
        alert_level = "watch"
        alert_message = "High impact event within 60 minutes. Reduce risk and wait for confirmation."
    elif high_impact_today:
        alert_level = "normal"
        alert_message = "High impact event scheduled later today. Plan entries around the macro window."
    else:
        alert_level = "normal"
        alert_message = "No immediate high-impact macro event in the next 60 minutes."

    return {
        "generated_at": now.isoformat(),
        "source": effective_source,
        "alert_level": alert_level,
        "alert_message": alert_message,
        "high_impact_soon": high_impact_soon,
        "minutes_to_next_high_impact": minutes_to_next_high_impact,
        "high_impact_today": high_impact_today,
        "minutes_to_next_high_impact_today": minutes_to_next_high_impact_today,
        "tracked_events_today": len([item for item in upcoming if 0 <= int(item["minutes_to_event"]) <= (24 * 60)]),
        "high_impact_events_today": len(high_impact_today_candidates),
        "tracked": ["CPI", "NFP", "FOMC", "INTEREST RATE", "GDP", "RETAIL SALES"],
        "events": upcoming,
        "provider_note": None,
    }
