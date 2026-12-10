import json
from http.client import HTTPConnection
from socket import create_connection
from threading import Thread
import unittest

from research_studio_v8.app import create_server


class LiveOpticalPlatformTests(unittest.TestCase):
    HOST = "acceptance.example.ts.net"
    LOGIN = "owner@example.invalid"

    @classmethod
    def setUpClass(cls):
        cls.server = create_server(platform=True, synthetic_only=True, tailnet_access=(cls.HOST, cls.LOGIN))
        cls.worker = Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def request(self, path, payload=None, *, server=None, include_location=False, **headers):
        port = (server or self.server).server_port
        connection = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            if payload is not None:
                request_headers = {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json"}
                request_headers.update(headers)
                body = payload if isinstance(payload, bytes) else json.dumps(payload)
                connection.request("POST", path, body, request_headers)
            else:
                connection.request("GET", path, headers=headers)
            response = connection.getresponse()
            if include_location:
                return response.status, response.getheader("Location")
            return response.status, response.read()
        finally:
            connection.close()

    def calculation(self, equation="vacuum_frequency", values=None):
        return {"equation": equation, "values": {"vacuum_wavelength": "620"} if values is None else values,
                "language": "ar", "revision": self.server.platform_revision}

    def test_registered_engines_compute_changed_inputs_with_units(self):
        cases = (
            ("vacuum_frequency", {"vacuum_wavelength": "620"}, 483.53622258, "THz"),
            ("photon_energy", {"frequency": "600"}, 2.48140062, "eV"),
            ("photon_energy_wavelength", {"vacuum_wavelength": "620"}, 1.99974514, "eV"),
            ("linear_cavity_fsr", {"group_index": "2", "cavity_length": "25"}, 0.299792458, "GHz"),
        )
        for equation, values, expected, unit in cases:
            with self.subTest(equation=equation):
                status, body = self.request("/platform/calculate", self.calculation(equation, values))
                self.assertEqual(status, 200)
                result = json.loads(body)
                self.assertEqual(result["revision"], self.server.platform_revision)
                self.assertFalse(result["scientific_validation"])
                self.assertEqual(result["unit"], unit)
                self.assertAlmostEqual(float(result["value"]), expected, places=7)

    def test_page_and_assets_exclude_private_resources_in_synthetic_mode(self):
        status, html = self.request("/platform/")
        self.assertEqual(status, 200)
        self.assertIn(b"LASERSTONE V1", html)
        self.assertEqual(html.count(b"data-optical-calculator="), 8)
        self.assertIn(self.server.platform_revision.encode(), html)
        self.assertNotIn(b'id="research-studio-v8"', html)
        self.assertNotIn(b'id="registered-pipeline-summary"', html)
        self.assertNotIn(b'id="local-scientific-memory"', html)
        for route in ("/", "/platform/../council_dialog.py", "/research_workbench/"):
            self.assertEqual(self.request(route)[0], 400)
        status, script = self.request("/platform/welcome-language.js")
        self.assertEqual(status, 200)
        self.assertIn(b"fetch('./calculate'", script)

    def test_browser_preconnection_does_not_delay_page_navigation(self):
        with create_connection(("127.0.0.1", self.server.server_port), timeout=3):
            self.assertEqual(self.request("/platform/")[0], 200)

    def test_council_sessions_and_synthetic_private_evidence_are_isolated(self):
        route = "/platform/council"
        connect = {"action": "connect", "session": None, "data": {}}
        self.assertEqual(self.request(route, connect, Origin="https://foreign.invalid")[0], 403)
        first = json.loads(self.request(route, connect)[1])["session"]
        second = json.loads(self.request(route, connect)[1])["session"]
        self.assertNotEqual(first, second)
        task = {"id": "SYNTHETIC", "summary": "Synthetic Council task", "specialties": ["physics"]}
        self.assertEqual(self.request(route, {"action": "convene", "session": first, "data": task})[0], 200)
        reopened = json.loads(self.request(route, dict(connect, session=second))[1])
        self.assertIsNone(reopened["record"])
        review = {"reviewer": "physics", "position": "revise", "reason": "synthetic",
                  "evidence": ["local-evidence:" + "0" * 64]}
        self.assertEqual(self.request(route, {"action": "review", "session": first, "data": review})[0], 403)

    def test_invalid_input_and_stale_revision_fail_closed(self):
        payload = self.calculation()
        for key, value in (("revision", "stale"), ("equation", "unknown"),
                           ("values", {"vacuum_wavelength": "0"}),
                           ("values", {"vacuum_wavelength": "NaN"}),
                           ("values", {"vacuum_wavelength": "620", "private_file": "x"})):
            with self.subTest(key=key, value=value):
                self.assertEqual(self.request("/platform/calculate", dict(payload, **{key: value}))[0], 400)
        self.assertEqual(self.request("/platform/calculate", payload, Origin="https://foreign.invalid")[0], 400)
        self.assertEqual(self.request("/platform/calculate", b"", **{"Content-Length": "2049"})[0], 400)

    def test_tailnet_proxy_only_accepts_configured_identity_and_origin(self):
        headers = {"Host": self.HOST, "Tailscale-User-Login": self.LOGIN}
        self.assertEqual(self.request("/platform/", Host=self.HOST)[0], 400)
        self.assertEqual(self.request("/platform/", Host=self.HOST, **{"Tailscale-User-Login": "other"})[0], 400)
        self.assertEqual(self.request("/platform/", **headers)[0], 200)
        self.assertEqual(self.request("/", **headers)[0], 400)
        self.assertEqual(self.request("/platform/calculate", self.calculation(), **headers)[0], 400)
        self.assertEqual(self.request("/platform/calculate", self.calculation(),
                                      Origin=f"https://{self.HOST}", **headers)[0], 200)
        with self.assertRaises(ValueError):
            create_server(platform=True, synthetic_only=False, tailnet_access=(self.HOST, self.LOGIN))

    def test_desktop_entry_points_and_separate_studio_route(self):
        with create_server(platform=True) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                for url in ("/", "/platform", "/index.html", "/platform/index.html", "/platform/?view=desktop"):
                    with self.subTest(url=url):
                        self.assertEqual(self.request(url, server=server, include_location=True), (302, "/platform/"))
                port = server.server_port
                self.assertEqual(self.request("/platform/", server=server, include_location=True,
                                              Host=f"localhost:{port}"),
                                 (302, f"http://127.0.0.1:{port}/platform/"))
                self.assertEqual(self.request("/platform", server=server, Host="foreign.invalid")[0], 400)
                status, page = self.request("/platform/", server=server)
                self.assertEqual(status, 200)
                self.assertIn(b'href="/research-studio/"', page)
                status, studio = self.request("/research-studio/", server=server)
                self.assertEqual(status, 200)
                self.assertIn(b'href="/platform/"', studio)
                self.assertIn(b'<form method="post"', studio)
                self.assertEqual(self.request("/research-studio/", b"", server=server,
                                              Origin="https://foreign.invalid")[0], 400)
                self.assertEqual(self.request("/research-studio/")[0], 400)
            finally:
                server.shutdown()
                worker.join()
