// The Load screen (owner, 2026-11-22): the host's saved games as cards, like the story cards: each the story's
// cover with its name and the place over it, the character's portrait and name, and the date and time. Grouped by
// character (a heading with the portrait), newest first (the server's order: game/table/slots.py listing). A search
// above keeps the saves whose story, character, place or date has the words. A click (or Enter) loads that save:
// the server makes it the table's game, and the tab goes into it. The game in play, if any, is kept as a save first.
//
//   savesRows(groups) -> [{kind: "head", text, hero} | {kind: "save", ...meta} | {kind: "none", text}]
//   matching(groups, words) -> the groups with only the saves that have the words (no words: all)
//   whenOf(savedAt) -> "22 Nov 2026, 14:05"
//   makeSavesScreen({list, search, post, toast, onLoaded(), campaigns(), portrait(heroId)}) -> {open(), up(), down(),
//     enter()}   (menu keys)

import { make, clear } from "./dom.js";

export const NONE_YET = "No saved games yet. Save from the game menu (Esc) while you play.";
const NONE_FOUND = "No saved game has those words.";
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export function whenOf(savedAt) {
  const at = new Date(Number(savedAt) * 1000);
  const hour = `${String(at.getHours()).padStart(2, "0")}:${String(at.getMinutes()).padStart(2, "0")}`;
  return `${at.getDate()} ${MONTHS[at.getMonth()]} ${at.getFullYear()}, ${hour}`;
}

export function savesRows(groups) {
  if (!groups || !groups.length) return [{ kind: "none", text: NONE_YET }];
  const rows = [];
  for (const group of groups) {
    const index = (group.saves[0]?.characters || []).indexOf(group.character);
    rows.push({ kind: "head", text: group.character, hero: (group.saves[0]?.heroes || [])[index] || null });
    for (const save of group.saves) rows.push({ kind: "save", ...save, character: group.character });
  }
  return rows;
}

export function matching(groups, words) {
  const wanted = String(words || "")
    .trim()
    .toLowerCase();
  if (!wanted) return groups;
  const has = (group, save) =>
    [group.character, save.story, save.zone, save.name, save.saved_at ? whenOf(save.saved_at) : ""]
      .join(" ")
      .toLowerCase()
      .includes(wanted);
  return groups
    .map((group) => ({ ...group, saves: group.saves.filter((save) => has(group, save)) }))
    .filter((group) => group.saves.length);
}

function coverOf(save, campaigns) {
  const found = campaigns.find((c) => c.id === save.act) || campaigns.find((c) => c.name === save.story);
  return found ? found.cover : null;
}

function face(url) {
  return make("img", { className: "face", attrs: { src: url || "", alt: "", draggable: "false" } });
}

function saveCard(save, { campaigns, portrait }, load) {
  const cover = make("div", { className: "cover" }, [
    make("div", { className: "caption" }, [
      make("h3", { text: save.story || "" }),
      make("span", { className: "tag", text: save.zone || "" }),
    ]),
  ]);
  const art = coverOf(save, campaigns);
  if (art) cover.style.backgroundImage = `url("${art}")`;
  const index = (save.characters || []).indexOf(save.character);
  const hero = (save.heroes || [])[index];
  const who = make("div", { className: "who" }, [
    hero ? face(portrait(hero)) : null,
    make("div", {}, [make("b", { text: save.character }), make("small", { text: whenOf(save.saved_at) })]),
  ]);
  const card = make("button", { className: "save-card", attrs: { type: "button", title: save.name || "" } }, [
    cover,
    who,
  ]);
  card.addEventListener("click", () => load(save.id));
  return card;
}

function paint(list, groups, words, deps, load) {
  clear(list);
  const shown = matching(groups, words);
  if (groups.length && !shown.length) return list.append(make("p", { className: "note", text: NONE_FOUND }));
  let grid = null;
  for (const row of savesRows(shown)) {
    if (row.kind === "none") list.append(make("p", { className: "note", text: row.text }));
    if (row.kind === "head") {
      list.append(
        make("h3", { className: "save-who" }, [row.hero ? face(deps.portrait(row.hero)) : null, row.text]),
      );
      grid = make("div", { className: "save-grid" });
      list.append(grid);
    }
    if (row.kind === "save") grid.append(saveCard(row, deps, load));
  }
}

export function makeSavesScreen({
  list,
  search,
  post,
  toast,
  onLoaded,
  campaigns = () => [],
  portrait = () => "",
}) {
  const buttons = () => [...list.querySelectorAll("button.save-card")];
  let groups = [];

  async function load(id) {
    const answer = await post("load", { slot: id });
    if (!answer.ok) return toast(answer.error);
    onLoaded();
  }

  const show = () =>
    paint(list, groups, search ? search.value : "", { campaigns: campaigns(), portrait }, load);
  if (search) search.addEventListener("input", show);

  async function open() {
    if (search) search.value = "";
    clear(list);
    list.append(make("p", { className: "note", text: "Reading your saves..." }));
    const answer = await post("saves", {});
    groups = answer.ok && answer.data ? answer.data.groups : [];
    show();
    const first = buttons()[0];
    if (first) first.focus();
  }

  function step(dir) {
    const all = buttons();
    if (!all.length) return;
    const at = all.indexOf(document.activeElement);
    all[(at + dir + all.length) % all.length].focus();
  }

  function pick() {
    if (buttons().includes(document.activeElement)) document.activeElement.click();
  }

  return { open, up: () => step(-1), down: () => step(1), enter: pick };
}
