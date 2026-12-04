"""HTTP API for the lab queue.

Bodies are plain text, not JSON:
  GET  /health                  200  ok
  POST /join   {"name": "..."}  200  ticket number, or 400 if the name is rejected
  POST /next                    200  name, or 404 empty

Listen on PORT (default 8000). The queue file is DATA_DIR/queue.txt
(DATA_DIR defaults to /data). main() must bind 0.0.0.0 so the published
port is reachable. serve() must use the host it is given.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.queue import join, take


def serve(host: str, port: int, data_dir: str) -> None:
    """Listen until the process is stopped. Use join and take from app.queue."""
    root = Path(data_dir)
    root.mkdir(parents=True, exist_ok=True)
    queue_path = root / "queue.txt"
    backend = None
    if os.environ.get("QUEUE_BACKEND") == "redis":
        from app.redis_queue import RedisQueue

        backend = RedisQueue()

    class Handler(BaseHTTPRequestHandler):
        def _text(self, status: int, body: str) -> None:
            self.status = status
            payload = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self) -> None:
            if self.path == "/health":
                self._text(200, "ok")
            elif self.path == "/metrics" and backend:
                body, content_type = backend.metrics()
                self.status = 200
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._text(404, "not found")

        def do_POST(self) -> None:
            if self.path == "/join":
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 65536:
                        raise ValueError("invalid request length")
                    payload = json.loads(self.rfile.read(size).decode("utf-8"))
                    name = payload["name"]
                    ticket = backend.join(name) if backend else join(queue_path, name)
                except (KeyError, TypeError, ValueError):
                    self._text(400, "invalid name")
                except ConnectionError:
                    self._text(503, "database unavailable")
                else:
                    self._text(200, str(ticket))
            elif self.path == "/next":
                try:
                    name = backend.take() if backend else take(queue_path)
                except LookupError:
                    self._text(404, "empty")
                except ConnectionError:
                    self._text(503, "database unavailable")
                else:
                    self._text(200, name)
            else:
                self._text(404, "not found")

        def handle_one_request(self) -> None:
            if backend:
                with backend.observe(self):
                    super().handle_one_request()
            else:
                super().handle_one_request()

    class QueueServer(ThreadingHTTPServer):
        request_queue_size = 256

    with QueueServer((host, port), Handler) as server:
        server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
