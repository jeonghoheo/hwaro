// src/character.js — "터미널 창" 클레이 마스코트 3인방 (루비·골디·민트)
import * as THREE from 'three/webgpu';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export function deform(geo, seed, amp, freq = 6.5) {
  geo.computeVertexNormals();
  const pos = geo.attributes.position, nor = geo.attributes.normal;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const n = Math.sin(x * freq + seed) * Math.cos(y * freq * 1.3 + seed * 2.1) * Math.sin(z * freq * 0.9 + seed * 0.7)
            + 0.45 * Math.sin(x * freq * 2.1 + seed * 3.0) * Math.sin(y * freq * 1.7 + seed) * Math.cos(z * freq * 2.3 + seed * 0.4);
    const d = n * amp;
    pos.setXYZ(i, x + nor.getX(i) * d, y + nor.getY(i) * d, z + nor.getZ(i) * d);
  }
  pos.needsUpdate = true;
  geo.computeVertexNormals();
  return geo;
}

export function rbox(w, h, d, seg, r) {
  return new RoundedBoxGeometry(w, h, d, seg, Math.min(r, Math.min(w, h, d) * 0.49));
}

export function mulberry(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// 펠트 보송털: 타원체 표면을 따라 짧은 원뿔 섬유를 심는다 (인스턴싱)
function addFuzz(parent, center, radii, count, mat, len, rad, seed, minY = 0.1) {
  const rng = mulberry(seed);
  const inst = new THREE.InstancedMesh(new THREE.ConeGeometry(1, 1, 4, 1, true), mat, count);
  const dummy = new THREE.Object3D();
  const up = new THREE.Vector3(0, 1, 0);
  let n = 0, guard = 0;
  while (n < count && guard < count * 30) {
    guard++;
    const u = rng() * 2 - 1, ph = rng() * Math.PI * 2;
    const s = Math.sqrt(Math.max(0, 1 - u * u));
    const dir = new THREE.Vector3(Math.cos(ph) * s, u, Math.sin(ph) * s);
    if (dir.y < minY) continue;
    const p = new THREE.Vector3(center.x + dir.x * radii.x, center.y + dir.y * radii.y, center.z + dir.z * radii.z);
    const nrm = new THREE.Vector3(dir.x / (radii.x * radii.x), dir.y / (radii.y * radii.y), dir.z / (radii.z * radii.z)).normalize();
    nrm.x += (rng() - 0.5) * 0.45; nrm.y += (rng() - 0.5) * 0.3; nrm.z += (rng() - 0.5) * 0.45; nrm.normalize();
    const L = len * (0.6 + rng() * 0.7), R = rad * (0.75 + rng() * 0.5);
    dummy.position.copy(p).addScaledVector(nrm, L * 0.3);
    dummy.quaternion.setFromUnitVectors(up, nrm);
    dummy.scale.set(R, L, R);
    dummy.updateMatrix(); inst.setMatrixAt(n, dummy.matrix); n++;
  }
  inst.count = n; inst.castShadow = false; inst.receiveShadow = false; inst.frustumCulled = false;
  parent.add(inst);
  return inst;
}

function addEdgeFuzz(parent, count, width, yEdge, z, mat, seed) {
  const rng = mulberry(seed);
  const inst = new THREE.InstancedMesh(new THREE.ConeGeometry(1, 1, 4, 1, true), mat, count);
  const dummy = new THREE.Object3D();
  const down = new THREE.Vector3(0, -1, 0);
  for (let i = 0; i < count; i++) {
    const x = (rng() - 0.5) * width;
    const dir = new THREE.Vector3((rng() - 0.5) * 1.1, -1, (rng() - 0.2) * 0.9).normalize();
    const L = 0.02 + rng() * 0.018, R = 0.0045 + rng() * 0.003;
    dummy.position.set(x, yEdge - 0.005, z + (rng() - 0.5) * 0.03).addScaledVector(dir, L * 0.35);
    dummy.quaternion.setFromUnitVectors(down, dir);
    dummy.scale.set(R, L, R);
    dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix);
  }
  inst.castShadow = false; inst.receiveShadow = false; inst.frustumCulled = false;
  parent.add(inst);
}

export function mesh(geo, mat, parent, pos = [0, 0, 0], rot = [0, 0, 0], scl = [1, 1, 1]) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(...pos); m.rotation.set(...rot); m.scale.set(...scl);
  m.castShadow = true; m.receiveShadow = true;
  parent.add(m);
  return m;
}

function makeStripeTex() {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  g.fillStyle = '#ff7668'; g.fillRect(0, 0, 128, 128);
  g.fillStyle = '#fff0db';
  for (let i = -128; i < 256; i += 32) {
    g.beginPath(); g.moveTo(i, 0); g.lineTo(i + 16, 0); g.lineTo(i + 16 + 128, 128); g.lineTo(i + 128, 128); g.closePath(); g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(2, 1);
  return t;
}

export function createMascot(mats, cfg) {
  const { seed = 1, body = '#ef5a43', cheeks = '#ff8d7a', hat = null } = cfg;
  const root = new THREE.Group(); root.name = cfg.name || 'mascot';
  const upper = new THREE.Group(); root.add(upper);

  const bodyMat = mats.clay(body, { repeat: [1.9, 1.9], normalScale: 1.05, roughness: 0.62, clearcoat: 0.10 });
  const bodyMesh = mesh(deform(rbox(0.64, 0.58, 0.40, 8, 0.13), seed, 0.010, 6.2), bodyMat, upper, [0, 0.53, 0]);

  // v3.3: 크림색 베젤 프레임 + 어두운 스크린 페이스 패널 (더 두툼한 클레이 바디·3D 얼굴)
  const bezelMat = mats.clay('#fbf0dc', { repeat: [1.4, 1.4], normalScale: 0.55, roughness: 0.6 });
  mesh(rbox(0.528, 0.378, 0.05, 6, 0.03), bezelMat, upper, [0, 0.468, 0.178]);
  const panelMat = mats.clay('#141c2e', { repeat: [1.5, 1.5], normalScale: 0.4, roughness: 0.22, clearcoat: 0.72, clearcoatRoughness: 0.16 });
  mesh(rbox(0.462, 0.312, 0.05, 5, 0.024), panelMat, upper, [0, 0.468, 0.192]);

  // 눈 (광택 검정 구슬 + 흰 하이라이트)
  const eyeMat = new THREE.MeshPhysicalNodeMaterial({ color: '#07090f', roughness: 0.06, clearcoat: 1.0, clearcoatRoughness: 0.04 });
  const hlMat = mats.glow(1.0, 0.98, 0.92);
  const eyes = [], highlights = [];
  for (const sx of [-1, 1]) {
    const e = mesh(new THREE.SphereGeometry(0.060, 24, 18), eyeMat, upper, [sx * 0.100, 0.512, 0.216], [0, 0, 0], [1, 1.08, 0.62]);
    eyes.push(e);
    const h = mesh(new THREE.SphereGeometry(0.0185, 12, 10), hlMat, upper, [sx * 0.100 - 0.019, 0.535, 0.251], [0, 0, 0], [1, 1, 1]);
    h.castShadow = false; h.receiveShadow = false; highlights.push(h);
  }

  // 흰 눈썹 (도톰한 클레이)
  const browMat = mats.clay('#fff5e4', { repeat: [1, 1], normalScale: 0.45, roughness: 0.58 });
  const brows = [
    mesh(deform(rbox(0.162, 0.056, 0.05, 5, 0.024), seed + 11, 0.004), browMat, upper, [-0.102, 0.634, 0.214], [0, 0, -0.16]),
    mesh(deform(rbox(0.162, 0.056, 0.05, 5, 0.024), seed + 13, 0.004), browMat, upper, [0.102, 0.634, 0.214], [0, 0, 0.16]),
  ];

  // 작은 클레이 버튼 코
  mesh(deform(new THREE.SphereGeometry(0.031, 18, 14), seed + 15, 0.002, 9), bodyMat, upper, [0, 0.452, 0.214], [0, 0, 0], [1.0, 0.86, 0.68]);

  // 입 (웃음 아크) — TorusGeometry θ=π 회전
  const mouthMat = mats.clay('#fff5e4', { repeat: [1, 1], normalScale: 0.3, roughness: 0.55 });
  const mouth = mesh(new THREE.TorusGeometry(0.048, 0.016, 8, 24, Math.PI), mouthMat, upper, [0, 0.404, 0.218], [0, 0, Math.PI], [1, 0.84, 0.72]);
  const mouthBaseScale = mouth.scale.clone();

  // 발그레 볼
  const cheekMat = mats.clay(cheeks, { repeat: [1, 1], normalScale: 0.3, roughness: 0.65 });
  const cheeksArr = [];
  for (const sx of [-1, 1]) {
    cheeksArr.push(mesh(new THREE.SphereGeometry(0.035, 16, 12), cheekMat, upper, [sx * 0.168, 0.410, 0.209], [0, 0, 0], [1, 0.72, 0.34]));
  }

  // 터미널 신호등 점 3개 (빨강·노랑·초록)
  const beads = [];
  const beadSpec = [['#ff5546', -0.205], ['#ffc53d', -0.09], ['#3fc77a', 0.025]];
  beadSpec.forEach(([col, bx], i) => {
    const bm = mats.clay(col, { repeat: [0.5, 0.5], normalScale: 0.25, roughness: 0.30, clearcoat: 0.5 });
    const b = mesh(new THREE.SphereGeometry(0.046, 20, 16), bm, upper, [bx, 0.746, 0.200], [0, 0, 0], [1, 1, 1]);
    beads.push(b);
  });

  // 팔 (어깨 피벗 + 두툼한 미튼 + 엄지)
  const mittMat = mats.clay('#fff1dc', { repeat: [1, 1], normalScale: 0.45, roughness: 0.58 });
  function makeArm(side) {
    const g = new THREE.Group();
    g.position.set(side * 0.348, 0.575, 0.0);
    upper.add(g);
    mesh(deform(new THREE.CapsuleGeometry(0.064, 0.15, 8, 14), seed + 21 + side, 0.004, 9), bodyMat, g, [0, -0.118, 0]);
    mesh(deform(new THREE.SphereGeometry(0.084, 18, 14), seed + 31 + side, 0.004, 9), mittMat, g, [0, -0.276, 0.0], [0, 0, 0], [1, 0.96, 1.05]);
    mesh(deform(new THREE.SphereGeometry(0.040, 14, 12), seed + 33 + side, 0.003, 9), mittMat, g, [-side * 0.048, -0.258, 0.052], [0, 0, 0], [1, 1, 1.1]);
    g.rotation.z = side * 0.30;
    return g;
  }
  const armR = makeArm(1), armL = makeArm(-1);

  // 다리 (엉덩이 피벗 + 크림색 클레이 슈즈)
  const shoeMat = mats.clay('#fff1dc', { repeat: [1, 1], normalScale: 0.45, roughness: 0.58 });
  function makeLeg(side) {
    const g = new THREE.Group();
    g.position.set(side * 0.178, 0.25, 0.0);
    root.add(g);
    mesh(new THREE.CylinderGeometry(0.072, 0.080, 0.15, 16), bodyMat, g, [0, -0.075, 0]);
    mesh(deform(rbox(0.205, 0.115, 0.30, 6, 0.056), seed + 41 + side, 0.004, 8), shoeMat, g, [0, -0.194, 0.055]);
    return g;
  }
  const legR = makeLeg(1), legL = makeLeg(-1);

  // 액세서리
  const refs = { hat: null, tail: null, glasses: null };
  if (hat === 'beret') {
    const hg = new THREE.Group();
    hg.position.set(0.03, 0.795, 0.0); hg.rotation.set(-0.10, 0, -0.24);
    upper.add(hg);
    const redFelt = mats.felt('#b6242e', { repeat: [3, 3] });
    mesh(deform(new THREE.SphereGeometry(0.32, 36, 24), seed + 51, 0.008, 7), redFelt, hg, [0.055, 0.075, 0], [0, 0, 0], [1.04, 0.36, 1.0]);
    const bandMat = mats.felt('#8c1a22', { repeat: [3, 2] });
    mesh(new THREE.TorusGeometry(0.25, 0.05, 12, 40), bandMat, hg, [0, 0.005, 0], [Math.PI / 2, 0, 0], [1, 0.96, 1]);
    mesh(new THREE.TorusGeometry(0.292, 0.018, 10, 44), mats.glitter({ repeat: [5, 1] }), hg, [0, 0.03, 0], [Math.PI / 2, 0, 0], [1, 0.96, 1]);
    mesh(new THREE.CylinderGeometry(0.016, 0.022, 0.075, 10), bandMat, hg, [0.085, 0.2, 0], [0, 0, 0.2]);
    const fuzzRed = new THREE.MeshStandardNodeMaterial({ color: '#c93b46', roughness: 1.0 });
    addFuzz(hg, new THREE.Vector3(0.055, 0.075, 0), new THREE.Vector3(0.333, 0.115, 0.32), 480, fuzzRed, 0.027, 0.0048, seed + 101, 0.02);
    refs.hat = hg;
  }
  if (hat === 'glasses') {
    const gg = new THREE.Group(); upper.add(gg);
    const brass = new THREE.MeshStandardNodeMaterial({ color: '#c5914b', metalness: 0.75, roughness: 0.28 });
    for (const sx of [-1, 1]) {
      mesh(new THREE.TorusGeometry(0.078, 0.0145, 10, 30), brass, gg, [sx * 0.10, 0.503, 0.243]);
      mesh(new THREE.BoxGeometry(0.015, 0.015, 0.13), brass, gg, [sx * 0.182, 0.512, 0.18]);
    }
    mesh(new THREE.BoxGeometry(0.062, 0.015, 0.015), brass, gg, [0, 0.512, 0.243]);
    refs.glasses = gg;
    // 목도리 (청록 펠트 + 크림 줄무늬 꼬리)
    const scarfMat = mats.felt('#1f8a80', { repeat: [4, 2] });
    mesh(new THREE.TorusGeometry(0.322, 0.064, 12, 44), scarfMat, upper, [0, 0.285, 0], [Math.PI / 2, 0, 0], [1, 0.62, 1]);
    const tail = new THREE.Group();
    tail.position.set(-0.165, 0.15, 0.202); tail.rotation.z = 0.14;
    upper.add(tail);
    mesh(deform(rbox(0.118, 0.285, 0.055, 5, 0.026), seed + 61, 0.004), scarfMat, tail, [0, 0, 0]);
    const stripeMat = mats.felt('#f6e7c8', { repeat: [2, 2] });
    mesh(rbox(0.122, 0.034, 0.06, 3, 0.012), stripeMat, tail, [0, -0.055, 0.0]);
    mesh(rbox(0.122, 0.03, 0.06, 3, 0.012), stripeMat, tail, [0, 0.02, 0.0]);
    const fuzzTeal = new THREE.MeshStandardNodeMaterial({ color: '#2f998f', roughness: 1.0 });
    addEdgeFuzz(tail, 14, 0.11, -0.142, 0.0, fuzzTeal, seed + 111);
    addFuzz(upper, new THREE.Vector3(0, 0.285, 0), new THREE.Vector3(0.326, 0.205, 0.07), 130, fuzzTeal, 0.022, 0.0045, seed + 112, 0.05);
    refs.tail = tail;
  }
  if (hat === 'party') {
    const hg = new THREE.Group();
    hg.position.set(-0.045, 0.80, 0.0); hg.rotation.set(-0.06, 0, 0.15);
    upper.add(hg);
    const stripeMat = new THREE.MeshStandardNodeMaterial({ map: makeStripeTex(), roughness: 0.62, metalness: 0 });
    mesh(new THREE.ConeGeometry(0.195, 0.36, 36), stripeMat, hg, [0, 0.18, 0]);
    const creamFelt = mats.felt('#fff0da', { repeat: [3, 3] });
    mesh(new THREE.TorusGeometry(0.198, 0.032, 10, 36), creamFelt, hg, [0, 0.02, 0], [Math.PI / 2, 0, 0]);
    mesh(deform(new THREE.SphereGeometry(0.074, 22, 16), seed + 71, 0.006, 10), creamFelt, hg, [0, 0.365, 0]);
    const fuzzCream = new THREE.MeshStandardNodeMaterial({ color: '#fff4de', roughness: 1.0 });
    addFuzz(hg, new THREE.Vector3(0, 0.365, 0), new THREE.Vector3(0.076, 0.076, 0.076), 140, fuzzCream, 0.023, 0.0045, seed + 103, -0.2);
    refs.hat = hg;
  }
  if (cfg.bowtie) {
    const goldFelt = mats.felt('#f3b645', { repeat: [2, 2] });
    const bg = new THREE.Group(); bg.position.set(0, 0.298, 0.205); upper.add(bg);
    mesh(deform(rbox(0.118, 0.098, 0.055, 5, 0.027), seed + 81, 0.004), goldFelt, bg, [-0.072, 0, 0], [0, 0, -0.3]);
    mesh(deform(rbox(0.118, 0.098, 0.055, 5, 0.027), seed + 83, 0.004), goldFelt, bg, [0.072, 0, 0], [0, 0, 0.3]);
    mesh(new THREE.SphereGeometry(0.04, 18, 14), goldFelt, bg, [0, 0, 0.012], [0, 0, 0], [1, 1, 0.85]);
    refs.bowtie = bg;
  }

  if (cfg.key) {
    const kg = new THREE.Group(); kg.position.set(0, 0.55, -0.19); upper.add(kg);
    const brass = new THREE.MeshStandardNodeMaterial({ color: '#e0ae5e', metalness: 0.85, roughness: 0.24 });
    mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.14, 12), brass, kg, [0, 0, -0.06], [Math.PI / 2, 0, 0]);
    const stem2 = mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.1, 10), brass, kg, [0, 0, -0.13], [0, 0, Math.PI / 2]);
    mesh(new THREE.TorusGeometry(0.06, 0.02, 10, 22), brass, kg, [0.085, 0.02, -0.135]);
    mesh(new THREE.TorusGeometry(0.06, 0.02, 10, 22), brass, kg, [-0.085, -0.02, -0.135]);
    refs.key = kg;
  }

  root.traverse((o) => { if (o.isMesh && o.material !== hlMat) { o.castShadow = true; o.receiveShadow = true; } });

  return { root, upper, bodyMesh, eyes, highlights, brows, mouth, mouthBaseScale, cheeks: cheeksArr, beads, armR, armL, legR, legL, refs, cfg, baseScale: cfg.baseScale ?? 1 };
}

export function createCast(mats) {
  const ruby = createMascot(mats, { name: 'ruby', seed: 3.1, body: '#ff5a3c', cheeks: '#ff9a86', hat: 'beret', bowtie: true, key: true, baseScale: 1.07 });
  const goldie = createMascot(mats, { name: 'goldie', seed: 7.4, body: '#ffc13d', cheeks: '#ff9e6b', hat: 'glasses', baseScale: 1.02 });
  const mint = createMascot(mats, { name: 'mint', seed: 12.9, body: '#36d0a0', cheeks: '#ff8f8f', hat: 'party', baseScale: 0.95 });
  return [ruby, goldie, mint];
}
