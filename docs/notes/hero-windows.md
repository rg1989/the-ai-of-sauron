# Hero windows (page): the sheet, the inventory, gear, levels, rests, spells and the turn bar

## Contract changes

Round 2 (the page's readings of shapes docs/heroes.md leaves open; the server agent please match or say):

- **A saving-throw roll beat** (the roll card reads it): `{"kind": "roll", "what": "save", "who": <the one who
saves>, "by": <the caster>, "label": "Nib saves against Sacred Flame", "ability": "dex", "dice": [6], "bonus": 2,
"total": 8, "against": "DC 13", "ok": <true when saved>, "damage": <dealt, already halved>, "half": <true when
the spell halves on a save>}`. The card says "Dexterity saving throw", SAVED / FAILED (coloured from the caster's
  side: FAILED is good), and "4 damage (half, for the save)" or "No damage".
- **`notes: [string]` on any roll beat**: the words a feature adds to that roll ("Sneak Attack: +1d6 (4)", "Vex:
  advantage on her next attack at Nib", "Bardic Inspiration: +4 (d6) from Nina"); each is a line under the verdict.
- **An entry aimed at the hero itself** (`aim: "self"`: Second Wind) is used by its own click on the turn bar as
  `attack {seat, attack, target: <the hero's own id>}`; it is never the bar's chosen entry.
- **`slot`** goes with `attack` only when more than one slot level could cast the spell (the bar then shows "Slot
  1st 2nd"); otherwise the server's default (the lowest) applies.
- **`cost: "free"`** (Action Surge) is read as never spent by the action or the bonus action; the bar tags it
  "Free".
- **The `feature` cue** (the server's entry in cues.json) is played as: a warm light over `target` (else `who`) and
  the feature's name floating up in gold. The page reads `name`, else titles the `feature` id ("bardic-inspiration"
  -> "Bardic Inspiration"). Please send `name`.
- **`level_up`**: the card reads `who`, `level`, `gains` (a line "Level N" is left out, as the old game did) and
  `picks`; the picker reads `sheet.pending` from the newest state. Answers go as `level {seat, picks}`. A pick may
  carry `chosen` (ids already on); the prepared-spell picker is the same picker with `upTo`.
- **`rest`** from the game menu is `{kind}`; from the sheet `{seat, kind}` (the extra seat is harmless). Both rests
  are always offered out of a fight to a screen that plays a seat; where a long rest is not allowed the server's
  refusal is shown in its words. `hit_die {seat}`, `prepare {seat, spells: [ids]}`.
- **cues.json** now has `level_up` and `feature` in `cues`, `rest` and `level_picks` in `quiet`; the server agent
  added a second `level_up` and a second `rest` key (JSON keeps the last): one of each may be dropped.

Round 1 (kept):

- **`gear` `equip` of a thing that is already in another slot** (a drag from the right hand to the left hand, or the
  menu's "Equip in the left hand" on a held dagger) is sent as `{seat, do: "equip", item, slot: <the new slot>}`,
  with no "from". The window does not decide: the server moves it, or refuses with a sentence.
- **`drop` from a slot** sends the slot (`{do: "drop", item, slot: "right"}`); a drop from the bag sends no slot.
- New cue **`equip`** is in `web/js/board/figures/cues.json` (the page's handler: `cue-equip.js`). If the server adds
  `level_up` to `cues.json` before round 2, `tests/js/figures-cue-names.test.mjs` fails until the page has its
  handler (round 2).

## What is built

- `web/js/ui/heroes/`: `hero-window.js` (the window, renders the newest snapshot when the hero changed),
  `hero-frame.js` (head: portrait, name, "Elf Wizard · Level 1 · Sage", who may change it; Character sheet (C) /
  Inventory (I) / Close), `hero-keys.js` (C, I, Esc; capture phase, made before the menu keys), `sheet.js`,
  `sheet-numbers.js`, `sheet-lists.js`, `sheet-spells.js`, `inventory.js`, `gear.js` (pure: menu choices, drag
  intent, the command body), `gear-wiring.js` (hover card, click menu, drag and drop), `item-menu.js`, `cards.js`,
  `parts.js`, `who.js` (pure: whose controls; the hero C and I open), `party-click.js`.
- CSS: `web/css/heroes.css`, `heroes-sheet.css`, `heroes-gear.css`, `heroes-inventory.css` (the old sheet.css
  carried over in the new page's tokens).
- Keys: `sheet` (C) and `inventory` (I) in `web/js/core/keymap.js`, shown and rebindable in Settings, Keys.
- Party cards carry `data-hero`; a click opens that hero's sheet (`main.js` wires it).
- Icons: the old game's it-_, slot-_, skill-\*, bow, sword, potion, purse, spell, spellbook, character, inventory
  copied into `web/icons/` (58 files). A missing name or a missing file shows "purse".
- Board: cue `equip` (`web/js/board/figures/cue-equip.js`): what left a hand shrinks into the hip (380 ms), then the
  new thing grows from the hip into the hand (460 ms); a change of what is worn re-arms at the sync.
  `web/dev/figures.html` has an "equip" button (`figs.play('equip', 'roman', {slot, item})`).

## Decisions

- Whose controls: the seat whose `played_by` is this screen (its player, or the host covering it). Anyone else
  sees everything, no menu, no drag, and the line "Only <owner> can change this hero."
- C and I open the hero of the seat the composer acts with, else my first seat, else the first hero; only on the
  play view with no game menu, settings or question open, and never while typing.
- Menu labels: bag: "Equip in the right hand" / "Equip in the left hand" (armour: "Wear"), "Drop"; slot: "Stow in
  the bag" (armour: "Take off"), the other slots it may go to, "Drop". Built from the item's `slots` only.
- A drag to any slot is sent even when the slot is not in the item's `slots`: the server answers (a refusal is a
  toast at the pointer and the window's own line).
- Inventory layout: gear.slots in turn on the left and right of the portrait (right hand on the viewer's left, as
  the hero faces you); a free left hand beside a two-handed weapon shows it faded, "Both hands".
- The portrait shows the attacks of what the hands hold (a thrown dagger too), three at most.
- Speed in squares (the board's unit), feet in the tooltip.
- Attack icons: the carried item's icon, a spell's icon for a cantrip or spell (from `figure.attacks[].group`),
  else a sword or a bow.
- Spells: "In the spellbook" for a wizard's `known`, else "Others to prepare"; `changes` "long" -> "changed after a
  long rest", "level" -> "changed at a new level".
- Room for round 2: the head's tab row takes a "Level up" and a "Rest" button; `pending` and `rest` are not read yet.

## The dev page

`web/dev/sheet.html` on `tools/devserve.py` (8810): `?hero=roman|dottie-ironmuffin|nettle-quickpocket|nina`,
`&view=sheet|inventory`, `&fight=1`. Fixtures: `web/dev/fixtures/heroes.js` (+ `hero-*.js`), a fake gear server
`web/dev/sheet-server.js`. `?state=real` reads `web/dev/fixtures/real-snapshot.json` (not kept; make one with
`game.state.view.snapshot(real_game(...), real_content(), ...)` as `tests/state/test_sheet_view.py` does). I looked at
the real server's sheet that way on 2026-11-16: it renders with no change.

Screens (recordings/heroes-page/): roman-sheet-1440\*, nina-sheet-1100, nina-spell-card-1440, nettle-inventory-1440,
nettle-inventory-after-drag-menu (refusal + menu), nettle-after-equip-hover (equip + item card),
dottie-inventory-1100, real-roman-sheet-1440, real-roman-sheet-1100-down, real-dottie-inventory-1100, equip-0..4.

## Not done

- No two-seat play in the real game: the server's `/api/gear` route and the `equip` cue were not there yet.
- The pick-up of a staff in the equip cue rises high above the hand for a moment (the same carry as pick_up).

## Round 2: the level-up, the rests, the spells and the turn bar

### What is built

- **Turn bar** (`web/js/ui/attacks.js`, `turnbar.js`, new `turnbar-attacks.js`, `turns.js`): the entries in their
  groups (Weapons, Cantrips, Spells, Features), each with "Bonus" / "Free" when it is not the action, a spell's
  "Level 1 · 2 slots", a feature's "2 uses left"; spent ones greyed and struck through with the reason on hover
  ("Action used", "Bonus action used", "None left"); the action and the bonus action as two pips; the chosen spell
  that two slot levels can cast shows "Slot 1st 2nd". An entry aimed at a friend (a heal or a buff) is used by a
  click on a friend; one aimed at the hero is used by its own click (`controls.onUse`). Hover and cursor read the
  aim (`hover-text.js` "Bless on Nina", `cursors.js`: a foe stays "attack" after the action when a bonus entry is
  chosen).
- **Roll card** (`roll-text.js`, `dice.js`): the save line, SAVED / FAILED, half damage, the feature notes.
- **Level-up** (`web/js/ui/heroes/levelup.js` the queue, `levelup-card.js` the card, `picker.js` + `picks.js` the
  generic picker): the player shows the card 600 ms after the `level_up` cue starts (`play/player.js`); one card a
  level in turn; a card with nothing to choose goes after 4.5 s + 0.9 s a line, or at Continue; my hero's card asks
  the picks (count or points) and sends `level`; another's says "Sam chooses the new picks on the sheet."; the
  sheet's head has a glowing "Level up" while my hero's picks wait (opens the picks only). The buttons stay at the
  card's foot while long picks scroll.
- **Board** (`web/js/board/figures/cue-level.js`, `level-looks.js`): a pillar of golden light (an additive tube,
  bright at the edges and foot, 2 s, with motes and a lamp) and the figure swelling to 1.25 for 0.9 s (`f.swell` in
  `figure.js`). `cue-feature.js`: the feature cue (light and the name in gold; `numbers.js` kind "word").
- **Rests** (`rest.js` pure, `rest-note.js`, `sheet-rest.js`): "Short rest" / "Long rest" in the game menu
  (`views.js`, `game-menu.js`, `page-menus.js`) and at the sheet's top; while resting a note under the zone's name on
  every screen (`#restNote`) and on every sheet; short: "Spend a Hit Die (d10 + 2)" with "1 of 1 left"; long: the
  prepared-spell picker (up to `can_prepare`, the prepared and the known spells) and "Prepare these". None in a fight.
- `index.html`: `#restNote`, `#levelUp`, `heroes-turn.css`, `heroes-level.css`.

### Decisions

- Self-aimed entries act at once on their click (the old game's `abilities.js`: "A click casts a self ability at
  once").
- A save's verdict is coloured from the caster's side, as an attack's is from the attacker's.
- Spend a Hit Die is offered whenever a die is left, even at full hit points (the book does not forbid it; the
  server judges).
- The level-up card is not modal: the board stays clickable round it (as the old game's card).
- The two rests are offered whenever the screen plays a seat out of a fight; the server says where.

### Dev pages

- `web/dev/heroes-play.html` (+ `heroes-play.js`, fake server `hero-play-server.js`, fixtures
  `fixtures/hero-play.js`): `?turn=roman|dottie-ironmuffin|nina&used=action|bonus|both`, `roll=0..3`,
  `level=0..2|all`, `picks=1`, `rest=short|long`, `hero=<id>&view=sheet|inventory`, `panel=0`. A panel of buttons
  does the same. `window.playDev`.
- `web/dev/figures.html`: "level_up" and "feature" buttons.

### Screens (recordings/heroes-page/, r2-\*)

turn-roman-1440, turn-dottie-used-1100, turn-roman-slots-1100, level-dottie-picks-1440, level-roman-picks-1100,
level-nina-sam-1440, sheet-roman-levelup-1440, sheet-dottie-short-1100, sheet-roman-long-1440,
restnote-save-half-1100, pillar-roman-close, pillar-nina-row, feature-roman-close, real-gamemenu-1440,
real-rest-refused-1440, real-sheet-roman-1100.

### Not done

- In the real game (2026-11-16 02:30) the server had no `rest`, `hit_die`, `prepare`, `level` routes yet
  ("There is nothing here."), no `spellcasting`, no `pending`, no `bonus_used`, no save beats: the level-up, the
  rests and the save card were seen only on the dev page. The real turn bar entries (`group`, `cost`, `aim`,
  `level`, `left`) matched the page's reading.
- No fight was played in the real game this round (the act's first foes are far from the start).

## Round 3: the page joined to the real server (two seats, 2026-11-16)

Played on the real game (`tools/playthrough/server.sh heroes-p1`, `heroes-p3`), host and guest screens on the test machine,
commands on the page (clicks on the turn bar and on figures, keys C and I, the game menu, the sheet's buttons, the
inventory's menu and a drag), screenshots in `recordings/heroes-play/` (p1-_, p3-_).

### Page faults found and fixed

- **The board stopped at Begin** ("no slot "body" on a figure"): the server puts worn armour in `wears.body`, the
  board's figures knew only right, left, head, back, belt. `designs.js` `heldList` leaves the body out (the model is
  the armour). Test: figures-designs.
- **cues.json had `level_up` and `rest` twice** (JSON keeps the last): one of each kept; a test now fails on any name
  listed twice (figures-cue-names).
- **Sheet attack rows**: every spell row said "+5 to hit", a save spell and Magic Missile too, and a buff or a heal
  showed an empty damage box. The first box now reads the spell's roll (`spell-words.js` rollBox: "+5 to hit",
  "DC 13 save", "Sure hit", none for a heal or a buff), the second says "healing" for a heal and goes when empty.
- **Sheet spells block**: `play: false` dimmed and tagged "not in play yet" (the features' tag), "Concentration",
  "always prepared (Magic Initiate | Wood elf | class feature)", a species' or feat's cantrip "from ...", free casts
  ("1 free cast left", "no free cast left (1 a long rest)"), "Concentrating on Bless", `changes` "long" | "one" |
  "level" in words, and the prepared count leaves out the always-prepared spells ("4 of 4"). `spell-words.js`.
- **Marks** (`effect-marks.js`): figure.effects, concentrating and inspired as small marks on the party card and in
  the hero window's head (hover: "Bless, from Nina", "Concentrating on Bless", "Bardic Inspiration: a d6 ..."), and
  a third line in the board's hover label for any figure, foes too (my own hero's label now shows when it carries
  a mark). Bane, Hunter's Mark and Guiding Bolt's glow are red marks; Concentration violet.
- **Turn bar spells**: "bless Level 1 · 3 slots" for 2 slots and a free cast. The note now reads the server's
  `slots` and `free`: "Level 1 · 2 slots · 1 free", "Level 2 · 1 free cast", "none left"; the slot choice offers
  "Free" first when a free cast is left (the server's default; `slot` is sent only for a chosen slot level,
  `attacks.js` slotOfBody). After a slot this turn (`fight.slotted`, when the server sends it) a slotted spell is
  greyed "A spell slot was used this turn" (the book's one slot a turn).
- **Roll card**: Magic Missile (what "damage") said SUCCESS; a heal said SUCCESS with no amount. Now SURE HIT, HEALED
  and "9 hit points back"; a spell cast with a slot says "With a 1st-level spell slot"; the server's
  `ability_name` is read; a Concentration save is KEPT (good) or LOST (bad) with "Bless ends".
- **Level-up picker**: rebuilt everything on each click (scroll and focus lost). It is built once now and a click
  changes only its cards' state. Options the server marks "(not in play yet)" are dimmed and tagged, the words
  taken out of their text (they were cut off by the ellipsis).
- **Long rest picker**: offered the always-prepared spells (the server refuses them: "it does not take a place")
  and allowed fewer than the count (the server asks exactly `can_prepare`). Now: always-prepared left out, exactly
  the count, "one may be swapped" for a paladin or ranger, and a bard's sheet says "A bard changes a prepared spell
  only when gaining a level, not at a rest." An unfinished choice is kept across new snapshots until the rest ends.
- **Rest notes**: the rest beat's `notes` (Arcane Recovery) were not shown. A state beat's notes are calm notes at
  the top of every screen (`player.js` note).
- **Skill rows**: the "Expertise" tag cut the skill's name ("Perc..."): the tag reads "×2" (the hover says
  expertise).

### Decisions (round 3)

- The free cast is the bar's first choice for a spell that has one (the server's default with no `slot`).
- Spells are cast from the turn bar in a fight only: outside a fight the page has no bar (Bless before a fight was
  cast over HTTP in play to see the marks).
- A cantrip from a species or a feat says where it is from but is never "always prepared" (cantrips are known).

## Round 4: the martials' game, the casters at levels 3 and 4, casting from the sheet (2026-11-16)

Played on the real game, host and guest screens on the test machine (`tools/eye.mjs`), every step on the page (keys C, I,
Esc; clicks on the bar, on figures, on the sheet's buttons and on the level-up cards; real drags by the browser's
own input, CDP `Input.setInterceptDrags`, not synthetic events). Walks to reach a place went over HTTP. Runs
(`recordings/wiring/`): heroes-q1 (Dottie and Nettle from the lobby, the fight with Nib and Gorp, level 2),
heroes-q2 (q1's save with Nib and Gorp put back, Dottie hurt, difficulty standard: the level 2 fight), heroes-q3 (the
lobby with Sister Marigold and Vex), heroes-q4 (q3's save with five pages and snoozeberry-peak known: the server's
own level-ups to 2, 3 and 4), heroes-q5 (q4's save with `rested` false and Vex hurt: casting from the sheet, the
long rest, the level 4 fight). Shots: `recordings/heroes-play/q1-*`, `q2-*`, `q4-*`, `q5-*`.

### Seen working

- Both sheets and inventories (Dottie, Nettle; Marigold and Vex at 4), 1440x900 and 1100x700.
- A real drag of the dagger from the bag to the left hand in the fight; the other screen's party card and model
  show it (q1-05, q1-06). The pie from the hand to the bag (the free interaction, q2-07); the flail into the right
  hand after that costs the action (q2-09); chain mail to the bag refused in the server's words (q2-08); Vex's
  shield into the bag costs the action, AC 19 to 17, the longsword then two-handed 1d10+4 (q5-10).
- Vex's note on the roll card (q1-07), Sneak Attack (q1-08, q2-14), Savage Attacker (q1-10), the off-hand dagger
  (q1-08), the thrown javelin: it flies, lies on Gorp's square with the pie, is picked up by two clicks (pie, then
  javelin) and is back in the bag (q1-11, q1-14, q1-15); the bag's count "Javelin x6" (q5-10).
- Level 2 on both screens; Action Surge from the bar (q2-11), Second Wind from the bar (q2-13), Cunning Action's
  Dash taken by a walk past the movement, then struck through (q2-04).
- Level 3 (subclass line) and 4 (the points picker) from the server's own level-ups on a saved game edited in the
  run's saves folder (q4-01 to q4-07).
- Casting outside a fight from the sheet (new): Second Wind "Use" (q2-01: roll card and heal on both screens),
  Bless "Cast" with the slot choice and "On whom?" (q4-09, q4-10: the marks on both screens), Healing Word on the
  hurt Vex with Disciple of Life (q5-01, q5-02), Lay on Hands "On whom?" (q5-12).
- The long rest's unfinished prepared-spell choice survives closing and opening the sheet, then "Prepare these"
  (q5-03, q5-04).

### Page faults found and fixed

- **The sheet's equipment rows ran out of their column** (a pie's long first line): `.sh-slots` is
  `minmax(0, 1fr)`, `.sh-slot` `min-width: 0`.
- **No Cunning Action on the bar**: the server does the Dash by a walk past the movement; the bar now has a
  "Cunning Action: Dash · Bonus · +6 squares" chip among the features, struck through when the bonus action is
  used (`turns.js` `dash`, `turnbar-attacks.js`). Test: turns.
- **The bar's spells in one lump**, each "Level 1 · 7 slots": now grouped as the old game's bar was: Weapons,
  Cantrips, "Level 1 · 4 slots", "Level 2 · 3 slots", Features; a spell says only its free casts, the full note on
  hover (`bar-groups.js`); smaller at 1200 px wide or 760 high and less; capital first letters. Tests: bar-groups.
- **Lay on Hands "20 uses left" and twenty pips**: "20 hit points left" on the bar, "20 of 20 hit points" in words
  on the sheet (`attacks.js` POOLS, `parts.js` usesLine). Tests: bar-groups, heroes-uses.
- **The title's tagline was cut** at 1100 px: heroes.css's global `.tag` (nowrap, capitals) reached it; title.css.
- **A cue's `notes` were not shown** (the first turn's initiative notes): calm notes at the top, as a state beat's
  (`player.js`). Test: player.
- **A hit for 0 said "0 damage"**: "No damage" (the server's note says why). Test: roll-text.

### Built: Cast and Use outside a fight

`cast.js` (pure: which entries, the party as targets, the body) and `sheet-cast.js` (the buttons and the box). A
spell or feature from `figure.attacks` whose roll is heal or buff and aim friend or self gets "Cast" (spell) or
"Use" (feature) on its row, for the hero's own player, never in a fight. Self and one way to cast: sent at once.
Else a box under the row: "Cast with Free 1st 2nd" when several, "On whom?" with the party's heroes (name, hit
points), Cancel. POST /api/attack {seat, attack, target, slot?}; a refusal in the window's line and a toast in the
server's words; when taken, the window closes so the roll card and the heal play in view. Test: heroes-cast.

### Decisions (round 4)

- Action Surge and Steady Aim are never offered outside a fight (they act on the hero's turn).
- From the sheet a spell goes to one hero (Bless and Aid may take three by the book; fewer is allowed); the
  several-target picker is not built.
- The window closes after a cast the server took (the roll card was hidden behind it).
- Levels 3 and 4 were checked on the real server by a saved game edited in the run's own saves folder (`pages` five
  long, `known` with snoozeberry-peak), not on the dev page.
- Files split by feature: `hud-corner.css` (from hud.css), `heroes-cards.css` (from heroes.css),
  `heroes-spells.css` (from heroes-gear.css), `heroes-rest.css` (from heroes-level.css), `menu-keys.test.mjs` and
  `menus-setup.mjs` (from menus.test.mjs); the links are in index.html and the dev pages that use them.

### Still wrong or not done

- At 1100x700 the slot choice on the bar can add a row, and the bar then covers the foes' plates (the fight camera
  fits only when a turn begins).
- The pie shows the purse icon and the arrows the bow icon; no several-target picker from the sheet.

### Server faults seen in play

- **The off-hand extra attack with the same weapon is offered.** Nettle (shortsword right, dagger left) attacked
  with the shortsword; the bar's `figure.attacks` still had `shortsword-offhand`, and the page chose it first.
  `POST /api/attack {"seat": 2, "target": "nib", "attack": "shortsword-offhand"}` -> 409 "The shortsword must be in
  Nettle Quickpocket's other hand for the extra attack." The book (Light): the extra attack is "with a different
  Light weapon"; the entry should not be offered for the weapon of the main hand.
- **"with a spellbook" for a cleric and a paladin**: the level-up pick "More prepared spells" says "You prepare more
  spells; with a spellbook, from the book (new ones too)." to Marigold and Vex (`game/rules/spell_picks.py`). Only
  a wizard has a spellbook.
- **Second Wind refused at full hit points**: `POST /api/attack {"seat": 1, "attack": "second-wind", "target":
"dottie-ironmuffin"}` -> 409 "Dottie Ironmuffin is not hurt." The book does not forbid it (it would heal
  nothing); harmless, noted only.
- **Second Wind, Channel Divinity "back after a short rest"**: the book gives one back on a short rest, all on a long.
- **The DM's words after Bless on Vex alone**: Folio says "I feel blessed!" (q4-10, guest). The DM's line names an
  effect the board did not give Folio.

## Cones and cubes (Burning Hands, Thunderwave): the page

Built against docs/heroes.md section 8 with fixtures, while the server side was built at the same time.

- `web/js/ui/area-preview.js` (pure): `previewArea(found, attack)` gives the chosen shape spell's cells for the
  pointed foe (cone `#ff8a3d` warm, cube `#7cc6ff` cold), `outOfReach`, `shapeWords` ("15-ft cone"), `flashOf(beat)`.
- `web/js/board/area-mark.js`: `board.setArea(cells | null, colour)` and `board.flashArea(cells, colour)`: a soft
  fill with a bright edge round the outside of the set, at the marks' draw order (under the figures). Two layers;
  the preview hides while a flash shows, so they never fight. The flash holds 900 ms and fades over 600 ms.
- The preview is set from the hover label's text callback (`web/js/main.js`), which knows the pointed thing and the
  chosen attack; it is checked again every 300 ms, so a passed turn, an ended fight or a spent spell clears it;
  the pointer leaving the board clears it (`board-view.js` hoverAt(null)).
- The flash: `web/js/ui/board-cue.js` playCue, from `view.cue`. The cue carries no shape kind, so the flash is a
  pale gold (`AREA_COLOURS.flash`); a `shape` on the cue would be used if the server adds one.
- A foe out of reach: hint "Out of reach of Burning Hands" and the barred cursor (my choice: the sword would
  promise a click the server refuses). A foe in reach keeps "Attack Nib".
- The board's own animations have no speed setting, so the flash is fixed time.
- Dev page: `/dev/board.html?zone=thimblewick&area=N19,O18,O19&shape=cone`, `window.area("E10,F10", "cube")`,
  `window.area("H10", "flash")`. Shots in `recordings/cones/`.
- Not checked: a real cast with two seats (the server side was not there yet); the cells over the well's shaft
  show as a flat tint over the hole, as the hover square would.

## Spellbook (docs/action-panel.md sections 5.3 and 5.4, 2026-11-18)

### What is built

- **The window**: a third view of the hero windows, `view: "spellbook"`: `heroes.open(heroId, "spellbook")`, key K
  (`core/keymap.js` "spellbook", listed in Settings > Keys), the head's "Spellbook (K)" (only for a caster), and the
  sheet's "Open spellbook (K)" in its Spells head. K for a hero with no `spellcasting` opens nothing and says
  "<Name> casts no spells." as a toast; while a window is open K switches to the book or closes it, as C and I do.
- `web/js/ui/heroes/spellbook.js` (pure): `bookView(state, heroId, meId)` gives the head (ability, DC, attack,
  concentrating), the hint, a read-only line, and the shelves: Cantrips (at will), Level N (its slot diamonds, "2 of 3
  slots"), Not prepared (`known`, with `changes` in words). Each spell: `act` "choose" | "use" | "ask" | null, `why`,
  `tag` ("not in play yet" | "not prepared"). `bookCard(spell, sheet)`: the sheet's `spellCard`, the panel entry's
  numbers (roll, save, damage, maths, area, what is left) before the spell's words, and the hint or the reason.
- `spellbook-view.js` (DOM): each spell is the panel's own tile (`panel-tiles.js` `tileNode`, now exported) with its
  name under it; hover: the window's card. `book-hooks.js` joins the book to the panel in `main.js`.
- CSS: `heroes-spellbook.css`; the tile rules of `panel-tiles.css` now read `:is(#turnbar, .sb-book) .tile`.
- **The corner** (5.4): `#logBtn`, `#muteBtn`, `#menuBtn` are 44 px bronze discs with End turn's gold rim
  (`hud-corner.css`), a game-icons.net glyph through a CSS mask (`UI_ICONS` story `scroll-quill`, sound `lyre`, menu
  `visored-helm`; `hud.js` `paintCorner`), the tooltip from `data-tip` (styled, under the button). Sound off: the lyre
  dimmed under a red stroke; its tip says "Sound is off" / "Sound is on". `log.css` and `hover.css` make room for the
  bigger buttons. Tests: `hud-corner`, `hud-sound`.

### For the next agent (the right click, choosing)

- Open the book from a menu row: `heroes.open(heroId, "spellbook")` (main.js `heroes`). A hero with no spells: the
  same call toasts and opens nothing.
- The hooks: `makeHeroWindows({..., onChoose(heroId, item), onUse(seat, item)})`. main.js gives them through
  `makeBookHooks({choice, latest, picker, repaint, close, use})`: onChoose is `choice.pick(heroId, item.id)`, the
  window closes, the composer's picker moves to that hero's seat when I play several, the panel is painted again;
  onUse is `controls.onUse(seat, item)` (the window closes after). `item` is `ui/attacks.js` `attackItems` entry.
  When 5.1 lands (no fallback in `chooseAttack`), the book needs no change: it calls `pick` like a tile click.
- The book does not yet show which entry is chosen (no gold ring in the book), and does not offer the slot level
  (the panel's chooser under the chosen tile does).

### Decisions

- A spell the snapshot has no panel entry for (`figure.attacks`) reads "not in play yet", like `play: false`.
- Outside a fight a heal or a buff opens the sheet's "On whom?" box under its shelf (`sheet-cast.js` reused, not
  copied); anything else aimed at a foe is chosen (a blow with it starts a fight, as from its tile); a spell aimed at
  the hero itself that is not a heal or buff is cast at once. In a fight: self at once, the rest chosen.
- Anyone else's book is read only: no dimming for the fight, the hint and every card say "Only Sam casts Nina's
  spells." (the seat's `owner_name`).
- The book repaints with the fight (whose turn, what is spent), not only with the sheet.
- The corner's tooltips are the styled `data-tip`, the `title` attributes are gone (two tooltips would show); the
  aria-labels are as they were.
- Glyphs: scroll-quill (reads as a scroll and quill at 24 px; the open book was too close to the spellbook),
  lyre (the horn was thin at 24 px), visored-helm.

### Seen on screen (recordings/spellbook/, port 8812, screens on the test machine)

Run 1 (a new game, Roman + Dottie for the host, Nina for the guest): 02 K opens Roman's book; 03 Magic Missile's
card; 04 Fire Bolt chosen from the book, the window closed, the gold ring on the panel; 05 the sheet's "Open
spellbook (K)"; 06 the "On whom?" box for Longstrider; 07 Longstrider cast from the book (mark on the party card);
08 the guest reads Roman's book (read only, its card says so, a click does nothing); 09 and 10 the host casts Mage
Armor from the book while the guest's book of Roman is open and repaints (slot and badge); 11 K on Dottie: the toast;
12 to 16 the corner at rest, hovered (each tip), the sound off and on (3x); 17 and 18 at 1280x720.
Run 2 (the cones-lead1 save with a fight, Pyrrick and Nina against Gorp): 20 Pyrrick's book with the action used;
21 the guest reads it; 22 Nina's own book on her turn; 23 Vicious Mockery chosen from her book (gold ring); 25 cast
on Gorp by a click on the board (`attack {seat: 2, target: gorp, attack: vicious-mockery}` ok); 24 and 26 the host
reads Nina's book; 27 the reel and the corner at 1280x720; 28 Pyrrick's book on Nina's turn ("Nina's turn.").
