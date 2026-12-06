"""Tests for CronPulse composite GitHub Action metadata and behavior."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ActionMetadataTests(unittest.TestCase):
    def test_action_yml_has_required_marketplace_fields(self):
        text = (ROOT / "action.yml").read_text(encoding="utf-8")
        for token in (
            'name: "CronPulse Schedule Guard"',
            'author: "StackPulse Lab"',
            "branding:",
            'icon: "clock"',
            'color: "blue"',
            'using: "composite"',
            "exit-code:",
        ):
            self.assertIn(token, text)

    def test_check_mode_command_runs_cleanly(self):
        env = {"PYTHONPATH": str(ROOT / "src")}
        proc = subprocess.run(
            [sys.executable, "-m", "cronpulse", "check", "0 9 * * 1-5", "--tz", "Asia/Shanghai"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        proc_never = subprocess.run(
            [sys.executable, "-m", "cronpulse", "check", "0 0 30 2 *"],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc_never.returncode, 3)


if __name__ == "__main__":
    unittest.main()
