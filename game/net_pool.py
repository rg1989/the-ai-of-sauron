"""Stdlib HTTP/HTTPS keep-alive connection pool for outbound API calls (DM brain, Clef decider, ElevenLabs).

Reusing TLS connections avoids a 100–300 ms TCP+TLS handshake on every turn/clip. Raises `urllib.error.HTTPError`
on HTTP 4xx/5xx responses so callers' existing error classification (`is_transient`, `_why`, `_billed`) is unchanged.
Automatically retries once on a fresh socket if a pooled keep-alive connection was closed by the remote server.
"""

import http.client
import io
import ssl
import threading
import time
import urllib.error
import urllib.parse

MAX_IDLE_PER_HOST = 8
IDLE_TTL = 45.0  # seconds before an idle pooled socket is discarded

_lock = threading.Lock()
_idle: dict[tuple[str, str, int], list[tuple[http.client.HTTPConnection, float]]] = {}
_ssl_ctx = ssl.create_default_context()

_STALE_ERRORS = (
    http.client.RemoteDisconnected,
    http.client.BadStatusLine,
    http.client.CannotSendRequest,
    ConnectionResetError,
    BrokenPipeError,
)


def post_bytes(url: str, body: bytes, headers: dict[str, str], timeout: float) -> bytes:
    return _request("POST", url, body, headers, timeout)


def get_bytes(url: str, headers: dict[str, str], timeout: float) -> bytes:
    return _request("GET", url, None, headers, timeout)


def clear() -> None:
    """Close and drop all pooled connections (for tests and clean shutdown)."""
    with _lock:
        all_conns = [c for bucket in _idle.values() for c, _ in bucket]
        _idle.clear()
    for conn in all_conns:
        _close_quiet(conn)


def _request(method: str, url: str, body: bytes | None, headers: dict[str, str], timeout: float) -> bytes:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise http.client.InvalidURL(f"unsupported URL: {url!r}")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    key = (parts.scheme, parts.hostname, port)
    target = parts.path or "/"
    if parts.query:
        target = f"{target}?{parts.query}"
    req_headers = {"Connection": "keep-alive", **headers}

    conn, reused = _checkout(key, timeout)
    for attempt in (1, 2):
        try:
            conn.timeout = timeout
            if conn.sock is not None:
                conn.sock.settimeout(timeout)
            conn.request(method, target, body=body, headers=req_headers)
            resp = conn.getresponse()
            raw = resp.read()
            status, reason, resp_headers = resp.status, resp.reason, resp.headers
            if resp.will_close:
                _close_quiet(conn)
            else:
                _checkin(key, conn)
            if status >= 400:
                raise urllib.error.HTTPError(url, status, reason, resp_headers, io.BytesIO(raw))
            return raw
        except _STALE_ERRORS:
            _close_quiet(conn)
            if attempt == 1 and reused:
                conn, reused = _open(key, timeout), False
                continue
            raise
        except BaseException:
            _close_quiet(conn)
            raise
    raise AssertionError("unreachable")


def _checkout(key: tuple[str, str, int], timeout: float) -> tuple[http.client.HTTPConnection, bool]:
    now = time.monotonic()
    with _lock:
        bucket = _idle.get(key)
        while bucket:
            conn, stored = bucket.pop()
            if now - stored <= IDLE_TTL and conn.sock is not None:
                return conn, True
            _close_quiet(conn)
    return _open(key, timeout), False


def _checkin(key: tuple[str, str, int], conn: http.client.HTTPConnection) -> None:
    now = time.monotonic()
    with _lock:
        bucket = _idle.setdefault(key, [])
        if len(bucket) >= MAX_IDLE_PER_HOST:
            old, _ = bucket.pop(0)
            _close_quiet(old)
        bucket.append((conn, now))


def _open(key: tuple[str, str, int], timeout: float) -> http.client.HTTPConnection:
    scheme, host, port = key
    if scheme == "https":
        return http.client.HTTPSConnection(host, port, timeout=timeout, context=_ssl_ctx)
    return http.client.HTTPConnection(host, port, timeout=timeout)


def _close_quiet(conn: http.client.HTTPConnection) -> None:
    try:
        conn.close()
    except OSError:
        pass
