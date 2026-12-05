"""Tests for summarize.py: prompt building, parsing, formatting."""

import unittest

from grok_summarize.summarize import build_messages, format_summary, parse_summary

MEDIUM = (
    "TL;DR: Small tools win.\n"
    "\n"
    "- One thing well.\n"
    "- No server needed.\n"
    "- Easy to chain.\n"
    "- Easy to read.\n"
    "- Fast to try.\n"
    "\n"
    "## Why it matters\n"
    "\n"
    "Builders can ship something real in a weekend.\n"
)


class TestBuildMessages(unittest.TestCase):
    def test_text_is_included(self):
        messages = build_messages("some long article text", "medium")
        self.assertIn("some long article text", messages[1]["content"])

    def test_length_changes_instructions(self):
        short = build_messages("text", "short")[1]["content"]
        detailed = build_messages("text", "detailed")[1]["content"]
        self.assertNotEqual(short, detailed)
        self.assertIn("short", short)
        self.assertIn("detailed", detailed)

    def test_unknown_length_raises(self):
        with self.assertRaises(ValueError):
            build_messages("text", "huge")


class TestParseSummary(unittest.TestCase):
    def test_plain_text(self):
        self.assertEqual(parse_summary("TL;DR: Hello.\n"), "TL;DR: Hello.")

    def test_code_fence_stripped(self):
        self.assertEqual(
            parse_summary("```markdown\nTL;DR: Hello.\n```"), "TL;DR: Hello."
        )

    def test_fence_with_language_stripped(self):
        self.assertEqual(
            parse_summary("```md\nTL;DR: Hello.\n```"), "TL;DR: Hello."
        )

    def test_label_dropped(self):
        self.assertEqual(
            parse_summary("Summary:\n\nTL;DR: Hello."), "TL;DR: Hello."
        )

    def test_surrounding_blank_lines_stripped(self):
        self.assertEqual(parse_summary("\n\nTL;DR: Hello.\n\n"), "TL;DR: Hello.")

    def test_empty_input(self):
        self.assertEqual(parse_summary(""), "")
        self.assertEqual(parse_summary("   \n  "), "")


class TestFormatSummary(unittest.TestCase):
    def test_medium_keeps_everything(self):
        out = format_summary(MEDIUM, "medium", "markdown")
        self.assertIn("## Why it matters", out)
        self.assertEqual(out.count("- "), 5)
        self.assertTrue(out.endswith("\n"))

    def test_detailed_keeps_everything(self):
        out = format_summary(MEDIUM, "detailed", "markdown")
        self.assertIn("## Why it matters", out)
        self.assertEqual(out.count("- "), 5)

    def test_short_keeps_tldr_and_three_bullets(self):
        out = format_summary(MEDIUM, "short", "markdown")
        self.assertIn("TL;DR: Small tools win.", out)
        self.assertEqual(out.count("- "), 3)
        self.assertNotIn("Why it matters", out)

    def test_short_is_shorter_than_detailed(self):
        short = format_summary(MEDIUM, "short", "markdown")
        detailed = format_summary(MEDIUM, "detailed", "markdown")
        self.assertLess(len(short), len(detailed))

    def test_text_format_strips_markdown(self):
        out = format_summary(MEDIUM, "medium", "text")
        self.assertNotIn("## ", out)
        self.assertNotIn("**", out)
        self.assertIn("Why it matters", out)

    def test_empty(self):
        self.assertEqual(format_summary("", "medium", "markdown"), "")

    def test_unknown_length_raises(self):
        with self.assertRaises(ValueError):
            format_summary(MEDIUM, "huge", "markdown")

    def test_unknown_format_raises(self):
        with self.assertRaises(ValueError):
            format_summary(MEDIUM, "medium", "html")


if __name__ == "__main__":
    unittest.main()
