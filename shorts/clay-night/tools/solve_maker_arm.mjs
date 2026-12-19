// tools/solve_maker_arm.mjs — v3.3 메이커 2관절 팔 + 손목 FK 역산 (오른쪽 팔, 왼쪽은 미러)
// 해석해: 팔꿈치를 지시 방향(어깨-손목 원 위)에 놓고 어깨/팔꿈치 오일러를 직접 계산, 손목 오일러는 원하는 손 방향에서 추출.
// usage: node tools/solve_maker_arm.mjs
import * as THREE from 'three/webgpu';
const SH = [0.325, 0.90, 0.0], L1 = 0.45, L2 = 0.42;
const V = (a) => new THREE.Vector3(a[0], a[1], a[2]);
const eul = (x, y, z) => new THREE.Euler(x, y, z, 'XYZ');
const rotX = (v, a) => v.clone().applyEuler(eul(-a, 0, 0));
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
function fk(sx, sz, ex, ez) {
  const esh = eul(sx, 0, sz);
  const el = V(SH).add(new THREE.Vector3(0, -L1, 0).applyEuler(esh));
  const eel = eul(ex, 0, ez);
  const arm = new THREE.Matrix4().makeRotationFromEuler(esh).multiply(new THREE.Matrix4().makeRotationFromEuler(eel));
  const wrist = el.clone().add(new THREE.Vector3(0, -L2, 0).applyEuler(eel).applyEuler(esh));
  return { wrist, el, arm };
}
function wristEuler(arm, F, P) {
  const f = F.clone().normalize();
  const p = P.clone().sub(f.clone().multiplyScalar(P.dot(f))).normalize();
  const ey = f.clone().negate(), ez = p.clone();
  const ex = ey.clone().cross(ez).normalize();
  const H = new THREE.Matrix4().makeBasis(ex, ey, ez);
  const Rw = arm.clone().transpose().multiply(H);
  const e = new THREE.Euler().setFromRotationMatrix(Rw, 'XYZ');
  return [e.x, e.y, e.z];
}
const poses = {
  // name: { t: wrist target root-local, lean, dir: elbow offset direction (root-local), F: fingers dir, P: palm normal, near: 손목 오일러 보간 연속성을 위한 기준 해(같은 자세의 앱 포즈 키 해를 의도적으로 사용) }
  type:       { near: [2.95, 0.10, 2.70], t: [0.148, 0.232, 0.500], lean: 0.155, dir: [0.85, -0.45, -0.25], F: [-0.05, -0.80, 0.60], P: [0, -0.60, -0.80] },
  typeTap:    { near: [2.95, 0.10, 2.70], t: [0.148, 0.210, 0.503], lean: 0.155, dir: [0.85, -0.45, -0.25], F: [-0.05, -0.88, 0.48], P: [0, -0.48, -0.88] },
  // v3.2: 엔터 키 위로 오른손을 어깨·머리 옆 높이(y 1.08)까지 들어올리는 명확한 windup — 실루엣이 몸통 밖으로 나와 "배 앞 맴돎" 제거
  enterUp:    { near: [2.9, 0.1, 2.6], t: [0.46, 1.08, 0.25], lean: 0.050, dir: [0.30, -0.85, 0.25], F: [0.05, -0.30, 0.95], P: [0, -0.95, -0.30] },
  // v3.2: 손끝이 코랄 엔터 키 상면에 실제로 닿도록 (손끝 root-local ≈ [0.109,0.105,0.633] → world 엔터 키 중심)
  enterDown:  { near: [2.947, 0.116, 2.527], t: [0.119, 0.218, 0.481], lean: 0.050, dir: [0.85, -0.45, -0.25], F: [-0.05, -0.62, 0.78], P: [0, -0.78, -0.62] },
  hover:      { near: [2.99, 0.10, 2.69], t: [0.175, 0.268, 0.470], lean: 0.120, dir: [0.85, -0.42, -0.28], F: [-0.05, -0.62, 0.78], P: [0, -0.78, -0.62] },
  // v3.2: 양손을 실제 볼에 대고 팔꿈치를 몸 안쪽·아래로 (기존 elbow x 0.65 → 0.36). 손가락은 바깥 위로 기울여 안경 렌즈 뒤로 들어가지 않게.
  cheek:      { near: [1.1, -0.7, 0.2], t: [0.232, 1.276, 0.258], lean: 0.057, dir: [0.30, -0.88, 0.25], F: [0.22, 0.93, 0.28], P: [-0.85, 0.03, -0.53] },
  clapClosed: { near: [1.3, 0.2, 0.6], t: [0.102, 0.843, 0.405], lean: 0.050, dir: [0.80, -0.50, 0.10], F: [0, 0.90, 0.44], P: [-1, 0, 0.05] },
  clapOpen:   { near: [1.3, 0.2, 0.6], t: [0.272, 0.852, 0.392], lean: 0.050, dir: [0.80, -0.50, 0.10], F: [0, 0.90, 0.44], P: [-0.92, 0, 0.39] },
  cheer:      { near: [1.3, 0.2, 0.6], t: [0.505, 1.640, 0.090], lean: 0.000, dir: [0.95, -0.10, -0.12], F: [0.30, 0.94, 0.12], P: [0.10, 0.05, 1.0] },
};
function solve(name, spec) {
  const T = rotX(V(spec.t), spec.lean);
  const S0 = V(SH);
  const d = T.clone().sub(S0); const dd = d.length();
  const a = (L1 * L1 - L2 * L2 + dd * dd) / (2 * dd);
  const rCirc = Math.sqrt(Math.max(0, L1 * L1 - a * a));
  const du = d.clone().normalize();
  const M = S0.clone().add(d.clone().multiplyScalar(a / dd));
  const dir = V(spec.dir);
  const dirP = dir.sub(du.clone().multiplyScalar(dir.dot(du))).normalize();
  const H = M.clone().add(dirP.clone().multiplyScalar(rCirc));
  // shoulder: u = (E-S)/L1 = (sin sz, -cos sz cos sx, -cos sz sin sx)
  const u = H.clone().sub(S0).divideScalar(L1);
  const sz = Math.asin(clamp(u.x, -1, 1));
  const cz = Math.cos(sz);
  let sx;
  if (Math.abs(cz) < 1e-4) sx = 0; else sx = Math.atan2(-u.z / cz, -u.y / cz);
  // forearm: g = R_sh^T f = (sin ez, -cos ez cos ex, -cos ez sin ex)
  const Rsh = new THREE.Matrix4().makeRotationFromEuler(eul(sx, 0, sz));
  const f = T.clone().sub(H).divideScalar(L2).transformDirection(Rsh.clone().transpose());
  const ez = Math.asin(clamp(f.x, -1, 1));
  const cez = Math.cos(ez);
  let ex;
  if (Math.abs(cez) < 1e-4) ex = 0; else ex = Math.atan2(-f.z / cez, -f.y / cez);
  const r = fk(sx, sz, ex, ez);
  let w = wristEuler(r.arm, rotX(V(spec.F), spec.lean), rotX(V(spec.P), spec.lean));
  const near = spec.near || [0, 0, 0];
  const wrapNear = (a, n) => { while (a - n > Math.PI) a -= 2 * Math.PI; while (a - n < -Math.PI) a += 2 * Math.PI; return a; };
  const dist = (c) => c.reduce((s2, x, i) => s2 + (wrapNear(x, near[i]) - near[i]) ** 2, 0);
  const cands = [w, [w[0] + Math.PI, Math.PI - w[1], w[2] + Math.PI]].map(c => c.map((x, i) => wrapNear(x, near[i])));
  w = dist(cands[1]) < dist(cands[0]) ? cands[1] : cands[0];
  const fm = (x) => x.toFixed(3);
  console.log(name.padEnd(10), `{ sx: ${fm(sx)}, sz: ${fm(sz)}, ex: ${fm(ex)}, ez: ${fm(ez)}, wx: ${fm(w[0])}, wy: ${fm(w[1])}, wz: ${fm(w[2])} },`);
  console.log('           err wrist', r.wrist.distanceTo(T).toFixed(4), 'elbow', r.el.distanceTo(H).toFixed(4), '| wrist', r.wrist.toArray().map(fm).join(','), 'elbow', r.el.toArray().map(fm).join(','));
}
for (const [k, v] of Object.entries(poses)) solve(k, v);
