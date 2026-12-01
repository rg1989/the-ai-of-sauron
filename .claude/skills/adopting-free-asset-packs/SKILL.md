---
name: adopting-free-asset-packs
description: Use when a zone or a figure needs a model the project does not have, before anyone thinks of paying for one.
---

# Adopting free asset packs

Reuse first, a free CC0 pack second, paid last (LESSONS O34). `CLAUDE.md` allows free CC0 packs only, when an asset
is missing, one or two packs at a time, for a real need, not to hoard. Any other licence (public domain, CC-BY, the
Quaternius QAL, "free for personal use") or anything paid needs the owner's yes first; write his words and the date
beside the pack's row in `docs/CREDITS.md`.

## 1. Look in what we hold

- `content/kit/models/<pack>.json` lists every model of each pack with `size` and `min` (metres), `tags`, `kind`.
  `content/kit/models/index.json` lists the packs. Search the tags: `grep -i '"barrel"' content/kit/models/*.json`.
- `art/vendor/<pack>/` holds each pack as it came (with its licence and previews).
- A close fit beats a new pack: tint it, turn it, combine parts in a set.

## 2. Choose one pack

- Read the pack page and its licence text yourself. CC0 only. Write down the page and the words.
- The style must fit the game's look: painted, storybook, adult proportions for people (O16: KayKit heroes were
  "cartoonish, they feel like from a different universe"). Look at its preview beside Roman and Nina.
- Never a Sketchfab upload that rips a commercial game (title, description, uploader).

## 3. Bring it in safely

1. Download into a new empty folder: `art/vendor/<pack>/`. Keep the zip as it came.
2. `unzip -Z1 <pack>.zip | grep -E '(^/|\.\./)'` must print nothing; then unzip there.
3. Never run, open or import a script from `art/vendor/`. Only model and texture files leave it.
4. Copy the models the game uses to `art/kit/models/<pack>/` with the pack's licence file beside them.
5. Write `content/kit/models/<pack>.json` in the same shape as the others (`pack`, `title`, `author`, `licence`,
   `page`, `models` with `file`, `size`, `min`, `tags`, `bytes`), and add the pack to `index.json`. There is no tool
   for this file in this repo: measure each model as it loads, in metres.
6. Units differ: Quaternius packs are in metres, Kenney packs are small units (a wall is 1 wide). A model scaled ten
   times or more looks crude: choose another.
7. Meshopt or Draco packed files must load on the board itself, not only in a viewer.

## 4. Credit and tell

- Add a row to `docs/CREDITS.md` "Scenery packs (CC0)": pack folder, title, author, page.
- Use the models in a set or a zone (skill `dressing-a-zone`), run `uv run python -m game.content check`, and look on
  screen (skill `checking-the-board-on-screen`).
- Tell the owner in a short line: what pack, from where, how big, and what it is for.
- The pack's files are not in git. `art/kit/models/<pack>/` goes into the release archive with its licence text
  (`uv run python -m tools.assets pack`, skill `writing-world-content` step 10); `art/vendor/<pack>/` does not.

## Good looks like

One pack, its licence read and kept, its files in `art/vendor/<pack>/` and `art/kit/models/<pack>/`, a catalogue and
a credits row, models at the right size beside a hero, and the owner told.

## Mistakes already made

- O34: hours went into painting stalls that never fit; a free kit gave correct 3D stalls in minutes.
- O16: a pack of the wrong style was refused after the work was done. Show it first.
- R12: a wrong model is replaced, not hand-repaired. A paid replacement only with the owner's yes for that run, a
  plan with the price first, inside the caps in `docs/spend.md`, and its line in `docs/spend.md` before the call.
