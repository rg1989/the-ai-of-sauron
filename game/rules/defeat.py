"""How a beaten creature leaves the story: the act's `defeat` setting and the one table of words for it.

An act says `"defeat": "catch"` (the default: the Dappled Downs' rule, a creature at 0 HP or befriended or tricked
is caught and bursts into pages that fly home) or `"defeat": "slay"` (a creature at 0 HP is slain: it falls, lies a
moment and fades; one laid to rest or tricked is rested: a pale light rises through it and it fades). Every text the
DM is given about it comes from here, so no other file names a page, a burst or a death.

    MODES, GONE, CUES                        the two modes; the statuses of a figure gone for good; status -> cue
    mode(content) -> "catch" | "slay"
    status_of(mode, how) -> "caught" | "slain" | "rested"     how: beat (by damage), befriend, trick
    gone(fig) -> bool                         caught, slain or rested: never stands, speaks or acts again
    said(status, own="") -> dict              the words of one status (a beat's event names it): fact, plain, how,
                                              board, lint; `own`: the creature's own words for it (below)
    own_words(content) -> {id: {status: words}}   what the act's people say of their own end: a person's
                                              `"gone": {"slain": "is destroyed", "rested": "has made her bargain and
                                              is gone"}`, words that follow the name (game/content/check_gone.py)
    own_of(owns, figure_id, status) -> str    one of them, or ""
    REST_CUES, end_cue(status, own) -> cue    how a rested end is shown: its `"cue"` in the gone words, "rested" (the
                                              pale light, the default) or "fade" (a plain fade: one let go or who
                                              walks off); any other end has its status's cue
    ENDING                                    the verbs a line may still give a slain or rested creature (a caught
                                              one: game/dm/words_living.py BURSTING)
    words(mode) -> dict                       the words of one mode: act, capture, turn_end, ways, absolute, down,
                                              down_turn, beaten, examples (the reply's examples in the prompt),
                                              invented (the rule about people a player invents), death (a death
                                              told of a figure still standing: game/dm/lint_dead.py)

A catch act is the Dappled Downs' story, and its words are that story's (Nib, Gorp, their pies, "knocked silly"); a
slay act's words name nothing of it (docs/notes/act-voice.md).
"""

MODES = ("catch", "slay")
GONE = frozenset({"caught", "slain", "rested"})
CUES = {"caught": "burst", "slain": "slain", "rested": "rested"}  # "rest" is the party's rest (a quiet beat)
REST_CUES = ("rested", "fade")

# What a slain or rested creature may still do in a line: fall, die, fade.
ENDING = frozenset(
    """
    falls fall falling fell dies die dying died collapses collapse collapsing collapsed crumples crumple crumpled
    slumps slump slumped sinks sink sank crumbles crumble crumbled lies lie lay stills stilled fades fade fading faded
    sighs sigh sighed smiles smile smiled rests rest rested goes vanishes vanish vanished dissolves dissolve
    dissolved settles settle settled breathes breathed
    """.split()
)

SAID = {
    "caught": {
        "fact": "At 0 hit points {name} burst into paper pages that flew home to Folio: caught.",
        "plain": "{name} bursts into pages!",
        "how": "{name} was caught: its page is home.",
        "board": "caught; burst into pages that flew home to {home}. Gone for good.",
        "lint": "{name} was caught: their pages flew home and they are not on the board any more.",
    },
    "slain": {
        "fact": "At 0 hit points {name} is dead.",
        "plain": "{name} falls dead.",
        "how": "{name} is dead.",
        "board": "dead; it fell and faded from the board. Gone for good.",
        "lint": "{name} is dead: they are not on the board any more.",
    },
    "rested": {
        "fact": "{name} is at rest.",
        "plain": "{name} is at rest.",
        "how": "{name} is at rest.",
        "board": "at rest; a pale light rose through it and it faded. Gone for good.",
        "lint": "{name} is at rest: they are not on the board any more.",
    },
}

WORDS = {
    "catch": {
        "act": "befriend or trick (beat: by damage).",
        "capture": "{name} is not caught: tell a burst into pages only after a catch step for them, or leave it out.",
        "turn_end": "a caught creature is gone at once.",
        "ways": "WAYS (when a hero does one, catch that creature in the same reply):",
        "absolute": "A hero doing a creature's WAY on purpose catches it in that same reply; plain talk is not a way.",
        "down": "knocked silly",
        "down_turn": "{name} is down, knocked silly, and misses the turn.",
        "beaten": "Every hero is down, knocked silly; they lie there a while and come round with half their health.",
        "examples": """After REFUSED lines, send the whole reply again, fixed. Examples:
{"steps": [{"say": {"by": "narrator", "text": "A crash and a squeal!", "mood": "bright"}}, {"do": {"act": "walk",
"who": "nib", "to": "The old well"}}], "uses_action": false}
{"steps": [{"say": {"by": "gorp", "text": "For you. Sorry.", "mood": "soft"}}, {"do": {"act": "give", "item": "pie",
"from": "gorp", "to": "roman"}}, {"do": {"act": "catch", "who": "gorp", "how": "befriend"}}], "uses_action": true}""",
        "invented": 'Someone a player invents ("a kobold in the bush") is not there: say so kindly, or spawn it.',
    },
    "slay": {
        "act": "lay it to rest (by its name and what it left undone: how befriend) or trick it (beat: by damage).",
        "capture": "Nothing bursts into pages in this story: {name} is not slain; leave the pages out.",
        "turn_end": "a slain creature or one at rest is gone at once.",
        "ways": "WAYS (when a hero lays one to rest or tricks it, catch that creature in the same reply):",
        "absolute": (
            "A hero doing a creature's WAY on purpose ends it (catch) in that same reply; plain talk is not a way."
        ),
        "down": "down and bleeding",
        "down_turn": "{name} is down and bleeding, and misses the turn.",
        "beaten": "Every hero is down and bleeding; they lie there a while and come round with half their health.",
        "examples": """After REFUSED lines, send the whole reply again, fixed. Examples (<...>: ids of the BOARD):
{"steps": [{"say": {"by": "narrator", "text": "Somewhere below, a door closes.", "mood": "hushed"}}, {"do": {"act":
"walk", "who": "<a figure id>", "to": "<a named place>"}}], "uses_action": false}
{"steps": [{"say": {"by": "<a creature id>", "text": "Say my name. Then let me sleep.", "mood": "soft"}}, {"do":
{"act": "catch", "who": "<a creature id>", "how": "befriend"}}], "uses_action": true}""",
        "invented": 'Someone a player invents ("a stranger at the window") is not there: say so plainly, or spawn it.',
        "death": (
            "{name} is not dead: they still stand on the board. Tell a death only after the attack or catch step that "
            "ends them, or leave it out."
        ),
    },
}


def mode(content) -> str:
    """The act's defeat mode; anything but "slay" is today's catch."""
    return "slay" if getattr(content.act, "defeat", "catch") == "slay" else "catch"


def status_of(mode_name: str, how: str = "beat") -> str:
    if mode_name != "slay":
        return "caught"
    return "slain" if how == "beat" else "rested"


def gone(fig) -> bool:
    return fig.status in GONE


def said(status: str, own: str = "") -> dict:
    if own:
        return _own_said(own)
    return SAID.get(status, SAID["caught"])


def own_words(content) -> dict[str, dict]:
    if content is None:
        return {}
    return {pid: dict(p.gone) for pid, p in content.act.people.items() if getattr(p, "gone", None)}


def own_of(owns: dict | None, figure_id: str, status: str) -> str:
    return ((owns or {}).get(figure_id) or {}).get(status, "")


def end_cue(status: str, own: dict | None) -> str:
    cue = (own or {}).get("cue")
    return cue if status == "rested" and cue in REST_CUES else CUES[status]


def _own_said(own: str) -> dict:
    """A creature's own words for its end, after its name ("has made her bargain and is gone")."""
    words = own.strip().rstrip(".")
    line = "{name} " + words + "."
    return {
        "fact": line,
        "plain": line,
        "how": line,
        "board": words + ". Gone for good.",
        "lint": "{name} " + words + ": they are not on the board any more.",
    }


def words(mode_name: str) -> dict:
    return WORDS.get(mode_name, WORDS["catch"])
