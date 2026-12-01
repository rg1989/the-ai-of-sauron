// The Load screen (web/js/ui/saves-screen.js; owner, 2026-11-22): the saves grouped by character, newest first, as
// the server sends them; a save's name is fixed ("<story> - <zone> - <date time>"); none yet says so.
import { test } from "node:test";
import assert from "node:assert/strict";
import { NONE_YET, matching, savesRows, whenOf } from "../../web/js/ui/saves-screen.js";

test("a heading per character, then its saves in the order the server gave (newest first)", () => {
  const groups = [
    { character: "Mira", saves: [{ id: "b", name: "The Invitation - Karnholt - 2026-11-22 14:05:00" }] },
    {
      character: "Ivo",
      saves: [
        { id: "c", name: "The Invitation - Churchyard - 2026-11-21 20:00:00" },
        { id: "a", name: "The Invitation - Karnholt - 2026-11-21 19:00:00" },
      ],
    },
  ];
  assert.deepEqual(
    savesRows(groups).map((r) => (r.kind === "head" ? `# ${r.text}` : r.id)),
    ["# Mira", "b", "# Ivo", "c", "a"],
  );
});

test("no saves yet: one plain line", () => {
  assert.deepEqual(savesRows([]), [{ kind: "none", text: NONE_YET }]);
});

// Owner, 2026-11-22: "a quick search input above ... filter by the character or the date".
test("the search keeps the saves whose story, character, place or date has the words", () => {
  const groups = [
    {
      character: "Mira",
      saves: [{ id: "b", story: "The Runaway Bestiary", zone: "Thimblewick", saved_at: 0 }],
    },
    { character: "Ivo", saves: [{ id: "c", story: "The Invitation", zone: "Karnholt", saved_at: 0 }] },
  ];
  assert.deepEqual(
    matching(groups, "karn").map((g) => g.character),
    ["Ivo"],
  );
  assert.deepEqual(
    matching(groups, "mira").map((g) => g.character),
    ["Mira"],
  );
  assert.deepEqual(matching(groups, "  ").length, 2);
  assert.deepEqual(matching(groups, "dragon"), []);
});

test("a save's time reads plainly: day, month, year and the hour", () => {
  const at = new Date(2026, 10, 22, 14, 5).getTime() / 1000;
  assert.equal(whenOf(at), "22 Nov 2026, 14:05");
});
