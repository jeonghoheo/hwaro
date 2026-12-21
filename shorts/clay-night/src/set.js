// src/set.js — 밤의 책상 디오라마: 벽·창문·책상·노트북·스탠드·머그·책·화분·전구·먼지·컨페티
import * as THREE from 'three/webgpu';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const TAU = Math.PI * 2;

export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function canvasTex(w, h, draw, { srgb = true } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = 8;
  return t;
}

function roundRect(g, x, y, w, h, r) {
  g.beginPath();
  g.moveTo(x + r, y); g.lineTo(x + w - r, y); g.quadraticCurveTo(x + w, y, x + w, y + r);
  g.lineTo(x + w, y + h - r); g.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  g.lineTo(x + r, y + h); g.quadraticCurveTo(x, y + h, x, y + h - r);
  g.lineTo(x, y + r); g.quadraticCurveTo(x, y, x + r, y); g.closePath();
}

function rbox(w, h, d, seg, r) {
  return new RoundedBoxGeometry(w, h, d, seg, Math.min(r, Math.min(w, h, d) * 0.49));
}

function snow(i, r) { return (Math.sin(i * 127.1 + 7.3) * 43758.5453) % 1; }
const frac = (x) => x - Math.floor(x);
function rnd(i, salt = 0) { return frac(Math.abs(Math.sin(i * 127.1 + salt * 311.7 + 7.3) * 43758.5453)); }

function makeSoftTex() {
  return canvasTex(128, 128, (g) => {
    const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.55)');
    gr.addColorStop(0.7, 'rgba(255,255,255,0.14)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
  });
}

function makeWindowNightCanvas() {
  return canvasTex(768, 1024, (g, w, h) => {
    const sky = g.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, '#070d26'); sky.addColorStop(0.45, '#16234e'); sky.addColorStop(0.72, '#3a3f7c'); sky.addColorStop(1, '#6d5a8f');
    g.fillStyle = sky; g.fillRect(0, 0, w, h);
    // 별
    for (let i = 0; i < 170; i++) {
      const x = rnd(i, 1) * w, y = rnd(i, 2) * h * 0.68, s = 0.8 + rnd(i, 3) * 2.6;
      const a = 0.35 + rnd(i, 4) * 0.65;
      g.fillStyle = 'rgba(255,244,214,' + a + ')';
      g.beginPath(); g.arc(x, y, s, 0, Math.PI * 2); g.fill();
      if (i % 13 === 0) { g.strokeStyle = 'rgba(255,244,214,0.55)'; g.lineWidth = 1.4; g.beginPath(); g.moveTo(x - s * 3.5, y); g.lineTo(x + s * 3.5, y); g.moveTo(x, y - s * 3.5); g.lineTo(x, y + s * 3.5); g.stroke(); }
    }
    // 달 + 달 무리
    const mx = w * 0.56, my = h * 0.30, mr = w * 0.16;
    const halo = g.createRadialGradient(mx, my, mr * 0.6, mx, my, mr * 3.4);
    halo.addColorStop(0, 'rgba(255,225,160,0.55)'); halo.addColorStop(0.4, 'rgba(255,220,150,0.16)'); halo.addColorStop(1, 'rgba(255,220,150,0)');
    g.fillStyle = halo; g.beginPath(); g.arc(mx, my, mr * 3.4, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#ffe9b0'; g.beginPath(); g.arc(mx, my, mr, 0, Math.PI * 2); g.fill();
    g.fillStyle = 'rgba(225,190,120,0.42)';
    [[-0.35, -0.2, 0.22], [0.25, 0.22, 0.3], [-0.1, 0.42, 0.16], [0.42, -0.32, 0.14], [-0.52, 0.24, 0.11]].forEach(([dx, dy, rr]) => { g.beginPath(); g.arc(mx + dx * mr, my + dy * mr, rr * mr, 0, Math.PI * 2); g.fill(); });
    // 구름 띠
    for (let i = 0; i < 9; i++) {
      const cx = rnd(i, 10) * w, cy = h * (0.42 + rnd(i, 11) * 0.16), cw = 110 + rnd(i, 12) * 160;
      const cg = g.createRadialGradient(cx, cy, 4, cx, cy, cw);
      cg.addColorStop(0, 'rgba(160,170,220,0.20)'); cg.addColorStop(1, 'rgba(160,170,220,0)');
      g.fillStyle = cg; g.beginPath(); g.ellipse(cx, cy, cw, cw * 0.26, 0, 0, Math.PI * 2); g.fill();
    }
    // 눈 덮인 언덕과 지붕들
    g.fillStyle = '#242c58'; g.beginPath(); g.moveTo(0, h * 0.80);
    for (let x = 0; x <= w; x += 24) g.lineTo(x, h * 0.76 + Math.sin(x * 0.012 + 1.1) * 26 + Math.sin(x * 0.031) * 9);
    g.lineTo(w, h); g.lineTo(0, h); g.closePath(); g.fill();
    for (let i = 0; i < 6; i++) {
      const bx = 40 + i * 122 + rnd(i, 20) * 30, bw = 92 + rnd(i, 21) * 34, bh = 70 + rnd(i, 22) * 70, by = h * 0.845 - bh * 0.35 + rnd(i, 23) * 16;
      g.fillStyle = i % 2 ? '#1f2750' : '#283262'; g.fillRect(bx, by, bw, bh + 120);
      g.fillStyle = '#2b3466'; g.beginPath(); g.moveTo(bx - 14, by); g.lineTo(bx + bw / 2, by - 46 - rnd(i, 24) * 20); g.lineTo(bx + bw + 14, by); g.closePath(); g.fill();
      g.fillStyle = '#dfe7ff'; g.beginPath(); g.moveTo(bx - 14, by); g.lineTo(bx + bw / 2, by - 46 - rnd(i, 24) * 20); g.lineTo(bx + bw + 14, by); g.lineTo(bx + bw + 2, by + 8); g.lineTo(bx + bw / 2, by - 30); g.lineTo(bx - 2, by + 8); g.closePath(); g.fill();
      g.fillStyle = '#ffcb6b'; g.fillRect(bx + bw * 0.28, by + 24, 18, 22); g.fillRect(bx + bw * 0.62, by + 24, 18, 22);
      g.fillStyle = 'rgba(255,203,107,0.28)'; g.fillRect(bx + bw * 0.2, by + 16, 40, 40); g.fillRect(bx + bw * 0.54, by + 16, 40, 40);
    }
    // 소나무
    g.fillStyle = '#15233d';
    for (let k = 0; k < 4; k++) { const ty = h * 0.70 + k * 34, hw = 38 + k * 22; g.beginPath(); g.moveTo(w * 0.16, ty - 34); g.lineTo(w * 0.16 + hw, ty + 44); g.lineTo(w * 0.16 - hw, ty + 44); g.closePath(); g.fill(); }
    g.fillStyle = 'rgba(225,235,255,0.8)';
    for (let k = 0; k < 4; k++) { const ty = h * 0.70 + k * 34, hw = 38 + k * 22; g.beginPath(); g.moveTo(w * 0.16, ty - 34); g.lineTo(w * 0.16 + hw * 0.55, ty + 12); g.lineTo(w * 0.16 + hw * 0.2, ty + 4); g.lineTo(w * 0.16 - hw * 0.1, ty + 16); g.lineTo(w * 0.16 - hw * 0.45, ty + 10); g.closePath(); g.fill(); }
    // 아래쪽 어둠
    const bot = g.createLinearGradient(0, h * 0.86, 0, h); bot.addColorStop(0, 'rgba(10,14,34,0)'); bot.addColorStop(1, 'rgba(10,14,34,0.85)');
    g.fillStyle = bot; g.fillRect(0, h * 0.82, w, h * 0.18);
  });
}

function makeScreenCanvas() {
  // v3.3: 실제 터미널 UI 느낌 — 짙은 남색 바탕, 낮은 채도의 또렷한 모노스페이스, 장식 문구 제거
  return canvasTex(1024, 600, (g, w, h) => {
    const bg = g.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#070b17'); bg.addColorStop(0.55, '#0a1022'); bg.addColorStop(1, '#0d1024');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(120,150,220,0.05)';
    for (let y = 0; y < h; y += 4) g.fillRect(0, y, w, 1);
    g.fillStyle = 'rgba(130,160,230,0.08)';
    for (let y = 86; y < h - 54; y += 22) for (let x = 26; x < w; x += 22) g.fillRect(x, y, 1.6, 1.6);
    // 상단 타이틀 바
    g.fillStyle = '#0e162c'; g.fillRect(0, 0, w, 54);
    g.fillStyle = 'rgba(160,190,255,0.14)'; g.fillRect(0, 53, w, 1.5);
    ['#ff5f57', '#febc2e', '#28c840'].forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(38 + i * 30, 27, 9.5, 0, 7); g.fill(); });
    g.fillStyle = '#c7d6f2'; g.textAlign = 'left'; g.textBaseline = 'middle'; g.font = '600 23px "SF Mono", Menlo, monospace';
    g.fillText('hwaro — clay night', 136, 28);
    g.fillStyle = '#5c719c'; g.font = '500 18px "SF Mono", Menlo, monospace'; g.textAlign = 'right'; g.fillText('12 fps · on twos · seed 20261220', w - 28, 28); g.textAlign = 'left';
    // 좌측 프롬프트
    g.font = '500 20px "SF Mono", Menlo, monospace';
    g.fillStyle = '#5f7fb4'; g.fillText('$', 44, 96);
    g.fillStyle = '#bcd0f2'; g.fillText('hwaro run clay-night', 68, 96);
    g.fillStyle = '#3f5580'; g.font = '500 17px "SF Mono", Menlo, monospace';
    g.fillText('tokens loaded: 18 / 60', 68, 126);
    // 화면 속 나무 선반 3단 (3D 토큰이 여기에 올라간다: 캔버스 y 286/384/482)
    const shelfY = [286, 384, 482];
    shelfY.forEach((sy, i) => {
      const grd = g.createLinearGradient(0, sy, 0, sy + 20);
      grd.addColorStop(0, '#f0c584'); grd.addColorStop(0.4, '#d59a58'); grd.addColorStop(1, '#7a4a24');
      g.fillStyle = 'rgba(0,0,0,0.45)'; roundRect(g, 150, sy + 9, 724, 22, 9); g.fill();
      g.fillStyle = grd; roundRect(g, 144, sy, 730, 20, 9); g.fill();
      g.fillStyle = 'rgba(255,240,210,0.5)'; roundRect(g, 158, sy + 2.5, 702, 3, 1.5); g.fill();
      g.fillStyle = '#6f88ba'; g.font = '600 16px "SF Mono", Menlo, monospace';
      g.fillText('0' + (i + 1), 44, sy - 26);
      g.fillStyle = '#3f5580'; g.fillText(['shelf.a', 'shelf.b', 'shelf.c'][i], 74, sy - 26);
    });
    // 하단 상태바
    g.fillStyle = '#0c1428'; g.fillRect(0, h - 48, w, 48);
    g.fillStyle = 'rgba(160,190,255,0.12)'; g.fillRect(0, h - 48, w, 1.5);
    g.fillStyle = '#28c840'; g.beginPath(); g.arc(40, h - 24, 7, 0, 7); g.fill();
    g.fillStyle = '#b8c9e8'; g.font = '500 20px "SF Mono", Menlo, monospace';
    g.fillText('tokens ready', 58, h - 23);
    g.fillStyle = '#5f7fb4'; g.fillText('·  press ENTER', 198, h - 23);
    g.fillStyle = '#8fb6ff'; g.fillText('▌', 396, h - 23);
    g.fillStyle = 'rgba(255,150,110,0.18)'; roundRect(g, w - 132, h - 38, 98, 28, 14); g.fill();
    g.fillStyle = '#ff9a82'; g.font = '700 17px "SF Mono", Menlo, monospace'; g.textAlign = 'center'; g.fillText('ENTER', w - 83, h - 23); g.textAlign = 'left';
  });
}

function makePosterCanvas() {
  return canvasTex(512, 560, (g, w, h) => {
    g.fillStyle = '#f1e4c9'; g.fillRect(0, 0, w, h);
    g.strokeStyle = '#c9b58f'; g.lineWidth = 14; g.strokeRect(18, 18, w - 36, h - 36);
    // 별 장식
    const star = (cx, cy, r, col) => {
      g.fillStyle = col; g.beginPath();
      for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * 0.45 : r; g.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
      g.closePath(); g.fill();
    };
    star(76, 96, 22, '#e5a33a'); star(438, 122, 16, '#d9534a'); star(420, 290, 12, '#3a9c8a'); star(88, 300, 13, '#d9534a');
    g.fillStyle = '#243247'; g.textAlign = 'center';
    g.font = '800 64px "Avenir Next", "Helvetica Neue", sans-serif'; g.fillText('CLAY NIGHT', w / 2, 130);
    g.fillStyle = '#b4553f'; g.font = '700 25px "SF Mono", Menlo, monospace'; g.fillText('a hwaro 10-second short', w / 2, 172);
    // 마스코트 낙서 3
    const cols = ['#ef5a43', '#f5b63f', '#3fc096'];
    cols.forEach((c, i) => {
      const cx = 128 + i * 128, cy = 318;
      g.fillStyle = c; roundRect(g, cx - 46, cy - 46, 92, 82, 18); g.fill();
      g.fillStyle = '#182136'; roundRect(g, cx - 33, cy - 30, 66, 42, 9); g.fill();
      g.fillStyle = '#fff5e4'; roundRect(g, cx - 25, cy - 21, 18, 7, 3); g.fill(); roundRect(g, cx + 7, cy - 21, 18, 7, 3); g.fill();
      g.fillStyle = '#07090f'; g.beginPath(); g.arc(cx - 14, cy - 2, 7, 0, 7); g.arc(cx + 14, cy - 2, 7, 0, 7); g.fill();
      g.fillStyle = c; g.beginPath(); g.arc(cx - 12, cy - 54, 6, 0, 7); g.arc(cx, cy - 54, 6, 0, 7); g.arc(cx + 12, cy - 54, 6, 0, 7); g.fill();
    });
    g.fillStyle = '#243247'; g.font = '700 28px "Avenir Next", "Helvetica Neue", sans-serif'; g.fillText('three tiny windows, one cozy night', w / 2, 448);
    g.fillStyle = '#7b6a52'; g.font = '600 22px "SF Mono", Menlo, monospace'; g.fillText('ruby  ·  goldie  ·  mint', w / 2, 488);
  });
}

function makeDoodleCanvas() {
  return canvasTex(512, 640, (g, w, h) => {
    g.fillStyle = '#f4ead6'; g.fillRect(0, 0, w, h);
    g.strokeStyle = 'rgba(120,130,160,0.18)'; g.lineWidth = 2;
    for (let y = 60; y < h; y += 44) { g.beginPath(); g.moveTo(28, y); g.lineTo(w - 28, y); g.stroke(); }
    g.fillStyle = '#33435e'; g.font = '700 30px "Avenir Next", sans-serif'; g.fillText('clay night — shots', 40, 62);
    const panels = [[40, 96, 196, 132], [276, 96, 196, 132], [40, 262, 196, 132], [276, 262, 196, 132]];
    panels.forEach(([x, y, pw, ph], i) => {
      g.strokeStyle = '#41506b'; g.lineWidth = 4; roundRect(g, x, y, pw, ph, 10); g.stroke();
      g.fillStyle = ['#ef5a43', '#f5b63f', '#3fc096', '#8a6bd1'][i];
      g.beginPath(); g.arc(x + 44, y + ph / 2 + 6, 24, 0, 7); g.fill();
      g.fillStyle = '#1c2740'; roundRect(g, x + 34, y + ph / 2 - 8, 20, 14, 4); g.fill();
      g.fillStyle = '#33435e'; g.font = '600 20px "SF Mono", monospace'; g.fillText('0' + (i + 1), x + pw - 52, y + 28);
    });
    g.strokeStyle = '#d9534a'; g.lineWidth = 5; g.beginPath(); g.moveTo(236, 130); g.lineTo(272, 150); g.lineTo(244, 160); g.stroke();
    g.fillStyle = '#33435e'; g.font = '700 26px "Avenir Next", sans-serif'; g.fillText('pop!  march!  pose!  (on twos)', 40, 450);
    // 작은 별 낙서
    for (let i = 0; i < 6; i++) {
      const cx = 70 + i * 70, cy = 506 + (i % 2) * 22, r = 12;
      g.fillStyle = ['#e5a33a', '#d9534a', '#3a9c8a'][i % 3]; g.beginPath();
      for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + k * Math.PI / 5, rr = k % 2 ? r * 0.45 : r; g.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr); }
      g.closePath(); g.fill();
    }
    g.fillStyle = '#7b6a52'; g.font = 'italic 600 24px "Avenir Next", sans-serif'; g.fillText('keep it tiny. keep it warm.', 44, 600);
  });
}

export function buildSet(mats, assets = {}) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#060a16');
  scene.fog = new THREE.FogExp2('#091022', 0.022);

  const set = { scene, lights: {}, bulbs: [], steam: [], dust: [], mats };

  // ---------- 벽 (창문 개구부를 비워 두어 달빛이 실제로 통과한다) ----------
  const WX0 = 1.62, WX1 = 3.86, WY0 = 1.30, WY1 = 3.74;
  const WZ = -2.85; // 벽 앞면
  const wallMat = mats.clay('#1c3348', { repeat: [7, 7], normalScale: 0.35, roughness: 0.95, clearcoat: 0.0 });
  const addWall = (w, h, cx, cy, d = 0.3, cz = WZ - 0.15) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), wallMat);
    m.position.set(cx, cy, cz); m.castShadow = true; m.receiveShadow = true; scene.add(m); return m;
  };
  addWall(13, 2.7, 0, WY0 - 1.35, 0.3); // 아래 (y -1.35..WY0)
  addWall(13, 3.0, 0, WY1 + 1.5, 0.3); // 위
  addWall(WX0 + 6.5, WY1 - WY0, (WX0 - 6.5) / 2, (WY0 + WY1) / 2, 0.3); // 왼쪽
  addWall(6.5 - WX1, WY1 - WY0, (WX1 + 6.5) / 2, (WY0 + WY1) / 2, 0.3); // 오른쪽

  // 벽 몰딩
  const trimMat = mats.wood({ repeat: [2, 0.3], roughness: 0.6, color: '#e6d2b0', normalScale: 0.3 });
  const rail = new THREE.Mesh(rbox(13, 0.09, 0.07, 3, 0.03), trimMat);
  rail.position.set(0, 1.12, WZ + 0.035); rail.receiveShadow = true; scene.add(rail);

  // ---------- 창문 ----------
  const frameMat = mats.wood({ repeat: [1, 1], color: '#f0dfc2', roughness: 0.55, normalScale: 0.35 });
  const winW = WX1 - WX0, winH = WY1 - WY0, winCX = (WX0 + WX1) / 2, winCY = (WY0 + WY1) / 2;
  const addFrame = (w, h, cx, cy) => { const m = new THREE.Mesh(rbox(w, h, 0.18, 3, 0.035), frameMat); m.position.set(cx, cy, WZ + 0.02); m.castShadow = true; m.receiveShadow = true; scene.add(m); };
  addFrame(0.15, winH + 0.15, WX0, winCY); addFrame(0.15, winH + 0.15, WX1, winCY);
  addFrame(winW + 0.15, 0.15, winCX, WY0); addFrame(winW + 0.15, 0.15, winCX, WY1);
  addFrame(0.065, winH, winCX, winCY); addFrame(winW, 0.065, winCX, winCY);
  const sill = new THREE.Mesh(rbox(winW + 0.42, 0.11, 0.62, 4, 0.04), frameMat);
  sill.position.set(winCX, WY0 - 0.1, WZ + 0.2); sill.castShadow = true; sill.receiveShadow = true; scene.add(sill);

  // ---------- 커튼 + 커튼봉 (창 옆 깊이감·차가운 밤색 대비) ----------
  {
    const rodMat = mats.wood({ repeat: [2, 0.3], color: '#d9b88d', roughness: 0.55, normalScale: 0.3 });
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 3.35, 16), rodMat);
    rod.rotation.z = Math.PI / 2; rod.position.set(2.78, 3.90, WZ + 0.26); rod.castShadow = true; scene.add(rod);
    for (const sx of [-1, 1]) {
      const fin = new THREE.Mesh(new THREE.SphereGeometry(0.085, 16, 12), mats.clay('#c69a57', { repeat: [1, 1], roughness: 0.35, metalness: 0.2 }));
      fin.position.set(2.78 + sx * 1.70, 3.90, WZ + 0.26); scene.add(fin);
    }
    const curtA = mats.felt('#163b4d', { repeat: [2, 3], normalScale: 1.15, sheen: 0.32, sheenMix: 0.10 });
    const curtB = mats.felt('#102f40', { repeat: [2, 3], normalScale: 1.15, sheen: 0.32, sheenMix: 0.08 });
    const addCurtain = (x0, dir) => {
      for (let i = 0; i < 8; i++) {
        const x = x0 + dir * i * 0.088;
        const len = 2.64 - Math.abs(i - 3.5) * 0.035;
        const fold = new THREE.Mesh(new THREE.CapsuleGeometry(0.070 - 0.005 * (i % 2), len, 8, 16), i % 2 ? curtA : curtB);
        fold.position.set(x, 2.585, WZ + 0.32 + (i % 2) * 0.036); // v3.3: 커튼 하단이 창틀 상면(1.255)에 닿도록 +2.5cm
        fold.scale.set(1.0, 1.0, 0.86);
        fold.castShadow = true; fold.receiveShadow = true;
        fold.rotation.z = (i - 3.5) * 0.009 * dir;
        scene.add(fold);
      }
      for (let i = 0; i < 8; i++) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.070, 0.015, 8, 18), mats.clay('#c69a57', { repeat: [1, 1], roughness: 0.4, metalness: 0.15 }));
        ring.position.set(x0 + dir * i * 0.088, 3.885, WZ + 0.29); ring.rotation.y = Math.PI / 2; scene.add(ring);
      }
    };
    addCurtain(1.30, 1);    // 왼쪽 커튼: x 1.30..1.92
    addCurtain(4.18, -1);   // 오른쪽 커튼: x 4.18..3.56
  }

  // 창밖 밤 풍경 (SDXL 스틸이 있으면 사용, 없으면 절차 캔버스)
  const nightTex = assets.windowNight || makeWindowNightCanvas();
  if (!assets.windowNight) {
    nightTex.wrapS = nightTex.wrapT = THREE.ClampToEdgeWrapping;
  } else {
    nightTex.colorSpace = THREE.SRGBColorSpace;
    nightTex.wrapS = nightTex.wrapT = THREE.ClampToEdgeWrapping;
  }
  const nightMat = new THREE.MeshBasicNodeMaterial({ map: nightTex });
  // 표시 영역(aspect 0.918)에 맞춰 cover-crop
  const imgAspect = (nightTex.image?.width || 768) / (nightTex.image?.height || 1024);
  const viewAspect = winW / winH;
  if (imgAspect < viewAspect) {
    const sy = imgAspect / viewAspect; nightTex.repeat.set(1, sy); nightTex.offset.set(0, (1 - sy) * 0.42);
  } else {
    const sx = viewAspect / imgAspect; nightTex.repeat.set(sx, 1); nightTex.offset.set((1 - sx) * 0.5, 0);
  }
  nightTex.needsUpdate = true;
  nightMat.color.setRGB(0.68, 0.78, 0.97);
  const nightPlane = new THREE.Mesh(new THREE.PlaneGeometry(winW + 0.06, winH + 0.06), nightMat);
  nightPlane.position.set(winCX, winCY, WZ - 0.28); scene.add(nightPlane);
  set.nightMat = nightMat;

  // 창턱 미니 선인장
  {
    const potMat = mats.clay('#d07a52', { repeat: [1, 1], roughness: 0.75 });
    const pot = new THREE.Mesh(rbox(0.24, 0.2, 0.24, 4, 0.05), potMat); pot.position.set(WX0 + 0.32, WY0 - 0.05 + 0.1, WZ + 0.16); pot.castShadow = true; scene.add(pot);
    const cactusMat = mats.clay('#3d9a6b', { repeat: [1, 1], roughness: 0.6 });
    const cac = new THREE.Mesh(new THREE.CapsuleGeometry(0.07, 0.14, 8, 14), cactusMat); cac.position.set(WX0 + 0.32, WY0 - 0.05 + 0.31, WZ + 0.16); cac.castShadow = true; scene.add(cac);
    const flower = new THREE.Mesh(new THREE.SphereGeometry(0.04, 14, 10), mats.clay('#ff8a9c', { repeat: [0.5, 0.5], roughness: 0.5 })); flower.position.set(WX0 + 0.32, WY0 + 0.03 + 0.22, WZ + 0.16); flower.scale.set(1, 0.7, 1); scene.add(flower);
  }

  // ---------- SDXL 제작실 선반 배경 패널 (왼쪽 벽면) ----------
  if (assets.studioShelves) {
    const tex = assets.studioShelves;
    tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping; tex.anisotropy = 8;
    const mat = new THREE.MeshBasicNodeMaterial({ map: tex });
    mat.color.setRGB(0.33, 0.39, 0.54);
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(6.3, 3.6), mat);
    plane.position.set(-1.65, 2.10, WZ + 0.012); scene.add(plane);
    // 패널 하단·우측 나무 트림으로 벽과 이음새 정리
    const panelTrim = mats.wood({ repeat: [2.2, 0.25], color: '#d8b58a', roughness: 0.6, normalScale: 0.25 });
    const bottomRail = new THREE.Mesh(rbox(6.44, 0.16, 0.11, 3, 0.04), panelTrim);
    bottomRail.position.set(-1.65, 0.28, WZ + 0.07); bottomRail.receiveShadow = true; scene.add(bottomRail);
    const sideRail = new THREE.Mesh(rbox(0.12, 3.6, 0.10, 3, 0.035), panelTrim);
    sideRail.position.set(1.53, 2.10, WZ + 0.06); scene.add(sideRail);
    set.shelfMat = mat; set.shelves = plane;
  }

  // ---------- 책상 ----------
  const deskMat = mats.wood({ repeat: [1.55, 0.95], roughness: 0.62, normalScale: 0.12 });
  const desk = new THREE.Mesh(rbox(10.8, 0.36, 6.4, 5, 0.07), deskMat);
  desk.position.set(0, -0.18, 0.35); desk.receiveShadow = true; desk.castShadow = true; scene.add(desk);
  // 책상 앞면 나무 테두리
  const edgeMat = mats.wood({ repeat: [2.4, 0.25], color: '#d8b58a', roughness: 0.6, normalScale: 0.2 });
  const edge = new THREE.Mesh(rbox(10.86, 0.1, 0.12, 3, 0.04), edgeMat);
  edge.position.set(0, -0.05, 3.56); edge.castShadow = true; scene.add(edge);

  // 펠트 책상 매트 (마스코트 무대)
  const mat = new THREE.Mesh(rbox(3.75, 0.036, 2.15, 4, 0.016), mats.felt('#0c4250', { repeat: [4, 2.5], normalScale: 1.25, sheen: 0.12, sheenMix: 0.06, sheenRoughness: 0.85 }));
  mat.position.set(0.12, 0.018, 0.52); mat.receiveShadow = true; mat.castShadow = true; scene.add(mat);
  // 매트 가장자리 스티치 (가는 실선)
  const stitchMat = new THREE.MeshStandardNodeMaterial({ color: '#e7d4a6', roughness: 0.9 });
  for (const zz of [-0.47, 1.51]) {
    const st = new THREE.Mesh(new THREE.BoxGeometry(3.45, 0.006, 0.018), stitchMat); st.position.set(0.12, 0.039, zz); scene.add(st);
  }

  // ---------- 스탠드 (왼쪽) ----------
  {
    const base = new THREE.Mesh(rbox(0.72, 0.13, 0.72, 5, 0.16), mats.clay('#2f6f73', { repeat: [1.5, 1.5], roughness: 0.45 }));
    base.position.set(-2.85, 0.065, -0.55); base.castShadow = true; base.receiveShadow = true; scene.add(base);
    const baseTop = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.2, 0.08, 20), mats.clay('#e6bd7a', { repeat: [1, 1], roughness: 0.4 })); baseTop.position.set(-2.85, 0.16, -0.55); scene.add(baseTop);
    const brass = new THREE.MeshStandardNodeMaterial({ color: '#c69a57', metalness: 0.8, roughness: 0.28 });
    const A = new THREE.Vector3(-2.82, 0.18, -0.52), B = new THREE.Vector3(-2.44, 2.26, 0.02);
    const dir = B.clone().sub(A), len = dir.length();
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.045, len, 16), brass);
    stem.position.copy(A).addScaledVector(dir, 0.5); stem.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
    stem.castShadow = true; scene.add(stem);
    // 갓 (아래가 열린 원뿔대)
    const shadeMat = mats.clay('#d3843f', { repeat: [1.5, 1.5], roughness: 0.74, emissive: '#ff8438', emissiveIntensity: 0.15 });
    shadeMat.side = THREE.DoubleSide;
    const shadeQ = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.38, 0.0, -0.38));
    const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.47, 0.44, 36, 1, true), shadeMat);
    shade.position.set(-2.4, 2.0, 0.08); shade.quaternion.copy(shadeQ); shade.castShadow = true; scene.add(shade);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.47, 0.024, 10, 40), mats.clay('#edb070', { repeat: [1, 1], roughness: 0.55, emissive: '#ffb35c', emissiveIntensity: 0.20 }));
    rim.position.copy(new THREE.Vector3(0, -0.22, 0).applyQuaternion(shadeQ).add(shade.position));
    rim.quaternion.copy(shadeQ).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0))); scene.add(rim);
    // 전구
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.13, 20, 16), mats.glow(6.4, 4.2, 1.95));
    bulb.position.set(-2.31, 1.87, 0.16); scene.add(bulb);
    const softTex = makeSoftTex();
    const glowMat = new THREE.SpriteMaterial({ map: softTex, color: '#ffb163', transparent: true, opacity: 0.70, blending: THREE.AdditiveBlending, depthWrite: false });
    const glowSpr = new THREE.Sprite(glowMat); glowSpr.position.set(-2.31, 1.86, 0.16); glowSpr.scale.set(1.9, 1.9, 1); scene.add(glowSpr);
    set.glowSpr = glowSpr;

    // 조명: 따뜻한 키 스포트 + 약한 포인트
    const key = new THREE.SpotLight('#ffc28a', 50, 0, 0.78, 0.85, 2.0);
    key.position.set(-2.28, 1.82, 0.16); key.target.position.set(0.35, 0.4, 0.55);
    key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.025; key.shadow.camera.near = 0.5; key.shadow.camera.far = 12;
    scene.add(key, key.target);
    const lampP = new THREE.PointLight('#ffa45c', 4.2, 7, 2.0); lampP.position.set(-2.2, 1.85, 0.15); scene.add(lampP);
    set.lights.key = key; set.lights.lampPoint = lampP;
  }

  // ---------- 창가 달빛 (창틀 십자 그림자가 책상에 떨어짐) ----------
  {
    const moon = new THREE.DirectionalLight('#7fb0ff', 3.3);
    moon.position.set(8.0, 7.2, -8.2); moon.target.position.set(-0.9, 0.2, 0.55);
    moon.castShadow = true; moon.shadow.mapSize.set(2048, 2048);
    moon.shadow.camera.left = -6.5; moon.shadow.camera.right = 6.5; moon.shadow.camera.top = 6.5; moon.shadow.camera.bottom = -6.5;
    moon.shadow.camera.near = 1; moon.shadow.camera.far = 26; moon.shadow.bias = -0.0004; moon.shadow.normalBias = 0.03; moon.shadow.radius = 2.2;
    scene.add(moon, moon.target);
    set.lights.moon = moon;
    const windowFill = new THREE.PointLight('#6aa4ff', 9.0, 8.5, 2.0); windowFill.position.set(winCX, winCY - 0.15, WZ + 0.75); scene.add(windowFill);
    set.lights.windowFill = windowFill;
    const hemi = new THREE.HemisphereLight('#6a89c4', '#33221a', 0.62); scene.add(hemi);
    set.lights.hemi = hemi;
    // 캐릭터 얼굴을 비추는 부드러운 프론트 필 (그림자 없음)
    const fill = new THREE.DirectionalLight('#ffe4cb', 1.6);
    fill.position.set(1.4, 3.0, 6.8); fill.target.position.set(0.18, 0.68, 0.45);
    scene.add(fill, fill.target);
    set.lights.fill = fill;
    // 메이커 얼굴·후디를 부드럽게 비추는 전용 키 (그림자 없음)
    const makerKey = new THREE.SpotLight('#ffd0a2', 34, 0, 0.64, 0.9, 2.0);
    makerKey.position.set(-0.06, 3.25, 2.0); makerKey.target.position.set(-1.72, 1.32, -1.25);
    makerKey.castShadow = false; scene.add(makerKey, makerKey.target);
    set.lights.makerKey = makerKey;
    // v3.3: 오른쪽 앞에서 메이커·마스코트 실루엣을 차갑게 감는 쿨 림 (따뜻한 키와 색 대비)
    const rim = new THREE.DirectionalLight('#8fb8ff', 1.1);
    rim.position.set(3.2, 2.8, 2.2); rim.target.position.set(-0.6, 0.9, 0.0);
    scene.add(rim, rim.target);
    set.lights.rim = rim;
  }

  // ---------- 노트북 (가운데 왼쪽) ----------
  const laptop = new THREE.Group();
  laptop.position.set(0.03, 0, -0.45); laptop.rotation.y = 0.16; scene.add(laptop);
  {
    const alu = new THREE.MeshStandardNodeMaterial({ color: '#343a47', metalness: 0.55, roughness: 0.36 });
    const base = new THREE.Mesh(rbox(2.35, 0.085, 1.5, 4, 0.035), alu);
    base.position.set(0, 0.0425, 0); base.castShadow = true; base.receiveShadow = true; laptop.add(base);
    const deck = new THREE.Mesh(rbox(2.04, 0.022, 0.78, 3, 0.01), new THREE.MeshStandardNodeMaterial({ color: '#141821', metalness: 0.3, roughness: 0.5 }));
    deck.position.set(0, 0.082, -0.33); deck.receiveShadow = true; laptop.add(deck);
    // 키보드 키 (인스턴스)
    const keyGeo = rbox(0.1, 0.02, 0.09, 2, 0.009);
    const keyMat = new THREE.MeshStandardNodeMaterial({ color: '#3c4352', roughness: 0.62, metalness: 0.08 });
    const cols = 15, rows = 5, pitchX = 0.126, pitchZ = 0.118;
    const keys = new THREE.InstancedMesh(keyGeo, keyMat, cols * rows);
    const dummy = new THREE.Object3D(); let ki = 0;
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      if (r === 4 && c > 4 && c < 10) { dummy.position.set((c - (cols - 1) / 2) * pitchX, 0.099, -0.62 + r * pitchZ); dummy.scale.set(0.01, 0.01, 0.01); dummy.updateMatrix(); keys.setMatrixAt(ki++, dummy.matrix); continue; }
      dummy.position.set((c - (cols - 1) / 2) * pitchX, 0.1, -0.62 + r * pitchZ); dummy.scale.set(1, 1, 1); dummy.updateMatrix(); keys.setMatrixAt(ki++, dummy.matrix);
    }
    keys.castShadow = false; keys.receiveShadow = true; laptop.add(keys);
    // 스페이스바
    const space = new THREE.Mesh(keyGeo, keyMat); space.scale.set(5.6, 1, 1); space.position.set(0, 0.1, -0.62 + 4 * pitchZ); laptop.add(space);
    // 트랙패드
    const pad = new THREE.Mesh(rbox(0.8, 0.01, 0.42, 3, 0.004), new THREE.MeshStandardNodeMaterial({ color: '#414856', metalness: 0.35, roughness: 0.3 }));
    pad.position.set(0, 0.087, 0.4); pad.receiveShadow = true; laptop.add(pad);
    // 경첩
    const hinge = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 2.05, 16), new THREE.MeshStandardNodeMaterial({ color: '#191d26', metalness: 0.5, roughness: 0.4 }));
    hinge.rotation.z = Math.PI / 2; hinge.position.set(0, 0.095, -0.7); laptop.add(hinge);

    const lid = new THREE.Group(); lid.position.set(0, 0.085, -0.7); lid.rotation.x = -0.16; laptop.add(lid);
    const lidMesh = new THREE.Mesh(rbox(2.35, 1.45, 0.07, 4, 0.032), alu);
    lidMesh.position.set(0, 0.725, 0); lidMesh.castShadow = true; lidMesh.receiveShadow = true; lid.add(lidMesh);
    // 화면 (발광 캔버스 텍스처)
    const screenTex = makeScreenCanvas();
    const screenMat = new THREE.MeshBasicNodeMaterial({ map: screenTex });
    screenMat.color.setRGB(0.84, 0.94, 1.1);
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(2.17, 1.28), screenMat);
    screen.position.set(0, 0.725, 0.037); lid.add(screen);
    set.screenMat = screenMat;
    // 화면 빛
    const screenLight = new THREE.PointLight('#8fc4ff', 1.7, 4.0, 2.0);
    screenLight.position.set(0.0, 0.95, 0.62); laptop.add(screenLight);
    set.lights.screen = screenLight;
    const glowMat = new THREE.SpriteMaterial({ map: makeSoftTex(), color: '#7fb4ff', transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false });
    const glowSpr = new THREE.Sprite(glowMat); glowSpr.position.set(0, 0.72, -0.5); glowSpr.scale.set(3.0, 2.2, 1); laptop.add(glowSpr);
    set.screenGlow = glowSpr;
    set.laptop = laptop;
    set.lid = lid;
  }
  scene.updateMatrixWorld(true);

  // ---------- 책 더미 + 미니 버섯 (노트북 뒤 오른쪽) ----------
  {
    const bookGroup = new THREE.Group(); bookGroup.position.set(1.12, 0, -1.42); bookGroup.rotation.y = -0.18; scene.add(bookGroup);
    const makeBook = (w, h, d, coverColor, y, rot) => {
      const g = new THREE.Group(); g.position.y = y; g.rotation.y = rot; bookGroup.add(g);
      const cm = mats.clay(coverColor, { repeat: [2, 1], roughness: 0.72, normalScale: 0.4, clearcoat: 0.05 });
      const pageMat = mats.clay('#f3e6ca', { repeat: [2, 1], roughness: 0.9, normalScale: 0.3, clearcoat: 0 });
      const top = new THREE.Mesh(rbox(w, 0.042, d, 3, 0.018), cm); top.position.set(0, h - 0.021, 0); g.add(top);
      const bot = new THREE.Mesh(rbox(w, 0.042, d, 3, 0.018), cm); bot.position.set(0, 0.021, 0); g.add(bot);
      const spine = new THREE.Mesh(rbox(0.075, h, d, 3, 0.024), cm); spine.position.set(-w / 2 + 0.037, h / 2, 0); g.add(spine);
      const pages = new THREE.Mesh(rbox(w - 0.1, h - 0.075, d - 0.055, 2, 0.014), pageMat); pages.position.set(0.025, h / 2, 0); g.add(pages);
      g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      return g;
    };
    makeBook(1.28, 0.19, 0.92, '#2e6d74', 0.0, 0.02);
    makeBook(1.14, 0.16, 0.84, '#d79a37', 0.19, -0.1);
    makeBook(0.98, 0.14, 0.74, '#a83c3c', 0.35, 0.12);
    const topY = 0.49;
    // 미니 버섯
    const mg = new THREE.Group(); mg.position.set(0.12, topY, 0.05); bookGroup.add(mg);
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.085, 0.17, 16), mats.clay('#f5e6cf', { repeat: [1, 1], roughness: 0.7 })); stem.position.y = 0.085; stem.castShadow = true; mg.add(stem);
    const cap = new THREE.Mesh(new THREE.SphereGeometry(0.165, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.58), mats.clay('#d9483f', { repeat: [1.5, 1.5], roughness: 0.5 })); cap.position.y = 0.15; cap.scale.set(1, 0.82, 1); cap.castShadow = true; mg.add(cap);
    const dotMat = mats.clay('#fff3df', { repeat: [0.5, 0.5], roughness: 0.6 });
    [[0.05, 0.24, 0.12, 0.03], [-0.08, 0.22, 0.1, 0.026], [0.01, 0.27, 0.0, 0.028], [0.11, 0.2, 0.02, 0.022], [-0.03, 0.2, 0.145, 0.02]].forEach(([x, y, z, r]) => { const s = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 10), dotMat); s.position.set(x, y, z); s.scale.set(1, 0.55, 1); mg.add(s); });
  }

  // ---------- 머그컵 + 김이 나는 스팀 ----------
  {
    const mug = new THREE.Group(); mug.position.set(1.92, 0, 0.22); scene.add(mug);
    const coaster = new THREE.Mesh(new THREE.CylinderGeometry(0.37, 0.39, 0.035, 36), mats.felt('#7a2c2c', { repeat: [2, 2] })); coaster.position.y = 0.018; coaster.receiveShadow = true; coaster.castShadow = true; mug.add(coaster);
    const cream = mats.clay('#efe2ca', { repeat: [2, 1.5], roughness: 0.42 });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.265, 0.235, 0.44, 36), cream); body.position.y = 0.255; body.castShadow = true; body.receiveShadow = true; mug.add(body);
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.262, 0.13, 36, 1, true), mats.clay('#d97a3f', { repeat: [3, 0.6], roughness: 0.5 })); band.position.y = 0.34; mug.add(band);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.032, 12, 40), cream); rim.position.y = 0.475; rim.rotation.x = Math.PI / 2; rim.castShadow = true; mug.add(rim);
    const coffee = new THREE.Mesh(new THREE.CircleGeometry(0.235, 32), new THREE.MeshPhysicalNodeMaterial({ color: '#3a2114', roughness: 0.18, clearcoat: 0.6 })); coffee.position.y = 0.452; coffee.rotation.x = -Math.PI / 2; mug.add(coffee);
    const handle = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.042, 12, 28), cream); handle.position.set(0.29, 0.26, 0.0); handle.castShadow = true; mug.add(handle);
    // 스팀 스프라이트 4개
    const soft = makeSoftTex();
    for (let i = 0; i < 4; i++) {
      const m = new THREE.SpriteMaterial({ map: soft, color: '#cfe0ff', transparent: true, opacity: 0.2, depthWrite: false });
      const sp = new THREE.Sprite(m); sp.position.set(1.92, 0.6, 0.22); scene.add(sp);
      set.steam.push({ sprite: sp, phase: i / 4, x0: 1.92 + (i - 1.5) * 0.06, z0: 0.22 });
    }
  }

  // ---------- 화분 (오른쪽) ----------
  {
    const plant = new THREE.Group(); plant.position.set(3.25, 0, 0.02); scene.add(plant);
    const potMat = mats.clay('#c8673f', { repeat: [2, 1.5], roughness: 0.7 });
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.22, 0.42, 28), potMat); pot.position.y = 0.21; pot.castShadow = true; pot.receiveShadow = true; plant.add(pot);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.305, 0.04, 12, 36), potMat); rim.position.y = 0.42; rim.rotation.x = Math.PI / 2; rim.castShadow = true; plant.add(rim);
    const soil = new THREE.Mesh(new THREE.CircleGeometry(0.27, 24), mats.clay('#2e2118', { repeat: [1, 1], roughness: 0.95 })); soil.position.y = 0.425; soil.rotation.x = -Math.PI / 2; plant.add(soil);
    const leafA = mats.felt('#2f8f5c', { repeat: [2, 2] });
    const leafB = mats.felt('#3eaa72', { repeat: [2, 2] });
    const leaves = [
      [0.0, 0.52, 0.0, 0.36, 0.2, 0.22, 1, 0.0], [0.18, 0.5, 0.05, 0.28, 0.5, -0.2, 0, 1.0], [-0.18, 0.52, 0.06, 0.33, 0.35, 0.42, 1, 0.5],
      [0.06, 0.5, 0.16, 0.25, 0.72, 0.1, 0, 0.3], [-0.08, 0.5, -0.14, 0.3, -0.55, -0.15, 1, 0.8], [0.2, 0.5, -0.1, 0.24, -0.4, -0.5, 0, 0.2],
      [-0.22, 0.5, -0.02, 0.27, 0.25, 0.62, 1, 0.1], [0.02, 0.53, -0.04, 0.42, 0.08, 0.06, 0, 0.6],
    ];
    for (const [x, y, z, len, rx, rz, mi, off] of leaves) {
      const lg = new THREE.Group(); lg.position.set(x, y - 0.04, z); lg.rotation.set(rx, off * 2.2, rz); plant.add(lg);
      const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.5, 18, 12), mi ? leafA : leafB);
      leaf.scale.set(len * 0.62, len * 1.5, 0.075); leaf.position.y = len * 0.72; leaf.castShadow = true; leaf.receiveShadow = true; lg.add(leaf);
      const rib = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.016, len * 1.45, 8), mats.clay('#226b45', { repeat: [0.5, 0.5], roughness: 0.6 })); rib.position.y = len * 0.72; lg.add(rib);
    }
  }

  // ---------- 책상 위 종이 + 색연필 ----------
  {
    const paperMat = new THREE.MeshStandardNodeMaterial({ map: makeDoodleCanvas(), roughness: 0.9, metalness: 0 });
    const paper = new THREE.Mesh(new THREE.PlaneGeometry(0.98, 1.22), paperMat);
    paper.rotation.set(-Math.PI / 2, 0, -0.34); paper.position.set(1.72, 0.008, 1.02); paper.receiveShadow = true; scene.add(paper);
    // 색연필
    const pencil = new THREE.Group(); pencil.position.set(1.62, 0.038, 1.28); pencil.rotation.y = 1.05; scene.add(pencil);
    const bodyMat = mats.clay('#e38f3f', { repeat: [1, 0.4], roughness: 0.5 });
    const pbody = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.72, 6), bodyMat); pbody.rotation.z = Math.PI / 2; pbody.castShadow = true; pencil.add(pbody);
    const wood = new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.1, 6), mats.clay('#e9c896', { repeat: [0.5, 0.5], roughness: 0.8 })); wood.rotation.z = -Math.PI / 2; wood.position.x = 0.41; pencil.add(wood);
    const lead = new THREE.Mesh(new THREE.ConeGeometry(0.011, 0.035, 6), mats.clay('#3d4d66', { repeat: [0.2, 0.2], roughness: 0.6 })); lead.rotation.z = -Math.PI / 2; lead.position.x = 0.475; pencil.add(lead);
  }

  // ---------- 연필꽂이 (왼쪽 뒤) ----------
  {
    const cup = new THREE.Group(); cup.position.set(-3.55, 0, 0.62); scene.add(cup);
    const cupMat = mats.clay('#3a7b8c', { repeat: [2, 1.5], roughness: 0.55 });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.23, 0.2, 0.52, 24), cupMat); body.position.y = 0.26; body.castShadow = true; body.receiveShadow = true; cup.add(body);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.228, 0.028, 10, 28), mats.clay('#f0dfc2', { repeat: [1, 1], roughness: 0.5 })); rim.position.y = 0.52; rim.rotation.x = Math.PI / 2; cup.add(rim);
    const cols = ['#f2c037', '#d9534a', '#4e9a8a', '#e38f3f', '#8a6bd1'];
    for (let i = 0; i < 5; i++) {
      const g = new THREE.Group(); g.position.set((i - 2) * 0.055, 0.5, (i % 2 ? 0.05 : -0.03)); g.rotation.set((i % 2 ? 0.18 : -0.14) + 0.1 * (i - 2), i * 0.6, 0.12 * (i - 2)); cup.add(g);
      const p = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.68, 8), mats.clay(cols[i], { repeat: [0.5, 0.5], roughness: 0.55 })); p.position.y = 0.3; p.castShadow = true; g.add(p);
      const tip = new THREE.Mesh(new THREE.ConeGeometry(0.026, 0.08, 8), mats.clay('#ecd2a4', { repeat: [0.5, 0.5], roughness: 0.8 })); tip.position.y = 0.68; g.add(tip);
    }
  }

  // ---------- 벽 포스터 ----------
  {
    const poster = new THREE.Group(); poster.position.set(4.70, 2.62, WZ + 0.015); scene.add(poster);
    const frame = new THREE.Mesh(rbox(1.16, 1.24, 0.06, 4, 0.028), mats.wood({ repeat: [1, 1], color: '#e3c59a', roughness: 0.55, normalScale: 0.3 })); frame.castShadow = true; frame.receiveShadow = true; poster.add(frame);
    const art = new THREE.Mesh(new THREE.PlaneGeometry(1.02, 1.1), new THREE.MeshStandardNodeMaterial({ map: makePosterCanvas(), roughness: 0.85 })); art.position.z = 0.034; poster.add(art);
  }

  // ---------- 벽 줄전구 ----------
  {
    const pts = [new THREE.Vector3(-4.7, 3.75, WZ + 0.07), new THREE.Vector3(-3.3, 3.10, WZ + 0.07), new THREE.Vector3(-1.7, 3.0, WZ + 0.07), new THREE.Vector3(-0.15, 3.36, WZ + 0.07), new THREE.Vector3(1.18, 3.2, WZ + 0.07)];
    const curve = new THREE.CatmullRomCurve3(pts);
    const wire = new THREE.Mesh(new THREE.TubeGeometry(curve, 64, 0.012, 6), new THREE.MeshStandardNodeMaterial({ color: '#161a26', roughness: 0.7 })); scene.add(wire);
    const n = 14;
    const capMat = new THREE.MeshStandardNodeMaterial({ color: '#c49a58', metalness: 0.6, roughness: 0.4 });
    for (let i = 0; i < n; i++) {
      const u = (i + 0.6) / (n + 0.2);
      const p = curve.getPoint(u);
      const cmat = new THREE.MeshBasicNodeMaterial({ color: new THREE.Color(1, 1, 1) });
      const col = i % 4 === 2 ? [1.25, 2.5, 3.6] : (i % 5 === 3 ? [3.4, 2.2, 1.3] : [4.2, 2.35, 0.95]);
      cmat.color.setRGB(col[0], col[1], col[2]);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.072, 14, 10), cmat); bulb.position.set(p.x, p.y - 0.09, p.z + 0.03); bulb.scale.set(1, 1.12, 1); scene.add(bulb);
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.034, 0.05, 10), capMat); cap.position.set(p.x, p.y - 0.015, p.z + 0.03); scene.add(cap);
      set.bulbs.push({ mat: cmat, base: col, phase: rnd(i, 5) * 6.28 });
    }
  }

  // ---------- 먼지/반딧불 스프라이트 ----------
  {
    const soft = makeSoftTex();
    for (let i = 0; i < 54; i++) {
      const warm = i < 40;
      const col = warm ? '#ffd39a' : '#9ec4ff';
      const sm = new THREE.SpriteMaterial({ map: soft, color: col, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false });
      const sp = new THREE.Sprite(sm);
      let bx = -4.2 + rnd(i, 30) * 8.4, by = 0.25 + rnd(i, 31) * 2.9; const bz = -2.6 + rnd(i, 32) * 1.25; // v3.3: 배경층(−2.6..−1.35)에만 — 책상 앞 부유물(키보드 위 점광) 제거
      if (!warm) { bx = 0.8 + rnd(i, 33) * 2.8; by = 1.2 + rnd(i, 34) * 1.9; }
      const s = 0.025 + rnd(i, 35) * 0.05;
      sp.scale.set(s, s, 1); sp.position.set(bx, by, bz);
      scene.add(sp);
      set.dust.push({ sprite: sp, base: [bx, by, bz], phase: rnd(i, 36) * 6.28, speed: 0.25 + rnd(i, 37) * 0.5, amp: 0.12 + rnd(i, 38) * 0.22, baseOpacity: (warm ? 0.34 : 0.42) * (0.5 + rnd(i, 39)) });
    }
  }

  // ---------- v3.3: 배경 보케 오브 (원거리 작은 전구 → DOF로 둥근 보케로 부풀어 오름) ----------
  {
    const soft = makeSoftTex();
    for (let i = 0; i < 12; i++) {
      const warm = i % 4 !== 3;
      const col = warm ? ['#ffd08a', '#ffb76a', '#ffe0a8'][i % 3] : '#8fb8ff';
      const sm = new THREE.SpriteMaterial({ map: soft, color: col, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false });
      const sp = new THREE.Sprite(sm);
      const bx = -4.4 + rnd(i, 51) * 8.2;
      const by = 1.75 + rnd(i, 52) * 1.95;
      const bz = -2.55 + rnd(i, 53) * 1.15;
      const s = 0.075 + rnd(i, 54) * 0.085;
      sp.scale.set(s, s, 1); sp.position.set(bx, by, bz); scene.add(sp);
      set.dust.push({ sprite: sp, base: [bx, by, bz], phase: rnd(i, 55) * 6.28, speed: 0.18 + rnd(i, 56) * 0.25, amp: 0.05 + rnd(i, 57) * 0.08, baseOpacity: 0.48 + rnd(i, 58) * 0.22 });
    }
  }

  // ---------- 파스텔 클레이 키보드 (메이커가 두드리는) ----------
  {
    const kb = new THREE.Group(); kb.position.set(-1.72, 0, -0.66); kb.rotation.y = 0.11; scene.add(kb);
    const kbBaseMat = mats.clay('#d9c6a6', { repeat: [1.6, 0.8], normalScale: 0.5, roughness: 0.6 });
    const base = new THREE.Mesh(rbox(1.12, 0.055, 0.40, 4, 0.028), kbBaseMat);
    base.position.y = 0.028; base.castShadow = true; base.receiveShadow = true; kb.add(base);
    const keyGeo = rbox(0.074, 0.034, 0.064, 2, 0.016);
    const keyMat = mats.clay('#ffffff', { repeat: [0.7, 0.7], normalScale: 0.5, roughness: 0.6 });
    const cols = 11, rows = 4;
    const keys = new THREE.InstancedMesh(keyGeo, keyMat, cols * rows);
    const kd = new THREE.Object3D(); const kcol = new THREE.Color();
    const paletteK = ['#ff8a70', '#ffd166', '#7fd9b6', '#7fb2f0', '#b7a3ee', '#f6ead4', '#f39a6b', '#9ad4c8'];
    let ki = 0;
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
      kd.position.set((c - (cols - 1) / 2) * 0.092, 0.074, 0.12 - r * 0.084); kd.updateMatrix(); keys.setMatrixAt(ki, kd.matrix);
      kcol.set(paletteK[(c * 3 + r * 5) % paletteK.length]); keys.setColorAt(ki, kcol); ki++;
    }
    keys.instanceColor.needsUpdate = true;
    keys.castShadow = false; keys.receiveShadow = true; kb.add(keys);
    // 엔터 키 (코랄) — 손이 내려치는 키
    const enterMat = mats.clay('#ff7f66', { repeat: [0.7, 0.7], normalScale: 0.5, roughness: 0.5, emissive: '#ff5a3c', emissiveIntensity: 0.15 });
    const enterKey = new THREE.Mesh(rbox(0.175, 0.04, 0.064, 3, 0.018), enterMat);
    enterKey.position.set(0.14, 0.077, 0.043); enterKey.castShadow = true; kb.add(enterKey);
    set.keyboard = { group: kb, enterKey, enterBaseY: 0.077 };
  }

  // ---------- 노란 점토 오리 (데스크 장난감) ----------
  {
    const duck = new THREE.Group(); duck.position.set(-2.92, 0, 1.22); duck.rotation.y = 0.55; scene.add(duck);
    const yMat = mats.clay('#f8c63a', { repeat: [1.2, 1.2], normalScale: 0.6, roughness: 0.5, clearcoat: 0.08 });
    const oMat = mats.clay('#ff8c2f', { repeat: [0.8, 0.8], normalScale: 0.4, roughness: 0.55 });
    const dBody = new THREE.Mesh(new THREE.SphereGeometry(0.20, 24, 18), yMat); dBody.scale.set(1.0, 0.86, 1.25); dBody.position.set(0, 0.17, 0); duck.add(dBody);
    const dHead = new THREE.Mesh(new THREE.SphereGeometry(0.13, 22, 16), yMat); dHead.position.set(0, 0.37, 0.15); duck.add(dHead);
    const dBeak = new THREE.Mesh(new THREE.SphereGeometry(0.075, 16, 12), oMat); dBeak.scale.set(1.0, 0.42, 1.25); dBeak.position.set(0, 0.345, 0.265); duck.add(dBeak);
    for (const sx of [-1, 1]) {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.022, 12, 10), new THREE.MeshPhysicalNodeMaterial({ color: '#0b0c10', roughness: 0.08, clearcoat: 1.0 })); eye.position.set(sx * 0.072, 0.415, 0.25); duck.add(eye);
      const wing = new THREE.Mesh(new THREE.SphereGeometry(0.11, 16, 12), yMat); wing.scale.set(0.35, 0.8, 1.1); wing.position.set(sx * 0.185, 0.205, -0.03); duck.add(wing);
    }
    const tail = new THREE.Mesh(new THREE.SphereGeometry(0.085, 14, 12), yMat); tail.scale.set(0.7, 0.8, 1.0); tail.position.set(0, 0.23, -0.22); tail.rotation.x = -0.5; duck.add(tail);
    duck.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    set.duck = duck;
  }

  // ---------- 포털 (토큰들이 모여 여는 황금 고리 + SDXL 미니어처 세계) ----------
  {
    const pg = new THREE.Group(); pg.position.set(0.18, 0.92, 0.30); pg.rotation.y = -0.06; scene.add(pg);
    const ringCoreMat = new THREE.MeshBasicNodeMaterial({ color: new THREE.Color().setRGB(2.8, 1.65, 0.60) });
    const ringCore = new THREE.Mesh(new THREE.TorusGeometry(0.58, 0.036, 12, 72), ringCoreMat); pg.add(ringCore);
    const ringRimMat = new THREE.MeshPhysicalNodeMaterial({ color: '#b56b22', roughness: 0.36, metalness: 0.15, emissive: new THREE.Color('#ff9a33'), emissiveIntensity: 0.8, clearcoat: 0.2 });
    const ringRim = new THREE.Mesh(new THREE.TorusGeometry(0.60, 0.082, 18, 72), ringRimMat); pg.add(ringRim);
    const beadG = new THREE.Group(); pg.add(beadG);
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * TAU;
      const b = new THREE.Mesh(new THREE.SphereGeometry(0.032, 12, 10), mats.glow(2.2, 1.45, 0.55));
      b.position.set(Math.cos(a) * 0.715, Math.sin(a) * 0.715, 0); beadG.add(b);
    }
    let worldMat;
    if (assets.portalWorld) {
      const t = assets.portalWorld; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
      worldMat = new THREE.MeshBasicNodeMaterial({ map: t }); worldMat.color.setRGB(1.0, 0.95, 0.9);
    } else worldMat = new THREE.MeshBasicNodeMaterial({ color: '#ffb45c' });
    const world = new THREE.Mesh(new THREE.CircleGeometry(0.515, 56), worldMat); world.position.z = -0.045; pg.add(world);
    const glowMat = new THREE.SpriteMaterial({ map: makeSoftTex(), color: '#ffb055', transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false });
    const glowSpr = new THREE.Sprite(glowMat); glowSpr.scale.set(2.3, 2.3, 1); glowSpr.position.z = 0.02; pg.add(glowSpr);
    const pLight = new THREE.PointLight('#ffc26b', 0.0, 5.5, 2.0); pLight.position.set(0, 0.0, 0.55); pg.add(pLight);
    pg.visible = false;
    set.portal = { group: pg, ringCoreMat, ringRimMat, beadG, world, worldMat, glowMat, glowSpr, light: pLight, basePos: pg.position.clone() };
  }

  // ---------- 마스코트 스팟(노트북 로컬 → 월드) ----------
  const l2w = (x, y, z) => laptop.localToWorld(new THREE.Vector3(x, y, z));
  set.spots = {
    screen: [l2w(-0.28, 0.58, 0.12), l2w(0.26, 0.64, 0.12), l2w(-0.04, 0.68, 0.12)],
    kb: [l2w(0.0, 0.112, -0.22), l2w(0.56, 0.112, -0.20), l2w(-0.56, 0.112, -0.20)],
    burst: l2w(0, 0.8, 0.14),
    screenCenter: l2w(0, 0.72, 0.05),
  };

  // ---------- 컨페티 (터미널에서 터지는 글리터) ----------
  {
    const COUNT = 130;
    const geo = new THREE.OctahedronGeometry(0.034, 0);
    const mat = new THREE.MeshStandardNodeMaterial({ color: 0xffffff, metalness: 0.55, roughness: 0.3, emissive: new THREE.Color('#ffcf87'), emissiveIntensity: 0.08 });
    const inst = new THREE.InstancedMesh(geo, mat, COUNT);
    inst.castShadow = false; inst.frustumCulled = false;
    const palette = ['#ffd166', '#ff7a66', '#4fd6b0', '#fff0d0', '#ff9fbb', '#8fc7ff', '#ffb347'];
    const rand = mulberry32(20261218);
    const parts = [];
    const col = new THREE.Color();
    for (let i = 0; i < COUNT; i++) {
      parts.push({
        delay: rand() * 0.22,
        ox: (rand() - 0.5) * 0.7, oy: (rand() - 0.5) * 0.25, oz: (rand() - 0.5) * 0.1,
        vx: -0.5 + rand() * 3.0, vy: 1.9 + rand() * 3.1, vz: 0.35 + rand() * 2.3,
        rx: rand() * 6.28, ry: rand() * 6.28, rz: rand() * 6.28,
        wx: (rand() - 0.5) * 9, wy: (rand() - 0.5) * 9, wz: (rand() - 0.5) * 9,
        sc: 0.65 + rand() * 0.85, flat: 0.35 + rand() * 0.55,
      });
      col.set(palette[Math.floor(rand() * palette.length)]);
      inst.setColorAt(i, col);
    }
    inst.instanceColor.needsUpdate = true;
    scene.add(inst);
    const dummy = new THREE.Object3D();
    set.confetti = {
      inst, parts, dummy,
      update(ts, burstAt, origin) {
        for (let i = 0; i < parts.length; i++) {
          const p = parts[i];
          const dt = ts - (burstAt + p.delay);
          if (dt < 0) { dummy.position.set(0, -10, 0); dummy.scale.setScalar(0.0001); dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix); continue; }
          const drag = 1.0 - 0.16 * Math.min(dt, 2.2);
          const x = origin.x + p.ox + p.vx * dt * drag;
          const y = origin.y + p.oy + p.vy * dt - 2.3 * dt * dt;
          const z = origin.z + p.oz + p.vz * dt * drag;
          if (y < 0.045) { dummy.position.set(0, -10, 0); dummy.scale.setScalar(0.0001); dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix); continue; }
          dummy.position.set(x, y, z);
          dummy.rotation.set(p.rx + p.wx * dt, p.ry + p.wy * dt, p.rz + p.wz * dt);
          dummy.scale.set(p.sc, p.sc * p.flat, p.sc);
          dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix);
        }
        inst.instanceMatrix.needsUpdate = true;
      },
    };
  }

  // ---------- 갱신 함수 (스크린 밝기, 전구, 스팀, 먼지, 컨페티, 엔터 키, 포털) ----------
  const BASE_SCREEN = [0.84, 0.94, 1.1];
  const cl01 = (x) => Math.max(0, Math.min(1, x));
  set.update = (ts, t, fx = {}) => {
    const boost = fx.screenBoost ?? 1.0;
    set.screenMat.color.setRGB(BASE_SCREEN[0] * boost, BASE_SCREEN[1] * boost, BASE_SCREEN[2] * boost);
    set.lights.screen.intensity = (fx.screenInt ?? 1.7) * (0.85 + 0.14 * boost);
    set.screenGlow.material.opacity = (fx.screenGlow ?? 0.11) * boost;
    set.lights.fill.intensity = fx.fill ?? 1.5;
    set.lights.key.intensity = fx.key ?? 50;
    if (set.lights.makerKey && fx.makerKey != null) set.lights.makerKey.intensity = fx.makerKey;
    if (set.lights.rim && fx.rim != null) set.lights.rim.intensity = fx.rim;
    if (fx.hemi != null && set.lights.hemi) set.lights.hemi.intensity = fx.hemi;
    if (fx.moon != null && set.lights.moon) set.lights.moon.intensity = fx.moon;
    if (fx.windowFill != null && set.lights.windowFill) set.lights.windowFill.intensity = fx.windowFill;
    set.glowSpr.material.opacity = 0.8 + 0.06 * Math.sin(ts * 9.0) + 0.04 * Math.sin(ts * 23.0);
    for (const b of set.bulbs) {
      const f = 0.86 + 0.14 * Math.sin(ts * 2.3 + b.phase) + 0.06 * Math.sin(ts * 7.1 + b.phase * 2.0);
      b.mat.color.setRGB(b.base[0] * f, b.base[1] * f, b.base[2] * f);
    }
    for (const s of set.steam) {
      const p = ((ts * 0.38 + s.phase) % 1 + 1) % 1;
      const sp = s.sprite;
      sp.position.set(s.x0 + Math.sin(p * 5.5 + s.phase * 9) * 0.1 * (0.3 + p), 0.55 + p * 0.85, s.z0 + Math.cos(p * 4.0 + s.phase * 5) * 0.06 * p);
      const sc = 0.22 + p * 0.5; sp.scale.set(sc, sc * 1.25, 1);
      sp.material.opacity = Math.pow(Math.sin(Math.PI * p), 1.2) * 0.24;
    }
    for (const d of set.dust) {
      const ph = ts * d.speed + d.phase;
      d.sprite.position.set(d.base[0] + Math.sin(ph * 0.7) * d.amp, d.base[1] + Math.sin(ph * 0.9 + 1.3) * d.amp * 0.6, d.base[2] + Math.cos(ph * 0.5) * d.amp * 0.5);
      const tw = 0.45 + 0.55 * Math.pow(0.5 + 0.5 * Math.sin(ts * 3.1 + d.phase * 3.0), 2.0);
      d.sprite.material.opacity = d.baseOpacity * tw;
    }
    // 엔터 키 누름
    if (set.keyboard) set.keyboard.enterKey.position.y = set.keyboard.enterBaseY - 0.018 * cl01(fx.enterPress ?? 0);
    // 포털
    const P = set.portal;
    if (P) {
      const po = fx.portal || {};
      const open = cl01(po.open ?? 0);
      P.group.visible = open > 0.002;
      if (P.group.visible) {
        const scale = Math.max(0.001, po.scale ?? open);
        P.group.scale.setScalar(scale);
        P.group.rotation.z = po.spin ?? 0;
        const pulse = po.pulse ?? 1.0;
        P.ringCoreMat.color.setRGB(2.5 * pulse, 1.5 * pulse, 0.56 * pulse);
        P.ringRimMat.emissiveIntensity = 0.62 * pulse;
        P.beadG.rotation.z = -(po.beadSpin ?? 0);
        P.glowMat.opacity = (po.glow ?? 0.42) * open;
        const wt = po.worldTint ?? 1.0;
        P.worldMat.color.setRGB(wt, wt * 0.96, wt * 0.90);
        P.light.intensity = (po.light ?? 5.0) * open;
      } else P.light.intensity = 0;
    }
    if (fx.burstAt != null) set.confetti.update(ts, fx.burstAt, fx.burstOrigin || set.spots.burst);
  };

  return set;
}
