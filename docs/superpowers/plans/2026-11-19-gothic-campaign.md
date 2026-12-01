# The gothic campaign: build plan

The design: `docs/superpowers/specs/2026-11-19-gothic-campaign-design.md` (read section 11 too). The lead designs
and reviews; build agents build (skill `briefing-agents`): at most two at once, Opus 5.5 at high effort, tests
first, `make check` green and a look on screen before each checkpoint commit. Every job done by hand becomes a tool
(`CLAUDE.md`, "The campaign engine").

## Rounds

| Round | Package | Owns | Done when |
|---|---|---|---|
| 1 | **A. Many campaigns.** Load the chosen world and act; the story selector lists every act; `game.content check` checks every world; `new world`, `new act`, and `--world` on the other `new` commands. | `game/content/load.py`, `__main__.py`, `game/table/campaigns.py`, the server and table code that holds the content, their tests | A second, empty world appears in the selector, can be chosen, and the first campaign plays as before. |
| 1 | **B. The figure tool.** `python -m tools.figures paint, model, shrink, adopt, sheet` from a world's casting sheet; every paid call needs the owner's words and a cap and writes its lines in `docs/spend.md`; `web/dev/figures.html?cast=`. | `tools/figures/`, `tests/tools/figures/`, `web/dev/figures*.js`, `content/worlds/karnholt-vale/casting.json`, skill `adding-a-figure` | The lord is made again from his files with no paid call, lands in the catalogue and shows on the dev page. |
| 2 | **C. The act's rules.** `defeat: slay`, how a quest becomes done, `{"quest": id}` for levels, zone openings and cutscenes, a beaten party wakes at the act's refuge. | `game/rules/`, `game/table/`, `game/dm/acts/`, the cue on the page, `game/content/model.py` and the checks | Tests for each rule; the first campaign unchanged. |
| 2 | **D. Karnholt.** The world, the act's first slice (the lord, Ilona, Tobias, Abram, one risen dead; the opening; "The pale daughter"), the village at dusk. | `content/worlds/karnholt-vale/`, catalogue entries, the zone's sets | The content check is sound; the zone is seen on screen at close range. |
| 2 | **E. Variants.** A catalogue figure may be a variant of another (`of`, `tall`, `tint`); the page tints and sizes it; the content check and the figure tool know it; kinds for the pale dead, the grave brute and the pack leader. | the page's figure loading, the figure check, `tools/figures`, `content/catalog/` | Three dead of one model stand side by side and read as three different foes. |
| 3 | Review of rounds 1 and 2, fixes, two seats play the slice. **The estimate for the rest is made here**, from the hours rounds 1 to 3 really took. | the lead | The owner has a build to play and a time for the whole. |
| 4 | The churchyard and crypt, the other six people and the wolf, the remaining quests. | | |
| 5 | The mature setting: consent in the lobby, the level, bonds, the interlude, the romance entries, a longer reply limit. | | |
| 6 | A full play on two seats against `docs/acceptance.md`; the odds of every fight at every difficulty. | | |

The lead makes the slice's figures while round 1 runs (the owner's yes of 2026-11-19: the credits held, pictures
up to $2.00), with the scripts that package B turns into the tool.
