# The AI of Sauron: rules for every agent

A voiced, multiplayer, 3D game master. Python 3.13 in `game/`, plain ES modules and three.js in `web/js/`, content
in `content/`. Read `docs/SPEC.md` first, then `docs/contracts.md` (exact shapes) and `docs/acceptance.md`.
To set up the game and its keys (the DM's brain, the decider, the voices), follow `SETUP.md`.
Lessons from the old project are in `docs/LESSONS.md`. Project skills are in `.claude/skills/`.

## The three rules

1. The game state is the only truth. The DM changes the world only through checked actions. Narration that names
   something the board cannot show is refused, never voiced.
2. 3D only. A figure is always its 3D model. No 2D card, portrait body, medal or stand-in. A missing asset is an
   error at load, never a silent fallback.
3. The server owns all state; every screen renders the same snapshot; every seat has an owner.

## Hard limits

- Never use the owner's Chrome. Use the built-in browser pane, or headless Chrome with its own profile
  (`recordings/chrome-*`). Mute every page (`--mute-audio`). Never play sound.
- Never screenshot or record the main display: it shows private things.
- No paid generation or paid APIs without the owner's yes for that run: Gemini, fal.ai, Tripo, ElevenLabs. Develop
  and playtest with GLM (flat subscription), Kokoro and Parakeet only. Free CC0 packs are allowed when an asset is
  missing: read the licence, keep the pack in `art/vendor/<pack>/`, note it in `docs/CREDITS.md`.
- Git: commit locally in `feat:` / `fix:` style. Two remotes, both on the owner's personal account. `origin` is
  the private development repository: the full history and every branch. `public` is `rg1989/the-ai-of-sauron`
  (made on his word on 2026-12-01): it holds only snapshot commits, each made by `tools/publish.sh` from a tree.
  Never push a branch of this checkout to `public`: the private history must not reach it (a pre-push guard in
  `.git/hooks/` refuses). Push to either, and publish, only when the owner asks for that push, with
  `GH_TOKEN=$(gh auth token -u rg1989)`; never create another repository; nothing ever goes under another
  account. `art/` and the other git-ignored folders are not in git: a release of the public repository carries
  `art/` and `music/` (`tools/assets.py`).
- The old project is archived in `archive/old-project/` (git-ignored: its art, music, worlds, saved games, voice
  data, notes, a readable checkout in `code/` and every branch in `ai-dungeon-master.git`). The owner had its
  folder moved to the Trash on 2026-11-15. Read the archive when you need the old game as a model; do not change
  it. Do not touch the owner's live hub.
- Background agents never commit, push, merge, `pkill` or `killall`, and never stop to ask: they decide, write down
  what they decided, and go on.
- `art/`, `music/`, `data/`, `saves/`, `recordings/` are git-ignored. Tests never write into them: every path has
  an injectable root and tests use `tmp_path`.

## Code

- Small readable functions, explicit imports, one feature per file, files under 300 lines. No dense one-liners.
- Tests for behaviour, written before the code they cover. A fake brain replays scripted replies; no test calls a
  network.
- `make check` before every commit: ruff format and lint, eslint, prettier, pytest, node tests.

## The campaign engine

The owner's rule, 2026-11-19: "every time, use this our campaign engine when possible. And if anything makes sense
adding to it or improving in it, we should do that always, so that we improve our velocity the longer we go."

- The campaign engine is everything that makes a campaign from data: the act settings, the content check, the
  `game.content` commands, the tools under `tools/` (figures, zones, odds, playthrough) and the project skills.
- Build campaign content with it. Never do by hand, or with a one-off script, a job the engine has a tool for.
- When a job has no tool, or a rule exists for one story only, add the tool or the act setting in the same piece
  of work, with its test and its line in the skill that covers it. The next campaign must need less hand work
  than this one.

## Before you say "done"

Look at the result on screen at close range (muted headless screen or the browser pane), and play it with two
seats. Unit tests passing is not done.
