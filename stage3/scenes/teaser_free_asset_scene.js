// Teaser CC0 free asset PoC scene: hw.kit only (no raw geometry ops, no random/clock).
// Loads the Blender-cleaned assets/teaser/free_lantern.glb (Poly Haven Lantern_01, CC0) and
// renders 3 deterministic 1280x720 frames on a winter-night snow ground built with kit meshes.
const W = params.width;
const H = params.height;
const CLEAR = [0.045, 0.070, 0.135, 1.0];
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

const model = hw.kit.gltf("assets/teaser/free_lantern.glb");
console.log("TEASER FREE free_lantern path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length +
  " generator=" + model.generator);

// winter night ground: snow plane + a low kit cube as a snow mound
const ground = hw.kit.mesh({ shape: "plane", size: 12 });
hw.kit.material({ mesh: ground, color: [0.80, 0.84, 0.90] });
const mound = hw.kit.mesh({ shape: "cube", size: 2 });
hw.kit.material({ mesh: mound, color: [0.74, 0.79, 0.87] });

const SHOTS = [
  {
    name: "free_lantern_hero",
    pos: [0.0, 0.62, 1.65],
    look: [0.0, 0.52, 0.0],
    fov: 32,
    rot: [0.0, 0.0, 0.0],
    scale: 3.3,
    light: { dir: [-0.38, 0.70, 0.60], color: [1.0, 0.90, 0.72], intensity: 1.12, ambient: 0.44 }
  },
  {
    name: "free_lantern_angle",
    pos: [-1.15, 0.78, 1.40],
    look: [0.0, 0.50, 0.0],
    fov: 34,
    rot: [0.0, -0.62, 0.0],
    scale: 3.3,
    light: { dir: [0.45, 0.66, 0.60], color: [0.86, 0.92, 1.0], intensity: 1.04, ambient: 0.42 }
  },
  {
    name: "free_lantern_close",
    pos: [0.62, 0.88, 1.10],
    look: [0.0, 0.58, 0.0],
    fov: 30,
    rot: [0.0, 0.72, 0.0],
    scale: 3.5,
    light: { dir: [0.18, 0.82, 0.54], color: [1.0, 0.94, 0.82], intensity: 1.14, ambient: 0.50 }
  }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(shot.light);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  hw.kit.draw(cv, { mesh: ground, camera: cam, pos: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: mound, camera: cam, pos: [-1.55, -0.18, -0.95], rot: [0, 0.35, 0], scale: 0.9 });
  for (let i = 0; i < model.nodes.length; i++) {
    const node = model.nodes[i];
    hw.kit.draw(cv, {
      mesh: node.mesh,
      camera: cam,
      pos: [0, 0, 0],
      rot: shot.rot,
      scale: shot.scale
    });
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER FRAME t=" + t + " shot=" + shot.name + " draws=" + (model.nodes.length + 2) +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
