"""A refusal: why a player's request is not done, as the player reads it, and the HTTP status it answers with."""

BAD_INPUT = 400
NOT_YOURS = 403
NOT_NOW = 409

NOT_HOST = "Only the host can do that."


class Refused(Exception):
    """400: bad input. 403: not your seat. 409: not now (the floor is closed, not your turn).

    The route turns it into {"error": reason} with this status; the page shows the reason and keeps the draft."""

    def __init__(self, status: int, reason: str):
        super().__init__(reason)
        self.status = status
        self.reason = reason
