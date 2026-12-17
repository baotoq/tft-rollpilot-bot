"""A single in-memory synthetic match. Each local request advances at most one round."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock

from . import arena, arena_v2


class Match:
    """One sequence per process. Pausing requires no work and consumes no randomness."""

    def __init__(self):
        self._lock = Lock()
        self._engine = None
        self._id = None
        self._index = 0

    def _discard(self):
        if self._engine is not None:
            self._engine.close()
        self._engine = self._id = None
        self._index = 0

    def close(self):
        with self._lock:
            self._discard()

    def apply(self, command: dict) -> dict:
        if not isinstance(command, dict):
            raise ValueError
        with self._lock:
            if command.get("action") == "start" and command.keys() == {"action", "seed", "style"}:
                seed, style = command["seed"], command["style"]
                if (type(seed) is not int or not 0 <= seed <= arena.MAX_SEED
                        or not isinstance(style, str) or style not in arena.STYLES):
                    raise ValueError
                self._discard()
                self._id = token_urlsafe(16)
                self._engine = arena_v2.steps(seed=seed, style=style)
                return {"run": self._id, "hp": arena.START_VITALITY, "shards": arena.START_SHARDS,
                        "limit": arena.MAX_ROUNDS, "players": 1 + len(arena.RIVALS)}
            if (command.keys() != {"action", "run", "after"} or command["action"] not in ("step", "stop")
                    or type(command["after"]) is not int or not isinstance(command["run"], str)):
                raise ValueError
            if self._engine is None or command["run"] != self._id or command["after"] != self._index:
                raise LookupError("Expired match or duplicate step")
            if command["action"] == "stop":
                self._discard()
                return {"stopped": True}
            row, final = next(self._engine)
            self._index += 1
            if final is not None:
                self._discard()
            return {"row": row, "final": final}


def _page():
    folder = Path(__file__).parent
    data = (folder / "arena_live.html").read_text(encoding="utf-8")
    script = (folder / "arena_live.js").read_text(encoding="utf-8")
    sha = b64encode(sha256(script.encode()).digest()).decode("ascii")
    policy = ("default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; "
              f"style-src 'unsafe-inline'; script-src 'sha256-{sha}'; connect-src 'self'")
    return data.replace("__SCRIPT__", script).encode(), policy


class LocalServer(ThreadingHTTPServer):
    # Browser preconnects should not block a legitimate request.
    daemon_threads = True

    def __init__(self):
        self.page, self.policy = _page()
        self.match = Match()
        self.path_prefix = "/" + token_urlsafe(24) + "/"
        super().__init__(("127.0.0.1", 0), _Handler)
        self.authority = f"127.0.0.1:{self.server_port}"
        self.url = f"http://{self.authority}{self.path_prefix}"

    def server_close(self):
        super().server_close()
        self.match.close()


class _Handler(BaseHTTPRequestHandler):
    timeout = 4
    server: LocalServer

    def log_message(self, *args):
        pass  # No requests (including the random capability URL) logged.

    def _send(self, status, data=b"", mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Content-Security-Policy", self.server.policy)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(data)

    def _allowed(self, endpoint):
        return (self.path == self.server.path_prefix + endpoint
                and self.headers.get_all("Host") == [self.server.authority])

    def do_GET(self):
        if not self._allowed(""):
            return self._send(404)
        self._send(200, self.server.page, "text/html")

    def do_POST(self):
        if not self._allowed("tick"):
            return self._send(404)
        if (self.headers.get_all("Origin") != ["http://" + self.server.authority]
                or self.headers.get_all("Content-Type") != ["application/json"]
                or self.headers.get_all("Transfer-Encoding")):
            return self._send(403)
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 3:
            return self._send(400)
        length = int(lengths[0])
        if not 1 <= length <= 256:
            return self._send(413)
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError
            result = self.server.match.apply(json.loads(body.decode("utf-8")))
        except (ValueError, RecursionError):
            return self._send(400)
        except LookupError:
            return self._send(409)
        self._send(200, json.dumps(result, separators=(",", ":")).encode())


def serve(json_output=False):
    """Start a loopback-only server with no browser launch or public bind option."""
    with LocalServer() as server:
        print(json.dumps({"url": server.url, "synthetic": True}) if json_output else
              f"Arena v2 · Mở trong trình duyệt trên máy này:\n{server.url}\nCtrl+C để tắt.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
