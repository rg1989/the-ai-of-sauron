// What the pointer is on, between the figure under it and a thing lying on the ground. Pure.
//
//   choosePointed({item, figure, fight, atFeet}) -> {id, lying}   id: the figure pointed at, lying: the thing
//     item: ground.pick's answer {id, item, point, distance?} | null (distance: the ray hit the thing's own model)
//     figure: {id, distance, side, mine} | null   the nearest figure's own meshes under the pointer
//     fight: a fight is on; atFeet: the thing lying on that figure's square, or null
//
// The rules: a thing pointed at itself wins only when it is nearer than the figure (play-3 slice step 12: the ray
// through Nib also hit the pie behind him, and the attack became a pick-up), and in a fight never over a foe; my own
// hero standing on a thing gives the pointer to the thing (play-3 hand: Nina on her dagger read "Nina", no cursor).

// The thing, pointed at on its own model, is nearer than the figure (a foe in a fight always wins).
function thingFirst(item, figure, fight) {
  if (!item || item.distance === undefined) return false;
  if (!figure) return true;
  if (fight && figure.side === "foe") return false;
  return item.distance < figure.distance;
}

export function choosePointed({ item = null, figure = null, fight = false, atFeet = null }) {
  if (thingFirst(item, figure, fight)) return { id: null, lying: item };
  if (figure && figure.mine && atFeet) return { id: null, lying: atFeet };
  if (figure) return { id: figure.id, lying: null };
  return { id: null, lying: item };
}
