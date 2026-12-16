// Teaser body B0 preview — MPFB2 CC0 neck-down full bodies (jeongho 172cm / lena 157cm).
// Kit-only (hw.kit.* + hw.kit.clay/postFX Stage 11 surface), deterministic (no RNG / wall-clock calls).
// 8 shots at 1920x1080: jeongho/lena front, 3/4, side; jeongho hand close-up; test-pose pair
// (elbow 90deg, left knee bend, neck rotation from the testpose clip sampled at t=0.5 s).
const W = params.width;
const H = params.height;
const N = hw.frames();
const cv = hw.canvas(W, H, [0.055, 0.075, 0.11, 1.0]);

const jh = hw.kit.gltf("assets/teaser/body/jeongho_body.glb");
const ln = hw.kit.gltf("assets/teaser/body/lena_body.glb");
console.log("TEASER BODY jeongho path=" + jh.path + " bytes=" + jh.bytes + " prims=" + jh.prims.length +
  " nodes=" + jh.nodes.length + " anims=" + jh.animations.map(function (a) { return a.name + ":" + a.duration; }).join("|") +
  " duration=" + jh.duration + " generator=" + jh.generator);
console.log("TEASER BODY lena path=" + ln.path + " bytes=" + ln.bytes + " prims=" + ln.prims.length +
  " nodes=" + ln.nodes.length + " anims=" + ln.animations.map(function (a) { return a.name + ":" + a.duration; }).join("|") +
  " duration=" + ln.duration + " generator=" + ln.generator);

// studio floor
const floor = hw.kit.mesh({ shape: "plane", size: 10 });
hw.kit.material({ mesh: floor, color: [0.78, 0.82, 0.87] });

hw.kit.clay({ toon: { bands: 3, softness: 0.1 }, clay: { wrap: 0.35, grain: 0.25, grainScale: 9, rim: 0.15 } });

const LIGHT_WARM = { dir: [-0.35, 0.72, 0.62], color: [1.0, 0.94, 0.86], intensity: 1.04, ambient: 0.54 };
const LIGHT_COOL = { dir: [0.42, 0.68, 0.58], color: [0.92, 0.95, 1.0], intensity: 1.02, ambient: 0.54 };
const GRADE = {
  aa: 2, exposure: 1.0, tonemap: "reinhard", bloom: 0.24, bloomThreshold: 0.82,
  vignette: 0.24, brightness: 1.03, contrast: 1.02, saturation: 1.10,
  outline: { width: 1, color: [0.08, 0.075, 0.10], threshold: 0.08 }
};

const SHOTS = [
  { name: "jh_front", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [0.0, 0.80, 3.35], look: [0.0, 0.73, 0.0], fov: 30, light: LIGHT_WARM },
  { name: "jh_threequarter", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [-1.35, 0.98, 2.78], look: [0.0, 0.73, 0.0], fov: 31, light: LIGHT_WARM },
  { name: "jh_side", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [3.25, 0.82, 0.05], look: [0.0, 0.72, 0.0], fov: 31, light: LIGHT_COOL },
  { name: "lena_front", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [0.0, 0.72, 3.05], look: [0.0, 0.66, 0.0], fov: 30, light: LIGHT_WARM },
  { name: "lena_threequarter", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [1.20, 0.90, 2.45], look: [0.0, 0.66, 0.0], fov: 31, light: LIGHT_WARM },
  { name: "lena_side", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [-2.95, 0.75, 0.10], look: [0.0, 0.65, 0.0], fov: 31, light: LIGHT_COOL },
  { name: "hand_closeup", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [0.64, 1.02, 1.06], look: [0.55, 0.94, 0.12], fov: 28, light: LIGHT_WARM },
  { name: "test_pose", pose: "testpose", actors: [
      { m: jh, x: -0.38, z: 0.0, yaw: 0.0, s: 1.0 },
      { m: ln, x: 0.38, z: 0.0, yaw: 0.0, s: 1.0 }
    ],
    pos: [0.0, 0.92, 3.55], look: [0.0, 0.76, 0.0], fov: 32, light: LIGHT_WARM }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(shot.light);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, 0, 0], scale: 1 });
  const poseT = shot.pose === "testpose" ? 0.5 : 0.0;
  let draws = 1;
  let nodeCount = 0;
  for (let ai = 0; ai < shot.actors.length; ai++) {
    const act = shot.actors[ai];
    const posed = act.m.pose(poseT, "testpose");
    nodeCount += posed.length;
    for (let i = 0; i < posed.length; i++) {
      const nd = posed[i];
      hw.kit.draw(cv, {
        mesh: nd.mesh, camera: cam,
        pos: [act.x, 0.0, act.z], rot: [0.0, act.yaw, 0.0], scale: act.s
      });
      draws++;
    }
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER BODY SHOT t=" + t + " shot=" + shot.name + " pose=" + shot.pose +
    " poseT=" + poseT.toFixed(2) + " actors=" + shot.actors.length);
  console.log("TEASER FRAME t=" + t + " shot=" + shot.name + " draws=" + draws +
    " nodes=" + nodeCount + " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
