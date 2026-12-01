---
name: briefing-agents
description: Use when the lead hands work to build, review or critic agents, in a workflow script or a single agent call.
---

# Briefing agents

The lead designs and reviews; build agents build. Several agents share one working tree, one Mac and a few screens,
so a brief says exactly what each one owns and may use. Agents never stop to ask (LESSONS O32): the brief must hold
every fact they need.

## The order of a round

1. **One design.** The lead writes it first (in `docs/SPEC.md`, `docs/integration.md` or a note) and every brief
   points at it. Two agents never design the same seam.
2. **Build.** One agent per package, each with its own files.
3. **Independent review.** A different agent reads the diff and runs the checks; for any look, an independent
   critic (R14).
4. **Fix** what the review found, then the lead runs `make check`, looks on two screens and commits a checkpoint
   (`feat:` / `fix:`) after every green round (R5). The lead tells the owner when a stable build is up (R4).

## Every brief holds

- **GOAL**: one paragraph. **OWNER'S WORDS**: quoted word for word, with any approval and cap for this run.
- **READ FIRST**: `CLAUDE.md`, `docs/LESSONS.md`, the design, the notes of the packages it touches, the skills to use.
- **MODEL**: pin the model and the effort on every agent (R16); an unpinned one runs on the session's model. Today:
  build agents on Opus 5.5 at high effort; design and review by the lead's model.
- **FILES YOU OWN** (write only these) and **FILES OTHERS ARE EDITING** (do not touch, do not format).
- **FACTS** with file and line: interfaces, ids, cells, ports. Facts briefs got wrong before: the dev page has no
  server paths (O17); a secret object never lights.
- **LOAD**: at most two agents run at once on this Mac (batch a list of findings or files by two); test runs start
  with `nice -n 19`; headless screens run on the test machine (R42).
- **RESOURCES**: its own DevTools port for its one screen (not 9395 or 9396 while a playthrough runs; the cap in
  `tools/eye-place.mjs`), stopped when done (R1); port 8800 holds one game at a time (`server.sh` refuses a second);
  no voice timing while builders run (R11).
- **LIMITS**, copied from `CLAUDE.md` in full: never the owner's Chrome, muted pages, never the main display, no paid
  call without the owner's yes for that run (and its line in `docs/spend.md`), never commit, push, merge, `pkill`
  or `killall`, never `git checkout`, `restore` or `stash` on the shared tree (copy a file aside to back out), tests
  never write into `art/`, `data/`, `saves/`, `recordings/`.
- **DECIDE AND GO ON**: when something is unclear, decide, write the decision in the report and continue. No caps,
  stop points or time limits the owner did not set.
- **CHECKS**: tests first; the exact commands to run; "done" means looked at on screen (skill
  `checking-the-board-on-screen`) and, for play, two seats (skill `playing-two-screens`).
- **REPORT**: the files changed; each check run and its real output (never a count you did not run); screenshots by
  path; what still looks wrong; the decisions taken; notes for the next package in `docs/notes/<package>.md`.

## Reviewing what comes back

- Read the diff, not only the report. Run the checks yourself. Read `docs/spend.md` for calls since the brief.
- Open the screenshots at close range. A finding is checked against the content and the beats before a fix (R19).
- Nothing red or unseen is committed.

## Mistakes already made

- R1: finished agents left their screens running and the Mac ran out of memory.
- R5: an agent's `git checkout` threw away two rounds; another formatted a folder another agent was writing.
- R14: builders said "done" and a critic found 21 problems. R16: agents ran on the wrong model.
- O32: briefs with self-made stop points stalled the work ("The blocks were by yourself, basically").
- R30: a test with a wall-clock assert failed while other agents ran. No timing asserts; seeded counts only.
- R46: a screen the old game had is designed from the old screen (`archive/old-project/code/web/`), not from memory.
- R44: a feature that adds a secret or a paid call gets a review of who counts as the host.
- R42: eighteen agents at once (one verifier a finding) made the owner's Mac unusable. Never more than two agents
  at a time on this Mac: batch every list; screens on the test machine; tests with `nice -n 19`.
- R47: a stopped agent's keep-alive loop and the SSH connection to the test machine kept running after "full stop". Briefs
  forbid keep-alive loops; before saying "stopped" the lead lists processes and ports and closes them by PID.
- R49: a cap raised while agents ran was written into a file; the agent would not spend on a file note. An
  approval reaches an agent only in its brief, with the owner's words.
