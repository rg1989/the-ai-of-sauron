# The owner on the look of the board (2026-11-14, watching the first live test game)

His words, as he wrote them. Each point is a requirement for the board.

**Doors**

> "The closed and open interactable doors are not properly made. By that I mean, for example, the from the outside,
> an upper door is just like it has no width to it, and not only that, it is just plain yellow inside. This is what
> we see, it's pretty ugly. Not what I would like to see. Especially because we have the inside modelled. Why
> couldn't we just show it? Of course lit up, but something like that, yeah."

> "And second, the door that is closed doesn't have light like a showing through the cracks in the frame as it
> should, and it should be light that is subtle, and it should become more noticeable if we hover on the door to
> indicate that it's interactable."

**Walls**

> "Also, the walls of buildings, and whether it is the tower that we begin in on anything or anything else, they
> are inconsistently suddenly wide, like extremely wide, absurdly wide, and then suddenly for some in some places
> they are as thin as paper."

**The well and other ways out**

> "By the way, the same approach with a glow-up feature where if we hover over the well entrance, it should also
> start to glow invitingly from within to indicate that it's like a portal to the next zone that is interactable
> like in other games."

> "Also, I do not understand what is this strange, ugly square floor that is different in texture than the rest
> around the well."

**Hovering over anything I can interact with**

> "One more thing, as a player, when I'm hovering my mouse above interactable things, not only that it should kind
> of indicate with a slight glow that it's an interactable object, but also it should say the name of the object
> somewhere on screen. It relates to objects, other characters, doors, items, whatever it is that I can interact
> with."

So: one hover rule for everything a player can use or talk to: doors, ways out, named objects, other characters and
creatures, items lying on the ground. Each gets a slight glow and its name on screen (with a plain hint of what a
click does).

**Moving the camera with the keys**

> "Don't forget that I had the ability to control and move the screen using A, S, D, W, Q, and E buttons. And I
> want this here as well."

So, as in the old game: W A S D move the view over the board while held (in the direction the camera faces), Q and E
turn it (a tap turns 45 degrees, holding keeps turning). The keys do nothing while the player types in a text box.
Today only Q and E exist (`web/js/board/controls.js`).

**Light sources in the Underburrow**

> "In the underburrow, light sources, like flowers and all that, they light up really ugly. The light spot or
> whatever it's supposed to be, just a white, a bright color washing a circle on top of the picture, making the
> picture not clearly visible, and it's ugly, it doesn't even look like a light source."

So: a glowing thing is a small bright source that lights what is round it (the ground, the walls, figures near
it), in its own colour, falling off softly. Never a pale disc laid over the picture.

**Darkness and fog of war**

> "We seem to not have any darkness in unexplored areas and no what is known as fog of war of location on locations
> that we are not clearly seeing and the edges of our visibility."

So: places the party has never seen are dark; places seen before but not in sight now are dimmed and show no
people; what the party sees now is lit; the edge of sight is soft. (docs/SPEC.md section 8a has the rules.)

**Who is hostile, and enemies that see you**

> "Hostile units that want to attack, right? They would be clearly hostile by identifying them with a sword when
> hovered and a red circle around the unit on the ground, right? Like red colored for enemies. Friendly is green,
> neutral is yellow or orange, like yellow, yeah. And also very important that hostile enemies have a radius at
> which they have visibility, and once I enter this radius, they will immediately attack and they will attack me
> first if I don't attack them before they attack me like in actual the actual game we're taking the ideas from",
> "i.e. Baldur's Gate."

So: the ring on the ground is red for a hostile, green for a friend, yellow for a neutral. Hovering a hostile shows
a sword. Every hostile has a sight radius; a hero who steps into it (in its line of sight) is attacked at once and
the hostiles act first, unless a hero struck first.

**The cursor shows the action**

> "If interacting with an object has an effect, like for example, interacting with attacking an enemy, is when I
> hover above them, the cursor turns into a sword, and if I hover over friendly unity it might be, you know, talk
> right and like an icon that identifies like as means talk talking like a conversation bubble, and if I hover over
> a door it would be, and it would show an opening and closing door into in the cursor and so on and so forth. For
> looting something, for inspecting something, it should be the icons reflecting the action."

> "You can generate icons that you need using the API key on Gemini. No problem to spend up to $10."

**Moving together**

> "One more little thing when setting up a stage before any encounter. Instead of moving like the enemies for
> example one by one in turns, you can move them all along as if they are running together, right, until they end
> in the positions, which would be the positions at which the encounter starts, right? So I don't have to wait
> until each piece is moved on its own when turns don't really have any bearing on the game at that moment."
> "It is something I noticed when in the Underburrow the kobolds would first run to my location and then run away
> to a different location. We are doing that one by one."

So: outside a fight's turns, figures that move for the same reason move at the same time, in one beat.

**In general**

> "Please be critical of how it appears, like a lot of things are very, very unpolished and visibly so."

From the old project's record of his taste (still his): a highlight is realistic light from behind or within the
thing (a door from inside, with a thin line round the leaf and a spill under it; the well from inside its shaft),
never a glow drawn on top of solid things, never a UI ring or a floating sprite. Every thing a player can use lights
up under the pointer with its name and a plain hint of what a click does.

## 2026-11-15, about 02:15, watching the test game

> underborrow a slightly too dark

(The Underburrow is slightly too dark. Passed to the board's last polish pass as item 1.)

## 2026-11-15, about 02:40, watching the test game

> I noticed that healing effects have no graphical visualization.

(Checked: true. A heal reaches the screens as a plain `state` beat with `"what": "heal"`, so the board draws
nothing: no light on the healed figure, no number, and a downed hero just stands again. Attacks and attack spells
have cues and effects; the heal was left out. To do in the join stage: a `heal` cue (the caster's casting move, a
warm light rising round the healed figure, a green "+N", the health arc filling, a downed hero getting up), and a
test that fails when something happens to a figure with no cue for it, so that no later effect can be left
without its picture.)
