"""Platform presets for free-tier-ledger.

Quota facts were verified against the providers' public documentation in
December 2026. Free-tier rules change often; treat these presets as a
starting point and re-check the provider's current terms before relying on
them. Every value can be edited in your ledger JSON after ``ftl init``.
"""

from __future__ import annotations

# Reset rule shapes:
#   {"type": "weekly", "weekday": 5, "hour": 8, "minute": 0, "timezone": "Asia/Shanghai"}
#       weekday uses Python's convention: Monday=0 ... Sunday=6 (5 = Saturday)
#   {"type": "monthly", "day": 1, "hour": 0, "minute": 0, "timezone": "UTC"}
#   {"type": "none"}  -- no fixed reset calendar (dynamic or one-shot credit)

PRESETS: dict[str, dict] = {
    "kaggle": {
        "display_name": "Kaggle",
        "quota_minutes": 30 * 60,
        "quota_label": "30 GPU hours / week (T4 x2; TPU 20 h/week tracked separately)",
        "reset": {
            "type": "weekly",
            "weekday": 5,
            "hour": 8,
            "minute": 0,
            "timezone": "Asia/Shanghai",
        },
        "max_session_minutes": 12 * 60,
        "idle_delete_days": None,
        "credits_expire_at": None,
        "notes": (
            "Quota resets Saturday 00:00 UTC (08:00 Asia/Shanghai). Interactive "
            "sessions time out after about 60 idle minutes; stop the session as "
            "soon as outputs are downloaded."
        ),
    },
    "colab": {
        "display_name": "Google Colab (free)",
        "quota_minutes": None,
        "quota_label": "Dynamic (free T4 when available; no published fixed quota)",
        "reset": {"type": "none"},
        "max_session_minutes": 12 * 60,
        "idle_delete_days": None,
        "credits_expire_at": None,
        "notes": (
            "Free sessions last at most about 12 hours and GPU availability is "
            "not guaranteed. Usage is logged here for your own records; there is "
            "no fixed reset calendar to count down to."
        ),
    },
    "codespaces": {
        "display_name": "GitHub Codespaces (Free)",
        "quota_minutes": 120 * 60,
        "quota_label": "120 core-hours / month + 15 GB-month storage",
        "reset": {
            "type": "monthly",
            "day": 1,
            "hour": 0,
            "minute": 0,
            "timezone": "UTC",
        },
        "max_session_minutes": None,
        "idle_delete_days": None,
        "credits_expire_at": None,
        "notes": (
            "120 core-hours means 60 h on a 2-core machine or 30 h on a 4-core "
            "machine. Log core-minutes (wall minutes x cores) for accuracy. "
            "Stop codespaces you are not using; storage accrues monthly."
        ),
    },
    "daytona": {
        "display_name": "Daytona",
        "quota_minutes": 604 * 60,
        "quota_label": (
            "$100 no-card credit (approx. 604 h of a 2 vCPU / 4 GiB sandbox "
            "at Dec 2026 rates; estimate only)"
        ),
        "reset": {"type": "none"},
        "max_session_minutes": None,
        "idle_delete_days": None,
        "credits_expire_at": None,
        "notes": (
            "One-shot credit, no monthly reset. Daytona markets $200 in free "
            "compute; in Dec 2026 the wallet granted $100 on email "
            "verification and offered another $100 after linking a card, so "
            "this preset tracks the $100 no-card amount. Set "
            "credits_expire_at in the ledger to the expiry shown in your "
            "console. Stopped sandboxes still bill for disk; archive or "
            "delete them when done."
        ),
    },
    "instabox": {
        "display_name": "InstaBox (Free)",
        "quota_minutes": None,
        "quota_label": "1 machine (4 vCPU / 8 GiB), 100 GiB outbound / month",
        "reset": {
            "type": "monthly",
            "day": 1,
            "hour": 0,
            "minute": 0,
            "timezone": "UTC",
        },
        "max_session_minutes": 480,
        "idle_delete_days": None,
        "credits_expire_at": None,
        "notes": (
            "Free machines auto-pause after about 30 idle minutes and have "
            "per-run time caps. The tracked quota here is the monthly outbound "
            "window; log runtime minutes for your own session discipline."
        ),
    },
    "simular": {
        "display_name": "Simular Box (Free)",
        "quota_minutes": 25 * 60,
        "quota_label": "5000 credits (200 credits/hour for 4 vCPU / 8 GB = 25 h)",
        "reset": {"type": "none"},
        "max_session_minutes": None,
        "idle_delete_days": 14,
        "credits_expire_at": None,
        "notes": (
            "Free credits expire 90 days after they are granted; set "
            "credits_expire_at in the ledger. A box asleep for 14 consecutive "
            "days is deleted; waking it resets that counter."
        ),
    },
}


def preset_names() -> list[str]:
    return sorted(PRESETS)


def get_preset(name: str) -> dict:
    try:
        return PRESETS[name]
    except KeyError:
        known = ", ".join(preset_names())
        raise KeyError(f"unknown platform {name!r}; known presets: {known}") from None
