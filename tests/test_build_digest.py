import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

import build_digest


class BuildDigestTests(unittest.TestCase):
    def test_read_feeds_ignores_comments_and_blank_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "feeds.txt"
            path.write_text(
                "# comment\n\nhttps://example.com/feed.xml\n",
                encoding="utf-8",
            )
            self.assertEqual(build_digest.read_feeds(path), [
                "https://example.com/feed.xml"
            ])

    def test_clean_summary_removes_html_and_limits_length(self):
        summary = "<p>CHAPIA " + ("news " * 100) + "</p>"
        cleaned = build_digest.clean_summary(summary)
        self.assertLessEqual(len(cleaned), 220)
        self.assertNotIn("<p>", cleaned)

    def test_render_page_contains_title_and_article(self):
        page = build_digest.render_page(
            [{
                "title": "Test story",
                "link": "https://example.com/story",
                "summary": "<p>A short summary</p>",
                "source": "Example News",
                "timestamp": 0,
            }],
            datetime(2026, 12, 14, tzinfo=timezone.utc),
        )
        self.assertIn("CHAPIA Daily News", page)
        self.assertIn("Test story", page)
        self.assertIn("Example News", page)


if __name__ == "__main__":
    unittest.main()
