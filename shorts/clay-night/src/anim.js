// src/anim.js — clay night v3.3 (12s): 6샷 타임라인
// 0.0–2.5s 메이커 미디엄 클로즈→엔터·화면 푸시인 → 2.5–4.55s 토큰 행진 → 4.55–5.0s 메이커 와우 리액션 컷
// → 5.0–7.6s 포털·마스코트 등장/댄스 → 7.6–10.5s 박수 클로즈→환호 풀백 → 10.5–12.0s 엔드카드
import * as THREE from 'three/webgpu';
import { updateMaker } from './maker.js';

export const FPS = 24, STEP_FPS = 12, DURATION = 12.0, FRAMES = 288;
export const STEP = 1 / 12;
const TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const seg = (t, a, b) => clamp((t - a) / (b - a));
const S = (n) => n * STEP;

export const T = {
  cut1: 2.5, react: 4.55, cut2: 5.0, cut3: 7.6, cut4: 10.5,
  enter: S(16),
  portalIn: S(54), portalFull: S(64),
  burst: S(67),
  emerge: [S(68), S(70), S(72)],
  emergeDur: 0.5,
  danceStart: S(80), heroStart: S(98), cheerStart: S(112),
  clapStart: S(99), clapAnchor: 8.5,
};
const PORTAL = { x: 0.18, y: 0.92, z: 0.30 };
const LAND = [[0.10, 0.037, 0.88], [0.72, 0.037, 0.80], [-0.52, 0.037, 0.94]];
const YAW_L = [0.08, -0.10, 0.14];

function h01(seed, step, salt) {
  const v = Math.sin(seed * 127.1 + step * 311.7 + salt * 74.7) * 43758.5453;
  return v - Math.floor(v);
}
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

const BLINK = [{ period: 2.45, off: 0.35 }, { period: 2.15, off: 1.05 }, { period: 1.95, off: 0.62 }];

export function initCast(cast) {
  for (const c of cast) {
    c._hatBase = c.refs.hat ? c.refs.hat.rotation.clone() : null;
    c._tailBase = c.refs.tail ? c.refs.tail.rotation.clone() : null;
  }
}

function landingSy(ts, times) {
  for (const L of times) {
    const d = ts - L;
    if (d >= -1e-4 && d < STEP - 1e-4) return 0.66;
    if (d >= STEP - 1e-4 && d < 2 * STEP - 1e-4) return 1.075;
    if (d >= 2 * STEP - 1e-4 && d < 3 * STEP - 1e-4) return 0.97;
  }
  return null;
}

// ---------- 마스코트 3인방: 포털에서 등장 → 댄스 → 히어로 → 환호 ----------
function updateCastV3(cast, ts) {
  const stepIdx = Math.round(ts * STEP_FPS);
  const D0 = T.danceStart, H0 = T.heroStart, C0 = T.cheerStart;
  for (let i = 0; i < cast.length; i++) {
    const c = cast[i];
    const seed = c.cfg.seed;
    const e0 = T.emerge[i], e1 = e0 + T.emergeDur;
    const L = LAND[i];
    const pos = new THREE.Vector3(L[0], L[1], L[2]);
    let yaw = YAW_L[i], sy = 1, sc = 1, bob = 0, leanX = 0, leanZ = 0;
    let raiseL = 0.30, raiseR = 0.30, fwdL = 0, fwdR = 0, legL = 0, legR = 0;
    let excite = 0, inAir = false, visible = true;
    let hatJitter = 0, tailSway = 0;

    if (ts < e0 - 1e-4) {
      visible = false; pos.set(PORTAL.x, PORTAL.y, PORTAL.z); sc = 0.0001;
    } else if (ts < e1 - 1e-4) {
      // 포털에서 튀어나와 매트로 착지
      const p = (ts - e0) / (e1 - e0);
      const e = smooth(p);
      const sx0 = PORTAL.x + (i - 1) * 0.08, sy0 = PORTAL.y + 0.05, sz0 = PORTAL.z + 0.12;
      pos.set(lerp(sx0, L[0], e), lerp(sy0, L[1], e) + [0.28, 0.32, 0.30][i] * 4 * p * (1 - p), lerp(sz0, L[2], e));
      yaw = lerp(-0.2 + i * 0.2, YAW_L[i], e) + TAU * e * (i === 0 ? 1 : 0.45);
      sc = smooth(clamp(p / 0.30));
      sy = 1 + 0.10 * Math.sin(Math.PI * p);
      raiseL = 2.0 + 0.35 * Math.sin(Math.PI * 2 * p + i);
      raiseR = 2.0 + 0.35 * Math.sin(Math.PI * 2 * p + i + 1.1);
      fwdL = -0.15; fwdR = -0.15;
      legL = 0.55 * Math.sin(Math.PI * p); legR = -0.55 * Math.sin(Math.PI * p);
      leanX = -0.08 * Math.sin(Math.PI * p);
      hatJitter = 0.11 * Math.sin(Math.PI * p);
      excite = 1; inAir = true;
    } else if (ts < D0 - 1e-4) {
      // 착지 후 숨 고르기
      pos.set(L[0], L[1], L[2]); yaw = YAW_L[i];
      bob = 0.010 * Math.sin(ts * 5.0 + i * 1.4);
      const settle = smooth(seg(ts, e1 + STEP, Math.max(e1 + 2 * STEP, D0 - STEP)));
      raiseL = 0.85 * settle + 0.25; raiseR = 0.85 * settle + 0.25;
      fwdL = -0.18 * settle; fwdR = -0.18 * settle;
      excite = 0.45 * settle + 0.2;
    } else if (ts < H0 - 1e-4) {
      // 3Hz 홉 댄스 + 스웨이
      const beat = (ts - D0) * 3.0;
      const hop = Math.abs(Math.sin(Math.PI * beat));
      const sway = Math.sin(Math.PI * beat * 0.5);
      const swayAmp = [0.13, 0.10, 0.15][i], hopAmp = [0.14, 0.11, 0.16][i];
      pos.set(L[0] + swayAmp * sway * (i === 2 ? -1 : 1), L[1] + hopAmp * hop, L[2]);
      yaw = YAW_L[i] + 0.10 * sway;
      sy = 0.87 + 0.21 * hop;
      leanZ = -0.14 * sway; leanX = -0.03 + 0.06 * hop;
      raiseL = 1.15 + 0.45 * hop + 0.22 * sway + (i === 1 ? 0.15 : 0);
      raiseR = 1.15 + 0.45 * hop - 0.22 * sway + (i === 1 ? 0.15 : 0);
      fwdL = -0.12; fwdR = -0.12;
      legL = 0.24 * hop; legR = 0.24 * hop;
      hatJitter = -0.09 * sway; tailSway = 0.25 * sway;
      excite = 0.65 + 0.35 * hop;
      if (i === 2 && ts >= S(84) - 1e-4 && ts < S(90) - 1e-4) {
        // 민트: 7.0–7.5s 360° 스핀
        const sp = smooth(seg(ts, S(84), S(90)));
        yaw += TAU * sp;
        raiseL = 1.75; raiseR = 1.75; fwdL = -0.05; fwdR = -0.05; leanZ = 0;
      }
      if (i === 0) { const bh = Math.max(0, Math.sin(Math.PI * beat * 0.5)); pos.y += 0.05 * hop * hop; }
    } else if (ts < C0 - 1e-4) {
      // 히어로 포즈 + 2Hz 콩콩이
      pos.set(L[0], L[1], L[2]); yaw = YAW_L[i];
      const bh = Math.abs(Math.sin(Math.PI * (ts - H0) * 2.0));
      pos.y += [0.035, 0.03, 0.045][i] * bh;
      sy = 0.97 + 0.06 * bh;
      const tt = ts - H0;
      if (i === 0) {
        raiseR = 2.26 + 0.24 * Math.sin(tt * TAU * 2.1); fwdR = -0.25;
        raiseL = -0.08; fwdL = 0.15; leanZ = 0.045 * Math.sin(tt * TAU * 0.8);
        hatJitter = 0.035 * Math.sin(tt * TAU * 2.1); bob = 0.012 * Math.sin(ts * 4.4);
      } else if (i === 1) {
        raiseR = 2.26 + 0.20 * Math.sin(tt * TAU * 2.5); fwdR = -0.18;
        raiseL = 0.55; leanZ = -0.05; bob = 0.012 * Math.sin(ts * 4.4 + 1.3);
        tailSway = 0.08 * Math.sin(tt * TAU * 1.5);
      } else {
        raiseL = 2.15 + 0.22 * Math.sin(tt * TAU * 2.7);
        raiseR = 2.15 + 0.22 * Math.sin(tt * TAU * 2.7 + 1.4);
        fwdL = -0.12; fwdR = -0.12;
      }
      excite = 0.85;
    } else {
      // 피날레 환호: 3Hz 보니 1.5Hz 콩콩이 + 양팔 웨이브
      pos.set(L[0], L[1], L[2]); yaw = YAW_L[i];
      const bh = Math.abs(Math.sin(Math.PI * (ts - C0) * 1.5 + i * 0.5));
      pos.y += [0.05, 0.045, 0.055][i] * bh;
      sy = 0.96 + 0.07 * bh;
      const w = Math.sin(TAU * 2.2 * (ts - C0) + i * 0.8);
      raiseL = 2.28 + 0.16 * w; raiseR = 2.28 + 0.16 * Math.sin(TAU * 2.2 * (ts - C0) + i * 0.8 + 1.1);
      fwdL = -0.12; fwdR = -0.12;
      legL = 0.18 * bh; legR = -0.18 * bh;
      leanZ = 0.035 * w; hatJitter = 0.05 * w; tailSway = 0.10 * w;
      excite = 1.0;
    }

    // 착지 스쿼시/리바운드
    if (!inAir && ts >= e1 - 1e-4) {
      const ls = landingSy(ts, [e1]);
      if (ls != null) {
        sy = ls;
        if (ls < 0.9) { raiseL = 1.25; raiseR = 1.25; fwdL = -0.1; fwdR = -0.1; }
      }
    }
    // 스핀 중 스쿼시 무시(위상 유지)
    // 블링크
    const bl = ((ts + BLINK[i].off) % BLINK[i].period + BLINK[i].period) % BLINK[i].period;
    const blink = bl < 0.09 ? 0.16 : 1.0;

    c.root.visible = visible;
    const b = c.baseScale;
    const vol = 1 / Math.sqrt(Math.max(sy, 0.2));
    pos.x += (h01(seed, stepIdx, 1) - 0.5) * 0.007;
    pos.z += (h01(seed, stepIdx, 2) - 0.5) * 0.005;
    c.root.position.copy(pos);
    c.root.rotation.set(0, yaw, 0);
    c.root.scale.set(b * sc * vol, b * sc * sy, b * sc * vol);
    c.upper.position.set(0, bob, 0);
    c.upper.rotation.set(leanX + (h01(seed, stepIdx, 4) - 0.5) * 0.014, 0, leanZ + (h01(seed, stepIdx, 3) - 0.5) * 0.02);
    c.armL.rotation.set(fwdL, 0, -(0.30 + raiseL));
    c.armR.rotation.set(fwdR, 0, 0.30 + raiseR);
    c.legL.rotation.x = legL; c.legR.rotation.x = legR;
    c.eyes.forEach((e) => { e.scale.set(1 + 0.04 * excite, 1.08 * blink * (1 + 0.04 * excite), 0.62); });
    c.highlights.forEach((hh) => { hh.visible = blink > 0.5; });
    c.brows[0].position.y = 0.634 + 0.016 * excite + (h01(seed, stepIdx, 6) - 0.5) * 0.004;
    c.brows[1].position.y = 0.634 + 0.016 * excite + (h01(seed, stepIdx, 7) - 0.5) * 0.004;
    c.brows[0].rotation.z = -0.16 + 0.06 * excite;
    c.brows[1].rotation.z = 0.16 - 0.06 * excite;
    c.mouth.scale.set(lerp(1.0, 0.9, excite), lerp(0.82, 1.02, excite), 0.72);
    if (c.refs.hat) {
      const hb = c._hatBase;
      c.refs.hat.rotation.set(hb.x + hatJitter + (h01(seed, stepIdx, 8) - 0.5) * 0.03, hb.y, hb.z + (h01(seed, stepIdx, 9) - 0.5) * 0.045);
    }
    if (c.refs.tail) {
      const tb = c._tailBase;
      c.refs.tail.rotation.z = tb.z + tailSway + (h01(seed, stepIdx, 10) - 0.5) * 0.05;
    }
    if (c.refs.glasses) c.refs.glasses.position.y = (h01(seed, stepIdx, 11) - 0.5) * 0.006;
    if (c.refs.bowtie) c.refs.bowtie.rotation.z = (h01(seed, stepIdx, 12) - 0.5) * 0.04;
    if (c.refs.key) c.refs.key.rotation.z = (h01(seed, stepIdx, 13) - 0.5) * 0.14 + 0.08 * Math.sin(ts * 5.0);
  }
}

// ---------- 화면 밝기/플래시 ----------
export function screenBoost(ts) {
  let b = 1.0 + 0.03 * Math.sin(ts * 29.0);
  if (ts >= T.enter - 0.25 && ts < T.enter) b += 0.55 * smooth((ts - (T.enter - 0.25)) / 0.25);
  if (ts >= T.enter) b += 1.30 * Math.exp(-(ts - T.enter) * 4.8);
  if (ts >= 2.45 && ts < 5.05) b += 0.16 + 0.07 * Math.sin(ts * 21.0);
  if (ts >= 4.45 && ts < T.burst) b += 0.24 * smooth((ts - 4.45) / 0.4);
  if (ts >= T.burst) b += 0.45 * Math.exp(-(ts - T.burst) * 5.5);
  return b;
}

// ---------- 카메라 ----------
const K = (t0, p0, l0, fov0, f0, focal0, bokeh0) => ({ t0, p0, l0, fov0, f0, focal0, bokeh0 });
const SHOTS = [
  { // 샷 1: 메이커 미디엄 클로즈(얼굴·상반신 크게) → 오른쪽으로 트럭하며 노트북 화면으로 푸시인
    a: K(0.0, V3(-0.18, 1.54, 4.10), V3(-0.95, 1.22, -1.08), 31.0, V3(-1.72, 1.45, -1.15), 1.25, 2.4),
    b: K(2.5, V3(0.36, 1.15, 2.05), V3(0.02, 0.86, -1.10), 29.2, V3(0.03, 0.82, -0.75), 0.90, 2.4),
    ease: (u) => smooth(u),
  },
  { // 샷 2: 토큰 폭포 → 매트 위 행진 매크로 트래킹 (4.55s 리액션 컷 전까지)
    keys: [
      K(2.5, V3(0.58, 0.90, 2.90), V3(-0.06, 0.60, -0.80), 33.0, V3(-0.08, 0.42, -0.42), 1.15, 3.0),
      K(3.55, V3(0.16, 0.90, 2.86), V3(0.08, 0.30, 0.06), 33.5, V3(0.12, 0.24, 0.60), 1.10, 3.0),
      K(4.45, V3(0.55, 0.86, 2.86), V3(0.30, 0.40, 0.26), 33.0, V3(0.22, 0.32, 0.55), 1.15, 2.9),
      K(4.55, V3(0.66, 0.87, 2.83), V3(0.33, 0.43, 0.25), 33.0, V3(0.23, 0.35, 0.52), 1.20, 2.8),
    ],
  },
  { // 샷 2b: 메이커 와우 리액션 클로즈업 (4.55–5.0s, 포탈이 열리는 빛을 바라봄)
    a: K(4.55, V3(-0.76, 1.53, 1.62), V3(-1.67, 1.36, -1.18), 29.0, V3(-1.70, 1.42, -1.16), 0.78, 2.7),
    b: K(5.0, V3(-0.70, 1.52, 1.50), V3(-1.67, 1.36, -1.18), 29.0, V3(-1.70, 1.42, -1.16), 0.78, 2.7),
    ease: (u) => smooth(u),
  },
  { // 샷 3: 포탈 열림 + 마스코트 3인방 등장 — 메이커 왼쪽 배경에 함께
    a: K(5.0, V3(0.62, 1.20, 4.74), V3(0.12, 0.82, 0.20), 32.0, V3(0.18, 0.82, 0.35), 1.25, 2.5),
    b: K(7.6, V3(0.26, 0.99, 3.86), V3(0.14, 0.79, 0.34), 32.0, V3(0.20, 0.78, 0.55), 1.35, 2.6),
    ease: (u) => smooth(u),
  },
  { // 샷 4: 메이커 리액션·박수 클로즈(홀드) → 환호와 함께 데스크 히어로로 풀백
    a: K(7.6, V3(-0.68, 1.60, 3.38), V3(-1.50, 1.36, -1.22), 31.5, V3(-1.74, 1.44, -1.24), 1.05, 2.5),
    b: K(10.5, V3(0.76, 1.94, 6.42), V3(-0.34, 1.11, -0.80), 30.5, V3(-0.42, 1.02, -0.58), 1.45, 2.2),
    ease: (u) => smooth(clamp((u - 0.38) / 0.52)),
  },
];

function poseAt(k, camera, dof) {
  camera.position.copy(k.p0);
  camera.lookAt(k.l0);
  camera.fov = k.fov0; camera.updateProjectionMatrix();
  const dist = camera.position.distanceTo(k.f0);
  dof.focus.value = dist; dof.focal.value = k.focal0; dof.bokeh.value = k.bokeh0;
  return k;
}

const mixK = (a, b, w) => ({
  p0: new THREE.Vector3().lerpVectors(a.p0, b.p0, w),
  l0: new THREE.Vector3().lerpVectors(a.l0, b.l0, w),
  f0: new THREE.Vector3().lerpVectors(a.f0, b.f0, w),
  fov0: lerp(a.fov0, b.fov0, w), focal0: lerp(a.focal0, b.focal0, w), bokeh0: lerp(a.bokeh0, b.bokeh0, w),
});

export function cameraAt(t, camera, dof) {
  let k;
  if (t < T.cut1) {
    const s = SHOTS[0], u = clamp(t / T.cut1), e = s.ease(u);
    k = mixK(s.a, s.b, e);
  } else if (t < T.react) {
    const keys = SHOTS[1].keys;
    let i = 0; while (i < keys.length - 2 && t >= keys[i + 1].t0) i++;
    const A = keys[i], B = keys[i + 1];
    const w = smooth(seg(t, A.t0, B.t0));
    k = mixK(A, B, w);
  } else if (t < T.cut2) {
    const s = SHOTS[2], u = clamp((t - T.react) / (T.cut2 - T.react)), e = s.ease(u);
    k = mixK(s.a, s.b, e);
  } else if (t < T.cut3) {
    const s = SHOTS[3], u = clamp((t - T.cut2) / (T.cut3 - T.cut2)), e = s.ease(u);
    k = mixK(s.a, s.b, e);
  } else {
    const s = SHOTS[4], u = clamp((t - T.cut3) / (T.cut4 - T.cut3)), e = s.ease(u);
    k = mixK(s.a, s.b, e);
  }
  // 핸드헬드 느낌의 아주 작은 드리프트 (24fps 연속)
  const dx = 0.012 * Math.sin(t * 0.9 + 0.5) + 0.006 * Math.sin(t * 2.3 + 1.1);
  const dy = 0.010 * Math.sin(t * 1.1 + 0.2) + 0.005 * Math.sin(t * 2.9);
  camera.position.set(k.p0.x + dx, k.p0.y + dy, k.p0.z);
  camera.lookAt(k.l0.x + dx * 0.3, k.l0.y + dy * 0.3, k.l0.z);
  camera.fov = k.fov0; camera.updateProjectionMatrix();
  const dist = camera.position.distanceTo(k.f0);
  dof.focus.value = dist; dof.focal.value = k.focal0; dof.bokeh.value = k.bokeh0;
  return k;
}

// ---------- 토큰 카운터 (12fps 스텝) ----------
const COUNTER = [
  [0.0, 3], [1.33, 3], [2.50, 32], [2.82, 149], [3.10, 510], [3.42, 2719], [3.75, 15208],
  [4.05, 62183], [4.32, 261120], [4.58, 2088968], [4.82, 8989310], [5.02, 21764318],
  [5.35, 56418317], [5.72, 303596138], [6.10, 1748384075], [6.55, 4742886421], [7.05, 14369962214],
  [7.65, 38962914256], [8.25, 56802198558], [8.85, 184389639905], [9.05, 21764318342690],
  [9.35, 56000000000000], [12.0, 56000000000000],
];
function tokenCounter(t) {
  if (t <= COUNTER[0][0]) return COUNTER[0][1];
  for (let i = 0; i < COUNTER.length - 1; i++) {
    const A = COUNTER[i], B = COUNTER[i + 1];
    if (t <= B[0]) {
      const w = (t - A[0]) / (B[0] - A[0]);
      return Math.max(A[1], Math.round(A[1] * Math.pow(B[1] / A[1], w)));
    }
  }
  return COUNTER[COUNTER.length - 1][1];
}
const fmt = (n) => n.toLocaleString('en-US');

// ---------- DOM 오버레이 상태 ----------
export function overlayAt(t, ts) {
  let fade = 0;
  if (t < 0.40) fade = 1 - smooth(t / 0.40);
  if (t > 11.78) fade = smooth((t - 11.78) / 0.22);
  // 컷/포털 플래시
  const gauss = (x, c, w) => Math.exp(-((x - c) * (x - c)) / (2 * w * w));
  let flash = 0.28 * gauss(t, T.cut1, 0.030) + 0.24 * gauss(t, T.burst, 0.034) + 0.16 * gauss(t, 5.18, 0.05);
  const hudA = (1 - smooth(seg(t, 10.34, 10.46))) * smooth(seg(t, 0.25, 0.6));
  const endcard = smooth(seg(t, 10.43, 10.56));
  const capMarch = smooth(seg(t, 2.72, 2.96)) * (1 - smooth(seg(t, 4.02, 4.28)));
  const capPortal = smooth(seg(t, 4.40, 4.64)) * (1 - smooth(seg(t, 5.48, 5.70)));
  const capTokens = smooth(seg(t, 9.30, 9.68)) * (1 - smooth(seg(t, 10.14, 10.38)));
  const n = tokenCounter(ts);
  return {
    fade, flash, endcard,
    hudA,
    tokens: fmt(n),
    recTime: '23:48:' + String(Math.min(59, Math.floor(ts))).padStart(2, '0'),
    recDot: (Math.floor(ts * 2) % 2 === 0) ? 1 : 0.25,
    capMarch, capPortal, capTokens,
  };
}

// ---------- 통합 갱신 ----------
export function updateAll(ctx, frame) {
  const t = frame / FPS;
  const stepIdx = Math.min(Math.floor(t * STEP_FPS + 1e-6), Math.round(DURATION * STEP_FPS) - 1);
  const ts = stepIdx / STEP_FPS;
  const { cast, set, camera, dof, maker, tokens } = ctx;

  // 캐릭터라·토큰·메이커 (12fps 순수 함수)
  updateCastV3(cast, ts);
  if (maker) updateMaker(maker, ts);
  if (tokens) tokens.update(ts);

  // 화면·조명 파라미터
  const boost = screenBoost(ts);
  let fill, key, makerKey, screenInt, screenGlow, hemi, moon, windowFill, rim;
  if (t < T.cut1) { fill = 0.90; key = 54; makerKey = 32; screenInt = 2.8; screenGlow = 0.14; hemi = 0.34; moon = 4.6; windowFill = 10.0; rim = 1.25; }
  else if (t < T.react) { fill = 0.78; key = 56; makerKey = 12; screenInt = 3.0; screenGlow = 0.16; hemi = 0.30; moon = 5.2; windowFill = 9.5; rim = 1.05; }
  else if (t < T.cut2) { fill = 0.86; key = 52; makerKey = 34; screenInt = 3.0; screenGlow = 0.16; hemi = 0.30; moon = 4.8; windowFill = 9.5; rim = 1.25; }
  else if (t < T.cut3) { fill = 0.84; key = 48; makerKey = 12; screenInt = 2.4; screenGlow = 0.12; hemi = 0.28; moon = 4.6; windowFill = 9.0; rim = 1.0; }
  else { fill = 0.86; key = 52; makerKey = 34; screenInt = 2.4; screenGlow = 0.12; hemi = 0.30; moon = 4.4; windowFill = 9.0; rim = 1.15; }
  // 샷 경계 부드럽게? 컷이므로 스냅 그대로 둔다.

  // 포털 등장·맥동
  const popen = smooth(seg(ts, T.portalIn, T.portalFull));
  const overshoot = 1 + 0.10 * Math.sin(Math.PI * seg(ts, T.portalIn, T.portalFull + 2 * STEP)) * (popen > 0.02 ? 1 : 0);
  const burstK = ts >= T.burst ? Math.exp(-(ts - T.burst) * 4.2) : 0;
  const pPulse = 1.0 + 0.08 * Math.sin(ts * TAU * 2.2) + 0.38 * burstK;
  const portalFx = popen > 0.002 ? {
    open: popen,
    scale: Math.max(0.001, popen * overshoot),
    spin: 0.3 * ts,
    pulse: pPulse,
    beadSpin: 1.7 * ts + 0.9 * Math.sin(ts * 2.0),
    glow: 0.26 + 0.09 * Math.sin(ts * 5.0) + 0.15 * burstK,
    worldTint: 0.94 + 0.06 * Math.sin(ts * 3.1) + 0.08 * burstK,
    light: 2.4 + 0.40 * Math.sin(ts * 4.2) + 1.4 * burstK,
  } : { open: 0 };

  // 엔터 키 누름
  const enterPress = smooth(seg(ts, S(15), S(16))) * (1 - smooth(seg(ts, S(17), S(19))));

  set.update(ts, t, {
    screenBoost: boost, screenInt, screenGlow, fill, key, makerKey, hemi, moon, windowFill, rim,
    portal: portalFx,
    enterPress,
    burstAt: T.burst,
    burstOrigin: new THREE.Vector3(PORTAL.x, 0.95, 0.42),
  });

  const cam = cameraAt(t, camera, dof);
  const ov = overlayAt(t, ts);
  return { frame, t, ts, stepIdx, screenBoost: boost, cam, overlay: ov };
}
