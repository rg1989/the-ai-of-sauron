"""Static files: which URL path maps to which file, with its type and cache, and the guard around each folder.

"/" is web/index.html; "/art/..." art/; "/music/..." music/ ("/music/library.json" is the list of its tracks,
game/server/music_library.py); "/content/..." only the kit, the catalogues and the zones (an act and world.json
hold the DM's secrets); everything else under web/. A path is resolved with realpath
and must stay inside its folder, so "..", encoded dots and symlinks out are all refused.

The writing helpers for every reply live here too: begin() writes the status and headers, write() the bytes. A
failure of the connection itself (the screen went away, or the socket timed out) is raised as Gone, so the router
can tell it apart from an OSError of the game (a save, a network call), which is a 500.
"""

import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler

from game.config import Config
from game.server.music_library import LIBRARY_URL, library

NO_STORE = "no-store"
DAY = "public, max-age=86400"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".glb": "model/gltf-binary",
    ".gltf": "model/gltf+json",
    ".bin": "application/octet-stream",
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
}
CONTENT_OPEN = ("kit", "catalog")

Hit = tuple[str, str, str]  # (real path, content type, cache control)
CHUNK = 64 * 1024


class Gone(Exception):
    """The connection to the screen failed: nothing more can be written to it."""


def resolve(config: Config, url_path: str) -> Hit | None:
    """The file a GET of this path serves, or None (not found, not allowed, or an unknown type)."""
    path = urllib.parse.unquote(url_path)
    if "\x00" in path:
        return None
    if path in ("/", "/index.html"):
        return _inside(config.web, "index.html", NO_STORE)
    if path == LIBRARY_URL:
        return (os.path.realpath(config.music), TYPES[".json"], NO_STORE) if os.path.isdir(config.music) else None
    for prefix, folder in (("/art/", config.art), ("/music/", config.music)):
        if path.startswith(prefix):
            return _inside(folder, path[len(prefix) :], DAY)
    if path.startswith("/content/"):
        return _content(config.content, path[len("/content/") :])
    return _inside(config.web, path.lstrip("/"), NO_STORE)


def send(handler: BaseHTTPRequestHandler, hit: Hit) -> None:
    """Write the file as the reply, streamed from disk (only the headers for HEAD). The file is opened first, so
    an unreadable one fails before anything is written."""
    real, ctype, cache = hit
    if os.path.isdir(real):  # the music library: made from the folder on each ask
        body = json.dumps(library(real)).encode()
        begin(handler, 200, {"Content-Type": ctype, "Content-Length": str(len(body)), "Cache-Control": cache})
        if handler.command != "HEAD":
            write(handler, body)
        return
    with open(real, "rb") as f:
        size = os.fstat(f.fileno()).st_size
        begin(handler, 200, {"Content-Type": ctype, "Content-Length": str(size), "Cache-Control": cache})
        if handler.command == "HEAD":
            return
        while chunk := f.read(CHUNK):
            write(handler, chunk)


def begin(handler: BaseHTTPRequestHandler, status: int, headers: dict[str, str]) -> None:
    """Write the status line and headers. A request whose body was not read ("unread") gets Connection: close:
    its body must never be read as the next request."""
    handler.began = True
    handler.send_response(status)
    for name, value in headers.items():
        handler.send_header(name, value)
    if getattr(handler, "unread", False):
        handler.send_header("Connection", "close")  # also sets handler.close_connection
    try:
        handler.end_headers()
    except OSError:
        raise Gone from None


def write(handler: BaseHTTPRequestHandler, raw: bytes) -> None:
    try:
        handler.wfile.write(raw)
        handler.wfile.flush()
    except OSError:
        raise Gone from None


def _content(root: str, rel: str) -> Hit | None:
    """Only content/kit/, content/catalog/ and content/worlds/<world>/zones/."""
    parts = rel.split("/")
    if parts[0] in CONTENT_OPEN:
        folder = os.path.join(root, parts[0])
        if not _within(root, folder):
            return None
        return _inside(folder, "/".join(parts[1:]), NO_STORE)
    if len(parts) >= 4 and parts[0] == "worlds" and parts[2] == "zones":
        folder = os.path.join(root, "worlds", parts[1], "zones")
        if not _within(os.path.join(root, "worlds"), folder):
            return None
        return _inside(folder, "/".join(parts[3:]), NO_STORE)
    return None


def _inside(folder: str, rel: str, cache: str) -> Hit | None:
    ctype = TYPES.get(os.path.splitext(rel)[1].lower())
    if ctype is None:
        return None
    real = os.path.realpath(os.path.join(folder, rel))
    if not _within(folder, real) or not os.path.isfile(real):
        return None
    return real, ctype, cache


def _within(folder: str, path: str) -> bool:
    """`path` (resolved) lies strictly under `folder` (resolved)."""
    base = os.path.realpath(folder)
    return os.path.realpath(path).startswith(base + os.sep)
