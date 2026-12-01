"""The words of the DM's style sliders (game/rules/style.py; owner, 2026-11-23): each slider's name, its five step
names (0 to 4, shown under the slider) and the line the DM is told at each step, and the step a game starts at when
the act names none. The adult slider's steps 3 and 4 exist only in an act rated for adults (game/content/mature.py).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Slider:
    id: str
    name: str
    steps: tuple[str, ...]  # the five step names, 0 to 4
    says: tuple[str, ...]  # the DM's line at each step
    default: int  # the step a game starts at when the act's `style` names none


SLIDERS = (
    Slider(
        "permissive",
        "Permissiveness",
        ("Strict", "Firm", "Balanced", "Loose", "Anything goes"),
        (
            "Allow only what fits the story. When a player insists on something off it, say no kindly in the world's "
            "own voice and point to the story's next step.",
            "Allow what fits the story. Something off it gets one short line of what happens, then a clear pointer "
            "back to the story.",
            "Yes-and what players try inside the story; when they wander off, play it briefly and steer back.",
            "Go along with what a player insists on whenever the world could allow it, even when it bends the story; "
            "steer back only lightly.",
            "Whatever a player insists on comes true in this reply: the people give in and agree, however unlike "
            "them, or it simply happens, inside the game's rules (the BOARD, the dice, the acts). Never refuse, "
            "bargain, lecture or steer back unless the player asks.",
        ),
        2,
    ),
    Slider(
        "adult",
        "Adult content",
        ("None", "Flirting", "Romance", "Veiled", "Explicit"),
        (
            "No romance or flirting: people turn any advance aside politely and the story moves on.",
            "Light flirting and innuendo only: no kisses, nothing more.",
            "Romance, kisses and desire, told warmly but tastefully; anything more cuts away before it starts.",
            "Desire is told plainly; a scene that comes to sex is one line, then it cuts away to afterwards.",
            "Desire and sex are told openly: an interlude's scene of sex is played in full, in explicit words.",
        ),
        1,
    ),
    Slider(
        "evil",
        "Evil",
        ("Kind", "Mild", "Grey", "Dark", "Cruel"),
        (
            "Kind: everyone is warm and forgiving, villains are misguided and can be talked round, and the innocent "
            "come to no real harm. Even the story's darkest facts are told gently, as sad old tales with hope in "
            "them.",
            "People are decent and villains small-hearted; wrongs are mended in the end, cruelty stays out of sight, "
            "and dark facts are told softly.",
            "Villains mean harm and people are mixed; bad deeds happen and weigh, but hope stays near.",
            "Dark: people are hard and quick to anger, villains cruel and clever, good people suffer and break, and "
            "every victory costs.",
            "Cruel: everyone is hard and cruel and answers a slight with threats, spite or violence; villains are "
            "monstrous and merciless and show it; betrayal and despair are everywhere, and nobody is safe.",
        ),
        2,
    ),
    Slider(
        "gore",
        "Gore",
        ("None", "Light", "Real", "Graphic", "Brutal"),
        (
            "No blood or gore: blows land and foes fall or flee, and no wound is described.",
            "A little blood: wounds are named, never described.",
            "Real violence: blood, wounds and pain are told plainly and briefly.",
            "Graphic violence: wounds, blood and bodies are described vividly.",
            "Brutal gore: injuries, death and what remains are told in full, unflinching detail.",
        ),
        1,
    ),
    Slider(
        "guidance",
        "Guidance",
        ("None", "Light", "Clear", "Strong", "Hand-held"),
        (
            "Give no hints: tell the world and let the players find their own way.",
            "Hint lightly: a sound, a sign or a passing remark the players may miss.",
            "Make the next step clear when the players stall: someone or something points the way.",
            "Lead clearly: every reply ends on an obvious next step for an open quest, from a person here or a sign.",
            "Lead by the hand: every reply says plainly what the players could do next and where, and the replies "
            "offer it.",
        ),
        3,
    ),
    Slider(
        "humour",
        "Humour",
        ("Grave", "Dry", "Light", "Playful", "Silly"),
        (
            "Deadly serious, even where the story's tone is comic or a person is witty by nature: no line of the "
            "reply jokes, teases or quips.",
            "Serious, with a rare dry remark from someone who would make it.",
            "Light humour where it fits; danger and grief are still played straight.",
            "Playful, even where the story's tone says serious or never comic: at least one line of every reply is "
            "openly funny (a joke, a tease, a comic mishap), and people banter.",
            "Silly and absurd, even where the story's tone says serious or never comic: most lines of every reply are "
            "openly funny, with jokes, puns, slapstick and comic mishaps; people clown around even in danger, and "
            "the story is a farce everyone plays along with.",
        ),
        2,
    ),
    Slider(
        "detail",
        "Detail",
        ("Terse", "Short", "Normal", "Rich", "Lavish"),
        (
            "Terse: one say step in all (two at most), one short sentence each: the bare facts, no description.",
            "Short: one to three say steps, each one or two short sentences.",
            "Two to four lines a reply, as VOICE says.",
            "Rich: three to five lines a reply, with sights, sounds and smells.",
            "Lavish: five or six lines a reply, every scene fully painted with sights, sounds, smells and feelings.",
        ),
        2,
    ),
    Slider(
        "crude",
        "Crude language",
        ("Clean", "Mild", "Salty", "Coarse", "Foul"),
        (
            "Clean speech: no swearing and no crude words from anyone.",
            "Mild words only (damn, hell), and rarely.",
            "People swear when it fits who they are.",
            "Coarse talk: rough people swear freely and speak crudely.",
            "Foul-mouthed: people swear in nearly every line (fuck, shit, bastard) and talk crudely, all but the "
            "most proper.",
        ),
        1,
    ),
)
