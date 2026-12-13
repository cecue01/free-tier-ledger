import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from free_tier_ledger.ledger import (
    all_statuses,
    collect_warnings,
    create_ledger,
    log_usage,
    platform_state,
    render_markdown,
    render_status_table,
    start_session,
)
from free_tier_ledger.timeutil import to_iso

# Monday 2026-12-14 12:00 UTC. Kaggle resets Sat 2026-12-19 00:00 UTC (4.5d away).
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


class TestWarnings(unittest.TestCase):
    def setUp(self):
        self.ledger = create_ledger(now=NOW)

    def test_no_warnings_when_quiet_and_horizon_small(self):
        warnings = collect_warnings(self.ledger, NOW, days=2)
        self.assertEqual(warnings, [])

    def test_reset_within_horizon_warns(self):
        warnings = collect_warnings(self.ledger, NOW, days=5)
        self.assertTrue(any("kaggle" in w and "resets in" in w for w in warnings))

    def test_reset_outside_horizon_quiet(self):
        warnings = collect_warnings(self.ledger, NOW, days=4)
        self.assertFalse(any("kaggle" in w and "resets in" in w for w in warnings))

    def test_credit_expiry_warns(self):
        state = platform_state(self.ledger, "simular")
        state["credits_expire_at"] = to_iso(NOW + timedelta(days=1))
        warnings = collect_warnings(self.ledger, NOW, days=2)
        self.assertTrue(any("simular" in w and "expire" in w for w in warnings))

    def test_expired_credit_warns(self):
        state = platform_state(self.ledger, "daytona")
        state["credits_expire_at"] = to_iso(NOW - timedelta(days=1))
        warnings = collect_warnings(self.ledger, NOW, days=2)
        self.assertTrue(any("daytona" in w and "expired" in w for w in warnings))

    def test_open_session_idle_risk_warns(self):
        start_session(self.ledger, "kaggle", now=NOW - timedelta(minutes=90))
        warnings = collect_warnings(self.ledger, NOW, days=2, idle_minutes=60)
        self.assertTrue(any("kaggle" in w and "session open" in w for w in warnings))

    def test_session_over_cap_warns_harder(self):
        start_session(self.ledger, "colab", now=NOW - timedelta(hours=13))
        warnings = collect_warnings(self.ledger, NOW, days=2)
        self.assertTrue(any("colab" in w and "session cap" in w for w in warnings))

    def test_idle_delete_risk_warns(self):
        state = platform_state(self.ledger, "simular")
        state["last_active_at"] = to_iso(NOW - timedelta(days=13))
        warnings = collect_warnings(self.ledger, NOW, days=2)
        self.assertTrue(any("simular" in w and "deletion" in w for w in warnings))

    def test_low_remaining_warns(self):
        log_usage(self.ledger, "kaggle", 1700, now=NOW)  # 100 of 1800 left
        warnings = collect_warnings(self.ledger, NOW, days=2)
        self.assertTrue(any("kaggle" in w and "only" in w for w in warnings))


class TestRendering(unittest.TestCase):
    def setUp(self):
        self.ledger = create_ledger(now=NOW)
        log_usage(self.ledger, "kaggle", 300, now=NOW)

    def test_status_table_lists_platforms_and_usage(self):
        table = render_status_table(all_statuses(self.ledger, NOW))
        self.assertIn("kaggle", table)
        self.assertIn("5.0h", table)   # used
        self.assertIn("25.0h", table)  # remaining

    def test_markdown_export_shape(self):
        md = render_markdown(all_statuses(self.ledger, NOW), NOW)
        self.assertIn("| Platform | Quota | Used | Remaining | Next reset | Resets in |", md)
        self.assertIn("| Kaggle | 30.0h | 5.0h | 25.0h |", md)
        self.assertIn("2026-12-19T00:00:00Z", md)
        self.assertIn("dynamic", md)  # colab has no fixed quota


if __name__ == "__main__":
    unittest.main()
