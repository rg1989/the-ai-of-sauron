// This screen's side of the table's pause (docs/SPEC.md 5b, Pause; docs/contracts.md `paused`, POST /api/pause).
// In play, while this screen's game menu (or the settings opened from it) is open, it holds the play clock at once
// (play/clock.js: the beat queue, the voice, every timer of a beat and the figures stand still) and asks the server
// to pause; closing the last of them sends the pause off. Another player's pause (the newest snapshot's `paused`,
// read the moment it arrives, not when its beat plays) holds this screen too and shows "Paused: Nina opened the
// menu" over the board, with "Resume for everyone" on the host's screen. When the host resumes for everyone while
// this screen's menu is open, the menu closes.
//
//   makePause({clock, post, me, isHost(), onView(view), closeMenus()})
//     -> {menus(open), take(state), resumeAll(), whenSent() -> Promise, view()}
//     menus(open): this screen's game menu or its settings are open over the play screen (play/page-pause.js)
//     take(state): the newest snapshot (play/states.js latest)
//     view: {show, text, resume}   the paused mark (ui/paused.js)

export function pausedText(names) {
  const listed =
    names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0] || "A player";
  return `Paused: ${listed} opened the menu`;
}

// The pause requests of this screen, one after the other; `pausedAt` is the version the server answered my pause
// with (null until it answered, and after it ended).
function makeSender(post) {
  const sender = { pausedAt: null, sending: Promise.resolve() };
  sender.send = (body) => {
    if (body.on) sender.pausedAt = null;
    sender.sending = sender.sending.then(async () => {
      const answer = await post("pause", body);
      if (body.on && answer.ok && answer.data) sender.pausedAt = answer.data.v;
      return answer;
    });
    return sender.sending;
  };
  return sender;
}

export function makePause({ clock, post, me, isHost, onView = () => {}, closeMenus = () => {} }) {
  let latest = null;
  let open = false; // this screen's menu or settings, in play
  let sentOn = false; // the server was asked to count this player as pausing
  const sender = makeSender(post);
  const send = sender.send;

  const inPlay = () => Boolean(latest && latest.phase === "play");
  const pausers = () => (inPlay() && latest.paused ? latest.paused.by || [] : []);
  const namesMe = () => Boolean(me.name) && pausers().includes(me.name);

  function view() {
    const shown = pausers().length > 0 && !open;
    return { show: shown, text: shown ? pausedText(pausers()) : "", resume: shown && Boolean(isHost()) };
  }

  function apply() {
    if (open || pausers().length) clock.hold();
    else clock.release();
    onView(view());
  }

  function menus(isOpen) {
    const now = Boolean(isOpen) && inPlay();
    if (now === open) return;
    open = now;
    if (open && !sentOn) {
      sentOn = true;
      send({ on: true });
    } else if (!open && sentOn) {
      sentOn = false;
      send({ on: false });
    }
    apply();
  }

  // The host resumed for everyone: a snapshot newer than my pause in which nobody pauses (only the host's resume
  // ends my pause while my screen is here). Not by my name: a page may not know the name the server holds.
  function resumedByHost(state) {
    return open && sender.pausedAt !== null && state.v > sender.pausedAt && pausers().length === 0;
  }

  function take(state) {
    if (!state) return;
    latest = state;
    if (!inPlay() && open) {
      open = false;
      sentOn = false;
    }
    if (resumedByHost(state)) {
      sentOn = false;
      sender.pausedAt = null;
      closeMenus();
    } else if (!open && namesMe()) {
      send({ on: false }); // my pause off was lost or is on its way: saying it again changes nothing on the server
    }
    apply();
  }

  return {
    menus,
    take,
    resumeAll: () => send({ on: false, all: true }),
    whenSent: () => sender.sending,
    view,
  };
}
