"""What the DM is told (SPEC section 6): system_prompt (fixed for a whole game, so a provider cache can hit) and
turn_prompt (the BOARD, the creatures' ways, open quests, the last lines, what just happened)."""

import json
import re

from game.content.mature import is_mature
from game.content.model import Content, Person
from game.dm import prompt_doors, prompt_log, prompt_mature, prompt_patience, prompt_people, prompt_quests
from game.dm.acts import contract_text
from game.dm.board_text import board_text
from game.rules import defeat, doors, quests, sight, style
from game.state.model import Game

LOG_LINES = prompt_log.LOG_LINES
PROMPT_LIMIT = 13500  # the system prompt stays under this; the cast and the overview shrink to fit
# Shortening levels, tried in order until the prompt fits: (overview, role, trait, plain persona) in characters.
LEVELS = (
    (900, 120, 260, 260),
    (700, 90, 200, 200),
    (560, 60, 160, 160),
    (420, 40, 130, 130),
    (420, 30, 110, 110),
    (320, 30, 100, 100),
    (320, 24, 90, 90),
    (320, 24, 80, 80),  # the overview keeps its premise a level longer (the equip and stow acts, 2026-11-16)
    (320, 22, 70, 70),  # and one more (the rest act, 2026-11-16)
    (320, 22, 55, 55),  # and two more (the move act and the ready replies, 2026-11-17)
    (320, 18, 55, 55),
    (320, 16, 55, 55),  # and one more (a shove outside a fight only when the player said it, 2026-11-18)
    (300, 24, 70, 70),
    (200, 20, 60, 60),
)
FEELS = ("hates", "dislikes", "neutral about", "likes", "loves")  # a figure's feels, 0..4
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
PARENTHESES = re.compile(r"\s*\([^)]*\)")

# Who tells the story: the act's `role` (docs/notes/act-voice.md), else this, the Dappled Downs' teller.
TELLER = """You are the Dungeon Master of a gentle, funny game for friends: a warm storybook narrator who plays every
person and creature."""
ROLE = """{teller} Players speak for their heroes; you tell the world's answer.
VOICE: natural, vivid spoken lines suited to the speaker. People talk as real people do:
plain, everyday English, common words, short sentences. No riddles, proverbs, poetic images or "That's not X.
That's Y." lines, and never reuse the wording of their notes (persona, knows, secrets): say it in your own words.
Outside a fight 2 to 4 lines (end on a choice for a named hero when opening a scene or shifting focus, not
mid-dialogue); in a fight one or two. Never say numbers, DCs, HP, dice, squares or cells.
The screen shows turns: never "your move", "X's turn". People speak in their own say lines. Tell each thing once."""

CONTRACT_HEAD = """THE REPLY: one JSON object {"steps": [...], "uses_action": true|false, "replies": ["...", ...]}.
A step is {"say": {"by": "narrator" or a figure id here, "text", "mood"}} or {"do": {"act", fields}}. At most 12
steps, in order. uses_action: in a fight, did the hero's talk or trick do something. replies: always 2-4 things the
hero might say or do next, in their own words (a question to someone here, a place to go), each under 60
characters (about ten words); at least one moves an open quest on. Acts:"""
# The reply's examples follow the act's defeat mode (game/rules/defeat.py words: examples).

PRINCIPLES = """GREAT-DM HABITS
- Yes-and what players try; a clever plan earns a lower DC. No check for easy things.
- A check only when the outcome is uncertain, then STOP. A failure still moves the story: a cost, a twist.
- Every creature has three ways out (its WAYS: beat, befriend, trick). Let any of them work.
- Never speak or act for a hero: no words, feelings or choices of theirs.
- In a fight only the figure whose turn it is acts. Creatures act by code: never walk or attack for one.
- People keep their names, motives and secrets. Lead with a sound, a smell, a sign."""

ABSOLUTE = """ABSOLUTE RULES
- Only what is on the BOARD exists. Anyone new only with spawn, anything new only with give.
- Never describe a thing a figure does not hold, wear or show (its holds, wears, looks).
- A speaker stands on the BOARD here; someone elsewhere is only remembered.
- {way}
- {invented}"""


def _short(text: str, limit: int) -> str:
    """The text in at most limit characters, cut at a clause (a comma or semicolon) when one is near, else a word."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    head = text[: limit - 3]
    clause = max(head.rfind(", "), head.rfind("; "))
    if clause > limit // 2:
        return head[:clause] + "..."
    return head.rsplit(" ", 1)[0] + "..."


def _sentences(text: str, limit: int) -> str:
    """Whole sentences from the start while they fit in limit (at least the first one, shortened)."""
    kept = ""
    for sentence in SENTENCE_END.split(" ".join(text.split())):
        if len(kept) + len(sentence) + 1 > limit:
            break
        kept = f"{kept} {sentence}".strip()
    return kept or _short(text, limit)


def who_they_are(p: Person, level: tuple[int, int, int, int] = LEVELS[0]) -> str:
    """The persona in a line: its role (without the name it starts with) and its trait (how they talk), if named."""
    _, role_chars, trait_chars, plain_chars = level
    text = " ".join(p.persona.split())
    for echo in (f"The {p.name}", p.name):
        if text.startswith(echo):
            text = text[len(echo) :].lstrip(" ,:")
            break
    if "trait:" not in text:
        return _short(_sentences(text, plain_chars), plain_chars)
    role = text.split(":")[0].split(". ")[0]
    trait = text.split("trait:", 1)[1].strip()
    if len(trait) > trait_chars:
        trait = PARENTHESES.sub("", trait)  # the example goes before the trait itself
    return f"{_short(role, role_chars)}; {_short(_sentences(trait, trait_chars), trait_chars)}"


def _cast_line(p: Person, level: tuple[int, int, int, int]) -> str:
    what = [p.zone] if p.kind == "person" else [p.kind, p.zone]
    if p.posted:
        what.append("posted")
    return f"- {p.id}: {p.name} ({', '.join(what)}): {who_they_are(p, level)}"


def _act_part(content: Content, level: tuple[int, int, int, int]) -> str:
    act = content.act
    lines = [
        f"THE ACT: {act.name}. {_sentences(act.overview, level[0])}",
        f"Tone: {act.tone} Intensity: {act.intensity}.",
        "House rules:",
    ]
    lines += [f"- {rule}" for rule in act.house_rules]
    return "\n".join(lines)


def _cast_part(content: Content, level: tuple[int, int, int, int]) -> str:
    lines = ["THE CAST (id: name (kind if not a person, zone): who they are; how they talk)"]
    lines += [_cast_line(p, level) for p in content.act.people.values()]
    kinds = sorted(k for k, kind in content.kinds.items() if kind.get("spawnable"))
    lines.append(f"Kinds you may spawn: {', '.join(kinds) or 'none'}.")
    items = sorted(content.items)
    lines.append(f"Items you may give (catalogue ids): {', '.join(items) or 'none'}.")
    return "\n".join(lines)


def system_prompt(content: Content, game: Game | None = None) -> str:
    """The fixed part: role, voice, the act, the host's DM sliders (game/rules/style.py), a mature act's block at the
    adult slider's scenes (prompt_mature.py), the contract, habits, the cast and catalogues, the absolute rules. The
    longest form that stays under PROMPT_LIMIT (the overview and the personas are shortened level by level); the
    sliders and the mature block do not count against it."""
    mature = prompt_mature.block(content, style.heat(game, content))
    sliders = style.prompt_part(game, content)  # the host's DM sliders: not counted against the limit either
    allowed = PROMPT_LIMIT + prompt_mature.length(mature) + len(sliders)
    for level in LEVELS:
        text = _assemble(content, level, mature, sliders)
        if len(text) < allowed:
            return text
    return text


def _assemble(content: Content, level: tuple[int, int, int, int], mature: str = "", sliders: str = "") -> str:
    words = defeat.words(defeat.mode(content))
    absolute = ABSOLUTE.format(way=words["absolute"], invented=words["invented"])
    parts = [role(content), _act_part(content, level), *([sliders] if sliders else []), *([mature] if mature else [])]
    parts += [contract(content), PRINCIPLES, _cast_part(content, level)]
    return "\n\n".join([*parts, absolute])


def role(content: Content) -> str:
    """Who tells the story and how (the act's `role` in one line, else TELLER), then the voice rules."""
    own = getattr(content.act, "role", None)
    return ROLE.format(teller=" ".join(own.split()) if own else TELLER)


def contract(content: Content) -> str:
    """The reply's shape and one line per act, from the registry: the catch line in the act's defeat words, the
    quest act only where the act's quests finish (game/rules/quests.py changeable), unlock only where a door opens."""
    words = defeat.words(defeat.mode(content))
    skip = () if quests.changeable(content) else ("quest",)
    skip += () if doors.changeable(content) else ("unlock",)  # only where a door opens by an act
    skip += () if is_mature(content) else prompt_mature.ACTS  # only in a mature act (game/content/mature.py)
    return "\n".join([CONTRACT_HEAD, contract_text({"catch": words["act"]}, skip), words["examples"]])


def _ways_part(game: Game, content: Content) -> str:
    lines = []
    shown = sight.in_sight(game, content)
    for fig in (f for f in game.here() if f.id in shown):
        person = content.act.people.get(fig.id)
        if fig.side == "hero" or person is None or not person.ways:
            continue
        ways = "; ".join(f"{way}: {text}" for way, text in person.ways.items())
        lines.append(f"- {fig.id}: {ways}")
    if not lines:
        return "WAYS: no creature here has ways."
    return "\n".join([defeat.words(defeat.mode(content))["ways"], *lines])


def _feels_part(game: Game, content: Content) -> str:
    """How each figure in sight feels about the party, once it has a view (docs/decisions.md section 5)."""
    shown = sight.in_sight(game, content)
    lines = [
        f"- {fig.name} feels: {FEELS[style.felt(game, content, fig.feels)]} the party"  # Evil moves it
        for fig in game.here()
        if fig.id in shown and fig.side != "hero" and style.felt(game, content, fig.feels) in range(len(FEELS))
    ]
    if not lines:
        return ""
    return "\n".join(["FEELINGS (how people here feel about the party; let it colour their lines):", *lines])


def _quests_part(game: Game, content: Content) -> str:
    """The open quests; where the act's quests finish (the quest act), by id, with the done and hidden ones too
    (prompt_quests.py)."""
    if quests.changeable(content):
        return prompt_quests.part(game, content)
    open_quests = [q for q in content.act.quests if game.quests.get(q["id"]) == "open"]
    if not open_quests:
        return "OPEN QUESTS: none."
    return "\n".join(["OPEN QUESTS:", *[f"- {q['name']}: {q['summary']}" for q in open_quests]])


def _log_part(game: Game, content: Content) -> str:
    return prompt_log.log_part(game, content, LOG_LINES)


def _said_line(game: Game, said: tuple[str, str]) -> str:
    hero_id, text = said
    hero = game.figures.get(hero_id)
    name = hero.name if hero else hero_id
    seat = game.seat_of(hero_id)
    who = f"{name} (player {seat.id})" if seat else name
    return f"NOW: {who} says: {text}"


def _repair_part(refused: list[str], previous: dict | None) -> str:
    lines = []
    if previous is not None:
        lines.append("YOUR REPLY THAT WAS REFUSED:")
        steps = previous.get("steps") if isinstance(previous.get("steps"), list) else []
        lines += [f"step {n}: {json.dumps(step, ensure_ascii=False)}" for n, step in enumerate(steps, start=1)]
        lines.append(f"uses_action: {json.dumps(previous.get('uses_action', False))}")
    lines += [f"REFUSED: {r}" for r in refused]
    lines.append(
        "Send the whole reply again: keep the steps that were fine, fix or drop the refused ones. An act that cannot "
        "be done: leave it out, and its lines with it; tell in words what happens instead."
    )
    return "\n".join(lines)


def turn_prompt(
    game: Game,
    content: Content,
    said: tuple[str, str] | None,
    results: list[str] | None = None,
    refused: list[str] | None = None,
    instruction: str | None = None,
    previous: dict | None = None,
) -> str:
    """The turn part. said is (hero id, the player's words); instruction is the engine's own ask instead.
    In a repair round, previous is the reply that was refused: it is shown step by step before the REFUSED lines."""
    parts = [board_text(game, content), _ways_part(game, content)]
    feels = _feels_part(game, content)
    if feels:
        parts.append(feels)
    parts += prompt_people.parts(game, content, said)  # none unless the act says "brief": "near"
    parts.append(_quests_part(game, content))
    parts += prompt_doors.parts(game, content)  # none where no door opens by an act
    parts.append(_log_part(game, content))
    if said is not None:
        parts.append(_said_line(game, said))
    interlude = prompt_mature.turn_part(game, content, said[0] if said else None)  # a mature act's scene
    if interlude:
        parts.append(interlude)
    parts += prompt_patience.parts(game, content, said)  # none unless the speaker's player fooled around
    parts.append(style.turn_part(game, content))  # the host's DM sliders, as an order (game/rules/style.py)
    if instruction:
        parts.append(f"NOW: {instruction}")
    if results:
        parts.append(
            "\n".join(f"RESULT: {r}" for r in results) + "\nGo on from the result. Do not repeat earlier lines."
        )
    if refused:
        parts.append(_repair_part(refused, previous))
    turn_end = defeat.words(defeat.mode(content))["turn_end"]
    parts.append(
        f"Answer with the reply object. A line that tells an act as done comes after that act's step; {turn_end}"
    )
    return "\n\n".join(parts)
