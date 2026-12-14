"""Ledger storage, usage accounting, and warning logic."""

from __future__ import annotations

import copy
import json
import os
from datetime import datetime, timedelta, timezone

from .presets import PRESETS, get_preset
from .timeutil import format_countdown, format_minutes, last_reset, next_reset, now_utc, parse_iso, to_iso

LEDGER_VERSION = 1
DEFAULT_FILENAME = "free-tier-ledger.json"


class LedgerError(Exception):
    """Raised for ledger problems a user can fix (missing file, bad JSON...)."""


def _parse_field(value, *, platform: str, field: str) -> datetime:
    """Parse a datetime stored in the ledger, naming the bad field on error."""
    try:
        return parse_iso(value)
    except ValueError as exc:
        raise LedgerError(f"{platform}: bad {field} in ledger: {exc}") from exc


# ---------------------------------------------------------------------------
# Creation / persistence
# ---------------------------------------------------------------------------

def create_ledger(now: datetime | None = None) -> dict:
    now = now or now_utc()
    platforms = {}
    for name, preset in PRESETS.items():
        state = copy.deepcopy(preset)
        state["entries"] = []
        state["sessions"] = []
        state["last_active_at"] = None
        platforms[name] = state
    return {
        "version": LEDGER_VERSION,
        "created_at": to_iso(now),
        "platforms": platforms,
    }


def load_ledger(path: str) -> dict:
    if not os.path.exists(path):
        raise LedgerError(
            f"ledger not found: {path}\nRun `ftl init --file {path}` first."
        )
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except json.JSONDecodeError as exc:
        raise LedgerError(f"ledger is not valid JSON: {path} ({exc})") from exc
    if not isinstance(data, dict) or "platforms" not in data:
        raise LedgerError(f"ledger has an unexpected shape: {path}")
    return data


def save_ledger(path: str, ledger: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def platform_state(ledger: dict, name: str) -> dict:
    platforms = ledger.get("platforms", {})
    if name not in platforms:
        known = ", ".join(sorted(platforms)) or "(none)"
        raise LedgerError(f"platform {name!r} is not in this ledger; present: {known}")
    return platforms[name]


# ---------------------------------------------------------------------------
# Usage accounting
# ---------------------------------------------------------------------------

def used_in_period(state: dict, now: datetime, name: str = "platform") -> float:
    """Minutes logged since the current period started (all time if no reset)."""
    period_start = last_reset(state.get("reset"), now)
    total = 0.0
    for entry in state.get("entries", []):
        ts = _parse_field(entry.get("ts"), platform=name, field="entry 'ts'")
        if period_start is None or ts >= period_start:
            if ts <= now:
                total += float(entry.get("minutes", 0))
    return total


def open_session(state: dict) -> dict | None:
    for session in reversed(state.get("sessions", [])):
        if session.get("stopped_at") is None:
            return session
    return None


def log_usage(ledger: dict, name: str, minutes: float, note: str = "",
              now: datetime | None = None, source: str = "manual") -> dict:
    if minutes <= 0:
        raise LedgerError("minutes must be a positive number")
    now = now or now_utc()
    state = platform_state(ledger, name)
    entry = {"ts": to_iso(now), "minutes": float(minutes), "note": note, "source": source}
    state.setdefault("entries", []).append(entry)
    state["last_active_at"] = to_iso(now)
    return entry


def start_session(ledger: dict, name: str, note: str = "",
                  now: datetime | None = None) -> dict:
    now = now or now_utc()
    state = platform_state(ledger, name)
    if open_session(state) is not None:
        raise LedgerError(
            f"{name} already has an open session; stop it first with "
            f"`ftl log {name} --stop`"
        )
    session = {"started_at": to_iso(now), "stopped_at": None, "note": note}
    state.setdefault("sessions", []).append(session)
    state["last_active_at"] = to_iso(now)
    return session


def stop_session(ledger: dict, name: str, note: str = "",
                 now: datetime | None = None) -> tuple[dict, float]:
    now = now or now_utc()
    state = platform_state(ledger, name)
    session = open_session(state)
    if session is None:
        raise LedgerError(f"{name} has no open session to stop")
    started = _parse_field(
        session.get("started_at"), platform=name, field="session 'started_at'"
    )
    minutes = max(0.0, (now - started).total_seconds() / 60.0)
    session["stopped_at"] = to_iso(now)
    if note:
        session["note"] = note
    if minutes > 0:
        log_usage(ledger, name, minutes, note=session.get("note", ""),
                  now=now, source="session")
    state["last_active_at"] = to_iso(now)
    return session, minutes


# ---------------------------------------------------------------------------
# Status & warnings
# ---------------------------------------------------------------------------

def platform_status(name: str, state: dict, now: datetime) -> dict:
    quota = state.get("quota_minutes")
    used = used_in_period(state, now, name=name)
    remaining = None if quota is None else max(0.0, float(quota) - used)
    nxt = next_reset(state.get("reset"), now)
    countdown = None if nxt is None else nxt - now
    session = open_session(state)
    running_minutes = None
    if session is not None:
        started = _parse_field(
            session.get("started_at"), platform=name, field="session 'started_at'"
        )
        running_minutes = (now - started).total_seconds() / 60.0
    expires = state.get("credits_expire_at")
    expires_dt = (
        _parse_field(expires, platform=name, field="'credits_expire_at'")
        if expires
        else None
    )
    return {
        "name": name,
        "display_name": state.get("display_name", name),
        "quota_minutes": quota,
        "quota_label": state.get("quota_label", ""),
        "used_minutes": used,
        "remaining_minutes": remaining,
        "next_reset": nxt,
        "countdown": countdown,
        "credits_expire_at": expires_dt,
        "open_session": session,
        "running_minutes": running_minutes,
        "max_session_minutes": state.get("max_session_minutes"),
        "idle_delete_days": state.get("idle_delete_days"),
        "last_active_at": state.get("last_active_at"),
    }


def all_statuses(ledger: dict, now: datetime) -> list[dict]:
    return [
        platform_status(name, state, now)
        for name, state in sorted(ledger.get("platforms", {}).items())
    ]


def collect_warnings(ledger: dict, now: datetime, days: int = 2,
                     idle_minutes: int = 60) -> list[str]:
    """Warnings for resets/expiry within ``days`` and idle-session risks."""
    warnings: list[str] = []
    horizon = timedelta(days=days)
    for status in all_statuses(ledger, now):
        name = status["name"]
        nxt = status["next_reset"]
        if nxt is not None and nxt - now <= horizon:
            warnings.append(
                f"{name}: quota resets in {format_countdown(nxt - now)} "
                f"({to_iso(nxt)}); unused quota does not roll over."
            )
        expires = status["credits_expire_at"]
        if expires is not None:
            if expires <= now:
                warnings.append(f"{name}: credits expired at {to_iso(expires)}.")
            elif expires - now <= horizon:
                warnings.append(
                    f"{name}: credits expire in {format_countdown(expires - now)} "
                    f"({to_iso(expires)})."
                )
        if status["open_session"] is not None:
            running = status["running_minutes"] or 0.0
            max_session = status["max_session_minutes"]
            if max_session and running >= float(max_session):
                warnings.append(
                    f"{name}: session has run {format_minutes(running)}, at/over "
                    f"the {format_minutes(float(max_session))} session cap; "
                    "download outputs and stop it now."
                )
            elif running >= idle_minutes:
                warnings.append(
                    f"{name}: session open for {format_minutes(running)}; if it "
                    "is idle it is burning quota - stop it when done."
                )
        idle_days = status["idle_delete_days"]
        last_active = status["last_active_at"]
        if idle_days and last_active:
            asleep_for = now - _parse_field(
                last_active, platform=name, field="'last_active_at'"
            )
            delete_in = timedelta(days=float(idle_days)) - asleep_for
            if delete_in <= horizon:
                if delete_in <= timedelta(0):
                    warnings.append(
                        f"{name}: idle for {asleep_for.days}d, past the "
                        f"{idle_days}d sleep-deletion limit; check the box now."
                    )
                else:
                    warnings.append(
                        f"{name}: idle for {asleep_for.days}d; deletion in "
                        f"{format_countdown(delete_in)} unless woken."
                    )
        quota = status["quota_minutes"]
        remaining = status["remaining_minutes"]
        if quota and remaining is not None and remaining <= 0.1 * float(quota):
            warnings.append(
                f"{name}: only {format_minutes(remaining)} of "
                f"{format_minutes(float(quota))} left this period."
            )
    return warnings


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_status_table(statuses: list[dict]) -> str:
    header = ("Platform", "Quota", "Used", "Remaining", "Next reset", "In")
    rows = []
    for s in statuses:
        rows.append((
            s["name"],
            format_minutes(s["quota_minutes"]) if s["quota_minutes"] is not None else "dynamic",
            format_minutes(s["used_minutes"]),
            format_minutes(s["remaining_minutes"]) if s["remaining_minutes"] is not None else "-",
            to_iso(s["next_reset"]) if s["next_reset"] else "-",
            format_countdown(s["countdown"]),
        ))
    widths = [max(len(str(r[i])) for r in [header, *rows]) for i in range(len(header))]

    def line(cells) -> str:
        return "  ".join(str(c).ljust(widths[i]) for i, c in enumerate(cells)).rstrip()

    out = [line(header), line(tuple("-" * w for w in widths))]
    out.extend(line(r) for r in rows)
    for s in statuses:
        if s["open_session"] is not None:
            out.append(
                f"  * {s['name']}: session running for "
                f"{format_minutes(s['running_minutes'] or 0)}"
            )
        if s["credits_expire_at"] is not None:
            out.append(f"  * {s['name']}: credits expire {to_iso(s['credits_expire_at'])}")
    return "\n".join(out)


def render_markdown(statuses: list[dict], now: datetime) -> str:
    lines = [
        "## Free-tier quota status",
        "",
        f"_Updated {to_iso(now)} by [free-tier-ledger](https://github.com/cecue01/free-tier-ledger)._",
        "",
        "| Platform | Quota | Used | Remaining | Next reset | Resets in |",
        "|---|---|---|---|---|---|",
    ]
    for s in statuses:
        lines.append(
            "| {name} | {quota} | {used} | {remaining} | {nxt} | {in_} |".format(
                name=s["display_name"],
                quota=format_minutes(s["quota_minutes"]) if s["quota_minutes"] is not None else "dynamic",
                used=format_minutes(s["used_minutes"]),
                remaining=format_minutes(s["remaining_minutes"]) if s["remaining_minutes"] is not None else "-",
                nxt=to_iso(s["next_reset"]) if s["next_reset"] else "-",
                in_=format_countdown(s["countdown"]),
            )
        )
    lines.append("")
    return "\n".join(lines)
