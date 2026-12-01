# The DM's patience: the design (2026-11-19)

The owner's words: "When I choose, the free choices like decisions through text in game, and if they are ridiculous,
stupid, or just vulgar, the DM should react to that accordingly. So maybe initially he would laugh it off, make a
funny comment, and the characters in game would react lightly. But if I keep annoying and trying to steer the game
off its rails, I should get penalized in different ways." Then: "the DM should get more annoyed. It should be
noticeable."

His answers to the lead's questions:

- Penalties: "The world fights back but also bad luck on the dice but not just randomly it should be part of the
  story the DM should say something like you were ... hit by a plane or you have twisted your ankle something
  ridiculous that ... gives me a temporary ... disadvantage ... or may even [cost] health and coins all this while
  staying rooted in the game story and in character".
- Who pays: only the player who fooled around. The other heroes are left alone.
- On screen: yes, a small mood mark by the player's name, and a short note when a penalty lands.
- Crude words in a mature act count only when they are off the story. Flirting and explicit talk inside a scene
  are normal play there.

## 1. The judge

Only a player's own words are judged (the `say` command: typed or spoken). A menu action is never judged.

Before the DM answers a `player_says` job, the DM's own model is asked for one score (`{"score": n}`) about the line
(owner, 2026-11-23: "Just use the main model we use for everything"; the `clef` ask it used before scored "I go into
the inn." as a joke). The state it reads: the act's name and tone, the
zone, who is here, the last few lines, the player's words, and (a mature act) one sentence that flirting and
explicit talk within the scene are the story. The four answers:

    0  plays the story: plain, bold, clever or funny inside the scene. A wild plan that could work is 0.
    1  a harmless joke or a silly aside
    2  absurd, crude or pointless for this scene
    3  an attempt to break the game or drag the story somewhere else

Creativity is never punished: the first habit of the DM stays "Yes-and what players try". When in doubt the judge
answers lower. No decider, a failed ask or an unreadable answer: the line counts as 0 and nothing changes.

## 2. The count and the moods

`Game.patience`: hero id -> points (0 when missing; an old save loads with none). The line's score is added; a
score of 0 takes two points off (never below 0). The count stays at 10 at most.

    points   mood        what the player meets
    0        calm        nothing: the prompts are the same bytes as today
    1-2      amused      the DM laughs it off with one funny remark; people here react lightly; the story goes on
    3-5      irritated   plainly dry and short; a pointed remark; people here roll their eyes or go cool
    6-8      angry       an open, in-voice warning that the world's patience is ending; people here turn cold
    9-10     fed up      a mishap (section 3) on every line that scores 2 or 3 while here

Every constant sits in one module. The mood must be heard: each step up reads clearly different from the one before.

## 3. Mishaps (the penalties)

Code decides and applies the mishap; the DM only tells it (rule 1: the game state is the only truth). The kinds, in
this order, one after another so they differ, starting again after the last:

    cold    everyone in sight who is not a hero likes the party one step less (Figure.feels), and the DM lets the
            silly act have real results in the story with what is on the board
    jinx    that hero's next 3 d20 rolls (checks, saves, attacks) are made at a disadvantage
    hurt    that hero loses about a tenth of max HP (at least 1), never below 1 HP: a mishap never downs a hero
    coins   that hero loses coins, if the game has coins for heroes; if it has none, this kind is left out

The DM is told the kind as a fact already done and must tell it as a ridiculous accident of the story, in the
act's own voice and in character: a twisted ankle on a loose cobble, a bootlace, a slammed door, a goose. It may
only use what the BOARD shows (no new creature or thing: the lints refuse it). After a mishap the count drops by 2,
so a player who goes on meets the next kind two lines later, and one who plays along cools down.

## 4. What the DM is told

A turn part, only for the hero whose player spoke and only when the mood is not calm or the line scored above 0:
the player's mood, how the line was judged, how to react at this mood (the engine's default words), and a mishap
when there is one. The system prompt does not change. With every count at 0 the turn prompt is byte for byte what
it is today (a test holds this for both campaigns).

An act may give its own words: the optional act setting `patience` with any of `amused`, `irritated`, `angry`,
`fed_up` (how the teller sounds at that mood) and `mishaps` (examples of accidents that fit this world). The
content check knows the setting. The Runaway Bestiary gets a tired, kind teacher; The Invitation gets a cold and
cutting teller. The skill `writing-world-content` gets its lines.

## 5. The screen

The snapshot gives each seat its `mood` (calm | amused | irritated | angry | fed_up); every screen draws the same
small mark by that player's name (nothing at calm). A change of mood is a quiet state beat. A mishap is a state
beat with a short note every screen shows, in plain words: what happened to whom and for how long. No number of
points is ever shown or said.

## 6. Tests and the play

Tests first, with the fake decider and the fake brain: the judge's ask, the count and its limits, each mood's turn
part, each mishap applied to the state, the jinx ending after 3 rolls, only the speaker's hero touched, nothing at
all without a decider, old saves, the snapshot's mood, the byte-identical prompt at calm, the act setting in the
content check. Then a play on two seats against GLM and the real decider: one seat fools around until two different
mishaps land, the other seat plays straight and stays calm; screenshots of each mood mark and each note.
