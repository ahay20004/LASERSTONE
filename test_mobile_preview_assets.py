import unittest
import json
from pathlib import Path
from html.parser import HTMLParser
ROOT = Path(__file__).resolve().parent / "cloud/site"
class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []
        self.viewport = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("name") == "viewport":
            self.viewport = "width=device-width" in a.get("content", "")
        if tag in ("link", "script", "img"):
            v = a.get("href") if tag == "link" else a.get("src")
            if v and v.startswith("./"):
                self.assets.append(v)
class PreviewTests(unittest.TestCase):
    def test_assets(self):
        p = Parser()
        p.feed((ROOT / "index.html").read_text(encoding="utf-8"))
        self.assertTrue(p.viewport)
        for asset in p.assets:
            self.assertTrue((ROOT / asset).is_file(), asset)
    def test_manifest(self):
        m = json.loads((ROOT / "manifest.webmanifest").read_text(encoding="utf-8"))
        for icon in m["icons"]:
            self.assertTrue((ROOT / icon["src"]).is_file())
