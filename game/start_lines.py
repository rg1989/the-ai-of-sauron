"""What `make` prints while the game starts (game/__main__.py): one short line a step, marked done (✓) or needing
the host's eye (!), and at the end where to play. The libraries' own chatter (web requests, the model hub) is kept
out of the terminal.

    step(text, out, ok=True)                    "  ✓ text" or "  ! text"
    where_to_play(host, port, out)              the addresses for this Mac (and for friends when open to the Wi-Fi)
    quiet_libraries()                           the libraries log warnings only (the model hub: errors only)
"""

import logging
import os
import sys

CHATTY = ("httpx", "httpx2", "httpcore", "urllib3", "filelock")
HUSHED = ("huggingface_hub",)  # its "unauthenticated requests" warning on every start: errors only


def step(text: str, out=sys.stdout, ok: bool = True) -> None:
    print(f"  {'✓' if ok else '!'} {text}", file=out, flush=True)


def where_to_play(host: str, port: int, out=sys.stdout) -> None:
    lines = [
        "",
        f"  ▶ Play:    http://localhost:{port}",
        f"    Seat 2:  http://guest.localhost:{port}",
        f"    Watch:   http://watch.localhost:{port}",
    ]
    if host not in ("127.0.0.1", "localhost"):
        lines.append("    Friends on this Wi-Fi: the lobby's Invite friends shows the address")
    lines += ["  Stop with Ctrl+C (or make stop in another terminal).", ""]
    print("\n".join(lines), file=out, flush=True)


def quiet_libraries() -> None:
    for name in CHATTY:
        logging.getLogger(name).setLevel(logging.WARNING)
    for name in HUSHED:
        logging.getLogger(name).setLevel(logging.ERROR)
    os.environ.setdefault("HF_HUB_VERBOSITY", "error")  # the hub sets its own level again when it loads
