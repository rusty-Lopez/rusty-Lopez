"""Checks that run before the daily job publishes. Usage: python3 tools/test_profile.py"""
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
import stats

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def calendar(counts, total=None):
    """A GitHub contribution calendar, weeks deliberately out of order."""
    days = [{"date": f"2026-01-{i:02d}", "contributionCount": n} for i, n in enumerate(counts, 1)]
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    return {"totalContributions": sum(counts) if total is None else total,
            "weeks": [{"contributionDays": w} for w in reversed(weeks)]}


class Stats(unittest.TestCase):
    def test_streak_spans_weeks_even_when_weeks_arrive_out_of_order(self):
        result = stats.summarise(calendar([0, 0, 0, 0, 0, 1, 2, 3, 1, 0]))
        self.assertEqual(result["longest_streak"], 4)
        self.assertEqual(result["active_days"], 4)

    def test_year_without_activity(self):
        result = stats.summarise(calendar([0] * 10))
        self.assertEqual((result["contributions"], result["active_days"], result["longest_streak"]), (0, 0, 0))


class Artwork(unittest.TestCase):
    def test_every_readme_image_exists_and_is_valid_xml(self):
        paths = set(re.findall(r"\./(assets/[\w-]+\.svg)", README))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path):
                ET.parse(ROOT / path)

    def test_phone_images_do_not_mention_a_colour_scheme(self):
        """GitHub drops max-width from any <source> that names a colour scheme, for viewers
        with a pinned theme, and the phone artwork then shows up on desktop."""
        for media in re.findall(r'<source media="([^"]+)"', README):
            self.assertFalse("max-width" in media and "prefers-color-scheme" in media, media)

    def test_readme_matches_the_data(self):
        self.assertEqual(README, build.readme(build.load("links")))

    def test_row_that_does_not_fit_is_rejected(self):
        with self.assertRaises(SystemExit):
            build.leader(0, 0, 30, 31, 48, 13, "#000")

    def test_large_numbers_still_fit(self):
        data = [build.load(n) for n in ("profile", "stats", "portrait", "fonts", "links")]
        data[1] = {**data[1], "contributions": 1234567, "active_days": 366, "longest_streak": 366}
        for shape in ("wide", "narrow"):
            self.assertIn("1,234,567", build.pieces(shape, "dark", data)["card"])


if __name__ == "__main__":
    unittest.main()
