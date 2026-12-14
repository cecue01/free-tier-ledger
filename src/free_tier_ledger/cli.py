"""Command-line interface for free-tier-ledger (`ftl`)."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

from . import __version__
from .ledger import (
    DEFAULT_FILENAME,
    LedgerError,
    all_statuses,
    collect_warnings,
    create_ledger,
    load_ledger,
    log_usage,
    render_markdown,
    render_status_table,
    save_ledger,
    start_session,
    stop_session,
)
from .presets import PRESETS, preset_names
from .timeutil import format_minutes, now_utc, parse_iso


def _add_file(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--file",
        default=DEFAULT_FILENAME,
        help=f"ledger JSON path (default: ./{DEFAULT_FILENAME})",
    )


def _add_now(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--now",
        default=None,
        help="override the current time (ISO-8601), mainly for testing",
    )


def _resolve_now(args: argparse.Namespace) -> datetime:
    if not getattr(args, "now", None):
        return now_utc()
    try:
        return parse_iso(args.now)
    except ValueError as exc:
        raise LedgerError(f"invalid --now value: {exc}") from exc


def cmd_init(args: argparse.Namespace) -> int:
    if os.path.exists(args.file) and not args.force:
        raise LedgerError(
            f"{args.file} already exists; pass --force to overwrite it"
        )
    ledger = create_ledger(now=_resolve_now(args))
    save_ledger(args.file, ledger)
    print(f"Created {args.file} with {len(ledger['platforms'])} platform presets:")
    for name in preset_names():
        print(f"  - {name}: {PRESETS[name]['quota_label']}")
    print("Edit credits_expire_at in the JSON where a platform needs one.")
    return 0


def cmd_platforms(args: argparse.Namespace) -> int:
    for name in preset_names():
        p = PRESETS[name]
        print(f"{name} ({p['display_name']})")
        print(f"  quota: {p['quota_label']}")
        reset = p["reset"]
        if reset["type"] == "weekly":
            days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            print(
                f"  reset: weekly {days[reset['weekday']]} "
                f"{reset['hour']:02d}:{reset['minute']:02d} {reset['timezone']}"
            )
        elif reset["type"] == "monthly":
            print(
                f"  reset: monthly day {reset['day']} "
                f"{reset['hour']:02d}:{reset['minute']:02d} {reset['timezone']}"
            )
        else:
            print("  reset: none (dynamic quota or one-shot credit)")
        if p.get("max_session_minutes"):
            print(f"  max session: {format_minutes(float(p['max_session_minutes']))}")
        if p.get("idle_delete_days"):
            print(f"  deleted after {p['idle_delete_days']} days asleep")
        print(f"  notes: {p['notes']}")
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    ledger = load_ledger(args.file)
    now = _resolve_now(args)
    chosen = sum(bool(x) for x in (args.minutes is not None, args.start, args.stop))
    if chosen != 1:
        raise LedgerError("choose exactly one of --minutes, --start, or --stop")
    if args.start:
        session = start_session(ledger, args.platform, note=args.note, now=now)
        save_ledger(args.file, ledger)
        print(f"{args.platform}: session started at {session['started_at']}")
    elif args.stop:
        session, minutes = stop_session(ledger, args.platform, note=args.note, now=now)
        save_ledger(args.file, ledger)
        print(
            f"{args.platform}: session stopped, "
            f"{format_minutes(minutes)} logged"
        )
    else:
        log_usage(ledger, args.platform, args.minutes, note=args.note, now=now)
        save_ledger(args.file, ledger)
        print(f"{args.platform}: logged {format_minutes(float(args.minutes))}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    ledger = load_ledger(args.file)
    now = _resolve_now(args)
    print(render_status_table(all_statuses(ledger, now)))
    warnings = collect_warnings(ledger, now, days=args.days, idle_minutes=args.idle_minutes)
    if warnings:
        print("\nWarnings:")
        for w in warnings:
            print(f"  ! {w}")
    return 0


def cmd_warn(args: argparse.Namespace) -> int:
    ledger = load_ledger(args.file)
    now = _resolve_now(args)
    warnings = collect_warnings(ledger, now, days=args.days, idle_minutes=args.idle_minutes)
    if not warnings:
        print(f"No warnings within {args.days} day(s).")
        return 0
    for w in warnings:
        print(f"! {w}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    ledger = load_ledger(args.file)
    now = _resolve_now(args)
    markdown = render_markdown(all_statuses(ledger, now), now)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(markdown)
        print(f"Wrote {args.output}")
    else:
        print(markdown, end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ftl",
        description=(
            "free-tier-ledger: track free-tier cloud quotas, reset countdowns, "
            "credit expiry, and session discipline."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="create a ledger JSON with platform presets")
    _add_file(p)
    _add_now(p)
    p.add_argument("--force", action="store_true", help="overwrite an existing ledger")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("platforms", help="list the bundled platform presets")
    p.set_defaults(func=cmd_platforms)

    p = sub.add_parser("log", help="record usage minutes or a session start/stop")
    p.add_argument("platform", help="platform name, e.g. kaggle")
    p.add_argument("--minutes", type=float, default=None, help="usage minutes to record")
    p.add_argument("--start", action="store_true", help="start a session now")
    p.add_argument("--stop", action="store_true", help="stop the open session and log its length")
    p.add_argument("--note", default="", help="free-text note stored with the entry")
    _add_file(p)
    _add_now(p)
    p.set_defaults(func=cmd_log)

    p = sub.add_parser("status", help="show quota, usage, and reset countdowns")
    _add_file(p)
    _add_now(p)
    p.add_argument("--days", type=int, default=2, help="warning horizon in days (default: 2)")
    p.add_argument("--idle-minutes", type=int, default=60,
                   help="open-session length that counts as an idle risk (default: 60)")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("warn", help="show only expiring/resetting/idle-risk items")
    _add_file(p)
    _add_now(p)
    p.add_argument("--days", type=int, default=2, help="look-ahead window in days (default: 2)")
    p.add_argument("--idle-minutes", type=int, default=60,
                   help="open-session length that counts as an idle risk (default: 60)")
    p.set_defaults(func=cmd_warn)

    p = sub.add_parser("export", help="export a Markdown status table")
    _add_file(p)
    _add_now(p)
    p.add_argument("--output", default=None, help="write Markdown to this path instead of stdout")
    p.set_defaults(func=cmd_export)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (LedgerError, ValueError) as exc:
        # ValueError here means bad user-supplied data (e.g. an unknown
        # timezone or reset rule in an edited ledger JSON); report it
        # cleanly instead of crashing with a traceback.
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
