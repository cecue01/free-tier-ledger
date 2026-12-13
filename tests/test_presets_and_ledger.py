import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from free_tier_ledger.ledger import (
    LedgerError,
    create_ledger,
    log_usage,
    platform_state,
    platform_status,
    start_session,
    stop_session,
    used_in_period,
)
from free_tier_ledger.presets import PRESETS, get_preset, preset_names

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)  # a Monday


class TestPresets(unittest.TestCase):
    def test_expected_platforms_present(self):
        self.assertEqual(
            set(preset_names()),
            {"kaggle", "colab", "codespaces", "daytona", "instabox", "simular"},
        )

    def test_kaggle_quota_and_reset(self):
        kaggle = get_preset("kaggle")
        self.assertEqual(kaggle["quota_minutes"], 30 * 60)
        self.assertEqual(kaggle["reset"]["type"], "weekly")
        self.assertEqual(kaggle["reset"]["weekday"], 5)  # Saturday
        self.assertEqual(kaggle["reset"]["hour"], 8)
        self.assertEqual(kaggle["reset"]["timezone"], "Asia/Shanghai")

    def test_codespaces_quota(self):
        self.assertEqual(get_preset("codespaces")["quota_minutes"], 120 * 60)

    def test_simular_idle_delete(self):
        self.assertEqual(get_preset("simular")["idle_delete_days"], 14)

    def test_unknown_preset_raises(self):
        with self.assertRaises(KeyError):
            get_preset("nope")

    def test_presets_are_plain_data(self):
        for preset in PRESETS.values():
            self.assertIn("quota_label", preset)
            self.assertIn("reset", preset)


class TestLedgerAccounting(unittest.TestCase):
    def setUp(self):
        self.ledger = create_ledger(now=NOW)

    def test_create_ledger_has_all_platforms(self):
        self.assertEqual(set(self.ledger["platforms"]), set(PRESETS))

    def test_log_usage_accumulates(self):
        log_usage(self.ledger, "kaggle", 90, now=NOW)
        log_usage(self.ledger, "kaggle", 30, now=NOW)
        state = platform_state(self.ledger, "kaggle")
        self.assertEqual(used_in_period(state, NOW), 120.0)

    def test_log_usage_rejects_non_positive(self):
        with self.assertRaises(LedgerError):
            log_usage(self.ledger, "kaggle", 0, now=NOW)

    def test_log_usage_unknown_platform(self):
        with self.assertRaises(LedgerError):
            log_usage(self.ledger, "nope", 10, now=NOW)

    def test_remaining_math(self):
        log_usage(self.ledger, "kaggle", 600, now=NOW)
        status = platform_status("kaggle", platform_state(self.ledger, "kaggle"), NOW)
        self.assertEqual(status["used_minutes"], 600.0)
        self.assertEqual(status["remaining_minutes"], 1800.0 - 600.0)

    def test_usage_before_period_start_not_counted(self):
        # Kaggle's current period started Sat 2026-12-12 08:00 Asia/Shanghai
        # (= 2026-12-12 00:00 UTC). An entry on 2026-12-10 belongs to the
        # previous period and must not count.
        old = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
        log_usage(self.ledger, "kaggle", 500, now=old)
        log_usage(self.ledger, "kaggle", 60, now=NOW)
        state = platform_state(self.ledger, "kaggle")
        self.assertEqual(used_in_period(state, NOW), 60.0)

    def test_session_start_stop_logs_duration(self):
        start = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)
        stop = datetime(2026, 12, 14, 11, 30, tzinfo=timezone.utc)
        start_session(self.ledger, "colab", now=start)
        _session, minutes = stop_session(self.ledger, "colab", now=stop)
        self.assertEqual(minutes, 90.0)
        state = platform_state(self.ledger, "colab")
        self.assertEqual(used_in_period(state, stop), 90.0)

    def test_double_start_rejected(self):
        start_session(self.ledger, "colab", now=NOW)
        with self.assertRaises(LedgerError):
            start_session(self.ledger, "colab", now=NOW)

    def test_stop_without_session_rejected(self):
        with self.assertRaises(LedgerError):
            stop_session(self.ledger, "colab", now=NOW)


if __name__ == "__main__":
    unittest.main()
