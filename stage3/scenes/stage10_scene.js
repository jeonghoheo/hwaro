// Stage 10 scene: S10-B glTF loop/range + poseBlend and S10-C camera up probes.
//
// Frames (320x240 default in smoke_stage10.sh):
//   t=0 single_pose      gltf_anim.glb Spin at 0.5 via pose(time, animation)
//   t=1 single_blend     same pose via poseBlend([{animation:"Spin",time:0.5,weight:1}])
//                        -> must be PNG md5 identical to t=0
//   t=2 trs_blend        poseBlend Move/Spin/Pulse 0/1 weights 1 (pos 0, rot 45deg, scale 1.25)
//   t=3 skin_blend       gltf_skin.glb Rotate 0/1 weights 0.5/0.5 -> 45deg skin deform
//   t=4 morph_blend      gltf_morph.glb Morph 0/1 weights 0.5/0.5 -> shift (+0.2,+0.2)
//   t=5 cam_topdown      hw.kit.camera up=[0,0,-1], pos [0,4,0] looking down
//   t=6 cam_roll         hw.kit.camera up=[1,0,0], pos [0,0,4] rolled 90deg
//   t=7 pose_repeat      pose(1.25, "Move", {loop:"repeat", start:0.2, end:0.8}) == t 0.65
// Logs S10 WRAP / S10 WRAP_POSE / S10 BLEND_TRS / S10 FRAME lines for smoke_stage10.sh.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.03, 0.04, 0.06, 1.0];
const cv = hw.canvas(W, H, CLEAR);

const animModel = hw.kit.gltf("assets/gltf_anim.glb");
const skinModel = hw.kit.gltf("assets/gltf_skin.glb");
const morphModel = hw.kit.gltf("assets/gltf_morph.glb");

const redCube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: redCube, color: [0.9, 0.2, 0.2] });
const greenCube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: greenCube, color: [0.2, 0.9, 0.2] });

const AMBIENT = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 };

function drawNodes(nodes, cam) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    hw.kit.draw(cv, {
      mesh: n.mesh,
      camera: cam,
      pos: n.pos,
      rot: n.rot,
      scale: n.scale
    });
  }
}

const wRepeat = animModel.wrapTime("Move", 1.25, { loop: "repeat", start: 0.2, end: 0.8 });
const wPing = animModel.wrapTime("Move", 1.25, { loop: "pingpong", start: 0.2, end: 0.8 });
const wClampHi = animModel.wrapTime("Move", 2.0, { loop: "clamp", start: 0.2, end: 0.8 });
const wClampLo = animModel.wrapTime("Move", -0.5, { start: 0.2, end: 0.8 });
const wDef = animModel.wrapTime("Spin", 1.3, { loop: "repeat" });
console.log("S10 WRAP repeat=" + wRepeat.toFixed(6) + " pingpong=" + wPing.toFixed(6) +
  " clamp_hi=" + wClampHi.toFixed(6) + " clamp_lo=" + wClampLo.toFixed(6) +
  " repeat_default=" + wDef.toFixed(6));

const pr = animModel.pose(1.25, "Move", { loop: "repeat", start: 0.2, end: 0.8 });
const prRef = animModel.pose(0.65, "Move");
const pp = animModel.pose(1.25, "Move", { loop: "pingpong", start: 0.2, end: 0.8 });
const ppRef = animModel.pose(0.35, "Move");
const repeatMatch = Math.abs(pr[0].pos[0] - prRef[0].pos[0]) < 1e-4;
const pingMatch = Math.abs(pp[0].pos[0] - ppRef[0].pos[0]) < 1e-4;
console.log("S10 WRAP_POSE repeat_x=" + pr[0].pos[0].toFixed(6) + " repeat_ref=" + prRef[0].pos[0].toFixed(6) +
  " match=" + repeatMatch + " pingpong_x=" + pp[0].pos[0].toFixed(6) + " pingpong_ref=" + ppRef[0].pos[0].toFixed(6) +
  " match=" + pingMatch);

const trs = animModel.poseBlend([
  { animation: "Move", time: 0.0, weight: 1.0 },
  { animation: "Move", time: 1.0, weight: 1.0 },
  { animation: "Spin", time: 0.0, weight: 1.0 },
  { animation: "Spin", time: 1.0, weight: 1.0 },
  { animation: "Pulse", time: 0.0, weight: 1.0 },
  { animation: "Pulse", time: 1.0, weight: 1.0 }
]);
const trsScale = typeof trs[0].scale === "number" ? trs[0].scale : trs[0].scale[0];
console.log("S10 BLEND_TRS pos=" + trs[0].pos.map(function (v) { return v.toFixed(6); }).join(",") +
  " rot=" + trs[0].rot.map(function (v) { return v.toFixed(6); }).join(",") +
  " scale=" + trsScale.toFixed(6));

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  let probe = "";
  if (t === 0 || t === 1) {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
    const nodes = t === 0
      ? animModel.pose(0.5, "Spin")
      : animModel.poseBlend([{ animation: "Spin", time: 0.5, weight: 1.0 }]);
    drawNodes(nodes, cam);
    probe = t === 0 ? "single_pose" : "single_blend";
  } else if (t === 2) {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
    drawNodes(trs, cam);
    probe = "trs_blend";
  } else if (t === 3) {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
    const nodes = skinModel.poseBlend([
      { animation: "Rotate", time: 0.0, weight: 0.5 },
      { animation: "Rotate", time: 1.0, weight: 0.5 }
    ]);
    drawNodes(nodes, cam);
    probe = "skin_blend";
  } else if (t === 4) {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
    const nodes = morphModel.poseBlend([
      { animation: "Morph", time: 0.0, weight: 0.5 },
      { animation: "Morph", time: 1.0, weight: 0.5 }
    ]);
    drawNodes(nodes, cam);
    probe = "morph_blend";
  } else if (t === 5) {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 4, 0], lookAt: [0, 0, 0], up: [0, 0, -1] });
    hw.kit.draw(cv, { mesh: redCube, camera: cam, pos: [1.2, 0, -1.2], scale: 0.5 });
    hw.kit.draw(cv, { mesh: greenCube, camera: cam, pos: [-1.2, 0, 1.2], scale: 0.5 });
    probe = "cam_topdown";
  } else if (t === 6) {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0], up: [1, 0, 0] });
    hw.kit.draw(cv, { mesh: redCube, camera: cam, pos: [1, 0, 0], scale: 0.5 });
    hw.kit.draw(cv, { mesh: greenCube, camera: cam, pos: [0, -1, 0], scale: 0.5 });
    probe = "cam_roll";
  } else {
    hw.kit.light(AMBIENT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
    const nodes = animModel.pose(1.25, "Move", { loop: "repeat", start: 0.2, end: 0.8 });
    drawNodes(nodes, cam);
    probe = "pose_repeat";
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("S10 FRAME t=" + t + " probe=" + probe + " center=" + info.center.join(",") +
    " corner=" + info.corner.join(","));
}
console.log("stage10 scene done frames=" + N);
