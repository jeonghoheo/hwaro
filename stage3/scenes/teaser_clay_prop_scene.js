// Teaser clay matryoshka prop scene: hw.kit only (no raw geometry ops, no random/clock).
// Loads the Blender-built assets/teaser/clay_matrioshka.glb through hw.kit.gltf and renders two
// deterministic 1280x720 shots: t0 clay_hero (frontal hero) and t1 clay_angle (3/4 angle + model yaw).
const W = params.width;
const H = params.height;
const CLEAR = [0.055, 0.085, 0.16, 1.0];
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

const model = hw.kit.gltf("assets/teaser/clay_matrioshka.glb");
console.log("TEASER ASSET clay_matrioshka path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " generator=" + model.generator);

// winter snow ground
const ground = hw.kit.mesh({ shape: "plane", size: 9 });
hw.kit.material({ mesh: ground, color: [0.80, 0.84, 0.90] });

const SHOTS = [
  {
    name: "clay_hero",
    pos: [0.0, 1.02, 3.55],
    look: [0.0, 0.74, 0.0],
    fov: 34,
    rot: [0.0, 0.0, 0.0],
    light: { dir: [-0.35, 0.74, 0.58], color: [1.0, 0.94, 0.86], intensity: 1.06, ambient: 0.50 }
  },
  {
    name: "clay_angle",
    pos: [-2.05, 1.28, 2.92],
    look: [0.0, 0.72, 0.0],
    fov: 36,
    rot: [0.0, -0.48, 0.0],
    light: { dir: [0.42, 0.70, 0.58], color: [0.90, 0.94, 1.0], intensity: 1.02, ambient: 0.50 }
  }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.light(shot.light);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  hw.kit.draw(cv, { mesh: ground, camera: cam, pos: [0, 0, 0], scale: 1 });
  for (let i = 0; i < model.nodes.length; i++) {
    const node = model.nodes[i];
    hw.kit.draw(cv, {
      mesh: node.mesh,
      camera: cam,
      pos: [0, 0, 0],
      rot: shot.rot,
      scale: 1.15
    });
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER FRAME t=" + t + " shot=" + shot.name + " draws=" + (model.nodes.length + 1) +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
