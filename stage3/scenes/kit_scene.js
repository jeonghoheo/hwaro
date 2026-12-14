// Stage 3 scene: kit only. Everything visible is built from hw.kit.* — no raw geometry op
// (triangle or reset) appears anywhere in this file. Canvas + frame capture are the frame API.
const W = params.width;
const H = params.height;
const CLEAR = [0.10, 0.20, 0.30, 1.0];
const TAU = Math.PI * 2;
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

// tween targets: plain JS state, advanced once per frame by hw.kit.tick(t)
const cubeAnim = { spin: 0, hue: 0 };
const camAnim = { az: 0 };
hw.kit.tween(cubeAnim, { from: { spin: 0, hue: 0 }, to: { spin: TAU, hue: 2 }, dur: N - 1, ease: "quadInOut", loop: false });
hw.kit.tween(camAnim, { from: { az: -0.42 }, to: { az: 0.42 }, dur: 45, ease: "inOutSine", loop: "pingpong" });

// prefabs: unit cube, floor plane; materials carry the base colour
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.92, 0.45, 0.18], emissive: 0 });
const floor = hw.kit.mesh({ shape: "plane", size: 9 });
hw.kit.material({ mesh: floor, color: [0.30, 0.34, 0.40] });

// tiny cosine palette: hue 0..2 walks red -> green -> blue
function palette(h) {
  const c = function (n) {
    return 0.5 + 0.5 * Math.cos(TAU * ((h + n) / 3));
  };
  return [c(0), c(1), c(2)];
}

let checked = 0;
for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  const az = camAnim.az;
  const cam = hw.kit.camera({ fov: 50, pos: [Math.sin(az) * 4.2, 2.1, Math.cos(az) * 4.2], lookAt: [0, -0.45, 0] });
  hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, -0.95, 0], scale: 1 });
  hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, -0.05, 0], rot: [0.3, cubeAnim.spin, 0.1], scale: 1.3, color: palette(cubeAnim.hue) });

  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") + " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  if (t === 0 || t === 60) {
    console.log("PIXEL t=" + t + " center=" + info.center.join(",") + " expected=" + info.expected.join(","));
    checked = checked + 1;
  }
}
console.log("kit scene done frames", N, "pixel frames", checked);