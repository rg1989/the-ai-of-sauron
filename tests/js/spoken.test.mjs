// What a line shows on screen: its words without the sound tags the voice reads (<short pause>, <laugh>).
import { test } from "node:test";
import assert from "node:assert/strict";
import { shownText } from "../../web/js/ui/spoken.js";

test("sound tags are not shown, and the spaces they leave close up", () => {
  assert.equal(
    shownText("It sneezed on it. <short pause> And the book sneezed back."),
    "It sneezed on it. And the book sneezed back.",
  );
  assert.equal(shownText("<laugh> Mine!"), "Mine!");
  assert.equal(shownText("Bless me. <long pause>"), "Bless me.");
});

test("plain words and a lone angle bracket stay", () => {
  assert.equal(shownText("Two < three, and that is that."), "Two < three, and that is that.");
  assert.equal(shownText(""), "");
  assert.equal(shownText(undefined), "");
});
