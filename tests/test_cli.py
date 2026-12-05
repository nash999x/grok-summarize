"""Tests for the --max-bullets flag."""

import unittest

from grok_summarize import __version__
from grok_summarize.cli import main
from grok_summarize.summarize import format_summary

SAMPLE = (
    "TL;DR: Tools win by doing one thing well.\n"
    "\n"
    "- Point one.\n"
    "- Point two.\n"
    "- Point three.\n"
    "- Point four.\n"
    "- Point five.\n"
    "\n"
    "## Why it matters\n"
    "\n"
    "Small tools ship faster.\n"
)


class TestMaxBullets(unittest.TestCase):
    def test_keeps_only_n_bullets(self):
        out = format_summary(SAMPLE, "medium", "markdown", max_bullets=2)
        self.assertIn("- Point one.", out)
        self.assertIn("- Point two.", out)
        self.assertNotIn("- Point three.", out)
        self.assertIn("TL;DR:", out)
        self.assertIn("## Why it matters", out)

    def test_one_bullet(self):
        out = format_summary(SAMPLE, "detailed", "markdown", max_bullets=1)
        self.assertEqual(out.count("- "), 1)

    def test_no_limit_keeps_all(self):
        out = format_summary(SAMPLE, "medium", "markdown")
        self.assertEqual(out.count("- "), 5)

    def test_short_cap_still_applies_without_flag(self):
        out = format_summary(SAMPLE, "short", "markdown")
        self.assertEqual(out.count("- "), 3)
        self.assertNotIn("Why it matters", out)

    def test_max_bullets_overrides_short_cap(self):
        out = format_summary(SAMPLE, "short", "markdown", max_bullets=5)
        self.assertEqual(out.count("- "), 5)

    def test_zero_raises(self):
        with self.assertRaises(ValueError):
            format_summary(SAMPLE, "medium", "markdown", max_bullets=0)

    def test_version_matches_package(self):
        self.assertEqual(__version__, "0.1.1")


class TestMaxBulletsCli(unittest.TestCase):
    def test_zero_rejected(self):
        self.assertEqual(main(["--demo", "--max-bullets", "0"]), 2)


if __name__ == "__main__":
    unittest.main()
