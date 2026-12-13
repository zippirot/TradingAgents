"""Local console server: front end, run events (SSE) and the saved report."""

from __future__ import annotations

import json
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from cli.console import PRODUCT_NAME
from cli.console.events import EventLog

KEEPALIVE_SECONDS = 15.0
_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".jsonl": "application/x-ndjson; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".svg": "image/svg+xml",
}


def _content_type(path: Path) -> str:
    return (_TYPES.get(path.suffix.lower())
            or mimetypes.guess_type(path.name)[0]
            or "application/octet-stream")


def _inside(base: Path, rel: str) -> Path | None:
    """The file ``rel`` under ``base`` if it resolves inside ``base``."""
    if "\0" in rel:
        return None
    try:
        root = base.resolve()
        target = (root / rel).resolve()
    except (OSError, ValueError):
        return None
    if target.is_relative_to(root) and target.is_file():
        return target
    return None


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, *args):  # keep the terminal quiet
        pass

    def end_headers(self):
        # Every response, errors included: browsers must not guess a content type.
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def _send(self, status: int, body: bytes, ctype: str = "text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path | None):
        if path is None:
            return self._send(404, b"not found")
        try:
            data = path.read_bytes()
        except OSError:
            return self._send(404, b"not found")
        self._send(200, data, _content_type(path))

    def do_GET(self):  # noqa: N802
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return self._send(403, b"forbidden")
        parts = urlsplit(self.path)
        path = unquote(parts.path)
        owner: ConsoleServer = self.server.owner
        if path == "/":
            return self._send_file(_inside(owner.static_dir, "index.html"))
        if path.startswith("/static/"):
            return self._send_file(_inside(owner.static_dir, path[len("/static/"):]))
        if path.startswith("/report/"):
            report_dir = owner.report_dir
            if report_dir is None:
                return self._send(404, b"not found")
            return self._send_file(_inside(report_dir, path[len("/report/"):]))
        if path == "/api/state":
            body = json.dumps({"product": PRODUCT_NAME,
                               "events_after": len(owner.log.since(0))})
            return self._send(200, body.encode(), "application/json; charset=utf-8")
        if path == "/events":
            return self._stream(parts.query)
        self._send(404, b"not found")

    def _stream(self, query: str):
        owner: ConsoleServer = self.server.owner
        raw = self.headers.get("Last-Event-ID") or parse_qs(query).get("after", ["0"])[0]
        try:
            after = max(int(raw), 0)
        except ValueError:
            after = 0
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        idle = 0.0
        try:
            while not owner.stopping.is_set():
                events = owner.log.wait(after, 1.0)
                if events:
                    for ev in events:
                        payload = json.dumps(ev, ensure_ascii=False, default=str)
                        self.wfile.write(f"id: {ev['id']}\ndata: {payload}\n\n".encode())
                        after = ev["id"]
                    self.wfile.flush()
                    idle = 0.0
                elif owner.log.closed:
                    break
                else:
                    idle += 1.0
                    if idle >= KEEPALIVE_SECONDS:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
                        idle = 0.0
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    owner: ConsoleServer


class ConsoleServer:
    def __init__(self, log: EventLog, static_dir: Path,
                 report_dir: Path | None = None, port: int = 0):
        self.log = log
        self.static_dir = Path(static_dir)
        self.report_dir = Path(report_dir) if report_dir else None
        self.port = port
        self.stopping = threading.Event()
        self._httpd: _Server | None = None

    def start(self) -> str:
        self._httpd = _Server(("127.0.0.1", self.port), _Handler)
        self._httpd.owner = self
        self.port = self._httpd.server_address[1]
        threading.Thread(target=self._httpd.serve_forever,
                         kwargs={"poll_interval": 0.05}, daemon=True).start()
        return f"http://127.0.0.1:{self.port}/"

    def set_report_dir(self, path: Path) -> None:
        self.report_dir = Path(path)

    def stop(self) -> None:
        self.stopping.set()
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
