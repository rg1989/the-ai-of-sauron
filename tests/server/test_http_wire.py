"""The connection itself, on raw sockets: a reply that does not read its body closes the connection (nothing in
that body is ever read as a request), keep-alive still works, an idle or slow connection is dropped, HEAD."""

import socket
import time

SMUGGLED = b"POST /api/new HTTP/1.1\r\nHost: localhost\r\nContent-Length: 2\r\n\r\n{}"


def raw(port: int, data: bytes, wait: float = 2.0) -> bytes:
    """Everything the server writes back until it closes the connection (or `wait` passes)."""
    with socket.create_connection(("127.0.0.1", port)) as s:
        s.settimeout(wait)
        s.sendall(data)
        out = b""
        try:
            while chunk := s.recv(65536):
                out += chunk
        except TimeoutError:
            pass
        return out


def carrying(head: str, body: bytes) -> bytes:
    return f"{head}Content-Length: {len(body)}\r\n\r\n".encode() + body


def port_of(live) -> int:
    return live.server.server_address[1]


def test_an_outsider_cannot_smuggle_a_request_in_a_refused_body(gated):
    head = "POST /api/say HTTP/1.1\r\nHost: dnd-origin.example\r\nCf-Ray: 1-TLV\r\nX-Client: evil\r\n"
    out = raw(port_of(gated), carrying(head, SMUGGLED))
    assert out.count(b"HTTP/1.1 ") == 1 and out.startswith(b"HTTP/1.1 403")
    assert b"Connection: close" in out
    assert not [call for call in gated.table.calls if call[0] == "command"]


def test_an_outsider_get_with_a_body_closes_too(gated):
    head = "GET /api/me HTTP/1.1\r\nHost: dnd-origin.example\r\nCf-Ray: 1-TLV\r\n"
    out = raw(port_of(gated), carrying(head, SMUGGLED))
    assert out.count(b"HTTP/1.1 ") == 1
    assert gated.table.calls == []


def test_nobody_cannot_smuggle_either(running):
    head = "POST /api/say HTTP/1.1\r\nHost: guest.localhost\r\n"
    out = raw(port_of(running), carrying(head, SMUGGLED))
    assert out.count(b"HTTP/1.1 ") == 1 and out.startswith(b"HTTP/1.1 403")
    assert running.table.calls == []


def test_a_bad_length_is_400_and_closes(running):
    req = b'POST /api/name HTTP/1.1\r\nHost: localhost\r\nContent-Length: abc\r\n\r\n{"name":"x"}GET / HTTP/1.1\r\n\r\n'
    out = raw(port_of(running), req)
    assert out.count(b"HTTP/1.1 ") == 1 and out.startswith(b"HTTP/1.1 400")
    assert running.table.calls == []


def test_a_chunked_body_is_refused_and_closes(running):
    req = b"POST /api/name HTTP/1.1\r\nHost: localhost\r\nTransfer-Encoding: chunked\r\n\r\n2\r\n{}\r\n0\r\n\r\n"
    out = raw(port_of(running), req)
    assert out.count(b"HTTP/1.1 ") == 1 and out.startswith(b"HTTP/1.1 400")
    assert running.table.calls == []


def test_keep_alive_carries_two_requests_that_read_their_bodies(running):
    one = carrying("POST /api/name HTTP/1.1\r\nHost: localhost\r\n", b'{"name":"R"}')
    two = b"GET /api/state HTTP/1.1\r\nHost: localhost\r\n\r\n"
    out = raw(port_of(running), one + two, wait=0.5)
    assert out.count(b"HTTP/1.1 200") == 2
    assert b"Connection: close" not in out


def test_a_refusal_after_the_body_was_read_keeps_the_connection(running):
    one = carrying("POST /api/say HTTP/1.1\r\nHost: localhost\r\n", b'{"text":"now"}')
    two = b"GET /api/state HTTP/1.1\r\nHost: localhost\r\n\r\n"
    out = raw(port_of(running), one + two, wait=0.5)
    assert out.startswith(b"HTTP/1.1 409") and out.count(b"HTTP/1.1 200") == 1


def test_a_body_that_never_comes_is_dropped(server_with):
    impatient = server_with(timeout=0.3)
    req = b"POST /api/name HTTP/1.1\r\nHost: localhost\r\nContent-Length: 1000\r\n\r\n0123456789"
    began = time.monotonic()
    out = raw(port_of(impatient), req, wait=3.0)
    assert time.monotonic() - began < 2.5  # the server closed it, the client did not time out
    assert b"HTTP/1.1 200" not in out
    assert impatient.table.calls == []


def test_an_idle_keep_alive_connection_is_dropped(server_with):
    impatient = server_with(timeout=0.3)
    began = time.monotonic()
    raw(port_of(impatient), b"GET /api/state HTTP/1.1\r\nHost: localhost\r\n\r\n", wait=3.0)
    assert time.monotonic() - began < 2.5


def test_head_of_a_page_has_its_headers_and_no_body(running):
    out = raw(port_of(running), b"HEAD / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
    head, _, body = out.partition(b"\r\n\r\n")
    assert head.startswith(b"HTTP/1.1 200") and b"Content-Length: 15" in head
    assert body == b""


def test_head_of_the_api_is_not_allowed(running):
    out = raw(port_of(running), b"HEAD /api/state HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
    assert out.startswith(b"HTTP/1.1 405")
