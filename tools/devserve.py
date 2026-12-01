"""A static file server for the board's dev pages, with the game server's folders: / is web/, /art/ is art/,
/content/ is content/, /music/ is music/. Usage: uv run python tools/devserve.py [port] (default 8810)."""

import http.server
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = {"/art/": "art", "/content/": "content", "/music/": "music"}


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        for prefix, folder in FOLDERS.items():
            if clean.startswith(prefix):
                return os.path.join(ROOT, folder, clean[len(prefix) :])
        return os.path.join(ROOT, "web", clean.lstrip("/"))

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8810
    http.server.ThreadingHTTPServer.request_queue_size = 128  # a page asks for many files at once
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
