// The lobby, "Gather your party" (phase "lobby"; docs/SPEC.md 5b): the story's name, my name (editable), the ready
// heroes as cards (portrait if there is one, name, species and class; a taken one shows who took it), Take / Leave,
// Begin and Back for the host (Back sends "menu": every screen goes back to its menu), and in a multiplayer lobby
// the host's "Invite friends" box (ui/invite.js). In a solo game only the host takes heroes: a guest has no Take
// and reads that the host plays alone. Everything comes from the latest snapshot: its "ready" list, its seats, its
// mode, campaign and invite. The hero cards are made again only when what they show changes, so a state that
// arrives while the mouse is down on Take does not lose the click. The waiting line (guests) and the note (a
// refusal's reason) are separate lines.
//
//   makeLobby({name, heroes, players, wait, note, begin, back?, story?, invite?, meId(), post, copy?})
//     -> {render(latest), setName(text)}
//     copy(text) -> Promise: the invite's Copy (the clipboard by default)

import { make, clear } from "./dom.js";
import { lobbyCards, isHost } from "./seats.js";
import { playerLabel } from "./watchers.js";
import { renderInvite } from "./invite.js";

const pictures = new Map(); // portrait url -> true once it loaded (a hero without one shows a plain panel)

function picture(card) {
  const pic = make("div", { className: "pic" });
  const paint = () => (pic.style.backgroundImage = `url("${card.portrait}")`);
  if (pictures.get(card.portrait)) {
    paint();
    return pic;
  }
  const probe = new Image();
  probe.onload = () => {
    pictures.set(card.portrait, true);
    paint();
  };
  probe.src = card.portrait;
  return pic;
}

function playersLine(state) {
  const players = state.players || [];
  if (!players.length) return [];
  const names = players.map((p) => make("b", { text: playerLabel(p) }));
  const line = [make("span", { text: "At the table: " })];
  names.forEach((name, i) => line.push(i ? make("span", { text: ", " }) : null, name));
  return line;
}

function heroCard(card, haveSeat, act, canTake) {
  const mine = card.mySeat !== null;
  const node = make("div", { className: "hero-card" }, [picture(card)]);
  node.classList.toggle("mine", mine);
  node.classList.toggle("other", Boolean(card.taken_by) && !mine);
  const row = make("div", { className: "row" });
  const taken = mine ? "Yours" : `Taken by ${card.taken_by}`;
  if (card.taken_by) row.append(make("span", { className: "taken", text: taken }));
  else row.append(make("span"));
  if (mine) row.append(button("Leave", () => act("unclaim", { seat: card.mySeat })));
  else if (!card.taken_by && canTake)
    row.append(button(haveSeat ? "Also play" : "Take", () => act("claim", { hero: card.id })));
  node.append(
    make("div", { className: "body" }, [
      make("b", { text: card.name }),
      make("small", { text: card.line }),
      mine ? nameBox(card, act) : null,
      row,
    ]),
  );
  return node;
}

// My hero's own name (owner, 2026-11-22): one hero model, many characters, each with its own saves. Sent when the
// box is left or Enter is pressed; an empty box gives the hero's own name back.
function nameBox(card, act) {
  const box = make("input", {
    className: "hero-name",
    attrs: {
      "maxlength": "24",
      "placeholder": "Your character's name",
      "aria-label": "Your character's name",
    },
  });
  box.value = card.hero_name || "";
  box.addEventListener("change", () => act("hero_name", { seat: card.mySeat, name: box.value.trim() }));
  box.addEventListener("keydown", (event) => event.key === "Enter" && box.blur());
  return box;
}

function button(text, onClick) {
  const node = make("button", { className: text === "Take" ? "gold" : "plain", text });
  node.addEventListener("click", onClick);
  return node;
}

// The host's name; a host with no name yet is "the host" ("The host" at the start of a sentence).
function hostName(state, start = false) {
  const host = (state.players || []).find((p) => p.host);
  if (host && host.name) return host.name;
  return start ? "The host" : "the host";
}

// A guest at a multiplayer table with no name is asked for one in the name field (menu critic: guests showed as
// "someone").
const ASK = "Type your name, so the table knows who you are.";

function wantsName(state, host, meId) {
  if (host || state.mode !== "multiplayer") return false;
  const mine = (state.players || []).find((p) => p.id === meId);
  return Boolean(mine) && !mine.name;
}

// The name field asks (a gold edge, "Type your name") while asking; it takes the focus the first time it asks, not
// at every snapshot.
function makeNameAsk(name) {
  let askedOnce = false;
  return function askName(asking) {
    name.classList.toggle("ask", asking);
    name.placeholder = asking ? "Type your name" : "";
    if (!asking || askedOnce) return;
    askedOnce = true;
    name.focus();
  };
}

function waitingLine(state, host, asking) {
  if (host) return "";
  if (asking) return ASK;
  if (state.mode === "solo") return `This is ${hostName(state)}'s solo game. You can watch.`;
  return `${hostName(state, true)} begins the game when everyone has a hero.`;
}

function clipboard(text) {
  return navigator.clipboard.writeText(text);
}

// The invite box is made again only when the invite changes (a Copy keeps its "Copied").
function makeInvitePaint(invite, copy) {
  let shown = null;
  return function paintInvite(value) {
    const key = JSON.stringify(value);
    if (key === shown) return;
    shown = key;
    renderInvite(invite, value, copy);
  };
}

function spare() {
  return document.createElement("div"); // a part an older page or a test does not have
}

export function makeLobby(parts) {
  const { name, heroes, players, wait, note, begin, meId, post } = parts;
  const { back = spare(), story = spare(), invite = spare(), copy = clipboard } = parts;
  let shownCards = null; // what the hero cards show now
  const askName = makeNameAsk(name);
  const paintInvite = makeInvitePaint(invite, copy);
  const act = async (route, body) => {
    const answer = await post(route, body);
    note.textContent = answer.ok ? "" : answer.error;
  };

  function render(state) {
    const host = isHost(state, meId());
    const canTake = host || state.mode !== "solo";
    const cards = lobbyCards(state, meId());
    const haveSeat = cards.some((c) => c.mySeat !== null);
    const key = JSON.stringify([cards, haveSeat, canTake]);
    if (key !== shownCards) {
      shownCards = key;
      clear(heroes);
      for (const card of cards) heroes.append(heroCard(card, haveSeat, act, canTake));
    }
    clear(players);
    players.append(...playersLine(state).filter(Boolean));
    showMyName(state);
    const asking = wantsName(state, host, meId()) && !name.value.trim();
    askName(asking);
    begin.hidden = !host;
    back.hidden = !host;
    story.textContent = state.campaign && state.campaign.name ? state.campaign.name : "";
    wait.textContent = waitingLine(state, host, asking);
    paintInvite(host && state.mode === "multiplayer" ? state.invite || null : null);
  }

  // An empty name field shows my name as the table knows it (given in Multiplayer's name question, or on another
  // tab); a field being typed in is left alone.
  function showMyName(state) {
    const mine = (state.players || []).find((p) => p.id === meId());
    if (name.value || !mine || !mine.name || document.activeElement === name) return;
    name.value = mine.name;
    name.dataset.saved = mine.name;
  }

  const saveName = () => {
    const text = name.value.trim();
    if (text && text !== name.dataset.saved) {
      name.dataset.saved = text;
      act("name", { name: text });
    }
  };
  name.addEventListener("change", saveName);
  name.addEventListener("keydown", (event) => event.key === "Enter" && name.blur());
  begin.addEventListener("click", () => act("begin", {}));
  back.addEventListener("click", () => act("menu", {}));

  return {
    render,
    setName(text) {
      name.value = text;
      name.dataset.saved = text;
    },
  };
}
