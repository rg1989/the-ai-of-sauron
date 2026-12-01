# The action panel (the hero's bar at the foot of the play screen)

The owner, 2026-11-17, with a screenshot of Baldur's Gate 3's hotbar: "The action bar looks nothing like it should.
The idea was to draw inspiration from games like Baldur's Gate, where the menu clearly shows basically all of your
spells, and they're only enabled if you have not used your action yet ... it's really easy to know what you have
left to do in your turn ... [ours is] just buttons with no icons, with no tooltip on a hover that displays damage or
like calculations, or how attacks are done. There is no separation between movement and attacks and anything else.
I want to have a basic panel like Baldur's Gate, not a copy of it, but design-wise the same approach, and in
addition the ability to respond in text in any way I choose, as well as a couple preselected options as selectable
variants for choices." His screenshot shows: the hero's portrait and health at the left, the icons grouped (common
moves, class, items) with a label under each group, what is spent greyed, the action / bonus action / slot
indicators above, and the big End turn (hourglass) at the right.

His choices the same day: icons from **game-icons.net** (CC BY 3.0, credit line in `docs/CREDITS.md`; his yes:
"Free icon pack (Recommended)"); **the DM suggests the ready replies**; **Dash, Dodge, Disengage, Hide, Help and
Shove become real, rule-checked moves**; **outside a fight the same panel shows, calmer** (no action pips, no
movement, no End turn).

This replaces the turn bar's text buttons (`web/js/ui/turnbar.js`, `turnbar-attacks.js`, `bar-groups.js`) and wraps
the composer. The initiative strip at the top stays as it is.

## 1. What the screen shows

```
                         ┌ ready replies: [Ask Nib where the pie went] [Draw my sword] [Back away slowly] ┐
┌──────────┬───────────────────────────────────────────────────────────────────────────┬──────────┐
│          │ ● Action  ▲ Bonus   ▰▰▰▰▰▱▱ 5/7 squares   Lv1 ◆◆◇  Lv2 ◆   [Dodging]       │          │
│ portrait │ ┌──────────┐┃┌────────┐┃┌────────┐┃┌──────────────┐┃┌──────────┐           │  ⌛       │
│  Roman   │ │ ▣ ▣ ▣    │┃│ ▣ ▣    │┃│ ▣ ▣ ▣  │┃│ ▣ ▣ ▣ ▣      │┃│ ▣ ▣      │           │ End turn │
│ ▰▰▰▱ 9/12│ │ ▣ ▣ ▣    │┃│ ▣      │┃│ ▣      │┃│ ▣ ▣          │┃│ ▣        │           │          │
│ AC 15    │ └──────────┘┃└────────┘┃└────────┘┃└──────────────┘┃└──────────┘           │          │
│          │   Common     Weapons    Cantrips   Level 1 · 2 slots  Features              │          │
├──────────┴───────────────────────────────────────────────────────────────────────────┴──────────┤
│ [Roman ▾]  What do you do? ______________________________________________  [mic]  [Send]        │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Left: the hero.** The current hero's portrait (`portraitOf`, a HUD picture, never on the board), name, a health
  bar with `hp / max_hp`, AC, and its marks (Dodging, Hidden, Disengaged, Concentrating on X) as small chips. In a
  fight it is the hero whose turn it is when that is mine; otherwise my selected seat's hero (the composer's picker).
  A click on the portrait opens the hero's sheet (`ui/heroes/hero-window.js`).
- **Top row: what is left this turn** (fight only, on my turn). Action: a green disc, hollow once used. Bonus action:
  an orange triangle, hollow once used. Movement: a bar of squares, `move_left / speed`. Spell slots: per level, one
  blue diamond per slot, hollow when spent. When the pointer rests on a tile, the resources it would spend glow (the
  action disc for an action, the triangle for a bonus, the slot diamond of the chosen level), so the player sees
  what a click costs.
- **Middle: every entry as an icon tile**, in groups side by side, a thin divider between groups and the group's
  name under it: **Common** (Dash, Dodge, Disengage, Hide, Help, Shove; a rogue's Cunning Action versions), **Weapons**,
  **Cantrips**, **Level 1**, **Level 2** (the head says the slots left: "2 slots", "no slot left"), **Features**.
  Tiles flow in two rows inside each group. Outside a fight the Common group is not shown.
- **A tile**: a 48 px square, a dark bronze frame, the game-icons.net glyph in the colour of its kind (spells by school,
  weapons steel, features gold, common moves parchment), a cost mark in a corner (green disc action, orange triangle
  bonus, white star free), a number badge for uses or slots left. **Spent**: greyed and desaturated, the reason in its
  tooltip ("Action used", "None left", "A spell slot was used this turn"). **Chosen** (the entry a click on a figure
  will use): a gold ring. An entry aimed at the hero itself is used by its own click; one aimed at a foe or friend is
  chosen, then a click on the figure uses it (as today: `ui/attacks.js`). A spell more than one slot level can cast
  shows the slot levels to pick under the tile once chosen (as today).
- **The tooltip** (a styled card, not a `title`): the name; the cost and kind ("Action · Melee weapon · reach 1
  square", "Bonus action · Spell, level 1 · range 24 squares"); the roll: "To hit +5 (Strength +3, proficiency +2)" or
  "Dexterity save, DC 13"; the damage: "1d8+3 slashing (4 to 11)", "Heals 1d10+2"; the area for a cone or a cube;
  then the entry's own words (`about`: what it does, by the book, one or two sentences); then what is left ("2 uses
  left", "Level 1 · 2 slots · 1 free"); then, for a spent one, why. Numbers come from the snapshot, never computed by
  the page.
- **Right: End turn**, a big round hourglass button, only on my turn in a fight, always enabled (the server decides,
  as today: the "asks once a turn" rule of `turnbar.js` stays).
- **Not my turn in a fight**: the panel shows my hero dimmed with "Gorp's turn" over the tiles; tiles cannot be
  clicked; tooltips still open. Watching (no seat): no panel, only the strip.
- **Bottom: the composer** as today (picker, text box, mic, Send), always there.
- **Above: the ready replies**: the DM's 2 to 4 short suggestions as pill buttons. A click sends it at once as my
  selected hero's words (`composer.say`), exactly like typing it and pressing Send. Disabled while the floor is
  closed, and in a fight when it is not my turn. Gone when the snapshot's list is empty.

## 2. The snapshot (server: what changes in `docs/contracts.md` section 2)

**Each entry of a hero's `attacks`** gains, beside what it has:

```json
{"id": "longsword", "name": "Longsword", "group": "weapon", "cost": "action", "kind": "melee", "reach": 1,
 "range": 0, "aim": "foe", "left": null,
 "to_hit": 5, "damage": "1d8+3", "type": "slashing",
 "save": null,
 "math": {"to_hit": [["Strength", 3], ["Proficiency", 2]], "damage": [["1d8", null], ["Strength", 3]]},
 "about": "Versatile (1d10 in two hands). Mastery Sap: a hit gives the target disadvantage on its next attack."}
```

- `to_hit`: the attack roll's bonus, or null for an entry with no attack roll. `damage`: the dice the hero's sheet
  shows ("1d8+3", "3 x 1d4+1" for darts, "" for none; a heal's healing). `type`: the damage type or "".
- `save`: `{"ability": "dex", "dc": 13}` for an entry the target saves against, else null.
- `math`: the parts of `to_hit` and `damage` as `[label, number | null]` pairs, in the order the book adds them (a
  dice part has null). Only parts the server really adds; may be `{}` for an entry with no numbers.
- `about`: one or two plain sentences of what it does: a spell's `text`, a weapon's properties and mastery, a
  feature's words, a common move's rule as below. Never empty.

**The common moves** are entries of `attacks` too, in fight only, `group: "common"`, `kind: "move"`, the same fields:

| id | name | cost | aim | rule (SRD 5.2.1) |
|---|---|---|---|---|
| `dash` | Dash | action | self | movement left grows by the hero's speed this turn |
| `disengage` | Disengage | action | self | the hero's walk provokes no opportunity attack for the rest of the turn |
| `dodge` | Dodge | action | self | until the start of its next turn: attack rolls against it have disadvantage, its Dexterity saves advantage |
| `hide` | Hide | action | self | only while no standing foe can see it; Dexterity (Stealth) check DC 15 (a roll beat); on success Hidden |
| `help` | Help | action | foe | a foe within 1 square: the next attack roll an ally of the helper makes against it has advantage; ends at the start of the helper's next turn |
| `shove` | Shove | action | foe | a foe within 1 square makes a Strength or Dexterity save (its better one) against DC 8 + the hero's Strength modifier + proficiency; on a failure it is pushed 1 square straight away from the hero when that square is free |
| `cunning-dash`, `cunning-disengage`, `cunning-hide` | Cunning Action: Dash / Disengage / Hide | bonus | self | a rogue with Cunning Action; the same as above for the bonus action |

- **Hidden** (a mark): attack rolls against the hero have disadvantage; its next attack roll has advantage and ends
  Hidden; casting a spell ends it; a foe that can see its square at the start of that foe's turn finds it (it ends).
  Creatures' tactics (`game/rules/tactics.py`) do not choose a Hidden hero as a target while another is there.
- **Opportunity attacks** (new, so that Disengage means something): a standing foe that a hero walks out of reach of
  (from beside it to not beside it, along the walk's path) makes one melee attack against it at that moment, by code,
  with a roll beat and a hit cue, once per round per foe (its reaction comes back at the start of its own turn). Not
  after Disengage. A hero who drops to 0 stops on that square. Heroes do not make opportunity attacks yet.
- **Marks**: every figure gains `marks`: a list of `"dodging"`, `"disengaged"`, `"hidden"`, `"helped"` (a foe some
  hero's Help is on), `[]` for none. Outside a fight always `[]`.
- **Fight state**: what the moves need lives in `Fight` (who dodges, who is disengaged, hidden, helped by whom, who
  has used a reaction); saved with the game; an old save loads with all empty.
- **Commands**: the moves go through `POST /api/attack` like any entry (`{seat, target, attack: "dodge"}`, the target
  the hero itself for a `self` one). Refusals in words, 409: "Roman has already used the action this turn.", "A foe
  can see Roman: nowhere to hide.", "Nib is not beside Roman.", "Only in a fight.".
- **The DM** gets a new act `{"act": "move", "who": <hero>, "move": "dodge" | ..., "target"?: <figure>}`, the same
  rule code, only for the acting hero whose player said it ("I dodge", "I hide behind the cart"). The prompt lists
  the moves.
- Cunning Action's old walk-past-the-movement Dash stays as the server does it today.

**Ready replies**: the snapshot gains top-level `"replies": ["Ask Nib where the pie went", "Draw my sword", "Back
away slowly"]`: 0 to 4 short lines, each something any hero of the party could say or do, in the first person or as
a short imperative, at most 60 characters. They come from the DM's last reply (section 5 gains `"replies": [...]`,
optional, the prompt asks for 2 to 4 that fit the moment and the board); each is checked by the narration lint like
a line (a reply naming someone or something the board cannot show is dropped, never repaired, never voiced). A new
DM reply replaces the list; a reply with none empties it; a fight's start and every turn change in a fight empty it
too (a creature's turn by code gives none). Saved with the game; an old save loads `[]`.

## 3. The page (screen: files)

- `web/js/ui/panel.js`: the panel's frame (hero, economy row, groups, End turn), replacing `turnbar.js`'s bar part;
  `panel-tiles.js` the tiles and the slot chooser; `panel-tip.js` the tooltip card; `replies.js` the ready replies;
  `icons.js` the map from an entry to its icon and colour. One feature per file, each under 300 lines.
- `turns.js` keeps the pure view (extended: the hero part, the marks, outside a fight my seat's hero with its
  entries and no economy). `bar-groups.js` gains the Common group first.
- **Icons**: the needed SVGs from game-icons.net copied into `web/icons/gi/<name>.svg` (committed; small), the full
  pack kept as it came in `art/vendor/game-icons/` with its licence. `icons.js` maps by entry id first (every spell of
  `content/rules/spells.json`, every feature, every common move), then by the weapon's `use`. A node test fails when
  any spell id, feature id or weapon use has no icon file. A tile shows the SVG tinted with CSS `mask-image`.
- `docs/CREDITS.md` gains a "UI icons (CC BY 3.0)" row: game-icons.net, its authors (Lorc, Delapouite and the others
  named on the site), the licence link, and the owner's yes with the date.
- The old project's bar (`archive/old-project/code/web/js/play/action-bar.js`, `css/play/action-row.css`) is the model
  for the frame and its feel; its painted `web/icons/*.jpg` stay for the menus.

## 4. The turn reel (replaces the initiative strip's name chips)

The owner, 2026-11-17: "show the small circle with the icon or image of the portrait of the unit. Each by its turn
... all the same size, and the current turn will be highlighted". Then: "I don't need round numbers. Simply show the
order of the turns each circle with character portrait should be connected with a straight line of the next one and
... the indicator that shows like who is playing now should not move instead the portraits would move one step to
the left each time a turn is made ... [the one before] grayed out and we show up to two steps prior ... a bit more
transparent ... and then disappears ... show the full round from the current turn location ... another two after ...
more and more transparent ... centered properly." And: a skill that makes a foe miss its turn throws it further down
the queue, so the queue must follow the fight.

- `web/js/ui/initiative.js`, `web/css/initiative.css`. A round face per fighter, all one size, joined by a line. A
  fixed gold frame at the middle of the screen holds the current one, its name under it; any other face shows its
  name on hover. No round is named.
- Left: the two who really had the turn before (this screen remembers them; a new fight forgets), greyed, the older
  fainter. Right: everyone still to act in a full round, then two of the round after, fading. A fighter gone from the
  board is not in the queue; a hero who is down is greyed. Each turn the reel slides one step left.
- The queue is `fight.order` from the snapshot, read anew every turn, so a fighter the server moves down the order
  moves on the reel.
- Faces: a hero's portrait (`art/portraits/`), anyone else's painted face of its model, `art/faces/<model>.jpg` (the
  old game's, copied in). A HUD picture only, never on the board. A figure with no face (Forewoman Gilda) shows its
  first letter on the disc.

## 5. Round 2: choosing, the targeting cursor, right-click, the spellbook, attacks for weapons

The owner, 2026-11-18 (his words in full: `docs/feedback/2026-11-18-choosing-and-right-click.md`), with Baldur's
Gate 3 as the model again. His four answers the same day: **Steal and Examine: the DM runs them**; **a plain left
click keeps its default action** (talk to a person, strike a foe); **the common moves are always shown**; **the
weapon in the hand changes by itself with each attack, and a spell brings the staff back**.

### 5.1 Choosing an entry (replaces "the first usable one is chosen")

- Nothing is chosen until the player chooses. `chooseAttack` no longer falls back to the first usable entry.
- A left click on a usable tile that aims at somebody **chooses** it (gold ring). A left click on the chosen tile
  **lets go** of it. A click on another tile chooses that one. An entry aimed at the hero itself is still used by
  its own click, and a spent tile still does nothing.
- While an entry is chosen the pointer over the board is a **targeting cursor**: `cast` (a spell: a rune ring
  reticle) or `aim` (a weapon attack or a common move: a crosshair with a blade) over a figure the entry may be
  used on, `no` over one it may not (wrong side, a cone or cube that cannot reach, the hero itself for a foe
  entry), the same reticle dimmer over bare ground. Over the panel and the windows the cursor is the plain one.
- **Letting go**: a right click anywhere (board or page), Esc (before Esc opens the menu), a click on the chosen
  tile, using it (one use lets go: the next blow is chosen again; in a fight this keeps the action from being
  spent twice by habit), the end of my turn, the hero or the fight changing.
- A left click on **bare ground** while an entry is chosen does nothing but a soft toast "Choose a target, or
  right-click to let go." (never a walk by mistake). An area spell placed on the ground keeps its own flow
  (`ui/free-area.js`).
- With nothing chosen a left click is the **default action**, as today: a foe is struck with the weapon in the
  hand (the server's default attack), a person outside a fight starts the words to them, a thing is picked up, an
  exit asks, the ground walks. The cursor says which.

### 5.2 The right click

- The browser's own menu never opens on the play page: one `contextmenu` listener on the document prevents it
  (text boxes keep it: `input`, `textarea`).
- A right **drag** on the board still turns the camera. A right **click** (a press that did not move) first lets go
  of a chosen entry; with nothing chosen it opens **the game's menu** at the pointer for what is under it.
- One menu for every place (`ui/context-menu.js`, the look of the hero windows' item menu: dark bronze card, the
  thing's name as its head, rows with a small game-icons glyph, a dim row with its reason for what cannot be done
  now). A click on a row does it; a click elsewhere, a right click elsewhere, Esc or a new snapshot that removes
  the thing closes it. The rows are built by pure functions from the snapshot (`ui/menu-rows.js`), never decided by
  the page: a row sends the same command a click would, and the server answers.

| under the pointer | rows, in this order |
|---|---|
| a foe | **Attack** (the default blow) · **Attacks ▸** (one row per weapon attack: "Dagger Stab", "Throw Dagger", "Punch") · **Spells ▸** (the cantrips and spells aimed at a foe, with the level: "Fire Bolt", "Magic Missile · level 1"; several slot levels: the lowest, the others stay on the tile) · **Features ▸** · **Shove** · **Help** (in a fight) · **Steal** · **Examine** |
| a person or creature that is no foe | **Talk** (outside a fight) · the entries aimed at a friend when it is of the party (heals, buffs) · **Attack** and the weapon attacks (a blow starts a fight, as a left click on a foe does today; only when the server allows a blow on that side: else the rows are not there) · **Shove** · **Steal** · **Examine** |
| a hero of the party (not mine) | the entries aimed at a friend · **Open character sheet** · **Examine** |
| my own hero (board, panel portrait, party card) | the entries aimed at the hero itself that are usable · **Character sheet** · **Inventory** · **Spellbook** (a caster) |
| a thing on the ground | **Pick up** · **Examine** |
| a door, an exit, a set object | its default action (**Open**, **Go ...**, **Look**) · **Examine** |
| bare ground | **Walk here** (when walkable) |
| a weapon attack tile | **Use** (chooses it) · **Open inventory** |
| a spell tile | **Cast** (chooses it; the slot levels as rows when there is a choice) · **Open spellbook** |
| a feature or common move tile | **Use** · **Character sheet** |
| an item in the inventory | as today (Equip, Stow, Drop); the right click opens the same menu the left click opens |

- **Groups** (the owner, 2026-11-18, on the first menu's twelve rows: "instead of a huge list group the spells and
  attacks (physical) into dropdowns that open on hover to make the main menu more lean"): on a figure the weapon
  attacks, the spells and the features are each one row with a chevron; its rows open beside it when the pointer
  rests on it (or on a click), to the right, to the left when there is no room. A group with no row is not shown;
  a group with one row shows that row itself. A group whose rows are all dim for one reason is dim with that reason
  and still opens. The tile menus stay flat.
- A row for an entry does what choosing the tile and clicking the figure does (the same `POST /api/attack` body);
  a spent entry's row is dim with its reason ("Action used"). In a fight on another's turn every acting row is dim
  ("Gorp's turn"); Examine and the window rows still work.
- **Examine** sends the hero's words to the DM (`POST /api/say`), exactly as if typed: "I take a close look at
  Nib." (a thing: "I take a close look at the old well."). Dim while the floor is closed, and in a fight when it is
  not my turn.
- **Steal** is a rule in code (the owner, 2026-11-18, after a Steal that rolled, was narrated as a lifted page and
  gave nothing: "Yes, fix Steal"). `POST /api/steal {seat, target}`, and the DM's act `steal {who, from, item?}` for
  a player who types it; the same stagehand method for both.
  - Only outside a fight ("Not in a fight."), on a figure that is no hero and is standing, within 1 square (outside
    a fight the server walks the hero up beside it first, as a pick-up does).
  - What can be taken, in this order: a thing in its pack, a thing of its stock (what a person hands out: one of
    it), a thing in its hand that is no weapon and no shield. The act's `item` names one of them; with none named,
    the first. Nothing to take: refused before any roll, "Folio carries nothing to steal."
  - The roll: the hero's Dexterity (Sleight of Hand) check, a roll beat on every screen, against the target's
    passive Perception (10 + its Wisdom (Perception) bonus), or 15 for a figure with no such number.
  - Success: the thing goes into the hero's pack with the `give` cue; nobody noticed. Failure: nothing moves and
    the target has noticed. The server opens no fight by itself: the DM is told the outcome ("Roman steals the
    gooseberry pie from Maple, unnoticed." / "Maple catches Roman with a hand in her apron.") and narrates what the
    target does; it may only name the thing that was really taken.
  - The menu's row is dim in a fight and while the floor is closed. No pickpocket window in this round.
- Watching (no seat): the browser's menu is still off; the game's menu has only Examine-free rows (sheet of a hero).

### 5.3 The spellbook (a third hero window)

- `Spellbook` (key **K**, `core/keymap.js` "spellbook", listed in Settings > Keys) beside Character sheet (C) and
  Inventory (I): the same frame, a third button in its head; only a caster has it (for another hero the button is
  not there and K says "<Name> casts no spells." as a toast).
- It shows **every** spell of the hero as an icon tile with its name under it (the tiles and icons of the panel:
  `ui/icons.js`, the school's colour), in shelves: the head line (ability, save DC, spell attack, concentrating
  on), **Cantrips**, **Level 1** with its slot pips ("2 of 3 slots"), **Level 2** ..., then **Not prepared** (what
  the hero knows or could prepare and has not: dim, tagged, with when it may be changed) and "not in play yet"
  spells dim and tagged as on the sheet. Hover: the spell's card (the sheet's `spellCard`, plus the panel entry's
  numbers when it has one).
- **Casting from the book**, for the hero's own player: a click on a prepared spell that can be cast now chooses
  it exactly as its panel tile does (the window closes, the targeting cursor shows); one aimed at the hero itself
  is cast at once; outside a fight a heal or buff keeps the sheet's "On whom?" box. A spell that cannot be cast now
  is dim with its reason. Anyone else's book is read only.
- The character sheet keeps its Spells section and gains an **Open spellbook** button in it.

### 5.4 The top right buttons

`#logBtn`, `#muteBtn`, `#menuBtn` become the panel's own kind of button: a 44 px round dark bronze frame with the
gold rim of the End turn button, a game-icons.net glyph tinted parchment by CSS mask, a styled tooltip. The story
so far: an open book with a quill (or a scroll). Sound: a horn or lute, struck through while off. Menu: a helmet or
a shield with crossed swords (the game's menu, not three lines). The glyphs are copied into `web/icons/gi/` and
credited as the others are.

### 5.5 Attacks, not weapons (server and page)

- The group **Weapons** becomes **Attacks**. Each weapon entry of `attacks` gains `"title"`: what the tile, its
  card and the menus call it, an action by the weapon's `use`: "Quarterstaff Strike", "Dagger Stab", "Throw Dagger",
  "Longsword Slash", "Greataxe Chop", "Mace Smash", "Spear Thrust", "Shortbow Shot", "Punch" (the Unarmed Strike),
  "Dagger Stab (off hand)". `name` stays what it is (the DM, the rolls and the log use it). A spell's, feature's
  and move's `title` is its name. The card's kind line names the weapon: "Action · Dagger · melee · reach 1 square".
- **The weapon in the hand follows the attack** (the server's state, so every screen shows it): a hero's weapon
  attack with a weapon that is in the pack **readies** it: the weapons in its hands go into the pack, the weapon
  goes into the right hand (a two-handed one takes both), as part of the attack, with the `draw` cue. A shield
  stays on the arm (a two-handed weapon with a shield on is refused as today). Two Light weapons stay together: a
  Light weapon readied while a Light weapon is held goes into the free hand, so the off-hand attack still works. A
  thing in the hand that is no weapon (a pie) is stowed like a weapon. A weapon in the pack is offered whenever
  readying it is possible, and its numbers are the numbers after readying (a versatile weapon alone in the hands:
  its bigger die).
- **A spell brings the casting weapon back**: an item may carry `"focus": true` (the quarterstaff). When a hero
  that has a focus item in the pack and none in a hand casts a spell, the focus is readied the same way, before the
  cast's cue. A hero with no focus item changes nothing.
- A Punch changes nothing in the hands.
- **The common moves are always in a hero's `attacks`** (not only in a fight), each with `"calm": true | false`:
  whether it works outside a fight. **Shove** is `calm: true`: outside a fight it does what a blow outside a fight
  does (the same targets, the same refusals, the fight starts, the hero acts first and the shove is its action).
  Dash, Dodge, Disengage, Help: `calm: false`; the page shows them dim outside a fight, "Only in a fight" in the
  card. Hide and the Cunning Action moves are not sent outside a fight (Sneak stands there).
- The page outside a fight: the Common group holds Sneak, Shove, then the dim four.
