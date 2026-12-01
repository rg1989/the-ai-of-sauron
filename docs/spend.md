# Paid calls of the rebuild

The owner's cap for the whole rebuild: **$10.00**. Each job has its own smaller cap. Every paid call goes in this
table before it is sent, with its expected price; the real price is filled in after (Tripo: the balance before
minus the balance after, at $0.01 a credit, the rate the old project used).

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-14 19:51 | pie ($2.00) | Tripo v3 text-to-model | pie model, try 1 (v3.1, HD texture, no PBR), task 85e36728 | 30 credits, $0.30 | 30 credits (balance 2260 to 2230), $0.30 |

**Running total: about $8.90 of $10.00** (weapons job: $8.40 of $8.50, 28 Tripo tries; pie job: $0.30 of $2.00; one try,
it was good, no second call; icons: about $0.06 of $2.00, one try; menu and settings: about $0.02 of $2.00, two
ElevenLabs lines and two Gemini replies; menu art: about $0.12 of $0.40, two pictures).

## icons (Gemini, cap $10)

The action cursors (docs/notes/sight.md): one sheet of eight icons, cut into `web/img/cursors/`. This job's cap:
**$2.00**, two tries at most. Price per image from the old project's record (docs/HANDOFF.md there: Nano Banana 2.1
at 2K about $0.06); the real price is not shown per call by the API, so the expected price is entered as the real
one unless the console says otherwise.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-14 | icons ($2.00) | Gemini gemini-nano-banana-2.1 image, 2K, 1:1 | cursor sheet, try 1 (3x3 grid, 8 icons) | $0.10 | about $0.06 (the API gives no price: 1680 image tokens, 1129 thought tokens; the old project's rate); good, no second try |

## menu and settings (ElevenLabs and Gemini brain checks, cap $2)

The settings builder's real calls after its tests passed (docs/notes/voice.md, docs/notes/dm-core.md): at most three
ElevenLabs lines (one short line each, through game/voice/elevenlabs.py, written to a file outside the repository,
never played) and at most three tiny Gemini replies (through game/dm/providers/gemini.py). This job's cap:
**$2.00 menu and settings**; paid calls stop at $1.50 expected. ElevenLabs bills credits by characters (eleven_v4_turbo:
0.5 credit a character, the old project's figure); the expected price takes $0.30 for 1000 credits, the dearest
rate. Claude and OpenAI were built from their documentation and never called (no key was set).

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-15 | menu and settings ($2.00) | ElevenLabs eleven_v4_turbo, pcm_24000 | call 1: narrator (Eldrin), one line of 45 characters, no mood | 23 credits, at most $0.01 | about 23 credits (45 characters x 0.5), at most $0.007 at the dearest rate; ElevenLabs gives no price per call. 3.36 s of speech in 1.85 s; Parakeet heard it word for word |
| 2026-11-15 | menu and settings ($2.00) | ElevenLabs eleven_v4_turbo, pcm_24000 | call 2: nib (Odd Todd), one line of 31 characters, mood "nervous, quick" | 15 credits, at most $0.01 | about 16 credits (31 characters x 0.5), at most $0.005; 2.4 s of speech in 0.91 s; Parakeet heard the words, not the mood tags |
| 2026-11-15 | menu and settings ($2.00) | Gemini gemini-3.8-flash generateContent | call 1: the settings' Test question, a reply of one tiny JSON object | under $0.001 | under $0.001 (43 tokens in, 5 out, thinking low; the API gives no price), `{"ok": true}` in 2.02 s |
| 2026-11-15 | menu and settings ($2.00) | Gemini gemini-3.8-flash generateContent | call 2: the same through ChosenBrain with Gemini chosen in a temp store | under $0.001 | under $0.001 (65 tokens in, 28 out), a DM-shaped reply in 2.38 s |
| 2026-11-15 | menu and settings ($2.00) | Gemini gemini-3.8-flash generateContent | call 3: the menu playtest, Settings > DM > Gemini > Test pressed once on the host's screen (run recordings/menu/t1) | under $0.01 | under $0.001 (43 tokens in, 5 out; the API gives no price), "Works (1.5 s)" |

**This job: about $0.02 of $2.00** (two ElevenLabs lines, three Gemini replies: the third was the menu playtest's
Test, pressed once on screen).

## menu art (Gemini, cap $0.40)

The game menu's look (docs/SPEC.md 5b): one sheet of nine emblems for the entries, cut into `web/img/menu/`, and
one frame for the menu's box. The owner's yes for this run, 2026-11-18: "You can generate the few images required
for the menu using Gemini. I allow it." Two pictures, at most one more try of each: cap **$0.40**. The call is the
old project's (`dm/media/images.py`: generateContent, image only, 2K); the price as in "icons" above.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-18 | menu art ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 1:1 | emblem sheet, try 1 (3x3 grid on magenta, 9 emblems) | $0.10 | about $0.06 (the API gives no price: 1680 image tokens, 1046 thought tokens); good, no second try |
| 2026-11-18 | menu art ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | menu frame, try 1 (magenta inside and outside) | $0.10 | about $0.06 (1680 image tokens, 693 thought tokens); good, no second try |

**This job: about $0.12 of $0.40** (two pictures, one try each).

## weapons (Tripo, cap $8.50)

**The cap was raised on 2026-11-17.** The job reached $6.90 of its first cap ($7.00). Asked "Allow up to $1.50
more to regenerate the weak weapon models?", the owner answered: "Yes, $1.50 more". The cap of this job is now
**$8.50**: at most 5 more tries ($0.30 each), only to replace a weak model (the shortbow with an arrow fused in,
the scimitar, the handaxe, the flail, and what the screen critic names). A brief that says $7.00 is older than
this line.

The starter weapons (docs/weapons.md section 1): one Tripo v3 text-to-model call per skin, as the pie was made
(model v3.1-20260211, texture on, PBR off, texture_quality detailed, face_limit 20000). 17 first tries ($5.10), at
most 6 more ($1.80). The owner's yes for this run: "generated using our model generation API key". At most three
tasks run at once; their balance is read before and after each group, and each task's own credit count is noted.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-16 22:02 | weapons ($7.00) | Tripo v3 text-to-model | staff-wizard model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 18735e55), $0.30; too thick to hold (a club as wide as an arm); replaced by try 2 |
| 2026-11-16 22:02 | weapons ($7.00) | Tripo v3 text-to-model | dagger-steel model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 412c5726; first group 2230 to 2140 for three), $0.30; good, kept |
| 2026-11-16 22:02 | weapons ($7.00) | Tripo v3 text-to-model | dagger-bard model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 31353d19), $0.30; a stiletto shoe, not a dagger: refused |
| 2026-11-16 22:03 | weapons ($7.00) | Tripo v3 text-to-model | shortsword-rogue model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 963adc70, success), $0.30; good, kept |
| 2026-11-16 22:03 | weapons ($7.00) | Tripo v3 text-to-model | longsword-paladin model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 6ad53a16, success), $0.30; good, kept |
| 2026-11-16 22:03 | weapons ($7.00) | Tripo v3 text-to-model | greatsword-fighter model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 1d4cf5a4, success), $0.30; good, kept |
| 2026-11-16 22:05 | weapons ($7.00) | Tripo v3 text-to-model | scimitar-ranger model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 0dff8dfa, success), $0.30; kept (a long hilt, a short curved blade) |
| 2026-11-16 22:06 | weapons ($7.00) | Tripo v3 text-to-model | mace-cleric model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task e7dda829, success), $0.30; kept, not good: a huge hammer-like head on a short handle (no try left) |
| 2026-11-16 22:07 | weapons ($7.00) | Tripo v3 text-to-model | flail-fighter model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 072b2df6, success), $0.30; a blue spiked ball on a stub, no chain: refused |
| 2026-11-16 22:08 | weapons ($7.00) | Tripo v3 text-to-model | spear-leaf model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 97a39794, success), $0.30; good, kept |
| 2026-11-16 22:08 | weapons ($7.00) | Tripo v3 text-to-model | javelin-light model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task cb464055, success), $0.30; a purple tube with no point: refused |
| 2026-11-16 22:09 | weapons ($7.00) | Tripo v3 text-to-model | shortbow-rogue model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task bbd60f03, success), $0.30; two arrows and a loose limb fused in: refused |
| 2026-11-16 22:10 | weapons ($7.00) | Tripo v3 text-to-model | longbow-ranger model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 0834636b, success), $0.30; drawn string and a cross stick fused in: refused |
| 2026-11-16 22:11 | weapons ($7.00) | Tripo v3 text-to-model | shield-paladin model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 1def2064, success), $0.30; good, kept |
| 2026-11-16 22:11 | weapons ($7.00) | Tripo v3 text-to-model | shield-cleric model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 6cdd545a, success), $0.30; good, kept |
| 2026-11-16 22:11 | weapons ($7.00) | Tripo v3 text-to-model | greataxe-barbarian model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 7e8cd5dd, success), $0.30; good, kept |
| 2026-11-16 22:14 | weapons ($7.00) | Tripo v3 text-to-model | handaxe-hatchet model, try 1 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 8d722647, success), $0.30; kept (a chunky blue double hatchet) |
| 2026-11-16 22:15 | weapons ($7.00) | Tripo v3 text-to-model | dagger-bard model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 0875760a, success), $0.30; good, kept |
| 2026-11-16 22:17 | weapons ($7.00) | Tripo v3 text-to-model | flail-fighter model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 51f6740f, success), $0.30; kept: the chain and ball are joined; a long red handle |
| 2026-11-16 22:17 | weapons ($7.00) | Tripo v3 text-to-model | javelin-light model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 45f848dd, success), $0.30; good, kept |
| 2026-11-16 22:19 | weapons ($7.00) | Tripo v3 text-to-model | shortbow-rogue model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 7e9d9b5c, success), $0.30; kept: a dark bow with its string, one short arrow fused in |
| 2026-11-16 22:19 | weapons ($7.00) | Tripo v3 text-to-model | longbow-ranger model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 4e2fb2e4, success), $0.30; good, kept |
| 2026-11-16 22:22 | weapons ($7.00) | Tripo v3 text-to-model | staff-wizard model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 5f146db7, success), $0.30; good, kept: slender |

**This job: 690 credits, $6.90 of $7.00** (the balance went from 2230 to 1540: 17 first tries and 6 second
tries; the cap is reached, no more calls). Kept: 11 first tries and 6 second tries.

Fix round (2026-11-17): that round made no paid call (its brief gave the cap as $7.00). The regeneration that
followed it, with a brief that named the $8.50 cap and the owner's "Yes, $1.50 more", made the tries below.

### The regeneration (2026-11-17, cap $8.50, at most 5 tries)

Same settings as above. Balance before the first try: 1540 credits.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-17 01:47 | weapons ($8.50) | Tripo v3 text-to-model | mace-cleric model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 1c9675d5; this group of three 1540 to 1450), $0.30; good, used: a slim red-brown handle and a small gold sun-rayed head |
| 2026-11-17 01:47 | weapons ($8.50) | Tripo v3 text-to-model | shortbow-rogue model, try 3 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 721869e7), $0.30; a real recurve bow with its string, but again a short arrow and a knob fused across the grip: not used: try 4 below is used instead |
| 2026-11-17 01:47 | weapons ($8.50) | Tripo v3 text-to-model | scimitar-ranger model, try 2 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task b1a259f0), $0.30; good, used: a long curved blade, a gold guard, a short green-wrapped hilt |
| 2026-11-17 01:53 | weapons ($8.50) | Tripo v3 text-to-model | flail-fighter model, try 3 (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 572c4a3e; 1450 to 1420), $0.30; a short handle and a short chain, but the spiked ball is fused on the handle's lower end (a morningstar with a chain loop, not a flail): not used, the old flail stays |
| 2026-11-17 01:58 | weapons ($8.50) | Tripo v3 text-to-model | shortbow-rogue model, try 4, the 5th and last try of this round (v3.1, HD texture, no PBR) | 30 credits, $0.30 | 30 credits (task 5790bd9e; 1420 to 1390), $0.30; used: a clean recurve stave with a wrapped grip, no arrow and no quiver; its string came out only as two short pieces near the grip and the top tip |

**The regeneration: 150 credits, $1.50 (balance 1540 to 1390), 5 tries, the most the owner allowed.** Used: the mace
(try 2), the scimitar (try 2), the shortbow (try 4). Not used: the shortbow's try 3 (an arrow fused in again) and
the flail's try 3 (the ball fused on the handle): the old flail stays. No try was left for shield-paladin or the
handaxe. **This job: 840 credits, $8.40 of $8.50.** No more calls for this job.

## decisions (Cloudflare Workers AI, free allowance only)

The owner chose Cloudflare Clef for the game's decisions on 2026-11-17 (docs/decisions.md). Workers AI gives 10,000
neurons a day free on every plan; the game stops itself at 9,000 a day (`~/.cache/ai-dm/decide-usage.json`, one count for the Mac), so nothing is
billed. The measuring run before the build used about 100 neurons: **$0**.

## voices cast (ElevenLabs samples, the owner's yes 2026-11-18: "Yes, make samples")

One short in-character line per recast voice, so the owner can listen to the new cast (recordings/voices-cast/, git-ignored).
Billed against the plan's prepaid characters (starter: 340,000 a period, about 313,000 left before this); no money beyond
the plan. eleven_v4_turbo at 0.5 credit a character.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-18 | voices cast (2,500 characters) | ElevenLabs eleven_v4_turbo | probe: can a library voice not in the account be used (gorp, 26 characters) | 13 credits | HTTP 200, 19 KB mp3: yes, nothing needs adding |
| 2026-11-18 | voices cast (2,500 characters) | ElevenLabs eleven_v4_turbo | ten sample lines, one per recast voice (824 characters) | about 450 credits | 824 characters, about 412 credits at 0.5 a character; all ten came back (recordings/voices-cast/) |
| 2026-11-18 | voices cast (2,500 characters) | ElevenLabs eleven_v4_turbo | six candidates: three for nib, three for fizzwick (the owner: fizzwick "not German enough", nib "not cartoonish enough"), about 510 characters | about 255 credits | 576 characters (the accent tag counted), about 288 credits |
| 2026-11-18 | voices cast (2,500 characters) | ElevenLabs eleven_v4_turbo and eleven_multilingual_v2 | accent test (the owner: Maple "not to have actual french accent"): maple with the accent tag on turbo, maple and fizzwick on multilingual v2, about 260 characters | about 390 credits (multilingual 1 a character) | 285 characters (two on multilingual), about 320 credits. Samples in all: 1,711 of the 2,500 approved |

## gothic concepts (Gemini, cap $0.20)

Three concept paintings for the second campaign (gothic horror), so the owner can judge the style before any 3D
model is made. The owner's yes for this run, 2026-11-19: "Yes, paint three" (asked: "Shall I start the three concept
paintings now (about $0.20)?"). One try each, no second try without a new yes: cap **$0.20**. The call is the old
project's (`dm/media/images.py`: generateContent, image only, 2K); the price as in "icons" above. Every figure is
painted in the rig-ready pose of the old `scripts/standee_poses.py` (empty hands, arms and legs clear). The pictures
are in `recordings/gothic-concepts/` (git-ignored).

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-19 | gothic concepts ($0.20) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | the lord, try 1 | $0.06 | about $0.06 (the API gives no price: 1680 image tokens, 1076 thought tokens); good: realistic, rig-ready pose, empty hands; the coat ends above the knee |
| 2026-11-19 | gothic concepts ($0.20) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | the daughter, try 1 | $0.06 | about $0.06 (1680 image tokens, 916 thought tokens); good; the skirt covers the thighs to the knee, which the rig check may refuse |
| 2026-11-19 | gothic concepts ($0.20) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | the risen dead, try 1 | $0.06 | about $0.06 (1680 image tokens, 762 thought tokens); good: both legs and arms clear |

**This job: about $0.18 of $0.20** (three pictures, one try each; `recordings/gothic-concepts/lord.jpg`, `daughter.jpg`, `risen-dead.jpg`).

## gothic pilot (Tripo, cap 95 credits)

One figure, the lord, through the whole chain, to learn if a painted figure comes out rigged and animated: the
painting of "gothic concepts" to a model, the free rig check, a skeleton, three clips (idle, walk, slash). The owner's
yes for this run, 2026-11-19: "Yes, pilot the lord" (asked with "about 85 of your 1,390 Tripo credits"; the detailed
texture the old pipeline used makes the model 40 credits, not 30, so the cap is **95 credits, $0.95**). One try per
step; no second try without a new yes. Tripo's own API v3 (developers.tripo3d.ai, read 2026-11-19): image-to-model
`v3.1-20260211`, texture on, PBR off, `texture_quality: detailed`, `face_limit: 20000`, `orientation: align_image`;
rig `v3.0-20260909`, biped, `spec: mixamo`; retarget in place. Balance before: 1390. The raw files are kept in
`art/kit/raw/gothic/` of the main checkout (git-ignored).

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-19 | gothic pilot (95 credits) | Tripo v3 image-to-model | the lord's model from `recordings/gothic-concepts/lord.jpg`, try 1 | 40 credits, $0.40 | 40 credits (balance 1390 to 1350), $0.40; good: the face, coat, waistcoat and boots of the painting, empty hands |
| 2026-11-19 | gothic pilot (95 credits) | Tripo v3 rig-check | the lord | free | 0 credits; riggable, rig type biped |
| 2026-11-19 | gothic pilot (95 credits) | Tripo v3 rig | the lord, biped, mixamo skeleton | 25 credits, $0.25 | 25 credits (1350 to 1325), $0.25; bones named `mixamorig:*` |
| 2026-11-19 | gothic pilot (95 credits) | Tripo v3 retarget | the lord: idle, walk, slash, in place | 30 credits, $0.30 | 30 credits (1325 to 1295), $0.30; one file with the three clips (`idle`, `walk`, `slash`) |

**This job: 95 credits, $0.95 of the 95-credit cap** (balance 1390 to 1295; every step passed on its first try). On the figure dev page (a temporary copy of it, the repository's catalogue was not changed) the lord stood, walked and attacked with no error and held a separate longsword in his hand bone. Files: `art/kit/raw/gothic/lord.model.glb`, `lord.rig.glb`, `lord.rigged.glb`; screenshots `recordings/gothic-concepts/pilot-*.jpg`.

## gothic cast (Gemini cap $2.00; Tripo: only the credits held)

The figures, props and pictures of the second campaign (`docs/superpowers/specs/2026-11-19-gothic-campaign-design.md`
section 8). The owner's yes for this run, 2026-11-19: "Yes, build it", to the design with these defaults: "Spend only
the credits you already hold, plus a $2.00 cap for pictures". Tripo balance before: 1295; no credits are bought.
Settings as in "gothic pilot". A figure the rig check refuses is painted again once; a second refusal goes to the
owner. Raw files: `art/kit/raw/karnholt-vale/`.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Tobias the headman, try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Abram the hunter, try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast (credits held) | Tripo v3 model, rig check, rig, clips idle and walk | Ilona, from the painting of "gothic concepts" | 85 credits | 85 credits (balance 1295 to 1210); the rig check passed with the knee-length skirt |
| 2026-11-19 | gothic cast (credits held) | Tripo v3 model, rig check, rig, clips idle, walk, slash | the risen dead, from the painting of "gothic concepts" | 95 credits | 95 credits (1210 to 1115) |
| 2026-11-19 | gothic cast (credits held) | Tripo v3 model, rig check, rig, clips idle and walk | Tobias | 85 credits | 85 credits (1115 to 1030) |
| 2026-11-19 | gothic cast (credits held) | Tripo v3 model, rig check, rig, clips idle, walk, slash | Abram | 95 credits | 95 credits (1030 to 935) |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `cover` (the act's cover), try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `pass-closes` (cutscene), try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `lord-at-the-door` (cutscene), try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `crypt-opens` (cutscene), try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `interlude-inn-room` (interlude), try 1 | $0.06 | about $0.06; good, used |
| 2026-11-19 | gothic cast ($2.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `interlude-sabine` (interlude), try 1 | $0.06 | about $0.06; good, used |

The scene cards: the owner, 2026-11-19: "We need to generate appropriate art for the scenes, including the mature scenes, using Gemini API key similar to how we created backdrops, art, scenery, stuff like that, and cutscenes." Their texts are in `content/worlds/karnholt-vale/pictures.json`; the pictures go to `art/cutscenes/the-invitation/`.

**This job so far: pictures about $0.48 of $2.00** (two figure paintings, six scene cards, one try each); **Tripo 360 credits** (four figures, every step passed on its first try; balance 1295 to 935).

**The pictures' cap was raised on 2026-11-19.** The owner: "You can raise the cap on pictures, no problem." He named
no figure; the lead set the new cap of this job at **$4.00** for pictures (it was $2.00; about $0.48 is used). A
brief that says $2.00 is older than this line.

### tools.figures: gothic cast ($0.40)

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-19 02:15 | gothic cast ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Father Emeric (karnholt-vale/emeric), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2132 image tokens, 790 thought tokens) |
| 2026-11-19 02:15 | gothic cast ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Old Marta (karnholt-vale/marta), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2118 image tokens, 1015 thought tokens) |
| 2026-11-19 02:16 | gothic cast ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Pell (karnholt-vale/pell), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2114 image tokens, 821 thought tokens) |
| 2026-11-19 02:16 | gothic cast ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Dorka (karnholt-vale/dorka), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2169 image tokens, 1089 thought tokens) |
| 2026-11-19 02:17 | gothic cast ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Lady Sabine (karnholt-vale/sabine), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2117 image tokens, 982 thought tokens) |
| 2026-11-19 02:17 | gothic cast ($0.40) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | Captain Luca Brandt (karnholt-vale/luca), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2092 image tokens, 862 thought tokens) |
| 2026-11-19 02:18 | gothic cast (540 credits) | Tripo v3 image-to-model | Father Emeric (karnholt-vale/emeric), model, try 1 | 40 credits, $0.40 | 40 credits (balance 935 to 895), $0.40; task 66e4ff00-87c1-41f8-bb92-8a98c4a0d173 |
| 2026-11-19 02:19 | gothic cast (540 credits) | Tripo v3 rig-check | Father Emeric (karnholt-vale/emeric), rig-check, try 1 | free | 0 credits (balance 895 to 895), $0.00; task d00f3dea-68bc-473f-b511-df412f5ee57c; riggable, rig type biped |
| 2026-11-19 02:19 | gothic cast (540 credits) | Tripo v3 rig | Father Emeric (karnholt-vale/emeric), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 895 to 870), $0.25; task 36586394-7362-4e3c-a089-99b6dcba063f |
| 2026-11-19 02:20 | gothic cast (540 credits) | Tripo v3 retarget | Father Emeric (karnholt-vale/emeric), clips, try 1 | 20 credits, $0.20 | 20 credits (balance 870 to 850), $0.20; task 2c4ea736-0c65-48ac-9d53-160e75ea24c5 |
| 2026-11-19 02:21 | gothic cast (540 credits) | Tripo v3 image-to-model | Old Marta (karnholt-vale/marta), model, try 1 | 40 credits, $0.40 | 40 credits (balance 850 to 810), $0.40; task c4284181-851c-4af8-bf54-a30fb9654902 |
| 2026-11-19 02:23 | gothic cast (540 credits) | Tripo v3 rig-check | Old Marta (karnholt-vale/marta), rig-check, try 1 | free | 0 credits (balance 810 to 810), $0.00; task 997dbcd5-8b82-403c-b747-0a7f8a190645; riggable, rig type biped |
| 2026-11-19 02:23 | gothic cast (540 credits) | Tripo v3 rig | Old Marta (karnholt-vale/marta), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 810 to 785), $0.25; task 316c605e-850c-404e-a3dc-b379ac4f7cf3 |
| 2026-11-19 02:23 | gothic cast (540 credits) | Tripo v3 retarget | Old Marta (karnholt-vale/marta), clips, try 1 | 20 credits, $0.20 | 20 credits (balance 785 to 765), $0.20; task 90c15cce-59bb-463e-bdc6-10db1ae2a414 |
| 2026-11-19 02:24 | gothic cast (540 credits) | Tripo v3 image-to-model | Pell (karnholt-vale/pell), model, try 1 | 40 credits, $0.40 | 40 credits (balance 765 to 725), $0.40; task 78dbe11f-adf8-49ce-bfd8-172b7f257912 |
| 2026-11-19 02:25 | gothic cast (540 credits) | Tripo v3 rig-check | Pell (karnholt-vale/pell), rig-check, try 1 | free | 0 credits (balance 725 to 725), $0.00; task 885d90ed-87f2-4b47-b696-337a5177bfd7; riggable, rig type biped |
| 2026-11-19 02:25 | gothic cast (540 credits) | Tripo v3 rig | Pell (karnholt-vale/pell), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 725 to 700), $0.25; task 088c4cef-fd9a-4589-a873-5b994a5efbfd |
| 2026-11-19 02:25 | gothic cast (540 credits) | Tripo v3 retarget | Pell (karnholt-vale/pell), clips, try 1 | 30 credits, $0.30 | 30 credits (balance 700 to 670), $0.30; task bc176f31-30b6-403d-8436-eac36b6f4ce3 |
| 2026-11-19 02:26 | gothic cast (540 credits) | Tripo v3 image-to-model | Dorka (karnholt-vale/dorka), model, try 1 | 40 credits, $0.40 | 40 credits (balance 670 to 630), $0.40; task 16376471-717b-4d5e-8ac3-3b1d5ae2e5cc |
| 2026-11-19 02:28 | gothic cast (540 credits) | Tripo v3 rig-check | Dorka (karnholt-vale/dorka), rig-check, try 1 | free | 0 credits (balance 630 to 630), $0.00; task cd9cb789-d878-4154-8ea5-568e4376152e; riggable, rig type biped |
| 2026-11-19 02:28 | gothic cast (540 credits) | Tripo v3 rig | Dorka (karnholt-vale/dorka), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 630 to 605), $0.25; task 8efe5bac-a471-47a3-a8f3-4a2201907b1e |
| 2026-11-19 02:28 | gothic cast (540 credits) | Tripo v3 retarget | Dorka (karnholt-vale/dorka), clips, try 1 | 20 credits, $0.20 | 20 credits (balance 605 to 585), $0.20; task 329ff8de-f53a-49bd-a31d-b56b2509a1c2 |
| 2026-11-19 02:29 | gothic cast (540 credits) | Tripo v3 image-to-model | Lady Sabine (karnholt-vale/sabine), model, try 1 | 40 credits, $0.40 | 40 credits (balance 585 to 545), $0.40; task 1df669d7-456f-429f-808b-db66fc3ac7c2 |
| 2026-11-19 02:30 | gothic cast (540 credits) | Tripo v3 rig-check | Lady Sabine (karnholt-vale/sabine), rig-check, try 1 | free | 0 credits (balance 545 to 545), $0.00; task 28133eb7-96de-467f-94c3-28deeed57d2b; riggable, rig type biped |
| 2026-11-19 02:30 | gothic cast (540 credits) | Tripo v3 rig | Lady Sabine (karnholt-vale/sabine), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 545 to 520), $0.25; task 0eb2bbb1-03eb-4341-85e6-668e8dcd8b6e |
| 2026-11-19 02:30 | gothic cast (540 credits) | Tripo v3 retarget | Lady Sabine (karnholt-vale/sabine), clips, try 1 | 30 credits, $0.30 | 30 credits (balance 520 to 490), $0.30; task 70c82721-a72c-4e58-aea2-afbb2f7c461c |
| 2026-11-19 02:31 | gothic cast (540 credits) | Tripo v3 image-to-model | Captain Luca Brandt (karnholt-vale/luca), model, try 1 | 40 credits, $0.40 | 40 credits (balance 490 to 450), $0.40; task 2251b8bc-edaa-4bb2-9764-7cb35edb9fc6 |
| 2026-11-19 02:32 | gothic cast (540 credits) | Tripo v3 rig-check | Captain Luca Brandt (karnholt-vale/luca), rig-check, try 1 | free | 0 credits (balance 450 to 450), $0.00; task 07fa8e25-897b-4485-8a37-9dc011425cf3; riggable, rig type biped |
| 2026-11-19 02:32 | gothic cast (540 credits) | Tripo v3 rig | Captain Luca Brandt (karnholt-vale/luca), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 450 to 425), $0.25; task 6a55242b-12ae-414a-986f-4f7d5c0f78ff |
| 2026-11-19 02:32 | gothic cast (540 credits) | Tripo v3 retarget | Captain Luca Brandt (karnholt-vale/luca), clips, try 1 | 30 credits, $0.30 | 30 credits (balance 425 to 395), $0.30; task 892efdf6-c78c-42dd-826e-896f58f45de5 |

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-19 | gothic cast ($4.00 pictures) | Gemini gemini-nano-banana-2.1 image, 2K, 4:3 | the ground painting of the zone `karnholt` (card `ground-karnholt`), try 1 | $0.06 | about $0.06; good, used: `art/kit/grounds/karnholt.jpg` (the square with its well, the church and tower floors, the L-shaped inn, the stone house, three cottages, the smithy, the hut by the lane) |

## gothic music (Lyria through the Gemini key, cap $3.00)

The soundtrack and the ambience loops of the second campaign. The owner's yes for this run, 2026-11-19: "do not miss
and generate soundtracks ... You can generate all this in advance, of course." He named no figure; the lead set the
cap at **$3.00** (the old project's price: Lyria 3.5, $0.08 a track; about fourteen tracks, with room for second
tries). No call is made until the music tool exists; each call gets its line here first.

### tools.figures: gothic cast (60 credits)

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-19 04:21 | gothic cast (60 credits) | Tripo v3 text-to-model | ash stake (karnholt-vale/ash-stake), model, try 1 | 30 credits, $0.30 | 30 credits (balance 395 to 365), $0.30; task db9a8033-889a-42e9-b80c-13406beb5f32 |
| 2026-11-19 04:23 | gothic cast (60 credits) | Tripo v3 text-to-model | hand mirror (karnholt-vale/hand-mirror), model, try 1 | 30 credits, $0.30 | 30 credits (balance 365 to 335), $0.30; task 23a14786-9812-483c-afb7-eb28c3d8832a |
| 2026-11-19 04:24 | gothic cast ($0.10) | Gemini gemini-nano-banana-2.1 image, 2K, 3:4 | the grey wolf (karnholt-vale/wolf), painting, try 1 | $0.06 | about $0.06 (the API gives no price: 2062 image tokens, 813 thought tokens) |
| 2026-11-19 04:25 | gothic cast (75 credits) | Tripo v3 image-to-model | the grey wolf (karnholt-vale/wolf), model, try 1 | 40 credits, $0.40 | 40 credits (balance 335 to 295), $0.40; task d233e632-210b-4b92-b57c-ffa4512627be |
| 2026-11-19 04:27 | gothic cast (75 credits) | Tripo v3 rig-check | the grey wolf (karnholt-vale/wolf), rig-check, try 1 | free | 0 credits (balance 295 to 295), $0.00; task eb004afb-acfc-4912-8e01-71483b6a08ea; riggable, rig type quadruped |
| 2026-11-19 04:27 | gothic cast (75 credits) | Tripo v3 rig | the grey wolf (karnholt-vale/wolf), rig, try 1 | 25 credits, $0.25 | 25 credits (balance 295 to 270), $0.25; task c1c5029c-63d4-47c9-96a3-9a1fe9dd1d24 |
| 2026-11-19 04:28 | gothic cast (75 credits) | Tripo v3 retarget | the grey wolf (karnholt-vale/wolf), clips, try 1 | 10 credits, $0.10 | 10 credits (balance 270 to 260), $0.10; task 5ef4e1b2-4c94-4351-a58b-9e8329210779 |
| 2026-11-19 04:53 | gothic cast ($0.30) | Gemini gemini-nano-banana-2.1 image, 2K, 4:3 | scene card `ground-churchyard` (ground, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2575 image tokens, 873 thought tokens) |
| 2026-11-19 04:54 | gothic cast ($0.30) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `interlude-ilona` (interlude, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2098 image tokens, 1039 thought tokens) |
| 2026-11-19 04:54 | gothic cast ($0.30) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `interlude-luca` (interlude, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2050 image tokens, 1069 thought tokens) |
| 2026-11-19 04:54 | gothic cast ($0.30) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `interlude-lord` (interlude, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2096 image tokens, 1414 thought tokens) |
| 2026-11-19 04:55 | gothic music ($0.80) | Gemini lyria-3.5 music | music `village-dread` (karnholt-vale, village/dread), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:55 | gothic music ($0.80) | Gemini lyria-3.5 music | music `churchyard-grief` (karnholt-vale, churchyard/grief), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:56 | gothic music ($0.80) | Gemini lyria-3.5 music | music `churchyard-dread` (karnholt-vale, churchyard/dread), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:56 | gothic music ($0.80) | Gemini lyria-3.5 music | music `crypt-combat` (karnholt-vale, crypt/combat), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:57 | gothic music ($0.80) | Gemini lyria-3.5 music | music `crypt-bride` (karnholt-vale, crypt/bride), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:58 | gothic music ($0.80) | Gemini lyria-3.5 music | music `lord` (karnholt-vale, themes/lord), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:58 | gothic music ($0.80) | Gemini lyria-3.5 music | music `romance` (karnholt-vale, themes/romance), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:59 | gothic music ($0.80) | Gemini lyria-3.5 music | ambience `winter-wind` (karnholt-vale, ambience/winter-wind), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 04:59 | gothic music ($0.80) | Gemini lyria-3.5 music | ambience `hearth` (karnholt-vale, ambience/hearth), try 1 | $0.08 | about $0.08 (the API gives no price) |
| 2026-11-19 05:00 | gothic music ($0.80) | Gemini lyria-3.5 music | ambience `crypt` (karnholt-vale, ambience/crypt), try 1 | $0.08 | about $0.08 (the API gives no price) |

**The caps of the gothic campaign were raised on 2026-11-19, for the night's unattended work.** The owner: "I allow
you to raise the caps by 200%, if necessary, and we have the funds prepaid in the balance." Read as: each cap may
grow by 200 percent of itself, only when the work needs it. So, if necessary: pictures up to **$12.00** (it was
$4.00), music up to **$9.00** (it was $3.00). Tripo stays at the credits held (260 at this line; nothing is bought).
The lead uses the old caps first and writes a line here before going over one. A brief that gives an older cap is
older than this line.

## play screen frames (Gemini, cap $1.00)

The play screen's ornaments (owner, 2026-11-22): the minimap and the hero's round card in an ornate ring, in the
game menu's bronze. The owner's yes for this run, 2026-11-22: "You can use Gemini to generate a few images if you
need to. Spend up to $1." The action bar and the text box wear the game menu's frame (web/img/menu/frame.webp), no
new picture. The call is tools/figures/gemini.py paint (2K); the price as in "icons" above.

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-22 | play screen frames ($1.00) | Gemini gemini-nano-banana-2.1 image, 2K, 1:1 | round ring frame, try 1 (magenta inside and outside) | $0.10 | about $0.06 (2082 image tokens, 826 thought tokens) |
| 2026-11-22 | play screen frames ($1.00) | Gemini gemini-nano-banana-2.1 image, 2K, 1:1 | round ring frame, try 2 (slimmer band: the hole about 80% of the width; try 1 was good but too thick) | $0.10 | about $0.06 (2084 image tokens, 1389 thought tokens); good, used |

**This job: about $0.12 of $1.00** (two pictures).

### tools.pictures: opening-stills ($0.50)

| when | job (cap) | service | what | expected | real |
|---|---|---|---|---|---|
| 2026-11-22 15:14 | opening-stills ($0.50) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `intro-prologue` (cutscene, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2067 image tokens, 797 thought tokens) |
| 2026-11-22 15:14 | opening-stills ($0.50) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `intro-opening` (cutscene, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2214 image tokens, 1110 thought tokens) |
| 2026-11-22 15:16 | cutscene-stills ($5.00) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `intro-prologue` (cutscene, dappled-downs), try 1 | $0.06 | about $0.06 (the API gives no price: 2056 image tokens, 960 thought tokens) |
| 2026-11-22 15:16 | cutscene-stills ($5.00) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `intro-opening` (cutscene, dappled-downs), try 1 | $0.06 | about $0.06 (the API gives no price: 2048 image tokens, 829 thought tokens) |
| 2026-11-22 15:17 | cutscene-stills ($4.76) | Gemini gemini-nano-banana-2.1 image, 2K, 16:9 | scene card `the-lords-invitation` (cutscene, karnholt-vale), try 1 | $0.06 | about $0.06 (the API gives no price: 2086 image tokens, 960 thought tokens) |

**cutscene-stills (cap $5.00):** the owner, 2026-11-22: "You can use up to $5 in generations if you need to create all the scenes necessary". Spent: the first campaign's two opening stills and The Invitation's finale (`the-lords-invitation`, which borrowed a romance card), about $0.18. With the opening-stills job ($0.12): about $0.30 for the cinematic cutscenes.
