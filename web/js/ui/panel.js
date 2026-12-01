// The action panel at the foot of the play screen (docs/action-panel.md section 1), in #turnbar: the hero at the
// left (portrait, health, AC, marks; a click opens its sheet), what is left this turn above the tiles (the action
// disc, the bonus triangle, the squares, the slot diamonds: only on my turn in a fight), the tiles in their groups
// (ui/panel-tiles.js), the big round End turn at the right (only on my turn, always enabled: the server decides).
// On another's turn the panel shows my hero dimmed with whose turn it is over the tiles; outside a fight it is
// calmer (no economy, no End turn). A tile's card opens on hover (ui/panel-tip.js), and what the tile would spend
// glows. End turn asks once a turn; a turn that leaves the panel (another's turn, the fight's end, a New game) lets
// the next one ask again (LESSONS R40). The parts are made once and only updated, so a state that arrives while
// the mouse is down on End turn never loses the click. The chosen entry (ui/attacks.js) belongs to its moment: the
// panel tells the choice which (my turn of a round, another's turn, outside a fight), and a new one lets go of it.
//
//   makePanel({root, heroRoot?, choice, tip, onEndTurn(seat), onUse(seat, item), onHero(heroId), onSneak(seat, on)})
//     heroRoot: the hero card of its own (portrait, health, AC, the squares left on my turn); none: in the panel
//     -> {render(view | null)}   onSneak: the Sneak tile outside a fight asks for the other way
//     view: ui/panel-view.js panelView; choice: ui/attacks.js makeAttackChoice(); tip: ui/panel-tip.js makeTip

import { make, clear } from "./dom.js";
import { paintGroups } from "./panel-tiles.js";
import { iconOf, iconUrl } from "./icons.js";
import { UI_ICONS } from "./icon-names.js";
import { makeGauges } from "./hero-gauges.js";

const MAX_SQUARES = 12;

function heroParts() {
  const parts = {
    face: make("img", { className: "face", attrs: { alt: "", draggable: "false" } }),
    name: make("span", { className: "hero-name" }),
    fill: make("i", { className: "hp-fill" }),
    hpText: make("span", { className: "hp-text" }),
    ac: make("span", { className: "ac" }),
    moves: make("span", { className: "hero-moves" }),
    marks: make("span", { className: "marks" }),
  };
  const hp = make("span", { className: "hp" }, [parts.fill, parts.hpText]);
  const ring = make("span", { className: "portrait" }, [parts.face]);
  const stats = make("span", { className: "stats" }, [parts.ac, parts.moves]);
  parts.node = make("button", { className: "hero", attrs: { type: "button", title: "Character sheet" } }, [
    ring,
    parts.name,
    hp,
    stats,
    parts.marks,
  ]);
  return parts;
}

function econParts() {
  const parts = {
    title: make("span", { className: "title" }),
    disc: make("i", { className: "disc" }),
    tri: make("i", { className: "tri" }),
    squares: make("span", { className: "squares" }),
    movesText: make("span", { className: "moves-text" }),
    slots: make("span", { className: "slotpips" }),
  };
  const stat = (mark, word) => make("span", { className: "stat" }, [mark, make("span", { text: word })]);
  parts.node = make("div", { className: "econ" }, [
    parts.title,
    stat(parts.disc, "Action"),
    stat(parts.tri, "Bonus"),
    make("span", { className: "stat moves" }, [parts.squares, parts.movesText]),
    parts.slots,
  ]);
  return parts;
}

function endButton(onEnd) {
  const glyph = make("i", { className: "end-glyph" });
  glyph.style.setProperty("--icon", `url("${iconUrl(UI_ICONS.endTurn)}")`);
  const node = make("button", { className: "end", attrs: { type: "button", title: "End turn" } }, [
    glyph,
    make("span", { className: "end-label", text: "End turn" }),
  ]);
  node.addEventListener("click", onEnd);
  return node;
}

// The hero in the bar, or in its round card of its own with the rings of health and movement (owner, 2026-11-22).
function placeHero(hero, root, heroRoot) {
  if (!heroRoot) {
    root.append(hero.node);
    return null;
  }
  const gauges = makeGauges();
  hero.node.append(gauges.node); // under the portrait by its place (css/hero-card.css)
  heroRoot.append(hero.node);
  return gauges;
}

// The panel (and the hero card) shown or hidden, and marked with the moment: my turn, another's, or calm.
function showMode(nodes, view) {
  for (const node of nodes) {
    node.hidden = !view;
    for (const mode of ["mine", "theirs", "calm"]) node.classList.remove(mode);
    if (view) node.classList.add({ turn: "mine", wait: "theirs", calm: "calm" }[view.mode]);
  }
}

// The round card's rings: health, and the squares left to walk on my turn in a fight (else none: the ring dims).
function gaugeShares(view) {
  const { hp, max_hp: max } = view.hero;
  const economy = view.economy;
  return {
    health: max ? hp / max : 0,
    moves: economy && economy.speed ? economy.moves / economy.speed : null,
  };
}

// The squares left to walk this turn, on the hero card: only on my turn in a fight, where it counts.
function paintMoves(parts, economy) {
  parts.moves.hidden = !economy;
  if (economy) parts.moves.textContent = `Move ${economy.moves} / ${economy.speed}`;
}

function paintHero(parts, hero) {
  if (parts.face.dataset.src !== hero.portrait) {
    parts.face.dataset.src = hero.portrait;
    parts.face.setAttribute("src", hero.portrait);
  }
  parts.name.textContent = hero.name;
  const share = hero.max_hp ? Math.max(0, Math.min(1, hero.hp / hero.max_hp)) : 0;
  parts.fill.style.width = `${Math.round(share * 100)}%`;
  parts.fill.classList.toggle("low", share <= 0.3);
  parts.fill.classList.toggle("mid", share > 0.3 && share <= 0.6);
  parts.hpText.textContent = hero.max_hp ? `${hero.hp} / ${hero.max_hp}` : "";
  parts.node.querySelector?.(".stats")?.setAttribute("data-hp", parts.hpText.textContent); // the round card's
  parts.ac.textContent = hero.ac === null ? "" : `AC ${hero.ac}`;
  clear(parts.marks);
  parts.marks.append(
    ...hero.marks.map((m) => make("span", { className: `mark mark-${m.key}`, text: m.text })),
  );
}

function squaresOf(economy) {
  const total = Math.min(MAX_SQUARES, Math.max(economy.speed || 0, economy.moves || 0));
  const left = Math.min(total, economy.moves || 0);
  const pips = [];
  for (let i = 0; i < total; i++) pips.push(make("i", { className: i < left ? "" : "spent" }));
  return pips;
}

function slotPips(slots) {
  return slots.map((slot) => {
    const diamonds = [];
    for (let i = 0; i < slot.max; i++) {
      const node = make("i", { className: i < slot.left ? "dia" : "dia spent" });
      node.dataset.level = String(slot.level);
      diamonds.push(node);
    }
    const label = make("small", { text: `Lv ${slot.level}` });
    return make(
      "span",
      { className: "slv", attrs: { title: `Level ${slot.level} slots: ${slot.left} of ${slot.max} left` } },
      [label, ...diamonds],
    );
  });
}

function paintEcon(parts, view) {
  const economy = view.economy;
  parts.node.hidden = !economy;
  if (!economy) return;
  parts.title.textContent = "Your turn";
  parts.disc.classList.toggle("used", economy.action === "used");
  parts.tri.classList.toggle("used", economy.bonus === "used");
  clear(parts.squares);
  parts.squares.append(...squaresOf(economy));
  const word = economy.speed === 1 ? "square" : "squares";
  parts.movesText.textContent = `${economy.moves} / ${economy.speed} ${word}`;
  clear(parts.slots);
  parts.slots.append(...slotPips(economy.slots || []));
}

// The slot level a tile would spend: the chosen level of the chosen spell, else its first; none for a free cast.
function levelOf(view, choice, item) {
  const chosen = choice.chosen(view.current, view.attacks || []);
  const level = chosen && chosen.id === item.id ? chosen.slot : (item.slots || [])[0];
  return typeof level === "number" ? level : null;
}

function glow(parts, view, choice, item) {
  const mine = Boolean(item && view && view.economy);
  parts.disc.classList.toggle("glow", mine && item.cost === "action" && !item.spent);
  parts.tri.classList.toggle("glow", mine && item.cost === "bonus" && !item.spent);
  const level = mine && !item.spent ? levelOf(view, choice, item) : null;
  const all = [...parts.slots.querySelectorAll(".dia")];
  const full = all.filter((d) => !d.classList.contains("spent"));
  const lit = full.filter((d) => d.dataset.level === String(level)).at(-1);
  for (const node of all) node.classList.toggle("glow", node === lit);
}

// My turn on the panel as "<round>:<current>", or null; a new one forgets that End turn was pressed.
function holdTurn(state, view) {
  const turn = view && view.mine ? `${view.round}:${view.current}` : null;
  if (turn !== state.turn) state.sent = null;
  state.turn = turn;
}

// A long row of tiles scrolls sideways under the mouse wheel too (most mice have no sideways wheel).
function wheelSideways(row, event) {
  if (row.scrollWidth <= row.clientWidth || Math.abs(event.deltaX) >= Math.abs(event.deltaY)) return;
  row.scrollLeft += event.deltaY;
  event.preventDefault();
}

function endTurnClick(state, onEndTurn) {
  return () => {
    const turn = state.turn;
    if (state.sent === turn) return; // asked already this turn (play-3 h08)
    state.sent = turn;
    let result;
    try {
      result = onEndTurn(state.seat);
    } catch {
      state.sent = null;
      return;
    }
    if (result === false) state.sent = null;
    else if (result && typeof result.then === "function") {
      result.then(
        (ok) => ok === false && state.sent === turn && (state.sent = null),
        () => state.sent === turn && (state.sent = null),
      );
    }
  };
}

export function makePanel({
  root,
  heroRoot = null,
  choice,
  tip,
  onEndTurn,
  onUse = () => {},
  onHero = () => {},
  onSneak = () => {},
}) {
  const state = { view: null, seat: null, turn: null, sent: null };
  const hero = heroParts();
  const econ = econParts();
  const groups = make("div", { className: "groups" });
  groups.addEventListener("wheel", (event) => wheelSideways(groups, event), { passive: false });
  const over = make("div", { className: "over" });
  const end = endButton(endTurnClick(state, onEndTurn));
  hero.node.addEventListener("click", () => state.view && onHero(state.view.hero.id));
  const middle = make("div", { className: "mid" }, [
    econ.node,
    make("div", { className: "deckrow" }, [groups, over]),
  ]);
  const gauges = placeHero(hero, root, heroRoot);
  root.append(middle, end);

  const hooks = {
    onUse: (item) => state.view && onUse(state.seat, item),
    onSneak: () => state.view?.sneak && onSneak(state.view.sneak.seat, !state.view.sneak.on),
    onHover(item, node) {
      const view = state.view;
      const waiting = view && view.mode === "wait" ? view.title : "";
      tip.show(item, node, { waiting, tint: iconOf(item).tint, above: root });
      glow(econ, view, choice, item);
    },
    onLeave() {
      tip.hide();
      glow(econ, state.view, choice, null);
    },
  };

  function render(view) {
    holdTurn(state, view);
    choice.scope(view ? `${view.mode}:${view.round ?? ""}` : ""); // the end of my turn, a fight's start or end
    state.view = view;
    showMode(heroRoot ? [root, heroRoot] : [root], view);
    if (!view) return tip.hide();
    state.seat = view.seat ?? (view.endTurn ? view.endTurn.seat : null);
    paintHero(hero, view.hero);
    paintMoves(hero, view.economy);
    if (gauges) gauges.paint(gaugeShares(view));
    paintEcon(econ, view);
    over.textContent = view.mode === "wait" ? view.title : "";
    over.hidden = !over.textContent;
    end.hidden = !view.endTurn;
    end.classList.toggle("ready", Boolean(view.economy && view.economy.action === "used"));
    paintGroups(groups, view, choice, hooks);
  }

  return { render };
}
