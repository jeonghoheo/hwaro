// src/maker.js — "clay night" v3.4 주인공: 구리빛 장발·주근깨·민트 코트·크림 카울의 클레이 레나
// v3.1~3.3에서 남성 메이커를 재조형(곡면 토르소·3관절 팔·동적 연속 소매 튜브·구면 캡 눈·안경·콧수염·후디)했고,
// v3.4에서 남성 요소(안경·콧수염·후디·헤드폰·스파이럴 컬)를 전면 제거하고 레나로 교체:
// 가운데 가르마 구리 장발(캡+커튼 4+긴 웨이브 22+리지 4+하이라이트 16, 재질별 3메시 병합), 구면 캡 회헤이즐 눈·
// 속눈썹 아치·위 눈꺼풀 blink, 아치 눈썹, 작은 코, 로즈 입술(lipsGrp), 주근깨 52·볼터치·진주 스터드,
// 민트 코트·나무 단추 3·패치 포켓·크림 니트 카울·둥근 어깨 캡·연속 소매.
// 타이밍·포즈(POSES 9종, solve_maker_arm.mjs 역산)·표정 가중치·blink 시각·gaze는 v3.3과 동일.
// v8 형상 교체(2026-12-21): 머리 타원 RX 0.315/RY 0.315, 둥근 큰 눈(EYE r 0.084·x 0.118·z 0.235, 캡 각도 축소, 위 눈꺼풀 r 0.094·thetaLength PI*0.48), 큰 코끝, 작은 입.
// v9 재구성(2026-12-21): 세로 타원 머리(RX 0.300/RY 0.335)·턱 구체 x 0.88·z 0.092, 위 눈꺼풀 r 0.090·thetaLength PI*0.40·z 0.85·lidOpen -0.72, 주근깨 fill 35·실배치 33(0.55배·z flatten 0.08·#dca27e·코 제외), 볼터치 제거, 테이퍼 2마디 손가락+마디 경계 구+휴지 굽힘 x +0.15·fs 0.88배·손바닥 rbox seg 8·deform 0.0012/빈도 15, 코 deform 0.004/빈도 9·스케일 [1.35,0.85,0.95]·브리지 0.012+0.013u·콧구멍 점 제거.
import * as THREE from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { deform, rbox, mesh } from './character.js';

const TAU = Math.PI * 2;
const STEP = 1 / 12;
const S = (n) => n * STEP;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const seg = (t, a, b) => clamp((t - a) / (b - a));
function h01(seed, step, salt) {
  const v = Math.sin(seed * 127.1 + step * 311.7 + salt * 74.7) * 43758.5453;
  return v - Math.floor(v);
}

export const MAKER_POS = [-1.76, 0, -1.24];
export const MAKER_YAW = 0.16;

// 머리 타원체 (createMaker·updateMaker 공용): 얼굴 표면 z(x, y)
const HC = new THREE.Vector3(0, 0.37, 0.01);
const RX = 0.300, RY = 0.335, RZ = 0.293;
const faceZ = (x, y) => { const dx = x / RX, dy = (y - HC.y) / RY; return HC.z + RZ * Math.sqrt(Math.max(0, 1 - dx * dx - dy * dy)); };
const BROW_X = 0.114, BROW_Y = 0.533, BROW_YS = [0.523, 0.537, 0.536, 0.520];

// ---- 2관절 팔(어깨 sx/sz, 팔꿈치 ex/ez) + 손목(wx/wy/wz) + 손가락(curl/spread) 포즈 ----
// tools/solve_maker_arm.mjs 해석 FK 역산 (어깨 [0.325, 0.90, 0], L1 0.45, L2 0.42; 왼팔은 미러)
const POSES = {
  type:       { sx: -0.439, sz: 0.180, ex: -0.599, ez: -0.813, wx: 3.265, wy: -0.220, wz: 2.553, curl: 0.42, spread: 0.32 },
  typeTap:    { sx: -0.453, sz: 0.141, ex: -0.497, ez: -0.736, wx: 3.347, wy: -0.220, wz: 2.613, curl: 0.52, spread: 0.32 },
  enterUp:    { sx: -1.012, sz: 0.639, ex: -2.445, ez: 0.167, wx: 5.330, wy: -0.043, wz: 3.611, curl: 0.46, spread: 0.50 },
  enterDown:  { sx: -0.491, sz: -0.003, ex: -0.286, ez: -0.506, wx: 2.991, wy: 0.084, wz: 2.689, curl: 0.30, spread: 0.45 },
  hover:      { sx: -0.387, sz: 0.267, ex: -0.785, ez: -0.900, wx: 3.123, wy: -0.230, wz: 2.493, curl: 0.32, spread: 0.42 },
  cheek:      { sx: -1.753, sz: 0.076, ex: -2.104, ez: -0.270, wx: 1.296, wy: -0.647, wz: 0.429, curl: 0.10, spread: 0.38 },
  clapClosed: { sx: -0.969, sz: 0.326, ex: -2.468, ez: -0.844, wx: 1.381, wy: -0.491, wz: 0.759, curl: 0.08, spread: 0.15 },
  clapOpen:   { sx: -0.824, sz: 0.739, ex: -2.489, ez: -0.566, wx: 1.403, wy: -0.609, wz: 0.826, curl: 0.10, spread: 0.30 },
  cheer:      { sx: -3.088, sz: 0.707, ex: 0.212, ez: -0.969, wx: 3.115, wy: 0.192, wz: 2.568, curl: 0.06, spread: 1.0 },
};
const PKEYS = ['sx', 'sz', 'ex', 'ez', 'wx', 'wy', 'wz', 'curl', 'spread'];
const mixP = (a, b, w) => { const o = {}; for (const k of PKEYS) o[k] = lerp(a[k], b[k], w); return o; };
const addP = (a, b, w) => { const o = {}; for (const k of PKEYS) o[k] = a[k] + (b[k] || 0) * w; return o; };
const subP = (a, b) => { const o = {}; for (const k of PKEYS) o[k] = (a[k] || 0) - (b[k] || 0); return o; };

const KEYS_R = [
  [0, 'type'], [S(13), 'type'], [S(15), 'enterUp'], [S(16), 'enterDown'], [S(21), 'hover'],
  [S(90), 'hover'], [S(91), 'cheek'], [S(99), 'cheek'], [S(101), 'clapClosed'], [S(110), 'clapClosed'],
  [S(113), 'cheer'], [S(130), 'cheer'],
];
const KEYS_L = [
  [0, 'type'], [S(16), 'type'], [S(21), 'hover'], [S(90), 'hover'], [S(91), 'cheek'], [S(99), 'cheek'],
  [S(101), 'clapClosed'], [S(110), 'clapClosed'], [S(113), 'cheer'], [S(130), 'cheer'],
];
function armFromKeys(keys, t) {
  if (t <= keys[0][0]) return { ...POSES[keys[0][1]] };
  if (t >= keys[keys.length - 1][0]) return { ...POSES[keys[keys.length - 1][1]] };
  let i = 0;
  while (i < keys.length - 1 && t >= keys[i + 1][0]) i++;
  const A = keys[i], B = keys[i + 1];
  const w = smooth(seg(t, A[0], B[0]));
  return mixP(POSES[A[1]], POSES[B[1]], w);
}

// ---- 기하 헬퍼 ----
function sweep(points, rFn, tubular = 22, radial = 9) {
  const curve = new THREE.CatmullRomCurve3(points.map((p) => (p.isVector3 ? p : new THREE.Vector3(p[0], p[1], p[2]))));
  const frames = curve.computeFrenetFrames(tubular, false);
  const pos = [], uvs = [], idx = [];
  for (let i = 0; i <= tubular; i++) {
    const u = i / tubular;
    const c = curve.getPointAt(u);
    const N = frames.normals[i], B = frames.binormals[i];
    const r = typeof rFn === 'function' ? rFn(u) : rFn;
    for (let j = 0; j < radial; j++) {
      const a = (j / radial) * TAU, ca = Math.cos(a), sa = Math.sin(a);
      pos.push(c.x + r * (N.x * ca + B.x * sa), c.y + r * (N.y * ca + B.y * sa), c.z + r * (N.z * ca + B.z * sa));
      uvs.push(u * 3.0, j / radial);
    }
  }
  for (let i = 0; i < tubular; i++) for (let j = 0; j < radial; j++) {
    const a = i * radial + j, b = i * radial + ((j + 1) % radial);
    const c = (i + 1) * radial + j, d = (i + 1) * radial + ((j + 1) % radial);
    idx.push(a, b, c, b, d, c);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

// ---- v3.2 동적 소매 튜브: 어깨→팔꿈치(원호 필렛)→손목을 한 장의 연속 곡면으로 (캡슐 분절감 제거) ----
const SLEEVE_TUBULAR = 24, SLEEVE_RADIAL = 10, ARM_L1 = 0.45, ARM_L2 = 0.42;
// 매 프레임 재사용하는 스크래치(프레임당 Vector3 ~200개 할당 제거)
const _sv = {
  S: new THREE.Vector3(), E: new THREE.Vector3(), W: new THREE.Vector3(), u1: new THREE.Vector3(), u2: new THREE.Vector3(),
  P0: new THREE.Vector3(), A: new THREE.Vector3(), B: new THREE.Vector3(), O: new THREE.Vector3(), a0: new THREE.Vector3(),
  k: new THREE.Vector3(), v: new THREE.Vector3(), tmp: new THREE.Vector3(), bis: new THREE.Vector3(), N: new THREE.Vector3(),
  Bn: new THREE.Vector3(), q: new THREE.Quaternion(),
};
const _sPts = Array.from({ length: 24 }, () => new THREE.Vector3());
const _sCum = new Array(24).fill(0);
const _sC = Array.from({ length: SLEEVE_TUBULAR + 1 }, () => new THREE.Vector3());
const _sT = Array.from({ length: SLEEVE_TUBULAR + 1 }, () => new THREE.Vector3());
function makeSleeveGeo() {
  const g = new THREE.BufferGeometry();
  const pos = new Float32Array((SLEEVE_TUBULAR + 1) * SLEEVE_RADIAL * 3);
  const uv = new Float32Array((SLEEVE_TUBULAR + 1) * SLEEVE_RADIAL * 2);
  const idx = [];
  for (let i = 0; i <= SLEEVE_TUBULAR; i++) for (let j = 0; j < SLEEVE_RADIAL; j++) {
    uv[(i * SLEEVE_RADIAL + j) * 2] = (i / SLEEVE_TUBULAR) * 3.0;
    uv[(i * SLEEVE_RADIAL + j) * 2 + 1] = j / SLEEVE_RADIAL;
  }
  for (let i = 0; i < SLEEVE_TUBULAR; i++) for (let j = 0; j < SLEEVE_RADIAL; j++) {
    const a = i * SLEEVE_RADIAL + j, b = i * SLEEVE_RADIAL + ((j + 1) % SLEEVE_RADIAL);
    const c = (i + 1) * SLEEVE_RADIAL + j, d = (i + 1) * SLEEVE_RADIAL + ((j + 1) % SLEEVE_RADIAL);
    idx.push(a, b, c, b, d, c);
  }
  const posAttr = new THREE.BufferAttribute(pos, 3);
  posAttr.setUsage(THREE.DynamicDrawUsage);
  const norAttr = new THREE.BufferAttribute(new Float32Array(pos.length), 3);
  norAttr.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('position', posAttr);
  g.setAttribute('normal', norAttr);
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}
function updateArmSleeve(arm) {
  const { sh, el, side, sleeve, seed } = arm;
  const S = _sv.S.copy(sh.position);
  const E = _sv.E.set(0, -ARM_L1, 0).applyEuler(sh.rotation).add(S);
  const W = _sv.W.set(0, -ARM_L2, 0).applyEuler(el.rotation).applyEuler(sh.rotation).add(E);
  const u1 = _sv.u1.copy(E).sub(S).normalize(), u2 = _sv.u2.copy(W).sub(E).normalize();
  // 시작점은 토르소 안쪽(어깨 안)에서: 팔이 어느 방향으로 들려도 뿌리가 몸통에 자연스럽게 이어진다
  const P0 = _sv.P0.copy(S).addScaledVector(u1, -0.022); P0.x -= side * 0.030; P0.y -= 0.01;
  const lSE = S.distanceTo(E), lEW = E.distanceTo(W);
  const bend = clamp(u1.dot(u2), -1, 1);
  const th = Math.acos(bend);
  // 팔꿈치 원호 필렛: 2차 베지어는 꺾임이 클 때 곡률반경 ρ=rf·cos²(θ/2)/sin(θ/2)≈0.01~0.07로
  // 소매 반지름(~0.094)보다 작아져 안쪽 면이 뒤집혔다(reviewer 지적). 원호 반지름 R이 소매 반지름보다
  // 크도록 R<=0.115, 접선거리 d=R·tan(θ/2)<=0.58·min(L1,L2)로 제한하고, 굽힌 팔꿈치 호 중앙은
  // 반지름을 dip만큼 줄여(최대 0.017) 안쪽 여유(R-r≥0.010, 최소 enterUp)를 확보한다.
  const h = th * 0.5, tanH = Math.tan(h);
  let d = 0, R = 0;
  if (th > 0.03) {
    R = Math.min(0.115, 0.58 * Math.min(lSE, lEW) / tanH);
    d = R * tanH;
  }
  const A = _sv.A.copy(E).addScaledVector(u1, -d), B = _sv.B.copy(E).addScaledVector(u2, d);
  let n = 0, elbowIdx = 0;
  for (let i = 0; i < 5; i++) _sPts[n++].copy(P0).lerp(A, i / 4); // P0..A (A 포함; S 는 P0–A 구간 근처를 지난다)
  if (th > 0.03) {
    const O = _sv.O.copy(E).addScaledVector(_sv.bis.copy(u2).sub(u1).normalize(), R / Math.cos(h));
    const a0 = _sv.a0.copy(A).sub(O).normalize();
    const k = _sv.k.copy(u1).cross(u2).normalize();
    const v = _sv.v.copy(B).sub(O).normalize();
    const sign = _sv.tmp.copy(k).cross(a0).dot(v) >= 0 ? 1 : -1;
    const arcN = 9, elbowI = Math.ceil((arcN + 1) / 2);
    for (let i = 1; i <= arcN; i++) {
      const ang = sign * th * (i / (arcN + 1));
      _sv.tmp.copy(a0).applyAxisAngle(k, ang).multiplyScalar(R).add(O);
      _sPts[n++].copy(_sv.tmp);
      if (i === elbowI) elbowIdx = n - 1;
    }
  }
  _sPts[n++].copy(B);
  for (let i = 1; i <= 4; i++) _sPts[n++].copy(B).lerp(W, i / 4); // B..W (W 포함)
  // 호길이 누적 → SLEEVE_TUBULAR 등간격 리샘플
  _sCum[0] = 0;
  for (let i = 1; i < n; i++) _sCum[i] = _sCum[i - 1] + _sPts[i].distanceTo(_sPts[i - 1]);
  const total = Math.max(1e-6, _sCum[n - 1]);
  let k = 0;
  for (let i = 0; i <= SLEEVE_TUBULAR; i++) {
    const s = total * i / SLEEVE_TUBULAR;
    while (k < n - 2 && _sCum[k + 1] < s) k++;
    const w = clamp((s - _sCum[k]) / Math.max(1e-9, _sCum[k + 1] - _sCum[k]));
    _sC[i].copy(_sPts[k]).lerp(_sPts[k + 1], w);
  }
  for (let i = 0; i <= SLEEVE_TUBULAR; i++) {
    const a = _sC[Math.max(0, i - 1)], b = _sC[Math.min(SLEEVE_TUBULAR, i + 1)];
    _sT[i].copy(b).sub(a).normalize();
  }
  const uE = th > 0.03 ? _sCum[elbowIdx] / total : 0;
  const dipAmp = 0.017 * clamp((th - 0.6) / 1.6);
  // 평행이송 프레임 (프레네 비틀림 방지)
  const N = _sv.N.set(0, 0, 1);
  if (Math.abs(_sT[0].dot(N)) > 0.9) N.set(0, 1, 0);
  N.addScaledVector(_sT[0], -N.dot(_sT[0])).normalize();
  const q = _sv.q, Bn = _sv.Bn;
  const posAttr = sleeve.geometry.attributes.position;
  for (let i = 0; i <= SLEEVE_TUBULAR; i++) {
    if (i > 0) { q.setFromUnitVectors(_sT[i - 1], _sT[i]); N.applyQuaternion(q).normalize(); }
    Bn.crossVectors(_sT[i], N).normalize();
    const u = i / SLEEVE_TUBULAR;
    const dip = dipAmp * Math.exp(-Math.pow((u - uE) / 0.085, 2));
    const r0 = lerp(0.090, 0.072, u) + 0.004 * Math.sin(Math.PI * u) - dip;
    for (let j = 0; j < SLEEVE_RADIAL; j++) {
      const ang = (j / SLEEVE_RADIAL) * TAU, ca = Math.cos(ang), sa = Math.sin(ang);
      const rr = r0 * (1 + 0.022 * Math.sin(ang * 3 + u * 9 + seed) + 0.012 * Math.sin(ang * 5 - u * 14 + seed * 1.7));
      posAttr.setXYZ(i * SLEEVE_RADIAL + j,
        _sC[i].x + rr * (N.x * ca + Bn.x * sa),
        _sC[i].y + rr * (N.y * ca + Bn.y * sa),
        _sC[i].z + rr * (N.z * ca + Bn.z * sa));
    }
  }
  posAttr.needsUpdate = true;
  sleeve.geometry.computeVertexNormals();
}
function roundedTrap(wTop, wBot, h, r) {
  const s = new THREE.Shape();
  const x0 = -wBot / 2, x1 = wBot / 2, x2 = wTop / 2, x3 = -wTop / 2, y0 = -h / 2, y1 = h / 2;
  s.moveTo(x0 + r, y0);
  s.lineTo(x1 - r, y0); s.quadraticCurveTo(x1, y0, x1, y0 + r);
  s.lineTo(x2, y1 - r); s.quadraticCurveTo(x2, y1, x2 - r, y1);
  s.lineTo(x3 + r, y1); s.quadraticCurveTo(x3, y1, x3, y1 - r);
  s.lineTo(x0, y0 + r); s.quadraticCurveTo(x0, y0, x0 + r, y0);
  return s;
}

export function createMaker(mats) {
  const seed = 41.3;
  const root = new THREE.Group(); root.name = 'maker';
  const upper = new THREE.Group(); root.add(upper);

  const M = {
    skin: mats.clay('#f5d3ba', { repeat: [1.5, 1.5], normalScale: 0.52, roughness: 0.58, clearcoat: 0.05 }),
    skinDark: mats.clay('#d9a28e', { repeat: [1, 1], normalScale: 0.38, roughness: 0.6 }),
    cheek: mats.clay('#e8ac95', { repeat: [0.8, 0.8], normalScale: 0.26, roughness: 0.64 }),
    freckle: mats.clay('#dca27e', { repeat: [0.5, 0.5], normalScale: 0.2, roughness: 0.62 }),
    hairDeep: mats.clay('#7a4126', { repeat: [1.7, 1.7], normalScale: 1.08, roughness: 0.62, clearcoat: 0.08 }),
    hairCopper: mats.clay('#a35d36', { repeat: [1.6, 1.6], normalScale: 1.0, roughness: 0.62, clearcoat: 0.08 }),
    hairLight: mats.clay('#c47e4e', { repeat: [1.5, 1.5], normalScale: 0.95, roughness: 0.62, clearcoat: 0.08 }),
    brow: mats.clay('#96583f', { repeat: [0.7, 0.7], normalScale: 0.45, roughness: 0.58 }),
    lash: mats.clay('#5a3a2c', { repeat: [0.4, 0.4], normalScale: 0.3, roughness: 0.6 }),
    coatMint: mats.clay('#9cbfad', { repeat: [1.7, 1.7], normalScale: 1.12, roughness: 0.82, clearcoat: 0.03 }),
    coatMintDark: mats.clay('#7ba394', { repeat: [1.5, 1.5], normalScale: 1.0, roughness: 0.82, clearcoat: 0.03 }),
    cream: mats.clay('#e9d8ba', { repeat: [1.5, 1.5], normalScale: 1.1, roughness: 0.86, clearcoat: 0.02 }),
    button: mats.clay('#b08a63', { repeat: [0.8, 0.8], normalScale: 0.55, roughness: 0.58 }),
    pearl: new THREE.MeshPhysicalNodeMaterial({ color: '#fff7e8', roughness: 0.12, clearcoat: 0.9, clearcoatRoughness: 0.08 }),
    mouthLine: mats.clay('#7c3d3b', { repeat: [0.5, 0.5], normalScale: 0.3, roughness: 0.55 }),
    lips: mats.clay('#d9857f', { repeat: [0.6, 0.6], normalScale: 0.4, roughness: 0.50, clearcoat: 0.15 }),
    mouthIn: mats.clay('#3c1c20', { repeat: [0.5, 0.5], normalScale: 0.2, roughness: 0.65 }),
    tongue: mats.clay('#e88684', { repeat: [0.5, 0.5], normalScale: 0.2, roughness: 0.55 }),
    teeth: mats.clay('#fff8ec', { repeat: [0.4, 0.4], normalScale: 0.15, roughness: 0.32, clearcoat: 0.35 }),
    eyeWhite: new THREE.MeshPhysicalNodeMaterial({ color: '#fff5ea', roughness: 0.10, clearcoat: 0.75, clearcoatRoughness: 0.05 }),
    irisRim: new THREE.MeshPhysicalNodeMaterial({ color: '#6f6950', roughness: 0.16, clearcoat: 0.9, clearcoatRoughness: 0.05 }),
    iris: new THREE.MeshPhysicalNodeMaterial({ color: '#7d7a58', roughness: 0.16, clearcoat: 0.9, clearcoatRoughness: 0.05 }),
    pupil: new THREE.MeshPhysicalNodeMaterial({ color: '#1e1917', roughness: 0.16, clearcoat: 0.9, clearcoatRoughness: 0.05 }),
  };
  const hlMat = mats.glow(1.0, 0.98, 0.92);

  // =================== 몸통: 민트 코트 (어깨 넓힘, 플래킷 막대 제거) ===================
  {
    const prof = [
      [0.02, -0.02], [0.315, -0.01], [0.342, 0.08], [0.352, 0.22], [0.346, 0.38], [0.356, 0.52],
      [0.382, 0.66], [0.398, 0.77], [0.380, 0.855], [0.340, 0.93], [0.275, 0.985], [0.165, 1.025], [0.02, 1.04],
    ].map(([r, y]) => new THREE.Vector2(r, y));
    const torsoR = (y) => {
      for (let i = 0; i < prof.length - 1; i++) {
        const a = prof[i], b = prof[i + 1];
        if (y >= a.y && y <= b.y) return lerp(a.x, b.x, (y - a.y) / Math.max(1e-6, b.y - a.y));
      }
      return 0.02;
    };
    const tg = new THREE.LatheGeometry(prof, 48);
    tg.scale(1, 1, 0.70);
    tg.computeVertexNormals();
    mesh(deform(tg, seed + 1, 0.009, 5.0), M.coatMint, upper, [0, 0, 0], [0, Math.PI, 0]);
    // 밑단 토러스
    mesh(new THREE.TorusGeometry(0.322, 0.028, 10, 40), M.coatMintDark, upper, [0, 0.022, 0], [Math.PI / 2, 0, 0], [1.03, 0.70, 1]);
    // 큰 나무 단추 3개 (플래킷 세로 막대 없이 코트 앞면에 직접; r 0.036)
    for (const y of [0.57, 0.44, 0.31]) {
      mesh(new THREE.SphereGeometry(0.036, 18, 14), M.button, upper, [0, y, torsoR(y) * 0.70 + 0.004], [0, 0, 0], [1, 0.92, 0.42]);
    }
    // 패치 포켓
    for (const sx of [-1, 1]) {
      mesh(rbox(0.13, 0.11, 0.02, 4, 0.018), M.coatMintDark, upper, [sx * 0.16, 0.27, 0.225], [0, sx * 0.22, 0]);
    }
    // 목
    mesh(new THREE.CylinderGeometry(0.078, 0.088, 0.17, 22), M.skin, upper, [0, 1.055, 0.016]);
    // 청키 니트 카울 하나 (라테 프로파일; 최대 반지름 0.184, z scale 0.86) + 앞 겹침 주름
    {
      const cp = [[0.089, 0.955], [0.141, 0.962], [0.177, 0.985], [0.184, 1.018], [0.150, 1.055], [0.094, 1.070]].map(([r, y]) => new THREE.Vector2(r, y));
      const cg = new THREE.LatheGeometry(cp, 40);
      cg.scale(1, 1, 0.86);
      cg.computeVertexNormals();
      mesh(deform(cg, seed + 8, 0.0045, 7), M.cream, upper);
      mesh(new THREE.SphereGeometry(0.092, 24, 18), M.cream, upper, [0, 0.950, 0.163], [0, 0, 0], [1.34, 0.66, 0.55]);
    }
  }

  // =================== 팔: 어깨·팔꿈치·손목 + 손가락 (앵커·길이·소매 로직 불변) ===================
  function makeArm(side) {
    const sh = new THREE.Group(); sh.position.set(side * 0.325, 0.90, 0.0); upper.add(sh);
    const el = new THREE.Group(); el.position.set(0, -ARM_L1, 0); sh.add(el);
    // 소매는 어깨→팔꿈치→손목을 잇는 연속 튜브 (매 프레임 updateArmSleeve가 갱신)
    const sleeve = mesh(makeSleeveGeo(), M.coatMint, upper);
    sleeve.frustumCulled = false;
    // 어깨 캡 구체: 소매 뿌리와 몸통 사이를 둥글게 마감
    mesh(deform(new THREE.SphereGeometry(0.106, 20, 16), seed + 31 + side, 0.004, 9), M.coatMint, upper, [side * 0.316, 0.895, 0.0], [0, 0, 0], [0.96, 0.90, 0.94]);
    mesh(new THREE.TorusGeometry(0.064, 0.020, 10, 28), M.coatMintDark, el, [0, -0.412, 0], [Math.PI / 2, 0, 0]);
    const wr = new THREE.Group(); wr.position.set(0, -ARM_L2, 0); el.add(wr);
    mesh(deform(rbox(0.112, 0.102, 0.062, 8, 0.032), seed + 17 + side, 0.0012, 15), M.skin, wr, [0, -0.062, 0]);
    mesh(new THREE.SphereGeometry(0.054, 16, 12), M.skin, wr, [0, -0.004, 0], [0, 0, 0], [1, 0.9, 0.95]);
    // 손가락 4지: [fx, 길이, 반지름] — 엄지 쪽이 index (긴 손가락)
    // v9 재구성: 반경 테이블 0.88배, 2마디 테이퍼(원위부 끝 반경 = 기단부의 0.62배) 원뿔+마디 경계 구 2개(0.80fr·0.62fr)+겹침 확대, 휴지 굽힘은 applyPose의 rotation.x 식에 +0.15 합산(같은 방향)
    const fs = [[-0.042, 0.086, 0.0185 * 0.88], [-0.014, 0.098, 0.0195 * 0.88], [0.015, 0.090, 0.0185 * 0.88], [0.041, 0.073, 0.0170 * 0.88]];
    const fingers = [];
    for (let i = 0; i < 4; i++) {
      const fx = fs[i][0] * side, fl = fs[i][1], fr = fs[i][2];
      const fg = new THREE.Group(); fg.position.set(fx, -0.102, 0.004); wr.add(fg);
      fg.userData.baseZ = (fx / 0.040) * 0.16;
      mesh(new THREE.CylinderGeometry(fr, fr * 0.80, fl * 0.50, 10), M.skin, fg, [0, -fl * 0.25, 0]);
      mesh(new THREE.CylinderGeometry(fr * 0.80, fr * 0.62, fl * 0.44, 10), M.skin, fg, [0, -fl * 0.66, 0.002]);
      mesh(new THREE.SphereGeometry(fr * 0.80, 10, 8), M.skin, fg, [0, -fl * 0.47, 0.001]);
      mesh(new THREE.SphereGeometry(fr * 0.62, 10, 8), M.skin, fg, [0, -fl * 0.88, 0.004]);
      fingers.push(fg);
    }
    const thumb = new THREE.Group(); thumb.position.set(-side * 0.056, -0.040, 0.012); wr.add(thumb);
    thumb.userData.baseZ = -side * 0.62;
    mesh(new THREE.CapsuleGeometry(0.0205, 0.040, 6, 10), M.skin, thumb, [0, -0.030, 0]);
    mesh(new THREE.CapsuleGeometry(0.0180, 0.026, 6, 10), M.skin, thumb, [0, -0.068, 0.006]);
    return { sh, el, wr, fingers, thumb, side, sleeve, seed: seed + 23 + side };
  }
  const armR = makeArm(1), armL = makeArm(-1);

  // =================== 머리 ===================
  const head = new THREE.Group(); head.position.set(0, 1.065, 0.02); upper.add(head);

  // 두상 + 턱/볼 (좁고 긴 성인 여성 타원형)
  mesh(deform(new THREE.SphereGeometry(RX, 52, 40), seed + 20, 0.004, 7), M.skin, head, [HC.x, HC.y, HC.z], [0, 0, 0], [1.0, RY / RX, RZ / RX]);
  mesh(deform(new THREE.SphereGeometry(0.148, 26, 20), seed + 21, 0.0028, 8), M.skin, head, [0, 0.178, 0.092], [0, 0, 0], [0.88, 0.90, 0.86]);
  for (const sx of [-1, 1]) {
    mesh(deform(new THREE.SphereGeometry(0.104, 22, 16), seed + 22 + sx, 0.0026, 9), M.skin, head, [sx * 0.132, 0.292, 0.148], [0, 0, 0], [1.0, 0.92, 0.80]);
  }
  // 귀 + 귓속 + 진주 스터드 (스터드 [±0.316,0.368,0.062] r 0.022)
  const pearls = [];
  for (const sx of [-1, 1]) {
    mesh(deform(new THREE.SphereGeometry(0.074, 20, 16), seed + 24 + sx, 0.0028, 11), M.skin, head, [sx * 0.298, 0.385, 0.030], [0, 0, 0], [0.38, 0.95, 0.76]);
    mesh(new THREE.SphereGeometry(0.036, 14, 12), M.skinDark, head, [sx * 0.312, 0.382, 0.052], [0, 0, 0], [0.30, 0.72, 0.46]);
    pearls.push(mesh(new THREE.SphereGeometry(0.022, 16, 12), M.pearl, head, [sx * 0.316, 0.368, 0.062]));
  }

  // ---- 눈: 구형 셸 + 구면 캡(림·홍채·동공), v8 둥근 큰 눈(r 0.084, z 0.235) ----
  const irisGs = [], lids = [], highlights = [], whites = [], lashes = [];
  const EYE = { x: 0.118, y: 0.402, z: 0.235, r: 0.084 };
  const EYE_SC = [1.0, 0.97, 0.80];
  for (const sx of [-1, 1]) {
    const eg = new THREE.Group(); eg.position.set(sx * EYE.x, EYE.y, EYE.z); head.add(eg);
    const white = mesh(new THREE.SphereGeometry(EYE.r, 32, 26), M.eyeWhite, eg, [0, 0, 0], [0, 0, 0], EYE_SC);
    whites.push(white);
    const ig = new THREE.Group(); eg.add(ig);
    const eyeCap = (ang, mat, grow) => {
      const cg = new THREE.SphereGeometry(1, 36, 20, 0, TAU, 0, ang);
      cg.rotateX(Math.PI / 2);
      cg.scale(EYE.r * grow, EYE.r * grow, EYE.r * grow);
      return mesh(cg, mat, ig, [0, 0, 0]);
    };
    eyeCap(0.44, M.irisRim, 1.020);
    eyeCap(0.40, M.iris, 1.026);
    eyeCap(0.20, M.pupil, 1.034);
    const hr = EYE.r * 1.046;
    const hl = mesh(new THREE.SphereGeometry(0.0100, 12, 10), hlMat, ig, [-0.017, 0.018, Math.sqrt(hr * hr - 0.017 * 0.017 - 0.018 * 0.018) - 0.002], [0, 0, 0], [1, 1, 0.42]);
    const hl2 = mesh(new THREE.SphereGeometry(0.0050, 10, 8), hlMat, ig, [0.015, -0.012, Math.sqrt(hr * hr - 0.015 * 0.015 - 0.012 * 0.012) - 0.002], [0, 0, 0], [1, 1, 0.42]);
    highlights.push(hl, hl2);
    irisGs.push(ig);
    // 위 눈꺼풀 (구면 캡; rotation.x 로 열고 닫음)
    const lid = mesh(new THREE.SphereGeometry(0.090, 28, 16, 0, TAU, 0, Math.PI * 0.40), M.skin, eg, [0, 0, 0], [0, 0, 0], [1.0, 1.03, 0.85]);
    lids.push(lid);
    // 위 속눈썹 라인 (눈 위 아치 5점; eg 고정)
    const lashPts = [];
    for (let k = 0; k < 5; k++) {
      const a = -0.85 + 1.7 * (k / 4);
      const lx = 0.056 * Math.sin(a), ly = 0.056 * Math.cos(a);
      const lz = Math.sqrt(Math.max(0.0005, 0.090 * 0.090 - lx * lx - (ly / 1.03) * (ly / 1.03))) + 0.003;
      lashPts.push([lx, ly, lz]);
    }
    lashes.push(mesh(sweep(lashPts, 0.0045, 14, 7), M.lash, eg));
  }

  // ---- 눈썹 (자연 아치, 얼굴 곡면 추적 피벗) ----
  const brows = [];
  for (const sx of [-1, 1]) {
    const bxs = [0.034, 0.090, 0.148, 0.204];
    const pts = bxs.map((x, i) => [sx * (x - BROW_X), BROW_YS[i] - BROW_Y, faceZ(x, BROW_YS[i]) - faceZ(BROW_X, BROW_Y)]);
    const bg = sweep(pts, (u) => 0.0150 - 0.0055 * u + 0.0022 * Math.sin(Math.PI * u), 18, 10);
    const pv = new THREE.Group(); pv.position.set(sx * BROW_X, BROW_Y, faceZ(BROW_X, BROW_Y) + 0.011); pv.userData.sx = sx; head.add(pv);
    mesh(bg, M.brow, pv, [0, 0, 0]);
    brows.push(pv);
  }

  // ---- 코: 코끝 r 0.034·z 0.318(v9 재구성: deform 0.004/빈도 9·스케일 [1.35,0.85,0.95], 브리지 0.012+0.013u·끝 z 0.312, 콧구멍 점 제거) ----
  mesh(sweep([[0, 0.430, faceZ(0, 0.430) + 0.001], [0, 0.398, 0.282], [0, 0.359, 0.312]], (u) => 0.012 + 0.013 * u, 16, 10), M.skin, head);
  mesh(deform(new THREE.SphereGeometry(0.034, 24, 18), seed + 30, 0.004, 9), M.skin, head, [0, 0.322, 0.318], [0, 0, 0], [1.35, 0.85, 0.95]);

  // ---- 입: 다문 미소 라인 + 얇은 로즈빛 입술(lipsGrp) <-> 벌린 입 ----
  const smilePts = [[-0.068, 0.229], [-0.039, 0.207], [0, 0.198], [0.039, 0.207], [0.068, 0.229]].map(([x, y]) => [x, y, faceZ(x, y) + 0.0045]);
  const mouthSmile = mesh(sweep(smilePts, (u) => 0.0045 + 0.0045 * Math.sin(Math.PI * u), 20, 8), M.mouthLine, head);
  const lipsGrp = new THREE.Group(); head.add(lipsGrp);
  {
    const upPts = [[-0.063, 0.229], [-0.036, 0.214], [0, 0.209], [0.036, 0.214], [0.063, 0.229]].map(([x, y]) => [x, y, faceZ(x, y) + 0.004]);
    mesh(sweep(upPts, (u) => 0.0032 + 0.0060 * Math.pow(Math.sin(Math.PI * u), 0.7), 20, 8), M.lips, lipsGrp);
    const loPts = [[-0.057, 0.226], [-0.030, 0.193], [0, 0.184], [0.030, 0.193], [0.057, 0.226]].map(([x, y]) => [x, y, faceZ(x, y) + 0.006]);
    mesh(sweep(loPts, (u) => 0.0040 + 0.0085 * Math.pow(Math.sin(Math.PI * u), 0.7), 20, 8), M.lips, lipsGrp);
  }
  const mouthOpen = new THREE.Group(); mouthOpen.position.set(0, 0.203, faceZ(0, 0.203) + 0.010); head.add(mouthOpen);
  mesh(new THREE.SphereGeometry(0.060, 26, 18), M.mouthIn, mouthOpen, [0, 0, 0], [0, 0, 0], [1.0, 0.86, 0.36]);
  mesh(new THREE.SphereGeometry(0.028, 16, 12), M.tongue, mouthOpen, [0, -0.022, 0.015], [0, 0, 0], [1.0, 0.55, 0.42]);
  const teeth = mesh(rbox(0.072, 0.022, 0.016, 3, 0.009), M.teeth, mouthOpen, [0, 0.021, 0.020]);
  mouthOpen.visible = false;

  // ---- 볼터치 메시 제거(v9 재구성): 인공 패치 루프 삭제, M.cheek 재질 정의는 유지 ----

  // ---- 주근깨 fill 35·실배치 33(v9 재구성): 작고 깊게 묻음(r 0.00121~0.00176 = 기존 0.55배, z flatten 0.08, 표면 +0.0006, #dca27e) ----
  const faceSurfZ = (x, y) => {
    let z = -1;
    const cx = x / RX, cy = (y - HC.y) / RY, cq = 1 - cx * cx - cy * cy;
    if (cq > 0) z = Math.max(z, HC.z + RZ * Math.sqrt(cq));
    {
      const jx = x / 0.1302, jy = (y - 0.178) / 0.1332, jq = 1 - jx * jx - jy * jy;
      if (jq > 0) z = Math.max(z, 0.092 + 0.1273 * Math.sqrt(jq));
    }
    for (const s of [-1, 1]) {
      const kx = (x - s * 0.132) / 0.104, ky = (y - 0.292) / 0.09568, kq = 1 - kx * kx - ky * ky;
      if (kq > 0) z = Math.max(z, 0.148 + 0.0832 * Math.sqrt(kq));
    }
    {
      const tx = x / 0.0459, ty = (y - 0.322) / 0.0289, tq = 1 - tx * tx - ty * ty;
      if (tq > 0) z = Math.max(z, 0.318 + 0.0323 * Math.sqrt(tq));
    }
    if (y <= 0.430 && y >= 0.359 && Math.abs(x) < 0.020) {
      let zc, u;
      if (y > 0.398) { const w = (0.430 - y) / 0.032; zc = lerp(faceZ(0, 0.430) + 0.001, 0.282, w); u = 0.30 * w; }
      else { const w = (0.398 - y) / 0.039; zc = lerp(0.282, 0.312, w); u = 0.30 + 0.70 * w; }
      const br = 0.012 + 0.013 * clamp(u);
      const bx = Math.abs(x);
      if (bx < br) z = Math.max(z, zc + Math.sqrt(br * br - bx * bx));
    }
    return z;
  };
  {
    const fr = [];
    const blocked = (x, y) => {
      const ax = Math.abs(x);
      const ex = (ax - 0.118) / 0.088, ey = (y - 0.402) / 0.082;
      if (ex * ex + ey * ey < 1) return true; // 눈 흰자·눈꺼풀 영역
      if (ax > 0.024 && ax < 0.218 && y > 0.510 && y < 0.562) return true; // 눈썹 밴드
      if (ax < 0.098 && y > 0.170 && y < 0.242) return true; // 입·입술 주변
      const nx = x / 0.050, ny = (y - 0.330) / 0.100;
      if (nx * nx + ny * ny < 1) return true; // 코 제외 타원(v9fix3: 코 위 주근깨 금지, 중심 (0,0.330) 반경 x 0.050·y 0.100 → 상단 y 0.430까지 차단)
      return false;
    };
    const fill = (quota, salt, pickX, pickY) => {
      let n = 0, i = 0;
      while (n < quota && i < quota * 24) {
        const x = pickX(salt + i, h01(seed, salt + i, 1));
        const y = pickY(salt + i, h01(seed, salt + i, 2));
        if (!blocked(x, y)) {
          fr.push([x, y, 0.00121 + 0.00055 * h01(seed, 940 + fr.length, 9)]);
          n++;
        }
        i++;
      }
    };
    // v9 재구성: 52→35개(그룹별 비례 축소). 코허리 2는 코 제외 타원에 전부 걸러짐(실배치 33)·볼 9×2=18·이마 5·관자 3×2=6·턱 2×2=4
    // (눈·눈썹·입·코 주변은 blocked로 제외해 화면에서 가려지지 않게)
    fill(2, 900, (s, v) => (v - 0.5) * 0.050, (s, v) => 0.336 + v * 0.054);
    for (const sx of [-1, 1]) {
      const off = sx > 0 ? 60 : 0;
      fill(9, 920 + off, (s, v) => sx * (0.078 + v * 0.117), (s, v) => 0.268 + v * 0.060);
    }
    fill(5, 950, (s, v) => (v - 0.5) * 0.210, (s, v) => 0.556 + v * 0.032);
    for (const sx of [-1, 1]) {
      const off = sx > 0 ? 30 : 0;
      fill(3, 970 + off, (s, v) => sx * (0.205 + v * 0.030), (s, v) => 0.398 + v * 0.060);
    }
    for (const sx of [-1, 1]) {
      const off = sx > 0 ? 20 : 0;
      fill(2, 990 + off, (s, v) => sx * (0.052 + v * 0.048), (s, v) => 0.158 + v * 0.040);
    }
    for (const [x, y, r] of fr) {
      const z = faceSurfZ(x, y);
      if (z < 0.1) continue;
      mesh(new THREE.SphereGeometry(r, 8, 6), M.freckle, head, [x, y, z + 0.0006], [0, Math.atan2(x, 0.29) * 0.55, 0], [1, 1, 0.08]);
    }
  }
  // =================== 머리카락 v3: 매끈한 클레이 헤어 매스 + 가슴까지 흐르는 웨이브 ===================
  const hairGeos = { hairDeep: [], hairCopper: [], hairLight: [] };
  const multiRFn = (stops, sFrac = 0.08) => (u) => {
    let r = stops[stops.length - 1][1];
    for (let i = 0; i < stops.length - 1; i++) {
      const a = stops[i], b = stops[i + 1];
      if (u <= b[0]) { r = lerp(a[1], b[1], smooth(clamp((u - a[0]) / Math.max(1e-6, b[0] - a[0])))); break; }
    }
    const s = u < sFrac ? Math.sqrt(Math.max(0, 1 - Math.pow((sFrac - u) / sFrac, 2))) : 1;
    const e = u > 0.94 ? Math.sqrt(Math.max(0, 1 - Math.pow((u - 0.94) / 0.06, 2))) : 1;
    return r * s * e;
  };
  const CAPV3 = [0.327, 0.350, 0.326];
  const capPt3 = (az, el, lift) => new THREE.Vector3(
    HC.x + (CAPV3[0] + lift) * Math.cos(el) * Math.sin(az),
    HC.y + (CAPV3[1] + lift) * Math.sin(el),
    HC.z + (CAPV3[2] + lift) * Math.cos(el) * Math.cos(az)
  );
  // (a) 캡: SphereGeometry(1,48,32,0,TAU,0,PI*0.58) rotateX(-1.000) scale (0.327,0.350,0.326) at HC
  {
    const cap = new THREE.SphereGeometry(1, 48, 32, 0, TAU, 0, Math.PI * 0.58);
    cap.rotateX(-1.000);
    cap.scale(CAPV3[0], CAPV3[1], CAPV3[2]);
    cap.translate(HC.x, HC.y, HC.z);
    hairGeos.hairDeep.push(cap);
  }
  // (b) 가르마 선: 캡 밖으로 돌출하던 groove sweep 제거(뿔 방지). 가르마는 캡+좌우 커튼 락 사이로 표현.
  // (c) 정수리·뒤쪽 흐름 리지 4 (좌우 2): 굵은 롤 제거, 캡 표면 +0.01 이내 밀착(반쯤 묻힘)
  const ridgeRFn = (r0) => (u) => {
    const base = u < 0.5 ? lerp(r0, 0.022, smooth(u / 0.5)) : lerp(0.022, 0.012, smooth((u - 0.5) / 0.5));
    return base * (0.45 + 0.55 * Math.pow(Math.sin(Math.PI * clamp(0.05 + 0.90 * u)), 0.4));
  };
  // 리지 4개(좌우 2, 뒤쪽 위주): r 0.018→0.022→0.012, lift 0~+0.003으로 캡에 더 묻힘
  const RIDGES = [[1.55, 0.46], [2.25, 0.38]];
  const ridges = [];
  for (const side of [-1, 1]) for (let ri = 0; ri < RIDGES.length; ri++) {
    const [azE0, elE0] = RIDGES[ri];
    const salt = 200 + ri * 11 + (side > 0 ? 47 : 0);
    const azE = azE0 + (h01(seed, salt, 1) - 0.5) * 0.08;
    const elE = elE0 + (h01(seed, salt, 2) - 0.5) * 0.05;
    const r0 = 0.018 + (h01(seed, salt, 3) - 0.5) * 0.002;
    const lift = 0.003 * h01(seed, salt, 4);
    const az0 = side * (0.035 + 0.03 * h01(seed, salt, 5));
    const el0 = 1.40 + 0.04 * (h01(seed, salt, 6) - 0.5);
    const pts = [];
    const n = 8;
    for (let k = 0; k <= n; k++) {
      const u = k / n;
      const el = lerp(el0, elE, Math.pow(u, 0.85));
      const az = lerp(az0, side * azE, Math.pow(u, 0.68));
      pts.push(capPt3(az, el, lift + 0.002 * Math.sin(Math.PI * u)));
    }
    const rFn = ridgeRFn(r0);
    hairGeos.hairCopper.push(sweep(pts, rFn, 24, 8));
    ridges.push({ side, ri, pts, rFn });
  }
  // (c2) 가르마 → 관자 커튼 락 2겹(A/B, 좌우쌍): 캡 표면 +0.003~+0.010에 눕혀 반쯤 파묻힌 부드러운 물결
  const curtains = [];
  const curtainRFn = (stops) => (u) => {
    let r = stops[stops.length - 1][1];
    for (let i = 0; i < stops.length - 1; i++) {
      const a = stops[i], b = stops[i + 1];
      if (u <= b[0]) { r = lerp(a[1], b[1], smooth(clamp((u - a[0]) / (b[0] - a[0])))); break; }
    }
    return r * Math.pow(Math.sin(Math.PI * clamp(u)), 0.35);
  };
  const capHug = (x, y, z, off) => {
    const dx = x - HC.x, dy = y - HC.y, dz = z - HC.z;
    const len = Math.hypot(dx, dy, dz) || 1;
    const s = Math.sqrt((dx / CAPV3[0]) ** 2 + (dy / CAPV3[1]) ** 2 + (dz / CAPV3[2]) ** 2) || 1;
    const k = 1 / s + off / len;
    return [HC.x + dx * k, HC.y + dy * k, HC.z + dz * k];
  };
  const CURTAIN_A = {
    p: [[0.022, 0.655, 0.185], [0.075, 0.672, 0.212], [0.150, 0.642, 0.202], [0.220, 0.575, 0.162], [0.262, 0.505, 0.112]],
    off: [0.004, 0.010, 0.010, 0.008, 0.004],
    stops: [[0, 0.036], [0.25, 0.038], [0.5, 0.034], [0.75, 0.028], [1, 0.020]],
  };
  const CURTAIN_B = {
    p: [[0.020, 0.686, 0.100], [0.095, 0.704, 0.130], [0.185, 0.665, 0.118], [0.255, 0.590, 0.068], [0.282, 0.505, 0.020]],
    off: [0.003, 0.008, 0.008, 0.006, 0.003],
    stops: [[0, 0.032], [0.25, 0.035], [0.5, 0.031], [0.75, 0.025], [1, 0.017]],
  };
  for (const side of [-1, 1]) for (const [kind, C] of [['A', CURTAIN_A], ['B', CURTAIN_B]]) {
    const pts = C.p.map(([x, y, z], k) => {
      const q = capHug(x, y, z, C.off[k]);
      return [side * q[0], q[1], q[2]];
    });
    const rFn = curtainRFn(C.stops);
    const matKey = (kind === 'B' && side < 0) ? 'hairLight' : 'hairCopper';
    hairGeos[matKey].push(sweep(pts, rFn, 26, 9));
    curtains.push({ side, kind, pts, rFn });
  }
  // (d) 페이스 프레이밍 긴 락 3가닥/쪽(총 6): 관자·볼 옆 → 턱 옆 → 목·카울 옆 → 가슴 앞 → 끝 y -0.20~-0.26
  const faceLong = [];
  for (const side of [-1, 1]) for (let j = 0; j < 3; j++) {
    const salt = 310 + j * 17 + (side > 0 ? 61 : 3);
    const ph = h01(seed, salt, 1) * TAU;
    const endY = clamp(-0.20 - 0.03 * j + (h01(seed, salt, 2) - 0.5) * 0.012, -0.26, -0.20);
    const A = [
      [0.246, 0.555, 0.140],
      [0.292 + 0.002 * j, 0.445, 0.130 + 0.002 * j],
      [0.296 + 0.003 * j, 0.360, 0.122 + 0.004 * j],
      [0.306 + 0.005 * j, 0.180, 0.120 + 0.006 * j],
      [0.297 + 0.005 * j, 0.100, 0.144 + 0.0055 * j],
      [0.288 + 0.005 * j, 0.020, 0.168 + 0.005 * j],
      [0.269 + 0.006 * j, -0.050, 0.210 + 0.005 * j],
      [0.248 + 0.007 * j, -0.120, 0.256 + 0.005 * j],
      [0.242 + 0.007 * j, endY, 0.268 + 0.005 * j],
    ];
    const Ax = 0.012 + 0.006 * h01(seed, salt, 3);
    const Az = 0.014 + 0.006 * h01(seed, salt, 4);
    const pts = A.map(([x, y, z], k) => {
      const ramp = smooth(clamp((0.16 - y) / 0.16));
      const ph2 = ph + k * 1.25;
      let xx = x + Ax * ramp * Math.sin(ph2);
      let zz = z + Az * ramp * Math.sin(ph2 + 1.0);
      if (k === A.length - 1) { xx -= 0.010; zz += 0.006; }
      return [side * xx, y, zz];
    });
    const rFn = multiRFn([[0, 0.040], [0.25, 0.036], [0.5, 0.030], [0.75, 0.024], [1, 0.010]], 0.08);
    hairGeos.hairCopper.push(sweep(pts, rFn, 26, 9));
    faceLong.push({ side, j, pts, rFn });
  }
  // (d2) 옆·뒤 긴 락 5가닥/쪽(총 10): 귀 뒤(z<=-0.06) → 바깥 부풀림(y0.30) → 어깨(y0.05) → 코트 바깥/뒤 → 끝 y -0.20~-0.28
  const sideLong = [];
  for (const side of [-1, 1]) for (let i = 0; i < 5; i++) {
    const salt = 360 + i * 19 + (side > 0 ? 71 : 5);
    const ph = h01(seed, salt, 1) * TAU;
    const xStart = [0.290, 0.281, 0.274, 0.292, 0.284][i] + (h01(seed, salt, 2) - 0.5) * 0.006;
    const zEar = -0.072 - 0.006 * i + (h01(seed, salt, 3) - 0.5) * 0.006;
    const zStart = zEar + 0.012;
    const xB = 0.330 + 0.006 * (i % 3) + (h01(seed, salt, 4) - 0.5) * 0.006;
    const zB = -0.058 + 0.011 * i + (h01(seed, salt, 5) - 0.5) * 0.008;
    const xS = 0.316 + 0.006 * ((i + 2) % 3);
    const front = i >= 2;
    const zS = -0.035 + 0.016 * i - (front ? 0 : 0.020);
    let x14, z14, xEnd, zEnd, endY;
    if (front) {
      const k = i - 2;
      x14 = 0.286 + 0.008 * k; z14 = 0.235 + 0.006 * k;
      endY = clamp([-0.21, -0.245, -0.27][k] + (h01(seed, salt, 6) - 0.5) * 0.012, -0.28, -0.20);
      xEnd = 0.262 + 0.010 * k; zEnd = 0.282 + 0.006 * k;
    } else {
      x14 = 0.315 - 0.006 * i; z14 = -0.210 - 0.020 * i;
      endY = clamp((i === 0 ? -0.245 : -0.215) + (h01(seed, salt, 6) - 0.5) * 0.006, -0.28, -0.20);
      xEnd = 0.300 - 0.004 * i; zEnd = -0.300 - 0.015 * i;
    }
    const t1 = (0.450 - 0.370) / (0.450 - 0.300);
    const t3 = (0.300 - 0.180) / (0.300 - 0.050);
    const t5 = (0.050 - (-0.060)) / (0.050 - (-0.140));
    const yMid = (-0.140 + endY) * 0.5;
    const B = [
      [xStart, 0.450, zStart],
      [lerp(xStart, xB, t1), 0.370, lerp(zStart, zB, t1)],
      [xB, 0.300, zB],
      [lerp(xB, xS, t3), 0.180, lerp(zB, zS, t3)],
      [xS, 0.050, zS],
      [lerp(xS, x14, t5), -0.060, lerp(zS, z14, t5)],
      [x14, -0.140, z14],
      [lerp(x14, xEnd, 0.5), yMid, lerp(z14, zEnd, 0.5)],
      [xEnd, endY, zEnd],
    ];
    const Ax = 0.018 + 0.010 * h01(seed, salt, 7);
    const Az = 0.016 + 0.010 * h01(seed, salt, 8);
    const pts = B.map(([x, y, z], k) => {
      const ramp = smooth(clamp((0.24 - y) / 0.20));
      const ph2 = ph + k * 1.35;
      return [side * (x + Ax * ramp * Math.sin(ph2)), y, z + Az * ramp * Math.sin(ph2 + 1.0)];
    });
    const rFn = multiRFn([[0, 0.044], [0.25, 0.040], [0.5, 0.034], [0.75, 0.026], [1, 0.011]], 0.10);
    const deep = i === 1 || i === 4;
    hairGeos[deep ? 'hairDeep' : 'hairCopper'].push(sweep(pts, rFn, 26, 9));
    sideLong.push({ side, i, front, pts, rFn });
  }
  // (e) 뒤통수 락 6가닥: x -0.18~0.18, y 0.50 → 끝 y -0.20~-0.26, 코트 뒤(z -0.28~-0.33)
  const backLong = [];
  const BX3 = [-0.18, -0.105, -0.035, 0.035, 0.105, 0.18];
  for (let i = 0; i < 6; i++) {
    const salt = 430 + i * 13;
    const ph = h01(seed, salt, 1) * TAU;
    const x0 = BX3[i];
    const endY = clamp([-0.24, -0.21, -0.26, -0.20, -0.23, -0.25][i] + (h01(seed, salt, 2) - 0.5) * 0.010, -0.26, -0.20);
    const dx0 = x0 / CAPV3[0], dy0 = (0.500 - HC.y) / CAPV3[1];
    const q0 = Math.max(0.08, 1 - dx0 * dx0 - dy0 * dy0);
    const zStart = HC.z - CAPV3[2] * Math.sqrt(q0) - 0.012;
    const xEnd = clamp(x0 === 0 ? 0 : x0 * 1.12 + Math.sign(x0) * 0.01, -0.20, 0.20);
    const yMid = (-0.130 + endY) * 0.5;
    const B = [
      [x0, 0.500, zStart],
      [x0 * 1.03, 0.390, -0.280 - 0.010 * h01(seed, salt, 3)],
      [x0 * 1.06, 0.320, -0.288 - 0.010 * h01(seed, salt, 4)],
      [x0 * 1.08, 0.250, -0.290 - 0.010 * h01(seed, salt, 5)],
      [x0 * 1.09, 0.110, -0.290 - 0.010 * h01(seed, salt, 6)],
      [x0 * 1.10, -0.020, -0.295 - 0.008 * h01(seed, salt, 7)],
      [x0 * 1.11, -0.130, -0.315 - 0.008 * h01(seed, salt, 8)],
      [lerp(x0 * 1.11, xEnd, 0.5), yMid, -0.325],
      [xEnd, endY, -0.335],
    ];
    const Ax = 0.018 + 0.008 * h01(seed, salt, 9);
    const Az = 0.014 + 0.008 * h01(seed, salt, 10);
    const pts = B.map(([x, y, z], k) => {
      const ramp = smooth(clamp((0.32 - y) / 0.20));
      const ph2 = ph + k * 1.20;
      return [x + Ax * ramp * Math.sin(ph2), y, z + Az * ramp * Math.sin(ph2 + 0.8)];
    });
    const rFn = multiRFn([[0, 0.050], [0.25, 0.044], [0.55, 0.032], [1, 0.012]], 0.10);
    const deep = i === 0 || i === 3 || i === 5;
    hairGeos[deep ? 'hairDeep' : 'hairCopper'].push(sweep(pts, rFn, 26, 9));
    backLong.push({ i, x0, pts, rFn });
  }
  // (f) 하이라이트 리본: 리지 2 + 커튼 3 + 페이스 4 + 옆 5 + 뒤 2 = 16, r 0.008~0.014
  const ribbonRFn = (r0) => (u) => r0 * Math.pow(Math.sin(Math.PI * clamp(0.02 + 0.96 * u)), 0.45);
  const addRibbon = (pts, dirFn, rFn, rRib) => {
    const n = pts.length - 1;
    const rp = pts.map((p, k) => {
      const u = k / n;
      const px = p.x !== undefined ? p.x : p[0], py = p.y !== undefined ? p.y : p[1], pz = p.z !== undefined ? p.z : p[2];
      const d = dirFn(p, u);
      const L = Math.hypot(d[0], d[1], d[2]) || 1;
      const off = rFn(u) * 0.98 + rRib * 0.3;
      return [px + d[0] / L * off, py + d[1] / L * off, pz + d[2] / L * off];
    });
    hairGeos.hairLight.push(sweep(rp, ribbonRFn(rRib), 22, 7));
  };
  for (const [side, ri, rr] of [[1, 0, 0.009], [-1, 1, 0.010]]) {
    const rd = ridges.find((r) => r.side === side && r.ri === ri);
    addRibbon(rd.pts, (p) => [p.x - HC.x, p.y - HC.y, p.z - HC.z], rd.rFn, rr);
  }
  // 커튼 A/B 위 hairLight 리본 3
  for (const [side, kind, rr] of [[1, 'A', 0.010], [-1, 'A', 0.009], [1, 'B', 0.009]]) {
    const cd = curtains.find((c) => c.side === side && c.kind === kind);
    addRibbon(cd.pts, (p) => [p[0] - HC.x, p[1] - HC.y, p[2] - HC.z], cd.rFn, rr);
  }
  for (const f of faceLong) if (f.j === 0 || f.j === 2) {
    addRibbon(f.pts, () => [f.side * 0.72, 0.05, 0.69], f.rFn, 0.010 + 0.003 * h01(seed, 500 + f.j + (f.side > 0 ? 20 : 0), 1));
  }
  for (const s of sideLong) {
    const use = (s.i === 1 || s.i === 3) || (s.i === 0 && s.side > 0);
    if (!use) continue;
    const dir = s.front ? [s.side * 0.50, 0, 0.86] : [s.side * 0.72, 0, -0.69];
    addRibbon(s.pts, () => dir, s.rFn, 0.009 + 0.003 * h01(seed, 520 + s.i + (s.side > 0 ? 20 : 0), 1));
  }
  for (const bk of backLong) if (bk.i === 1 || bk.i === 4) {
    const sgn = bk.x0 === 0 ? 1 : Math.sign(bk.x0);
    addRibbon(bk.pts, () => [sgn * 0.25, 0, -0.97], bk.rFn, 0.010 + 0.003 * h01(seed, 540 + bk.i, 1));
  }
  // 재질별 3개 메시로 병합
  for (const [key, mat] of [['hairDeep', M.hairDeep], ['hairCopper', M.hairCopper], ['hairLight', M.hairLight]]) {
    if (!hairGeos[key].length) continue;
    const merged = mergeGeometries(hairGeos[key], false);
    mesh(merged, mat, head);
  }
  // (g) 정수리 위 작은 삐친 락 (애니메이션용, 가르마 근처)
  const tuft = new THREE.Group(); tuft.position.set(0.060, 0.690, 0.045); head.add(tuft);
  {
    const pts = [[0, 0, 0], [0.035, 0.012, -0.012], [0.072, 0.010, -0.038], [0.098, -0.008, -0.058]];
    mesh(sweep(pts, (u) => Math.max(0.0015, 0.014 * Math.pow(Math.sin(Math.PI * u), 0.4)), 18, 8), M.hairCopper, tuft);
  }

  root.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  for (const w of whites) { w.castShadow = false; w.receiveShadow = false; }
  for (const h of highlights) { h.castShadow = false; h.receiveShadow = false; }
  for (const l of lids) { l.castShadow = false; l.receiveShadow = false; }
  for (const l of lashes) { l.castShadow = false; l.receiveShadow = false; }
  for (const p of pearls) { p.castShadow = false; }
  mouthOpen.traverse((o) => { if (o.isMesh) { o.castShadow = false; } });

  return {
    root, upper, head, irisGs, lids, highlights, brows, mouthSmile, mouthOpen, teeth, lipsGrp,
    armR, armL, refs: { tuft }, cfg: { seed },
  };
}
function applyPose(h, pr, pl, jR, jL, extraR, extraL) {
  h.armR.sh.rotation.set(pr.sx + jR, 0, pr.sz);
  h.armR.el.rotation.set(pr.ex, 0, pr.ez);
  h.armR.wr.rotation.set(pr.wx, pr.wy, pr.wz);
  h.armL.sh.rotation.set(pl.sx + jL, 0, -pl.sz);
  h.armL.el.rotation.set(pl.ex, 0, -pl.ez);
  h.armL.wr.rotation.set(pl.wx, -pl.wy, -pl.wz);
  for (const [arm, pose, extra] of [[h.armR, pr, extraR], [h.armL, pl, extraL]]) {
    arm.fingers.forEach((fg, i) => {
      fg.rotation.x = -(pose.curl + (extra ? extra[i] : 0) + 0.15); // v9fix3: 휴지 굽힘 +0.15를 curl과 같은 방향으로 합산
      fg.rotation.z = fg.userData.baseZ * pose.spread;
    });
    arm.thumb.rotation.set(-0.30 - 0.35 * pose.curl, 0, arm.thumb.userData.baseZ * (0.80 + 0.30 * pose.spread));
  }
}

export function updateMaker(h, ts) {
  const t = ts;
  const stepIdx = Math.round(t * 12);
  const seed = h.cfg.seed;
  const ENTER = S(16);
  const wAwe1 = smooth(seg(t, ENTER, S(20))) * (1 - smooth(seg(t, S(28), S(40))));
  const wAwe2 = smooth(seg(t, S(47), S(53))) * (1 - smooth(seg(t, S(62), S(68)))); // 4.55–5.0 리액션 컷 와우
  const wLean = smooth(seg(t, S(16), S(22))) * (1 - smooth(seg(t, S(32), S(44))));
  const wCheek = smooth(seg(t, S(90), S(91))) * (1 - smooth(seg(t, S(99), S(101))));
  const wClap = smooth(seg(t, S(99), S(101))) * (1 - smooth(seg(t, S(110), S(113))));
  const wCheer = smooth(seg(t, S(110), S(113)));
  const wTitle = smooth(seg(t, S(116), S(122)));
  const wType = 1 - smooth(seg(t, S(12), ENTER));

  // ---------- 팔 포즈 ----------
  let pr = armFromKeys(KEYS_R, t);
  let pl = armFromKeys(KEYS_L, t);
  // 타이핑: 손목이 번갈아 내려가고 손가락이 두드림 (3Hz)
  const tapPhase = Math.PI * 6.0 * t;
  const extraR = [0, 0, 0, 0], extraL = [0, 0, 0, 0];
  if (wType > 0) {
    const wr = clamp(Math.abs(Math.sin(tapPhase + 0.4)), 0, 1) * 0.55;
    const wl = clamp(Math.abs(Math.sin(tapPhase + Math.PI + 0.4)), 0, 1) * 0.55;
    if (t < S(13)) pr = mixP(pr, POSES.typeTap, wr * wType);
    pl = mixP(pl, POSES.typeTap, wl * wType);
    for (let i = 0; i < 4; i++) {
      extraR[i] += wType * (0.10 + 0.34 * Math.max(0, Math.sin(tapPhase + i * 0.8)));
      extraL[i] += wType * (0.10 + 0.34 * Math.max(0, Math.sin(tapPhase + Math.PI + i * 0.8)));
    }
  }
  // 박수: clapClosed <-> clapOpen (8.5s 기준 1.5Hz)
  if (wClap > 0) {
    const open = 0.5 - 0.5 * Math.cos(TAU * 1.5 * (t - 8.5));
    const wOpen = open * wClap;
    const d = subP(POSES.clapOpen, POSES.clapClosed);
    pr = addP(pr, d, wOpen); pl = addP(pl, d, wOpen);
    const clapRecoil = 0.55 * (1 - open) * wClap; // 손이 부딪힐 때 손가락 살짝 오므라듦
    for (let i = 0; i < 4; i++) { extraR[i] += clapRecoil * 0.25; extraL[i] += clapRecoil * 0.25; }
  }
  // 환호 웨이브
  if (wCheer > 0) {
    const wave = Math.sin(TAU * 1.8 * (t - S(113)));
    const wv = { sz: 0.10 * wave, ex: 0.08 * wave, ez: 0.09 * Math.sin(TAU * 1.8 * (t - S(113)) + 1.0), wz: 0.14 * Math.sin(TAU * 1.8 * (t - S(113)) + 0.5) };
    pr = addP(pr, wv, wCheer);
    pl = addP(pl, { ...wv, wz: -wv.wz, ez: -wv.ez * 0.8 }, wCheer);
  }
  const jArmR = (h01(seed, stepIdx, 1) - 0.5) * 0.018;
  const jArmL = (h01(seed, stepIdx, 2) - 0.5) * 0.018;
  applyPose(h, pr, pl, jArmR, jArmL, extraR, extraL);
  updateArmSleeve(h.armR);
  updateArmSleeve(h.armL);

  // ---------- 몸통 ----------
  let leanX = 0.035 + 0.012 * Math.sin(t * 1.25);
  let leanZ = 0.012 * Math.sin(t * 0.95);
  leanX += 0.10 * wLean;
  leanX += 0.030 * wCheek + 0.02 * wClap - 0.03 * wCheer + 0.065 * wAwe2;
  leanZ += 0.035 * Math.sin(TAU * 1.5 * (t - 8.5)) * wClap;
  leanZ += 0.045 * Math.sin(TAU * 0.9 * (t - S(113))) * wCheer;
  const jolt = t >= ENTER ? Math.exp(-(t - ENTER) * 6.0) : 0;
  leanX -= 0.06 * jolt * Math.sin((t - ENTER) * 28);
  let bob = 0.008 * Math.sin(t * TAU * 0.6 + 0.3);
  bob += 0.030 * Math.abs(Math.sin(TAU * 0.9 * (t - S(113)) + 0.4)) * wCheer;
  bob += 0.010 * Math.abs(Math.sin(TAU * 1.5 * (t - 8.5) + 0.2)) * wClap;
  h.upper.position.set(0, bob, 0);
  h.upper.rotation.set(leanX + (h01(seed, stepIdx, 3) - 0.5) * 0.010, 0, leanZ + (h01(seed, stepIdx, 4) - 0.5) * 0.012);

  // ---------- 머리 ----------
  let headYaw = 0.20 * wType + 0.10 * wLean + 0.12 * wCheek + 0.05 * wClap - 0.03 * wCheer + 0.05 * wTitle + 0.20 * wAwe2;
  let headPitch = 0.08 * wType - 0.02 * wLean - 0.06 * wCheek - 0.05 * wClap - 0.10 * wCheer - 0.03 * wAwe2;
  let headRoll = 0.02 * Math.sin(t * 0.9 + 0.4);
  headRoll += 0.05 * Math.sin(TAU * 1.5 * (t - 8.5)) * wClap;
  headRoll += 0.07 * Math.sin(TAU * 0.9 * (t - S(113)) + 0.5) * wCheer;
  headYaw += 0.025 * Math.sin(TAU * 3.0 * t) * wType;
  headPitch += 0.022 * Math.abs(Math.sin(TAU * 1.5 * t)) * wType;
  h.head.rotation.set(
    headPitch + (h01(seed, stepIdx, 5) - 0.5) * 0.012,
    headYaw + (h01(seed, stepIdx, 6) - 0.5) * 0.016,
    headRoll + (h01(seed, stepIdx, 7) - 0.5) * 0.016
  );

  // ---------- 표정 ----------
  const bl = ((t + 1.85) % 2.75 + 2.75) % 2.75; // v3.3: 깜박임 시각을 0.90/3.65/6.40/9.15s로 이동(4.55–5.0 와우 리액션 컷·7.6–8.8 박수 클로즈와 겹치지 않게)
  const blinkAmt = bl < 0.082 ? 1 : 0;
  const wide = clamp(0.90 * wAwe1 + 0.95 * wAwe2 + 0.92 * wCheek + 0.32 * wCheer + 0.12 * wClap);
  const joy = clamp(0.52 * wCheer + 0.42 * wClap + 0.16 * wLean + 0.08 * wAwe1);
  const lidOpen = -0.72 - 0.26 * wide + 0.30 * joy;
  const lidAngle = lerp(lidOpen, 1.22, blinkAmt);
  for (const l of h.lids) l.rotation.x = lidAngle;
  h.highlights.forEach((hl) => { hl.visible = blinkAmt < 0.5; });
  // 시선 (오른쪽 위 화면·포털 쪽)
  const gazeX = 0.004 * wType + 0.014 * wLean + 0.018 * wAwe1 + 0.016 * wCheek + 0.010 * wClap + 0.005 * wCheer + 0.021 * wAwe2;
  const gazeY = -0.017 * wType - 0.010 * wLean + 0.002 * wAwe1 + 0.004 * wCheek + 0.000 * wClap + 0.005 * wCheer - 0.004 * wAwe2;
  h.irisGs.forEach((ig, i) => {
    // 시선은 홍채 캡을 눈 중심 기준으로 회전(평행이동하면 캡 가장자리가 흰자에 파묻힌다)
    ig.rotation.y = (gazeX + (h01(seed, stepIdx, 8 + i) - 0.5) * 0.004) * 10.5;
    ig.rotation.x = -(gazeY + (h01(seed, stepIdx, 10 + i) - 0.5) * 0.004) * 10.5;
  });
  h.brows.forEach((b) => {
    const sx = b.userData.sx;
    const raise = (0.026 * wAwe1 + 0.040 * wAwe2 + 0.042 * wCheek + 0.016 * wClap + 0.030 * wCheer) * 0.7 + (h01(seed, stepIdx, 12) - 0.5) * 0.005;
    const by = BROW_Y + raise;
    b.position.set(sx * BROW_X, by, faceZ(BROW_X, by) + 0.011);
    b.rotation.z = sx * (0.02 + 0.07 * wAwe1 + 0.063 * wAwe2 + 0.105 * wCheek + 0.021 * wClap - 0.05 * wCheer);
  });
  // 입
  const openAwe = clamp(0.85 * wAwe1 + 0.95 * wAwe2 + 0.95 * wCheek);
  const openJoy = clamp(0.75 * wClap + 1.0 * wCheer);
  const openAmt = Math.max(openAwe, openJoy);
  if (openAmt > 0.13) {
    h.mouthOpen.visible = true;
    h.mouthSmile.visible = false;
    h.lipsGrp.visible = false;
    const isLaugh = openJoy > openAwe;
    const wd = isLaugh ? 0.88 + 0.18 * openJoy : 0.50 + 0.10 * openAwe;
    const ht = isLaugh ? 0.72 + 0.26 * openJoy : 0.58 + 0.18 * openAwe;
    h.mouthOpen.scale.set(wd, ht, 1);
    h.mouthOpen.position.y = 0.203 - 0.004 * openAmt;
    h.teeth.visible = openAmt > 0.25 && (isLaugh ? openJoy > 0.15 : true);
    h.teeth.position.y = 0.021;
  } else {
    h.mouthOpen.visible = false;
    h.mouthSmile.visible = true;
    h.lipsGrp.visible = true;
    const happy = clamp(0.25 + 0.40 * wType + 0.30 * wLean);
    h.mouthSmile.scale.set(0.92 + 0.14 * happy, 0.92 + 0.18 * happy, 0.8);
    h.lipsGrp.scale.set(0.95 + 0.10 * happy, 0.95 + 0.12 * happy, 1);
  }

  // ---------- 소품 boil ----------
  h.refs.tuft.rotation.z = 0.20 * Math.sin(t * 3.0) + (h01(seed, stepIdx, 14) - 0.5) * 0.14 + 0.20 * wCheer * Math.sin(t * 8.5) + 0.12 * jolt * Math.sin((t - ENTER) * 22);
  h.refs.tuft.rotation.x = (h01(seed, stepIdx, 15) - 0.5) * 0.10;

  // 루트 위치·회전
  h.root.position.set(MAKER_POS[0] + (h01(seed, stepIdx, 18) - 0.5) * 0.006, MAKER_POS[1], MAKER_POS[2] + (h01(seed, stepIdx, 19) - 0.5) * 0.004);
  h.root.rotation.set(0, MAKER_YAW, 0);
}