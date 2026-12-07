import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent / "cloud/site"
class PrivateAccessTests(unittest.TestCase):
    def test_links(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count('href="#private-access"'), 4)
        self.assertIn('id="private-access-form"', html)
    def test_privacy(self):
        js = (ROOT / "private-access.js").read_text(encoding="utf-8")
        for forbidden in ("localStorage", "sessionStorage", "fetch(", "document.cookie"):
            self.assertNotIn(forbidden, js)
        self.assertIn('url.protocol !== "https:"', js)
        self.assertIn("noopener noreferrer", js)
