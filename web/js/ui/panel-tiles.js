// The action panel's tiles (docs/action-panel.md section 1): every entry of the hero as an icon tile, in its group
// (ui/bar-groups.js: Common, Attacks, Cantrips, the spell levels with their slots, Features) with the group's name
// under it. A tile: the game-icons.net glyph in the colour of its kind (ui/icons.js), a cost mark (a green disc for
// the action, an orange triangle for the bonus action, a white star for free), a badge with the uses or casts left,
// greyed when spent, a gold ring when chosen. Nothing is chosen until the player chooses (section 5.1): a click
// chooses a tile (a click on a figure then uses it: ui/attacks.js), a click on the chosen tile lets go of it; an
// entry aimed at the hero itself is used by its own click; a spent one, or any while the panel is not active
// (another's turn), does nothing. The chosen spell that more than one slot level can cast shows the levels under
// its group. A rogue's walk-past-the-movement Dash is a note tile among the features (no click). Outside a fight the
// Common group begins with the Sneak toggle (docs/sight-and-sneak.md section 5): the tip-toe tile, lit while on; a
// click asks for the other way (hooks.onSneak); then Shove and the moves that need a fight, dim (section 5.5). A
// tile carries its entry's id (data-id): the right click's menu reads it (ui/menu-targets.js). The tiles are made
// again only when the hero, the list, the choice, the activity or Sneak changes.
//
//   paintGroups(row, view, choice, hooks)   view: ui/panel-view.js; hooks: {onUse(item), onHover(item, node),
//     onLeave(), onSneak()}
//   tileNode(item, extraClass?) -> <button class="tile">   one tile, no listeners (the spellbook draws its own)

import { make, clear } from "./dom.js";
import { aimOf } from "./attacks.js";
import { barGroups } from "./bar-groups.js";
import { iconOf, iconUrl } from "./icons.js";
import { sneakItem } from "./sneak.js";
import { keyOf as keyFor } from "../core/keymap.js";

const ORDINAL = { 1: "1st", 2: "2nd", 3: "3rd" };
const COUNTED = new Set(["spell", "feature"]);

function slotWord(level) {
  return level === "free" ? "Free" : ORDINAL[level] || `${level}th`;
}

function slotTip(level) {
  return level === "free"
    ? "Cast it with no slot (its free cast)"
    : `Cast it with a ${slotWord(level)}-level slot`;
}

function badgeOf(item) {
  if (!COUNTED.has(item.group) || item.left === null || item.left === undefined) return null;
  return make("b", { className: "badge", text: String(item.left) });
}

export function tileNode(item, extraClass = "") {
  const icon = iconOf(item);
  const glyph = make("i", { className: "glyph" });
  glyph.style.setProperty("--icon", `url("${iconUrl(icon.name)}")`);
  const parts = [glyph, make("i", { className: `cost c-${item.cost || "action"}` }), badgeOf(item)];
  const node = make("button", { className: `tile ${extraClass}`.trim(), attrs: { type: "button" } }, parts);
  node.setAttribute("aria-label", item.title || item.name);
  node.style.setProperty("--tint", icon.tint);
  node.dataset.id = item.id;
  node.classList.toggle("spent", Boolean(item.spent));
  node.classList.toggle("self", aimOf(item) === "self");
  node.classList.toggle("heal", aimOf(item) === "friend");
  return node;
}

function hovered(node, item, hooks) {
  node.addEventListener("pointerenter", () => hooks.onHover(item, node));
  node.addEventListener("pointerleave", () => hooks.onLeave());
  node.addEventListener("focus", () => hooks.onHover(item, node));
  node.addEventListener("blur", () => hooks.onLeave());
  return node;
}

// The slot levels of the chosen spell, when it has a choice.
function slotChooser(item, onSlot) {
  const buttons = item.slots.map((level) => {
    const node = make("button", {
      className: "lvl",
      text: slotWord(level),
      attrs: { type: "button", title: slotTip(level) },
    });
    node.classList.toggle("chosen", level === item.slot);
    node.addEventListener("click", () => onSlot(level));
    return node;
  });
  return make("span", { className: "slots" }, [make("small", { text: "Cast with" }), ...buttons]);
}

// Cunning Action before the server sends it as moves: a note, not a button to use (the server takes the Dash
// when a walk goes past the movement).
function dashItem(dash) {
  return {
    id: "cunning-action",
    name: "Cunning Action: Dash",
    group: "feature",
    cost: "bonus",
    aim: "info",
    left: null,
    spent: dash.spent,
    why: "Bonus action used",
    about: `Walk farther than your movement: up to ${dash.squares} more squares. It takes the bonus action.`,
    math: {},
    to_hit: null,
  };
}

function footOf(group, chooser) {
  const parts = [make("small", { className: "head", text: group.head })];
  if (group.sub) parts.push(make("small", { className: "sub", text: group.sub }));
  if (chooser) parts.push(chooser);
  return make("div", { className: "foot" }, parts);
}

function groupNode(group, tiles, chooser) {
  return make("div", { className: `grp grp-${group.key}` }, [
    make("div", { className: "tiles" }, tiles),
    footOf(group, chooser),
  ]);
}

function keyOf(view, chosen) {
  return JSON.stringify([
    view.current,
    view.attacks,
    chosen && chosen.id,
    chosen && chosen.slot,
    view.dash,
    view.slots,
    view.active,
    view.sneak,
    view.sneak && keyFor("sneak"),
  ]);
}

// The Sneak toggle: a tile like a common move's, lit (and pressed) while on.
function sneakTile(sneak, hooks) {
  const item = sneakItem(sneak.on, keyFor("sneak"));
  const node = hovered(tileNode(item, "sneak"), item, hooks);
  node.classList.toggle("on", item.on);
  node.setAttribute("aria-pressed", String(item.on));
  node.addEventListener("click", () => hooks.onSneak());
  return node;
}

export function paintGroups(row, view, choice, hooks) {
  const items = view.attacks || [];
  const chosen = choice.chosen(view.current, items);
  row.view = view;
  const key = keyOf(view, chosen);
  if (row.dataset.key === key) return;
  row.dataset.key = key;
  clear(row);
  const again = () => paintGroups(row, row.view, choice, hooks);
  const isChosen = (item) => Boolean(view.active && chosen && item.id === chosen.id);
  const tileOf = (item) => {
    const node = hovered(tileNode(item), item, hooks);
    node.classList.toggle("chosen", isChosen(item));
    node.addEventListener("click", () => {
      if (!row.view.active || item.spent) return;
      if (aimOf(item) === "self") return hooks.onUse(item);
      choice.toggle(view.current, item.id);
      again();
    });
    return node;
  };
  const chooserFor = (group) => {
    const item = group.items.find(isChosen);
    if (!item || chosen.slots.length < 2) return null;
    return slotChooser(chosen, (level) => {
      choice.pickSlot(view.current, item.id, level);
      again();
    });
  };
  const groups = withSneak(barGroups(items, view.slots || []), view.sneak);
  if (view.dash && !groups.some((g) => g.key === "feature")) {
    groups.push({ key: "feature", head: "Features", sub: "", items: [] });
  }
  for (const group of groups) {
    const tiles = group.items.map(tileOf);
    if (group.key === "common" && view.sneak) tiles.unshift(sneakTile(view.sneak, hooks));
    if (group.key === "feature" && view.dash) {
      const note = dashItem(view.dash);
      tiles.push(hovered(tileNode(note, "info"), note, hooks));
    }
    row.append(groupNode(group, tiles, chooserFor(group)));
  }
}

// Outside a fight the Common group is always there, for Sneak (a hero of an old snapshot has no common move then).
function withSneak(groups, sneak) {
  if (!sneak || groups.some((group) => group.key === "common")) return groups;
  return [{ key: "common", head: "Common", sub: "", items: [] }, ...groups];
}
