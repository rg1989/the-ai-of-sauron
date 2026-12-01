// The ground past a map's edge (docs/notes/crypt-fixes.md piece 6). By default the painting runs on there, mirrored
// (ground.js: the trees and the road go on into the distance). A zone whose diorama says "beyond": "plain" gets
// plain ground past its edge instead: the painting's own border colour (the mean of its outer ring of pixels),
// darkened, with no picture in it, so a floor painted against the map's edge does not show again past its walls.
//
//   beyondOf(zone) -> "plain" | null
//   borderColour(data, width, height) -> [r, g, b]   0 to 1, from RGBA bytes row by row
//   plainBeyond(zone, pixels) -> [r, g, b, on]        the ground shader's `beyond` uniform; pixels {data, width,
//                                                     height}; [0, 0, 0, 0] when the zone keeps the mirrored ground
//   pixelsOf(image, size?) -> {data, width, height}   a small copy of the painting to read (a canvas)

export const DARKER = 0.6; // how much of the border's colour the plain ground keeps
const SAMPLE = 64; // the side of the small copy the border is read from

export function beyondOf(zone) {
  return zone?.diorama?.beyond === "plain" ? "plain" : null;
}

export function borderColour(data, width, height) {
  const sum = [0, 0, 0];
  let count = 0;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (x !== 0 && y !== 0 && x !== width - 1 && y !== height - 1) continue;
      const i = (y * width + x) * 4;
      sum[0] += data[i];
      sum[1] += data[i + 1];
      sum[2] += data[i + 2];
      count += 1;
    }
  }
  return sum.map((total) => (count ? total / count / 255 : 0));
}

export function plainBeyond(zone, pixels) {
  if (!beyondOf(zone) || !pixels) return [0, 0, 0, 0];
  const [r, g, b] = borderColour(pixels.data, pixels.width, pixels.height);
  return [r * DARKER, g * DARKER, b * DARKER, 1];
}

export function pixelsOf(image, size = SAMPLE) {
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  context.drawImage(image, 0, 0, size, size);
  return { data: context.getImageData(0, 0, size, size).data, width: size, height: size };
}
