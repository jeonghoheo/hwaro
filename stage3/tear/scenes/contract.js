// Contract scene: kit only, no raw geometry op, no wall clock. Pixels depend on seed + frame
// index only, so two renders with the same script+seed must produce byte-identical PNGs.
const W = params.width;
const H = params.height;
const N = hw.frames();
const TAU = Math.PI * 2;
const salt = (Number(seed) % 997) / 997;

const cv = hw.canvas(W, H, [0.10, 0.20, 0.30, 1.0]);
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.55 + 0.4 * salt, 0.45, 0.20], emissive: 0 });

for (let t = 0; t < N; t++) {
  const a = salt * TAU + (N > 1 ? (t / (N - 1)) * TAU * 0.5 : 0);
  const cam = hw.kit.camera({ fov: 50, pos: [Math.sin(a) * 4.2, 2.1, Math.cos(a) * 4.2], lookAt: [0, 0, 0] });
  hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, 0, 0], rot: [0.3, a, 0.1], scale: 1.2 });
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) throw new Error("pixel self-check failed at frame " + t);
}
console.log("contract scene done frames", N, "salt", salt);
