// Stage 2 scene: same lissajous triangle as stage1/scripts/anim.js, but the frame budget,
// canvas size and random seed arrive from the daemon session (code + data + seed only).
const W = params.width;
const H = params.height;
const CX = W / 2;
const CY = H / 2;
const CLEAR = [0.10, 0.20, 0.30, 1.0];
const TAU = Math.PI * 2;

// fixed-seed xorshift32 -> the only source of "randomness", fully deterministic
let s = (seed >>> 0) || 1;
function nextUnit() {
  s ^= s << 13;
  s = s >>> 0;
  s ^= s >>> 17;
  s ^= s << 5;
  s = s >>> 0;
  return s / 4294967296;
}

const R0 = 88 + nextUnit() * 44;
const RA = 12 + nextUnit() * 10;
const N = hw.frames();
const cv = hw.canvas(W, H, CLEAR);

function channel(h) {
  const x = h - Math.floor(h);
  return 0.5 + 0.5 * Math.cos(TAU * x);
}

for (let t = 0; t < N; t++) {
  const u = t / N;
  const r = R0 + RA * Math.sin(TAU * 3 * u + 0.9);
  const rot = TAU * 2 * u + 0.55 * Math.sin(TAU * 5 * u);
  const squash = 1 + 0.18 * Math.cos(TAU * 2 * u);

  const verts = [];
  for (let i = 0; i < 3; i++) {
    const a = rot + (i * TAU) / 3;
    verts.push(CX + r * Math.cos(a), CY + r * squash * Math.sin(a));
  }

  const hue = 0.05 + u * 2.2;
  const color = [channel(hue), channel(hue + 0.33), channel(hue + 0.67), 1.0];

  hw.reset(cv);
  hw.tri(cv, verts, color);
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " did not render");
  }
}

console.log("scene done frames", N, "seed", seed);
