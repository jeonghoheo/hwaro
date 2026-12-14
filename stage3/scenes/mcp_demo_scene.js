// MCP E2E demo scene: two Khronos glTF samples staged on a kit floor.
//
//   assets/BoxTextured.glb  (left)  - embedded palette-PNG texture on the legacy textured path.
//   assets/BoxAnimated.glb   (right) - one animation (duration ~3.70833 s): the inner box rises
//                                      from the outer box and spins 180 deg, then returns. The
//                                      pose is sampled in a seamless loop over the frame count:
//                                      time = (t / N) * duration, pose(time, 0).
//
// Everything is hw.kit.* (camera, light, mesh/material primitives, gltf pose, draw) - no raw
// geometry ops, no Math.random, no wall clock. Deterministic for a given script+seed+params.
// The frame centre ray lands on the floor (analytic self-check) and the top-left corner is sky;
// the two models sit left/right of the centre gap.
const W = params.width;
const H = params.height;
const FPS = params.fps || 24;
const N = hw.frames();
const TAU = Math.PI * 2;
const CLEAR = [0.045, 0.06, 0.10, 1.0];
const FLOOR_Y = -0.72;

const cv = hw.canvas(W, H, CLEAR);

const texModel = hw.kit.gltf("assets/BoxTextured.glb");
const animModel = hw.kit.gltf("assets/BoxAnimated.glb");
const duration = animModel.duration;

// floor: one large kit plane, untextured so the centre probe stays analytic
const floor = hw.kit.mesh({ shape: "plane", size: 18 });
hw.kit.material({ mesh: floor, color: [0.17, 0.21, 0.29] });

const LIGHT = { dir: [0.42, 0.86, 0.58], color: [1.0, 0.97, 0.92], intensity: 1.18, ambient: 0.30 };

const TEX_X = -1.06;
const TEX_SCALE = 1.12;
const TEX_Y = FLOOR_Y + 0.5 * TEX_SCALE;

const ANIM_X = 1.08;
const ANIM_SCALE = 0.68;
const ANIM_Y = FLOOR_Y + 0.5 * ANIM_SCALE;

function drawTextured(cam) {
  for (let i = 0; i < texModel.nodes.length; i++) {
    const n = texModel.nodes[i];
    hw.kit.draw(cv, {
      mesh: n.mesh,
      camera: cam,
      pos: [TEX_X + n.pos[0], TEX_Y + n.pos[1], n.pos[2]],
      rot: n.rot,
      scale: TEX_SCALE
    });
  }
}

function drawAnimated(nodes, cam) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    const sc = typeof n.scale === "number" ? n.scale * ANIM_SCALE : ANIM_SCALE;
    hw.kit.draw(cv, {
      mesh: n.mesh,
      camera: cam,
      pos: [ANIM_X + n.pos[0] * ANIM_SCALE, ANIM_Y + n.pos[1] * ANIM_SCALE, n.pos[2] * ANIM_SCALE],
      rot: n.rot,
      scale: sc
    });
  }
}

console.log("MCPDEMO setup models=assets/BoxTextured.glb+assets/BoxAnimated.glb nodes=" +
  texModel.nodes.length + "+" + animModel.nodes.length + " duration=" + duration +
  " frames=" + N + " fps=" + FPS + " size=" + W + "x" + H);

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  const L = hw.kit.light(LIGHT);

  // gentle orbiting sway, seamless over N frames
  const az = Math.sin((TAU * t) / N) * 0.26;
  const cam = hw.kit.camera({
    fov: 46,
    pos: [Math.sin(az) * 4.7, 0.72, Math.cos(az) * 4.7],
    lookAt: [0, 0.05, 0]
  });

  hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, FLOOR_Y, 0], scale: 1 });

  const time = (t / N) * duration;
  const posed = animModel.pose(time, 0);
  drawTextured(cam);
  drawAnimated(posed, cam);

  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  if (t === 0 || t === Math.floor(N / 4) || t === Math.floor(N / 2) || t === Math.floor((3 * N) / 4)) {
    console.log("MCPDEMO t=" + t + " time=" + time.toFixed(4) + " az=" + az.toFixed(4) +
      " light=" + L.dir.join(",") + " center=" + info.center.join(",") +
      " corner=" + info.corner.join(","));
  }
}
console.log("mcp demo scene done frames=" + N + " fps=" + FPS + " duration=" + duration);
