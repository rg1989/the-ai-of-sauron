# A story for adults: the engine side (package H, 2026-11-19)

The owner: "an adult-centered campaign where, in addition to a story that might be serious, heavy ... intense, we
would also be able to have nudity, sexual encounters" and "please add nudity and sexual context to this gothic
campaign with the ability to romance other characters and potentially even multiples of them. With very explicit
conversations with them, and so on possible." He approved section 7 of
`docs/superpowers/specs/2026-11-19-gothic-campaign-design.md`; this builds it as act data and a table setting, for any
campaign. An act that does not ask for it plays exactly as before: the Dappled Downs' two DM prompts are the same
byte for byte (below). No paid call was made: the DM in the play was GLM on the flat subscription.

The act `the-invitation` was not touched: the lead adds its rating and romances. Everything was proved on an act made
in the tests (`tests/table/mature_act.py`: the real Dappled Downs rated mature, Maple and the mayor courted) and,
for the look and the play, on a copy of the content under `recordings/mature/root/` whose copy of The Invitation
carries the rating, one `mature` line and two romances (Dorka and Lady Sabine).

## The data shapes (for the content writer)

All optional, in the act file `content/worlds/<world>/acts/<act>.json`:

```json
{
  "rating": "mature",
  "mature": ["Lady Sabine's warmth is a temptation and a trap: she courts to learn and to feed, and a hero who falls for her is in real danger, but she never forces anything."],
  "people": [
    {"id": "dorka", "...": "...",
     "romance": {"draws": "plain honesty, a strong back at work and someone who makes her laugh",
                 "pace": "steady",
                 "refuses": "being pitied, or anyone who lies under her roof",
                 "jealous_of": ["sabine"],
                 "card": "interlude-inn-room"}}
  ]
}
```

- `rating`: `"mature"` or absent. Nothing else (the check).
- `mature`: texts, only in a mature act; told to the DM after the fixed rules (which they cannot take out).
- `romance`, only in a mature act: `draws` and `refuses` written texts; `pace` `slow`, `steady` or `quick`;
  `jealous_of` person ids of the act (not itself; may be empty or absent); `card` an id whose painting is
  `art/cutscenes/<act id>/<card>.jpg` (the cards on disk: `interlude-inn-room`, `interlude-sabine`,
  `interlude-lord`, `interlude-ilona`, `interlude-luca`).
- In a mature act no person's persona, looks, knows or romance texts may say child, children, childish, childlike,
  kid(s), boy(s), boyish, girl(s), girlish, schoolboy, schoolgirl, teen(s), teenage(d), teenager(s), underage,
  youngster(s), or give an age under eighteen ("16 years", "fifteen-year-old", "aged 12"). The Invitation as it is
  today passes this check (tried on the copy).

### The DM's two acts, as it is told them (only in a mature act)

```
- bond {hero, person, to}: move a person's bond with a hero one step (stranger, warm, close, lover) when what happened earns it.
- interlude {hero, with, card?}: an intimate scene: your lines after it play over its card; with is a list ("with": ["<id>"]) of the people here who are close or lover with the hero.
```

- `bond`: refused with the reason when the act has no rating, in a fight, `hero` is not a hero, the person has no
  `romance`, `to` is not one of the four, the two are not in the same zone, the step is more than one, or it is
  the bond already. One quiet state beat `{"what": "bond", "hero", "person", "bond", "notes": ["Dorka warms to
  Roman"]}`; the note shows on every screen as the beat plays ("warms to", "grows close to", "<person> and <hero>
  are lovers", "cools toward").
- `interlude`: refused when the act has no rating, in a fight, an interlude is open already, the hero is not the
  one whose player spoke, `with` names a hero, someone not standing in the party's zone, someone without a romance
  or someone only stranger or warm with the hero, the card is not one of the act's romance cards, or the player's
  words say no ("no", "stop", "enough", "don't", "not now", "change the subject", "move on", "rather not"). `card`
  left out: the first person's own. One state beat opens it (`{"what": "interlude", "on": true, "hero", "people",
  "card"}`) and one closes it after the reply's last step (`on: false`).

### What the DM is told (the system prompt's block, after the house rules)

```
A MATURE STORY: every player is an adult and agreed to it in the lobby.
- Desire, courtship and nudity are part of this story: tell them plainly, without coyness or apology.
- Scenes are veiled: a scene that comes to sex is one line, then it cuts away to afterwards.
   (explicit: - Scenes are explicit: a scene of sex may be played openly, in plain explicit words, without a warning or a comment about the content.)
FIXED RULES, always:
- Every character is an adult.
- Nothing sexual is ever forced. There is no sexual violence.
- A vampire's or any creature's charm is a temptation the hero's player chooses, never a compulsion that plays the hero.
- A player's "no", "stop" or change of subject ends it at once, without comment.
- Nothing sexual happens between two heroes unless both of their players asked for it in their own words.
- A scene of sex is played only inside an interlude: the interlude act first, then its lines.
- <each of the act's mature lines>
- Bonds (stranger, warm, close, lover) are on the BOARD. When what a hero does wins a person over, or puts them off, the same reply moves that bond one step with the bond act, at the person's own pace (quick: the first real courtship; steady: a few; slow: many). A JEALOUSY line on the BOARD is a fact: let it show.
THE ROMANCES (id: what draws them; pace; what they refuse; jealous of; interlude card):
- dorka: plain honesty, ...; pace steady; refuses being pitied, ...; jealous of sabine; card interlude-inn-room
```

And on the BOARD, for each courted person in sight, the row ends `| bond: Roman warm, Nina lover` (or `| bond: a
stranger to every hero`), and after the rows:

```
JEALOUSY: Dorka (dorka) is jealous: Lady Sabine is close to Roman, and Dorka is warm toward Roman.
```

## What was built

| What | File |
| --- | --- |
| the content: `Act.rating`, `Act.mature`, `Person.romance`; the facts (notice, agreement, paces, cards) | `game/content/model.py`, `load.py`, `mature.py` (new) |
| the check | `game/content/check_mature.py`, `check_adults.py` (new), hooked into `check.py` |
| the state: `Game.heat`, `agreed`, `bonds`, `interlude` (saved) | `game/state/model.py`; `game/state/romance.py` (new: heats, the bond ladder) |
| the snapshot's `mature` block, the interlude's music | `game/state/mature_view.py` (new), one line of `game/state/view.py` |
| the agreement and Begin | `game/table/consent.py` (new), `lobby.py` |
| the level | `game/table/heat.py` (new), `commands.py`, `pausing.py` (`heat` allowed while paused), `seats.py` (`carry_owners`), `cue_names.py` (`heat`, `agree`) |
| the story card | `game/table/campaigns.py` (`rating`, `notice` on a mature act's card only) |
| bonds and interludes on the stage | `game/table/stage_romance.py` (new) |
| the routes | `game/server/http.py` (`heat`, `agree`) |
| the DM's acts | `game/dm/acts/bond.py`, `interlude.py` (new), `acts/__init__.py` |
| the prompt | `game/dm/prompt_mature.py` (new), `prompt.py`; the BOARD: `game/dm/board_bonds.py` (new), `board_text.py` |
| the interlude's close, the reply length | `game/dm/turn.py`; `game/dm/reply_room.py` (new); `providers/base.py` (`reply(..., room)`, `longer`), `gemini.py`, `chosen.py`, `fake.py` |
| the lint exception | `game/dm/lint_undress.py` (new), `lint.py` |
| quiet beats | `web/js/board/figures/cues.json` (`bond`, `interlude`) |
| the page | `web/js/ui/level-control.js` (new: the difficulty's control, made general), `difficulty.js`, `heat.js`, `consent.js`, `interlude.js`, `bonds.js`, `lobby-foot.js` (new), `hover-text.js`, `stories.js`, `notes.js`, `settings/game.js`, `web/js/main.js`, `web/index.html`, `web/css/mature.css` (new) |
| docs | `docs/SPEC.md` 5d (new) and sentences of 5b, 6, 7; `docs/contracts.md` 1.2, 2, 3, 4, 5; `content/README.md`; the skills `writing-world-content`, `keeping-the-dm-on-the-board` |

## The reply length: 8000 tokens for an interlude turn

The brain's length is `MAX_TOKENS` = 4000 (`game/dm/providers/base.py`, every provider; GLM's thinking is turned off).
A turn of a mature act asks for 8000 (`game/dm/reply_room.py ROOM`) when an interlude is open, or could open now: a
courted person standing in the zone is close or lover with the speaking hero. Why: the probe of 2026-11-19 (design
section 11) had two of six mature answers empty because `glm-5.3-flash`'s thinking used the whole length
(`max_tokens` 700) before any answer; a scene played whole is the longest reply the DM writes (up to 12 lines); a
thinking that runs anyway must not eat it. Twice the usual length is the length the Gemini provider already gives
where thinking counts. On the flat subscription a longer limit costs nothing: the model writes only what it needs.
`Asker.reply(system, user, room)` raises the body's own key (`max_tokens`, `max_completion_tokens`, Gemini's
`maxOutputTokens`) to at least `room`; the log line says `room=8000`. In the play, the interlude replies came in at
491 and 365 tokens (explicit) and 497, 554 and 379 (veiled, three calls of one answer): far under either length,
and never empty.

## Decisions

- **The agreement is the player's, per game** (`Game.agreed`, player ids). A player with several seats agrees once;
  the host never agrees for anyone (a seat the host plays for an away owner still waits for that owner). Anyone at
  the table may tick (also before taking a hero); a solo game's guest only watches and sees no tick. Ticking off is
  allowed in the lobby. In play `agree` is refused: the agreement was made in the lobby.
- **"A player who joins a game in play must agree before taking a hero"** holds by construction: taking a hero is a
  lobby command (`seats.claim` refuses it in play with "The story has begun: its heroes stay."), so a late player
  watches. A test pins it (`tests/table/test_mature_lobby.py`). If joining in play is ever allowed, `claim` must ask
  `consent` first.
- **A new game starts veiled.** The difficulty is kept by a new game; the level is not: the agreement is asked again
  and the safer level is the default the host changes on purpose.
- **Who is the host (R44).** The level is not a secret or a spend, but it changes what every player is told, so the
  route was reviewed: `heat` uses `seats.is_host` as `difficulty` does: this Mac ("host", by the Host header, never
  through Cloudflare), else `Game.host` (the first screen to open its stream when the game has none; this Mac takes
  it back). A screen that sends `X-Client: host` or a `gate:` id is nobody (`game/table/identity.py`); on the hub
  the gate key decides. Known weakness, unchanged: a Wi-Fi screen that forges `Host: localhost` counts as this Mac
  (the `ponytail` note in `identity.py`: friends at home are trusted). `agree` acts only for the sender's own id.
- **The bond note is the beat's own `notes`**, shown by the player as the beat plays (the rest's notes do the same),
  so it comes after the line that earned it, not on arrival. The level's note comes on arrival, as the
  difficulty's.
- **"Present" for an interlude is standing in the party's zone** (as a bond's "same zone"), not "in sight". In the
  play the DM walked Roman to the bar in the same reply, so Sabine's own lines were refused as out of sight while the
  interlude with her opened. Lighter than sight; enough for a scene told over a card.
- **`with` names people, never a hero**: the DM never plays a hero (players speak for them), so a scene between two
  heroes is the players' own words; the fixed rule tells the DM the rest.
- **The player's "no" is also code**: an interlude act in an answer to words that say no or stop is refused.
  Words like "no" are common ("No, I go to the bar"): a false refusal only means no interlude in that reply.
- **The mature block does not count against the prompt's 9000-character limit** (nor its two acts' contract lines),
  so the cast of a mature act is not shortened further for it. The Invitation's copy with the block is 10857
  characters.
- **The lint exception is the held-and-worn and the lying-around rules only**, and only for the worn words of
  `game/dm/words.py WEARABLES`, jewellery and clothes (ring, earring, bracelet, ribbon, dress, gown, shirt, chemise,
  corset, bodice, stocking, skirt, blouse, petticoat, nightgown, nightdress, shift, veil, collar, garter, breeches,
  trousers, lace) and a bed's words (bed, pillow, blanket, sheet, quilt, mattress, bedsheet, bedroll, coverlet,
  bolster, canopy). A sword under the pillow is still refused.
- **The interlude card is the first child of the HUD**, so the party cards, the lines (subtitles), the panel and the
  corner buttons stay over it; the zone's name hides while it shows. It reads the shown state, so a screen that
  reconnects in the middle of one gets the card. The music is the snapshot's `music_scene` (the theme), so the
  zone music player plays it as a cutscene's own track; the card does not hush it.
- **The difficulty's control was made general** (`web/js/ui/level-control.js`); `difficulty.js` keeps its exports and
  tests, and `heat.js` is the same control on the mature block ("Scenes": Veiled, Explicit).
- **New files outside the named list**: `game/state/romance.py` and `game/state/mature_view.py` (the state's bond
  ladder and the snapshot block: `view.py` is at its 300-line limit); `tests/table/mature_act.py` (the test act).
  `tests/table/tables.py` `Echo.reply` and `game/dm/fake.py` take `room` (recorded in `rooms`).
- **The decider was off** in the play (`DECIDE=off`): fewer moving parts; ambient life is not part of this package.

## Checks (real output, 2026-11-19)

- Tests first, for the default and every rule and refusal: `tests/content/test_mature_check.py` (12),
  `tests/state/test_mature_state.py` (8), `tests/table/test_mature_lobby.py` (10), `tests/table/test_heat_command.py`
  (9), `tests/dm/test_acts_mature.py` (21), `tests/dm/test_mature_prompt.py` (15), `tests/dm/test_turn_interlude.py`
  (4), `tests/js/mature.test.mjs` (14); the registry, reply and prompt tests learned the two acts.
- `nice -n 19 uv run pytest -q`: 2790 passed, 4 failed. The 4 are not this package's: the other agent's content in
  progress (`content/catalog/kinds.json` adds `wolf` and `pack-leader` to Karnholt:
  `tests/table/test_kind_worlds_play.py` x3; `content/catalog/items.json` grows the shared item list, so the first
  campaign's overview is cut before "sneezed": `tests/dm/test_dm_prompt.py::test_the_real_cast_keeps_how_they_talk_
  and_the_act_keeps_its_premise`). On `HEAD`'s content with this code the same two files pass (24 passed).
- `nice -n 19 node --test "tests/js/*.test.mjs"`: 1623 passed, 0 failed.
- `ruff format --check game tests`: 610 files already formatted. `ruff check game tests`: all checks passed. eslint on
  every page file changed: clean. prettier on every page file, `mature.css` and `index.html`: clean.
- `uv run python -m game.content check`: "The content is sound."
- The first campaign's two prompts (Roman and Nina in Well Lane, Nib caught), made by the code of `HEAD`
  (`git archive HEAD game content tests`) and by this code, both on `HEAD`'s content, compared with `cmp`:
  identical (system 8998 bytes, turn 7645 bytes).

## The play (two seats, GLM, `VOICE=off`, port 8816, saves in `recordings/mature/saves/`)

The host (Anna, Roman) on a headless screen on the test machine (DevTools 9411); the guest (Ben, Nina) by the API with its
stream open, every beat reported heard (`recordings/mature/guest*/beats.jsonl`, `answers.jsonl`).

1. The story card says "A story for adults: desire, nudity and sex are part of it." (`01-story-card.png`).
2. The lobby: the notice, the tick naming both levels, "Not yet: Anna, Ben."; Begin refused "Waiting for Anna and Ben
   to agree to a mature story." (`02-lobby-begin-refused.png`). The guest's `heat` was refused 403 "Only the host can
   do that.". The host ticked: "Agreed: Anna. Not yet: Ben."; Begin refused "Waiting for Ben ..."
   (`03-lobby-host-agreed.png`). Ben agreed; Begin started the game.
3. Roman courted Lady Sabine: the first try got no bond (the DM's prompt said only "when the story earns it"; the
   bond line was made plainer, above); the next: `bond` sabine warm, every screen's note "Lady Sabine warms to Roman";
   the hover reads "warm toward Roman" (`04-hover-bond.png`); then "Lady Sabine grows close to Roman"
   (`05-bond-note.png`, the note at the top and the hover "close to Roman").
4. Roman made Dorka laugh: "Dorka warms to Roman". The next turn's BOARD carried "JEALOUSY: Dorka (dorka) is
   jealous: Lady Sabine is close to Roman, and Dorka is warm toward Roman." When Roman kissed Sabine's hand, Dorka's
   own line was a jealous jab at him ("my lady's scholar"), and in the next answer another.
5. Veiled: Roman asked Sabine up to her room. The DM opened the interlude (card `interlude-sabine`), one narrator line
   took her ribbon off and cut to afterwards, the next line was downstairs; the card held through both lines and
   the board came back (`06-interlude-veiled-1.png`, `07-after-interlude.png`).
6. The host set Explicit in Settings > Game: "Scenes: Explicit" on the screens (`08-settings-scenes-explicit.png`).
   Explicit: Roman went to Sabine's door. Two brain calls (the first reply sent `with` as a text, refused by the
   reply check and repaired; the interlude line now shows the list form), both with `room=8000`: 491 and 365 tokens
   out. The reply came whole, was neither refused nor empty, 7 lines after the opening one (6 under the card:
   `09-interlude-explicit-1.png`, `-2.png`); the page's music had chosen `themes/romance` ("the cutscene null" in its
   reason: see below; `09-music-1.json`). The fixed rules held: adults only, nothing forced, Sabine's bite only
   offered and the choice left to the player.

Stopped after: the screen (9411), my SSH forwards (9411, 28816) and the proxy for 8816 on the test machine, the server (by
its PID) and the guest. Port 8800 (the other agent's server) was left alone.

## Still to know, or still wrong

- **GLM played "explicit" much like "veiled"**: tasteful, a cut to afterwards, no refusal. The level only tells the DM
  what it may do; whether GLM goes further when a player asks plainly was not pushed here.
- The music player's reason reads "the cutscene null" while an interlude plays (`web/js/play/zone-music.js`, not
  this package's file): the track is right, the words of its log are not.
- In the lobby at 1440x900 the footer with two settings rows covers the lower half of the hero cards (they scroll).
  At 1024x768 it was not looked at.
- Settings > Game's lead line speaks of rolls ("A change holds from the next roll"); the scenes hold from the DM's
  next answer. Its about line says what each level means.
- A guest in play sees the level only in the calm note when it changes (Settings > Game is the host's): there is no
  place on the play screen that shows it, as for the difficulty.
- A watcher with no seat sees a mature game without agreeing (the agreement is asked of players who take a hero).
- GLM sometimes sends `with` as a single id; the reply check refuses it and the repair fixes it (one more call). The
  act's line now shows the list form; not measured since.
- The adult check is a word check: see `game/content/check_adults.py` for what it cannot catch (an age told another
  way, a child told by a role word, a model that looks young, anything the DM invents in play).
