import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import yaml
from patera import HttpStatus

from .open_api_document import OPEN_API_DOCUMENT


class TargetHandler(BaseHTTPRequestHandler):
    """Echoes requests, with a few special paths."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:
        pass

    def answer(self, status, body: bytes, content_type: str, *headers) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def handle_any(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        path = self.path.partition("?")[0]
        if path == "/redirect":
            self.answer(HttpStatus.FOUND, b"", "text/plain", ("Location", "/echo"))
        elif path == "/slow":
            time.sleep(1.5)
            self.answer(HttpStatus.OK, b"slow", "text/plain")
        elif path == "/binary":
            self.answer(HttpStatus.OK, b"\x89PNG\x00\xff", "image/png")
        elif path == "/missing":
            self.answer(HttpStatus.NOT_FOUND, b'{"error":"no"}', "application/json")
        elif path == "/openapi/specs.json":
            document = json.dumps(OPEN_API_DOCUMENT).encode()
            self.answer(HttpStatus.OK, document, "application/json")
        elif path == "/openapi/specs.yaml":
            document = yaml.safe_dump(OPEN_API_DOCUMENT).encode()
            self.answer(HttpStatus.OK, document, "application/yaml")
        elif path == "/login":
            data = json.dumps({"token": "t-123", "user": {"ids": [7, 8]}}).encode()
            cookie = ("Set-Cookie", "session=abc; Path=/")
            self.answer(HttpStatus.OK, data, "application/json", cookie)
        else:
            data = {
                "method": self.command,
                "path": self.path,
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body.decode(errors="replace"),
            }
            self.answer(HttpStatus.OK, json.dumps(data).encode(), "application/json")

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_any
    do_HEAD = do_OPTIONS = do_PURGE = handle_any


class TargetServer:
    def __init__(self) -> None:
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), TargetHandler)
        self._server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self._server.server_port}"

    def __enter__(self) -> "TargetServer":
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *error) -> None:
        self._server.shutdown()
        self._server.server_close()
