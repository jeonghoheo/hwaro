// Teaser clay P3 Rena prototype loop1 (2026-12-22) — 4-view review of the uncolored neutral-gray bust (Round B copy with hair lower-band tail fixes T1/T2/T3/T4/T6 only).
// Kit-only, deterministic (no RNG / wall-clock calls). Loads ONE GLB:
//   assets/teaser/clay_p3/rena_loop1/rena_loop1.glb (single mesh clay_rena_p3_loop1, 15 prims, 2 shared normal maps)
// Views (1920x1080, fov 26, same neutral key light / grade / full-bust framing for all): front, 34, side, back.
// Neutral mid-dark clear so the gray silhouette reads; no wall/bokeh.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.070, 0.074, 0.082, 1.0];
const cv = hw.canvas(W, H, CLEAR);
const model = hw.kit.gltf("assets/teaser/clay_p3/rena_loop1/rena_loop1.glb");
console.log("TEASER P3 RENA LOAD path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " generator=" + model.generator);

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.55, grain: 0.050, grainScale: 16, rim: 0.30 } });
const GRADE = {
  aa: 1, exposure: 1.12, tonemap: "aces", bloom: 0.0, bloomThreshold: 0.90,
  brightness: 1.03, contrast: 1.06, saturation: 1.00, vignette: 0.08
};
const LIGHT = { dir: [-0.45, 0.55, 0.70], color: [1.0, 0.98, 0.95], intensity: 1.25, ambient: 0.42, shadow: false };
const D = 2.47, EYE = 0.56, LOOK = [0.0, 0.545, 0.0];
const SHOTS = [
  { name: "front", pos: [0.0, EYE, D] },
  { name: "34", pos: [Math.round(Math.sin(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0, EYE, Math.round(Math.cos(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0] },
  { name: "side", pos: [D, EYE, 0.0] },
  { name: "back", pos: [0.0, EYE, -D] }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: 26, pos: shot.pos, lookAt: LOOK });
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
