# The action panel: the server half (2026-11-17)

The design is `docs/action-panel.md` section 2; the shapes are in `docs/contracts.md` sections 2 to 5. This note
says where the code is and what was decided where the design left a choice.

## Where it is

- Entry numbers: `game/state/entry_numbers.py` (to_hit, damage, type, save, math, about), `game/state/weapon_words.py`
  (a weapon's `about`), `game/state/move_entries.py` (the common moves), wired in `game/state/view.py`.
- Moves: `game/rules/moves.py` (the table of moves, the refusals, Dash, Disengage, Dodge, Help), `hide.py`
  (Stealth, who sees, a foe finding a hidden hero), `shove.py` (the save and the push), `marks.py` (the marks in the
  Fight, their edges at roll time and when they end). Events: `game/table/stage_turn_moves.py`; the command is
  `POST /api/attack` (`game/table/commands.py` routes a move id to `Stagehand.move`); the DM act is
  `game/dm/acts/move.py`.
- Opportunity attacks: `game/rules/opportunity.py` (called from `fight.step`), events in
  `game/table/stage_opportunity.py`, told to the DM by `jobs.after_move(hero, struck)` and `telling.opportunity`.
- Ready replies: `game/dm/replies.py` (wanted, kept), `game/dm/turn.py` (the last reply's kept replies become
  `game.replies`), the schema in `game/dm/reply.py`, one sentence in the prompt (`game/dm/prompt.py`), emptied in
  `fight.begin_turn`.

## Decisions

1. **An attack's closing step never draws a free swing; it is refused instead.** A melee blow or a touch spell
   whose closing-in path would take the hero out of a foe's reach is refused: "Walking to Gorp takes Roman out of
   Nib's reach: walk first, or Disengage." Why: a free swing in the middle of an attack that could drop the hero
   would leave the attack half made (the rules refuse it and roll everything back). The player walks first (the
   walk command plays the swing properly) and then attacks. Moving between two foes who both stay in reach is
   still allowed.
2. **A hidden hero provokes no opportunity attack** (SRD: the trigger is "a creature you can see"). A Push or a
   Shove is no walk: it provokes nothing.
3. **Who strikes:** a standing foe in the fight's order with a melee attack (its first one), not yet reacted this
   round; its reach is that attack's reach. Several foes leaving reach on the same step strike in the fight's order.
4. **A hero who drops on a free swing stops there and its turn is spent** (action, bonus action and movement), so
   the turn ends by itself (`turn_left.spent`).
5. **The walk is cut into pieces:** a `walk` cue up to the last square in the foe's reach, the foe's blow as any
   blow (roll, attack, hit or miss, drops, down), then the rest. The `dash` flag goes on the last piece.
6. **Shove's save** is shown as `{"ability": "str", "or": "dex", "dc": 9}`: which save the foe makes depends on the
   foe (its better one), so the panel shows "Strength or Dexterity". The extra key `or` is beside the contract's
   two; `math` of a save entry also has `dc` (the DC's parts), beside `to_hit` and `damage`.
7. **Shove's size limit:** a Huge or Gargantuan foe cannot be shoved (SRD: no more than one size larger). Prone is
   not in the game: a Shove only pushes.
8. **Hide** looks at every standing foe on the zone (not only the fight's), with its own `sight` radius and a
   clear line, as a hostile on watch does. A failed hide spends the action (the quiet `action_used` beat). A foe
   finds a hidden hero it sees at the start of its turn (`creatures.turn`, told to the DM as "Nib spotted Roman");
   `tactics.run` does the same for the odds tool.
9. **Help** works for any ally of the helper (same side), never the helper itself; it is used by the next attack
   roll (a weapon or a spell attack) and ends at the start of the helper's next turn.
10. **Dodge** ends at the start of the dodger's next turn; **Disengage** is cleared at every turn's start. A
   passed-over figure (down) lapses its Dodge, Help and reaction at its place in the order, as Sap and Slow do.
11. **Hidden** ends on the hidden figure's next attack roll (weapon or spell attack), on any spell cast by it
    (also a heal or a buff), and when a foe finds it. Moving does not end it.
12. **The common moves come after the hero's other entries** in `attacks` (the page groups by `group`; the old
    turn bar and any "first entry" default keep working).
13. **The Cunning Action moves do not hold a turn open** (`turn_left.bonus_ready` does not count them): a rogue
    who has used the action and its movement ends its turn as before. The old walk-past-the-movement Dash stays.
14. **Dash after Steady Aim** is refused ("Steady Aim holds Roman still this turn: a Dash adds nothing.").
15. **The DM's move act** runs only for the hero whose player spoke (any other hero: "Only Roman acts now"), in a
    fight; it does not mark `ctx.used` (the rules spend the action or, for Cunning Action, the bonus action). Its
    doc line lists the moves and nothing more: the system prompt is at its 9000-character limit, so two shortening
    levels were added (`(320, 22, 55, 55)` and `(320, 18, 55, 55)`: the roles cut to 18 characters, the traits to
    55). The real act uses the second (8972 characters); Snikk's "synergy", Folio's "dramatic reading" and the
    overview's premise are still in. The replies take one sentence in the contract's head.
16. **Ready replies are checked twice:** the narration lint (as a narrator line) and a reply-only check
    (`replies.py`): a word of a person's name, a creature kind or an item that no figure the party sees has, holds,
    wears or carries and no ground item here is. Why: the lint is made for told lines and passes an offer like
    "Ask Snikk about the toll" (Snikk elsewhere) or "Draw my sword" (no sword about). A brain failure empties the
    list; an engine ask (a creature run, an aftermath) gives replies too: they fit the hero who is up next.
17. **Weapon numbers** include Magic Weapon's bonus in `to_hit`, `damage` and `math` while it lasts. A weapon whose
    parts do not add up to its `to_hit` (a hand-made attack of a test board) shows one part `["Bonus", n]`.
18. **Second Wind's** damage parts are `[["1d10", null], ["Fighter level", 1]]`; magic missile's
    `[["3d4", null], ["+1 a dart", 3]]`; a heal's bonus is labelled with the spell's ability.

## Not yet

- Heroes make no opportunity attacks; prone does not exist (Shove only pushes).
- Hide out of combat; hiding from a foe that is not on the zone; cover.
- A creature never Dodges, Helps or Hides: the moves are for heroes.

## Round 2: attacks, not weapons (2026-11-18, docs/action-panel.md section 5.5)

Where it is: `game/rules/readying.py` (where a readied weapon goes and what is stowed: pure), `game/rules/hand.py`
(`draw` readies a pack weapon for an attack, `ready_focus` the focus for a spell, both tell `("draw", hero)`),
`game/rules/weapons.py` (a pack weapon offered with its numbers after readying), `game/rules/casting.py` (the focus
readied after a touch spell's step, before the slot and the strikes), `game/table/stage_spell.py` (the focus's
`equip` cue), `game/state/entry_titles.py` (`title`), `game/state/move_entries.py` (`calm`, the moves always sent),
`game/table/stage_turn_moves.py` (Shove outside a fight), `"focus": true` on the quarterstaff in
`content/catalog/items.json`.

19. **Readying stows everything held but a shield**, the readied weapon goes into the right hand (the left when the
    shield is in the right); a two-handed one sits in the right with the left empty, refused with a shield on (the
    old words, "Roman needs both hands free to draw the greataxe."). A Light weapon goes into the free hand only when
    the other hand holds a Light weapon and the readying hand is empty; a Light weapon beside a non-Light thing is
    readied as any other. Readying costs nothing more than the attack (no object interaction is spent), as the old
    draw did.
20. **The stowed things go to the end of the pack**, in hand order (right, left). With empty hands the first pack
    weapon is the default blow (Roman after throwing his dagger: the second dagger, then the staff).
21. **Verbs by use and damage type**: staff Strike, dagger Stab, spear Thrust (a javelin in melee too), bow Shot; a
    blade Slash when slashing, Stab when piercing ("Shortsword Stab"); an axe-use weapon Chop when slashing, Smash
    when bludgeoning ("Mace Smash", "Flail Smash"); any other use Strike. The item's name in title case first.
22. **A spell's title is the catalogue's name** ("Fire Bolt"); the entry's `name` stays lowercased ("fire bolt").
23. **The focus** is readied only after every refusal of the cast, so a refused cast changes nothing; a cast at
    oneself or a friend readies it too (any cast). A hero holding the focus already, or with none, changes nothing.
24. **Shove outside a fight** runs in the stagehand (`stage_turn_moves.move`), so the DM's `move` act gets it too:
    "I shove Nib" outside a fight opens the fight as a blow would. The refusals before the fight opens are the blow's
    ("Nina is on Roman's side.", "Nib is already down.", "Nib is not here."), then the shove's own ("Nib is not
    beside Roman.": no closing step, as in a fight); any refusal rolls the fight back. No surprise: a shove makes no
    attack roll, so the opening's Unseen rule gives nothing (as for a save spell). A rematch sets `rematch`.
25. **Common moves outside a fight**: Dash, Disengage, Dodge, Help and Shove are sent (in the fight order), Hide and
    the Cunning Action three are not. `calm` is in every move entry, in a fight too (`true` only for Shove).

## Round 2 fixes (2026-11-18, the independent review of the server half)

26. **A shove surprises nobody.** Outside a fight the shove opens the fight with no chosen attack
    (`stage_turn_moves._opening` passes `None` to `open_fight`), so the Unseen rule gives no surprised watch and no
    `fight.unseen` mark, sneaking or not. Nothing changes in a fight (`moves.made` keeps `roll="attack"`).
27. **The DM's `move` act opens no fight the player never declared.** With no fight, a calm move (Shove) is refused
    unless the player's words say they shove or push, or strike (`declares_attack(said, ["shove", "push"])`); the
    words: "the player did not say they shove: answer their words as talk (no move act)." An engine ask (no words)
    and every move in a fight are as before. The act's DOC says it; the prompt got one more shortening level
    (role 16 characters) so the premise and the cast's voices still fit under 9000 characters.
28. **Every refusal a shove can know before the fight is given before the fight** (no initiative rolled, the rng
    untouched): a hero who is down "Roman cannot move now.", no target "Roman needs a foe beside them for Shove." (the
    fight's words), then the blow's (side, not here, already down), then "Nib is not beside Roman." and "Nib is too
    big to shove.".
29. **Magic Weapon readies no focus**: a spell whose effect is on a held weapon (effect kind `weapon`) keeps the
    hands as they are, so the +1 lands on the weapon the hero held.
30. **A held two-handed weapon beside a thing that is no shield** is offered with both hands and frees the other
    hand as part of the attack (`readying.plan` stows that hand; `hand._grip`), told `("grip", hero)` before the
    roll: an `equip` cue, "Dottie Ironmuffin takes the greatsword in both hands.". Beside a shield it is still
    refused ("... needs both hands for the greatsword: the other hand is full.").
31. **The focus is the hero's own**: `"focus": "quarterstaff"` in the files of Roman, Ozzie and Pyrrick (the
    wizards who start with the staff in hand); the item has no flag. Looked up from the content by the hero's id at
    the cast (nothing saved: an old save works); a hero with none changes nothing (the cleric's staff in the pack
    stays there). The content check wants the focus in the hero's inventory.
32. **Stowed things go to the front of the pack** (replaces the end of decision 20), in hand order (right, then
    left): the weapon stowed last is the first pack weapon offered. **A throw puts back what it stowed**: when the
    thrown weapon was readied from the pack, the things stowed for it go back into their hands right after it
    leaves the hand, inside the same attack (`hand.throw` gets `draw`'s answer), told `("back", hero, (item ids))`:
    an `equip` cue after the thrown `drop`, "Roman takes the quarterstaff back in hand.". Roman throws a dagger and
    holds the staff again; Dottie throws a javelin and holds the greatsword again. A weapon thrown from the hand
    brings nothing back. The explicit `stow` gear command is unchanged (it still appends).

## Round 2: Steal is a rule in code (2026-11-18)

The owner, after a Steal that rolled, was narrated as a lifted page and gave nothing: "Yes, fix Steal". Built as
docs/action-panel.md section 5.2 says.

- `game/table/stage_steal.py` (`Stagehand.steal(who, target, item=None)`): refusals before any die ("Only a hero
  steals.", "Not in a fight.", "Roman is down.", "Roman cannot steal from Nina, a hero of the party.", "Maple
  Crumbsworth is down.", "Folio carries nothing to steal.", "Maple Crumbsworth has no pie to steal: there is
  gooseberry-pie."); then the walk up on a trial (a figure farther than 1 square; "Roman is too far from Maple
  Crumbsworth to steal anything." when the walk cannot bring him beside); then `stage_check.rolled` (a new small
  helper: `(success, RESULT text)`; `check` is unchanged for its callers) with Sleight of Hand against
  `passive(fig)`; a success is `stage_things.give(..., stolen=True)`: the giver's pack first, the taker's pack
  (not a free hand), the existing `give` cue. One thing at a time; Maple's stock gives one each time.
- **Passive Perception** (decided): 10 + `bonus_of(fig, "perception")` when the figure's `checks` name Perception
  or Wisdom, else 15. A kind's `saves` are saves, not a Perception number: not used. Every person and creature has
  no `checks` today, so every DC is 15.
- **The command** `POST /api/steal {seat, target}` (`game/table/stealing.py`): the seat's owner, the floor open;
  then the job `after_steal` (`game/table/jobs.py`): an engine ask with the true outcome (say steps only, as after
  a blow), then as after a move (the walk up may have been seen). The server opens no fight.
- **Decided**: a failure saves nothing (no "noticed a thief" memory); a weapon or shield in the hand is never on
  the list; the act's `item` is an item id of the list (the DM's "pie" for Maple is refused with the list, and the
  repair round fixed it in play).
- **On screen** (recordings/steal/shots/, one headless screen on the test machine, GLM): five menu tries on Maple: one
  success (pie in the bag, the roll beat "19 + 1 = 20 vs DC 15"), four failures (nothing moved; Maple answered in
  her own lines, the rolling pin "stopping an inch from Roman's fingers"); a hero two squares off walked up first.
  Folio: the toast, no roll, the version unchanged. On the success the narrator's line was refused twice by the
  held lint ("Maple Crumbsworth does not have a pastry": a stock is not a held thing) and dropped, so only Maple
  spoke: the success ask now says how to tell it without saying where the pie was kept (not seen live: the five
  tries were spent).
