// Stage 10 negative-argument scene: the session seed selects one invalid call.
// Each case must fail the job with the host's explicit error message; the daemon must stay alive.
const model = hw.kit.gltf("assets/gltf_anim.glb");

if (seed === 1) {
  model.poseBlend([
    { animation: "Move", time: 0.0, weight: 1 },
    { animation: "Move", time: 1.0, weight: 1 },
    { animation: "Spin", time: 0.0, weight: 1 },
    { animation: "Spin", time: 1.0, weight: 1 },
    { animation: "Pulse", time: 0.0, weight: 1 },
    { animation: "Pulse", time: 1.0, weight: 1 },
    { animation: "Move", time: 0.5, weight: 1 },
    { animation: "Spin", time: 0.5, weight: 1 },
    { animation: "Pulse", time: 0.5, weight: 1 }
  ]);
} else if (seed === 2) {
  model.poseBlend([{ animation: "Move", time: 0.5, weight: -1.0 }]);
} else if (seed === 3) {
  model.poseBlend([
    { animation: "Move", time: 0.5, weight: 0.0 },
    { animation: "Spin", time: 0.5, weight: 0.0 }
  ]);
} else if (seed === 4) {
  model.pose(0.5, "Move", { loop: "repeat", start: 0.8, end: 0.2 });
} else if (seed === 5) {
  model.pose(0.5, "Move", { loop: "bounce" });
} else if (seed === 6) {
  hw.kit.camera({ fov: 50, pos: [0, 1, 0], lookAt: [0, 0, 0], up: [0, 1, 0] });
} else if (seed === 7) {
  hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0], up: [0, 0, 0] });
} else if (seed === 8) {
  hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0], up: [NaN, 0, 0] });
} else {
  throw new Error("stage10 negative scene: unknown seed " + seed);
}
throw new Error("stage10 negative scene: expected an error for seed " + seed);
