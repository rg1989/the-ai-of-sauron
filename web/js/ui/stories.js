// "Choose your story": a grid of small cards, one a campaign of the snapshot's campaigns [{id, name, tone, overview,
// cover}] (owner, 2026-11-22: "smaller, nicer, minimal, so we could have many more"): its cover with its name and its
// genre over it (an 18+ badge on a mature act's), "Play this story", and "About this story", which folds out the
// overview, the tone and a mature act's notice (`notice`: "A story for adults: ..."). The cards are made again only
// when the campaigns change.
// By keyboard the buttons of the screen (each "Play this story", then Back) take the focus in turn: Up, Down and Tab
// move it, Enter presses the focused one; the first story has it when the screen opens.
//
//   makeStories(root, choose(id, event, button), back) -> {render(campaigns), first(), step(dir), pick()}
//     back: the screen's Back button

import { make, clear } from "./dom.js";

// The genre in a few words: the tone's first clause ("Gothic horror: slow dread ..." -> "Gothic horror").
export function tagOf(tone) {
  return String(tone || "")
    .split(/[:.;]/)[0]
    .trim();
}

function cover(campaign) {
  const node = make("div", { className: "cover" }, [
    campaign.notice
      ? make("span", { className: "badge", text: "18+", attrs: { title: campaign.notice } })
      : null,
    make("div", { className: "caption" }, [
      make("h3", { text: campaign.name || campaign.id }),
      make("span", { className: "tag", text: tagOf(campaign.tone) }),
    ]),
  ]);
  if (campaign.cover) node.style.backgroundImage = `url("${campaign.cover}")`;
  return node;
}

// The long words fold away until asked for: the story, its tone, and a mature story's notice.
function about(campaign) {
  return make("details", { className: "about" }, [
    make("summary", { text: "About this story" }),
    make("p", { text: campaign.overview || "" }),
    make("p", { className: "tone", text: campaign.tone || "" }),
    campaign.notice ? make("p", { className: "rating", text: campaign.notice }) : null,
  ]);
}

function card(campaign, choose) {
  const play = make("button", { className: "gold", text: "Play this story", attrs: { type: "button" } });
  play.dataset.sfx = "confirm";
  play.addEventListener("click", (event) => choose(campaign.id, event, play));
  return make("div", { className: "story-card" }, [
    cover(campaign),
    make("div", { className: "body" }, [play, about(campaign)]),
  ]);
}

export function makeStories(root, choose, back) {
  let shown = null;
  let at = 0;
  const buttons = () => [...root.querySelectorAll("button"), back].filter(Boolean);

  function mark(index) {
    const all = buttons();
    at = (index + all.length) % all.length;
    all.forEach((button, i) => button.classList.toggle("on", i === at)); // the keyboard's ring
    if (all[at].focus) all[at].focus({ preventScroll: true });
  }

  return {
    first: () => mark(0),
    step: (dir) => mark(at + dir),
    pick() {
      const all = buttons();
      if (all[at]) all[at].click();
    },
    render(campaigns) {
      const list = campaigns || [];
      const key = JSON.stringify(list);
      if (key === shown) return;
      shown = key;
      clear(root);
      for (const campaign of list) root.append(card(campaign, choose));
      if (!list.length) root.append(make("p", { className: "note", text: "No story is ready to play." }));
    },
  };
}
