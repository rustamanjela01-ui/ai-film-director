"""Local browser editor for shot plans, using the same validator as the CLI."""
import json
import secrets
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .continuity import validate
from .csv_export import make_csv
from . import __version__

ROOT = Path(__file__).resolve().parent
MAX_REQUEST = 2 * 1024 * 1024
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/editor.js": ("editor.js", "text/javascript; charset=utf-8"),
    "/editor.css": ("editor.css", "text/css; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}
DEMO_FILES = {
    "/api/demo": ROOT.parent / "examples" / "doorway.json",
    "/api/broken": ROOT.parent / "examples" / "doorway_broken.json",
    "/api/template": ROOT.parent / "templates" / "shot_plan.json",
}

def report(plan):
    issues = validate(plan)
    return {
        "errors": sum(i.severity == "ERROR" for i in issues),
        "warnings": sum(i.severity == "WARN" for i in issues),
        "issues": [i.to_dict() for i in issues],
    }

class EditorServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0):
        super().__init__(("127.0.0.1", port), EditorHandler)
        self.token = secrets.token_urlsafe(32)
        self.origin = f"http://127.0.0.1:{self.server_port}"

class EditorHandler(BaseHTTPRequestHandler):
    """Expose only a fixed page, packaged samples and in-memory JSON operations."""
    server_version = "FilmDirectorEditor"

    def log_message(self, *_):
        # Avoid printing titles or creative material from browser requests.
        pass

    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status, data):
        self.reply(status, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def allowed_host(self):
        # Refuse non-local Host values, including DNS-rebinding domains.
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def authorized(self):
        return self.allowed_host() and self.headers.get("X-Editor-Token") == self.server.token

    def do_GET(self):
        if not self.allowed_host():
            self.reply_json(HTTPStatus.FORBIDDEN, {"error": "Local host required."})
            return
        path = urlsplit(self.path).path
        try:
            if path in ASSETS:
                filename, content_type = ASSETS[path]
                data = (ROOT / "web" / filename).read_bytes()
                if path == "/":
                    data = data.replace(b"__EDITOR_TOKEN__", self.server.token.encode()).replace(b"__VERSION__", __version__.encode())
                self.reply(200, content_type, data)
            elif path in DEMO_FILES:
                if not self.authorized():
                    self.reply_json(403, {"error": "Editor token required."})
                    return
                self.reply(200, "application/json; charset=utf-8", DEMO_FILES[path].read_bytes())
            else:
                self.reply_json(404, {"error": "Not found."})
        except OSError:
            self.reply_json(500, {"error": "Packaged editor file unavailable."})

    def do_POST(self):
        path = urlsplit(self.path).path
        if not self.authorized() or self.headers.get("Origin") != self.server.origin:
            self.reply_json(403, {"error": "Local editor authorization required."})
            return
        if path not in ("/api/validate", "/api/export"):
            self.reply_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.reply_json(415, {"error": "JSON required."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_REQUEST:
                self.reply_json(413, {"error": "Plan exceeds the 2 MiB limit or is empty."})
                return
            def reject_constant(value):
                raise ValueError(f"Invalid JSON constant: {value}")
            plan = json.loads(self.rfile.read(length), parse_constant=reject_constant)
        except (ValueError, UnicodeError, RecursionError):
            self.reply_json(400, {"error": "Invalid JSON."})
            return
        try:
            if path == "/api/validate":
                self.reply_json(200, report(plan))
            else:
                findings = report(plan)
                if findings["errors"]:
                    self.reply_json(422, {"error": "Resolve plan errors before exporting.", **findings})
                else:
                    self.reply(200, "text/csv; charset=utf-8", make_csv(plan))
        except (ValueError, TypeError, OverflowError, RecursionError):
            self.reply_json(400, {"error": "Plan contains unsupported values."})

def run_editor(port=0, open_browser=True):
    try:
        server = EditorServer(port)
    except OSError as error:
        print(f"Cannot start local editor: {error}")
        return 2
    print(f"AI Film Director {__version__}: {server.origin}", flush=True)
    print("Local only. Press Ctrl+C to stop.", flush=True)
    try:
        if open_browser:
            webbrowser.open(server.origin)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
