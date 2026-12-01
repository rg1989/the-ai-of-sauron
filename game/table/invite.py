"""Where friends join a multiplayer lobby (docs/SPEC.md section 5b), ported from the old dm/server/lobby.py invite().

    Address(host, port, public_url, hub)   where the server listens (game/server/http.py serve tells the table)
    invite(address, find_ip=wifi_ip) -> {"url", "lan", "here"}

- `url`: the hub address (DM_PUBLIC_URL), else None.
- `lan`: the same-Wi-Fi address, only when the server listens beyond this Mac (DM_HOST; `make play-lan` sets
  0.0.0.0). The server never opens itself to the network on its own. Chrome blocks the microphone on this plain
  http link: a friend there types.
- `here`: the second window on this Mac (guest.localhost is a second player, game/table/identity.py). None on the
  hub, and None when the server listens on one other address only (guest.localhost goes to 127.0.0.1).
"""

import socket
from dataclasses import dataclass

THIS_MAC = ("127.0.0.1", "localhost", "::1", "")
EVERY_INTERFACE = ("0.0.0.0", "::")


@dataclass(frozen=True)
class Address:
    host: str = "127.0.0.1"
    port: int = 8800
    public_url: str = ""
    hub: bool = False  # behind the games hub (a gate key is set): its players come through the gate


def wifi_ip() -> str:
    """This Mac's address on its network. The UDP socket sends nothing: connect only picks the interface."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.connect(("10.255.255.255", 1))
        return probe.getsockname()[0]


def invite(address: Address, find_ip=wifi_ip) -> dict:
    return {
        "url": address.public_url or None,
        "lan": _lan(address, find_ip),
        "here": _here(address),
    }


def _here(address: Address) -> str | None:
    """guest.localhost goes to loopback: offered only when the server listens there (not on the hub)."""
    if address.hub or address.host not in THIS_MAC + EVERY_INTERFACE:
        return None
    return f"http://guest.localhost:{address.port}"


def _lan(address: Address, find_ip) -> str | None:
    if address.host in THIS_MAC:
        return None
    ip = address.host
    if ip in EVERY_INTERFACE:
        try:
            ip = find_ip()
        except OSError:
            return None
    return f"http://{ip}:{address.port}"
