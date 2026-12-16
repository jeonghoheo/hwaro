// Teaser character rig PoC scene: hw.kit only (no raw geometry ops, no random/clock).
// Loads the Blender-built assets/teaser/clay_test_character.glb (5-bone skin, 2 morph targets,
// embedded PNG texture, one "wave" animation) and samples model.pose(time, "wave") across 5
// deterministic 1280x720 frames. Frames 9 and 27 (t=0.375 and t=1.125) have identical arm/spine
// keys and differ only in the blink morph weight (1.0 vs 0.0), so their md5 difference checks that
// pose() applies the exported morph-weights animation.
const W = params.width;
const H = params.height;
const CLEAR = [0.055, 0.085, 0.16, 1.0];
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

const model = hw.kit.gltf("assets/teaser/clay_test_character.glb");
const animInfo = model.animations.map(function (a) { return a.name + ":" + a.duration; }).join("|");
console.log("TEASER RIG clay_test_character path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " animations=" + animInfo +
  " duration=" + model.duration + " generator=" + model.generator);

// winter snow ground
const ground = hw.kit.mesh({ shape: "plane", size: 9 });
hw.kit.material({ mesh: ground, color: [0.80, 0.84, 0.90] });

// deterministic sample frames (24 fps): 0, 4, 9, 18, 27 -> 0, 0.1667, 0.375, 0.75, 1.125 s
const STEPS = [
  { name: "rig_rest", frame: 0, time: 0.0 },
  { name: "rig_lift_a", frame: 4, time: 4 / 24 },
  { name: "rig_up", frame: 9, time: 9 / 24 },
  { name: "rig_down", frame: 18, time: 18 / 24 },
  { name: "rig_up_morph_b", frame: 27, time: 27 / 24 }
];

const light = { dir: [-0.32, 0.72, 0.60], color: [1.0, 0.94, 0.86], intensity: 1.08, ambient: 0.48 };
const cam = hw.kit.camera({ fov: 34, pos: [0.28, 1.02, 3.55], lookAt: [0.0, 0.86, 0.0] });

for (let t = 0; t < N; t++) {
  const step = STEPS[t % STEPS.length];
  hw.kit.tick(t);
  hw.kit.light(light);
  const nodes = model.pose(step.time, "wave");
  hw.kit.draw(cv, { mesh: ground, camera: cam, pos: [0, 0, 0], scale: 1 });
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    // skinned primitives are emitted world-space by the engine (own node TRS ignored)
    hw.kit.draw(cv, { mesh: n.mesh, camera: cam, pos: [0, 0, 0], rot: [0, 0, 0], scale: 1 });
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER FRAME t=" + t + " shot=" + step.name + " frame=" + step.frame +
    " time=" + step.time.toFixed(4) + " anim=wave nodes=" + nodes.length +
    " draws=" + (nodes.length + 1) + " center=" + info.center.join(",") +
    " corner=" + info.corner.join(","));
}
