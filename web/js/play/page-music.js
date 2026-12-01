// The page's music: the title music (play/music.js) on the menu screens, and in play the zone music
// (play/zone-music.js) with the ambience under it (play/ambience.js), behind the one object the page already passes
// round (the backdrop, Settings > Sound, the probe). addZoneMusic adds them to the title music's object: want(on)
// is the backdrop's (on for a menu screen, off for play), so the zone music and the ambience play exactly while the
// title music does not; Sound on/off (it listens to the voice's mute, as the title music did), ?mute=1, the music
// volume and the first click (unlock) reach all; the ambience has its own level (music.ambience, kept in this
// browser: "ambience-volume"; every level is in play/music-levels.js); state().zone is the zone music's.
// makeMusic and neverFrom are passed on from play/music.js for main.js.
//
//   addZoneMusic(music, card, {voice, states, getJson?, makeAudio?, watchCard?, audioContext?}) -> music
//     card: the cutscene's title card element (ui/cutscene.js): the zone music hushes while it shows
//     audioContext: the ambience's audio graph (default: a new AudioContext unless ?mute=1; null: none)

import { getJson as fetchJson } from "../net/api.js";
import { makeAmbience } from "./ambience.js";
import { audioContext as newContext } from "./ambience-graph.js";
import { AMBIENCE_LEVEL, keepLevel, storedLevel } from "./music-levels.js";
import { makeMusicPlayer } from "./music-player.js";
import { makeZoneMusic } from "./zone-music.js";

export { makeMusic, neverFrom } from "./music.js";

const AMBIENCE_KEY = "ambience-volume";

// A cutscene's title card shows while its element is not hidden (ui/cutscene.js open).
function watchHidden(card) {
  return (fn) => {
    if (!card || typeof MutationObserver === "undefined") return;
    new MutationObserver(() => fn(!card.hidden)).observe(card, {
      attributes: true,
      attributeFilter: ["hidden"],
    });
  };
}

function ambienceOf(options, never, soundOn, makeAudio) {
  const context = "audioContext" in options ? options.audioContext : newContext(never);
  const volume = storedLevel(AMBIENCE_KEY, AMBIENCE_LEVEL);
  const ambience = makeAmbience({ makeAudio, context, never, soundOn, volume });
  const setVolume = ambience.setVolume;
  ambience.setVolume = (value) => {
    const number = Number(value);
    if (!Number.isFinite(number) || number < 0 || number > 1) return;
    keepLevel(AMBIENCE_KEY, number);
    setVolume(number);
  };
  return ambience;
}

export function addZoneMusic(music, card, options) {
  const { voice, states, getJson = fetchJson } = options;
  const title = { ...music };
  const { never, soundOn } = title.state();
  const makeAudio = options.makeAudio || (() => new Audio());
  const player = makeMusicPlayer({ makeAudio, never, soundOn, volume: title.volume() });
  const ambience = ambienceOf(options, never, soundOn, makeAudio);
  const watchCard = options.watchCard || watchHidden(card);
  const zone = makeZoneMusic({ player, ambience, states, voice, getJson, watchCard });
  Object.assign(music, {
    want(on) {
      title.want(on);
      zone.inPlay(!on);
    },
    unlock() {
      title.unlock();
      player.unlock();
      ambience.unlock();
    },
    setSoundOn(on) {
      title.setSoundOn(on);
      player.setSoundOn(on);
      ambience.setSoundOn(on);
    },
    setVolume(value) {
      title.setVolume(value);
      player.setVolume(title.volume());
    },
    ambience: { volume: ambience.volume, setVolume: ambience.setVolume },
    state: () => ({ ...title.state(), zone: zone.state() }),
  });
  voice.onMuted((muted) => music.setSoundOn(!muted));
  return music;
}
