"""Small local demo adapter: raw image bytes in, shared JSON report out."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import tempfile
from pathlib import Path
from onion_pipeline import analyze_image, save_result

MAX_UPLOAD_BYTES = 20 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, payload):
        data = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, {"status": "ready", "service": "OnionAI", "mode": "offline/local"})
        else:
            self.reply(404, {"status": "error", "message": "Use POST /analyze with raw image bytes."})

    def do_POST(self):
        if self.path != "/analyze":
            return self.reply(404, {"status": "error", "message": "Unknown endpoint."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_UPLOAD_BYTES:
            return self.reply(400, {"status": "error", "message": "Provide Content-Length between 1 byte and 20 MiB."})
        self.connection.settimeout(30)
        try:
            payload = self.rfile.read(length)
            if len(payload) != length:
                return self.reply(400, {"status": "error", "message": "Incomplete upload."})
            with tempfile.TemporaryDirectory(prefix="onionai_upload_") as temp:
                path = Path(temp)/"upload.jpg"
                path.write_bytes(payload)
                result = analyze_image(path, reference_confirmed=self.headers.get("X-OnionAI-Reference-Confirmed", "").lower() == "true")
                result["image"] = result["image_name"] = "uploaded-image"
                save_result(result)
            self.reply(422 if result["status"] == "error" else 200, result)
        except Exception as exc:
            self.reply(500, {"status": "error", "message": f"Request failed: {type(exc).__name__}: {exc}"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Local OnionAI demo API (trusted local network)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    print(f"OnionAI API: http://{args.host}:{args.port}", flush=True)
    HTTPServer((args.host, args.port), Handler).serve_forever()
