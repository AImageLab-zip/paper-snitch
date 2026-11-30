"""Minimal HTTP wrapper around pdf2htmlEX.

POST /convert  {"pdf": "/app/media/...pdf", "dest_dir": "/app/media/htmls", "output": "name.html"}
GET  /health

Paths must resolve inside MEDIA_ROOT (the shared media volume); the output name
must be a plain file name. Runs the same arguments the annotator used before.
"""

import json
import os
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MEDIA_ROOT = os.path.realpath(os.environ.get("MEDIA_ROOT", "/app/media"))
TIMEOUT = int(os.environ.get("PDF2HTMLEX_TIMEOUT", "110"))
SAFE_NAME = re.compile(r"^[\w.\-]+\.html$")


def _inside_media(path):
    real = os.path.realpath(path)
    return real if real == MEDIA_ROOT or real.startswith(MEDIA_ROOT + os.sep) else None


class Handler(BaseHTTPRequestHandler):
    def _reply(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._reply(200, {"ok": True})
        else:
            self._reply(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/convert":
            return self._reply(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(min(length, 65536)) or b"{}")
            pdf = _inside_media(str(req["pdf"]))
            dest = _inside_media(str(req["dest_dir"]))
            output = str(req["output"])
        except (ValueError, KeyError, TypeError) as e:
            return self._reply(400, {"error": f"bad request: {e}"})
        if not pdf or not dest or not os.path.isfile(pdf):
            return self._reply(400, {"error": "pdf/dest_dir must exist inside the media root"})
        if not SAFE_NAME.match(output):
            return self._reply(400, {"error": "invalid output file name"})
        os.makedirs(dest, exist_ok=True)
        cmd = [
            "/usr/local/bin/pdf2htmlEX",
            "--process-outline", "0",
            "--zoom", "1.7",
            "--dest-dir", dest,
            pdf,
            output,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT,
                                  cwd=os.path.dirname(pdf))
        except subprocess.TimeoutExpired:
            return self._reply(504, {"error": f"pdf2htmlEX timed out after {TIMEOUT}s"})
        if proc.returncode != 0:
            return self._reply(500, {"error": (proc.stderr or proc.stdout or "")[-2000:],
                                     "returncode": proc.returncode})
        self._reply(200, {"ok": True, "output": os.path.join(dest, output)})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
