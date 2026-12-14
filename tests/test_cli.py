import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from free_tier_ledger.cli import main

NOW = "2026-12-14T12:00:00Z"


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCliFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = os.path.join(self.tmp.name, "ledger.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_log_status_export_flow(self):
        code, out, _ = run_cli(["init", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 0)
        self.assertIn("Created", out)

        code, out, _ = run_cli(
            ["log", "kaggle", "--minutes", "120", "--file", self.file, "--now", NOW]
        )
        self.assertEqual(code, 0)
        self.assertIn("logged 2.0h", out)

        code, out, _ = run_cli(["status", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 0)
        self.assertIn("kaggle", out)
        self.assertIn("28.0h", out)  # remaining

        code, out, _ = run_cli(["export", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 0)
        self.assertIn("| Kaggle | 30.0h | 2.0h | 28.0h |", out)

    def test_init_refuses_overwrite_without_force(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        code, _out, err = run_cli(["init", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 1)
        self.assertIn("--force", err)

    def test_session_start_stop_via_cli(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        code, _o, _e = run_cli(
            ["log", "colab", "--start", "--file", self.file, "--now", "2026-12-14T10:00:00Z"]
        )
        self.assertEqual(code, 0)
        code, out, _e = run_cli(
            ["log", "colab", "--stop", "--file", self.file, "--now", "2026-12-14T11:00:00Z"]
        )
        self.assertEqual(code, 0)
        self.assertIn("1.0h logged", out)

    def test_warn_quiet_by_default(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        code, out, _ = run_cli(["warn", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 0)
        self.assertIn("No warnings", out)

    def test_missing_ledger_errors_cleanly(self):
        code, _out, err = run_cli(["status", "--file", self.file])
        self.assertEqual(code, 1)
        self.assertIn("ftl init", err)

    def test_invalid_now_errors_cleanly(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        code, _out, err = run_cli(
            ["status", "--file", self.file, "--now", "garbage"]
        )
        self.assertEqual(code, 1)
        self.assertIn("invalid --now", err)
        self.assertNotIn("Traceback", err)

    def test_invalid_credits_expiry_errors_cleanly(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        with open(self.file, encoding="utf-8") as fh:
            data = json.load(fh)
        data["platforms"]["simular"]["credits_expire_at"] = "not-a-date"
        with open(self.file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, _out, err = run_cli(["status", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 1)
        self.assertIn("credits_expire_at", err)
        self.assertNotIn("Traceback", err)

    def test_invalid_entry_timestamp_errors_cleanly(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        run_cli(
            ["log", "kaggle", "--minutes", "30", "--file", self.file, "--now", NOW]
        )
        with open(self.file, encoding="utf-8") as fh:
            data = json.load(fh)
        data["platforms"]["kaggle"]["entries"][0]["ts"] = "yesterday-ish"
        with open(self.file, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        code, _out, err = run_cli(["status", "--file", self.file, "--now", NOW])
        self.assertEqual(code, 1)
        self.assertIn("yesterday-ish", err)
        self.assertNotIn("Traceback", err)

    def test_platforms_lists_presets(self):
        code, out, _ = run_cli(["platforms"])
        self.assertEqual(code, 0)
        for name in ("kaggle", "colab", "codespaces", "daytona", "instabox", "simular"):
            self.assertIn(name, out)

    def test_ledger_file_is_valid_json(self):
        run_cli(["init", "--file", self.file, "--now", NOW])
        with open(self.file, encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(data["version"], 1)
        self.assertIn("kaggle", data["platforms"])


if __name__ == "__main__":
    unittest.main()
