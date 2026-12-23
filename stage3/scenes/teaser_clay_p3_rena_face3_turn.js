// Teaser clay P3 Rena FACE3 TURN scene (2026-12-22) — face3 closeup 4 views + head_turn rotation frames t=0,1,2,3.
// Copy of scenes/teaser_clay_p3_rena_face3.js camera/light/grade/clay, loads the skinned+animated GLB
//   assets/teaser/clay_p3/rena_face3_turn/rena_face3_turn.glb (2-joint skin body/head, head_turn clip 4.0s)
// and samples model.pose(time, "head_turn") on the turn frames. Kit-only, deterministic.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.070, 0.074, 0.082, 1.0];
const cv = hw.canvas(W, H, CLEAR);
const model = hw.kit.gltf("assets/teaser/clay_p3/rena_face3_turn/rena_face3_turn.glb");
console.log("TEASER P3 RENA LOAD path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " generator=" + model.generator);
const animInfo = model.animations.map(function (a) { return a.name + ":" + a.duration; }).join("|");
console.log("TEASER P3 RENA ANIM clips=" + model.animations.length + " info=" + animInfo + " duration=" + model.duration);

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
  { name: "faceFront", pos: [0.0, EYE, D], look: LOOK, time: 0.0 },
  { name: "face34", pos: [Math.round(Math.sin(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0, EYE, Math.round(Math.cos(32.0 * Math.PI / 180.0) * D * 1000) / 1000.0], look: LOOK, time: 0.0 },
  { name: "faceSide", pos: [D, EYE, 0.0], look: LOOK, time: 0.0 },
  { name: "faceFrontLower", pos: [0.0, EYE_LOW, D_LOW], look: LOOK_LOW, time: 0.0 },
  { name: "turn_t0", pos: [0.0, EYE, D], look: LOOK, time: 0.0 },
  { name: "turn_t1", pos: [0.0, EYE, D], look: LOOK, time: 1.0 },
  { name: "turn_t2", pos: [0.0, EYE, D], look: LOOK, time: 2.0 },
  { name: "turn_t3", pos: [0.0, EYE, D], look: LOOK, time: 3.0 }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: FOV, pos: shot.pos, lookAt: shot.look });
  const nodes = model.pose(shot.time, "head_turn");
  let draws = 0;
  for (let i = 0; i < nodes.length; i++) {
    const nd = nodes[i];
    hw.kit.draw(cv, { mesh: nd.mesh, camera: cam, pos: [0.0, 0.0, 0.0], rot: [0.0, 0.0, 0.0], scale: 1.0 });
    draws++;
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER P3 RENA FRAME t=" + t + " shot=" + shot.name + " time=" + shot.time.toFixed(2) + " draws=" + draws +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
