// Who this screen is. A browser client id kept in localStorage goes with every request (X-Client) and with the
// event stream (?client=); the server turns it into a player id (GET /api/me). Two seats on one Mac use two
// origins (localhost and guest.localhost), so each has its own localStorage and its own id. ?name=<x> sets the
// player's name (for scripted screens). ?client=<id> sets the id itself, so a scripted screen is the same player as
// the bot that drives its seat (it is stored, so a reload keeps it). No cookies: the hub's gate strips them. The
// name this page gave (localStorage "name") is given again at boot to a server that does not know it (a restart).
//
//   clientId() -> string          nameFromUrl() -> string | null
//   keepName(name), keptName() -> string | null
//   nameToSend({url, server, kept}) -> the name to send at boot, or null
//   pickClientId(search, stored) -> the URL's client id if it has a usable one, else `stored`

const KEY = "clientId";

function newId() {
  const random =
    globalThis.crypto && crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2);
  return `c-${random.replace(/-/g, "").slice(0, 12)}`;
}

const USABLE = /^[A-Za-z0-9_.:-]+$/;

export function pickClientId(search, stored) {
  const asked = (new URLSearchParams(search || "").get("client") || "").trim().slice(0, 64);
  return asked && USABLE.test(asked) ? asked : stored;
}

let cached = null;

export function clientId() {
  if (cached) return cached;
  const search = globalThis.location ? location.search : "";
  try {
    cached = pickClientId(search, localStorage.getItem(KEY)) || newId();
    localStorage.setItem(KEY, cached);
  } catch {
    cached = pickClientId(search, null) || newId();
  }
  return cached;
}

export function nameFromUrl() {
  const name = new URLSearchParams(location.search).get("name");
  return name && name.trim() ? name.trim().slice(0, 24) : null;
}

const NAME_KEY = "name";

export function keepName(name) {
  const text = String(name || "")
    .trim()
    .slice(0, 24);
  if (!text) return;
  try {
    localStorage.setItem(NAME_KEY, text);
  } catch {
    // a page without storage gives its name again by hand
  }
}

export function keptName() {
  try {
    const text = localStorage.getItem(NAME_KEY);
    return text && text.trim() ? text.trim() : null;
  } catch {
    return null;
  }
}

export function nameToSend({ url, server, kept }) {
  if (url) return url;
  return !server && kept ? kept : null;
}
