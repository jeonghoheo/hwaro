// Teaser body B1 preview — MPFB2 CC0 neck-down bodies + procedural outfit / 512 skin+atlas textures.
// Kit-only (hw.kit.* + hw.kit.clay/postFX Stage 11 surface), deterministic (no RNG / wall-clock calls).
// 13 shots at 1920x1080: jeongho/lena front, 3/4, side, back; upper-body details; jeongho glove
// close-up; lena fur boots/hem detail; test-pose pair at t=0.5 s (testpose clip).
// Look follows the heads session: clay toon bands 3 softness 0.50, wrap 0.52, grain 0.026,
// grainScale 10, rim 0.13; postFX aa 2, exposure 1.0, tonemap "none", bloom 0 (8-bit finish
// path for the 128MiB texture budget), brightness 1.02, contrast 1.03, saturation 1.05,
// vignette 0.03, outline width 1 threshold 0.08.
const W = params.width;
const H = params.height;
const N = hw.frames();
const cv = hw.canvas(W, H, [0.84, 0.80, 0.72, 1.0]);

const jh = hw.kit.gltf("assets/teaser/body/jeongho_body.glb");
const ln = hw.kit.gltf("assets/teaser/body/lena_body.glb");

function trisOf(m) {
  let s = 0;
  for (let i = 0; i < m.prims.length; i++) { s += m.prims[i].triangles; }
  return s;
}
function primDesc(m) {
  const a = [];
  for (let i = 0; i < m.prims.length; i++) {
    a.push(m.prims[i].name + ":" + m.prims[i].triangles);
  }
  return a.join("|");
}
function animDesc(m) {
  const a = [];
  for (let i = 0; i < m.animations.length; i++) {
    a.push(m.animations[i].name + ":" + m.animations[i].duration);
  }
  return a.join("|");
}
console.log("TEASER BODY jeongho path=" + jh.path + " bytes=" + jh.bytes + " prims=" + jh.prims.length +
  " tris=" + trisOf(jh) + " images=2 nodes=" + jh.nodes.length + " prim_tris=" + primDesc(jh) +
  " anims=" + animDesc(jh) + " duration=" + jh.duration + " generator=" + jh.generator);
console.log("TEASER BODY lena path=" + ln.path + " bytes=" + ln.bytes + " prims=" + ln.prims.length +
  " tris=" + trisOf(ln) + " images=2 nodes=" + ln.nodes.length + " prim_tris=" + primDesc(ln) +
  " anims=" + animDesc(ln) + " duration=" + ln.duration + " generator=" + ln.generator);

// ---- warm retro studio backdrop (kit primitives / materials only) -----------------------
const floor = hw.kit.mesh({ shape: "plane", size: 14 });
hw.kit.material({ mesh: floor, color: [0.76, 0.67, 0.56] });            // warm wood-tan floor

const wall = hw.kit.mesh({ geom: hw.kit.primitives.box(9.0, 4.4, 0.10) });
hw.kit.material({ mesh: wall, color: [0.42, 0.55, 0.52] });           // muted sage-teal wall

const panel = hw.kit.mesh({ geom: hw.kit.primitives.box(2.5, 1.85, 0.06) });
hw.kit.material({ mesh: panel, color: [0.93, 0.82, 0.68] });          // warm cream panel

const barCoralL = hw.kit.mesh({ geom: hw.kit.primitives.box(0.09, 1.55, 0.05) });
hw.kit.material({ mesh: barCoralL, color: [0.86, 0.47, 0.36] });      // retro coral accent (left)
const barCoralR = hw.kit.mesh({ geom: hw.kit.primitives.box(0.09, 1.55, 0.05) });
hw.kit.material({ mesh: barCoralR, color: [0.86, 0.47, 0.36] });      // retro coral accent (right)
const barMustard = hw.kit.mesh({ geom: hw.kit.primitives.box(3.4, 0.06, 0.05) });
hw.kit.material({ mesh: barMustard, color: [0.88, 0.68, 0.36] });     // mustard shelf accent
const barTealLow = hw.kit.mesh({ geom: hw.kit.primitives.box(1.1, 0.04, 0.05) });
hw.kit.material({ mesh: barTealLow, color: [0.36, 0.50, 0.47] });     // deep teal lower accent
const lamp = hw.kit.mesh({ geom: hw.kit.primitives.sphere(0.16, 16) });
hw.kit.material({ mesh: lamp, color: [0.97, 0.86, 0.62], emissive: 0.35 });

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.52, grain: 0.026, grainScale: 10, rim: 0.13 } });

const GRADE = {
  aa: 2, exposure: 1.0, tonemap: "none", bloom: 0.0, bloomThreshold: 0.90,
  brightness: 1.02, contrast: 1.03, saturation: 1.05, vignette: 0.03,
  outline: { width: 1, color: [0.08, 0.075, 0.10], threshold: 0.08 }
};
const LIGHT = {
  dir: [-0.30, 0.50, 0.81], color: [1.0, 0.965, 0.915], intensity: 1.04, ambient: 0.56,
  shadow: false
};

const SHOTS = [
  { name: "jh_front", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [0.0, 0.80, 3.35], look: [0.0, 0.73, 0.0], fov: 30 },
  { name: "jh_threequarter", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: -0.62, s: 1.0 }],
    pos: [-0.55, 0.92, 3.18], look: [0.0, 0.73, 0.0], fov: 30 },
  { name: "jh_side", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: -1.57, s: 1.0 }],
    pos: [0.0, 0.82, 3.30], look: [0.0, 0.73, 0.0], fov: 30 },
  { name: "jh_back", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 3.14159265, s: 1.0 }],
    pos: [0.0, 0.80, 3.35], look: [0.0, 0.73, 0.0], fov: 30 },
  { name: "lena_front", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [0.0, 0.72, 3.05], look: [0.0, 0.66, 0.0], fov: 30 },
  { name: "lena_threequarter", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 0.62, s: 1.0 }],
    pos: [0.50, 0.84, 2.90], look: [0.0, 0.66, 0.0], fov: 30 },
  { name: "lena_side", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 1.57, s: 1.0 }],
    pos: [0.0, 0.74, 3.00], look: [0.0, 0.66, 0.0], fov: 30 },
  { name: "lena_back", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 3.14159265, s: 1.0 }],
    pos: [0.0, 0.72, 3.05], look: [0.0, 0.66, 0.0], fov: 30 },
  { name: "jh_detail", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.28, s: 1.0 }],
    pos: [0.42, 1.12, 1.62], look: [0.0, 1.12, 0.0], fov: 28 },
  { name: "lena_detail", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: -0.28, s: 1.0 }],
    pos: [-0.38, 1.02, 1.52], look: [0.0, 0.99, 0.0], fov: 28 },
  { name: "glove_closeup", pose: "rest", actors: [{ m: jh, x: 0.0, z: 0.0, yaw: 0.0, s: 1.0 }],
    pos: [0.86, 1.02, 0.78], look: [0.57, 0.93, 0.16], fov: 26 },
  { name: "boots_detail", pose: "rest", actors: [{ m: ln, x: 0.0, z: 0.0, yaw: 0.35, s: 1.0 }],
    pos: [0.62, 0.36, 1.15], look: [0.02, 0.28, 0.0], fov: 28 },
  { name: "test_pose_pair", pose: "testpose", actors: [
      { m: jh, x: -0.38, z: 0.0, yaw: 0.0, s: 1.0 },
      { m: ln, x: 0.38, z: 0.0, yaw: 0.0, s: 1.0 }
    ],
    pos: [0.0, 0.92, 3.55], look: [0.0, 0.76, 0.0], fov: 32 }
];

function drawBackdrop(cam) {
  hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: wall, camera: cam, pos: [0, 2.05, -1.45], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: panel, camera: cam, pos: [0, 1.12, -1.37], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: barCoralL, camera: cam, pos: [-1.62, 1.18, -1.34], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: barCoralR, camera: cam, pos: [1.62, 1.18, -1.34], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: barMustard, camera: cam, pos: [0, 0.44, -1.33], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: barTealLow, camera: cam, pos: [0, 0.30, -1.32], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: lamp, camera: cam, pos: [1.90, 2.30, -1.25], rot: [0, 0, 0], scale: 1 });
  return 8;
}

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  let draws = drawBackdrop(cam);
  const poseT = shot.pose === "testpose" ? 0.5 : 0.0;
  let nodeCount = 0;
  for (let ai = 0; ai < shot.actors.length; ai++) {
    const act = shot.actors[ai];
    const posed = act.m.pose(poseT, "testpose");
    nodeCount += posed.length;
    for (let i = 0; i < posed.length; i++) {
      const nd = posed[i];
      const np = nd.pos || [0, 0, 0];
      const nr = nd.rot || [0, 0, 0];
      hw.kit.draw(cv, {
        mesh: nd.mesh, camera: cam,
        pos: [act.x + np[0], np[1], act.z + np[2]],
        rot: [nr[0], nr[1] + act.yaw, nr[2]],
        scale: act.s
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