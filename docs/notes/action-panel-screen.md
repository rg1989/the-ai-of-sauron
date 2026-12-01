# The action panel, screen half (2026-11-17)

The screen half of `docs/action-panel.md` (sections 1 and 3): the hotbar at the foot of the play screen in
`#turnbar`, the DM's ready replies above it, the composer joined under it. Built against section 2 (the server agent
worked on it at the same time); every new field is read defensively (an old snapshot still makes a panel).

## Files

- `web/js/ui/panel-view.js`: the pure view (`panelView`): modes `turn` (my turn in a fight), `wait` (a fight, not
  my turn, or the screen still plays another fighter's turn), `calm` (outside a fight); the hero part, the marks,
  the economy.
- `web/js/ui/panel.js` (frame, hero, economy, End turn, hover glow), `panel-tiles.js` (tiles, groups, slot chooser,
  the Cunning Action note tile), `panel-tip.js` (the card: `tipOf`, `diceSpan`, `placeTip`, `makeTip`),
  `replies.js` (`repliesView`, `makeReplies`), `icons.js` + `icon-names.js` (the icon table and tints).
- `turnbar.js` keeps the initiative strip and hands `bar(view)` to the panel; `turnbar-attacks.js` is gone.
- `attacks.js`: items keep the server's numbers (`to_hit`, `damage`, `type`, `save`, `math`, `about`, `kind`, `use`,
  `reach`, `range`, `roll`, `school`); group `common`; the first chosen entry skips the common moves.
- `bar-groups.js`: Common first. `composer.js`: `onSeat()` when the picker chooses another hero.
- `play/screen.js` paints `panelView(...)` and the replies; `main.js` wires `onHero` (the sheet), the replies and
  the chosen entry from the panel.
- CSS: `panel-frame.css`, `panel-hero.css`, `panel-tiles.css`, `panel-econ.css` (with the small-window sizes),
  `panel-tip.css`; the old turn bar rules left `deck.css` and `heroes-turn.css`.
- Dev page: `web/dev/heroes-play.html` has the composer and the replies; `panel-scenes.js`; fixtures
  `panel-entries.js`, `panel-make.js`, `panel-casters.js`, `panel-martials.js`.

## Decisions

1. **`#turnbar` stays the panel's element.** `play/controls.js` (the End turn key: `.mine` and `.end`),
   `ui/free-area.js` and `play/holds.js` read it. `makeTurnbar` keeps its API; `bar()` now takes a `panelView`.
2. **A new `panel-view.js` instead of growing `turns.js`** (design section 3 said "turns.js extended"): `turns.js`
   stays the turn rules; the panel view builds on its `barView`, so its "still playing another fighter's turn"
   rule holds. A deviation in files only.
3. **The first chosen entry is never a common move** (Help, Shove) unless only those are left, so a click on a foe
   still attacks with the first weapon, as before.
4. **On another's turn nothing is ringed** (a click on a figure uses nothing then); cards still open and end with
   "Gorp's turn: wait for yours."
5. **Outside a fight the tiles choose too**, and `main.js` takes the chosen entry outside a fight as well: a click on
   a foe outside a fight starts the fight with that entry (before: the server's default attack). The board's hover
   label reads the same choice.
6. **The card sits above the whole panel**, over the tile's middle, kept inside the window (under the tile when
   there is no room above): it never covers a tile or the economy row whose glow shows what the tile costs.
7. **The save is its own line**, with the DC's parts when the server sends `math.dc` (it does:
   `game/state/entry_numbers.py`); "Base 8" is shown unsigned.
8. **The dice span** ("1d8+3 slashing (4 to 11)") is worked out from the server's dice string, as the design's
   example shows; nothing else is computed.
9. **An old snapshot gives features `to_hit: 0`**: the roll line shows only for `roll` "attack" (or none).
10. **Cunning Action's walk-past Dash** stays a note tile among the features until the server sends the
    `cunning-*` moves; then the note goes.
11. **The ready replies sit above the panel** (the design's drawing), since the composer is the frame's last row.
    A disabled pill says why in its title. A click is `composer.say` for the selected seat.
12. **The slot chooser** of the chosen spell shows in its group's foot (under that group's tiles), not floating: the
    groups row scrolls sideways and would clip it.
13. **Sizes**: the deck is 1180 px wide at most; tiles 48 px; at 820 px high or 1300 px wide and less, tiles 42 px,
    portrait 62 px, End turn 78 px. At 1280 x 720 the replies, panel and composer take about 250 px; the board keeps
    the rest.
14. **Marks in words**: Dodging, Disengaged, Hidden, Helped, and "Concentrating on <spell>" from the sheet.
15. **End turn pulses** once the action is used (as the old bar did).
16. **Icons**: by id, then a weapon by its item (`handaxe-thrown` is a hatchet), then by `use`; spell colour by
    school even when it reads oddly (Ray of Frost is evocation: orange). Disengage and Cunning Disengage share a
    glyph (the bonus triangle tells them apart).

## Lesson

A test passed while the page threw: the test DOM's `querySelectorAll` returns an array, a browser's NodeList has
no `filter`. The slot glow broke on screen only. Spread a NodeList (`[...node.querySelectorAll()]`) before array
methods. Seen on the screenshot, fixed before the report.

## Not done here

- The real game with two seats (the lead runs it after the merge with the server half).
- Watching (no seat): no panel, as designed; not shot (the dev page has no watcher).

## Icons (entry -> web/icons/gi/<name>.svg)

| Entry | Icon | Kind |
|---|---|---|
| `acid-splash` | `acid-blob` | spell, evocation |
| `chill-touch` | `skeletal-hand` | spell, necromancy |
| `fire-bolt` | `fireball` | spell, evocation |
| `poison-spray` | `poison-gas` | spell, necromancy |
| `ray-of-frost` | `ice-bolt` | spell, evocation |
| `shocking-grasp` | `focused-lightning` | spell, evocation |
| `sacred-flame` | `sunbeams` | spell, evocation |
| `vicious-mockery` | `imp-laugh` | spell, enchantment |
| `starry-wisp` | `falling-star` | spell, evocation |
| `guidance` | `enlightenment` | spell, divination |
| `light` | `candle-light` | spell, evocation |
| `mending` | `sewing-needle` | spell, transmutation |
| `resistance` | `shield-reflect` | spell, abjuration |
| `spare-the-dying` | `heart-beats` | spell, necromancy |
| `thaumaturgy` | `magick-trick` | spell, transmutation |
| `mage-hand` | `magic-palm` | spell, conjuration |
| `minor-illusion` | `mirror-mirror` | spell, illusion |
| `prestidigitation` | `sparkles` | spell, transmutation |
| `message` | `chat-bubble` | spell, transmutation |
| `dancing-lights` | `ball-glow` | spell, illusion |
| `true-strike` | `on-target` | spell, divination |
| `druidcraft` | `sprout` | spell, transmutation |
| `magic-missile` | `energy-arrow` | spell, evocation |
| `mage-armor` | `armor-upgrade` | spell, abjuration |
| `longstrider` | `wingfoot` | spell, transmutation |
| `ice-knife` | `ice-spell-cast` | spell, conjuration |
| `cure-wounds` | `heart-plus` | spell, abjuration |
| `healing-word` | `healing` | spell, abjuration |
| `guiding-bolt` | `bolt-spell-cast` | spell, evocation |
| `inflict-wounds` | `evil-hand` | spell, necromancy |
| `bless` | `prayer` | spell, enchantment |
| `bane` | `cursed-star` | spell, enchantment |
| `shield-of-faith` | `winged-shield` | spell, abjuration |
| `hunters-mark` | `hunter-eyes` | spell, divination |
| `divine-favor` | `shining-sword` | spell, transmutation |
| `divine-smite` | `hand-of-god` | spell, evocation |
| `shield` | `magic-shield` | spell, abjuration |
| `sleep` | `night-sleep` | spell, enchantment |
| `thunderwave` | `sonic-boom` | spell, evocation |
| `burning-hands` | `fire-wave` | spell, evocation |
| `detect-magic` | `third-eye` | spell, divination |
| `feather-fall` | `feather` | spell, transmutation |
| `command` | `shouting` | spell, enchantment |
| `protection-from-evil-and-good` | `cross-shield` | spell, abjuration |
| `heroism` | `crowned-heart` | spell, enchantment |
| `dissonant-whispers` | `psychic-waves` | spell, enchantment |
| `speak-with-animals` | `paw` | spell, divination |
| `faerie-fire` | `fairy-wand` | spell, evocation |
| `searing-smite` | `flame` | spell, evocation |
| `ensnaring-strike` | `thorny-vine` | spell, conjuration |
| `goodberry` | `berry-bush` | spell, conjuration |
| `hellish-rebuke` | `fire-ring` | spell, evocation |
| `ray-of-sickness` | `vomiting` | spell, necromancy |
| `false-life` | `life-tap` | spell, necromancy |
| `aid` | `heart-wings` | spell, abjuration |
| `scorching-ray` | `fire-ray` | spell, evocation |
| `shatter` | `shatter` | spell, evocation |
| `mind-spike` | `brain` | spell, divination |
| `magic-weapon` | `rune-sword` | spell, transmutation |
| `blur` | `two-shadows` | spell, illusion |
| `lesser-restoration` | `regeneration` | spell, abjuration |
| `spiritual-weapon` | `winged-sword` | spell, evocation |
| `hold-person` | `manacles` | spell, enchantment |
| `misty-step` | `teleport` | spell, conjuration |
| `invisibility` | `invisible` | spell, illusion |
| `second-wind` | `energy-breath` | feature |
| `action-surge` | `extra-time` | feature |
| `lay-on-hands` | `glowing-hands` | feature |
| `bardic-inspiration` | `music-spell` | feature |
| `steady-aim` | `crosshair` | feature |
| `cunning-action` | `running-ninja` | feature |
| `dash` | `sprint` | common move |
| `disengage` | `return-arrow` | common move |
| `dodge` | `dodge` | common move |
| `hide` | `hooded-figure` | common move |
| `help` | `shaking-hands` | common move |
| `shove` | `push` | common move |
| `cunning-dash` | `running-ninja` | common move |
| `cunning-disengage` | `return-arrow` | common move |
| `cunning-hide` | `hooded-assassin` | common move |
| `handaxe` | `hatchet` | weapon id |
| `dagger-thrown` | `thrown-knife` | weapon id |
| `mace` | `flanged-mace` | weapon id |
| `flail` | `flail` | weapon id |
| `unarmed-strike` | `fist` | weapon id |
| `blade` | `broadsword` | weapon use |
| `axe` | `battle-axe` | weapon use |
| `bow` | `bow-arrow` | weapon use |
| `dagger` | `plain-dagger` | weapon use |
| `spear` | `barbed-spear` | weapon use |
| `staff` | `wizard-staff` | weapon use |
| `thrown` | `thrown-spear` | weapon use |
| `unarmed` | `fist` | weapon use |
| `weapon` | `crossed-swords` | fallback (group) |
| `cantrip` | `spell-book` | fallback (group) |
| `spell` | `spell-book` | fallback (group) |
| `feature` | `star-medal` | fallback (group) |
| `common` | `star-medal` | fallback (group) |
| `endTurn` | `hourglass` | UI |

## Round 2: choosing, the targeting cursor, the right click, attacks (2026-11-18)

The page half of `docs/action-panel.md` sections 5.1, 5.2 and 5.5, built on the server half of commit `ed7e98b`
(the entries' `title`, the common moves always sent with `calm`, the weapon in the hand by itself). The owner's
change of the same day is in: the menu on a figure groups the weapon attacks, the spells and the features into
submenus that open on hover ("to make the main menu more lean").

### Where it is

- **The choice** (`ui/attacks.js` `makeAttackChoice`): one entry at a time, none at first. `pick`, `toggle` (a tile's
  click: a second click lets go), `letGo`, `held`, `scope(key)` (the panel says which moment it is: `mode:round`; a
  new one lets go), and `chosen(hero, items)` lets go by itself when another hero shows or the entry is spent or gone.
  `chooseAttack` has no fallback. An item has `title` and `calm`; `attackItems(figure, fight, {calm})`: outside a fight
  a common move with `calm: false` is spent, "Only in a fight".
- **What a chosen entry may be used on** (`ui/targeting.js`, pure): `targeting`, `reticleOf` ("cast" for a spell, "aim"
  for anything else), `mayTarget`, the toast's words. Used by `ui/cursors.js` (the four new actions `cast`, `aim`,
  `castIdle`, `aimIdle`), `ui/clicks.js` (`{route, body, uses: true}` or `{hint}`), `ui/hover-text.js` ("Fire Bolt on
  Nib"). `play/controls.js` shows the hint as a calm toast and lets go after a use the server took.
- **The cursors**: `web/img/cursors/{cast,aim,cast-dim,aim-dim}{,-48}.png`, drawn by
  `tools/playthrough/draw_target_cursors.py` (no generation service).
- **The panel**: `ui/panel-view.js` (the common moves in calm mode, Shove first; the view's `seat`), `ui/bar-groups.js`
  ("Attacks"), `ui/panel-tiles.js` (Sneak is the first tile of the one Common group; the click toggles), `ui/panel.js`
  (`choice.scope`), `ui/panel-tip.js` (the title; "Action · Dagger · melee · reach 1 square").
- **The menu's rows** (pure): `ui/menu-rows.js` (`menuOf`: a figure, a hero, a thing, a door, a way out, an object, the
  ground), `ui/menu-groups.js` (`entryGroups`: Attacks, Spells with a head a level, Features; one row: the row itself;
  all dim for one reason: the group dim), `ui/menu-tile-rows.js` (`tileMenuOf`: a tile, the Sneak tile, a spell in the
  book). A row: `{label, icon, tint?, do, dim?, why?}`; a group: `{label, icon, rows}`; `do` is data (`post`, `say`,
  `talk`, `open`, `use`, `choose`, `sneak`, `press`), run by `ui/menu-run.js`.
- **The menu** (DOM): `ui/context-menu.js` in `#contextMenu` (`web/css/context-menu.css`), its submenus in
  `ui/context-submenu.js` (opens after 120 ms on the group's row or at once on a click, stays 260 ms after the pointer
  leaves, to the left when there is no room at the right). `ui/menu-targets.js` says what was right-clicked on the
  page. `play/right-click.js` wires the document's `contextmenu`, the board's right click (`ui/board-view.js`
  `onMenu`), Esc and the repaint on a new snapshot. `play/windows.js` makes the hero windows and the right click
  together (main.js lost those lines), the right click first, so its Esc comes before the windows' and the game menu's.
- **The spellbook's leftovers**: `ui/heroes/cards.js` `placeAside` (the card beside the window on its tile's side;
  above the tile when the screen is narrow), `ui/heroes/spellbook.js` ("Only its own player casts Roman's spells."),
  the book's tiles carry `data-spell` and the book `data-hero`, so a right click opens the spell tile's menu.
- **Glyphs** (all in `web/icons/gi/`, credited in `docs/CREDITS.md`): attack `crossed-swords`, the groups `sword-array`
  (Attacks), `magic-swirl` (Spells), `star-medal` (Features), talk `conversation`, steal `snatch`, examine
  `magnifying-glass`, pick up `grab`, walk `walking-boot`, door `wooden-door`, way out `exit-door`, look `eyeball`,
  sheet `scroll-unfurled`, inventory `knapsack`, spellbook `spell-book`, sneak `footprint`.

### Decisions

17. **One use lets go only when the server took it.** A refused use ("Nib is out of range") keeps the entry chosen,
    so the player can click another target.
18. **While an entry is chosen, anything that is no figure is "bare ground"**: a thing, a door, a way out, a named
    object get the dim reticle, their label keeps the name and drops the hint, and a click gives the toast. So a
    chosen spell never picks up a pie or asks to travel by mistake.
19. **A heal or a buff may be used on my own hero and outside a fight** by its tile and a click on the board (before:
    only in a fight). The reticle of a chosen heal is `cast`, not the old heart (`heal` stays in the registry, unused).
20. **A feature aimed at somebody has the `aim` reticle** (Lay on Hands, Bardic Inspiration): the design names only
    spells for `cast`.
21. **Rows for a blow only on a foe.** `game/rules/attack.py` refuses a blow on anybody the hero is not opposed to
    ("Maple is not Roman's foe."), so Attack and the weapon attacks are never on a person's menu. **Shove is** on a
    person who is not of the party, as the table has it; the server refuses it in its own words (a toast).
22. **Steal and Examine are dim on another's turn** (the design says both "Examine still works" and "dim in a fight
    when it is not my turn"; the words would be refused, so the second is taken). The window rows always work.
23. **My own hero's menu** lists the heals and buffs aimed at a friend too (Mage Armor on oneself), only the ones not
    spent. A hero I also play while another of mine acts gets its three windows and the acting hero's heals.
24. **A door's row is "Open", "Go in" or "Try it"**, a way out's "Go down" (the word of its hint), an object's "Look":
    short, so no row wraps; each sends what a left click on that square sends (`clickIntent`), a way out after its
    question.
25. **In the spellbook the Cast row does what a click on the spell does** (choose, cast at once, or the "On whom?"
    box); the slot levels are rows only when the click would choose. Another player's book: "Not your hero".
26. **The spell tile's Cast rows** are "Cast · free cast", "Cast · 1st-level slot": the choice takes that level and
    the slot chooser under the tile shows it.
27. **The name label and a tile's card are put away while the menu is open** (CSS `:has`): the menu's head names the
    thing, and the card stood over the menu's head.
28. **The browser's menu stays** in a text box and on every screen that is not the play screen (the title, the lobby).
29. **Esc** closes the menu; else lets go of the chosen entry, unless a hero window, the level-up card, the game menu,
    the settings or a question is open, or the player types: then Esc is theirs.
31. **A left click beside the open menu only closes it**: the press goes no further, so the board under it never
    takes it as a walk; the next click acts. A right press passes on and opens the next menu. Seen on screen (r6).
30. **A dim group still opens** and its chevron stays gold; a group's rows drop the "· level 1" (the head above says
    the level and the slots left).

### Seen on screen (recordings/rightclick/, port 8813, screens on the test machine, 1600x1000 and 1280x720)

Runs r1 (Roman alone), r3 (Roman and Nina, two screens), r4 and r5 (Roman alone). Real mouse events through
DevTools (`Input.dispatchMouseEvent`); the cursor read from `getComputedStyle(canvas).cursor`.
01 the calm panel, nothing chosen; 02 Dash's card "Only in a fight."; 03, 25, 38 a chosen spell (the ring; `no` over a
friend, `cast` over a foe, `cast-dim` over the ground; a dagger: `aim`, `aim-dim`); 04 the toast, no walk; 05 to 09 the
menu on a door, on Folio, on my hero (board, portrait, party card); 10 to 15 the tiles' menus; 18 "Cast · 1st-level
slot" chosen; 19, 55 the book's card aside; 20, 56 a spell in the book; 21 Steal and Examine dim while the DM thinks;
22, 23 Examine and Steal in the story log with the DM's answer (GLM); 26, 33, 34 the lean menu on a foe and its
submenus; 27 "Nib is not beside Roman."; 28, 36, 40 Roman's hands: staff, dagger after Dagger Stab, staff after Fire
Bolt; 30, 37 the action used: rows and groups dim; 31, 32 another's turn; 41 to 45 a thing, the old well (it asks
first), the Mayor (Shove refused in the server's words); 46 a submenu to the left at the right edge; 47 an inventory
item's own menu; 50 to 58 at 1280x720; two-seats/60 to 67 the guest's menu on its turn and dim on the host's, the
guest sees the dagger and then the staff in Roman's hand, the guest reads Roman's book.

### Still wrong or not done

- **Shove outside a fight beside a foe was not seen starting the fight.** Three tries: the kobolds stand behind the
  lane's wall, the only way in is in front of them, and they notice the hero on the last step, so the fight had begun
  before the Shove. Seen instead: the row outside a fight sends `attack: "shove"` (refused "not beside"), and the Shove
  in the fight.
- A submenu forced up by the bottom edge was not met on screen (every case fitted); `placeSub`'s test covers it.
- The chevron of a group points right also when its submenu opens to the left.
- Ctrl and a left click on a Mac (the system's right click) is still a left click on the board.
- The menu has no arrow keys.
- `tools/playthrough/slice.py` `attack_with` clicks the tile and then the foe: a tile that is already chosen is let go
  by that click (the lead's file).

### Round 2 fixes (the independent review of the page half, 2026-11-18)

Each with a node test written first; not seen on screen by the builder (the lead looks next).

1. **Examine's words** (`ui/menu-rows.js` `namedThing`): a door, a way out and a set object keep their own name, only
   a leading article goes lower case, none is added ("I take a close look at Dorrin Puffcap's diary."); a way out's
   "(the mine mouth)" is cut. A thing on the ground keeps "the pie".
2. **A left click beside the open menu** also stops the click that follows the swallowed press (`ui/swallow-click.js`:
   a one-shot capture listener on the document, gone after that click or after 600 ms): no button of the page acts.
3. **New game**: `play/screen.js` puts the turn bar away when the phase leaves "play" (the panel's `choice.scope("")`
   lets go of the chosen entry) and paints no old bar from a late beat.
4. **A menu opened as my turn begins** is repainted by the shown beat too (`play/state-wiring.js` `wireStates`: the
   two snapshots' wiring moved out of `main.js`).
5. **A submenu left open for good**: leaving any group row forgets its pending show and plans the hide of the open
   submenu (`ui/context-submenu.js`).
6. **A late answer** lets go only of the entry it used; a second click while a use is on its way sends nothing
   (`play/controls.js`).
7. **A row replaced under a held button** (R40): while a button is down on the menu a new snapshot waits; it is
   painted after the release, on a timer of 0 so the click that follows is done first (`ui/press-hold.js`).
8. **The menu closes by itself** when the play screen is no longer shown, when the zone changes (`play/right-click.js`
   `zone()`), and when a hero window opens (`ui/heroes/hero-window.js` `onOpen`).
9. **The spellbook** rings the chosen spell gold; a click on it lets go of it and the book stays open
   (`book-hooks.js` uses `choice.toggle`; the window's key holds the chosen spell). The book's **Cast** row on the
   spell already chosen keeps it chosen and only puts the window away (`ui/menu-run.js`): a row named Cast never lets go.
10. **My own hero's menu** lists the usable common moves aimed at itself after its groups, as plain rows (Dash, Dodge,
    Disengage, Hide in a fight; outside a fight they are spent, so not there).
11. **A heal or buff chosen over my own hero** names it: "Heal Roman", "Mage Armor on Roman" (`ui/hover-text.js`).
12. **The chevrons** point left (CSS `#contextMenu.sub-left`, `scaleX(-1)`) when the menu stands where a submenu would
    open to the left (`context-submenu.js` `opensLeft`, decided when the menu is placed, with the submenu's 220 px).
13. **Files under 300 lines**: `ui/board-pointer.js` (the hover and the clicks, out of `board-view.js`),
    `play/state-wiring.js` (out of `main.js`), `tests/js/menu-run.test.mjs` (what a row does, out of
    `right-click.test.mjs`); `tests/js/right-click-close.test.mjs` is new.
14. **`tools/playthrough/slice.py` `attack_with`** clicks the tile only when it is not chosen yet (the only helper there
    that clicks a tile).

### Round 2 fixes: the critic's two-screen play (2026-11-18)

15. **The attack tiles keep their places** (server): the snapshot's weapon entries are in the order of the hero's
    starting kit (`game/state/entry_order.py`, called by `game/state/view.py`): held, then inventory, then other
    weapons by item id; for one weapon melee, thrown, off-hand; the Punch last. The rules' own list (the default
    blow) is not touched. Test: `tests/state/test_entry_order.py`.
16. **The targeting cursors redrawn bold** (`tools/playthrough/draw_target_cursors.py`): `cast` a thick gold ring with
    four rune ticks and a cream spark at the hotspot; `aim` steel bars over a thick gold ring with a gold dot; a
    thick dark outline round both; the `-dim` ones the same picture at 60% opacity (colours and outline kept).
    Checked at 32 px on pale, red and dark grounds: `recordings/cursor-check/after.png` (before: `before.png`).
17. **The safe corridor to a submenu** (`ui/menu-corridor.js`, pure): while the pointer moves inside the triangle from
    its last position to the submenu's near corners, the rows it crosses wait; their deed (close, open another) is
    done once it stops for the close delay (`ui/context-submenu.js`).
18. **The browser's menu is off on every screen** (the title and the lobby too); only a text box keeps it. This
    replaces decision 28.
19. **A set object's menu is Look alone**; Examine stays only where there is no Look row.
20. **The spell's card in the book stands beside its tile** (`heroes/cards.js` `placeAside`): to its right with an
    8 px gap, to its left when there is no room, kept inside the page.
21. **No walk square while an entry is chosen** (`ui/board-pointer.js`, `aiming()` from `main.js`).
22. **The sheet's Attacks use the entries' titles** ("Quarterstaff Strike"), else the name (`heroes/sheet.js`).
