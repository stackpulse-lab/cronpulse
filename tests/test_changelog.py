"""Guard: CHANGELOG.md must exist and lead with the shipped version."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADING = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$", re.M)


def _version_key(version: str) -> tuple:
    return tuple(int(part) for part in version.split("."))


class ChangelogTests(unittest.TestCase):
    def test_changelog_exists_and_has_entries(self) -> None:
        path = ROOT / "CHANGELOG.md"
        self.assertTrue(path.is_file(), "CHANGELOG.md is missing")
        self.assertTrue(HEADING.findall(path.read_text(encoding="utf-8")))

    def test_top_entry_matches_package_version(self) -> None:
        from cronpulse import __version__

        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        entries = HEADING.findall(text)
        self.assertEqual(entries[0][0], __version__)

    def test_entries_are_newest_first(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        versions = [_version_key(v) for v, _ in HEADING.findall(text)]
        self.assertEqual(versions, sorted(versions, reverse=True))

    def test_no_stale_unreleased_section(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertNotIn("## [Unreleased]", text)


if __name__ == "__main__":
    unittest.main()
