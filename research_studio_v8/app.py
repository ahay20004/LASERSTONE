"""Loopback-only browser UI; no external services. Python 3.10+."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from email.parser import BytesParser
from email.policy import default
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import webbrowser
from .workflow import inspect, package
PAGE='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LASERSTONE Research Studio</title><style>body{font:18px system-ui;max-width:720px;margin:30px auto;padding:16px}label{display:block;margin:18px 0}button,input{font:inherit;max-width:100%}pre{white-space:pre-wrap;direction:ltr;overflow-wrap:anywhere}</style><h1>LASERSTONE™ Research Studio</h1><p>معالجة محلية — لا تحقق تجريبي تلقائي</p><form method="post" enctype="multipart/form-data"><label>المخطوطة Word <input required type="file" name="source" accept=".docx"></label><label>تقرير المحكم Word <input type="file" name="reviewer" accept=".docx"></label><label>بيانات LS-SEI JSON <input type="file" name="evidence" accept=".json"></label><label>تعديلات معتمدة JSON <input type="file" name="edits" accept=".json"></label><button name="action" value="audit">تقييم</button> <button name="action" value="export">إخراج الحزمة</button></form></html>'''

LOOPBACK = "127.0.0.1"
MAX_REQUEST_BYTES = 20_000_000
PLATFORM_ROUTE = "/platform/"
STUDIO_ROUTE = "/research-studio/"
PLATFORM_ALIASES = frozenset(("/platform", "/platform/index.html", "/index.html"))
PLATFORM_PORT = 8786
SYNTHETIC_PLATFORM_PORT = 8787
CALCULATE_ROUTE = PLATFORM_ROUTE + "calculate"
COUNCIL_ROUTE = PLATFORM_ROUTE + "council"
MAX_CALCULATION_BYTES = 2048
PLATFORM_ASSETS = {
    "": "text/html; charset=utf-8",
    "style.css": "text/css; charset=utf-8",
    "i18n.js": "text/javascript; charset=utf-8",
    "welcome-language.js": "text/javascript; charset=utf-8",
    "manifest.webmanifest": "application/manifest+json",
    "icon.svg": "image/svg+xml",
}


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, format, *args):
        """Keep request details out of the launcher log."""

    def send(self, body, content_type="text/html; charset=utf-8", status=200, *, platform=False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        csp = "default-src 'none'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
        if platform:
            csp += "; script-src 'self'; connect-src 'self'; img-src 'self'; manifest-src 'self'; form-action 'none'"
        else:
            csp += "; form-action 'self'"
        self.send_header("Content-Security-Policy", csp)
        if content_type == "application/zip":
            self.send_header("Content-Disposition", 'attachment; filename="laserstone-research.zip"')
        self.end_headers()
        self.wfile.write(body)

    def permits_local_request(self, path="/", *, localhost_alias=False):
        expected = f"{LOOPBACK}:{self.server.server_port}"
        hosts = ([expected], [f"localhost:{self.server.server_port}"]) if localhost_alias else ([expected],)
        return (
            self.server.server_address[0] == LOOPBACK
            and self.client_address[0] == LOOPBACK
            and self.headers.get_all("Host") in hosts
            and self.path == path
            and (self.command != "POST" or self.headers.get_all("Origin") == [f"http://{expected}"])
        )

    def permits_platform_request(self, path):
        if self.permits_local_request(path):
            return True
        access = getattr(self.server, "tailnet_access", None)
        if access is None:
            return False
        host, login = access
        return (
            self.server.server_address[0] == LOOPBACK
            and self.client_address[0] == LOOPBACK
            and self.headers.get_all("Host") == [host]
            and self.headers.get_all("Tailscale-User-Login") == [login]
            and self.path == path
            and (self.command != "POST" or self.headers.get_all("Origin") == [f"https://{host}"])
        )

    def do_GET(self):
        assets = getattr(self.server, "platform_assets", {})
        path = self.path.partition("?")[0]
        synthetic = getattr(self.server, "synthetic_only", False)
        if self.path in assets and self.permits_platform_request(self.path):
            body, content_type = assets[self.path]
            self.send(body, content_type, platform=True)
            return
        if assets and (path in PLATFORM_ALIASES or path == PLATFORM_ROUTE or (path == "/" and not synthetic)):
            if self.permits_platform_request(self.path):
                self.redirect_to_platform(PLATFORM_ROUTE)
                return
            if self.permits_local_request(self.path, localhost_alias=True):
                self.redirect_to_platform(f"http://{LOOPBACK}:{self.server.server_port}{PLATFORM_ROUTE}")
                return
        if not synthetic and self.permits_local_request(self.studio_path()):
            self.send(self.studio_page().encode())
            return
        self.send(b"Valid local LASERSTONE route required", status=400)

    def redirect_to_platform(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def studio_path(self):
        return STUDIO_ROUTE if getattr(self.server, "platform_assets", {}) else "/"

    def studio_page(self):
        if self.studio_path() == STUDIO_ROUTE:
            return PAGE.replace("<form ", f'<p><a href="{PLATFORM_ROUTE}">العودة إلى المنصة الموحدة</a></p><form ', 1)
        return PAGE

    def do_POST(self):
        if self.path == CALCULATE_ROUTE and getattr(self.server, "platform_assets", None):
            self.calculate_optical()
            return
        if self.path == COUNCIL_ROUTE and getattr(self.server, "browser_council", None):
            self.run_council()
            return
        if getattr(self.server, "synthetic_only", False) or not self.permits_local_request(self.studio_path()):
            self.send(b"Local Research Studio origin required", status=400)
            return
        try:
            fields = self.read_form()
            source = fields["source"]
            reviewer = fields.get("reviewer")
            evidence = json.loads(fields.get("evidence") or b"{}")
            if fields["action"] == b"export":
                edits = json.loads(fields["edits"])
                data = package(source, None, edits, reviewer, evidence)
                self.send(data, "application/zip")
            else:
                result = inspect(source, reviewer, evidence)
                details = escape(json.dumps(result, ensure_ascii=False, indent=2))
                self.send(self.studio_page().replace("</html>", f"<pre>{details}</pre></html>").encode())
        except Exception:
            message = "تعذر إتمام الطلب. راجع المستندات والحقول وسجل اعتماد التعديلات."
            self.send(self.studio_page().replace("</html>", f'<p role="alert">{message}</p></html>').encode(), status=400)

    def calculate_optical(self):
        from decimal import DecimalException
        from local_optical_controls import calculate

        try:
            if not self.permits_platform_request(CALCULATE_ROUTE):
                raise ValueError("Invalid calculation origin")
            payload = self.read_json(MAX_CALCULATION_BYTES)
            result = calculate(payload, self.server.platform_revision)
            self.send(json.dumps(result).encode(), "application/json")
        except (ValueError, DecimalException, OSError, RecursionError):
            self.send(b'{"error":"Invalid calculation request"}', "application/json", 400)

    def run_council(self):
        from council_browser import REQUEST_LIMIT

        if not self.permits_platform_request(COUNCIL_ROUTE):
            self.send(b'{"error":"Local Council origin required"}', "application/json", 403)
            return
        try:
            result = self.server.browser_council.dispatch(self.read_json(REQUEST_LIMIT))
            body = json.dumps(result, ensure_ascii=False).encode("utf-8")
        except PermissionError:
            self.send(b'{"error":"Council governance denied the request"}', "application/json", 403)
            return
        except (ValueError, OSError, RecursionError, KeyError, TypeError):
            message = "تعذر تطبيق الطلب. تحقق من المهمة والأدلة وترتيب المراجعات. / Check the task, evidence and review sequence."
            self.send(json.dumps({"error": message}).encode(), "application/json", 400)
            return
        self.send(body, "application/json")

    def read_json(self, limit):
        sizes = self.headers.get_all("Content-Length")
        if (not sizes or len(sizes) != 1 or self.headers.get_all("Transfer-Encoding")
                or self.headers.get_all("Content-Type") != ["application/json"]):
            raise ValueError("Invalid request framing")
        length = int(sizes[0])
        if not 0 < length <= limit:
            raise ValueError("Invalid request size")
        return json.loads(self.rfile.read(length))

    def read_form(self):
        length = int(self.headers["Content-Length"])
        if not 0 < length <= MAX_REQUEST_BYTES or self.headers.get_content_type() != "multipart/form-data":
            raise ValueError("Expected a bounded multipart form")
        content_type = self.headers["Content-Type"]
        message = BytesParser(policy=default).parsebytes(
            f"Content-Type: {content_type}\r\n\r\n".encode() + self.rfile.read(length)
        )
        if message.defects or not message.is_multipart():
            raise ValueError("Invalid multipart form")
        fields = {}
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if name not in {"source", "reviewer", "evidence", "edits", "action"} or name in fields:
                raise ValueError("Unexpected or repeated form field")
            fields[name] = part.get_payload(decode=True)
        if not fields.get("source") or fields.get("action") not in {b"audit", b"export"}:
            raise ValueError("Source document and action are required")
        return fields


def open_workspace(server):
    if getattr(server, "platform_assets", {}):
        return webbrowser.open(f"http://{LOOPBACK}:{server.server_port}{STUDIO_ROUTE}")

    from local_unified_view import build

    return webbrowser.open(build(research_studio_port=server.server_port).as_uri())


def create_server(*, platform=False, synthetic_only=False, port=0, tailnet_access=None,
                  uai_acceptance=False, research_root=None):
    if uai_acceptance and not (platform and synthetic_only):
        raise ValueError("Persistent acceptance requires the synthetic platform")
    if tailnet_access is not None:
        host, login = tailnet_access
        if (not platform or not synthetic_only
                or not re.fullmatch(r"[a-z0-9-]{1,63}\.[a-z0-9-]{1,63}\.ts\.net", host)
                or not re.fullmatch(r"[\x21-\x7e]{3,254}", login)):
            raise ValueError("Tailnet access requires a synthetic platform and an approved identity")
    server = ThreadingHTTPServer((LOOPBACK, port), Handler)
    server.synthetic_only = synthetic_only
    server.tailnet_access = tailnet_access
    if platform:
        from council_browser import BrowserCouncil
        from local_unified_view import build, checkout_identity

        try:
            revision = checkout_identity()
            with TemporaryDirectory() as directory:
                page = build(output_dir=Path(directory), live_calculators=True,
                             research_studio_port=None if synthetic_only else server.server_port,
                             synthetic_only=synthetic_only, uai_acceptance=uai_acceptance)
                server.platform_assets = {
                    PLATFORM_ROUTE + filename: (
                        ((page.parent / filename) if filename else page).read_bytes(), content_type
                    )
                    for filename, content_type in PLATFORM_ASSETS.items()
                }
            if checkout_identity() != revision:
                raise ValueError("Source changed while building the platform")
            server.platform_revision = revision[0]
            assets = {path: sha256(body).hexdigest() for path, (body, _) in server.platform_assets.items()}
            server.platform_build_sha256 = sha256(json.dumps(assets, sort_keys=True).encode("ascii")).hexdigest()
            server.browser_council = BrowserCouncil(synthetic=synthetic_only, revision=revision[0],
                                                   research_root=research_root, uai_acceptance=uai_acceptance,
                                                   build_sha256=server.platform_build_sha256)
        except Exception:
            server.server_close()
            raise
    return server


def open_platform(server):
    return webbrowser.open(f"http://{LOOPBACK}:{server.server_port}{PLATFORM_ROUTE}")


def main():
    from argparse import ArgumentParser
    from os import environ

    parser = ArgumentParser()
    parser.add_argument("--platform", action="store_true")
    parser.add_argument("--synthetic-only", action="store_true")
    parser.add_argument("--uai-acceptance", action="store_true",
                        help="Enable the owner-authenticated persistent synthetic acceptance case")
    args = parser.parse_args()
    platform = args.platform or args.synthetic_only
    host = environ.get("LASERSTONE_TAILNET_HOST")
    login = environ.get("LASERSTONE_TAILNET_OWNER")
    if args.synthetic_only and bool(host) != bool(login):
        parser.error("Set both approved Tailscale access values or leave both unset")
    if args.uai_acceptance and (not args.synthetic_only
                               or not 32 <= len(environ.get("LASERSTONE_RESEARCH_OWNER_TOKEN", "")) <= 256):
        parser.error("Persistent acceptance requires --synthetic-only and the configured owner token")
    port = 0
    if platform:
        port = SYNTHETIC_PLATFORM_PORT if args.synthetic_only else PLATFORM_PORT
    with create_server(platform=platform, synthetic_only=args.synthetic_only, port=port,
                       tailnet_access=(host, login) if args.synthetic_only and host else None,
                       uai_acceptance=args.uai_acceptance) as server:
        if platform:
            print(f"LASERSTONE: http://{LOOPBACK}:{server.server_port}{PLATFORM_ROUTE}", flush=True)
            open_platform(server)
        else:
            open_workspace(server)
            print(f"Research Studio: http://{LOOPBACK}:{server.server_port}/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return


if __name__ == "__main__":
    main()
