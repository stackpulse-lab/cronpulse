"""Guard the GitHub Action onboarding docs against drift.

The Marketplace listing is the first thing a new user sees. A bare ``uses:``
step without ``actions/checkout`` looks copy-pasteable but always fails with
exit code 2, because the action reads files from the runner workspace. These
tests keep the complete workflow, the input table, the runnable examples and
the action metadata in sync.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT_BLOCK = re.compile(r"^inputs:\n(.*?)^outputs:", re.S | re.M)
INPUT_NAME = re.compile(r"^  ([a-z][a-z0-9-]*):$", re.M)
RELATIVE_LINK = re.compile(r"\]\(([^)#][^)]*)\)")


def _action_inputs() -> list[str]:
    text = (ROOT / "action.yml").read_text(encoding="utf-8")
    block = INPUT_BLOCK.search(text)
    assert block is not None, "action.yml has no inputs block"
    return INPUT_NAME.findall(block.group(1))


def _package_version() -> str:
    sys.path.insert(0, str(ROOT / "src"))
    try:
        import cronpulse
    finally:
        sys.path.pop(0)
    return cronpulse.__version__


class ActionDocsTests(unittest.TestCase):
    def test_docs_cover_every_action_input(self) -> None:
        docs = (ROOT / "docs" / "github-action.md").read_text(encoding="utf-8")
        inputs = _action_inputs()
        self.assertIn("mode", inputs)
        self.assertIn("fail-on-drift", inputs)
        for name in inputs:
            self.assertIn(f"`{name}`", docs, f"docs do not document input {name!r}")

    def test_readme_has_complete_workflow_in_both_languages(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        version = _package_version()
        self.assertEqual(readme.count("actions/checkout@v4"), 2, "English and Chinese sections each need checkout")
        self.assertGreaterEqual(readme.count("jobs:"), 2)
        self.assertIn("name: CronPulse schedule guard", readme)
        self.assertIn(f"stackpulse-lab/cronpulse@v{version}", readme)
        self.assertIn("docs/github-action.md", readme)

    def test_example_workflow_is_runnable_and_uses_known_inputs(self) -> None:
        text = (ROOT / "examples" / "workflows" / "cron-guard.yml").read_text(encoding="utf-8")
        for token in ("on:", "jobs:", "actions/checkout@v4", "stackpulse-lab/cronpulse@"):
            self.assertIn(token, text)
        self.assertGreaterEqual(text.count("actions/checkout@v4"), 2)

        inputs = set(_action_inputs())
        with_keys = re.findall(r"^\s{10}([a-z][a-z0-9-]*):", text, re.M)
        self.assertTrue(with_keys)
        for key in with_keys:
            self.assertIn(key, inputs, f"workflow passes unknown input {key!r}")

        modes = re.findall(r"^\s{10}mode: (\S+)$", text, re.M)
        self.assertEqual(set(modes), {"drift", "timer-drift"})

        for path in re.findall(r"^\s{10}path: (\S+)$", text, re.M):
            self.assertTrue((ROOT / path).exists(), f"example path does not exist: {path}")

    def test_example_manifests_load_and_match(self) -> None:
        from cronpulse.manifest import load_expectations
        from cronpulse.timers import load_timer_expectations

        cron = load_expectations(str(ROOT / "examples" / "cron-manifest.json"))
        timers = load_timer_expectations(str(ROOT / "examples" / "timers.json"))
        self.assertEqual(len(cron), 3)
        self.assertEqual(len(timers), 3)

        env = {"PYTHONPATH": str(ROOT / "src")}
        drift = subprocess.run(
            [sys.executable, "-m", "cronpulse", "drift", "examples/crontab",
             "--expect", "examples/cron-manifest.json"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(drift.returncode, 0, drift.stdout + drift.stderr)
        timer = subprocess.run(
            [sys.executable, "-m", "cronpulse", "timer-drift", "examples/systemd",
             "--expect", "examples/timers.json"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(timer.returncode, 0, timer.stdout + timer.stderr)

    def test_docs_explain_exit_codes_and_troubleshooting(self) -> None:
        docs = (ROOT / "docs" / "github-action.md").read_text(encoding="utf-8")
        for code in ("`0`", "`2`", "`3`", "`4`"):
            self.assertIn(code, docs)
        self.assertIn("## Troubleshooting", docs)
        self.assertIn("actions/checkout@v4", docs)
        self.assertIn("fail-on-drift", docs)
        self.assertIn("allow-relative", docs)

    def test_json_snippets_in_docs_parse(self) -> None:
        docs = (ROOT / "docs" / "github-action.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```json\n(.*?)```", docs, re.S)
        self.assertGreaterEqual(len(blocks), 2)
        for block in blocks:
            json.loads(block)

    def test_relative_links_in_docs_and_readme_resolve(self) -> None:
        for rel in ("README.md", "docs/github-action.md"):
            path = ROOT / rel
            for target in RELATIVE_LINK.findall(path.read_text(encoding="utf-8")):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (path.parent / target.split("#", 1)[0]).resolve()
                self.assertTrue(resolved.exists(), f"{rel}: broken link {target}")


if __name__ == "__main__":
    unittest.main()
