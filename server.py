"""Run the API locally, without AWS.

    python server.py            # listens on http://localhost:8000
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from api.app import get_store, route


class Handler(BaseHTTPRequestHandler):
    def _handle(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode("utf-8") if length else None
        try:
            status, payload = route(get_store(), self.command, self.path.split("?")[0], body)
        except Exception:
            status, payload = 500, {"error": "Internal server error"}
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = _handle
    do_POST = _handle

    def log_message(self, fmt, *args):
        print(f"{self.command} {self.path} -> {args[1] if len(args) > 1 else ''}")


if __name__ == "__main__":
    print("Library API running on http://localhost:8000")
    ThreadingHTTPServer(("localhost", 8000), Handler).serve_forever()
