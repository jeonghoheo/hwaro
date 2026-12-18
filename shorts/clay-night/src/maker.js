// src/maker.js — "clay night" v3의 주인공: 안경·콧수염·머스터드 후디를 입은 밤샘 메이커
// 책상 뒤에서 파스텔 키보드를 두드리다, 화면에서 토큰 친구들이 쏟아지자 놀라고 환호한다.
import * as THREE from 'three/webgpu';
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

export const MAKER_POS = [-1.76, 0, -1.34];
export const MAKER_YAW = 0.16;

// ---- 손 위치 기반 포즈 (solve_arm2.mjs로 FK 역산; 오른팔 기준, 왼팔은 sz·ez 부호 반전) ----
const P = {
  type:       { sx: -0.55, sz: -0.26, ex: -0.34, ez: 0.01 },
  typeTap:    { sx: -0.34, sz: -0.30, ex: -0.80, ez: 0.01 },
  enterUp:    { sx: -0.16, sz: -0.46, ex: -1.50, ez: 0.00 },
  enterDown:  { sx: -0.69, sz: -0.37, ex: -0.01, ez: 0.00 },
  hover:      { sx: -0.24, sz: -0.22, ex: -1.14, ez: -0.02 },
  cheek:      { sx: -1.50, sz: -0.61, ex: -1.80, ez: -0.01 },
  clapClosed: { sx: -0.15, sz: -0.82, ex: -1.60, ez: 0.01 },
  clapOpen:   { sx: -0.18, sz: -0.52, ex: -1.81, ez: -0.01 },
  cheer:      { sx: -2.58, sz: 0.35, ex: -0.95, ez: 0.04 },
  point:      { sx: -0.40, sz: 0.35, ex: -1.99, ez: 0.18 },
};
const mixP = (a, b, w) => ({ sx: lerp(a.sx, b.sx, w), sz: lerp(a.sz, b.sz, w), ex: lerp(a.ex, b.ex, w), ez: lerp(a.ez, b.ez, w) });
const addP = (a, b, w) => ({ sx: a.sx + b.sx * w, sz: a.sz + b.sz * w, ex: a.ex + b.ex * w, ez: a.ez + b.ez * w });
const subP = (a, b) => ({ sx: a.sx - b.sx, sz: a.sz - b.sz, ex: a.ex - b.ex, ez: a.ez - b.ez });

const KEYS_R = [
  [0, 'type'], [S(13), 'type'], [S(15), 'enterUp'], [S(16), 'enterDown'], [S(21), 'hover'],
  [S(90), 'hover'], [S(91), 'cheek'], [S(99), 'cheek'], [S(101), 'clapClosed'], [S(110), 'clapClosed'],
  [S(113), 'cheer'], [S(130), 'cheer'],
];
const KEYS_L = [
  [0, 'type'], [S(16), 'type'], [S(21), 'hover'], [S(90), 'hover'], [S(91), 'cheek'], [S(99), 'cheek'],
  [S(101), 'clapClosed'], [S(110), 'clapClosed'], [S(113), 'cheer'], [S(130), 'cheer'],
];

export function createMaker(mats) {
  const seed = 41.3;
  const root = new THREE.Group(); root.name = 'maker';
  const upper = new THREE.Group(); root.add(upper);

  const M = {
    skin: mats.clay('#f0bd95', { repeat: [1.6, 1.6], normalScale: 0.52, roughness: 0.6, clearcoat: 0.06 }),
    skinDark: mats.clay('#e3a177', { repeat: [1, 1], normalScale: 0.45, roughness: 0.6 }),
    cheek: mats.clay('#f2a08c', { repeat: [0.8, 0.8], normalScale: 0.3, roughness: 0.66 }),
    hair: mats.clay('#5c3823', { repeat: [2.2, 2.2], normalScale: 0.95, roughness: 0.66, clearcoat: 0.05 }),
    hairLight: mats.clay('#6d452b', { repeat: [1.8, 1.8], normalScale: 0.85, roughness: 0.68, clearcoat: 0.04 }),
    brow: mats.clay('#43291a', { repeat: [0.8, 0.8], normalScale: 0.4, roughness: 0.6 }),
    hoodie: mats.clay('#d8942c', { repeat: [2.2, 2.2], normalScale: 1.0, roughness: 0.84, clearcoat: 0.02 }),
    hoodieDark: mats.clay('#b87a1e', { repeat: [1.8, 1.8], normalScale: 0.9, roughness: 0.84, clearcoat: 0.02 }),
    hoodieLight: mats.clay('#e6ae4b', { repeat: [1.6, 1.6], normalScale: 0.8, roughness: 0.82, clearcoat: 0.02 }),
    cream: mats.clay('#f7ead3', { repeat: [1.4, 1.4], normalScale: 0.5, roughness: 0.62 }),
    glasses: mats.clay('#3b2a21', { repeat: [0.9, 0.9], normalScale: 0.6, roughness: 0.42, clearcoat: 0.25 }),
    brass: new THREE.MeshStandardNodeMaterial({ color: '#d9a451', metalness: 0.75, roughness: 0.3 }),
    phone: mats.clay('#2c3d4b', { repeat: [1.5, 1.5], normalScale: 0.75, roughness: 0.52, clearcoat: 0.12 }),
    phonePad: mats.clay('#d59a38', { repeat: [1, 1], normalScale: 0.6, roughness: 0.6 }),
    mouth: mats.clay('#642f2c', { repeat: [0.6, 0.6], normalScale: 0.35, roughness: 0.55 }),
    mouthIn: mats.clay('#3b1c20', { repeat: [0.5, 0.5], normalScale: 0.2, roughness: 0.6 }),
    tongue: mats.clay('#e68586', { repeat: [0.5, 0.5], normalScale: 0.2, roughness: 0.55 }),
    patch: mats.clay('#f8eedb', { repeat: [0.8, 0.8], normalScale: 0.5, roughness: 0.6 }),
    ink: mats.clay('#30333f', { repeat: [0.4, 0.4], normalScale: 0.3, roughness: 0.5 }),
    eyeWhite: new THREE.MeshPhysicalNodeMaterial({ color: '#fff5e6', roughness: 0.12, clearcoat: 0.7, clearcoatRoughness: 0.06 }),
    iris: new THREE.MeshPhysicalNodeMaterial({ color: '#2b1c16', roughness: 0.08, clearcoat: 1.0, clearcoatRoughness: 0.04 }),
    lens: new THREE.MeshPhysicalNodeMaterial({ color: '#eaf3ff', roughness: 0.04, clearcoat: 1.0, transparent: true, opacity: 0.10, depthWrite: false }),
  };
  const hlMat = mats.glow(1.0, 0.98, 0.92);
  const eqMat = mats.glow(0.95, 0.96, 0.90);

  // ---------- 후디 몸통 ----------
  mesh(deform(rbox(0.98, 1.20, 0.60, 8, 0.27), seed + 1, 0.010, 5.5), M.hoodie, upper, [0, 0.51, 0]);
  // 목 주변 후드 롤 + 크림 티 칼라
  mesh(new THREE.TorusGeometry(0.30, 0.085, 12, 36), M.hoodieDark, upper, [0, 1.035, 0.0], [Math.PI / 2, 0, 0], [1.08, 0.82, 1]);
  mesh(new THREE.TorusGeometry(0.195, 0.036, 10, 28), M.cream, upper, [0, 1.035, 0.03], [Math.PI / 2, 0, 0], [1.0, 0.86, 1]);
  mesh(new THREE.CylinderGeometry(0.11, 0.125, 0.18, 18), M.skin, upper, [0, 1.09, 0.02]);
  // 크림 티 V 패널
  mesh(deform(rbox(0.20, 0.12, 0.05, 4, 0.04), seed + 2, 0.003, 8), M.cream, upper, [0, 0.975, 0.275], [0.12, 0, 0]);
  // 캥거루 포켓
  mesh(deform(rbox(0.48, 0.20, 0.065, 5, 0.055), seed + 3, 0.004, 7), M.hoodieDark, upper, [0, 0.30, 0.285]);
  // 후드 끈 2개 + 매듭
  for (const sx of [-1, 1]) {
    mesh(new THREE.CapsuleGeometry(0.016, 0.23, 6, 10), M.cream, upper, [sx * 0.075, 0.80, 0.315], [0.06, 0, sx * 0.05]);
    mesh(new THREE.SphereGeometry(0.022, 12, 10), M.cream, upper, [sx * 0.083, 0.673, 0.326]);
  }
  // 가슴 >_ 패치
  {
    const pg = new THREE.Group(); pg.position.set(-0.25, 0.78, 0.292); pg.rotation.y = -0.12; upper.add(pg);
    mesh(rbox(0.19, 0.115, 0.022, 4, 0.02), M.patch, pg, [0, 0, 0]);
    mesh(rbox(0.056, 0.016, 0.016, 2, 0.007), M.ink, pg, [-0.025, 0.018, 0.016], [0, 0, -0.62]);
    mesh(rbox(0.056, 0.016, 0.016, 2, 0.007), M.ink, pg, [-0.025, -0.018, 0.016], [0, 0, 0.62]);
    mesh(rbox(0.060, 0.016, 0.016, 2, 0.007), M.ink, pg, [0.045, -0.03, 0.016]);
  }
  // 어깨 패치/솔기 살짝
  for (const sx of [-1, 1]) mesh(new THREE.TorusGeometry(0.115, 0.03, 10, 26), M.hoodieLight, upper, [sx * 0.44, 0.90, 0.02], [0, 0, Math.PI / 2]);

  // ---------- 목에 걸친 헤드폰 ----------
  const phones = new THREE.Group(); phones.position.set(0, 0.99, 0.015); upper.add(phones);
  {
    const band = mesh(new THREE.TorusGeometry(0.335, 0.05, 12, 34, Math.PI), M.phone, phones, [0, 0.06, -0.02], [-Math.PI / 2 - 0.18, 0, 0]);
    for (const sx of [-1, 1]) {
      const cup = new THREE.Group(); cup.position.set(sx * 0.335, 0.0, 0.05); cup.rotation.set(0.1, 0, sx * 0.16); phones.add(cup);
      mesh(deform(new THREE.SphereGeometry(0.115, 22, 16), seed + 4 + sx, 0.004, 9), M.phone, cup, [0, 0, 0], [0, 0, 0], [0.72, 1.0, 0.95]);
      mesh(new THREE.TorusGeometry(0.082, 0.032, 10, 26), M.phonePad, cup, [sx * 0.03, 0, 0], [0, Math.PI / 2, 0]);
      mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.10, 10), M.brass, cup, [sx * 0.1, 0.09, -0.02], [0, 0, sx * 0.35]);
    }
  }

  // ---------- 머리 ----------
  const head = new THREE.Group(); head.position.set(0, 1.12, 0.02); upper.add(head);
  mesh(deform(new THREE.SphereGeometry(0.30, 48, 36), seed + 10, 0.005, 7), M.skin, head, [0, 0.40, 0.02], [0, 0, 0], [1.0, 1.0, 0.95]);
  // 턱/볼 살짝
  mesh(deform(new THREE.SphereGeometry(0.20, 26, 20), seed + 11, 0.004, 8), M.skin, head, [0, 0.255, 0.10], [0, 0, 0], [1.05, 0.82, 0.85]);
  // 귀
  for (const sx of [-1, 1]) {
    mesh(deform(new THREE.SphereGeometry(0.086, 20, 16), seed + 12 + sx, 0.003, 11), M.skin, head, [sx * 0.30, 0.39, 0.02], [0, 0, 0], [0.52, 1.0, 0.8]);
    mesh(new THREE.SphereGeometry(0.042, 14, 12), M.skinDark, head, [sx * 0.316, 0.39, 0.052], [0, 0, 0], [0.38, 0.72, 0.42]);
  }
  // 눈 (흰자 + 갈색 홍채 + 하이라이트) — 그룹 스케일로 깜박임
  const eyes = [], irises = [], highlights = [];
  for (const sx of [-1, 1]) {
    const eg = new THREE.Group(); eg.position.set(sx * 0.115, 0.435, 0.255); head.add(eg);
    mesh(new THREE.SphereGeometry(0.082, 28, 22), M.eyeWhite, eg, [0, 0, 0], [0, 0, 0], [1.0, 1.06, 0.56]);
    const ig = new THREE.Group(); eg.add(ig);
    mesh(new THREE.SphereGeometry(0.043, 22, 18), M.iris, ig, [0, 0, 0.031], [0, 0, 0], [1.0, 1.0, 0.42]);
    const hl = mesh(new THREE.SphereGeometry(0.0125, 12, 10), hlMat, ig, [-0.014, 0.020, 0.049]);
    hl.castShadow = false; hl.receiveShadow = false;
    eyes.push(eg); irises.push(ig); highlights.push(hl);
  }
  // 큰 둥근 안경 (테 + 브리지 + 템플 + 렌즈 + 반짝임 + 브라스 힌지)
  const glasses = new THREE.Group(); head.add(glasses);
  for (const sx of [-1, 1]) {
    const rim = mesh(new THREE.TorusGeometry(0.118, 0.023, 14, 40), M.glasses, glasses, [sx * 0.115, 0.435, 0.332]);
    mesh(new THREE.CircleGeometry(0.099, 30), M.lens, glasses, [sx * 0.115, 0.435, 0.325]);
    mesh(new THREE.BoxGeometry(0.028, 0.028, 0.30), M.glasses, glasses, [sx * 0.268, 0.447, 0.185], [0, sx * -0.14, 0]);
    mesh(new THREE.SphereGeometry(0.019, 12, 10), M.brass, glasses, [sx * 0.236, 0.447, 0.332]);
    // 렌즈 안쪽 작은 반사광 막대
    const gl = mesh(new THREE.SphereGeometry(0.016, 10, 8), eqMat, glasses, [sx * 0.115 - 0.045, 0.485, 0.335], [0, 0, 0], [2.6, 0.55, 0.4]);
    gl.castShadow = false; gl.receiveShadow = false;
  }
  mesh(new THREE.BoxGeometry(0.07, 0.026, 0.028), M.glasses, glasses, [0, 0.447, 0.338]);
  // 눈썹 (도톰한 클레이)
  const brows = [];
  for (const sx of [-1, 1]) {
    const b = mesh(deform(rbox(0.155, 0.048, 0.05, 5, 0.024), seed + 15 + sx, 0.003, 11), M.brow, head, [sx * 0.115, 0.598, 0.275], [0, 0, sx * 0.11]);
    b.userData.baseY = 0.598; b.userData.baseRot = sx * 0.11; b.userData.sx = sx;
    brows.push(b);
  }
  // 코 (큼직한 점토 방울코)
  mesh(deform(new THREE.SphereGeometry(0.086, 26, 20), seed + 17, 0.004, 10), M.skinDark, head, [0, 0.352, 0.318], [0, 0, 0], [0.86, 0.96, 1.08]);
  // 콧수염 (양갈래 도톰한 클레이)
  for (const sx of [-1, 1]) {
    mesh(deform(new THREE.SphereGeometry(0.088, 22, 16), seed + 19 + sx, 0.004, 11), M.hair, head, [sx * 0.080, 0.272, 0.318], [0, sx * 0.18, sx * 0.28], [1.14, 0.50, 0.52]);
    mesh(deform(new THREE.SphereGeometry(0.055, 18, 14), seed + 21 + sx, 0.003, 12), M.hair, head, [sx * 0.168, 0.245, 0.295], [0, sx * 0.25, sx * 0.55], [1.0, 0.55, 0.5]);
  }
  // 볼
  for (const sx of [-1, 1]) mesh(new THREE.SphereGeometry(0.048, 18, 14), M.cheek, head, [sx * 0.205, 0.305, 0.222], [0, 0, 0], [1.0, 0.72, 0.35]);
  // 입: 미소 아크 ↔ 벌린 입
  const mouthSmile = mesh(new THREE.TorusGeometry(0.052, 0.017, 8, 24, Math.PI), M.mouth, head, [0, 0.205, 0.292], [0, 0, Math.PI], [1, 0.82, 0.7]);
  const mouthOpen = new THREE.Group(); mouthOpen.position.set(0, 0.200, 0.288); head.add(mouthOpen);
  mesh(new THREE.SphereGeometry(0.052, 22, 18), M.mouthIn, mouthOpen, [0, 0, 0], [0, 0, 0], [1.0, 1.0, 0.42]);
  mesh(new THREE.SphereGeometry(0.026, 14, 12), M.tongue, mouthOpen, [0, -0.024, 0.022], [0, 0, 0], [1.0, 0.6, 0.5]);
  mouthOpen.visible = false;

  // ---------- 머리카락 (덩어리 컬 + 앞머리 + 삐친 머리) ----------
  mesh(deform(new THREE.SphereGeometry(0.325, 44, 32, 0, TAU, 0, Math.PI * 0.54), seed + 23, 0.006, 7), M.hair, head, [0, 0.425, -0.005], [-0.36, 0, 0], [1.02, 1.02, 1.02]);
  const curlSpec = [
    [-0.215, 0.600, 0.205, 0.118, 1.05, 0.84, 0.85, 0.42, 0],
    [-0.080, 0.672, 0.238, 0.128, 1.05, 0.82, 0.90, -0.18, 1],
    [ 0.082, 0.676, 0.236, 0.124, 1.05, 0.82, 0.90, 0.24, 0],
    [ 0.216, 0.612, 0.195, 0.118, 1.02, 0.82, 0.86, -0.36, 1],
    [ 0.015, 0.752, 0.065, 0.175, 1.25, 0.86, 1.00, 0.10, 1],
    [-0.255, 0.515, 0.095, 0.112, 0.82, 1.05, 0.92, 0.30, 0],
    [ 0.268, 0.535, 0.075, 0.108, 0.82, 1.00, 0.92, -0.28, 1],
    [ 0.10, 0.70, -0.17, 0.155, 1.15, 0.85, 1.0, 0.15, 0],
    [-0.13, 0.68, -0.16, 0.145, 1.10, 0.85, 1.0, -0.2, 1],
  ];
  curlSpec.forEach(([x, y, z, r, sx, sy, sz, rz, mi], i) => {
    mesh(deform(new THREE.SphereGeometry(r, 24, 18), seed + 25 + i, 0.005, 10), mi ? M.hairLight : M.hair, head, [x, y, z], [0, 0, rz], [sx, sy, sz]);
  });
  for (const sx of [-1, 1]) mesh(deform(new THREE.SphereGeometry(0.078, 18, 14), seed + 38 + sx, 0.004, 11), M.hair, head, [sx * 0.288, 0.475, 0.045], [0, 0, 0], [0.5, 1.0, 0.82]);
  const tuft = new THREE.Group(); tuft.position.set(0.055, 0.755, 0.012); head.add(tuft);
  {
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, -0.01, 0), new THREE.Vector3(0.018, 0.070, 0.015),
      new THREE.Vector3(0.065, 0.112, -0.012), new THREE.Vector3(0.098, 0.096, -0.052),
    ]);
    mesh(new THREE.TubeGeometry(curve, 14, 0.019, 8), M.hair, tuft);
  }

  // ---------- 팔 (2관절: 어깨 + 팔꿈치) ----------
  function makeArm(side) {
    const sh = new THREE.Group(); sh.position.set(side * 0.44, 0.90, 0.02); upper.add(sh);
    mesh(deform(new THREE.CapsuleGeometry(0.115, 0.32, 8, 16), seed + 41 + side, 0.007, 8), M.hoodie, sh, [0, -0.24, 0]);
    const el = new THREE.Group(); el.position.set(0, -0.48, 0); sh.add(el);
    mesh(deform(new THREE.CapsuleGeometry(0.10, 0.30, 8, 16), seed + 45 + side, 0.006, 8), M.hoodie, el, [0, -0.215, 0]);
    mesh(new THREE.TorusGeometry(0.102, 0.036, 10, 28), M.hoodieLight, el, [0, -0.385, 0], [Math.PI / 2, 0, 0]);
    const hand = mesh(deform(new THREE.SphereGeometry(0.115, 24, 18), seed + 49 + side, 0.006, 10), M.skin, el, [0, -0.50, 0.015], [0, 0, 0], [0.95, 1.0, 1.04]);
    mesh(deform(new THREE.SphereGeometry(0.052, 16, 12), seed + 51 + side, 0.003, 12), M.skin, el, [side * -0.078, -0.485, 0.07], [0, 0, 0], [1, 1.12, 1]);
    return { sh, el, hand };
  }
  const armR = makeArm(1), armL = makeArm(-1);

  root.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  for (const h of highlights) { h.castShadow = false; h.receiveShadow = false; }
  // 렌즈·반사광은 그림자 제외
  glasses.traverse((o) => { if (o.isMesh && (o.material === M.lens || o.material === eqMat)) { o.castShadow = false; o.receiveShadow = false; } });

  return {
    root, upper, head, eyes, irises, highlights, brows, glasses, mouthSmile, mouthOpen,
    armR, armL, refs: { tuft, phones }, cfg: { seed }, baseScale: 1.0,
  };
}

function armFromKeys(keys, t) {
  // keys: [[time, poseName], ...] 오름차순
  if (t <= keys[0][0]) return { ...P[keys[0][1]] };
  if (t >= keys[keys.length - 1][0]) return { ...P[keys[keys.length - 1][1]] };
  let i = 0;
  while (i < keys.length - 1 && t >= keys[i + 1][0]) i++;
  const A = keys[i], B = keys[i + 1];
  const w = smooth(seg(t, A[0], B[0]));
  return mixP(P[A[1]], P[B[1]], w);
}

export function updateMaker(h, ts) {
  const t = ts;
  const stepIdx = Math.round(t * 12);
  const seed = h.cfg.seed;
  const ENTER = S(16);                   // 1.333s
  const wAwe1 = smooth(seg(t, ENTER, S(20))) * (1 - smooth(seg(t, S(28), S(40))));
  const wLean = smooth(seg(t, S(16), S(22))) * (1 - smooth(seg(t, S(32), S(44))));
  const wCheek = smooth(seg(t, S(90), S(91))) * (1 - smooth(seg(t, S(99), S(101))));
  const wClap = smooth(seg(t, S(99), S(101))) * (1 - smooth(seg(t, S(110), S(113))));
  const wCheer = smooth(seg(t, S(110), S(113)));
  const wShot4 = smooth(seg(t, S(89), S(91)));
  const wTitle = smooth(seg(t, S(116), S(122)));
  const wType = 1 - smooth(seg(t, S(12), ENTER));

  // ---------- 팔 ----------
  let pr = armFromKeys(KEYS_R, t);
  let pl = armFromKeys(KEYS_L, t);
  // 타이핑: 손가락 대신 손목이 번갈아 키를 두드림
  const tapPhase = Math.PI * 3.0 * t * 2; // 3Hz
  if (wType > 0) {
    const wr = clamp(Math.abs(Math.sin(tapPhase + 0.4)), 0, 1) * 0.55;
    const wl = clamp(Math.abs(Math.sin(tapPhase + Math.PI + 0.4)), 0, 1) * 0.55;
    if (t < S(13)) pr = mixP(pr, P.typeTap, wr * wType);
    pl = mixP(pl, P.typeTap, wl * wType);
  }
  // 엔터 직후 손 떨림/들뜸
  // 박수 열림/닫힘 (8.5s 기준 1.5Hz)
  if (wClap > 0) {
    const open = 0.5 - 0.5 * Math.cos(TAU * 1.5 * (t - 8.5));
    // 8.25~8.417 전환 구간에서도 자연스럽게 열림
    const wOpen = open * wClap;
    pr = addP(pr, subP(P.clapOpen, P.clapClosed), wOpen);
    pl = addP(pl, subP(P.clapOpen, P.clapClosed), wOpen);
  }
  // 환호 웨이브
  if (wCheer > 0) {
    const wave = Math.sin(TAU * 1.8 * (t - S(113)));
    pr = addP(pr, { sx: 0.04 * wave, sz: 0.11 * wave, ex: 0.10 * wave, ez: 0.10 * Math.sin(TAU * 1.8 * (t - S(113)) + 1.0) }, wCheer);
    pl = addP(pl, { sx: 0.04 * wave, sz: 0.11 * wave, ex: 0.10 * wave, ez: 0.10 * Math.sin(TAU * 1.8 * (t - S(113)) + 1.0) }, wCheer);
  }
  const jArmR = (h01(seed, stepIdx, 1) - 0.5) * 0.022;
  const jArmL = (h01(seed, stepIdx, 2) - 0.5) * 0.022;
  h.armR.sh.rotation.set(pr.sx + jArmR, 0, pr.sz);
  h.armR.el.rotation.set(pr.ex, 0, pr.ez);
  h.armL.sh.rotation.set(pl.sx + jArmL, 0, -pl.sz);
  h.armL.el.rotation.set(pl.ex, 0, -pl.ez);

  // ---------- 몸통 ----------
  let leanX = 0.03 + 0.012 * Math.sin(t * 1.25);
  let leanZ = 0.012 * Math.sin(t * 0.95);
  leanX += 0.10 * wLean;
  leanX += 0.025 * wCheek + 0.02 * wClap - 0.03 * wCheer;
  leanZ += 0.035 * Math.sin(TAU * 1.5 * (t - 8.5)) * wClap;
  leanZ += 0.045 * Math.sin(TAU * 0.9 * (t - S(113))) * wCheer;
  // 엔터 충격
  const jolt = t >= ENTER ? Math.exp(-(t - ENTER) * 6.0) : 0;
  leanX -= 0.06 * jolt * Math.sin((t - ENTER) * 28);
  let bob = 0.008 * Math.sin(t * TAU * 0.6 + 0.3);
  bob += 0.030 * Math.abs(Math.sin(TAU * 0.9 * (t - S(113)) + 0.4)) * wCheer;
  bob += 0.010 * Math.abs(Math.sin(TAU * 1.5 * (t - 8.5) + 0.2)) * wClap;
  h.upper.position.set(0, bob, 0);
  h.upper.rotation.set(
    leanX + (h01(seed, stepIdx, 3) - 0.5) * 0.010,
    0,
    leanZ + (h01(seed, stepIdx, 4) - 0.5) * 0.012
  );

  // ---------- 머리 ----------
  let headYaw = 0.20 * wType + 0.14 * wLean + 0.10 * wCheek + 0.04 * wClap - 0.04 * wCheer + 0.05 * wTitle;
  let headPitch = 0.06 * wType - 0.02 * wLean - 0.06 * wCheek - 0.04 * wClap - 0.08 * wCheer;
  let headRoll = 0.02 * Math.sin(t * 0.9 + 0.4);
  headRoll += 0.05 * Math.sin(TAU * 1.5 * (t - 8.5)) * wClap;
  headRoll += 0.07 * Math.sin(TAU * 0.9 * (t - S(113)) + 0.5) * wCheer;
  headYaw += 0.03 * Math.sin(TAU * 3.0 * t) * wType; // 타이핑 리듬
  headPitch += 0.025 * Math.abs(Math.sin(TAU * 1.5 * t)) * wType;
  h.head.rotation.set(
    headPitch + (h01(seed, stepIdx, 5) - 0.5) * 0.012,
    headYaw + (h01(seed, stepIdx, 6) - 0.5) * 0.016,
    headRoll + (h01(seed, stepIdx, 7) - 0.5) * 0.016
  );

  // ---------- 표정 ----------
  const bl = ((t + 0.92) % 2.75 + 2.75) % 2.75;
  const blink = bl < 0.09 ? 0.13 : 1.0;
  const wide = clamp(wAwe1 * 0.85 + wCheek + 0.35 * wCheer + 0.15 * wClap);
  h.eyes.forEach((e) => e.scale.set(1.0 + 0.07 * wide, blink * (1.0 + 0.09 * wide), 1.0));
  h.highlights.forEach((hl) => { hl.visible = blink > 0.5; });
  // 홍채 시선: 타이핑/감탄 때 오른쪽(노트북·친구들)으로
  const gazeX = 0.015 * wType + 0.022 * wAwe1 + 0.020 * wCheek - 0.006 * wCheer;
  const gazeY = -0.012 * wType - 0.010 * wAwe1 - 0.012 * wCheek + 0.002 * wCheer;
  h.irises.forEach((ig, i) => {
    ig.position.x = gazeX + (h01(seed, stepIdx, 8 + i) - 0.5) * 0.004;
    ig.position.y = gazeY + (h01(seed, stepIdx, 10 + i) - 0.5) * 0.004;
  });
  h.brows.forEach((b) => {
    const raise = 0.040 * wAwe1 + 0.055 * wCheek + 0.020 * wClap + 0.045 * wCheer;
    b.position.y = b.userData.baseY + raise + (h01(seed, stepIdx, 12) - 0.5) * 0.005;
    b.rotation.z = b.userData.baseRot + b.userData.sx * (0.10 * wAwe1 + 0.16 * wCheek + 0.04 * wClap - 0.06 * wCheer);
  });

  // 입: 열림 정도와 표정
  const openAwe = clamp(0.80 * wAwe1 + 0.95 * wCheek);
  const openJoy = clamp(0.72 * wClap + 1.0 * wCheer);
  const openAmt = Math.max(openAwe, openJoy);
  if (openAmt > 0.14) {
    h.mouthOpen.visible = true;
    h.mouthSmile.visible = false;
    const isLaugh = openJoy > openAwe;
    const wd = isLaugh ? 1.18 + 0.16 * openJoy : 0.74 + 0.12 * openAwe;
    const ht = isLaugh ? 0.92 + 0.28 * openJoy : 0.86 + 0.20 * openAwe;
    h.mouthOpen.scale.set(wd, ht, 1);
    h.mouthOpen.position.y = 0.198 - 0.006 * openAmt;
  } else {
    h.mouthOpen.visible = false;
    h.mouthSmile.visible = true;
    const happy = clamp(0.25 + 0.45 * wType + 0.35 * wLean);
    h.mouthSmile.scale.set(1.0 + 0.14 * happy, 0.82 + 0.20 * happy, 0.7);
    h.mouthSmile.position.y = 0.205 + 0.004 * happy;
  }

  // ---------- 소품 boil ----------
  h.refs.tuft.rotation.z = 0.20 * Math.sin(t * 3.0) + (h01(seed, stepIdx, 14) - 0.5) * 0.14 + 0.18 * wCheer * Math.sin(t * 8.5);
  h.refs.tuft.rotation.x = (h01(seed, stepIdx, 15) - 0.5) * 0.10;
  h.glasses.position.y = (h01(seed, stepIdx, 16) - 0.5) * 0.005 + 0.006 * wCheek;
  h.glasses.position.z = 0.004 * wCheek;
  h.refs.phones.rotation.z = (h01(seed, stepIdx, 17) - 0.5) * 0.012 + 0.01 * Math.sin(t * 2.0);

  // 루트 위치·회전 (루트는 main에서 배치하지만 yaw/boil은 여기서 보장)
  h.root.position.set(MAKER_POS[0] + (h01(seed, stepIdx, 18) - 0.5) * 0.006, MAKER_POS[1], MAKER_POS[2] + (h01(seed, stepIdx, 19) - 0.5) * 0.004);
  h.root.rotation.set(0, MAKER_YAW, 0);
}
