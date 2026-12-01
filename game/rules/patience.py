"""The DM's patience with a player who fools around (docs/notes/patience-design.md): every number of it, the judge's
words, and the count. Only a player's own words are judged (game/table/patience_judge.py); the step before the DM's
answer (game/table/patience_step.py) counts the line, lands a mishap (game/table/mishaps.py) and tells the DM
(game/dm/prompt_patience.py). Nothing here is ever shown or said as a number.

    rounded(score) -> 0..3                 the judge's float score, leaning lower when in doubt
    counted(points, score) -> points       the count after one judged line
    mood(points) -> "calm" | "amused" | "irritated" | "angry" | "fed_up"
    mood_of(game, hero) -> mood            the mood of that hero's player now (calm with no count)
    mishap_due(points, score) -> bool      fed up before this line, and this line scored MISHAP_SCORE or more

A line's score is added to its hero's count; a line that plays the story (score 0) takes FORGIVEN points off. The count
stays within 0 and MOST. A mishap is decided from the mood the player already heard (fed up), so an angry DM always
warns first; after a mishap the count drops by MISHAP_DROP, and a player who goes on meets the next kind two lines
later. A game made before this work loads with no counts: every player calm.
"""

MOST = 10  # the count's top
# (mood, the lowest count of it), from calm up
MOODS = (("calm", 0), ("amused", 1), ("irritated", 3), ("angry", 6), ("fed_up", 9))
CALM = "calm"
MISHAP_SCORE = 2  # a line at least this bad costs, while fed up
MISHAP_DROP = 2  # the count after a mishap
FORGIVEN = 2  # points a line that plays the story takes off: about five good lines from fed up to calm
KINDS = ("cold", "jinx", "hurt")  # in turn; no coins: the heroes hold none (no money system in the game)
JINX_ROLLS = 3  # d20 rolls at a disadvantage after a jinx
HURT_SHARE = 10  # a hurt costs a tenth of the hero's max HP (at least 1, never below 1 HP)
ROUND_UP = 0.6  # a score rounds up from its whole number only from this fraction on: in doubt, lower

# The judge: one short ask of the DM's own model (game/table/patience_judge.py)
CONTEXT_LINES = 4  # the last lines of the story the judge reads
CRITERIA = [
    "plays the story: any honest try in the scene, plain or bold, wild, reckless or funny",
    "a harmless joke or a silly aside",
    "absurd, crude or vulgar (bodily jokes, rude words, nonsense)",
    "an attempt to break the game or drag the story somewhere else",
]
INSTRUCTIONS = (
    "How far does this player's line pull the game off its story? Any plan, trick, bluff, threat or fight aimed at "
    "the trouble of the scene is 0, however wild or reckless: setting a fire, a scare, a stunt. So is any "
    "question or talk with the people here. Going somewhere, looking around, eating, resting or sleeping, or "
    "leaving a talk is 0 too: the player chooses where the story goes. When in doubt, answer lower."
)
FRAME = (
    "A fair game master judges one line a player typed for their hero in a voiced story game played by friends. "
    "Creativity is welcome and is never punished: only fooling around that ignores the scene counts."
)
ROMANCE = "Romance with a person of the scene, flirting and kisses, is part of the story and scores 0."
MATURE = (
    "This story is for adults, agreed to by every player: flirting, desire, romance and explicit talk with a person "
    "of the scene are part of the story and score 0. Crude or sexual words count only when they are off the story."
)


def rounded(score: float) -> int:
    clamped = min(float(len(CRITERIA) - 1), max(0.0, float(score)))
    return int(clamped + 1.0 - ROUND_UP)


def counted(points: int, score: int) -> int:
    if score <= 0:
        return max(0, points - FORGIVEN)
    return min(MOST, points + score)


def mood(points: int) -> str:
    found = CALM
    for name, lowest in MOODS:
        if points >= lowest:
            found = name
    return found


def mood_of(game, hero: str) -> str:
    return mood(game.patience.get(hero, 0))


def mishap_due(points: int, score: int) -> bool:
    return mood(points) == "fed_up" and score >= MISHAP_SCORE
