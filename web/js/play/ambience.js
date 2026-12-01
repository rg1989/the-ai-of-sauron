// The ambience layer: two loops under the music, each a music player of its own (play/music-player.js: the fades
// from one folder to the next, Sound off, ?mute=1, the first click), at the ambience's level (play/music-levels.js
// AMBIENCE_LEVEL, its own slider in Settings > Sound) and ducked to AMBIENCE_DUCK under a voice. The outdoor loop
// (the zone's) runs through the muffle of the page's audio graph (play/ambience-graph.js): indoors it goes on,
// hushed and muffled, while the indoor loop (the place's, the hearth of the inn) plays open. It chooses nothing:
// play/ambience-choice.js does.
//
//   makeAmbience({makeAudio, context, every?, never?, soundOn?, volume?})
//     -> {set(choice, why), hush(on, why), duck(on), setSoundOn(on), volume(), setVolume(0..1), unlock(), state()}
//     choice: ambienceFor's {outdoor, muffled, indoor}

import { AMBIENCE_DUCK, AMBIENCE_LEVEL } from "./music-levels.js";
import { makeMuffle } from "./ambience-graph.js";
import { makeMusicPlayer } from "./music-player.js";

function layers(options, muffle) {
  const { makeAudio, every, never = false, soundOn = true, volume } = options;
  const common = { every, never, soundOn, volume, duck: AMBIENCE_DUCK };
  const routed = () => {
    const audio = makeAudio();
    muffle.connect(audio);
    return audio;
  };
  return {
    outdoor: makeMusicPlayer({
      ...common,
      makeAudio: routed,
      onDispose: (audio) => muffle.disconnect(audio),
    }),
    indoor: makeMusicPlayer({ ...common, makeAudio }),
  };
}

export function makeAmbience(options) {
  const muffle = makeMuffle(options.context || null);
  let level = options.volume ?? AMBIENCE_LEVEL;
  const both = layers({ ...options, volume: level }, muffle);
  const each = (fn) => [both.outdoor, both.indoor].forEach(fn);
  return {
    set(choice, why = "") {
      const chosen = choice || {};
      both.outdoor.play(chosen.outdoor || null, why);
      muffle.set(Boolean(chosen.muffled));
      both.indoor.play(chosen.indoor || null, why);
    },
    hush: (on, why) => each((player) => player.hush(on, why)),
    duck: (on) => each((player) => player.duck(on)),
    setSoundOn: (on) => each((player) => player.setSoundOn(on)),
    volume: () => level,
    setVolume(value) {
      level = value;
      each((player) => player.setVolume(value));
    },
    unlock() {
      muffle.resume();
      each((player) => player.unlock());
    },
    state: () => ({
      outdoor: both.outdoor.state(),
      indoor: both.indoor.state(),
      muffle: muffle.state(),
      level,
    }),
  };
}
