"""The money rules of the paid commands, in code (LESSONS O33, R12, R49).

- No paid command runs without `--yes "<the owner's words>"` and `--cap <credits or $dollars>`: a switch is not
  consent, the words are written into the spend file and the state beside each try.
- A purse stops before a call that would pass the cap (all calls of one command together).
- One try a step: a second try of a failed step needs `--again` and words other than those of the failed try.

    consent(yes, cap) -> None                   Refused when either is missing
    Cap.parse(text) -> Cap                      "95" (credits) or "$2.00"
    Purse(cap, unit).take(amount, what)         Refused (nothing sent) when `amount` would pass the cap
    second_try(record, yes, again, what)        Refused unless the failed try may be tried again
"""

from dataclasses import dataclass

from tools.figures.prices import CREDIT_USD


class Refused(Exception):
    """A plain sentence: nothing was sent."""


def consent(yes: str | None, cap: str | None) -> None:
    if not (yes or "").strip():
        raise Refused('A paid command needs --yes "<the owner\'s words for this run>". Nothing was sent.')
    if not (cap or "").strip():
        raise Refused("A paid command needs --cap <credits> or --cap '$<dollars>' for this run. Nothing was sent.")


@dataclass(frozen=True)
class Cap:
    amount: float
    dollars: bool
    text: str

    @classmethod
    def parse(cls, text: str) -> "Cap":
        clean = text.strip()
        dollars = clean.startswith("$")
        number = clean.lstrip("$").removesuffix("credits").strip()
        try:
            amount = float(number)
        except ValueError:
            raise Refused(f"--cap {text!r} is neither credits (95) nor dollars ($2.00). Nothing was sent.") from None
        return cls(amount, dollars, f"${amount:.2f}" if dollars else f"{amount:g} credits")

    def credits(self) -> float:
        return round(self.amount / CREDIT_USD, 6) if self.dollars else self.amount


class Purse:
    """What this command may still spend, in `unit` ("credits" or "dollars")."""

    def __init__(self, limit: float, unit: str):
        self.limit = limit
        self.unit = unit
        self.spent = 0.0

    def take(self, amount: float, what: str) -> None:
        if self.spent + amount > self.limit + 1e-9:
            raise Refused(
                f"{what} would pass the cap: {self._show(self.spent)} spent in this run and {self._show(amount)} "
                f"more is over {self._show(self.limit)}. It was not sent."
            )
        self.spent += amount

    def correct(self, expected: float, real: float) -> None:
        """A call that cost more than expected counts what it cost."""
        if real > expected:
            self.spent += real - expected

    def _show(self, amount: float) -> str:
        return f"${amount:.2f}" if self.unit == "dollars" else f"{amount:g} credits"


def second_try(record: dict, yes: str, again: bool, what: str) -> None:
    if not again:
        raise Refused(
            f"{what} failed before ({record.get('failed')}). A second try needs --again with the owner's new words "
            "for it. Nothing was sent."
        )
    if record.get("yes") and record["yes"].strip() == yes.strip():
        raise Refused(
            f"{what}: --again needs the owner's new words; these are the words of the failed try. Nothing was sent."
        )
