// The settings panel's looks that the menu critic found wrong (2026-11-15), held by its CSS: over the menu screens
// the panel kept its height to what each tab held and was centred on it, so its top and its tab row jumped by up
// to 220 px at each tab (recordings/menu/c1/s/02..03-settings-*.png); the key caps, the model names, "in use", "not
// set up" and the lines under the lists were in a plain sans-serif face beside the game's serif.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = (name) => readFileSync(new URL(`../../web/css/${name}`, import.meta.url), "utf8");

function rule(text, selector) {
  const at = text.indexOf(`${selector} {`);
  assert.ok(at >= 0, `the stylesheet has ${selector}`);
  return text.slice(at, text.indexOf("}", at));
}

test("over a menu screen the panel's top stands still: each tab grows down from it, none is centred", () => {
  const sheet = css("settings.css");
  const block = rule(sheet, 'body[data-view="lobby"] #settings');
  assert.match(block, /top: max\(var\(--gutter\), calc\(50vh - 350px\)\)/);
  assert.doesNotMatch(
    block,
    /justify-content: center/,
    "a panel centred on its own height moves at each tab",
  );
});

test("every word of the settings panel is in the game's serif or display face, none in the plain sans", () => {
  for (const name of ["settings.css", "settings-lists.css", "settings-usage.css"]) {
    assert.doesNotMatch(css(name), /var\(--sans\)/, `${name} uses no sans-serif face`);
  }
});
