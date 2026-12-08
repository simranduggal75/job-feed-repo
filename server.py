"""GET /jobs?city=Pune&q=analyst  ->  JSON list of fresher posts, newest first.

Standard library only (no framework to install). Run locally:  python server.py  (port 8000)
Optional: fresher_only=false to include experienced posts.
On Vercel the same logic is served through `app` (a plain WSGI function, no framework).
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from jobfeed.feed import load, search

JOBS = load()  # 325 posts, read once at startup
USAGE = {"endpoint": "GET /jobs", "example": "/jobs?city=Pune&q=analyst",
         "params": {"city": "city name, aliases work (bangalore -> Bengaluru)",
                    "q": "text the job title contains, any case",
                    "fresher_only": "true (default) or false"}}


def route(path):
    """Pure function (status, body) so it can be tested without opening a port."""
    parts = urlsplit(path)
    clean_path = parts.path.rstrip("/")
    if clean_path == "":
        return 200, USAGE
    if clean_path not in ("/jobs", "/api/jobs"):
        return 404, {"error": "not found", "try": "/jobs?city=Pune&q=analyst"}
    qs = parse_qs(parts.query)
    first = lambda key: (qs.get(key) or [None])[0]
    fresher_only = (first("fresher_only") or "true").strip().lower() not in ("false", "0", "no")
    return 200, search(JOBS, city=first("city"), role_contains=first("q"), fresher_only=fresher_only)


def render(path):
    """route() plus the JSON bytes and headers, shared by the local server and the WSGI app."""
    status, body = route(path)
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = [("Content-Type", "application/json; charset=utf-8"),
               ("Access-Control-Allow-Origin", "*"),
               ("Content-Length", str(len(data)))]
    if status == 200 and isinstance(body, list):
        headers.append(("X-Total-Count", str(len(body))))
    return status, headers, data


def app(environ, start_response):
    """WSGI entry point: the top-level `app` Vercel's Python runtime looks for in server.py."""
    query = environ.get("QUERY_STRING", "")
    path = environ.get("PATH_INFO", "/") + ("?" + query if query else "")
    status, headers, data = render(path)
    start_response(f"{status} {'OK' if status == 200 else 'Not Found'}", headers)
    return [data]


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, headers, data = render(self.path)
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Serving on http://localhost:{port}/jobs?city=Pune&q=analyst")
    ThreadingHTTPServer(("", port), Handler).serve_forever()
