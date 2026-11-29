"""HTTP servis za iscrtavanje (samo stdlib). POST /render, GET /health.

POST /render: {"template", "fields", "photo_url"?, "photo2_url"?, "photo_fit"?, "photo2_fit"?: "contain"|"cover", "format"?: "png"|"jpeg"}.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import renderer


MAX_BODY = 25 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/render":
            return self._json(404, {"error": "not found"})
        try:
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0:
                return self._json(400, {"error": "neispravan Content-Length"})
            if n > MAX_BODY:
                self.close_connection = True
                return self._json(413, {"error": "telo zahteva je preveliko"})
            body = json.loads(self.rfile.read(n) or b"")
            if not isinstance(body, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            return self._json(400, {"error": "neispravan JSON"})
        tid, fields, photo_url = body.get("template"), body.get("fields", {}), body.get("photo_url")
        photo2_url = body.get("photo2_url")
        fmt = body.get("format", "png")
        errs = renderer.validate(tid, fields)
        if not isinstance(fmt, str) or fmt not in renderer.FORMATS:
            errs.append("'format' mora biti 'png' ili 'jpeg'")
        for nm, v in (("photo_url", photo_url), ("photo2_url", photo2_url)):
            if v is not None and not isinstance(v, str):
                errs.append(f"'{nm}' mora biti string")
        if errs:
            return self._json(422, {"errors": errs})
        try:
            r = renderer.render(tid, fields, photo_url, photo2_url, fmt=fmt,
                                photo_fit=body.get("photo_fit"), photo2_fit=body.get("photo2_fit"))
        except Exception as e:  # noqa: BLE001
            return self._json(500, {"error": f"render nije uspeo: {e}"})
        self.send_response(200)
        self.send_header("Content-Type", r.mime)
        self.send_header("Content-Length", str(len(r.png)))
        self.send_header("X-Overflow", ",".join(r.overflow))
        self.send_header("X-Photo-Ok", "true" if r.photo_ok else "false")
        self.send_header("X-Missing", ",".join(r.missing))
        self.end_headers()
        self.wfile.write(r.png)

    def log_message(self, fmt, *args):
        pass


def start_server(host="0.0.0.0", port=8088):
    import threading
    srv = ThreadingHTTPServer((host, port), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8088"))), Handler)
    srv.serve_forever()
