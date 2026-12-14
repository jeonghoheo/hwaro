// Stage 6 hardening scene: external Khronos sample assets, one frame per probe.
//
//   t=0     assets/BoxTextured.glb (Khronos BoxTextured) - embedded palette PNG 256x256 with a
//           glTF minFilter 9986 (NearestMipmapLinear) sampler. The host builds the full 9-level
//           mip chain, logs one TEXTURE line, and the frame shows the textured, shaded box.
//   t=1..4  assets/BoxAnimated.glb (Khronos BoxAnimated) - one unnamed animation (duration
//           ~3.70833 s): node 0 translation LINEAR 0 -> 2.52 -> 2.52 -> 0 and node 2 rotation
//           LINEAR identity -> 180 deg about X over 1.25..2.5 s. Frames sample t=0, 1.25,
//           1.875 (rotation midpoint) and the end time (clamped keys).
//
// Every frame logs GLTFHARD with the light (dir/color/intensity/ambient), camera, clear colour
// and the host-sampled pose (pos/rot/scale per node). smoke_gltfhard.sh derives its pixel and
// animation expectations from those logged numbers and from the checked-in GLB bytes.
// Deterministic: no Math.random, no wall clock.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.03, 0.04, 0.06, 1.0];

const cv = hw.canvas(W, H, CLEAR);

const texModel = hw.kit.gltf("assets/BoxTextured.glb");
const animModel = hw.kit.gltf("assets/BoxAnimated.glb");

const camTex = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
const camAnim = hw.kit.camera({ fov: 50, pos: [0, 1.25, 4.8], lookAt: [0, 1.25, 0] });

const LIGHT = { dir: [0.35, 0.55, 0.75], color: [1, 1, 1], intensity: 1, ambient: 0.3 };

function poseLog(nodes) {
  const out = [];
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    const sc = typeof n.scale === "number" ? String(n.scale) : n.scale.join(",");
    out.push(n.name + ":pos=" + n.pos.join(",") + ":rot=" + n.rot.join(",") + ":scale=" + sc);
  }
  return out.join(";");
}

function drawNodes(nodes, cam) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    hw.kit.draw(cv, { mesh: n.mesh, camera: cam, pos: n.pos, rot: n.rot, scale: n.scale });
  }
}

const ANIM_STEPS = [
  { kind: "anim", note: "start", time: 0.0 },
  { kind: "anim", note: "rot-start", time: 1.25 },
  { kind: "anim", note: "rot-mid", time: 1.875 },
  { kind: "anim", note: "end", time: animModel.duration }
];

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  const L = hw.kit.light(LIGHT);
  const light = "dir=" + L.dir.join(",") + " color=" + L.color.join(",") +
    " intensity=" + L.intensity + " ambient=" + L.ambient;
  let extra;
  let kind;
  let note;
  if (t === 0) {
    kind = "textured";
    note = "mip";
    drawNodes(texModel.nodes, camTex);
    extra = " model=assets/BoxTextured.glb cam=0,0,3.2 fov=50 look=0,0,0 clear=0.03,0.04,0.06" +
      " nodes=" + poseLog(texModel.nodes);
  } else {
    const s = ANIM_STEPS[t - 1];
    kind = s.kind;
    note = s.note;
    const nodes = animModel.pose(s.time, 0);
    drawNodes(nodes, camAnim);
    extra = " model=assets/BoxAnimated.glb anim=0 time=" + s.time +
      " duration=" + animModel.duration + " cam=0,1.25,4.8 fov=50 look=0,1.25,0" +
      " clear=0.03,0.04,0.06 nodes=" + poseLog(nodes);
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("GLTFHARD t=" + t + " kind=" + kind + " note=" + note + " " + light + " " + extra +
    " center=" + info.center.join(","));
}
console.log("gltfhard scene done frames=" + N +
  " tex=" + texModel.nodes.length + "/" + texModel.animations.length +
  " anim=" + animModel.nodes.length + "/" + animModel.animations.length +
  " duration=" + animModel.duration);
