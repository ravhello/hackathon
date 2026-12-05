"""Serve the local browser capture page and save its four PNG frames."""

from __future__ import annotations

import argparse
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HEADER = "data:image/png;base64,"
MAX_PAYLOAD = 8 * 1024 * 1024


def serve(output: Path, port: int) -> None:
    origin = f"http://127.0.0.1:{port}"

    class CaptureHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT), **kwargs)

        def do_POST(self):
            if self.path != "/__capture":
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            if (self.headers.get("Origin") != origin
                    or self.headers.get_content_type() != "application/json"):
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length < MAX_PAYLOAD:
                    raise ValueError("Invalid capture size")
                payload = self.rfile.read(length)
                frames = json.loads(payload)
                if (not isinstance(frames, list) or len(frames) != 4
                        or not all(isinstance(frame, str) and frame.startswith(HEADER) for frame in frames)):
                    raise ValueError("Expected four PNG frames")
            except ValueError as exc:
                self.send_error(HTTPStatus.BAD_REQUEST, str(exc))
                return

            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(payload)
            self.send_response(HTTPStatus.CREATED)
            self.send_header("Content-Length", "0")
            self.end_headers()

    with ThreadingHTTPServer(("127.0.0.1", port), CaptureHandler) as server:
        print(f"Capture page: {origin}/tools/capture_showcase.html", flush=True)
        print(f"Output: {output}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Local output path for the captured frames JSON")
    parser.add_argument("--port", type=int, default=8752)
    options = parser.parse_args()
    serve(options.output.resolve(), options.port)