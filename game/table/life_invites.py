"""The other one has a say (docs/decisions.md section 2a): a picked chat is an invite its partner answers.

    questions_of(game, picks) -> {"<partner>.reply": question}   one clef-flash choice per invited partner
    resolve(game, picks, replies, rng) -> [Pick]   each chat pick carries its reply; the partner's own pick is
                                                   dropped on join, replaced by a walk off on away, kept on brush
    said_of(content, pick, outcome, rng) -> Said   what is said when the chat does not play as written

Replies: JOIN (the exchange plays), BRUSH (the partner says one of its `brushoffs` and goes on with its own pick;
the starter answers with one of its `snubbed` and an emote), AWAY (the partner walks off; the starter says its
invite to nobody, then a `snubbed` line). GONE is not a reply: the partner left before the chat played, so the
starter only says a `snubbed` line. No answer, or a broken one: JOIN. A figure with no fitting line plays only an
emote (never an empty bubble).
"""

from dataclasses import dataclass, replace

from game.decide.choose import choose
from game.table.life_options import Activity, Pick

JOIN, BRUSH, AWAY, GONE = "join", "brush", "away", "gone"
SNUB_EMOTES = ("angry", "think")  # the starter, turned down
BRUSH_EMOTE = "wave"  # a partner with no brush-off line waves it away


@dataclass(frozen=True)
class Said:
    lines: tuple[str, ...]
    by: tuple[str, ...]  # who says each line
    emote: str  # the starter's, with its last line (or alone when there is no line)
    partner_emote: str | None = None  # a brushing partner with no line of its own


def key(partner: str) -> str:
    return f"{partner}.reply"


def questions_of(game, picks: list[Pick]) -> dict:
    out = {}
    for pick in picks:
        if pick.activity.kind != "chat":
            continue
        starter, partner = game.figures[pick.who], game.figures[pick.activity.partner]
        out[key(partner.id)] = {
            "type": "choice",
            "instructions": (
                f"{starter.name} turns to {partner.name} and says: '{pick.activity.lines[0]}'. "
                f"What does {partner.name} do? Stay in character."
            ),
            "criteria": {
                JOIN: f"join in and chat with {starter.name}",
                BRUSH: f"brush {starter.name} off: no time for this now",
                AWAY: "walk away and do something else",
            },
        }
    return out


def reply_of(answer, rng) -> str:
    chosen = choose(answer, rng)
    return chosen if chosen in (JOIN, BRUSH, AWAY) else JOIN


def resolve(game, picks: list[Pick], replies, rng) -> list[Pick]:
    out = list(picks)
    for pick in [p for p in picks if p.activity.kind == "chat"]:
        reply = reply_of((replies or {}).get(key(pick.activity.partner)), rng)
        partner = pick.activity.partner
        if reply in (JOIN, AWAY):
            out = [p for p in out if p.who != partner or p.activity.kind == "chat"]
        if reply == AWAY:
            words = f"walk away from {game.figures[pick.who].name}"
            out.append(Pick(partner, Activity("away", words, partner=pick.who)))
        out[out.index(pick)] = replace(pick, reply=reply)
    return out


def said_of(content, pick: Pick, outcome: str, rng) -> Said:
    me, other = pick.who, pick.activity.partner
    snub = _line(content, me, "snubbed", rng)
    said: list[tuple[str, str]] = []
    partner_emote = None
    if outcome in (BRUSH, AWAY):
        said.append((me, pick.activity.lines[0]))
    if outcome == BRUSH:
        brushed = _line(content, other, "brushoffs", rng)
        if brushed:
            said.append((other, brushed))
        else:
            partner_emote = BRUSH_EMOTE
    if snub:
        said.append((me, snub))
    lines = tuple(line for _, line in said)
    by = tuple(who for who, _ in said)
    return Said(lines, by, rng.choice(SNUB_EMOTES), partner_emote)


def _line(content, who: str, what: str, rng) -> str | None:
    person = content.act.people.get(who)
    lines = getattr(person, what, ()) if person is not None else ()
    return rng.choice(lines) if lines else None
