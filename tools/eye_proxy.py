"""The page proxy of a remote headless screen (tools/eye-place.mjs starts it on the other machine).

A remote Chrome loads http://localhost:<port>/ as if it ran on the Mac. Files (art, music, scripts, styles, the
content the game shows) are served from the copy on this machine; every other request (the page, the API, the event
stream, voices) goes through the SSH tunnel to the Mac's server on <port>, reached here as 127.0.0.1:<port + 20000>.

    python3 eye_proxy.py <port> <folder with art/, web/ and content/>

One thread per connection. A request that goes to the Mac gets "Connection: close", so each one is judged alone.
"""

import mimetypes
import os
import socket
import sys
import threading
import time

# URL prefix -> folder of the copy on this machine. The copy of content/ holds only what the game server shows
# (kit, catalog, zones), so an act file is never found here and the Mac's server answers for it.
LOCAL = {
    "/art/": "art",
    "/music/": "music",
    "/vendor/": "web/vendor",
    "/js/": "web/js",
    "/css/": "web/css",
    "/dev/": "web/dev",
    "/content/": "content",
}
KEPT = ("/art/", "/music/", "/vendor/")  # these never change during a look: the browser may keep them
SHIFT = 20000
CHUNK = 65536


def read_head(conn: socket.socket) -> bytes:
    """The request line and headers, up to and including the blank line. Empty when the client is gone."""
    head = b""
    while b"\r\n\r\n" not in head:
        part = conn.recv(4096)
        if not part:
            return b""
        head += part
    return head


def local_file(root: str, path: str) -> str | None:
    clean = path.split("?", 1)[0].split("#", 1)[0]
    for prefix, folder in LOCAL.items():
        if clean.startswith(prefix):
            base = os.path.realpath(os.path.join(root, folder))
            full = os.path.realpath(os.path.join(base, clean[len(prefix) :]))
            inside = full.startswith(base + os.sep)
            return full if inside and os.path.isfile(full) else None
    return None


def send_file(conn: socket.socket, full: str, path: str) -> None:
    kind = mimetypes.guess_type(full)[0] or "application/octet-stream"
    size = os.path.getsize(full)
    cache = "max-age=3600" if path.startswith(KEPT) else "no-store"
    head = f"HTTP/1.1 200 OK\r\nContent-Type: {kind}\r\nContent-Length: {size}\r\nCache-Control: {cache}\r\n\r\n"
    conn.sendall(head.encode())
    with open(full, "rb") as f:
        while chunk := f.read(CHUNK):
            conn.sendall(chunk)


def with_close(head: bytes) -> bytes:
    """The same request head, asking the Mac's server to close after this one answer."""
    lines = head.split(b"\r\n")
    kept = [line for line in lines if not line.lower().startswith(b"connection:")]
    kept.insert(1, b"Connection: close")
    return b"\r\n".join(kept)


def body_left(head: bytes, rest: bytes) -> int:
    for line in head.split(b"\r\n"):
        if line.lower().startswith(b"content-length:"):
            return max(0, int(line.split(b":", 1)[1]) - len(rest))
    return 0


def connect(port: int) -> socket.socket:
    """The tunnel's end on this machine; a busy moment refuses a connection, so try a few times."""
    for wait in (0.05, 0.2, 0.6):
        try:
            return socket.create_connection(("127.0.0.1", port))
        except OSError:
            time.sleep(wait)
    return socket.create_connection(("127.0.0.1", port))


def relay(conn: socket.socket, port: int, head: bytes) -> None:
    """Send this request to the Mac and stream the answer back until the Mac closes (an event stream stays open)."""
    top, rest = head.split(b"\r\n\r\n", 1)
    with connect(port + SHIFT) as up:
        up.sendall(with_close(top) + b"\r\n\r\n" + rest)
        left = body_left(top, rest)
        while left > 0:
            chunk = conn.recv(min(CHUNK, left))
            if not chunk:
                break
            up.sendall(chunk)
            left -= len(chunk)
        while chunk := up.recv(CHUNK):
            conn.sendall(chunk)


def serve(conn: socket.socket, port: int, root: str) -> None:
    try:
        while head := read_head(conn):
            path = head.split(b" ", 2)[1].decode("utf-8", "replace")
            full = local_file(root, path) if head.startswith(b"GET ") else None
            if full is None:
                relay(conn, port, head)
                return
            send_file(conn, full, path)
    except OSError as error:
        print(f"{port}: {error!r}", file=sys.stderr, flush=True)  # the page or the tunnel went away
    except Exception as error:  # a broken request must not go unseen
        print(f"{port}: {error!r}", file=sys.stderr, flush=True)
    finally:
        conn.close()


def listen(family: int, address: str, port: int, root: str) -> None:
    server = socket.socket(family)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((address, port))
    server.listen(64)
    while True:
        conn, _ = server.accept()
        threading.Thread(target=serve, args=(conn, port, root), daemon=True).start()


def main(port: int, root: str) -> None:
    """Chrome reaches localhost and *.localhost over IPv4 or IPv6: listen on both."""
    threading.Thread(target=listen, args=(socket.AF_INET6, "::1", port, root), daemon=True).start()
    listen(socket.AF_INET, "127.0.0.1", port, root)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
