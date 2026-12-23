// Teaser clay P3 Rena COLOR1 candidate (2026-12-23) — face closeup 4-view review of rena_color1 (face3 geometry frozen + colored clay palette pass).
// Copy of scenes/teaser_clay_p3_rena_face3.js: identical except the GLB path/labels (camera/light/grade/clay/frames unchanged). ONE GLB
//   assets/teaser/clay_p3/rena_color1/rena_color1.glb (color1 GLB md5 a8789e9c4c693700a2cd78dfad83e60d, clay_rena_p3_color1, 15 prims, 2 shared normal maps)
// Same fov 26, LIGHT, GRADE, hw.kit.clay, clear color and 4-frame layout as loop1; only framing constants change.
// Camera constants (final): fov=26; faceFront/face34(az 32 deg)/faceSide D=1.13, EYE=0.86, LOOK=[0.0,0.86,0.0];
//   faceFrontLower D=0.95, EYE=0.78, LOOK=[0.0,0.78,0.0]. Views: faceFront, face34, faceSide, faceFrontLower.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.070, 0.074, 0.082, 1.0];
const cv = hw.canvas(W, H, CLEAR);
const model = hw.kit.gltf("assets/teaser/clay_p3/rena_color1/rena_color1.glb");
console.log("TEASER P3 RENA LOAD path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " generator=" + model.generator);

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.55, grain: 0.050, grainScale: 16, rim: 0.30 } });
const GRADE = {
  aa: 1, exposure: 1.12, tonemap: "aces", bloom: 0.0, bloomThreshold: 0.90,
  brightness: 1.03, contrast: 1.06, saturation: 1.00, vignette: 0.08
};
const LIGHT = { dir: [-0.45, 0.55, 0.70], color: [1.0, 0.98, 0.95], intensity: 1.25, ambient: 0.42, shadow: false };
const FOV = 26;
const D = 1.13, EYE = 0.86, LOOK = [0.0, 0.86, 0.0];
const D_LOW = 0.95, EYE_LOW = 0.78, LOOK_LOW = [0.0, 0.78, 0.0];
const SHOTS = [
  { name: "faceFront", pos: [0.0, EYE, D], look: LOOK },
  { name: "face34", pos: [Math.round(Math.sin(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0, EYE, Math.round(Math.cos(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0], look: LOOK },
  { name: "faceSide", pos: [D, EYE, 0.0], look: LOOK },
  { name: "faceFrontLower", pos: [0.0, EYE_LOW, D_LOW], look: LOOK_LOW }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: FOV, pos: shot.pos, lookAt: shot.look });
  let draws = 0;
  for (let i = 0; i < model.nodes.length; i++) {
    const nd = model.nodes[i];
    hw.kit.draw(cv, { mesh: nd.mesh, camera: cam, pos: [0.0, 0.0, 0.0], rot: [0.0, 0.0, 0.0], scale: 1.0 });
    draws++;
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER P3 RENA FRAME t=" + t + " shot=" + shot.name + " draws=" + draws +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
