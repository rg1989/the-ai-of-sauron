// The "Invite friends" box of a multiplayer lobby (web/js/ui/invite.js, docs/SPEC.md 5b): one row an address the
// snapshot's invite has (the hub address, the same-Wi-Fi address, the second window on this Mac), each with Copy;
// one plain line of how to let a second computer in when there is no address for one.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { installDom, el } from "./fake-dom.mjs";
import { renderInvite } from "../../web/js/ui/invite.js";

beforeEach(() => installDom());

const rows = (root) => root.querySelectorAll(".invite-row");
const tick = () => new Promise((r) => setTimeout(r, 0));

test("every address of the invite shows with its own Copy", async () => {
  const root = el();
  const copied = [];
  const invite = {
    url: "https://dnd.example.cc/",
    lan: "http://192.168.1.20:8800",
    here: "http://guest.localhost:8800",
  };
  renderInvite(root, invite, async (text) => copied.push(text));
  assert.equal(root.hidden, false);
  assert.match(root.textContent, /^Invite friends/);
  assert.equal(rows(root).length, 3);
  assert.deepEqual(
    rows(root).map((r) => r.querySelector("code").textContent),
    [invite.url, invite.lan, invite.here],
  );
  assert.doesNotMatch(root.textContent, /DM_PUBLIC_URL|play-lan/, "no plain line when a computer can join");
  const copy = rows(root)[1].querySelector("button");
  assert.equal(copy.textContent, "Copy");
  copy.click();
  await tick();
  assert.deepEqual(copied, [invite.lan]);
  assert.equal(copy.textContent, "Copied");
});

test("an address that does not apply is not shown", () => {
  const root = el();
  renderInvite(root, { url: null, lan: "http://192.168.1.20:8800", here: null }, async () => {});
  assert.equal(rows(root).length, 1);
  assert.match(rows(root)[0].textContent, /Same Wi-Fi/);
});

test("with no address for a second computer: the second window, and one plain line how", () => {
  const root = el();
  renderInvite(root, { url: null, lan: null, here: "http://guest.localhost:8800" }, async () => {});
  assert.equal(rows(root).length, 1);
  assert.match(rows(root)[0].textContent, /this computer/);
  const plain = root.querySelector(".invite-how");
  assert.ok(plain, "the plain line is there");
  assert.match(plain.textContent, /make play-lan/);
});

test("no invite at all (a solo game, an old server): the box hides", () => {
  const root = el();
  renderInvite(root, null, async () => {});
  assert.equal(root.hidden, true);
  assert.equal(root.children.length, 0);
});

test("a copy that fails says so on its button", async () => {
  const root = el();
  renderInvite(root, { url: "https://dnd.example.cc/", lan: null, here: null }, async () => {
    throw new Error("denied");
  });
  const copy = rows(root)[0].querySelector("button");
  copy.click();
  await tick();
  assert.equal(copy.textContent, "Select and copy it");
});

// Menu playtest: in a window without the focus the clipboard refused and Copy only said "Select and copy it". Now
// the address is selected and copied the older way; only when that fails too does the button say so.
test("a refused clipboard selects the address and copies it the older way", async () => {
  const root = el();
  let selected = null;
  globalThis.getSelection = () => ({ selectAllChildren: (node) => (selected = node) });
  globalThis.document.execCommand = (name) => name === "copy";
  renderInvite(root, { url: null, lan: null, here: "http://guest.localhost:8800" }, async () => {
    throw new Error("Document is not focused.");
  });
  const copy = rows(root)[0].querySelector("button");
  copy.click();
  await tick();
  assert.equal(copy.textContent, "Copied");
  assert.equal(selected, rows(root)[0].querySelector("code"));
  delete globalThis.getSelection;
});
