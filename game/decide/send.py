"""The one HTTP POST of the decider: JSON in, JSON out, pooled keep-alive stdlib HTTP. Any failure raises; the
decider catches it."""

import json

from game import net_pool


def post(url: str, token: str, body: dict, timeout: float) -> dict:
    data = json.dumps(body).encode("utf-8")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    raw = net_pool.post_bytes(url, data, headers, timeout)
    return json.loads(raw.decode("utf-8"))
