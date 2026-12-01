// The rock's shaders keep JS copies of two of their own functions: the sunk top's tone (rock-sunk-look.js sunkTone)
// and how far the rock is sunk at a place (rock-sink.js sunkOf against sunkness, which the pointer's boxes, the glows
// and the cut-outs follow). These tests run the shader's own text in node, read by a small GLSL reader, and compare
// it with the JS copy, so a change to one copy alone fails here and the drawn rock never parts from what follows it.
import assert from "node:assert/strict";
import test from "node:test";

import * as THREE from "../../web/vendor/three/three.module.js";
import { sunkLook, sunkTone } from "../../web/js/board/diorama/rock-sunk-look.js";
import { SINK_GLSL, sunkness } from "../../web/js/board/diorama/rock-sink.js";
import { setSink, sinkUniforms } from "../../web/js/board/diorama/rock-sunk.js";

// --- a reader of the GLSL these functions use: float and vec numbers, + - * /, comparisons, swizzles, calls,
// declarations and (if ...) return

const TOKEN = /\s*(\d+\.\d*|\.\d+|\d+|[A-Za-z_]\w*|<=|>=|==|[-+*/(),.<>])/y;

function tokensOf(text) {
  const out = [];
  TOKEN.lastIndex = 0;
  while (TOKEN.lastIndex < text.trimEnd().length) {
    const found = TOKEN.exec(text);
    if (!found) throw new Error(`cannot read GLSL at: ${text.slice(TOKEN.lastIndex)}`);
    out.push(found[1]);
  }
  return out;
}

const BINARY = { "<": 1, ">": 1, "<=": 1, ">=": 1, "==": 1, "+": 2, "-": 2, "*": 3, "/": 3 };
const OPS = { "+": "add", "-": "sub", "*": "mul", "/": "div" };

function expressionOf(text) {
  const tokens = tokensOf(text);
  let i = 0;
  const next = () => tokens[i++];
  const peek = () => tokens[i];
  function atom() {
    const token = next();
    if (token === "(") {
      const inner = parse(0);
      next(); // )
      return `(${inner})`;
    }
    if (token === "-") return `neg(${atom()})`;
    if (/^[\d.]/.test(token)) return token;
    if (peek() !== "(") return token;
    next(); // (
    const args = [];
    while (peek() !== ")") {
      args.push(parse(0));
      if (peek() === ",") next();
    }
    next(); // )
    return `${token}(${args.join(", ")})`;
  }
  function postfix() {
    let left = atom();
    while (peek() === ".") {
      next();
      left = `swizzle(${left}, "${next()}")`;
    }
    return left;
  }
  function parse(least) {
    let left = postfix();
    while (BINARY[peek()] > least) {
      const op = next();
      const right = parse(BINARY[op]);
      left = OPS[op] ? `${OPS[op]}(${left}, ${right})` : `(${left} ${op} ${right})`;
    }
    return left;
  }
  return parse(0);
}

function statementOf(line) {
  const declared = line.match(/^(?:const\s+)?(?:float|vec[234])\s+(\w+)\s*=\s*(.+)$/);
  if (declared) return `let ${declared[1]} = ${expressionOf(declared[2])};`;
  const guarded = line.match(/^if\s*\((.+)\)\s*return\s+(.+)$/);
  if (guarded) return `if (${expressionOf(guarded[1])}) return ${expressionOf(guarded[2])};`;
  const back = line.match(/^return\s+(.+)$/);
  if (back) return `return ${expressionOf(back[1])};`;
  throw new Error(`cannot read GLSL statement: ${line}`);
}

function functionOf(source, name) {
  const found = source.match(new RegExp(`(?:float|vec[234]) ${name}\\(([^)]*)\\) \\{([\\s\\S]*?)\\n\\}`));
  if (!found) throw new Error(`no GLSL function ${name}`);
  const params = found[1].split(",").map((param) => param.trim().split(/\s+/).pop());
  const lines = found[2]
    .replace(/\/\/.*$/gm, "")
    .split(";")
    .map((line) => line.trim())
    .filter(Boolean);
  return `function ${name}(${params.join(", ")}) {\n${lines.map(statementOf).join("\n")}\n}`;
}

const zipped = (op) => (a, b) => {
  if (typeof a === "number" && typeof b === "number") return op(a, b);
  const n = Array.isArray(a) ? a.length : b.length;
  return Array.from({ length: n }, (_, k) => op(Array.isArray(a) ? a[k] : a, Array.isArray(b) ? b[k] : b));
};
const clampOf = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const BUILT_IN = {
  add: zipped((a, b) => a + b),
  sub: zipped((a, b) => a - b),
  mul: zipped((a, b) => a * b),
  div: zipped((a, b) => a / b),
  neg: (a) => (Array.isArray(a) ? a.map((v) => -v) : -a),
  swizzle: (v, parts) => {
    const picked = [...parts].map((part) => v["xyzw".indexOf(part)]);
    return picked.length === 1 ? picked[0] : picked;
  },
  vec2: (a, b) => [a, b],
  dot: (a, b) => a.reduce((sum, v, k) => sum + v * b[k], 0),
  length: (a) => Math.hypot(...a),
  max: Math.max,
  min: Math.min,
  clamp: clampOf,
  mix: (a, b, t) => a + (b - a) * t,
  smoothstep: (a, b, v) => {
    const k = clampOf((v - a) / (b - a), 0, 1);
    return k * k * (3 - 2 * k);
  },
};

// The named GLSL functions of `source` as JS functions; uniforms: {name: number or [components]}.
function glslFunctions(source, names, uniforms = {}) {
  const env = { ...BUILT_IN, ...uniforms };
  const body = `${names.map((name) => functionOf(source, name)).join("\n")}\nreturn { ${names.join(", ")} };`;
  return new Function(...Object.keys(env), body)(...Object.values(env));
}

// --- the sunk top's tone

function sunkFragment() {
  const material = new THREE.MeshLambertMaterial();
  sunkLook(material, { rough: null, along: 1, up: 1 });
  const shader = {
    uniforms: {},
    vertexShader: THREE.ShaderLib.lambert.vertexShader,
    fragmentShader: THREE.ShaderLib.lambert.fragmentShader,
  };
  material.onBeforeCompile(shader, null);
  material.dispose();
  return shader.fragmentShader;
}

test("the sunk top's tone in the shader is the tone the tests check (sunkTone)", () => {
  const shaderTone = glslFunctions(sunkFragment(), ["sunkTone"]).sunkTone;
  for (let rim = 0; rim <= 8; rim += 0.25) {
    for (const sunk of [-0.2, 0, 0.3, 0.5, 1, 1.4]) {
      const want = sunkTone(rim, sunk);
      const got = shaderTone(rim, sunk);
      assert.ok(Math.abs(got - want) < 1e-6, `rim ${rim}, sunk ${sunk}: shader ${got}, JS ${want}`);
    }
  }
});

// --- how far the rock is sunk at a place

const VIEWS = [];
for (const level of [0, 0.35, 1]) {
  for (const angle of [0, 0.7, 2.3, 4]) {
    const toward = [Math.cos(angle), Math.sin(angle)];
    for (const hold of [null, [11, 9.5, 0.8]]) VIEWS.push({ level, focus: [10, 10], toward, hold });
  }
}

function shaderSunkOf(view) {
  const uniforms = sinkUniforms(2.2);
  setSink(uniforms, view);
  const { sinkView, sinkShape, sinkHold } = uniforms;
  const values = {
    sinkView: sinkView.value.toArray(),
    sinkShape: sinkShape.value.toArray(),
    sinkHold: sinkHold.value.toArray(),
  };
  return glslFunctions(SINK_GLSL, ["sunkAt", "sunkOf"], values).sunkOf;
}

test("the rock the shader presses down is the rock the pointer, the glows and the cards follow (sunkOf)", () => {
  for (const view of VIEWS) {
    const sunkOf = shaderSunkOf(view);
    for (let x = 6; x <= 14; x += 0.5) {
      for (let z = 6; z <= 14; z += 0.5) {
        const want = sunkness(view, x, z);
        const got = sunkOf([x, z]);
        const where = `level ${view.level}, toward ${view.toward.map((v) => v.toFixed(2))}, hold ${view.hold}`;
        assert.ok(Math.abs(got - want) < 1e-6, `${where} at ${x}, ${z}: shader ${got}, JS ${want}`);
      }
    }
  }
});
