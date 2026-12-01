// The HTTP side of the game (docs/contracts.md section 4). Every request carries X-Client. A POST answers
// {ok, status, data, error}: error is the server's reason, shown to the player as it is.
//
//   getJson(path) -> data | null
//   post(route, body) -> {ok, status, data, error}      route is the name after /api/ ("say", "walk", ...)
//   postAudio(seat, blob) -> {ok, status, data, error}  POST /api/talk?seat=N&ext=webm

import { clientId } from "./me.js";

function headers(extra = {}) {
  return { "X-Client": clientId(), ...extra };
}

async function answer(response) {
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  const error = response.ok ? null : (data && data.error) || `The server said ${response.status}.`;
  return { ok: response.ok && !(data && data.error), status: response.status, data, error };
}

function offline() {
  return { ok: false, status: 0, data: null, error: "The server does not answer." };
}

export async function getJson(path) {
  try {
    const response = await fetch(path, { headers: headers(), cache: "no-store" });
    return response.ok ? await response.json() : null;
  } catch {
    return null;
  }
}

export async function post(route, body = {}) {
  try {
    const response = await fetch(`/api/${route}`, {
      method: "POST",
      headers: headers({ "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    });
    return await answer(response);
  } catch {
    return offline();
  }
}

export async function postAudio(seat, blob, ext = "webm") {
  const kind = ext || "webm";
  const contentType = (blob && blob.type) || `audio/${kind}`;
  try {
    const response = await fetch(
      `/api/talk?seat=${encodeURIComponent(seat)}&ext=${encodeURIComponent(kind)}`,
      {
        method: "POST",
        headers: headers({ "Content-Type": contentType }),
        body: blob,
      },
    );
    return await answer(response);
  } catch {
    return offline();
  }
}
