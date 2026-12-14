"""Timezone-aware reset-calendar math.

All datetimes handled here are timezone-aware. Reset rules carry their own
IANA timezone name (e.g. ``Asia/Shanghai``) so a weekly Saturday 08:00 reset
stays at 08:00 local wall-clock time regardless of where the user runs the
tool.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python >= 3.9 always has zoneinfo
    ZoneInfo = None  # type: ignore[assignment]

# Fixed-offset fallbacks for environments without tzdata. Only zones used by
# the bundled presets are listed; anything else raises a clear error.
_FIXED_FALLBACKS = {
    "UTC": timezone.utc,
    "Asia/Shanghai": timezone(timedelta(hours=8), name="Asia/Shanghai"),
}


def load_timezone(name: str):
    """Return a tzinfo for an IANA name, with a small fixed-offset fallback."""
    if ZoneInfo is not None:
        try:
            return ZoneInfo(name)
        except Exception:
            pass
    if name in _FIXED_FALLBACKS:
        return _FIXED_FALLBACKS[name]
    raise ValueError(
        f"cannot load timezone {name!r}; install tzdata or use one of "
        f"{sorted(_FIXED_FALLBACKS)}"
    )


def parse_iso(value: str) -> datetime:
    """Parse an ISO-8601 datetime; naive values are treated as UTC."""
    if not isinstance(value, str):
        raise ValueError(f"invalid ISO-8601 datetime: {value!r}")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(
            f"invalid ISO-8601 datetime: {value!r} "
            "(expected e.g. 2026-12-14T10:30:00Z)"
        ) from None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _weekly_candidate(rule: dict, base: datetime) -> datetime:
    """The reset instant in the same week as ``base`` (in the rule's zone)."""
    tz = load_timezone(rule.get("timezone", "UTC"))
    local = base.astimezone(tz)
    weekday = int(rule["weekday"])
    delta_days = (weekday - local.weekday()) % 7
    candidate = (local + timedelta(days=delta_days)).replace(
        hour=int(rule.get("hour", 0)),
        minute=int(rule.get("minute", 0)),
        second=0,
        microsecond=0,
    )
    return candidate


def _monthly_candidate(rule: dict, base: datetime) -> datetime:
    tz = load_timezone(rule.get("timezone", "UTC"))
    local = base.astimezone(tz)
    return local.replace(
        day=int(rule.get("day", 1)),
        hour=int(rule.get("hour", 0)),
        minute=int(rule.get("minute", 0)),
        second=0,
        microsecond=0,
    )


def next_reset(rule: dict | None, now: datetime) -> datetime | None:
    """First reset instant strictly after ``now``, or None for no calendar."""
    if not rule or rule.get("type") in (None, "none"):
        return None
    if rule["type"] == "weekly":
        candidate = _weekly_candidate(rule, now)
        if candidate <= now:
            candidate += timedelta(days=7)
        return candidate
    if rule["type"] == "monthly":
        candidate = _monthly_candidate(rule, now)
        if candidate <= now:
            tz = load_timezone(rule.get("timezone", "UTC"))
            local = now.astimezone(tz)
            year, month = (local.year + 1, 1) if local.month == 12 else (local.year, local.month + 1)
            candidate = local.replace(
                year=year,
                month=month,
                day=int(rule.get("day", 1)),
                hour=int(rule.get("hour", 0)),
                minute=int(rule.get("minute", 0)),
                second=0,
                microsecond=0,
            )
        return candidate
    raise ValueError(f"unsupported reset type: {rule.get('type')!r}")


def last_reset(rule: dict | None, now: datetime) -> datetime | None:
    """Most recent reset instant at or before ``now`` (current period start)."""
    nxt = next_reset(rule, now)
    if nxt is None:
        return None
    if rule["type"] == "weekly":
        return nxt - timedelta(days=7)
    # monthly: step back one month from the next reset
    tz = load_timezone(rule.get("timezone", "UTC"))
    local = nxt.astimezone(tz)
    year, month = (local.year - 1, 12) if local.month == 1 else (local.year, local.month - 1)
    return local.replace(year=year, month=month)


def format_countdown(delta: timedelta | None) -> str:
    """Human countdown such as ``2d 3h`` or ``5h 12m``; ``-`` when unknown."""
    if delta is None:
        return "-"
    total_minutes = int(delta.total_seconds() // 60)
    if total_minutes < 0:
        return "overdue"
    days, rem = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(rem, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def format_minutes(minutes: float | None) -> str:
    if minutes is None:
        return "-"
    minutes = float(minutes)
    if minutes >= 60:
        return f"{minutes / 60:.1f}h"
    return f"{minutes:.0f}m"
