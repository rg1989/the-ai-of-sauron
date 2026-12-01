// A click on a party card opens that hero's character sheet (docs/heroes.md section 6): the cards carry their
// hero's id (ui/party.js, data-hero).
//
//   wirePartyClicks(root, open(heroId))

function cardOf(node, root) {
  for (let at = node; at && at !== root; at = at.parentNode || at.parent) {
    if (at.dataset && at.dataset.hero) return at;
  }
  return null;
}

export function wirePartyClicks(root, open) {
  root.addEventListener("click", (event) => {
    const card = cardOf(event.target, root);
    if (card) open(card.dataset.hero);
  });
}
