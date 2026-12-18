// src/tokens.js — 클레이 토큰 블록 60개: 노트북 화면 선반 → 튀어나와 행진 → 포털 주위 궤도
// 참고: V1(OpenCode 56T)의 화면 속 블록·행진·토큰 카운터, V2의 포털/서브에이전트 상징을 점토 블록으로 재해석.
import * as THREE from 'three/webgpu';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const TAU = Math.PI * 2;
const FPS_STEP = 12;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
const seg = (t, a, b) => clamp((t - a) / (b - a));
function h01(seed, step, salt) {
  const v = Math.sin(seed * 127.1 + step * 311.7 + salt * 74.7) * 43758.5453;
  return v - Math.floor(v);
}

export const TOKEN_N = 60;
const INITIAL_SCREEN = 18; // 3 rows × 6 cols
const PALETTE = ['#ff6b4a', '#ffc247', '#2fbf9a', '#3d8fe8', '#9a6be0', '#ff8fab', '#f2e6ce', '#e8782e', '#4b5fc9', '#ef5468'];
const GLYPH_KINDS = ['chevron', 'ring', 'star', 'plus', 'bars', 'box'];
const SCREEN_COLS = 6, SCREEN_ROWS = 3;
const ROW_Y = [0.856, 0.647, 0.438]; // lid 로컬 y: 스크린 캔버스 선반(px 286/384/482)에 토큰이 서는 높이
const COL_X = [-0.65, -0.39, -0.13, 0.13, 0.39, 0.65];
const SCREEN_Z = 0.098;

// 포털 중심(월드) — set.js의 portal과 동일 좌표
export const PORTAL = { x: 0.18, y: 0.92, z: 0.30 };

function glyphGeometry(kind) {
  const zf = 0.046; // 블록 앞면(z=0.0425) 밖으로 살짝 돋음
  const parts = [];
  const box = (w, h, d, x, y, rz = 0) => {
    const g = new THREE.BoxGeometry(w, h, d);
    g.rotateZ(rz); g.translate(x, y, zf);
    parts.push(g.toNonIndexed());
  };
  if (kind === 'chevron') { box(0.064, 0.019, 0.018, -0.008, 0.017, -0.72); box(0.064, 0.019, 0.018, -0.008, -0.017, 0.72); }
  else if (kind === 'ring') { const t = new THREE.TorusGeometry(0.031, 0.011, 8, 22); t.translate(0, 0, zf); parts.push(t.toNonIndexed()); }
  else if (kind === 'star') { for (let i = 0; i < 3; i++) box(0.082, 0.016, 0.018, 0, 0, i * Math.PI / 3); }
  else if (kind === 'plus') { box(0.078, 0.019, 0.018, 0, 0); box(0.019, 0.078, 0.018, 0, 0); }
  else if (kind === 'bars') { box(0.07, 0.017, 0.018, 0, 0.024); box(0.07, 0.017, 0.018, 0, -0.024); }
  else { // box (네모 프레임 + 가운데 점)
    box(0.072, 0.017, 0.018, 0, 0.032); box(0.072, 0.017, 0.018, 0, -0.032);
    box(0.017, 0.048, 0.018, -0.0275, 0); box(0.017, 0.048, 0.018, 0.0275, 0);
    box(0.026, 0.026, 0.018, 0, 0);
  }
  // uv가 없는 지오메트리(토러스/박스 모두 uv 있음) 정리 후 병합
  const merged = mergeGeometries(parts, false);
  merged.computeVertexNormals();
  return merged;
}

// 타원 행진 경로(잠자리 매트 위, 앞쪽을 왼→오른쪽으로 지나감)
const LANE = { cx: 0.14, cz: 0.92, rx: [1.55, 1.30], rz: [0.47, 0.37] };
const V_LOOP = 0.42; // loops / sec
const SLOTS = TOKEN_N / 2;

export function createTokens(mats, set) {
  const lid = set.lid;
  lid.updateWorldMatrix(true, false);
  const lidM = lid.matrixWorld.clone();
  const lidQ = new THREE.Quaternion().setFromRotationMatrix(lidM);

  const blockGeo = new RoundedBoxGeometry(0.15, 0.19, 0.085, 3, 0.036);
  const blockMat = mats.clay('#ffffff', { repeat: [1.1, 1.1], normalScale: 0.9, roughness: 0.58, clearcoat: 0.10, clearcoatRoughness: 0.5 });
  const glyphMat = mats.clay('#fff0d2', { repeat: [0.7, 0.7], normalScale: 0.4, roughness: 0.42, clearcoat: 0.28, emissive: '#ffcf8a', emissiveIntensity: 0.32 });

  const blocks = new THREE.InstancedMesh(blockGeo, blockMat, TOKEN_N);
  blocks.castShadow = true; blocks.receiveShadow = true; blocks.frustumCulled = false;
  blocks.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  set.scene.add(blocks);

  // 글리프 종류별 InstancedMesh
  const glyphLists = GLYPH_KINDS.map(() => []);
  const glyphMeshes = GLYPH_KINDS.map((kind, gi) => {
    const m = new THREE.InstancedMesh(glyphGeometry(kind), glyphMat, TOKEN_N);
    m.castShadow = false; m.receiveShadow = false; m.frustumCulled = false;
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    set.scene.add(m);
    return m;
  });

  // 토큰별 불변 데이터
  const parts = [];
  const col = new THREE.Color();
  for (let k = 0; k < TOKEN_N; k++) {
    const gi = (k * 5 + Math.floor(k / 3)) % GLYPH_KINDS.length;
    const colorHex = PALETTE[(k * 7 + Math.floor(k / 6)) % PALETTE.length];
    col.set(colorHex);
    blocks.setColorAt(k, col);
    const glyphSlot = glyphLists[gi].length;
    glyphLists[gi].push(k);
    const row = Math.floor(k / SCREEN_COLS), c = k % SCREEN_COLS;
    const isInitial = k < INITIAL_SCREEN;
    // 화면 위 시작 위치 (lid 로컬)
    const localStart = isInitial
      ? new THREE.Vector3(COL_X[c], ROW_Y[row], SCREEN_Z + (k % 3) * 0.008)
      : new THREE.Vector3(-0.70 + h01(k, 3, 1) * 1.40, 0.40 + h01(k, 3, 2) * 0.52, SCREEN_Z + 0.01);
    const startWorld = localStart.clone().applyMatrix4(lidM);
    const launchT = isInitial
      ? 2.50 + row * 0.09 + (c % 3) * 0.052 + (c >= 3 ? 0.03 : 0)
      : 2.56 + ((k - INITIAL_SCREEN) / (TOKEN_N - INITIAL_SCREEN)) * 1.58;
    const flightDur = 0.46 + (h01(k, 5, 1) - 0.5) * 0.08;
    const lane = k % 2, slot = Math.floor(k / 2);
    const tLand = launchT + flightDur;
    const uAtLand = slot / SLOTS + (lane ? 0.5 / SLOTS : 0);
    const uBase = uAtLand - (tLand - 2.0) * V_LOOP;
    parts.push({
      lane, slot, uBase,
      k, gi, glyphSlot, isInitial, launchT, flightDur,
      startWorld, localStart,
      screenYaw: isInitial ? (c - 2.5) * 0.035 : (h01(k, 7, 1) - 0.5) * 0.3,
      arcH: 0.58 + h01(k, 9, 1) * 0.42,
      arcZ: 0.10 + h01(k, 9, 2) * 0.30,
      spin: (h01(k, 11, 1) > 0.5 ? 1 : -1) * (1.2 + h01(k, 11, 2) * 1.2),
      hopPhase: h01(k, 13, 1) * TAU,
      band: (k * 5 + 1) % 3,
      orbitBase: (k / TOKEN_N) * TAU * 3.0 + h01(k, 15, 1) * 0.6,
      orbitZ: 0.04 + ((k * 11) % 5) * 0.052,
      seed: 100 + k * 1.37,
      sc: 1.04 + h01(k, 17, 1) * 0.10,
    });
  }
  blocks.instanceColor.needsUpdate = true;
  glyphMeshes.forEach((m, gi) => { m.count = glyphLists[gi].length; });

  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), S = new THREE.Vector3();
  const E = new THREE.Euler(), Q2 = new THREE.Quaternion(), P2 = new THREE.Vector3();
  const laneEnd = new THREE.Vector3();
  const LM = new THREE.Matrix4(), QT = new THREE.Quaternion();
  const ORB_P = new THREE.Vector3(PORTAL.x, PORTAL.y, PORTAL.z);

  function screenMatrix(p, ts, stepIdx, out) {
    // 화면 선반 위: lid 로컬 변환 → 월드
    const jiggle = ts > 1.333 ? Math.exp(-(ts - 1.333) * 5.5) : 0;
    const idleBob = 0.004 * Math.sin(ts * 6.0 + p.k * 1.7);
    const jy = jiggle * 0.035 * Math.abs(Math.sin((ts - 1.333) * 36 + p.k));
    E.set((h01(p.seed, stepIdx, 2) - 0.5) * 0.04, p.screenYaw + (h01(p.seed, stepIdx, 1) - 0.5) * 0.05, (h01(p.seed, stepIdx, 3) - 0.5) * 0.04);
    Q.setFromEuler(E);
    P.copy(p.localStart); P.y += idleBob + jy;
    const sc = 1.07 + jiggle * 0.045 * Math.sin((ts - 1.333) * 30 + p.k);
    S.set(sc, sc, sc);
    LM.compose(P, Q, S);
    out.multiplyMatrices(lidM, LM);
    return out;
  }

  function baseMarchQuat(p, t, outQ, outPos) {
    // 행진 경로(호핑 전)와 자세 — 토큰별 고정 위상 uBase + 흐름
    const u = ((p.uBase + (t - 2.0) * V_LOOP) % 1 + 1) % 1;
    const a = -TAU * u;
    const x = LANE.cx + LANE.rx[p.lane] * Math.sin(a);
    const z = LANE.cz - LANE.rz[p.lane] * Math.cos(a);
    const yaw = Math.atan2(Math.sin(a) * LANE.rx[p.lane], -Math.cos(a) * LANE.rz[p.lane]);
    outPos.set(x, 0.037, z);
    E.set(0, yaw, 0);
    outQ.setFromEuler(E);
    return outPos;
  }

  function orbitPos(k, p, t, outPos, outQ) {
    const R = 0.72 + p.band * 0.145;
    const dir = 1;
    const th = p.orbitBase + dir * 2.25 * (t - 5.15) + p.band * 0.7;
    outPos.set(ORB_P.x + R * Math.cos(th), ORB_P.y + R * 0.80 * Math.sin(th), ORB_P.z + p.orbitZ + 0.07 * Math.sin(th * 2 + k));
    const yaw = 0.32 * Math.sin(th * 0.8 + k * 0.9);
    const roll = 0.16 * Math.sin(th * 1.6 + k);
    E.set(0.05 * Math.sin(th + k), yaw, roll);
    outQ.setFromEuler(E);
    return outPos;
  }

  function update(ts) {
    const t = ts;
    const stepIdx = Math.round(t * FPS_STEP);
    for (let k = 0; k < TOKEN_N; k++) {
      const p = parts[k];
      const m = M; // 최종 행렬
      let visible = true;

      if (t < p.launchT) {
        if (p.isInitial) {
          screenMatrix(p, t, stepIdx, m);
        } else {
          visible = false;
        }
      } else {
        const tLand = p.launchT + p.flightDur;
        if (t < tLand) {
          // 화면 → 매트로 포물선 비행
          const e = (t - p.launchT) / p.flightDur;
          baseMarchQuat(p, tLand, Q2, laneEnd);
          const halfH = 0.095 * p.sc;
          laneEnd.y += halfH;
          P.lerpVectors(p.startWorld, laneEnd, smooth(e));
          const arc = 4 * e * (1 - e);
          P.y += p.arcH * arc;
          P.z += p.arcZ * arc;
          // 회전: 화면 자세 → 행진 자세로 텀블링
          E.set(0, p.screenYaw, 0); Q.setFromEuler(E).premultiply(lidQ);
          const pitch = p.spin * e * (1 - e) * 4 * 0.9;
          QT.setFromEuler(E.set(pitch, 0, 0.35 * p.spin * Math.sin(Math.PI * e)));
          Q2.multiply(QT);
          Q.slerp(Q2, smooth(e));
          const sc = p.isInitial
            ? lerp(1.07, p.sc, smooth(e)) * (1 + 0.10 * Math.sin(Math.PI * e))
            : p.sc * (0.55 + 0.45 * smooth(clamp(e / 0.35))) * (1 + 0.12 * Math.sin(Math.PI * e));
          S.set(sc, sc, sc);
          P.x += (h01(p.seed, stepIdx, 4) - 0.5) * 0.004;
          m.compose(P, Q, S);
        } else if (t < 5.15) {
          // 행진
          baseMarchQuat(p, t, Q, P);
          const halfH = 0.095 * p.sc;
          const hop = 0.052 * Math.abs(Math.sin(Math.PI * 3.0 * (t - 2.0) + p.hopPhase + (p.k % 2) * 1.2));
          P.y += halfH + hop;
          E.set(0.06 * Math.sin(Math.PI * 3.0 * t + p.hopPhase), 0, 0.07 * Math.sin(Math.PI * 1.5 * t + p.hopPhase));
          Q.multiply(Q2.setFromEuler(E));
          const sc = p.sc;
          S.set(sc, sc, sc);
          P.x += (h01(p.seed, stepIdx, 4) - 0.5) * 0.005;
          P.z += (h01(p.seed, stepIdx, 5) - 0.5) * 0.004;
          m.compose(P, Q, S);
        } else {
          // 포털 궤도 (5.15–5.85 전환)
          const w = smooth(seg(t, 5.15, 5.86));
          baseMarchQuat(p, t, Q, P);
          const halfH = 0.095 * p.sc;
          const hop = 0.052 * Math.abs(Math.sin(Math.PI * 3.0 * t + p.hopPhase));
          P.y += halfH * (1 - w) + hop * (1 - w);
          orbitPos(k, p, t, P2, Q2);
          P.lerp(P2, w);
          Q.slerp(Q2, w);
          const sc = lerp(p.sc, 0.95, w);
          S.set(sc, sc, sc);
          P.x += (h01(p.seed, stepIdx, 4) - 0.5) * 0.006;
          P.y += (h01(p.seed, stepIdx, 6) - 0.5) * 0.006;
          m.compose(P, Q, S);
        }
      }

      if (!visible) {
        P.set(0, -30, 0); S.set(0.0001, 0.0001, 0.0001); Q.identity();
        m.compose(P, Q, S);
      }
      blocks.setMatrixAt(k, m);
      glyphMeshes[p.gi].setMatrixAt(p.glyphSlot, m);
    }
    blocks.instanceMatrix.needsUpdate = true;
    glyphMeshes.forEach((g) => { g.instanceMatrix.needsUpdate = true; });
  }

  return { blocks, glyphMeshes, parts, update, TOKEN_N, PORTAL };
}
