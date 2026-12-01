// Where a weapon in the hand goes when it meets something (docs/weapons.md section 3), pure: no three.js and no
// DOM. Points and directions are [x, y, z].
//
//   slideBack({tip, grip, target, toward, r}) -> how far (squares) the weapon slides back in the hand, along
//       itself, so its tip stops at the target's front (a spear is longer than the gap between two squares)
//       tip, grip: where the weapon's point and its grip are now; target: the middle of the target;
//       toward: the flat unit way from the target to the attacker; r: how far the target's front is from its
//       middle. 0 when the tip stops short.
//   bowYaw(depth) -> radians about the up axis that turn a drawn bow's string toward the archer (-Z, the
//       figure faces +Z); depth: the way from the bow's grip to its limb tips in the figure's space (the string's
//       side). The bow then lies along the line of fire, its belly to the target.

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const minus = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const LEAST = 0.25; // a weapon nearly across the line still slides a bounded way

export function slideBack({ tip, grip, target, toward, r }) {
  const ahead = dot(minus(tip, target), toward); // how far in front of the target's middle the tip is
  if (ahead >= r) return 0;
  const along = minus(tip, grip);
  const long = Math.hypot(...along) || 1;
  const back = -dot(along, toward) / long; // what one square back along the weapon gives
  return (r - ahead) / Math.max(LEAST, back);
}

export function bowYaw(depth) {
  const [x, , z] = depth;
  if (Math.hypot(x, z) < 1e-6) return 0;
  const yaw = Math.PI - Math.atan2(x, z);
  return yaw > Math.PI ? yaw - 2 * Math.PI : yaw;
}
