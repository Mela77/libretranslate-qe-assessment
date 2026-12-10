"""Fault-injection stub used to prove that infrastructure failures are NOT hidden by the known-defect tests.

It answers GET /languages like a healthy instance (so the pre-flight check passes) and breaks POST /translate:
  503   -> HTTP 503 HTML page (gateway/upstream down)
  reset -> closes the connection without a response
  hang  -> never answers (use a small LIBRETRANSLATE_TIMEOUT)

Usage:  python tools/fault_stub.py <503|reset|hang> <port>
"""
import http.server
import json
import sys
import time

MODE = sys.argv[1]
PORT = int(sys.argv[2])


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = json.dumps([{"code": "en", "name": "English", "targets": ["es"]},
                           {"code": "es", "name": "Spanish", "targets": ["en"]}]).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if MODE == "503":
            self.send_response(503)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html>upstream down</html>")
        elif MODE == "reset":
            self.connection.close()
        else:
            time.sleep(60)


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
