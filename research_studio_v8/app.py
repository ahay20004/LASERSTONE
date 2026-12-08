"""Loopback-only browser UI; no external services. Python 3.10+."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from email.parser import BytesParser
from email.policy import default
from pathlib import Path
from tempfile import TemporaryDirectory
from html import escape
import json
import webbrowser
from .workflow import inspect, package
PAGE='''<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LASERSTONE Research Studio</title><style>body{font:18px system-ui;max-width:720px;margin:30px auto;padding:16px}label{display:block;margin:18px 0}button,input{font:inherit;max-width:100%}pre{white-space:pre-wrap;direction:ltr;overflow-wrap:anywhere}</style><h1>LASERSTONE™ Research Studio</h1><p>معالجة محلية — لا تحقق تجريبي تلقائي</p><form method="post" enctype="multipart/form-data"><label>المخطوطة Word <input required type="file" name="source" accept=".docx"></label><label>تقرير المحكم Word <input type="file" name="reviewer" accept=".docx"></label><label>بيانات LS-SEI JSON <input type="file" name="evidence" accept=".json"></label><label>تعديلات معتمدة JSON <input type="file" name="edits" accept=".json"></label><button name="action" value="audit">تقييم</button> <button name="action" value="export">إخراج الحزمة</button></form></html>'''

LOOPBACK = "127.0.0.1"
MAX_REQUEST_BYTES = 20_000_000


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, format, *args):
        """Keep request details out of the launcher log."""

    def send(self, body, content_type="text/html; charset=utf-8", status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        if content_type == "application/zip":
            self.send_header("Content-Disposition", 'attachment; filename="laserstone-research.zip"')
        self.end_headers()
        self.wfile.write(body)

    def permits_local_request(self):
        expected = f"{LOOPBACK}:{self.server.server_port}"
        return (
            self.server.server_address[0] == LOOPBACK
            and self.client_address[0] == LOOPBACK
            and self.headers.get_all("Host") == [expected]
            and self.path == "/"
            and (self.command != "POST" or self.headers.get_all("Origin") == [f"http://{expected}"])
        )

    def do_GET(self):
        if self.permits_local_request():
            self.send(PAGE.encode())
        else:
            self.send(b"Local Research Studio route required", status=400)

    def do_POST(self):
        if not self.permits_local_request():
            self.send(b"Local Research Studio origin required", status=400)
            return
        try:
            fields = self.read_form()
            with TemporaryDirectory() as temporary_directory:
                root = Path(temporary_directory)
                source = root / "source.docx"
                source.write_bytes(fields["source"])
                reviewer = None
                if fields.get("reviewer"):
                    reviewer = root / "reviewer.docx"
                    reviewer.write_bytes(fields["reviewer"])
                evidence = json.loads(fields.get("evidence") or b"{}")
                if fields["action"] == b"export":
                    edits = json.loads(fields["edits"])
                    data = package(source, root / "output.docx", edits, reviewer, evidence)
                    self.send(data, "application/zip")
                else:
                    result = inspect(source, reviewer, evidence)
                    details = escape(json.dumps(result, ensure_ascii=False, indent=2))
                    self.send(PAGE.replace("</html>", f"<pre>{details}</pre></html>").encode())
        except Exception:
            message = "تعذر إتمام الطلب. راجع المستندات والحقول وسجل اعتماد التعديلات."
            self.send(PAGE.replace("</html>", f'<p role="alert">{message}</p></html>').encode(), status=400)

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
    from local_unified_view import build

    return webbrowser.open(build(research_studio_port=server.server_port).as_uri())


def create_server():
    return HTTPServer((LOOPBACK, 0), Handler)


def main():
    with create_server() as server:
        open_workspace(server)
        print(f"Research Studio: http://{LOOPBACK}:{server.server_port}/")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return


if __name__ == "__main__":
    main()
