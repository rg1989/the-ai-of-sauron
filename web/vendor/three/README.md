three.js 0.187.0 (MIT, see `LICENSE`), vendored so the game needs no build step.

- `three.module.js`, `three.core.js`: as published.
- `addons/` is `examples/jsm/` of the same release, with one change: the `'three'` imports of
  `loaders/GLTFLoader.js`, `utils/BufferGeometryUtils.js` and `utils/SkeletonUtils.js` are relative paths
  (`'../../three.module.js'`), so no import map is needed.
- `addons/libs/meshopt_decoder.module.js` decodes the meshopt geometry of the 3D board's models (`art/models/`).
