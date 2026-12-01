---
name: recording-a-lesson
description: Use when something went wrong (a tool, a check, a playtest, lost work, a bad look) or the owner corrected us.
---

# Recording a lesson

The old project kept its lessons alive by writing each one down in the same change as the fix, and changing the rule
it touched (LESSONS O38). A lesson nobody wrote down is made again.

## When

- The owner corrected us, or said something about how it should look, sound or play.
- Work was lost, a tool did something we did not expect, a check said "good" about something broken.
- A playtest, a critic or a review found a kind of fault, not just one fault.
- A number we trusted turned out wrong (a speed, a balance, a size).

## Steps

1. **Write what happened** in two or three plain sentences: what we did, what we saw, the evidence (a file, a
   run folder, a beat number, a screenshot path). Quote the owner's own words when he gave them.
2. **Write the rule**: what we do from now on, as a sentence anyone can follow. Name the command, file or check.
3. **Add it to `docs/LESSONS.md` part two** as the next number: `N. **What happened, in one line.** More.
   **Rule:** ...`. Never renumber old entries: skills point at them.
4. **Add it to the skill it belongs to** (`.claude/skills/<skill>/SKILL.md`, "Mistakes already made", with the
   number). If a step of the skill caused it, change the step too.
5. **Make it code when you can.** A rule the content must keep becomes a content check
   (`game/content/check*.py`); a rule the DM must keep becomes an act check or a lint rule (skill
   `keeping-the-dm-on-the-board`); a rule a page must keep becomes a test. Prompt words alone do not hold (O4).
6. **The owner's words on taste** go to `docs/feedback/<date>-<topic>.md` as he said them, and the design
   (`docs/SPEC.md`) changes with them.

## Good looks like

A short entry with the evidence and one rule; the skill updated; where possible a test or check that fails when the
mistake is made again; all in the same change as the fix.

## Mistakes already made

- O4: rules written only into the DM's prompt did not hold.
- R7: a new kind of content came without its check, so the gate said "sound" about a broken board.
- R21: a new system took over an old rule's job and dropped its test.
