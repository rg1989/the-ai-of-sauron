// The levels of the page's two layers of music, in ONE place. Nobody on this project can hear: these numbers were
// chosen from the old game's code and from what each layer is for, never by ear, and the owner's ear decides.
//
//   MUSIC_LEVEL      the music's volume at first (the title theme and a zone's music; a browser keeps its own in
//                    localStorage "music-volume", Settings > Sound > Music volume). The old game's 0.18.
//   DUCK             under a voice line the music plays at this part of its level. The old game's 0.12, left as it
//                    was: 0.18 becomes 0.0216, the music is almost silent while anyone speaks.
//   AMBIENCE_LEVEL   the ambience loop's volume at first, quieter than the music (localStorage "ambience-volume",
//                    Settings > Sound > Ambience volume).
//   AMBIENCE_DUCK    under a voice the ambience keeps half its level: wind under a voice does not hide the words.
//   INDOORS          the zone's outdoor loop while the party is indoors: its gain and a low-pass filter's cut-off.
//   storedLevel(key, fallback) -> 0..1      keepLevel(key, value)      this browser's own level (try: no storage)

export const MUSIC_LEVEL = 0.18;
export const DUCK = 0.12;
export const AMBIENCE_LEVEL = 0.1;
export const AMBIENCE_DUCK = 0.5;
export const INDOORS = { gain: 0.35, hz: 700 };
export const OPEN_HZ = 20000; // the filter wide open: the loop as it was made

export function storedLevel(key, fallback) {
  try {
    const text = globalThis.localStorage ? globalThis.localStorage.getItem(key) : null;
    const value = text === null ? NaN : Number(text);
    return Number.isFinite(value) && value >= 0 && value <= 1 ? value : fallback;
  } catch {
    return fallback;
  }
}

export function keepLevel(key, value) {
  try {
    if (globalThis.localStorage) globalThis.localStorage.setItem(key, String(value));
  } catch {
    // a page without storage keeps the level for this visit only
  }
}
