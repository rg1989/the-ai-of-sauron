// The menu backdrop (web/js/ui/menu-art.js, docs/SPEC.md 5b): the old game's title pictures behind the title and
// the menu screens, two layers that crossfade, sharp on the title and soft elsewhere, hidden in play. A picture that
// does not load is a fault the page shows, never a silent blank.
import { test } from "node:test";
import assert from "node:assert/strict";

import { artOf, makeMenuArt } from "../../web/js/ui/menu-art.js";
import { el } from "./fake-dom.mjs";

const flush = () => new Promise((resolve) => setImmediate(resolve));

function art({ missing = [] } = {}) {
  const root = el("div");
  const layers = [el("div", "kb"), el("div", "kb")];
  const faults = [];
  const loaded = [];
  const made = makeMenuArt({
    root,
    layers,
    loadImage: (url) => {
      loaded.push(url);
      return missing.includes(url) ? Promise.reject(new Error("404")) : Promise.resolve();
    },
    onFault: (text) => faults.push(text),
  });
  const shown = () => layers.filter((l) => l.classList.contains("show"));
  return { root, layers, faults, loaded, art: made, shown };
}

test("each menu screen has its picture of the old game; play and boot have none", () => {
  assert.equal(artOf("title"), "/art/title/eye-3.jpg");
  assert.equal(artOf("stories"), "/art/title/harbor.jpg");
  assert.equal(artOf("lobby"), "/art/title/gate.jpg");
  assert.equal(artOf("name"), "/art/title/gate.jpg");
  assert.equal(artOf("waiting"), "/art/title/eye-3.jpg");
  assert.equal(artOf("play"), null);
  assert.equal(artOf("boot"), null);
});

test("the title shows its picture sharp, once it has loaded", async () => {
  const { root, layers, shown, art: a } = art();
  a.show("title");
  assert.equal(shown().length, 0, "nothing shows before the picture loaded");
  await flush();
  assert.deepEqual(shown(), [layers[0]]);
  assert.equal(layers[0].style.backgroundImage, 'url("/art/title/eye-3.jpg")');
  assert.equal(root.hidden, false);
  assert.equal(root.classList.contains("soft"), false);
});

test("another screen crossfades to its picture on the other layer, soft", async () => {
  const { root, layers, shown, art: a } = art();
  a.show("title");
  await flush();
  a.show("stories");
  await flush();
  assert.deepEqual(shown(), [layers[1]]);
  assert.equal(layers[1].style.backgroundImage, 'url("/art/title/harbor.jpg")');
  assert.equal(root.classList.contains("soft"), true);
});

test("the same picture again is not loaded again; the name question and the lobby share one", async () => {
  const { loaded, art: a, shown, layers } = art();
  a.show("name");
  await flush();
  a.show("lobby");
  a.show("lobby");
  await flush();
  assert.deepEqual(loaded, ["/art/title/gate.jpg"]);
  assert.deepEqual(shown(), [layers[0]]);
});

test("a picture that loads after the page moved on is not shown", async () => {
  const { art: a, shown, layers } = art();
  a.show("title");
  a.show("stories");
  await flush();
  assert.equal(shown().length, 1);
  assert.equal(shown()[0].style.backgroundImage, 'url("/art/title/harbor.jpg")');
  assert.equal(layers.filter((l) => l.style.backgroundImage).length, 1, "the title's picture never painted");
});

test("in play the backdrop is hidden; back on the title it shows again", async () => {
  const { root, art: a } = art();
  a.show("title");
  await flush();
  a.show("play");
  assert.equal(root.hidden, true);
  a.show("title");
  assert.equal(root.hidden, false);
});

test("a picture that does not load is a fault the page shows", async () => {
  const { faults, art: a, shown } = art({ missing: ["/art/title/harbor.jpg"] });
  a.show("stories");
  await flush();
  assert.equal(shown().length, 0);
  assert.equal(faults.length, 1);
  assert.match(faults[0], /harbor\.jpg/);
});
