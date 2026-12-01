// The "Invite friends" box of a multiplayer lobby, from the snapshot's invite {url, lan, here} (docs/SPEC.md 5b):
// a row an address that applies (the hub address, the same-Wi-Fi address, the second window on this Mac), each
// with Copy, and one plain line of how to let a second computer in when there is no address for one. The server
// never opens itself to the network on its own; this box only says what it already listens on.
//
//   renderInvite(root, invite | null, copy(text) -> Promise) -> void      no invite: the box hides

import { make, clear } from "./dom.js";

const ROWS = [
  ["url", "Friends anywhere"],
  ["lan", "Same Wi-Fi (typing only, no microphone)"],
  ["here", "A second window on this computer"],
];

const HOW =
  "To let a friend's computer in: on the same Wi-Fi, start the game with make play-lan; " +
  "from anywhere, run it behind the games hub.";

// The older way to copy, for a window the clipboard refuses (no focus): select the address and copy the selection.
// The address stays selected, so when this fails too the player can copy it by hand.
function copySelected(code) {
  try {
    const selection = globalThis.getSelection ? globalThis.getSelection() : null;
    if (!selection) return false;
    selection.selectAllChildren(code);
    return Boolean(document.execCommand && document.execCommand("copy"));
  } catch {
    return false;
  }
}

function copyButton(text, copy, code) {
  const button = make("button", { className: "plain", text: "Copy", attrs: { type: "button" } });
  button.addEventListener("click", async () => {
    try {
      await copy(text);
      button.textContent = "Copied";
    } catch {
      button.textContent = copySelected(code) ? "Copied" : "Select and copy it";
    }
  });
  return button;
}

function row(label, address, copy) {
  const code = make("code", { text: address });
  return make("div", { className: "invite-row" }, [
    make("span", { className: "invite-label", text: label }),
    code,
    copyButton(address, copy, code),
  ]);
}

export function renderInvite(root, invite, copy) {
  clear(root);
  root.hidden = !invite;
  if (!invite) return;
  root.append(make("b", { className: "invite-head", text: "Invite friends" }));
  for (const [key, label] of ROWS) if (invite[key]) root.append(row(label, invite[key], copy));
  if (!invite.url && !invite.lan) root.append(make("p", { className: "invite-how", text: HOW }));
}
