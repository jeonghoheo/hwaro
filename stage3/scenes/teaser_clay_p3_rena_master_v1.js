// Teaser clay P3 Rena MASTER v1 (2026-12-25) — S2 G1 first 3D preview of rena_master_v1.glb (S1 remodel build).
// Fork of scenes/teaser_clay_p3_rena_color1.js: fov 26, LIGHT, GRADE, clay preset, clear color and 4-frame layout
// unchanged. ONE GLB assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb (master_v1, 15 prims, 2 shared normal maps).
// Existing view set adopted (color1 scene): faceFront / face34 / faceSide / faceFrontLower (there is no "back" shot;
// color1's artifact file back_1080p.png actually stored faceFrontLower).
// Master-framing portrait mode (inferred from params.height > params.width, e.g. 1280x1600, frames=1): faceFrontMaster, camera solved from S0 master framing
// (hair top y=8px -> model 1.0951 m, chin y=784px -> 0.647 m; fov 26 => D=1.753, EYE=0.695, LOOK y=0.695), with S0
// scene-owned background #B7B5B3 pre-compensated for the inherited GRADE (exposure 1.12 + ACES; linear input 0.606/0.592/0.577 ->
// rendered ~#B7B5B3 at centre, vignette darkens corners to ~#B0AEAD); 4-view closeups keep the color1 CLEAR dark slate.
const W = params.width;
const H = params.height;
const N = hw.frames();
const PORTRAIT = H > W;   // 1920x1080 closeup 4-view (existing convention) vs 1280x1600 master-framing portrait
const CLEAR = PORTRAIT ? [0.606, 0.592, 0.577, 1.0] : [0.070, 0.074, 0.082, 1.0];
const cv = hw.canvas(W, H, CLEAR);
const model = hw.kit.gltf("assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb");
console.log("TEASER P3 RENA MASTER LOAD path=" + model.path + " bytes=" + model.bytes +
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
const D_MASTER = 1.753, EYE_MASTER = 0.695, LOOK_MASTER = [0.0, 0.695, 0.0];
const SHOTS_4 = [
  { name: "faceFront", pos: [0.0, EYE, D], look: LOOK },
  { name: "face34", pos: [Math.round(Math.sin(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0, EYE, Math.round(Math.cos(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0], look: LOOK },
  { name: "faceSide", pos: [D, EYE, 0.0], look: LOOK },
  { name: "faceFrontLower", pos: [0.0, EYE_LOW, D_LOW], look: LOOK_LOW }
];
const SHOTS_MASTER = [
  { name: "faceFrontMaster", pos: [0.0, EYE_MASTER, D_MASTER], look: LOOK_MASTER }
];
const SHOTS = PORTRAIT ? SHOTS_MASTER : SHOTS_4;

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
  console.log("TEASER P3 RENA MASTER FRAME t=" + t + " shot=" + shot.name + " draws=" + draws +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
