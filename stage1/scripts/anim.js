// Stage 1 scene: 120 frames of a lissajous-driven triangle.
// Every parameter the PNG must reflect comes from JS values computed here (deterministic:
// fixed integer seed + closed-form functions of t, no Date/Math.random).
const W = 640;
const H = 480;
const CX = W / 2;
const CY = H / 2;
const CLEAR = [0.10, 0.20, 0.30, 1.0];
const SEED = 20260101;
const TAU = Math.PI * 2;

// fixed-seed xorshift32 -> the only source of "randomness", fully deterministic
let s = SEED >>> 0;
function nextUnit() {
  s ^= s << 13;
  s = s >>> 0;
  s ^= s >>> 17;
  s ^= s << 5;
  s = s >>> 0;
  return s / 4294967296;
}

const R0 = 88 + nextUnit() * 44; // base radius, seeded
const RA = 12 + nextUnit() * 10; // lissajous amplitude
const N = hw.frames(); // frame count from the CLI
const cv = hw.canvas(W, H, CLEAR);

// cheap deterministic hsl-ish ramp: no trig table, no ambient state
function channel(h) {
  const x = h - Math.floor(h);
  return 0.5 + 0.5 * Math.cos(TAU * x);
}

for (let t = 0; t < N; t++) {
  const u = t / N;

  // lissajous: radius and phase are closed-form functions of t
  const r = R0 + RA * Math.sin(TAU * 3 * u + 0.9);
  const rot = TAU * 2 * u + 0.55 * Math.sin(TAU * 5 * u);
  const squash = 1 + 0.18 * Math.cos(TAU * 2 * u);

  // equilateral triangle around (CX, CY): the centroid is always the canvas center,
  // so the center pixel is always covered by this triangle.
  const verts = [];
  for (let i = 0; i < 3; i++) {
    const a = rot + (i * TAU) / 3;
    verts.push(CX + r * Math.cos(a), CY + r * squash * Math.sin(a));
  }

  // colour rotates with t (fragment colour read straight from this JS value)
  const hue = 0.05 + u * 2.2;
  const color = [channel(hue), channel(hue + 0.33), channel(hue + 0.67), 1.0];

  hw.reset(cv); // frame boundary: drop the previous frame's triangles
  hw.tri(cv, verts, color);
  const info = hw.renderFramePng(cv, "out/frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " did not render");
  }
}

console.log("scene done frames", N);
