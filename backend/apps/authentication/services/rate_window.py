"""Cache-backed sliding / calendar windows that work on FileBasedCache (no incr)."""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.cache import cache
from django.utils import timezone
from django.utils.dateparse import parse_datetime

TEHRAN = ZoneInfo("Asia/Tehran")


def to_persian_digits(value: str) -> str:
    return value.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def parse_event_times(raw: object) -> list[datetime]:
    if not raw:
        return []
    if isinstance(raw, list):
        out: list[datetime] = []
        for item in raw:
            if isinstance(item, datetime):
                out.append(item if timezone.is_aware(item) else timezone.make_aware(item))
            elif isinstance(item, str):
                parsed = parse_datetime(item)
                if parsed is not None:
                    out.append(parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed))
        return out
    return []


def sliding_count(key: str, *, window_seconds: int, now: datetime | None = None) -> int:
    now = now or timezone.now()
    cutoff = now - timedelta(seconds=window_seconds)
    events = [ts for ts in parse_event_times(cache.get(key)) if ts > cutoff]
    return len(events)


def sliding_record(
    key: str,
    *,
    window_seconds: int,
    now: datetime | None = None,
) -> int:
    """Append an event and return the count inside the sliding window."""
    now = now or timezone.now()
    cutoff = now - timedelta(seconds=window_seconds)
    events = [ts for ts in parse_event_times(cache.get(key)) if ts > cutoff]
    events.append(now)
    cache.set(
        key,
        [ts.isoformat() for ts in events],
        timeout=max(window_seconds + 60, 60),
    )
    return len(events)


def get_lock_until(key: str) -> datetime | None:
    raw = cache.get(key)
    if not raw:
        return None
    if isinstance(raw, datetime):
        return raw if timezone.is_aware(raw) else timezone.make_aware(raw)
    if isinstance(raw, str):
        parsed = parse_datetime(raw)
        if parsed is None:
            return None
        return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)
    return None


def set_lock_until(key: str, until: datetime) -> None:
    remaining = int((until - timezone.now()).total_seconds())
    timeout = max(remaining, 1)
    cache.set(key, until.isoformat(), timeout=timeout)


def clear_keys(*keys: str) -> None:
    for key in keys:
        cache.delete(key)


def tehran_now(now: datetime | None = None) -> datetime:
    current = now or timezone.now()
    return current.astimezone(TEHRAN)


def format_tehran_hm(when: datetime) -> str:
    local = when.astimezone(TEHRAN)
    return to_persian_digits(local.strftime("%H:%M"))


def site_day_key(prefix: str, now: datetime | None = None) -> tuple[str, int]:
    """Return cache key for Tehran calendar day and seconds until next midnight."""
    local = tehran_now(now)
    day = local.date().isoformat()
    tomorrow = datetime(
        year=local.year,
        month=local.month,
        day=local.day,
        tzinfo=TEHRAN,
    ) + timedelta(days=1)
    ttl = max(int((tomorrow - local).total_seconds()), 60)
    return f"{prefix}:{day}", ttl


def calendar_day_count(key: str) -> int:
    raw = cache.get(key)
    if raw is None:
        return 0
    try:
        return int(raw)
    except (TypeError, ValueError):
        return 0


def calendar_day_incr(key: str, *, ttl_seconds: int) -> int:
    current = calendar_day_count(key) + 1
    cache.set(key, current, timeout=ttl_seconds)
    return current
