// Stage 6 scene: the glTF material/texture and node-animation units, one frame per probe.
//
//   unit S6-A (embedded PNG + sampler), frames 0..1
//   t=0  gltf_tex.glb  - left quad baseColorFactor [1,1,1,1], right quad [0.5,1,0.5];
//                        the shared 8x8 quadrant image is nearest-sampled so the smoke can
//                        derive every expected pixel from the logged light/material/sRGB.
//   t=1  gltf_wrap.glb - uv 0..2: clamp quad vs repeat quad, same image (2 uploads because the
//                        sampler differs); u=1.25 separates edge colour from the repeated column.
//
//   unit S6-B (node TRS animation), frames 2..15
//   t=2..7   gltf_anim.glb "Move": t=0 / 0.5 / 1 / 1.5(clamped) / -0.5(clamped to 0) /
//            0.5 selected by name (must equal the index pick at t=3). The child quad is a child
//            of the animated parent, so the logged child pos is the composed world translation.
//   t=8..9   "Spin": child rotation LINEAR 0 -> 90 deg; t=0.5 is the slerp 45 deg pose.
//   t=10..12 "Pulse": child scale CUBICSPLINE 1 -> 1.5; t=0.5 samples 1.25 (zero tangents).
//   t=13..15 gltf_anim_tex.glb "Move": animated textured quad at t=0/0.5/1; the quadrant
//            colours must survive the animation.
//   t=16     "Spin" at t=0.5 selected by name (must equal the index pick at t=9).
//
// Every frame logs GLTFEXT with the light (dir/color/intensity/ambient), camera (pos/fov), canvas,
// model placement and the sampled pose (pos/rot/scale) it drew. smoke_gltfext.sh computes all
// pixel expectations from those numbers and the fixture formulas; no expected pixel is hard-coded
// in this scene. Deterministic by construction: no Math.random, no wall clock.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.02, 0.02, 0.04, 1.0];

const cv = hw.canvas(W, H, CLEAR);

const tex = hw.kit.gltf("assets/gltf_tex.glb");
const wrap = hw.kit.gltf("assets/gltf_wrap.glb");
const anim = hw.kit.gltf("assets/gltf_anim.glb");
const animTex = hw.kit.gltf("assets/gltf_anim_tex.glb");

const camTex = hw.kit.camera({ fov: 50, pos: [0, 0, 3.6], lookAt: [0, 0, 0] });
const camAnim = hw.kit.camera({ fov: 50, pos: [0, 0, 3.0], lookAt: [0, 0, 0] });

const LIGHT = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 1, ambient: 0.25 };

function poseLog(nodes) {
  const out = [];
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    out.push(n.name + ":pos=" + n.pos.join(",") + ":rot=" + n.rot.join(",") + ":scale=" + n.scale);
  }
  return out.join(";");
}

function drawNodes(nodes, cam) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    hw.kit.draw(cv, { mesh: n.mesh, camera: cam, pos: n.pos, rot: n.rot, scale: n.scale });
  }
}

function animIndex(name) {
  for (let i = 0; i < anim.animations.length; i++) {
    if (anim.animations[i].name === name) return i;
  }
  return -1;
}

const STEPS = [
  { unit: "S6-A", note: "tex", kind: "tex" },
  { unit: "S6-A", note: "wrap", kind: "wrap" },
  { unit: "S6-B", note: "move", kind: "anim", anim: "Move", pick: "index", time: 0.0 },
  { unit: "S6-B", note: "move", kind: "anim", anim: "Move", pick: "index", time: 0.5 },
  { unit: "S6-B", note: "move", kind: "anim", anim: "Move", pick: "index", time: 1.0 },
  { unit: "S6-B", note: "move", kind: "anim", anim: "Move", pick: "index", time: 1.5 },
  { unit: "S6-B", note: "move", kind: "anim", anim: "Move", pick: "index", time: -0.5 },
  { unit: "S6-B", note: "move", kind: "anim", anim: "Move", pick: "name", time: 0.5 },
  { unit: "S6-B", note: "spin", kind: "anim", anim: "Spin", pick: "index", time: 0.0 },
  { unit: "S6-B", note: "spin", kind: "anim", anim: "Spin", pick: "index", time: 0.5 },
  { unit: "S6-B", note: "pulse", kind: "anim", anim: "Pulse", pick: "index", time: 0.0 },
  { unit: "S6-B", note: "pulse", kind: "anim", anim: "Pulse", pick: "index", time: 0.5 },
  { unit: "S6-B", note: "pulse", kind: "anim", anim: "Pulse", pick: "index", time: 1.0 },
  { unit: "S6-B", note: "animtex", kind: "animtex", anim: "Move", time: 0.0 },
  { unit: "S6-B", note: "animtex", kind: "animtex", anim: "Move", time: 0.5 },
  { unit: "S6-B", note: "animtex", kind: "animtex", anim: "Move", time: 1.0 },
  { unit: "S6-B", note: "spin", kind: "anim", anim: "Spin", pick: "name", time: 0.5 }
];

for (let t = 0; t < N; t++) {
  const s = STEPS[t];
  hw.kit.tick(t);
  const L = hw.kit.light(LIGHT);
  const light = "dir=" + L.dir.join(",") + " color=" + L.color.join(",") +
    " intensity=" + L.intensity + " ambient=" + L.ambient;
  let extra;
  if (s.kind === "tex") {
    drawNodes(tex.nodes, camTex);
    extra = " model=assets/gltf_tex.glb cam=0,0,3.6 fov=50 w=" + W + " h=" + H +
      " quad=1.7 left=-1.05,0,0 right=1.05,0,0 lf=1,1,1 rf=0.5,1,0.5 img=8x8 uvmax=1";
  } else if (s.kind === "wrap") {
    drawNodes(wrap.nodes, camTex);
    extra = " model=assets/gltf_wrap.glb cam=0,0,3.6 fov=50 w=" + W + " h=" + H +
      " quad=1.7 clamp=-1.05,0,0 repeat=1.05,0,0 lf=1,1,1 rf=1,1,1 img=8x8 uvmax=2";
  } else if (s.kind === "animtex") {
    const nodes = animTex.pose(s.time, animIndex(s.anim));
    drawNodes(nodes, camAnim);
    extra = " model=assets/gltf_anim_tex.glb anim=" + s.anim + " time=" + s.time +
      " pick=index cam=0,0,3 fov=50 w=" + W + " h=" + H +
      " quad=1.7 lf=1,1,1 rf=1,1,1 img=8x8 uvmax=1 nodes=" + poseLog(nodes);
  } else {
    const aidx = animIndex(s.anim);
    const sel = s.pick === "name" ? s.anim : aidx;
    const nodes = anim.pose(s.time, sel);
    drawNodes(nodes, camAnim);
    extra = " model=assets/gltf_anim.glb anim=" + s.anim + " time=" + s.time +
      " pick=" + s.pick + " index=" + aidx + " cam=0,0,3 fov=50 w=" + W + " h=" + H +
      " quad=1.2x0.6 nodes=" + poseLog(nodes);
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("GLTFEXT t=" + t + " unit=" + s.unit + " note=" + s.note + " " + light + " " + extra +
    " center=" + info.center.join(","));
}
console.log("gltfext scene done frames=" + N + " tex=" + tex.nodes.length + "/" + tex.animations.length +
  " wrap=" + wrap.nodes.length + "/" + wrap.animations.length +
  " anim=" + anim.nodes.length + "/" + anim.animations.length +
  " animtex=" + animTex.nodes.length + "/" + animTex.animations.length);