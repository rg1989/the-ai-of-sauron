# An act's own voice, and quests on the screen (package F, 2026-11-19)

The engine spoke every act in the first story's voice: the DM was "a warm storybook narrator" of "a gentle, funny
game", its reply examples were Nib, Gorp and their pies, no lint knew a death, no screen showed a quest, and the
story card and the hero portraits assumed the first campaign. Each is now an act setting, a word of the act's defeat
mode or a general piece, with today's behaviour as the default. The Dappled Downs names none of the new settings:
its system prompt and turn prompt are byte-identical to the ones before this work (both made by the code at HEAD and
by this code, for the real act with a caught kobold on the board, and diffed: no difference).

This closes these items of `docs/notes/act-rules.md` ("Still to know"): the DM's ROLE, the death told of a creature
still standing, no page showing quests, the pale glow drawn over everything; and of `docs/notes/campaigns.md`: the
fixed portrait folder and the act with no cover.

## For the content writer

All in the act file, `content/worlds/<world>/acts/<act>.json`, and the hero files, `content/heroes/<id>.json`.

### The act's `role` (optional)

```json
{
  "role": "You are the Dungeon Master of a grave gothic tale for grown-ups, told by candlelight: a low, unhurried voice that plays every person and creature, lets silence and small sounds carry the dread, and never jokes while something is at stake."
}
```

- A text: who tells the story and how it speaks. It is the system prompt's first words, on one line (spaces and line
  breaks fold into single spaces), and the game adds after it, always: " Players speak for their heroes; you tell the
  world's answer." and the VOICE rules (short spoken lines, the first under 12 words; 2 to 4 lines outside a fight,
  one or two in it; never numbers, DCs, HP, dice, squares or cells; never "your turn"; each thing told once). So the
  role does not repeat those.
- Write it in the second person, starting "You are the Dungeon Master of ...", one to three sentences, under about
  400 characters (the system prompt is shortened to fit 9000 characters: a long role leaves less room for the cast).
- It is not the tone (`tone` is the story card's line and is told to the DM as "Tone: ...") and not the rules of play
  (`house_rules`). The role is the teller's own manner: register, pace, what it never does.
- Without `role` the DM is told today's: "You are the Dungeon Master of a gentle, funny game for friends: a warm
  storybook narrator who plays every person and creature." (`game/dm/prompt.py` `TELLER`).
- The check (`game/content/check_voice.py`): a `role` that is there is a text and not empty ("act <id>: the role is
  empty: write who tells the story and how it speaks, or leave it out").

### The cover (every act)

`"cover": "art/cutscenes/<act>/cover.jpg"`, a file under the project root. The check now asks every act for one:
"act <id>: no cover: name the story card's painting (a file under art/)", and still "act <id>: cover <path> is
missing" for a file that is not there (`game/content/check_cards.py`). `new world` and `new act` write `"cover": ""`,
so their check lists the cover among what is left to fill in. The Invitation's
`art/cutscenes/the-invitation/cover.jpg` exists.

### A hero's portrait

A hero file may say `"portrait": "art/portraits/the-invitation/<hero>.jpg"` (a file under the project root). Without
it the portrait is `art/portraits/runaway-bestiary/<hero>.jpg`, where today's eleven heroes' pictures are; their
files did not change. The check: every ready hero of every act has its portrait file ("hero <id>: portrait <path> is
missing"); a `portrait` that is not a text is refused. **A new hero of The Invitation needs its picture before the
act passes the check** (or names one that exists). The snapshot carries `portraits` ({hero id: "/art/..."}, one for
each ready hero), and every HUD picture reads it: the lobby's cards, the party cards, the panel, the round strip and
the hero windows.

### Quests on the screen

The story drawer ("The story so far", the book button at the top right) now opens on the quests the party knows: the
old game's quest book, a pinned paper notice for each quest with its `name` and `summary`, the open ones first in
the act's order, the done ones below with a red "Done" stamp. A hidden quest shows only once the DM opens it. When a
quest opens or is done, every screen shows a calm note at the top: "New quest: <name>", "Quest done: <name>". So a
quest's `name` and `summary` are read by the players: write them for the players.

### What a slay act's DM is told and refused

- The reply's examples and the rule about people a player invents come from the defeat mode
  (`game/rules/defeat.py` `examples`, `invented`): a slay act's name no first-story figure or item ("Somewhere below,
  a door closes."; "Say my name. Then let me sleep."; "a stranger at the window ... say so plainly").
- A narrator line that tells a figure standing on the board here as dead, dying, slain, killed, destroyed, laid to
  rest, crumbling to dust ("Pell falls dead", "Roman slays Pell", "Abram lays Sabine to rest") before the attack or
  catch step that ends it is refused: "Pell is not dead: they still stand on the board. Tell a death only after the
  attack or catch step that ends them, or leave it out." (`game/dm/lint_dead.py`). The dead of the story's past pass
  ("her husband died", "the dead in the churchyard", "Marta's dead son"): only a figure standing in this zone counts.
  A hero is never told dead. The house rules and the people's texts can speak of death freely.

## Piece 2: every fixed text in the first story's voice, and what became of it

Found by reading every string of four words or more in `game/table`, `game/rules`, `game/dm`, `game/dm/acts` (an AST
scan), every text of `web/js/ui`, `web/js/play` and `web/index.html`, and both DM prompts of the first campaign.

| Text | Where | Now |
| --- | --- | --- |
| "a gentle, funny game for friends: a warm storybook narrator" | DM system prompt | the act's `role`, else today's |
| The reply examples: Nib, Gorp, a pie, Roman, "A crash and a squeal!" | DM system prompt | defeat words `examples` |
| "a kobold in the bush ... say so kindly" | DM system prompt, absolute rules | defeat words `invented` |
| "knocked silly", "{name} is down, knocked silly", "Every hero is down, knocked silly" | DM facts, plain lines | already defeat words `down`, `down_turn`, `beaten` |
| "burst into paper pages that flew home to Folio", "bursts into pages!", "its page is home" | DM facts, BOARD, lint, plain lines | already defeat words (`said`) |
| "catches it", "befriend or trick" | contract, ways head, absolute rules | already defeat words |
| "Every creature has three ways out (its WAYS: beat, befriend, trick)" | DM habits | neutral: the data's keys; kept |
| "{who} spot {hero}. A fight!", "This time the heroes are ready!" | plain lines when the brain fails | neutral; kept |
| "seeing stars", "Nobody dies", "Folio explains it ... fussy footnote joke" | the Dappled Downs' house rules | act data; kept |
| The story card (cover, tone, name, overview), the lobby's kicker | menu, lobby | act data; kept |
| "Gather your party", "Choose your story", "Pick a story to play.", "Take a hero." | menu, lobby | neutral; kept |
| "Level up!", "Choices for the new level", "The party takes a short rest", "Eight hours: everything comes back, where it is safe to sleep" | level-up card, rest note, game menu | neutral; kept |
| "The DM is thinking", "Difficulty: Story", "Foes are easy to hit and seldom hit you." | HUD, difficulty | neutral; kept |
| "Trained on every tale ever told", "...and it still forgets your character's name." | title screen | the game's own brand, not a story's; kept |
| "The game tripped over its own feet. Try that again." | toast when a job fails | the game's own voice (an error), not a story's; kept |
| "A storybook game on a board, in ...", "A storybook game in ...", "a friendly storybook game" | System One prompts (`game/table/sorting.py`, `feelings.py`, `persuasion.py`) | not on a screen and not the DM's; kept (see below) |

## Decisions

- **The role replaces only the teller's sentence.** "Players speak for their heroes; you tell the world's answer."
  and the VOICE rules are rules of the engine and stay for every act.
- **The examples and the invented-people rule are defeat words.** They name the Dappled Downs' figures, so they are
  the catch act's; a slay act gets neutral ones with ids in `<...>` (the brief's sources: the act's data, the
  defeat table, or neutral; a neutral text for both would have changed the first campaign's prompt).
- **The death rule is in slay acts only.** The first campaign's lint is unchanged. It lints each line against the
  state after the steps before it, as the capture rule does, so "no attack or catch step of the same reply ends it"
  means: the ending step comes before the line.
- **The System One prompts keep "storybook".** They are the decision model's (Cloudflare Clef), measured ("without
  it a clear argument scored 1.45; with it 1.86"), not shown and not the DM's. A dark act may want its own frame
  there too; that wants a measurement, not a guess.
- **The quest list lives at the top of the story drawer**, as the old game's quest book (a cork board of pinned
  notices with a DONE stamp, opened from the control bar) rebuilt inside today's drawer: open first, done below.
  With no quest known it says "Nothing pinned up yet." as the old one did.
- **The quest notes come on the beat's arrival**, exactly as the difficulty note (`web/js/ui/notes.js` holds both).
- **The portrait is a fact of the hero file** (`portrait`), with today's folder as the default, so today's heroes'
  files are unchanged.
- **The rested glow stands on the near side of the body** (its radius toward the camera, as the heal's sleeve wraps
  the body) and is depth-tested: its own body does not hide it, a figure in front does.
- **Port 8812, not 8811.** A `tools/devserve.py 8811` of this worktree was already running (not mine, left alone).

## Where it lives

| What | File |
| --- | --- |
| the act's `role` | `game/content/model.py` (`Act.role`), `load.py`, `check_voice.py` (new); `game/dm/prompt.py` (`TELLER`, `role`) |
| the mode's examples, invented-people rule, death reason | `game/rules/defeat.py`; `game/dm/prompt.py` reads them |
| the death rule | `game/dm/lint_dead.py` (new), called from `lint_shown.py` in a slay act |
| the cover and portrait checks | `game/content/check_cards.py` (new; `cover_files` moved here from `check.py`) |
| a hero's portrait | `game/content/model.py` `portrait_of`; the snapshot's `portraits` (`game/state/view.py`); `web/js/ui/seats.js` `portraitOf(id, state)`, `turns.js`, `initiative.js`, `panel-view.js`, `heroes/hero-window.js` |
| the quests' summaries | `game/state/view.py` `_quests` |
| the quest list | `web/js/ui/quest-list.js` (new), made by `web/js/ui/log.js`; `web/css/log.css` |
| the quest notes | `web/js/ui/quest-note.js` (new), `web/js/ui/notes.js` (new: the difficulty's and the quests'), wired in `web/js/main.js` |
| the rested glow in depth | `web/js/board/figures/rest-looks.js` (`GLOW_DEPTH`, `glowAt`) |
| the slain and rested buttons | `web/dev/figures.html` (they leave the board as a burst does) |

## Checks (2026-11-19)

- Tests first for each piece: `tests/dm/test_act_role.py`, `tests/content/test_act_voice.py`,
  `tests/dm/test_defeat_voice.py`, `tests/dm/test_dm_lint_dead.py` (with a reply through `answer`: the line before
  the catch step is refused, after it passes), `tests/state/test_view_quests.py`, `tests/content/test_check_cards.py`,
  `tests/js/quest-list.test.mjs`, `tests/js/quest-note.test.mjs`, `tests/js/portraits.test.mjs`,
  `tests/js/figures-rest-depth.test.mjs`; the tree of `tests/content/conftest.py` got a cover and a portrait.
- `nice -n 19 uv run pytest -q`: 2550 passed. `node --test "tests/js/*.test.mjs"`: 1552 passed. Ruff format and
  check on every Python file changed, eslint on `web/js` and `tests/js`, prettier on every page file changed: clean.
- `uv run python -m game.content check`: "The content is sound."
- The first campaign's two prompts, HEAD and now: identical (8998 characters of system prompt).
- The look (`recordings/act-voice/`, a copy of the content with two quests that finish and Nina naming
  `nina.old1.jpg` as her portrait, on port 8812, the host on the remote headless screen, the guest by the API with
  a stream open): `01-story-card.png`, `02-lobby.png` and `03-play-start.png` (Nina's own portrait on her lobby and
  party card), `04-quests-drawer.png` and `05-quests-done.png` (open quests, then one done with its stamp),
  `06-note-new-quest.png` ("New quest: Maple's whisper": the GLM DM opened the hidden quest), `07-note-quest-done.png`
  ("Quest done: Maple's whisper": the DM finished it), `08-quests-two-done.png`; the dev page:
  `11-rested-behind-nib-now(-close).png` against `12-rested-behind-nib-as-before(-close).png` (the same frame with
  the glow's depth test turned off as it was), `13-rested-front-now.png`, `14-slain-button-after.png` (the new
  "slain" button: Nib gone, his pies on the ground). No board error, no console error.

## Still to know

- The quest notes come on arrival, so "Quest done" can show while the DM's line of the deed is still being voiced
  (as the difficulty note does). On the beat's play would be calmer; it needs a hook in the player.
- The quest list has no "fresh" glow on the drawer's button (the old game's book glowed until opened).
- At play distance the rested glow is faint, so the depth difference reads only at close range (`*-close.png`).
- The System One frames still say "storybook game" for every act (see Decisions).
- The guest seat of the look had no screen (the remote screens' cap); its notes and list are the same page code.
