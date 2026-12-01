// The two snapshots wired to the page's parts. The newest state renders the game menus, the play screen, the
// settings, the hero windows, the open right-click menu and the rest note; the shown beat renders the play screen.
// The open right-click menu is built from both (ui/panel-view.js: a turn shows once its beat plays), so each of
// them repaints it: a menu opened as my turn begins on the screen is not left dim.
//
//   wireStates(states, {pageMenus, screen, settings, heroes, rightClick, restNote})
//     states: play/states.js (onLatest(fn(state, before)), onShown(fn(state))); rightClick: play/right-click.js

export function wireStates(states, parts) {
  const { pageMenus, screen, settings, heroes, rightClick, restNote } = parts;
  states.onLatest((state, before) => {
    pageMenus.latest(state, before);
    screen.latest(state);
    settings.render(state);
    heroes.render(state);
    rightClick.refresh();
    restNote.render(state);
  });
  states.onShown((state) => {
    screen.shown(state);
    rightClick.refresh();
  });
}
