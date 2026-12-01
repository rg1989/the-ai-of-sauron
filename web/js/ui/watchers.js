// Who watches: a player with no hero (a spectator, the owner at watch.localhost) shows as watching, by the name
// they gave, else as "someone", never by their client id. Pure.
//
//   playerLabel(player) -> "Roman (host)", "Ana (watching)", "someone (watching, away)"
//   watchersLine(state, meId) -> "Watching: Ana, someone" | "You are watching" | ""   the online watchers in play

export function playerLabel(player) {
  const bits = [player.host ? "host" : null, player.watching ? "watching" : null];
  bits.push(player.online === false ? "away" : null);
  const shown = bits.filter(Boolean);
  const name = player.name || "someone";
  return shown.length ? `${name} (${shown.join(", ")})` : name;
}

export function watchersLine(state, meId) {
  const watching = ((state && state.players) || []).filter((p) => p.watching && p.online !== false);
  if (!watching.length) return "";
  const others = watching.filter((p) => p.id !== meId).map((p) => p.name || "someone");
  const me = watching.some((p) => p.id === meId);
  if (me) return others.length ? `You are watching, with ${others.join(", ")}` : "You are watching";
  return `Watching: ${others.join(", ")}`;
}
