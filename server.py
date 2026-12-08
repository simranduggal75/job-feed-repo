"""GET /jobs?city=Pune&q=analyst  ->  JSON list of fresher posts, newest first.

Standard library only (no framework to install). Run locally:  python server.py  (port 8000)
Optional: fresher_only=false to include experienced posts.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from jobfeed.feed import load, search

JOBS = load()  # 325 posts, read once at startup


def route(path):
    """Pure function (status, body) so it can be tested without opening a port."""
    parts = urlsplit(path)
    if parts.path.rstrip("/") not in ("/jobs", "/api/jobs"):
        return 404, {"error": "not found", "try": "/jobs?city=Pune&q=analyst"}
    qs = parse_qs(parts.query)
    first = lambda key: (qs.get(key) or [None])[0]
    fresher_only = (first("fresher_only") or "true").strip().lower() not in ("false", "0", "no")
    return 200, search(JOBS, city=first("city"), role_contains=first("q"), fresher_only=fresher_only)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = route(self.path)
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        if status == 200:
            self.send_header("X-Total-Count", str(len(body)))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Serving on http://localhost:{port}/jobs?city=Pune&q=analyst")
    ThreadingHTTPServer(("", port), Handler).serve_forever()
