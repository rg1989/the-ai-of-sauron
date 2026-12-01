"""Who sent a request: a hub user, this Mac (the host), or a screen's own client id.

Ported from the old dm/server/lobby.py identify() and outsider(), byte-compatible with the hub's gate: it sets
X-Gate-Key, X-Gate-User-Id and a URL-encoded X-Gate-User-Name, and strips cookies and Host. One change: a Host that
ends with ".localhost" (guest.localhost:8800) is a second player on this Mac, not the host.
"""

import hmac
import urllib.parse
from collections.abc import Mapping
from typing import NamedTuple

NO_ID = "Open this page again: it has no player id."
HOST = "host"
THIS_MACHINE = ("localhost", "127.0.0.1")


class Player(NamedTuple):
    id: str  # "" is nobody
    name: str  # the hub's name for them, else ""


NOBODY = Player("", "")


def identify(headers: Mapping[str, str], client_id: str, gate_key: str) -> Player:
    """The player of a request. Behind the gate (its key matches gate_key): the hub user. On this Mac: "host".
    Else the screen's own client id, cut to 64 ("" when it sent none: nobody). A screen never gets a reserved id by
    sending it: only this Mac is "host" and only the gate makes "gate:" ids, so a sent one is nobody (refused).

    ponytail: a Wi-Fi screen that forges Host: localhost acts as host; this trusts friends at home, and on the hub
    the gate key decides."""
    if gate_key and _gate_key_matches(headers, gate_key):
        return _hub_user(headers)
    if _this_machine(headers):
        return Player(HOST, "")
    return _screen(client_id)


def outsider(player_id: str, gate_key: str) -> bool:
    """On the hub (a gate key is set) only the gate's players and this machine get in: the tunnel's address is
    public, so anyone else who finds it is turned away."""
    return bool(gate_key) and player_id != HOST and not player_id.startswith("gate:")


def _screen(client_id: str) -> Player:
    sent = str(client_id or "")[:64]
    if sent == HOST or sent.startswith("gate:"):
        return NOBODY
    return Player(sent, "")


def _gate_key_matches(headers: Mapping[str, str], gate_key: str) -> bool:
    sent = str(headers.get("X-Gate-Key") or "")
    return hmac.compare_digest(sent.encode(), gate_key.encode())


def _hub_user(headers: Mapping[str, str]) -> Player:
    uid = str(headers.get("X-Gate-User-Id") or "")[:64]
    if not uid:
        return NOBODY
    name = urllib.parse.unquote(str(headers.get("X-Gate-User-Name") or ""))  # the gate URL-encodes it
    return Player(f"gate:{uid}", name[:24])


def _this_machine(headers: Mapping[str, str]) -> bool:
    """A request typed on this Mac. Through Cloudflare (Cf-Ray) it never is, whatever Host says."""
    if headers.get("Cf-Ray"):
        return False
    host = str(headers.get("Host") or "").lower()
    if host.startswith("[::1]"):
        return True
    return host.split(":")[0] in THIS_MACHINE  # guest.localhost is not in it: a second player here
