// src/textures.js — TypeGPU 0.12 compute로 굽는 절차 텍스처 (점토 지문 노멀, 펠트, 글리터, 나무)
// 0.12.12 + unplugin-typegpu(esbuild)로 'use gpu' 커널을 WGSL로 변환한다.
import { tgpu, d, std } from 'typegpu';

const TAU = 6.283185307179586;

const hash21 = (px, py) => { 'use gpu';
  return std.fract(std.sin(px * 127.1 + py * 311.7) * 43758.5453123);
};
const wrapF = (v, p) => { 'use gpu';
  return v - std.floor(v / p) * p;
};
const vnoise = (x, y, p) => { 'use gpu';
  const xi = std.floor(x);
  const yi = std.floor(y);
  const xf = x - xi;
  const yf = y - yi;
  const ux = xf * xf * (3.0 - 2.0 * xf);
  const uy = yf * yf * (3.0 - 2.0 * yf);
  const x0 = wrapF(xi, p);
  const x1 = wrapF(xi + 1.0, p);
  const y0 = wrapF(yi, p);
  const y1 = wrapF(yi + 1.0, p);
  const a = hash21(x0, y0);
  const b = hash21(x1, y0);
  const c = hash21(x0, y1);
  const e = hash21(x1, y1);
  return std.mix(std.mix(a, b, ux), std.mix(c, e, ux), uy);
};
const fbm3 = (x, y, p) => { 'use gpu';
  let sum = d.f32(0.0);
  let amp = d.f32(0.5);
  let f = d.f32(1.0);
  let pp = d.f32(p);
  for (let i = 0; i < 3; i++) {
    sum = sum + amp * vnoise(x * f, y * f, pp);
    f = f * 2.0;
    pp = pp * 2.0;
    amp = amp * 0.5;
  }
  return sum;
};
const fbm4 = (x, y, p) => { 'use gpu';
  let sum = d.f32(0.0);
  let amp = d.f32(0.5);
  let f = d.f32(1.0);
  let pp = d.f32(p);
  for (let i = 0; i < 4; i++) {
    sum = sum + amp * vnoise(x * f, y * f, pp);
    f = f * 2.0;
    pp = pp * 2.0;
    amp = amp * 0.5;
  }
  return sum;
};

// ---- 점토: 주물럭 뭉침 + 지문 능선 패치 + 손가락 자국 ----
const clayH = (u, v) => { 'use gpu';
  const broad = fbm4(u * 4.0, v * 4.0, 4.0);
  const mid = fbm3(u * 14.0, v * 14.0, 14.0);
  const fine = fbm3(u * 72.0, v * 72.0, 72.0);
  const patch = std.smoothstep(0.44, 0.70, vnoise(u * 3.0 + 0.37, v * 3.0 + 0.11, 3.0));
  const wav = vnoise(u * 5.0 + 0.7, v * 5.0 + 0.2, 5.0);
  const ridge = std.sin((u * 26.0 + v * 9.0 + wav * 2.6) * TAU);
  const dent = std.smoothstep(0.60, 0.92, vnoise(u * 2.0 + 0.23, v * 2.0 + 0.61, 2.0));
  return broad * 0.50 + mid * 0.22 + fine * 0.055 + ridge * 0.050 * patch - dent * 0.22;
};

// ---- 펠트: 섬유 다발 + 보송한 미세 요철 ----
const feltH = (u, v) => { 'use gpu';
  const a = fbm3(u * 48.0, v * 48.0, 48.0);
  const b = fbm3(u * 150.0 + 0.3, v * 150.0 + 0.7, 150.0);
  const w = vnoise(u * 9.0, v * 9.0, 9.0);
  const strands = std.abs(std.sin((u * 130.0 + v * 24.0 + w * 4.5) * TAU));
  return a * 0.45 + b * 0.42 + strands * 0.13;
};

// ---- 나무결 ----
const woodP = (u, v) => { 'use gpu';
  const w1 = vnoise(u * 3.0, v * 3.0, 3.0);
  const w2 = vnoise(u * 6.0 + 0.4, v * 6.0 + 0.2, 6.0);
  const warp = w1 * 0.65 + w2 * 0.4;
  const streak = vnoise(u * 12.0, v * 120.0, 120.0);
  const phase = v * 8.0 + warp * 1.7 + streak * 0.7 + u * 0.35;
  const g = 0.5 + 0.5 * std.sin(phase * TAU);
  const ring = std.smoothstep(0.15, 0.86, g);
  const pores = fbm3(u * 40.0, v * 160.0, 160.0);
  return d.vec3f(ring, pores, warp);
};

function normalizeRGB(nx, ny, strength) {
  const inv = 1.0 / Math.sqrt(nx * nx * strength * strength + ny * ny * strength * strength + 1.0);
  return [nx * strength * inv * 0.5 + 0.5, ny * strength * inv * 0.5 + 0.5, inv * 0.5 + 0.5];
}

function toUint8(vals, n, encode) {
  const out = new Uint8Array(n * n * 4);
  for (let i = 0; i < n * n; i++) {
    const v = vals[i];
    const px = v.x, py = v.y, pz = v.z, pw = v.w ?? 1;
    const c = encode ? encode(px, py, pz, pw, i) : [px, py, pz, pw];
    out[i * 4] = Math.max(0, Math.min(255, Math.round(c[0] * 255)));
    out[i * 4 + 1] = Math.max(0, Math.min(255, Math.round(c[1] * 255)));
    out[i * 4 + 2] = Math.max(0, Math.min(255, Math.round(c[2] * 255)));
    out[i * 4 + 3] = Math.max(0, Math.min(255, Math.round(c[3] * 255)));
  }
  return out;
}

export async function bakeTextures(log = () => {}) {
  const t0 = performance.now();
  const root = await tgpu.init();
  const N = 512;

  // buffers
  const clayN = root.createMutable(d.arrayOf(d.vec4f, N * N));
  const feltN = root.createMutable(d.arrayOf(d.vec4f, N * N));
  const feltC = root.createMutable(d.arrayOf(d.vec4f, N * N));
  const glitN = root.createMutable(d.arrayOf(d.vec4f, N * N));
  const glitC = root.createMutable(d.arrayOf(d.vec4f, N * N));
  const woodN = root.createMutable(d.arrayOf(d.vec4f, N * N));
  const woodC = root.createMutable(d.arrayOf(d.vec4f, N * N));

  const clayK = root.createComputePipeline({ compute: tgpu.computeFn({ workgroupSize: [64], in: { gid: d.builtin.globalInvocationId } })(({ gid }) => {
    'use gpu';
    const idx = gid.x;
    if (idx >= N * N) { return; }
    const px = idx % N;
    const py = idx / N;
    const u = (d.f32(px) + 0.5) / N;
    const v = (d.f32(py) + 0.5) / N;
    const e = 1.0 / N;
    const hc = clayH(u, v);
    const hx = clayH(u + e, v);
    const hy = clayH(u, v + e);
    const dx = (hx - hc) / e;
    const dy = (hy - hc) / e;
    const s = 0.050;
    const nx = -dx * s;
    const ny = -dy * s;
    const inv = 1.0 / std.sqrt(nx * nx + ny * ny + 1.0);
    clayN.$[idx] = d.vec4f(nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, inv * 0.5 + 0.5, std.saturate(hc * 0.5 + 0.5));
  }) });

  const feltK = root.createComputePipeline({ compute: tgpu.computeFn({ workgroupSize: [64], in: { gid: d.builtin.globalInvocationId } })(({ gid }) => {
    'use gpu';
    const idx = gid.x;
    if (idx >= N * N) { return; }
    const px = idx % N;
    const py = idx / N;
    const u = (d.f32(px) + 0.5) / N;
    const v = (d.f32(py) + 0.5) / N;
    const e = 1.0 / N;
    const hc = feltH(u, v);
    const hx = feltH(u + e, v);
    const hy = feltH(u, v + e);
    const dx = (hx - hc) / e;
    const dy = (hy - hc) / e;
    const s = 0.020;
    const nx = -dx * s;
    const ny = -dy * s;
    const inv = 1.0 / std.sqrt(nx * nx + ny * ny + 1.0);
    feltN.$[idx] = d.vec4f(nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, inv * 0.5 + 0.5, 1.0);
    const mott = fbm3(u * 36.0, v * 36.0, 36.0);
    const speck = vnoise(u * 200.0 + 0.5, v * 200.0 + 0.5, 200.0);
    const c = std.saturate(0.72 + mott * 0.32 + (hc - 0.45) * 0.35 + (speck - 0.5) * 0.22);
    feltC.$[idx] = d.vec4f(c, c, c, 1.0);
  }) });

  const glitK = root.createComputePipeline({ compute: tgpu.computeFn({ workgroupSize: [64], in: { gid: d.builtin.globalInvocationId } })(({ gid }) => {
    'use gpu';
    const idx = gid.x;
    if (idx >= N * N) { return; }
    const px = idx % N;
    const py = idx / N;
    const u = (d.f32(px) + 0.5) / N;
    const v = (d.f32(py) + 0.5) / N;
    const cells = 72.0;
    const cx = std.floor(u * cells);
    const cy = std.floor(v * cells);
    const r1 = hash21(cx + 3.1, cy + 7.7);
    const r2 = hash21(cx + 13.7, cy + 1.3);
    const r3 = hash21(cx + 5.5, cy + 9.1);
    const r4 = hash21(cx + 8.3, cy + 2.9);
    const nx = (r1 - 0.5) * 1.7;
    const ny = (r2 - 0.5) * 1.7;
    const inv = 1.0 / std.sqrt(nx * nx + ny * ny + 1.0);
    glitN.$[idx] = d.vec4f(nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, inv * 0.5 + 0.5, 1.0);
    // 금/은/로즈 글리터
    let cr = d.f32(1.0);
    let cg = d.f32(0.82);
    let cb = d.f32(0.42);
    if (r3 < 0.34) { cr = 0.86; cg = 0.93; cb = 1.0; }
    if (r3 > 0.78) { cr = 1.0; cg = 0.62; cb = 0.66; }
    const br = 0.55 + 0.6 * r4;
    glitC.$[idx] = d.vec4f(std.saturate(cr * br), std.saturate(cg * br), std.saturate(cb * br), 1.0);
  }) });

  const woodNK = root.createComputePipeline({ compute: tgpu.computeFn({ workgroupSize: [64], in: { gid: d.builtin.globalInvocationId } })(({ gid }) => {
    'use gpu';
    const idx = gid.x;
    if (idx >= N * N) { return; }
    const px = idx % N;
    const py = idx / N;
    const u = (d.f32(px) + 0.5) / N;
    const v = (d.f32(py) + 0.5) / N;
    const e = 1.0 / N;
    const hc = woodP(u, v).x + woodP(u, v).y * 0.4;
    const hx = woodP(u + e, v).x + woodP(u + e, v).y * 0.4;
    const hy = woodP(u, v + e).x + woodP(u, v + e).y * 0.4;
    const dx = (hx - hc) / e;
    const dy = (hy - hc) / e;
    const s = 0.008;
    const nx = -dx * s;
    const ny = -dy * s;
    const inv = 1.0 / std.sqrt(nx * nx + ny * ny + 1.0);
    woodN.$[idx] = d.vec4f(nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, inv * 0.5 + 0.5, 1.0);
    const w = woodP(u, v);
    const t = std.saturate(w.x * 0.55 + w.y * 0.38 + w.z * 0.14 + 0.02);
    const lo = d.vec3f(0.205, 0.118, 0.072);
    const mi = d.vec3f(0.385, 0.228, 0.132);
    const hi = d.vec3f(0.56, 0.35, 0.205);
    const c0 = std.mix(lo, mi, std.smoothstep(0.05, 0.58, t));
    const c1 = std.mix(c0, hi, std.smoothstep(0.58, 0.98, t));
    const shade = 0.90 + 0.14 * w.y;
    woodC.$[idx] = d.vec4f(std.saturate(c1.x * shade), std.saturate(c1.y * shade), std.saturate(c1.z * shade), 1.0);
  }) });

  const enc = root.createCommandEncoder();
  const dN = Math.ceil((N * N) / 64);
  clayK.with(enc).dispatchWorkgroups(dN);
  feltK.with(enc).dispatchWorkgroups(dN);
  glitK.with(enc).dispatchWorkgroups(dN);
  woodNK.with(enc).dispatchWorkgroups(dN);
  enc.submit();

  const [cVals, fN, fC, gN, gC, wN, wC] = await Promise.all([
    clayN.read(), feltN.read(), feltC.read(), glitN.read(), glitC.read(), woodN.read(), woodC.read(),
  ]);
  const packs = {
    clayNormal: { size: N, data: toUint8(cVals, N) },
    feltNormal: { size: N, data: toUint8(fN, N) },
    feltAlbedo: { size: N, data: toUint8(fC, N) },
    glitterNormal: { size: N, data: toUint8(gN, N) },
    glitterColor: { size: N, data: toUint8(gC, N) },
    woodNormal: { size: N, data: toUint8(wN, N) },
    woodColor: { size: N, data: toUint8(wC, N) },
  };
  const info = { backend: 'typegpu-compute', size: N, kernelMs: Math.round(performance.now() - t0) };
  log('[typegpu] baked 7 textures ' + JSON.stringify(info));
  root.destroy?.();
  return { packs, info };
}
