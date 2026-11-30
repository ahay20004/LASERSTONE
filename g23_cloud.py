"""Authenticated single-owner spectral evidence pilot."""
import os
import hmac
import base64
import binascii
from pathlib import Path
from g23_evidence_web import PAGE, analyze_payload, BRANDING_ASSETS

def application(environ, start_response):
    def reply(status, body, mime="text/plain", extra=()):
        if isinstance(body, str):
            body = body.encode("utf-8")
        start_response(status, [("Content-Type", mime+"; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control","no-store"), ("X-Content-Type-Options","nosniff"), ("X-Frame-Options","DENY"), ("Referrer-Policy","no-referrer"), ("Strict-Transport-Security","max-age=31536000"), *extra])
        return [body]
    password = os.environ.get("LASERSTONE_PASSWORD", "")
    if len(password) < 24:
        return reply("503 Service Unavailable", "Pilot access not configured")
    path = environ.get("PATH_INFO", "")
    method = environ.get("REQUEST_METHOD", "")
    if path == "/health" and method == "GET":
        return reply("200 OK", "ok")
    try:
        scheme, token = environ.get("HTTP_AUTHORIZATION", "").split(" ", 1)
        supplied = base64.b64decode(token, validate=True)
        valid = scheme.lower() == "basic" and hmac.compare_digest(supplied, ("owner:"+password).encode())
    except (ValueError, binascii.Error):
        valid = False
    if not valid:
        return reply("401 Unauthorized", "Private pilot", extra=[("WWW-Authenticate",'Basic realm="LASERSTONE", charset="UTF-8"')])
    if method == "GET" and path == "/":
        return reply("200 OK", PAGE.replace("Local preview.", "Private cloud pilot."), "text/html")
    if method == "GET" and path in BRANDING_ASSETS:
        asset = Path(__file__).resolve().parent / path.lstrip("/")
        return reply("200 OK", asset.read_bytes(), BRANDING_ASSETS[path])
    if method == "GET" and path in ("/mobile/manifest.webmanifest","/mobile/icon.svg"):
        asset = Path(__file__).resolve().parent / path.lstrip("/")
        return reply("200 OK", asset.read_bytes(), "application/manifest+json" if asset.suffix == ".webmanifest" else "image/svg+xml")
    if method == "POST" and path == "/analyze":
        try:
            size = int(environ.get("CONTENT_LENGTH") or "0")
            if not 0 < size <= 65536 or environ.get("CONTENT_TYPE","").split(";")[0] != "application/json":
                raise ValueError()
            return reply("200 OK", analyze_payload(environ["wsgi.input"].read(size)), "application/json")
        except (ValueError, TypeError, OverflowError, KeyError):
            return reply("400 Bad Request", '{"error":"Invalid evidence record"}', "application/json")
    return reply("404 Not Found", "Not found")
