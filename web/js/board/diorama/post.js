// The presentation pass of the HD-2D page: the scene is drawn into a texture (with mipmaps), then one full-screen
// shader makes the picture. Tilt-shift: the soft focus grows toward the top and the bottom of the screen and leaves a
// sharp band across the middle. A light glow from the brightest parts (read from the small mipmaps). A gentle
// warm grade and a vignette.
//
//   makePost(renderer) -> {render(scene, camera), resize(w, h), apply(settings, tilt), dispose()}
//   apply(settings, tilt)   settings: a lighting preset's `post` ({glow, glowFrom, vignette, blur}); tilt: the
//                           camera's angle above the ground, in radians: a low camera blurs less

import * as THREE from "../../../vendor/three/three.module.js";

const SETTINGS = {
  sharpBand: 0.3, // half the height of the sharp band, in screen heights
  ramp: 0.45, // how far beyond the band the blur reaches its full size
  blur: 3.0, // the largest blur radius, in pixels at 1000 pixels high: gentle, so what a player reads stays sharp
  glow: 0.4,
  glowFrom: 0.6, // linear brightness where the glow starts
  vignette: 0.42,
};

const VERTEX = /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

const FRAGMENT = /* glsl */ `
uniform sampler2D tScene;
uniform vec2 size;
uniform float sharpBand, ramp, blur, glow, glowFrom, vignette, focusY;
varying vec2 vUv;

vec3 softFocus(vec2 uv, float radius) {
  // 24 taps on a golden-angle spiral; each tap reads a smaller mipmap as the radius grows, so it stays smooth
  vec3 sum = vec3(0.0);
  float lod = log2(max(radius / 4.0, 1.0));
  for (int i = 0; i < 24; i++) {
    float r = sqrt((float(i) + 0.5) / 24.0) * radius;
    float a = float(i) * 2.39996;
    sum += textureLod(tScene, uv + vec2(cos(a), sin(a)) * r / size, lod).rgb;
  }
  return sum / 24.0;
}

void main() {
  float away = abs(vUv.y - focusY);
  float amount = smoothstep(sharpBand, sharpBand + ramp, away);
  float radius = amount * amount * blur * size.y / 1000.0;
  // the soft focus fades in, so no seam runs straight across the screen where it starts
  vec3 sharp = texture2D(tScene, vUv).rgb;
  vec3 color = radius > 0.05 ? mix(sharp, softFocus(vUv, radius), smoothstep(0.05, 1.2, radius)) : sharp;

  vec3 halo = textureLod(tScene, vUv, 3.0).rgb * 0.4 + textureLod(tScene, vUv, 5.0).rgb * 0.35
    + textureLod(tScene, vUv, 6.5).rgb * 0.25;
  color += max(halo - glowFrom, 0.0) * glow * 2.0;

  // a gentle grade: warm highlights, a touch more colour, a soft shoulder
  float luma = dot(color, vec3(0.2126, 0.7152, 0.0722));
  color = mix(vec3(luma), color, 1.1);
  color *= mix(vec3(0.97, 0.98, 1.04), vec3(1.04, 1.0, 0.94), smoothstep(0.1, 0.8, luma));
  color = color / (1.0 + 0.12 * color);
  color *= 1.1;

  vec2 q = vUv - 0.5;
  q.x *= size.x / size.y;
  color *= mix(1.0 - vignette, 1.0, smoothstep(0.98, 0.32, length(q)));

  gl_FragColor = linearToOutputTexel(vec4(max(color, 0.0), 1.0));
}`;

export function makePost(renderer) {
  const target = new THREE.WebGLRenderTarget(1, 1, {
    type: THREE.HalfFloatType,
    samples: 4,
    generateMipmaps: true,
    minFilter: THREE.LinearMipmapLinearFilter,
    magFilter: THREE.LinearFilter,
  });
  const material = new THREE.ShaderMaterial({
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
    uniforms: {
      tScene: { value: target.texture },
      size: { value: new THREE.Vector2(1, 1) },
      focusY: { value: 0.5 },
      ...Object.fromEntries(Object.entries(SETTINGS).map(([k, v]) => [k, { value: v }])),
    },
    depthTest: false,
    depthWrite: false,
  });
  const screen = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  screen.frustumCulled = false;
  const postScene = new THREE.Scene();
  postScene.add(screen);
  const postCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  function resize(w, h) {
    target.setSize(w, h);
    material.uniforms.size.value.set(w, h);
  }

  function render(scene, camera) {
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    renderer.render(postScene, postCamera);
  }

  function apply(settings, tilt) {
    const degrees = (tilt * 180) / Math.PI;
    const low = THREE.MathUtils.smoothstep(degrees, 20, 50);
    material.uniforms.blur.value = settings.blur * (0.35 + 0.65 * low);
    material.uniforms.glow.value = settings.glow;
    material.uniforms.glowFrom.value = settings.glowFrom;
    material.uniforms.vignette.value = settings.vignette;
  }

  function dispose() {
    target.dispose();
    material.dispose();
    screen.geometry.dispose();
  }

  return { render, resize, apply, dispose };
}
