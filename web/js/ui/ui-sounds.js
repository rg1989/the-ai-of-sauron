// Which interface sound a press on the page makes (docs/SPEC.md 5b; the sounds: play/sfx.js), as in the old game:
// every button clicks by itself; data-sfx="<name>" on an element picks another sound and data-sfx="none" is
// silent (its own code plays one, or it should make none); a disabled button is silent; a menu entry (.mm) or a
// [data-hover] element ticks when the pointer comes over it. The first press or key unlocks the sound.
//
//   soundOf(node) -> name | null          the sound of a click on that button or [data-sfx] element
//   wireUiSounds({target, sfx})           target: the document

const CLICKS = "[data-sfx], button";
const HOVERS = ".mm, [data-hover]";

export function soundOf(node) {
  if (!node || node.disabled || node.ariaDisabled === "true") return null;
  const name = (node.dataset && node.dataset.sfx) || "click";
  return name === "none" ? null : name;
}

export function wireUiSounds({ target, sfx }) {
  for (const type of ["pointerdown", "keydown"]) target.addEventListener(type, () => sfx.unlock(), true);
  target.addEventListener(
    "click",
    (event) => {
      const name = soundOf(event.target.closest ? event.target.closest(CLICKS) : null);
      if (name) sfx.play(name);
    },
    true,
  );
  target.addEventListener("pointerover", (event) => {
    const node = event.target.closest ? event.target.closest(HOVERS) : null;
    if (node && !node.disabled && !node.contains(event.relatedTarget)) sfx.play("hover");
  });
}
