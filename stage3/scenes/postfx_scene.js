// Stage 3 scene: primitives + postFX, kit only. Geometry comes from hw.kit.primitives (triangle
// arrays built in JS and uploaded through the mesh path); the grading comes from hw.kit.postFX,
// which is ordinary JS state that a tween pushes into every frame. No raw geometry op here.
const W = params.width;
const H = params.height;
const CLEAR = [0.12, 0.16, 0.22, 1.0];
const TAU = Math.PI * 2;
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

// primitives: fixed segment counts -> same arrays on every run
const ball = hw.kit.mesh({ geom: hw.kit.primitives.sphere(1.15, 16) });
const prop = hw.kit.mesh({ geom: hw.kit.primitives.box(0.9, 0.9, 0.9) });
const floor = hw.kit.mesh({ geom: hw.kit.primitives.plane(9, 9) });
hw.kit.material({ mesh: ball, color: [0.95, 0.55, 0.20], emissive: 0 });
hw.kit.material({ mesh: prop, color: [0.25, 0.75, 0.88], emissive: 0 });
hw.kit.material({ mesh: floor, color: [0.30, 0.34, 0.40], emissive: 0 });

// tween targets: plain JS state, advanced once per frame by hw.kit.tick(t)
const grade = { vignette: 0, brightness: 1, contrast: 1, saturation: 1 };
const camAnim = { az: -0.30 };
const propAnim = { spin: 0 };
hw.kit.tween(grade, {
  from: { vignette: 0, brightness: 1, contrast: 1, saturation: 1 },
  to: { vignette: 0.9, brightness: 1.5, contrast: 1.35, saturation: 0 },
  dur: 80,
  ease: "inOutSine"
});
hw.kit.tween(camAnim, { from: { az: -0.30 }, to: { az: 0.30 }, dur: N - 1, ease: "quadInOut" });
hw.kit.tween(propAnim, { from: { spin: 0 }, to: { spin: TAU * 1.5 }, dur: N - 1, ease: "linear" });

let checked = 0;
for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  const az = camAnim.az;
  const cam = hw.kit.camera({
    fov: 50,
    pos: [Math.sin(az) * 3.9, 1.0, Math.cos(az) * 3.9],
    lookAt: [0, 0.05, 0]
  });
  // per-frame grading value, straight from the tweened JS object
  hw.kit.postFX(cv, grade);
  hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, -1.15, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: ball, camera: cam, pos: [0, 0, 0], rot: [0, 0, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: prop, camera: cam, pos: [1.7, -0.55, 0.4], rot: [0.2, propAnim.spin, 0.15], scale: 0.85 });
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  if (t === 0 || t === N - 1) {
    console.log("GRADE t=" + t + " grade=" + grade.vignette.toFixed(3) + "," + grade.brightness.toFixed(3) +
      "," + grade.contrast.toFixed(3) + "," + grade.saturation.toFixed(3) +
      " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
    checked = checked + 1;
  }
}
console.log("postfx scene done frames", N, "graded probes", checked);
