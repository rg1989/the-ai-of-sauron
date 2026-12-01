// The zone music's player (web/js/play/music-player.js): it plays what the choice gives (music-choice.js), fades
// from one folder to the next, ducks under a voice, hushes for a cutscene card or the menus, obeys Sound off and
// ?mute=1, and plays a folder's tracks one after another. Fake audio and a fake timer: no sound, no clock.
import { test } from "node:test";
import assert from "node:assert/strict";
import { DUCK, makeMusicPlayer } from "../../web/js/play/music-player.js";

function fakeAudio() {
  const heard = {};
  return {
    volume: 1,
    paused: true,
    src: "",
    loop: false,
    plays: 0,
    play() {
      this.paused = false;
      this.plays += 1;
      return Promise.resolve();
    },
    pause() {
      this.paused = true;
    },
    addEventListener(name, fn) {
      heard[name] = fn;
    },
    fire(name) {
      heard[name]();
    },
  };
}

function rig({ never = false, soundOn = true } = {}) {
  const made = [];
  const timers = new Set();
  const every = (fn) => {
    const timer = { fn };
    timers.add(timer);
    return () => timers.delete(timer);
  };
  const run = (steps = 100) => {
    for (let n = 0; n < steps; n++) [...timers].forEach((timer) => timer.fn());
  };
  const player = makeMusicPlayer({
    makeAudio: () => made[made.push(fakeAudio()) - 1],
    every,
    never,
    soundOn,
    volume: 0.2,
  });
  return { player, made, run, settle: async () => (await Promise.resolve(), run()) };
}

const VILLAGE = { folder: "village/grim", tracks: ["/music/village/grim/a.mp3"] };
const TAVERN = { folder: "tavern/grim", tracks: ["/music/tavern/grim/t.mp3", "/music/tavern/grim/u.mp3"] };

test("a chosen folder starts silent and fades in to the music volume", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  assert.equal(made.length, 1);
  assert.equal(made[0].src, VILLAGE.tracks[0]);
  assert.equal(made[0].loop, true); // one track: it loops
  await settle();
  assert.equal(made[0].paused, false);
  assert.equal(Math.round(made[0].volume * 100), 20);
  assert.equal(player.state().folder, "village/grim");
});

test("another folder fades the old one out and the new one in, and the fade is told", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.play(TAVERN, "place The inn");
  await settle();
  assert.equal(made[0].volume, 0);
  assert.equal(made[0].paused, true);
  assert.equal(made[1].paused, false);
  assert.equal(player.state().folder, "tavern/grim");
  const fade = player.state().fades.at(-1);
  assert.deepEqual([fade.from, fade.to, fade.why], ["village/grim", "tavern/grim", "place The inn"]);
});

test("the same folder again changes nothing", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.play({ ...VILLAGE }, "zone");
  assert.equal(made.length, 1);
  assert.equal(player.state().fades.length, 1);
});

test("a folder of several tracks plays them one after another, round again", async () => {
  const { player, made, settle } = rig();
  player.play(TAVERN, "place");
  await settle();
  assert.equal(made[0].loop, false);
  made[0].fire("ended");
  assert.equal(made[0].src, TAVERN.tracks[1]);
  made[0].fire("ended");
  assert.equal(made[0].src, TAVERN.tracks[0]);
});

test("a hush (a cutscene card, the menus) fades it out and pauses; the end of it fades back in", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.hush(true, "a cutscene card");
  await settle();
  assert.equal(made[0].volume, 0);
  assert.equal(made[0].paused, true);
  assert.equal(player.state().fades.at(-1).why, "a cutscene card");
  player.hush(false, "the card is gone");
  await settle();
  assert.equal(made[0].paused, false);
  assert.equal(Math.round(made[0].volume * 100), 20);
});

test("under a voice the music ducks, and comes back after it", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.duck(true);
  await settle();
  assert.equal(Math.round(made[0].volume * 1000), Math.round(0.2 * DUCK * 1000));
  player.duck(false);
  await settle();
  assert.equal(Math.round(made[0].volume * 100), 20);
});

test("Sound off stops it at once; Sound on brings it back", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.setSoundOn(false);
  assert.equal(made[0].paused, true);
  player.setSoundOn(true);
  await settle();
  assert.equal(made[0].paused, false);
});

test("a page with ?mute=1 or sound off never plays, but still knows what it would play", async () => {
  for (const options of [{ never: true }, { soundOn: false }]) {
    const { player, made, settle } = rig(options);
    player.play(VILLAGE, "zone");
    await settle();
    assert.equal(made[0].plays, 0);
    assert.equal(player.state().folder, "village/grim");
    assert.equal(player.state().target, 0);
  }
});

test("silence (no choice) fades the folder out", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.play(null, "a zone without music");
  await settle();
  assert.equal(made[0].paused, true);
  assert.equal(player.state().folder, null);
});

test("the music volume follows the settings slider", async () => {
  const { player, made, settle } = rig();
  player.play(VILLAGE, "zone");
  await settle();
  player.setVolume(0.5);
  await settle();
  assert.equal(made[0].volume, 0.5);
});
