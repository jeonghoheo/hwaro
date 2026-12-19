// src/main.js — three.js WebGPU + TypeGPU compute 텍스처 + 12fps 결정론 클레이 숏 (v3: 12s)
import * as THREE from 'three/webgpu';
import { pass, uniform, renderOutput, vec2, vec3, vec4, screenUV, hash, smoothstep, length, mix, saturate, luminance } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { dof } from 'three/addons/tsl/display/DepthOfFieldNode.js';
import { bakeTextures } from './textures.js';
import { buildMaterials } from './materials.js';
import { buildSet } from './set.js';
import { createCast } from './character.js';
import { createMaker, MAKER_POS, MAKER_YAW } from './maker.js';
import { createTokens } from './tokens.js';
import { initCast, updateAll, FPS, FRAMES, DURATION } from './anim.js';

const W = 1920, H = 1080;
const params = new URLSearchParams(location.search);
const SS = Math.max(0.5, Math.min(2, +(params.get('ss') || 1)));
const logs = [];
window.__logs = logs;
const log = (...a) => { const s = a.map(x => typeof x === 'string' ? x : JSON.stringify(x)).join(' '); logs.push(s); console.log('[claynight]', s); };


// ---------- 엔드카드 도트매트릭스 보드 (LED 점으로 'hwaro' / 'clay night' 그리기) ----------
function drawEndCardBoard() {
  const c = document.getElementById('ecart'); if (!c) return;
  const g = c.getContext('2d'); const W = c.width, H = c.height;
  g.clearRect(0, 0, W, H);
  const FONT = {
    h: ['#...#', '#...#', '#...#', '#####', '#...#', '#...#', '#...#'],
    w: ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '#.#.#', '#.#.#'],
    a: ['.....', '.###.', '....#', '.####', '#...#', '#...#', '.####'],
    r: ['.....', '#.##.', '##..#', '#....', '#....', '#....', '#....'],
    o: ['.....', '.###.', '#...#', '#...#', '#...#', '#...#', '.###.'],
    c: ['.....', '.###.', '#....', '#....', '#....', '#....', '.###.'],
    l: ['#....', '#....', '#....', '#....', '#....', '#....', '#....'],
    y: ['.....', '#...#', '#...#', '#...#', '.####', '....#', '.###.'],
    n: ['.....', '#.##.', '##..#', '#...#', '#...#', '#...#', '#...#'],
    i: ['..#..', '.....', '..#..', '..#..', '..#..', '..#..', '..#..'],
    g: ['.....', '.####', '#...#', '#...#', '.####', '....#', '.###.'],
    t: ['.#...', '.#...', '####.', '.#...', '.#...', '.#...', '..##.'],
    ' ': ['.....', '.....', '.....', '.....', '.....', '.....', '.....'],
  };
  const cell = 38;
  g.fillStyle = 'rgba(110,140,205,0.20)';
  for (let y = cell * 0.5; y < H; y += cell) for (let x = cell * 0.5; x < W; x += cell) {
    g.beginPath(); g.arc(x, y, cell * 0.075, 0, Math.PI * 2); g.fill();
  }
  const drawWord = (text, cs, yTop, color, glow) => {
    const cols = text.length * 6 - 1;
    const x0 = W / 2 - cols * cs / 2;
    const r = cs * 0.30;
    g.save(); g.fillStyle = color; g.shadowColor = glow; g.shadowBlur = cs * 0.55;
    for (let ci = 0; ci < text.length; ci++) {
      const rows = FONT[text[ci]]; if (!rows) continue;
      for (let ry = 0; ry < 7; ry++) for (let cx = 0; cx < 5; cx++) {
        if (rows[ry][cx] !== '#') continue;
        const px = x0 + (ci * 6 + cx + 0.5) * cs, py = yTop + (ry + 0.5) * cs;
        g.beginPath(); g.arc(px, py, r, 0, Math.PI * 2); g.fill();
      }
    }
    g.restore();
  };
  drawWord('hwaro', 38, 112, '#eef4ff', 'rgba(125,172,255,0.95)');
  drawWord('clay night', 14.5, 446, '#ffd292', 'rgba(255,152,62,0.9)');
}

async function boot() {
  drawEndCardBoard();
  const canvas = document.getElementById('c');
  const bootT0 = performance.now();

  // ---------- 1) TypeGPU compute textures ----------
  const { packs, info: tgpuInfo } = await bakeTextures(log);
  log('typegpu textures', tgpuInfo);

  // ---------- 2) three.js WebGPU renderer ----------
  const renderer = new THREE.WebGPURenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.setSize(Math.round(W * SS), Math.round(H * SS), false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.04;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  await renderer.init();
  const isWebGPU = !!renderer.backend?.isWebGPUBackend;
  log('renderer backend', { isWebGPU, isWebGL: !!renderer.backend?.isWebGLBackend, three: THREE.REVISION, ss: SS });

  // ---------- SDXL 스틸 (창밖 설원 / 제작실 선반 / 포털 세계) ----------
  const texLoader = new THREE.TextureLoader();
  async function loadTex(aiw, label) {
    if (aiw === '0') return null;
    const file = aiw === 'vista' ? '/assets/window_vista.png' : ((aiw === 'night' || aiw === '1') ? '/assets/window_night.png' : '/assets/' + aiw);
    try {
      const t = await texLoader.loadAsync(file);
      log(label + ' loaded', { file, w: t.image?.width, h: t.image?.height });
      return t;
    } catch (e) { log(label + ' missing', { file }); return null; }
  }
  const windowNight = params.has('aiwindow') ? await loadTex(params.get('aiwindow'), 'windowNight') : await loadTex('vista', 'windowNight');
  const studioShelves = await loadTex('studio_shelves_soft.png', 'studioShelves');
  const portalWorld = await loadTex('portal_world.png', 'portalWorld');

  // ---------- 3) 재질·세트·캐스트·메이커·토큰 ----------
  const mats = buildMaterials(packs);
  const set = buildSet(mats, { windowNight, studioShelves, portalWorld });
  const scene = set.scene;
  const cast = createCast(mats);
  for (const c of cast) scene.add(c.root);
  initCast(cast);
  const maker = createMaker(mats);
  maker.root.position.set(MAKER_POS[0], MAKER_POS[1], MAKER_POS[2]);
  maker.root.rotation.y = MAKER_YAW;
  scene.add(maker.root);
  const tokens = createTokens(mats, set);
  log('set+cast+maker+tokens built', { ms: Math.round(performance.now() - bootT0), tokens: tokens.TOKEN_N });

  const camera = new THREE.PerspectiveCamera(30, W / H, 0.1, 60);
  camera.position.set(0.62, 1.74, 5.65);

  // ---------- 4) 포스트: DOF + Bloom + 비네트 + 필름 그레인 ----------
  const uFocus = uniform(6.0), uFocal = uniform(3.0), uBokeh = uniform(1.5), uGrain = uniform(0.0);
  const renderPipeline = new THREE.RenderPipeline(renderer);
  const scenePass = pass(scene, camera);
  const sceneColor = scenePass.getTextureNode('output');
  const viewZ = scenePass.getViewZNode();
  const dofNode = dof(sceneColor, viewZ, uFocus, uFocal, uBokeh);
  // v3.3 시네마틱 그레이드: 블룸 강화 + 대비/채도 + 쿨섀도/웜하이라이트 분리 + 타원 비네트 + 필름 그레인
  const bloomNode = bloom(dofNode, 0.34, 0.62, 0.80);
  const combined = dofNode.add(bloomNode);
  renderPipeline.outputColorTransform = false;
  const display = renderOutput(combined);
  const lum = luminance(display.rgb);
  const satRgb = mix(vec3(lum, lum, lum), display.rgb, 1.12);
  const conRgb = saturate(satRgb.sub(0.5).mul(1.13).add(0.5));
  const toneW = smoothstep(0.06, 0.62, lum);
  const toned = conRgb.mul(mix(vec3(0.89, 0.965, 1.11), vec3(1.055, 1.0, 0.925), toneW));
  const vigD = length(screenUV.sub(0.5).mul(vec2(1.0, 0.80)));
  const vig = smoothstep(0.27, 0.72, vigD).mul(-0.50).add(1.0);
  const grainSeed = screenUV.x.mul(7919.0).add(screenUV.y.mul(104729.0)).add(uGrain);
  const grain = hash(grainSeed).sub(0.5);
  const graded = toned.mul(vig).add(grain.mul(0.052));
  renderPipeline.outputNode = vec4(graded, 1.0);
  log('render pipeline ready');

  const dofCtl = { focus: uFocus, focal: uFocal, bokeh: uBokeh };
  const ctx = { renderer, scene, camera, set, cast, maker, tokens, dof: dofCtl, renderPipeline, uGrain };

  // DOM 오버레이
  const el = (id) => document.getElementById(id);
  const fadeEl = el('fade'), flashEl = el('flash'), hudEl = el('hud'), endcardEl = el('endcard');
  const recTimeEl = el('rectime'), recDotEl = el('recdot'), tokNumEl = el('toknum');
  const capBEl = el('capB'), capAEl = el('capA'), capCEl = el('capC');

  async function renderFrame(i, { awaitPresent = true } = {}) {
    const t0 = performance.now();
    const frame = Math.max(0, Math.min(FRAMES - 1, Math.round(i)));
    const st = updateAll(ctx, frame);
    const ov = st.overlay;
    uGrain.value = (st.stepIdx * 31 + 7) % 4096;
    if (fadeEl) fadeEl.style.opacity = ov.fade.toFixed(4);
    if (flashEl) flashEl.style.opacity = ov.flash.toFixed(4);
    if (hudEl) hudEl.style.opacity = ov.hudA.toFixed(4);
    if (recTimeEl) recTimeEl.textContent = ov.recTime;
    if (recDotEl) recDotEl.style.opacity = String(ov.recDot);
    if (tokNumEl) {
      tokNumEl.textContent = ov.tokens;
      const L = ov.tokens.length;
      tokNumEl.style.fontSize = L > 14 ? '1.06vw' : (L > 10 ? '1.2vw' : '1.42vw');
    }
    if (capBEl) capBEl.style.opacity = ov.capMarch.toFixed(4);
    if (capAEl) capAEl.style.opacity = ov.capPortal.toFixed(4);
    if (capCEl) capCEl.style.opacity = ov.capTokens.toFixed(4);
    if (endcardEl) endcardEl.style.opacity = ov.endcard.toFixed(4);
    renderPipeline.render();
    if (awaitPresent) await new Promise((res) => requestAnimationFrame(() => requestAnimationFrame(res)));
    return { frame, t: st.t, ts: st.ts, stepIdx: st.stepIdx, ms: Math.round(performance.now() - t0) };
  }

  // ---------- 5) 캡처 API ----------
  window.__info = { ready: true, backend: isWebGPU ? 'webgpu' : 'webgl2', ss: SS, three: THREE.REVISION, typegpu: tgpuInfo, bootMs: Math.round(performance.now() - bootT0), frames: FRAMES, fps: FPS, duration: DURATION, tokens: tokens.TOKEN_N };
  window.__renderFrame = (i) => renderFrame(i);
  window.__renderAt = (t) => renderFrame(Math.round(t * FPS), { awaitPresent: true });
  window.__preview = async (t) => { await renderFrame(Math.round((t ?? 0) * FPS)); return { ms: 0 }; };
  window.__bench = async () => {
    const times = [];
    for (const f of [18, 48, 88, 120, 150, 170, 190, 214, 236, 270]) {
      const a = performance.now();
      const st = updateAll(ctx, f);
      uGrain.value = (st.stepIdx * 31 + 7) % 4096;
      renderPipeline.render();
      await new Promise(r => requestAnimationFrame(r));
      times.push(Math.round(performance.now() - a));
    }
    return times;
  };
  window.__ctx = ctx;

  if (params.get('live') === '1') {
    let start = performance.now();
    const loop = async () => {
      const t = ((performance.now() - start) / 1000) % DURATION;
      await renderFrame(Math.floor(t * FPS), { awaitPresent: false });
      requestAnimationFrame(loop);
    };
    loop();
  } else {
    const initFrame = +(params.get('frame') || 0);
    await renderFrame(initFrame);
    log('initial frame rendered', initFrame);
  }
}

boot().catch((e) => {
  console.error(e);
  window.__info = { ready: false, error: String(e && e.stack || e) };
  const pre = document.createElement('pre'); pre.id = 'err'; pre.textContent = String(e && e.stack || e); document.body.appendChild(pre);
});
