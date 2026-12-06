"""Tiny dashboard server (standard library only): python -m bondengine.web"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .api import compute

INDEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(INDEX, "rb") as f: self._send(200, f.read(), "text/html; charset=utf-8")
        else: self._send(404, b'{"error":"not found"}')
    def do_POST(self):
        if self.path != "/api/price": return self._send(404, b'{"error":"not found"}')
        try:
            n = int(self.headers.get("Content-Length", 0))
            self._send(200, json.dumps(compute(json.loads(self.rfile.read(n)))).encode())
        except (ValueError, json.JSONDecodeError) as e:
            self._send(400, json.dumps({"error": str(e)}).encode())
    def log_message(self, *a): pass

def main(port=8000):
    print(f"Dashboard running at http://localhost:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8000)
