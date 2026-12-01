// The light of a room on lit materials (ported from the old fogged.js), and the fog of war (fog.js). A surface that may stand under a roof takes the light of the room there (indoors.js): no sun, a warmer
// and darker light, and the room's own fires and candles. It reads whether it is under a roof a little in front of
// its face, so the outer face of a wall stays in the street while its inner face is in the room. Out of doors it
// takes the cold light of the ways out (lamps of building 0).
//
//   roomLit(material, room, figure = false) -> material
//     room: the ground's uniforms {grid, indoor, indoorTint, indoorFill, figureFill, lampAt, lampTone, fog...}
//     (ground.js)
//     figure: a figure's model; out of a room it also takes figureFill, a light of its own in a dark scene (a cave,
//     the night), so a hero never stands as a black shape

import { FOG_GLSL } from "./fog.js";
import { INDOOR_GLSL } from "./indoors.js";

const VERTEX_HEAD = `
varying vec3 vRoomAt;
varying vec3 vRoomNormal;
varying vec2 vRoomSquare;
`;

const VERTEX_BODY = `
vec4 roomWorld = modelMatrix * vec4(transformed, 1.0);
vec3 roomNormal = normalize(mat3(modelMatrix) * objectNormal);
vRoomAt = roomWorld.xyz;
vRoomNormal = roomNormal;
vRoomSquare = roomWorld.xz + roomNormal.xz * 0.2;
`;

const FRAGMENT_HEAD = `
uniform vec2 grid;
${INDOOR_GLSL}
${FOG_GLSL}
varying vec3 vRoomAt;
varying vec3 vRoomNormal;
varying vec2 vRoomSquare;
`;

const FRAGMENT_BODY = `
vec4 room = texture2D(indoor, vRoomSquare / grid);
float inside = smoothstep(0.5, 0.6, room.r);
if (inside > 0.0) {
  vec3 lamps = lampLight(vRoomAt, normalize(vRoomNormal), floor(room.g * 255.0 + 0.5));
  vec3 lit = gl_FragColor.rgb * indoorTint + diffuseColor.rgb * (indoorFill + lamps);
  gl_FragColor.rgb = mix(gl_FragColor.rgb, lit, inside);
}
gl_FragColor.rgb += (diffuseColor.rgb * 2.4 + 0.045) * lampSoft(lampLight(vRoomAt, normalize(vRoomNormal), 0.0)) * (1.0 - inside);
`;

const FIGURE_BODY = `
gl_FragColor.rgb += diffuseColor.rgb * figureFill * (1.0 - inside);
`;

// Under the fog of war (fog.js): dark where never seen, dimmed where not seen now.
const FOG_BODY = `
gl_FragColor.rgb = fogged(gl_FragColor.rgb, vRoomAt.xz);
`;

export function roomLit(material, room, figure = false) {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, room);
    shader.vertexShader = VERTEX_HEAD + shader.vertexShader;
    shader.vertexShader = shader.vertexShader.replace(
      "#include <project_vertex>",
      `#include <project_vertex>\n${VERTEX_BODY}`,
    );
    shader.fragmentShader = FRAGMENT_HEAD + shader.fragmentShader;
    shader.fragmentShader = shader.fragmentShader.replace(
      "#include <opaque_fragment>",
      `#include <opaque_fragment>\n${FRAGMENT_BODY}${figure ? FIGURE_BODY : ""}${FOG_BODY}`,
    );
  };
  material.customProgramCacheKey = () => (figure ? "board-room-lit-figure" : "board-room-lit");
  return material;
}
