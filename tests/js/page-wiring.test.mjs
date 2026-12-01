// The page's own wiring (web/index.html and web/js/main.js, docs/SPEC.md 5b): the story drawer holds the story only
// (New game and the difficulty left it for New Adventure and Settings), the settings panel has its mount and its
// stylesheet, main.js makes the panel once and feeds it every state, and every element main.js asks for by id is
// on the page (a typo is an error at load, ui/dom.js byId).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const page = readFileSync(new URL("../../web/index.html", import.meta.url), "utf8");
const main = readFileSync(new URL("../../web/js/main.js", import.meta.url), "utf8");
const wiring = readFileSync(new URL("../../web/js/ui/page-menus.js", import.meta.url), "utf8");

function between(text, start, end) {
  const from = text.indexOf(start);
  assert.ok(from >= 0, `the page has ${start}`);
  return text.slice(from, text.indexOf(end, from));
}

test("the story drawer holds no New game and no difficulty", () => {
  const drawer = between(page, '<aside id="log"', "</aside>");
  assert.doesNotMatch(drawer, /newGame|New game|playDifficulty|difficulty/);
  assert.doesNotMatch(page, /id="newGame"|id="playDifficulty"/);
  assert.doesNotMatch(main, /makeNewGame|playDifficulty|new-game\.js/);
});

test("the lobby keeps its difficulty mount, Begin, and gains Back and the invite box", () => {
  const lobby = between(page, '<section id="lobby"', "</section>");
  for (const id of ["lobbyDifficulty", "begin", "lobbyBack", "lobbyInvite", "lobbyStory", "lobbyMenu"]) {
    assert.match(lobby, new RegExp(`id="${id}"`), `the lobby has #${id}`);
  }
  assert.match(lobby, /Gather your party/);
});

test("the settings panel has its mount (hidden) and its stylesheet", () => {
  assert.match(page, /<link rel="stylesheet" href="\/css\/settings\.css" \/>/);
  assert.match(page, /<div id="settings" hidden><\/div>/);
});

test("main.js makes the settings panel once from its module and renders it on every state", () => {
  assert.match(main, /import \{ makeSettings \} from "\.\/ui\/settings\/index\.js";/);
  assert.equal((main.match(/makeSettings\(/g) || []).length, 1);
  assert.match(between(main, "wireStates(states, {", "});"), /\bsettings\b/); // play/state-wiring.js renders it
  for (const key of ["root", "post", "get", "latest", "isHost", "voice", "toast"]) {
    assert.match(
      between(main, "makeSettings({", "});"),
      new RegExp(`\\b${key}\\b`),
      `makeSettings gets ${key}`,
    );
  }
});

test("every id main.js and the page menus ask for is on the page", () => {
  const ids = [...(main + wiring).matchAll(/byId\("([^"]+)"\)/g)].map((m) => m[1]);
  assert.ok(ids.length > 20);
  for (const id of new Set(ids)) assert.match(page, new RegExp(`id="${id}"`), `the page has #${id}`);
});

test("the menu button stands in the corner of the play screen, and the menus have their screens", () => {
  const corner = between(page, '<div id="corner">', "</div>");
  assert.match(corner, /id="menuBtn"/);
  for (const id of ["menus", "titleMenu", "storyCards", "nameForm", "waitingLine", "gamemenu"]) {
    assert.match(page, new RegExp(`id="${id}"`));
  }
});

test("the game is called The AI of Sauron, with the old game's kicker and tag, on the title and in the page title", () => {
  assert.match(page, /<title>The AI of Sauron<\/title>/);
  assert.doesNotMatch(page, /AI Dungeon Master/);
  const title = between(page, '<div id="titleScreen"', '<nav id="titleMenu"');
  assert.match(title, /<div class="kicker">Trained on every tale ever told<\/div>/);
  assert.match(title, /<h1><small>The<\/small>AI of Sauron<\/h1>/);
  assert.match(title, /<div class="ornament"><\/div>/);
  assert.match(title, /<p class="tag">\u2026and it still forgets your character's name\.<\/p>/);
  const waiting = between(page, '<div id="waitingScreen"', '<p id="waitingLine"');
  assert.match(waiting, /AI of Sauron/);
});

test("the backdrop: two layers that crossfade, a shade and the embers, behind the menus; the music element", () => {
  const backdrop = between(page, '<div id="menubg"', "</canvas>");
  for (const id of ["kbA", "kbB", "embers"]) assert.match(backdrop, new RegExp(`id="${id}"`));
  assert.match(backdrop, /class="shade"/);
  assert.match(page, /<link rel="stylesheet" href="\/css\/title\.css" \/>/);
  assert.match(page, /<audio id="music"/);
  for (const name of ["makeMusic", "makeMenuArt", "makeEmbers", "makeBackdrop"]) {
    assert.match(main, new RegExp(`${name}\\(`), `main.js makes ${name}`);
  }
  assert.match(between(main, "makeSettings({", "});"), /\bmusic\b/);
});

test("the paused mark has its mount on the play screen (hidden) and its stylesheet", () => {
  const hud = between(page, '<section id="hud"', "</section>");
  assert.match(hud, /<div id="paused" role="status" hidden><\/div>/);
  assert.match(page, /<link rel="stylesheet" href="\/css\/paused\.css" \/>/);
  assert.match(wiring, /byId\("paused"\)/);
  assert.match(main, /onChange: \(\) => pageMenus\.pauseChanged\(\)/);
});
