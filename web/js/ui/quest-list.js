// The quest list, at the top of the story drawer: the old game's quest book (archive web/js/play/notices.js), a
// pinned paper notice a quest, its name and summary; a done one wears a "Done" stamp and stands below the open ones.
// It reads the snapshot's `quests` ({id, name, summary, state}: the quests the party knows, open or done; a hidden
// one is not sent until it opens). The notices are made again only when the quests change.
//
//   questRows(state) -> [{id, name, summary, done}]   the open quests in the act's order, then the done ones
//   makeQuestList(root) -> {render(state)}

import { make, clear } from "./dom.js";

const EMPTY = "Nothing pinned up yet.";

function row(quest) {
  return {
    id: quest.id,
    name: quest.name || quest.id,
    summary: quest.summary || "",
    done: quest.state === "done",
  };
}

export function questRows(state) {
  const known = ((state && state.quests) || []).filter((q) => q.state === "open" || q.state === "done");
  const rows = known.map(row);
  return [...rows.filter((q) => !q.done), ...rows.filter((q) => q.done)];
}

function notice(quest) {
  const node = make("li", { className: quest.done ? "quest done" : "quest" }, [
    make("span", { className: "pin" }),
    make("h4", { text: quest.name }),
    quest.summary ? make("p", { text: quest.summary }) : null,
    quest.done ? make("span", { className: "stamp", text: "Done" }) : null,
  ]);
  node.dataset.quest = quest.id;
  return node;
}

export function makeQuestList(root) {
  let shownKey = null;
  const head = make("h3", { className: "quests-head", text: "Quests" });
  const board = make("ol", { className: "quest-board" });
  root.append(head, board);

  function render(state) {
    const rows = questRows(state);
    const key = JSON.stringify(rows);
    if (key === shownKey) return;
    shownKey = key;
    clear(board);
    if (!rows.length) board.append(make("li", { className: "quest-empty", text: EMPTY }));
    for (const quest of rows) board.append(notice(quest));
  }

  return { render };
}
