import json
import threading
import unittest
from http.server import HTTPServer
from urllib.request import urlopen
from g23_evidence_web import Handler

class MobileTests(unittest.TestCase):
    def test_mobile_assets(self):
        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = "http://127.0.0.1:" + str(server.server_port)
        try:
            with urlopen(base, timeout=5) as response:
                self.assertIn(b'rel="manifest"', response.read())
            with urlopen(base+"/mobile/manifest.webmanifest", timeout=5) as response:
                self.assertEqual(response.headers.get_content_type(), "application/manifest+json")
                manifest = json.load(response)
                self.assertEqual(manifest["display"], "standalone")
            with urlopen(base+manifest["icons"][0]["src"], timeout=5) as response:
                self.assertEqual(response.headers.get_content_type(), "image/svg+xml")
                self.assertIn(b"<svg", response.read())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(5)
