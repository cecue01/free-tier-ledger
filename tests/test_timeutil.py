import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from free_tier_ledger.timeutil import (
    format_countdown,
    format_minutes,
    last_reset,
    next_reset,
    parse_iso,
    to_iso,
)

KAGGLE_RESET = {
    "type": "weekly",
    "weekday": 5,  # Saturday
    "hour": 8,
    "minute": 0,
    "timezone": "Asia/Shanghai",
}
MONTHLY_RESET = {"type": "monthly", "day": 1, "hour": 0, "minute": 0, "timezone": "UTC"}


class TestWeeklyReset(unittest.TestCase):
    def test_next_reset_from_monday(self):
        # Monday 2026-12-14 12:00 UTC -> Saturday 2026-12-19 08:00 Shanghai
        # which is 2026-12-19 00:00 UTC.
        now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        nxt = next_reset(KAGGLE_RESET, now)
        self.assertEqual(nxt.astimezone(timezone.utc),
                         datetime(2026, 12, 19, 0, 0, tzinfo=timezone.utc))

    def test_next_reset_just_after_reset_rolls_a_week(self):
        # Saturday 2026-12-19 00:30 UTC is 08:30 Shanghai, just after reset.
        now = datetime(2026, 12, 19, 0, 30, tzinfo=timezone.utc)
        nxt = next_reset(KAGGLE_RESET, now)
        self.assertEqual(nxt.astimezone(timezone.utc),
                         datetime(2026, 12, 26, 0, 0, tzinfo=timezone.utc))

    def test_last_reset_is_period_start(self):
        now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        last = last_reset(KAGGLE_RESET, now)
        self.assertEqual(last.astimezone(timezone.utc),
                         datetime(2026, 12, 12, 0, 0, tzinfo=timezone.utc))

    def test_next_minus_last_is_seven_days(self):
        now = datetime(2026, 12, 16, 9, 0, tzinfo=timezone.utc)
        delta = next_reset(KAGGLE_RESET, now) - last_reset(KAGGLE_RESET, now)
        self.assertEqual(delta, timedelta(days=7))


class TestMonthlyReset(unittest.TestCase):
    def test_next_reset_mid_month(self):
        now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        nxt = next_reset(MONTHLY_RESET, now)
        self.assertEqual(nxt, datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc))

    def test_last_reset_mid_month(self):
        now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        last = last_reset(MONTHLY_RESET, now)
        self.assertEqual(last, datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc))

    def test_exactly_at_reset_counts_as_new_period(self):
        now = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(last_reset(MONTHLY_RESET, now), now)
        self.assertEqual(next_reset(MONTHLY_RESET, now),
                         datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc))


class TestNoReset(unittest.TestCase):
    def test_none_rule(self):
        now = datetime(2026, 12, 14, tzinfo=timezone.utc)
        self.assertIsNone(next_reset({"type": "none"}, now))
        self.assertIsNone(last_reset(None, now))


class TestFormatting(unittest.TestCase):
    def test_format_minutes(self):
        self.assertEqual(format_minutes(30), "30m")
        self.assertEqual(format_minutes(90), "1.5h")
        self.assertEqual(format_minutes(None), "-")

    def test_format_countdown(self):
        self.assertEqual(format_countdown(timedelta(days=2, hours=3)), "2d 3h")
        self.assertEqual(format_countdown(timedelta(hours=5, minutes=12)), "5h 12m")
        self.assertEqual(format_countdown(timedelta(minutes=9)), "9m")
        self.assertEqual(format_countdown(None), "-")

    def test_iso_round_trip(self):
        dt = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(parse_iso(to_iso(dt)), dt)

    def test_parse_naive_treated_as_utc(self):
        self.assertEqual(parse_iso("2026-12-14T12:00:00").tzinfo, timezone.utc)

    def test_parse_invalid_raises_value_error_naming_value(self):
        with self.assertRaises(ValueError) as ctx:
            parse_iso("garbage")
        self.assertIn("garbage", str(ctx.exception))

    def test_parse_non_string_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_iso(None)


if __name__ == "__main__":
    unittest.main()
