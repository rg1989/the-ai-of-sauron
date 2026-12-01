// The sheet's Cast and Use buttons outside a fight (cast.js says which spells and features): for the hero's own
// player, a button on the spell's or the feature's row; a spell aimed at the hero itself with one way to cast goes
// at once; otherwise a box under the row asks the slot level (when several can cast it) and "On whom?" with the
// party's heroes and their hit points. The command is POST /api/attack {seat, attack, target, slot?} (the window's
// ask: a refusal shows in its line in the server's words); when the server takes it the window closes, so the
// roll card and the heal play on the board in view. The open box survives the sheet's redraws.
//
//   makeCastFor(figure, {state, controls, ask, close?}) -> castFor(id, name?) -> {button, panel} | null
//     name: the sheet's own name of the spell or feature (the turn-bar entry's may be lower case)

import { make, clear } from "../dom.js";
import { castables, castBody, castTargets, castWho } from "./cast.js";

const ORDINAL = { 1: "1st", 2: "2nd", 3: "3rd" };
let opened = null; // {hero, id, slot}: the box left open, kept across redraws

function slotWord(level) {
  return level === "free" ? "Free" : ORDINAL[level] || `${level}th`;
}

function button(text, title, onClick, className = "plain") {
  const node = make("button", { className, text, attrs: { type: "button", title } });
  node.addEventListener("click", (event) => {
    event.stopPropagation();
    onClick();
  });
  return node;
}

function slotRow(item, chosen, onSlot) {
  if (item.slots.length < 2) return null;
  const choices = item.slots.map((level) => {
    const node = button(
      slotWord(level),
      level === "free" ? "Its free cast" : `A ${slotWord(level)}-level slot`,
      () => onSlot(level),
    );
    node.classList.toggle("chosen", level === chosen);
    return node;
  });
  return make("div", { className: "sh-castrow" }, [make("small", { text: "Cast with" }), ...choices]);
}

function whoRow(item, figure, state, send) {
  if (item.aim === "self") {
    return make("div", { className: "sh-castrow" }, [
      button(`${item.verb} it`, `On ${figure.name}`, () => send(figure.id), "gold"),
    ]);
  }
  const heroes = castTargets(state).map((hero) => {
    const label = make("span", { text: hero.name });
    const hp = make("small", { text: `${hero.hp} / ${hero.max} hp` });
    const node = make("button", { className: "plain sh-castwho", attrs: { type: "button" } }, [label, hp]);
    node.addEventListener("click", (event) => {
      event.stopPropagation();
      send(hero.id);
    });
    return node;
  });
  return make("div", { className: "sh-castrow" }, [make("small", { text: "On whom?" }), ...heroes]);
}

function paintPanel(panel, item, ctx) {
  clear(panel);
  const isOpen = opened && opened.hero === ctx.figure.id && opened.id === item.id;
  panel.hidden = !isOpen;
  if (!isOpen) return;
  const repaint = () => paintPanel(panel, item, ctx);
  const onSlot = (level) => {
    opened = { ...opened, slot: level };
    repaint();
  };
  const send = (target) => {
    const slot = panelSlot(item);
    opened = null;
    repaint();
    ctx.cast(castBody(item, target, slot));
  };
  const close = button("Cancel", "Close this", () => {
    opened = null;
    repaint();
  });
  const parts = [
    make("b", { text: item.name }),
    slotRow(item, panelSlot(item), onSlot),
    whoRow(item, ctx.figure, ctx.state, send),
    make("div", { className: "sh-castrow" }, [close]),
  ];
  panel.append(...parts.filter(Boolean));
}

function panelSlot(item) {
  const kept = opened && opened.id === item.id ? opened.slot : null;
  return item.slots.includes(kept) ? kept : (item.slots[0] ?? null);
}

export function makeCastFor(figure, { state, controls, ask, close = () => {} }) {
  const casts = controls ? castables(figure, state) : new Map();
  if (opened && (opened.hero !== figure.id || !casts.has(opened.id))) opened = null;
  const cast = async (body) => {
    if (await ask("attack", body)) close();
  };
  const ctx = { figure, state, cast };
  return function castFor(id, name = null) {
    const found = casts.get(id);
    if (!found) return null;
    const item = name ? { ...found, name } : found;
    const panel = make("div", { className: "sh-castask" });
    const onClick = () => {
      const who = castWho(item, figure);
      if (who) return cast(castBody(item, who, null));
      const again = opened && opened.id === item.id;
      opened = again ? null : { hero: figure.id, id: item.id, slot: null };
      paintPanel(panel, item, ctx);
    };
    const title = item.spent ? item.why : `${item.verb} ${item.name}${item.note ? ` (${item.note})` : ""}`;
    const node = button(item.verb, title, onClick, "plain sh-castbtn");
    node.disabled = item.spent;
    paintPanel(panel, item, ctx);
    return { button: node, panel };
  };
}
