// The submenus of the right click's menu (the owner, 2026-11-18: "group the spells and attacks (physical) into
// dropdowns that open on hover to make the main menu more lean"). A group row of the menu (ui/menu-groups.js:
// Attacks, Spells, Features) opens its rows beside it when the pointer has rested on it for a moment, or at once on
// a click. The submenu stays while the pointer is on its row or in it, and for a moment after, so crossing the gap
// never makes it flicker; resting on another group swaps them (one submenu at a time). It opens to the right of the
// menu, to the left when there is no room, and is kept inside the page at the top and the bottom edge. A row of it
// is a row like any other: a click does it and closes everything (ui/context-menu.js). A small head ("Cantrips",
// "Level 1 · 2 slots") stands over each part of the spells.
//
//   OPEN_MS, CLOSE_MS                        how long the pointer rests before it opens; how long it may be away
//   placeSub(row, menu, size, view) -> {left, top}   row, menu: their boxes; size: the submenu's {w, h}
//   opensLeft(menuRight, subWidth, viewWidth) -> bool   no room at the right: it opens to the left (the menu's
//     chevrons then point left: ui/context-menu.js sets the class "sub-left")
//   SUB_W                                    px, the submenu's width before it is measured
//   makeSubmenu({rowNode(row), timers}) -> {attach(root, groups), wire(node, group), away(node), hide(), isOpen()}
//     attach: after the menu was painted: the submenu's box goes into it, and a group that was open opens again
//     (groups: [[group, node]]); wire: a group row's hover and click; away: a plain row puts the submenu away.
//     While the pointer heads for the open submenu (the safe corridor: ui/menu-corridor.js) the rows it crosses
//     neither close it nor open another, until it stops for the close delay.

import { make, clear } from "./dom.js";
import { headingTo } from "./menu-corridor.js";

export const OPEN_MS = 120;
export const CLOSE_MS = 260;
export const SUB_W = 220;
const EDGE = 8; // px kept from the window's sides
const OVER = 4; // px the submenu stands over the menu's edge: no gap to cross
const LIFT = 6; // px above its row: the submenu's own padding, so its first row is level with the group's

function clamp(value, least, most) {
  return Math.round(Math.max(least, Math.min(most, value)));
}

export function opensLeft(menuRight, subWidth, viewWidth) {
  return menuRight - OVER + subWidth > viewWidth - EDGE;
}

export function placeSub(row, menu, size, view) {
  const right = menu.right - OVER;
  const left = opensLeft(menu.right, size.w, view.w) ? menu.left - size.w + OVER : right;
  return {
    left: clamp(left, EDGE, view.w - size.w - EDGE),
    top: clamp(row.top - LIFT, EDGE, view.h - size.h - EDGE),
  };
}

function boxOf(node) {
  return node.getBoundingClientRect ? node.getBoundingClientRect() : { left: 0, top: 0, right: 0, bottom: 0 };
}

function fill(box, group, rowNode) {
  clear(box);
  for (const row of group.rows) {
    box.append(row.head ? make("div", { className: "cm-subhead", text: row.head }) : rowNode(row));
  }
}

// Puts the submenu's box beside the menu, level with the group's row. Answers the side it opens to.
function place(box, menu, node) {
  const size = { w: box.offsetWidth || SUB_W, h: box.offsetHeight || 120 };
  const view = { w: globalThis.innerWidth || 1440, h: globalThis.innerHeight || 900 };
  const around = boxOf(menu);
  const spot = placeSub(boxOf(node), around, size, view);
  box.style.left = `${spot.left}px`;
  box.style.top = `${spot.top}px`;
  return spot.left < around.left ? "left" : "right";
}

// One planned deed at a time: a new plan replaces the old one; again(ms) plans the same deed anew.
function makePlanner(timers) {
  let pending = null;
  let deed = null;
  function cancel() {
    if (pending !== null) timers.clear(pending);
    pending = null;
    deed = null;
  }
  function plan(next, ms) {
    cancel();
    deed = next;
    pending = timers.set(() => {
      pending = null;
      deed = null;
      next();
    }, ms);
  }
  const again = (ms) => deed && plan(deed, ms);
  return { plan, cancel, again };
}

// The pointer over the menu: its last two positions, so the safe corridor can tell where it heads.
function makeTrack() {
  const track = { last: null, now: null };
  track.moved = (event) => {
    track.last = track.now;
    track.now = { x: event.clientX, y: event.clientY };
  };
  return track;
}

export function makeSubmenu({ rowNode, timers }) {
  const box = make("div", { className: "cm-sub", attrs: { role: "menu" } });
  const planner = makePlanner(timers);
  const track = makeTrack();
  let menu = null; // the menu's element
  let open = null; // {label, node, side}: the group whose rows show, and the side they open to
  box.hidden = true;

  const cancel = planner.cancel;
  const heading = () => Boolean(open) && headingTo(track.last, track.now, boxOf(box), open.side);

  // While the pointer heads for the open submenu (ui/menu-corridor.js) the rows it crosses wait: their deed (close
  // it, open another) is done only once the pointer has stopped for the close delay.
  const plan = (deed, ms) => planner.plan(deed, heading() ? Math.max(ms, CLOSE_MS) : ms);

  function moved(event) {
    track.moved(event);
    if (heading()) planner.again(CLOSE_MS);
  }

  function hide() {
    cancel();
    if (open) open.node.classList.remove("open");
    open = null;
    box.hidden = true;
    clear(box);
  }

  function show(node, group) {
    hide();
    node.classList.add("open");
    fill(box, group, rowNode);
    box.hidden = false;
    open = { label: group.label, node, side: place(box, menu, node) };
  }

  const isOn = (group) => Boolean(open && open.label === group.label);

  // Leaving a group row: a pending show is forgotten (plan replaces it), and the open submenu goes after a moment,
  // also one still open from another group.
  const left = () => (open ? plan(hide, CLOSE_MS) : cancel());

  function wire(node, group) {
    node.addEventListener("pointerenter", () =>
      isOn(group) ? cancel() : plan(() => show(node, group), OPEN_MS),
    );
    node.addEventListener("pointerleave", left);
    node.addEventListener("click", (event) => {
      if (event.stopPropagation) event.stopPropagation();
      show(node, group);
    });
  }

  function away(node) {
    node.addEventListener("pointerenter", () => open && plan(hide, CLOSE_MS));
  }

  // The menu was painted anew: the box goes back into it, and the group that was open opens again.
  function attach(root, groups) {
    const kept = open ? open.label : null;
    hide();
    if (menu !== root) root.addEventListener("pointermove", moved);
    menu = root;
    root.append(box);
    const again = groups.find(([group]) => group.label === kept);
    if (again) show(again[1], again[0]);
  }

  box.addEventListener("pointerenter", cancel);
  box.addEventListener("pointerleave", () => plan(hide, CLOSE_MS));
  return { attach, wire, away, hide, isOpen: () => Boolean(open) };
}
