// The backdrop of the menu screens (docs/SPEC.md 5b), as the old game had it (its web/js/menus/title.js menuArt):
// the old title pictures behind the title, the story selector, the name question, the party screen and the guest's
// waiting screen. Two layers crossfade (the CSS fades their opacity and drifts them slowly, web/css/title.css); the
// title shows its picture sharp, the other screens soft. In play the backdrop is hidden. A picture that does not
// load is a fault the page shows, never a silent blank.
//
//   artOf(view) -> a picture's URL, or null (play, boot)
//   makeMenuArt({root, layers: [a, b], loadImage(url) -> Promise?, onFault(text)}) -> {show(view)}

const ART = {
  title: "/art/title/eye-3.jpg",
  waiting: "/art/title/eye-3.jpg",
  stories: "/art/title/harbor.jpg",
  name: "/art/title/gate.jpg",
  lobby: "/art/title/gate.jpg",
  saves: "/art/title/vista.jpg", // the Load screen (owner, 2026-11-22: "we are lacking a backdrop there")
};

export function artOf(view) {
  return ART[view] || null;
}

function browserImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = resolve;
    image.onerror = reject;
    image.src = url;
  });
}

export function makeMenuArt({ root, layers, loadImage = browserImage, onFault = () => {} }) {
  let wanted = null;
  const shownLayer = () => layers.find((layer) => layer.classList.contains("show")) || null;

  function paint(url) {
    if (url !== wanted) return; // the page moved on while it loaded
    const before = shownLayer();
    const next = before === layers[0] ? layers[1] : layers[0];
    next.style.backgroundImage = `url("${url}")`;
    next.dataset.url = url;
    next.classList.add("show");
    if (before) before.classList.remove("show");
  }

  return {
    show(view) {
      const url = artOf(view);
      root.hidden = !url;
      if (!url) return;
      root.classList.toggle("soft", view !== "title");
      if (url === wanted) return;
      wanted = url;
      const before = shownLayer();
      if (before && before.dataset.url === url) return;
      loadImage(url).then(
        () => paint(url),
        () => onFault(`A picture of the menus did not load (${url}).`),
      );
    },
  };
}
