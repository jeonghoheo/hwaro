// Stage 3 glb scene: every visible triangle comes from a model file (assets/Box.glb, see
// assets/README.md). hw.kit.gltf() parses it, registers one mesh per primitive and applies the
// file's baseColorFactor through the existing material op; camera/draw/tween are the same kit
// primitives kit_scene.js uses. No raw geometry op appears in this file.
const W = params.width;
const H = params.height;
const CLEAR = [0.07, 0.09, 0.13, 1.0];
const TAU = Math.PI * 2;
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

// the model first: everything else is built around what the file actually contains
const model = hw.kit.gltf("assets/Box.glb");
console.log("gltf path=" + model.path + " bytes=" + model.bytes + " prims=" + model.prims.length + " nodes=" + model.nodes.length + " gen=" + model.generator);
const node = model.nodes[0];

const camAnim = { az: -0.55 };
const spin = { a: 0 };
hw.kit.tween(camAnim, { from: { az: -0.55 }, to: { az: 0.55 }, dur: 45, ease: "inOutSine", loop: "pingpong" });
hw.kit.tween(spin, { from: { a: 0 }, to: { a: TAU }, dur: N - 1, ease: "quadInOut", loop: false });

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  const az = camAnim.az;
  const cam = hw.kit.camera({
    fov: 50,
    pos: [Math.sin(az) * 3.4, 1.5, Math.cos(az) * 3.4],
    lookAt: [0.10, 0.06, 0]
  });
  // the node transform from the file (rotation is the glb's own) plus a scene-side spin on Y
  hw.kit.draw(cv, {
    mesh: node.mesh,
    camera: cam,
    pos: node.pos,
    rot: [node.rot[0], node.rot[1] + spin.a, node.rot[2]],
    scale: 1.7
  });

  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") + " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  if (t === 0 || t === 24) {
    console.log("PIXEL t=" + t + " center=" + info.center.join(",") + " expected=" + info.expected.join(","));
  }
}
console.log("gltf scene done frames", N);