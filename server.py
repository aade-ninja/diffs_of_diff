#!/usr/bin/env python3
"""
diff² — diff of diff web server
Run:  python server.py
Open: http://localhost:8765  (or next available port)
"""

import json
import difflib
import http.server
import socketserver
import webbrowser
from pathlib import Path

PREFERRED_PORT = 8765
MAX_PORT       = 8785   # try up to 20 ports
HERE = Path(__file__).parent


def compute_unified_diff(text_a: str, text_b: str, label_a: str, label_b: str) -> list[str]:
    lines_a = text_a.splitlines(keepends=True)
    lines_b = text_b.splitlines(keepends=True)
    return list(difflib.unified_diff(lines_a, lines_b, fromfile=label_a, tofile=label_b))


def meta_diff(diff_a: list[str], diff_b: list[str], label_a: str, label_b: str) -> list[str]:
    def norm(lines):
        return [l if l.endswith("\n") else l + "\n" for l in lines]
    return list(difflib.unified_diff(
        norm(diff_a), norm(diff_b),
        fromfile=label_a, tofile=label_b,
        lineterm="\n",
    ))


def patch_stats(lines: list[str]) -> dict:
    return {
        "total":   len(lines),
        "added":   sum(1 for l in lines if l.startswith("+") and not l.startswith("+++")),
        "removed": sum(1 for l in lines if l.startswith("-") and not l.startswith("---")),
        "hunks":   sum(1 for l in lines if l.startswith("@@")),
    }


class DiffHandler(http.server.BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        print(f"  {self.address_string()} {fmt % args}")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._serve_file(HERE / "index.html", "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/api/diff":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                data   = json.loads(body)
                result = self._handle_diff(data)
                self._json_response(200, result)
            except Exception as e:
                import traceback; traceback.print_exc()
                self._json_response(400, {"error": str(e)})
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def _handle_diff(self, data: dict) -> dict:
        patches_in = data.get("patches", [])
        if len(patches_in) < 1:
            raise ValueError("At least one comparison is required.")

        # Compute a unified diff for every patch
        diffs = []
        for i, p in enumerate(patches_in):
            label = p.get("label", f"Comparison {i + 1}")
            d = compute_unified_diff(
                p.get("before", ""),
                p.get("after",  ""),
                p.get("label_before", "File 1"),
                p.get("label_after",  "File 2"),
            )
            diffs.append({"label": label, "lines": d, "stats": patch_stats(d)})

        # Compute meta-diffs between every adjacent pair (only if ≥ 2)
        metas = []
        for i in range(len(diffs) - 1):
            a, b = diffs[i], diffs[i + 1]
            m = meta_diff(a["lines"], b["lines"], a["label"], b["label"])
            metas.append({
                "from":  a["label"],
                "to":    b["label"],
                "lines": m,
                "stats": patch_stats(m),
            })

        return {"diffs": diffs, "metas": metas}

    def _serve_file(self, path: Path, content_type: str):
        if not path.exists():
            self.send_error(404, f"Not found: {path.name}")
            return
        raw = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self._cors_headers()
        self.end_headers()
        self.wfile.write(raw)

    def _json_response(self, code: int, payload: dict):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")


def find_free_port(start: int, end: int) -> int:
    import socket
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("", port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free port found between {start} and {end}.")


def main():
    port = find_free_port(PREFERRED_PORT, MAX_PORT)
    if port != PREFERRED_PORT:
        print(f"\n  Port {PREFERRED_PORT} in use — using {port} instead.")

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", port), DiffHandler) as httpd:
        url = f"http://localhost:{port}"
        print(f"\n  diff² server running → {url}")
        print(f"  Press Ctrl-C to stop.\n")
        webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  Server stopped.")


if __name__ == "__main__":
    main()
