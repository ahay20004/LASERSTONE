import json
import threading
import unittest
from http.server import HTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from unittest.mock import patch
from g23_evidence_web import Handler
from g23_evidence_desktop import open_evidence_dialog

class OperationalTests(unittest.TestCase):
    def test_http_roundtrip(self):
        server = HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = "http://127.0.0.1:" + str(server.server_port)
        try:
            with urlopen(url, timeout=5) as response:
                self.assertIn(b"Spectral Evidence", response.read())
            raw = dict(photochemcad_id="synthetic", name="synthetic", source_url="https://example.org", lambda_abs_nm=476, lambda_em_nm=510)
            req = Request(url+"/analyze", data=json.dumps(raw).encode(), headers={"Content-Type":"application/json"})
            with urlopen(req, timeout=5) as response:
                result = json.load(response)
                self.assertEqual(result["validation_scope"], "SPECTRAL_EVIDENCE_ONLY")
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(url+"/analyze", data=b"{", headers={"Content-Type":"application/json"}), timeout=5)
            self.assertEqual(error.exception.code, 400)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(5)

    @patch("g23_evidence_desktop.filedialog.askopenfilename", return_value="")
    @patch("g23_evidence_desktop.analyze_record")
    def test_desktop_cancel(self, analyze, picker):
        open_evidence_dialog(None)
        analyze.assert_not_called()
