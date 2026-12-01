# Credits and licences

Everything third-party that the game uses, with the line each licence asks for. The game's credits screen shows
this file. A new asset gets its line here in the same change that brings it in (`CLAUDE.md`: free CC0 packs live in
`art/vendor/<pack>/` with their licence).

## Rules text and creature numbers: SRD 5.2.1 (CC BY 4.0)

This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC,
available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0
International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

Changes: the creatures and their game numbers come from the SRD 5.2.1; some numbers are changed so that two new
players can win (the act's people carry their own `stats`), and kobolds claw instead of using a dagger and a sling.
The story, places and characters of the Dappled Downs are original. The rules data is in `content/rules/` (its
`LICENSE.md` repeats this notice). No other attribution to Wizards of the Coast is given; the game may call itself
"compatible with fifth edition".

Changes for Karnholt Vale (`content/catalog/kinds.json`, 2026-11-19): `risen-dead` is the SRD 5.2.1 Zombie (AC 8,
15 hit points, speed 20 feet, Slam +3 to hit, 1d8+1 bludgeoning, poison immunity, its saving throws), with its
Undead Fortitude left out (the rules have no such trait) and its Slam played with the board's swipe. `risen-pale` is
the Zombie made weaker and quicker: AC 9, 11 hit points, speed 30 feet, initiative +0, Slam 1d6+1. `grave-brute`
is the Zombie made stronger and slower: AC 9, 30 hit points, speed 15 feet, initiative -3, and a greataxe in place
of the Slam (+4 to hit, 1d12+2 slashing; the act puts the greataxe in his hands). The story, places and characters
of Karnholt Vale are original, built on two public-domain books, Bram Stoker's _Dracula_ (1897) and Sheridan Le
Fanu's _Carmilla_ (1872).

Changes for the churchyard of Karnholt (2026-11-19): `wolf` is the SRD 5.2.1 Wolf (AC 12, 11 hit points, speed 40
feet, Bite +4 to hit, 1d6+2 piercing, Pack Tactics, its saving throws), with the Bite's Prone left out (the rules have
no such rider) and the Bite played with the board's swipe. `pack-leader` is the Wolf made stronger for this act: AC
13, 22 hit points, Bite +5 to hit, 1d8+3. In The Invitation the act gives its foes their own numbers so that two
heroes of level 2 can win (counted with `python -m tools.odds`, `docs/notes/churchyard.md`): the lord's two wolves
AC 10, 6 hit points, Bite +2, 1d4+1, and their pack leader AC 11, 11 hit points, Bite +3, 1d6+1; Bartos (a grave
brute) AC 8, 26 hit points, greataxe +3, 1d10+2. Lady Sabine is not the SRD's Vampire Spawn, which is far too strong
for two heroes of level 2. Her kind, `night-bride`, carries the SRD 5.2.1 Vampire Spawn's numbers (AC 16, 90 hit
points, speed 30 feet, Claw +6 to hit, 2d4+3 slashing, necrotic resistance, its saving throws), without its
Multiattack, Bite, Spider Climb and Vampire Weaknesses (the rules have none of them); the act gives her her own
numbers, AC 13, 34 hit points, Claws +5 to hit, 1d8+3 slashing.

## Five ready-hero figures (Sketchfab, CC BY 4.0)

Used for Krug Fernhollow, Vex Brimbuckle, Rue Cinderwhistle, Pyrrick Kettlescale and Nettle Quickpocket. Changes:
the clips were shared between the five and renamed Idle, Walk and Attack, the other clips were dropped, and the
files were compressed (meshopt, WebP textures). Each folder in `art/vendor/sketchfab-ccby/heroes/` keeps the
original file, its `credit.json` and a preview.

- "ORC SCOUT-male" by milakpro (https://sketchfab.com/3d-models/orc-scout-male-e64df7a679c8408bbd3bc112dd2e9ebf),
  licensed under CC Attribution (http://creativecommons.org/licenses/by/4.0/). Krug Fernhollow.
- "Tiefling Blood- Warlock" by milakpro
  (https://sketchfab.com/3d-models/tiefling-blood-warlock-01113dfceba94925b09479acb659e154), licensed under CC
  Attribution (http://creativecommons.org/licenses/by/4.0/). Vex Brimbuckle.
- "The Tiefling Blood- Warlock-female" by milakpro
  (https://sketchfab.com/3d-models/the-tiefling-blood-warlock-female-a51286c91fc24bb290d069fd68a0992d), licensed
  under CC Attribution (http://creativecommons.org/licenses/by/4.0/). Rue Cinderwhistle.
- "The Dragonborn Pyromancer" by milakpro
  (https://sketchfab.com/3d-models/the-dragonborn-pyromancer-b789270bd4e54ddf86ffdc9eed75ae99), licensed under CC
  Attribution (http://creativecommons.org/licenses/by/4.0/). Pyrrick Kettlescale.
- "Goblin Backstabber-female" by milakpro
  (https://sketchfab.com/3d-models/goblin-backstabber-female-243968f296bc4befabb836930b4364f3), licensed under CC
  Attribution (http://creativecommons.org/licenses/by/4.0/). Nettle Quickpocket.

## Scenery packs (CC0)

CC0 asks for no credit; we give it anyway. Each pack's licence text stays beside its files in `art/vendor/<pack>/`
and `art/kit/models/<pack>/`, and `content/kit/models/<pack>.json` names its title, author and page.

| Pack in `art/kit/models/` | Title | Author | Page |
|---|---|---|---|
| `props` | Fantasy Props MegaKit (Standard) | Quaternius | https://quaternius.com |
| `town` | Fantasy Town Kit 2.0 | Kenney | https://kenney.nl/assets/fantasy-town-kit |
| `quaternius-medieval-village-megakit` | Medieval Village MegaKit (Standard) | Quaternius | https://opengameart.org/content/medieval-village-megakit |
| `quaternius-stylized-nature-megakit` | Stylized Nature MegaKit (Standard) | Quaternius | https://opengameart.org/content/stylized-nature-megakit |
| `kenney-nature-kit` | Nature Kit | Kenney | https://kenney.nl/assets/nature-kit |
| `quaternius-lowpoly-village` | LowPoly Medieval Village Pack | Quaternius | https://opengameart.org/content/lowpoly-medieval-village-pack |
| `kenney-survival-kit` | Survival Kit 2.0 | Kenney | https://kenney.nl/assets/survival-kit |
| `kenney-graveyard-kit` | Graveyard Kit 5.0 | Kenney | https://kenney.nl/assets/graveyard-kit |
| `cropots-crystals` | LowPoly Crystals Pack | cropots (ipoly3d) | https://opengameart.org/content/lowpoly-crystals-pack |

## UI icons (CC BY 3.0)

The action panel's icons, the top right buttons' and the right click's menu rows' (`web/icons/gi/`, 110 SVG files)
come from game-icons.net (https://game-icons.net), licensed under Creative Commons Attribution 3.0
(https://creativecommons.org/licenses/by/3.0/); Zeromancer's are CC0. Icons made by Lorc (http://lorcblog.blogspot.com,
74 icons; lyre and visored-helm are the sound and menu buttons; the menu's conversation, snatch, magnifying-glass,
grab, walking-boot, wooden-door, eyeball, scroll-unfurled, knapsack, sword-array and magic-swirl, added 2026-11-18),
Delapouite (https://delapouite.com, 29; scroll-quill is the story so far; the menu's exit-door), DarkZaitzev
(http://darkzaitzev.deviantart.com, 3: running-ninja, hooded-figure, hooded-assassin), Carl Olsen (flame),
Felbrigg (dodge), Sbed (regeneration) and Zeromancer (heart-plus). The pack's other authors (named in its
`license.txt`) are not used yet. Changes: only the icons the game uses are copied; the page tints them through a
CSS mask. The whole pack stays as it came, with its `license.txt`, in `art/vendor/game-icons/`. The owner's yes,
2026-11-17: "Free icon pack (Recommended)".

The targeting cursors of a chosen entry (`web/img/cursors/cast*.png`, `aim*.png`) are drawn by this project's own
code (`tools/playthrough/draw_target_cursors.py`), as the heal cursor is: no third party.

## Critters (CC0)

The rats and frogs that live on the board (docs/decisions.md section 7). CC0 asks for no credit; we give it anyway.
The files are kept as they came (renamed `rat.glb` and `frog.glb`) in `art/vendor/polypizza-quaternius-animals/`,
with `SOURCE.txt` (the pages, the file links and the licence as each page states it: "CC0 1.0").

| Model | Author | Page | Licence |
|---|---|---|---|
| Rat | Quaternius | https://poly.pizza/m/iltq5bVNaV | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) |
| Frog | Quaternius | https://poly.pizza/m/9Z2V8fpazF | CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/) |

## Code and voices

- three.js r187, MIT licence, Copyright 2010-2026 three.js authors. `web/vendor/three/LICENSE` travels with the
  vendored files.
- Kokoro-82M voices (`data/kokoro/`, run with `kokoro-onnx`): the model weights are published under the Apache
  2.0 licence (hexgrad/Kokoro-82M). The two files are not in this repository and not in its releases: `make
  voices` gets them from the kokoro-onnx project (https://github.com/thewh1teagle/kokoro-onnx, release
  `model-files-v1.0`).

## Where the art and the music are

`art/` and `music/` are not in git. A release of this repository carries them as one archive
(`art-and-music.tar.gz`, made by `tools/assets.py`); `make assets` gets it. The archive holds what the game reads:
the figures, the scenery made from the packs below, the paintings and the music. It does not hold the packs as
they came (`art/vendor/`, but for the two critters): each pack's page is in the tables of this file. The pictures
and the music made for this game are the owner's, all rights reserved (the README's "Licence").

## Made for this game

The other figures, the standee and cutscene paintings, the portraits, the painted faces of the turn reel
(`art/faces/`, copied from the old project's `art/faces/` on 2026-11-17) and the zone grounds were generated for this
project (Tripo through fal.ai, Gemini). Their provenance is kept in the old project's spend logs and `web/models.json`.
The game menu's frame and emblems (`web/img/menu/`) were painted for this rebuild with Gemini on 2026-11-18
(`docs/spend.md` "menu art").
The pie (`art/kit/models/made/pie.glb`, `pie-gooseberry.glb`) was made for this rebuild with Tripo's text to model
on 2026-11-14: `art/kit/models/made/README.txt`, `docs/spend.md`. The 17 starter weapons
(`art/kit/models/made/<skin>.glb`: the wizard's staff, two daggers, the shortsword, longsword, greatsword, scimitar,
mace, flail, spear, javelin, shortbow, longbow, two shields, the greataxe and the handaxe) were made the same way
on 2026-11-16 (docs/weapons.md; 23 tries, $6.90): `art/kit/models/made/README.txt` names each one's task and look.
On 2026-11-17 three were made again the same way and replaced (5 tries, $1.50): the mace, the scimitar and the
shortbow are now `mace-cleric-2.glb`, `scimitar-ranger-2.glb` and `shortbow-rogue-2.glb`; the replaced files are
kept in `art/kit/raw/made/`.
Roman's and Nina's figures and portraits were made from the owner's own photos. They are public on his word
(2026-12-01: "Include them").

## The title pictures and the title theme (from "The AI of Sauron")

The six title pictures in `art/title/` (`eye.jpg`, `eye-2.jpg`, `eye-3.jpg`, `gate.jpg`, `harbor.jpg`,
`vista.jpg`) and the title theme `music/title/title-theme.mp3` come from the owner's old project "The AI of Sauron"
(archived in `archive/old-project/`), where he made them with his own tools. They are copied unchanged. The
menus show `eye-3.jpg` behind the title and the guest's waiting screen, `harbor.jpg` behind the story selector and
`gate.jpg` behind the name question and the party screen (`web/js/ui/menu-art.js`); the theme plays on those
screens (`web/js/play/music.js`). Five more tracks of the same project were copied unchanged for Karnholt Vale on
2026-11-19 (`music/village/grim/`, `tavern/grim/`, `temple/mysterious/`, `crypt/dread/`, `castle/mysterious/`);
the ones a world's music sheet takes, and every track copied since, are in the section below.

## The old project's music (tools.music adopt)

Tracks of the owner's old project "The AI of Sauron" (archived in `archive/old-project/music/`), made there
with Lyria from the prompts its `index.json` keeps, copied unchanged by `python -m tools.music adopt` into the
folder a world's music sheet (`content/worlds/<world>/music.json`) files them in.

- `music/village/grim/village-grim-1794178361.mp3` (karnholt-vale, track village-grim): the old project's `music/village/grim/village-grim-1794178361.mp3`, copied unchanged on 2026-11-19.
- `music/village/combat/combat-dread.mp3` (karnholt-vale, track village-combat): the old project's `music/battlefield/combat/combat-dread.mp3`, copied unchanged on 2026-11-19.
- `music/tavern/calm/tavern-calm-1794394777.mp3` (karnholt-vale, track inn-calm): the old project's `music/tavern/calm/tavern-calm-1794394777.mp3`, copied unchanged on 2026-11-19.
- `music/church/mysterious/temple-mysterious-1794394950.mp3` (karnholt-vale, track church-mysterious): the old project's `music/temple/mysterious/temple-mysterious-1794394950.mp3`, copied unchanged on 2026-11-19.
- `music/churchyard/combat/combat-dread.mp3` (karnholt-vale, track churchyard-combat): the old project's `music/battlefield/combat/combat-dread.mp3`, copied unchanged on 2026-11-19.
- `music/crypt/dread/crypt-dread-1794394855.mp3` (karnholt-vale, track crypt-dread): the old project's `music/crypt/dread/crypt-dread-1794394855.mp3`, copied unchanged on 2026-11-19.
- `music/village/peaceful/village-peaceful-1794394773.mp3` (dappled-downs, track thimblewick): the old project's `music/village/peaceful/village-peaceful-1794394773.mp3`, copied unchanged on 2026-11-19.
- `music/cave/mysterious/cave-mysterious-1794394869.mp3` (dappled-downs, track underburrow): the old project's `music/cave/mysterious/cave-mysterious-1794394869.mp3`, copied unchanged on 2026-11-19.
