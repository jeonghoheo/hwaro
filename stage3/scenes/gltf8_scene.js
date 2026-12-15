// Stage 8 scene: glTF skins (Fox path) + morph targets/weights (AnimatedMorphCube path).
// 9 frames, one fixture/pose per frame; each step names its light explicitly:
//   t=0 skin       assets/gltf_skin.glb        t=0 rest (2 bones, IBM, f32 weights, NORMAL)   ambient-only
//   t=1 skin       assets/gltf_skin.glb        t=1 joint1 rotated 90deg about Z (pivot x=0.5) ambient-only
//   t=2 skin_flat  assets/gltf_skin_flat.glb   t=0 (NORMAL absent -> flat, non-indexed, u16 joints, u8 weights) ambient-only
//   t=3 skin_flat  assets/gltf_skin_flat.glb   t=1 (must match skin t=1 pixel-for-pixel)      ambient-only
//   t=4 morph      assets/gltf_morph.glb       t=0 weights [0,0]                              ambient-only
//   t=5 morph      assets/gltf_morph.glb       t=1 weights [1,1] (2 targets POSITION/NORMAL, LINEAR) ambient-only
//   t=6 cubic      assets/gltf_morph_cubic.glb t=0.5 CUBICSPLINE Hermite weight 0.625         ambient-only
//   t=7 morph_skin assets/gltf_morph_skin.glb  static node weights[1] applied then 90deg skin rotation ambient-only
//   t=8 morph_lit  assets/gltf_morph.glb       t=1 weights [1,1] with directional light (intensity 1, ambient 0.25)
// Frames 0..7 use ambient 1 / intensity 0 so colour checks isolate geometry; frame 8 verifies the
// morphed NORMAL deltas (normalize([1,1,1])) through lambert shading.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.03, 0.04, 0.06, 1.0];

const cv = hw.canvas(W, H, CLEAR);
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });

const models = {
  skin: hw.kit.gltf("assets/gltf_skin.glb"),
  flat: hw.kit.gltf("assets/gltf_skin_flat.glb"),
  morph: hw.kit.gltf("assets/gltf_morph.glb"),
  cubic: hw.kit.gltf("assets/gltf_morph_cubic.glb"),
  morph_skin: hw.kit.gltf("assets/gltf_morph_skin.glb")
};

const STEPS = [
  { probe: "skin", model: "assets/gltf_skin.glb", key: "skin", time: 0.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "skin_rot", model: "assets/gltf_skin.glb", key: "skin", time: 1.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "skin_flat", model: "assets/gltf_skin_flat.glb", key: "flat", time: 0.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "skin_flat_rot", model: "assets/gltf_skin_flat.glb", key: "flat", time: 1.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "morph0", model: "assets/gltf_morph.glb", key: "morph", time: 0.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "morph1", model: "assets/gltf_morph.glb", key: "morph", time: 1.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "cubic_mid", model: "assets/gltf_morph_cubic.glb", key: "cubic", time: 0.5,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "morph_skin", model: "assets/gltf_morph_skin.glb", key: "morph_skin", time: 0.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 } },
  { probe: "morph1_lit", model: "assets/gltf_morph.glb", key: "morph", time: 1.0,
    light: { dir: [0, 0, 1], color: [1, 1, 1], intensity: 1, ambient: 0.25 } }
];

function poseLog(nodes) {
  const out = [];
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    const sc = typeof n.scale === "number" ? n.scale : n.scale.join(",");
    out.push(n.name + ":pos=" + n.pos.join(",") + ":rot=" + n.rot.join(",") + ":scale=" + sc);
  }
  return out.join(";");
}

function drawNodes(nodes) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    hw.kit.draw(cv, { mesh: n.mesh, camera: cam, pos: n.pos, rot: n.rot, scale: n.scale });
  }
}

for (let t = 0; t < N; t++) {
  const s = STEPS[t];
  hw.kit.tick(t);
  hw.kit.light(s.light);
  const model = models[s.key];
  const nodes = model.pose(s.time);
  drawNodes(nodes);
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("GLTF8 t=" + t + " probe=" + s.probe + " model=" + s.model + " time=" + s.time +
    " cam=0,0,3.2 fov=50 w=" + W + " h=" + H +
    " clear=" + CLEAR[0] + "," + CLEAR[1] + "," + CLEAR[2] +
    " nodes=" + poseLog(nodes) + " center=" + info.center.join(","));
}
console.log("gltf8 scene done frames=" + N + " models=" + STEPS.length);
