// Teaser characters preview — original clay-style 3D characters (jeongho / lena) for a
// St. Petersburg winter New Year opening teaser. Kit-only (hw.kit.* + hw.kit.mesh custom geometry);
// deterministic, fixed inputs. Matte clay approximation only: final clay/toon shading (soft step,
// outline, AA) is Stage 11 scope, not engine work here.
// 5 shots: t0 wide two-shot, t1 jeongho close-up (no glasses), t2 lena close-up,
// t3 mystery two-shot (jeongho wears thin round silver wire glasses + old glowing matryoshka prop),
// t4 warm two-shot.
// 2026-12-15 redesign: friendly/magical clay-doll look. Lena's 3D protruding freckles are removed
// from the preview entirely (any freckle detail is deferred to very faint painted texture later).
const W = params.width;
const H = params.height;
const N = hw.frames();
const TAU = Math.PI * 2;
const cv = hw.canvas(W, H, [0.035, 0.055, 0.13, 1.0]);

function nrm3(x, y, z) {
  const l = Math.sqrt(x * x + y * y + z * z) || 1;
  return [x / l, y / l, z / l];
}

// low-poly ellipsoid with smooth analytical normals
function ell(rx, ry, rz, rings, cols) {
  rings = rings || 10;
  cols = cols || 18;
  const pos = [], nrm = [], idx = [];
  for (let i = 0; i <= rings; i++) {
    const th = Math.PI * i / rings;
    const cy = Math.cos(th), sr = Math.sin(th);
    for (let j = 0; j <= cols; j++) {
      const ph = TAU * j / cols;
      const ux = sr * Math.cos(ph), uy = cy, uz = sr * Math.sin(ph);
      pos.push(ux * rx, uy * ry, uz * rz);
      const n = nrm3(ux / rx, uy / ry, uz / rz);
      nrm.push(n[0], n[1], n[2]);
    }
  }
  const stride = cols + 1;
  for (let i = 0; i < rings; i++) {
    for (let j = 0; j < cols; j++) {
      const a = i * stride + j, b = a + 1, c = a + stride, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// circular/elliptical frustum along Y, centered at origin, optional flat caps
function cone(rbx, rbz, rtx, rtz, h, seg) {
  seg = seg || 18;
  const pos = [], nrm = [], idx = [];
  const yb = -h / 2, yt = h / 2;
  const drx = (rtx - rbx) / h, drz = (rtz - rbz) / h;
  for (let row = 0; row < 2; row++) {
    const y = row === 0 ? yb : yt;
    const rx = row === 0 ? rbx : rtx;
    const rz = row === 0 ? rbz : rtz;
    for (let j = 0; j <= seg; j++) {
      const ph = TAU * j / seg;
      const cs = Math.cos(ph), sn = Math.sin(ph);
      pos.push(rx * cs, y, rz * sn);
      let nx, ny, nz;
      if (rx < 1e-6 && rz < 1e-6) {
        nx = cs; ny = (rbx - rtx) / h; nz = sn;
      } else {
        nx = rz * cs;
        ny = -(drz * rx * sn * sn + drx * rz * cs * cs);
        nz = rx * sn;
      }
      const n = nrm3(nx, ny, nz);
      nrm.push(n[0], n[1], n[2]);
    }
  }
  const stride = seg + 1;
  for (let j = 0; j < seg; j++) {
    const a = j, b = j + 1, c = stride + j, e = stride + j + 1;
    idx.push(a, c, b, b, c, e);
  }
  // bottom cap (-y)
  const cb = pos.length / 3;
  pos.push(0, yb, 0); nrm.push(0, -1, 0);
  for (let j = 0; j < seg; j++) idx.push(cb, j, j + 1);
  // top cap (+y), skip degenerate apex
  if (rtx > 1e-6 || rtz > 1e-6) {
    const ct = pos.length / 3;
    pos.push(0, yt, 0); nrm.push(0, 1, 0);
    for (let j = 0; j < seg; j++) idx.push(ct, stride + j, stride + j + 1);
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// torus in the XY plane around the Z axis (rings on a face look toward +Z)
function torusZ(R, r, a0, a1, segA, segB) {
  segA = segA || 20;
  segB = segB || 8;
  const pos = [], nrm = [], idx = [];
  for (let i = 0; i <= segA; i++) {
    const ph = a0 + (a1 - a0) * i / segA;
    const cp = Math.cos(ph), sp = Math.sin(ph);
    for (let j = 0; j <= segB; j++) {
      const ps = TAU * j / segB;
      const cs = Math.cos(ps), sn = Math.sin(ps);
      const rr = R + r * cs;
      pos.push(rr * cp, rr * sp, r * sn);
      nrm.push(cs * cp, cs * sp, sn);
    }
  }
  const stride = segB + 1;
  for (let i = 0; i < segA; i++) {
    for (let j = 0; j < segB; j++) {
      const a = i * stride + j, b = a + 1, c = (i + 1) * stride + j, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// torus around the Y axis (collars, scarves, cuffs)
function torusY(R, r, segA, segB) {
  segA = segA || 20;
  segB = segB || 8;
  const pos = [], nrm = [], idx = [];
  for (let i = 0; i <= segA; i++) {
    const ph = TAU * i / segA;
    const cp = Math.cos(ph), sp = Math.sin(ph);
    for (let j = 0; j <= segB; j++) {
      const ps = TAU * j / segB;
      const cs = Math.cos(ps), sn = Math.sin(ps);
      const rr = R + r * cs;
      pos.push(rr * cp, r * sn, rr * sp);
      nrm.push(cs * cp, sn, cs * sp);
    }
  }
  const stride = segB + 1;
  for (let i = 0; i < segA; i++) {
    for (let j = 0; j < segB; j++) {
      const a = i * stride + j, b = a + 1, c = (i + 1) * stride + j, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// elliptical headband arc in the XY plane around Z (hugs an ellipsoidal head, no halo float)
function bandArc(rx, ry, r, a0, a1, segA, segB) {
  segA = segA || 26;
  segB = segB || 10;
  const pos = [], nrm = [], idx = [];
  for (let i = 0; i <= segA; i++) {
    const ph = a0 + (a1 - a0) * i / segA;
    const cp = Math.cos(ph), sp = Math.sin(ph);
    const nx0 = cp / rx, ny0 = sp / ry;
    const nl = Math.sqrt(nx0 * nx0 + ny0 * ny0) || 1;
    const nnx = nx0 / nl, nny = ny0 / nl;
    const cx = rx * cp, cy = ry * sp;
    for (let j = 0; j <= segB; j++) {
      const ps = TAU * j / segB;
      const cs = Math.cos(ps), sn = Math.sin(ps);
      pos.push(cx + nnx * r * cs, cy + nny * r * cs, r * sn * 1.15);
      nrm.push(nnx * cs, nny * cs, sn);
    }
  }
  const stride = segB + 1;
  for (let i = 0; i < segA; i++) {
    for (let j = 0; j < segB; j++) {
      const a = i * stride + j, b = a + 1, c = (i + 1) * stride + j, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// smooth deformed ellipsoid head: full cheeks lower-mid, softly narrowed chin
function shapeF(uy, jaw, cheek) {
  const low = uy < 0 ? Math.pow(-uy, 1.7) : 0;
  const c = Math.exp(-Math.pow((uy + 0.30) / 0.27, 2));
  return 1 + cheek * c - jaw * low;
}

function headGeom(rx, ry, rz, jaw, cheek, rings, cols) {
  rings = rings || 18;
  cols = cols || 28;
  const pos = [], nrm = [], idx = [];
  const P = [];
  for (let i = 0; i <= rings; i++) {
    const th = Math.PI * i / rings;
    const uy = Math.cos(th), sr = Math.sin(th);
    const f = shapeF(uy, jaw, cheek);
    const row = [];
    for (let j = 0; j < cols; j++) {
      const ph = TAU * j / cols;
      row.push([sr * Math.cos(ph) * f * rx, uy * ry, sr * Math.sin(ph) * f * rz]);
    }
    P.push(row);
  }
  const N = [];
  for (let i = 0; i <= rings; i++) {
    const row = [];
    const i0 = Math.max(0, i - 1), i1 = Math.min(rings, i + 1);
    for (let j = 0; j < cols; j++) {
      const j0 = (j + cols - 1) % cols, j1 = (j + 1) % cols;
      const a = P[i1][j], b = P[i0][j], c = P[i][j1], d = P[i][j0];
      const ux = c[0] - d[0], uy = c[1] - d[1], uz = c[2] - d[2];
      const vx = a[0] - b[0], vy = a[1] - b[1], vz = a[2] - b[2];
      let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      let l = Math.sqrt(nx * nx + ny * ny + nz * nz);
      if (l < 1e-9) { nx = 0; ny = 1; nz = 0; l = 1; }
      nx /= l; ny /= l; nz /= l;
      const q = P[i][j];
      if (nx * q[0] + ny * q[1] + nz * q[2] < 0) { nx = -nx; ny = -ny; nz = -nz; }
      row.push([nx, ny, nz]);
    }
    N.push(row);
  }
  for (let i = 0; i <= rings; i++) {
    for (let j = 0; j <= cols; j++) {
      const jj = j % cols;
      pos.push(P[i][jj][0], P[i][jj][1], P[i][jj][2]);
      nrm.push(N[i][jj][0], N[i][jj][1], N[i][jj][2]);
    }
  }
  const stride = cols + 1;
  for (let i = 0; i < rings; i++) {
    for (let j = 0; j < cols; j++) {
      const a = i * stride + j, b = a + 1, c = a + stride, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// smooth curved tapered lock/arc along a cubic bezier:
// mode 0 = full root tapering to a rounded point (hair locks), mode 1 = spindle (brows, lashes, smiles)
function lockGeom(p0, p1, p2, p3, rMid, flat, mode, segs, rad) {
  segs = segs || 14;
  rad = rad || 8;
  const pos = [], nrm = [], idx = [];
  let prevB = null;
  for (let i = 0; i <= segs; i++) {
    const t = i / segs, u = 1 - t;
    const cx = u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0];
    const cy = u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1];
    const cz = u * u * u * p0[2] + 3 * u * u * t * p1[2] + 3 * u * t * t * p2[2] + t * t * t * p3[2];
    const dx = 3 * u * u * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]);
    const dy = 3 * u * u * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]);
    const dz = 3 * u * u * (p1[2] - p0[2]) + 6 * u * t * (p2[2] - p1[2]) + 3 * t * t * (p3[2] - p2[2]);
    const d = nrm3(dx, dy, dz);
    // in-plane width axis B = d x Z (falls back to X if lock runs along Z)
    let bx = d[1], by = -d[0], bz = 0;
    let bl = Math.sqrt(bx * bx + by * by);
    if (bl < 0.05) { bx = 1; by = 0; bz = 0; bl = 1; }
    bx /= bl; by /= bl; bz /= bl;
    if (prevB && (bx * prevB[0] + by * prevB[1] + bz * prevB[2]) < 0) { bx = -bx; by = -by; bz = -bz; }
    prevB = [bx, by, bz];
    // thickness axis D = B x d
    const tx = by * d[2] - bz * d[1], ty = bz * d[0] - bx * d[2], tz = bx * d[1] - by * d[0];
    const tl = Math.sqrt(tx * tx + ty * ty + tz * tz) || 1;
    const txx = tx / tl, tyy = ty / tl, tzz = tz / tl;
    let rr;
    if (mode === 1) rr = rMid * Math.pow(Math.max(0, Math.sin(Math.PI * (0.03 + 0.94 * t))), 0.55);
    else rr = rMid * Math.pow(Math.max(0, 1 - t), 0.48);
    if (rr < 0.0012) rr = 0.0012;
    for (let j = 0; j <= rad; j++) {
      const a = TAU * j / rad;
      const cs = Math.cos(a), sn = Math.sin(a);
      pos.push(cx + bx * cs * rr + txx * sn * rr * flat,
               cy + by * cs * rr + tyy * sn * rr * flat,
               cz + bz * cs * rr + tzz * sn * rr * flat);
      const nx = bx * cs + txx * (sn / flat);
      const ny = by * cs + tyy * (sn / flat);
      const nz = bz * cs + tzz * (sn / flat);
      const nn = nrm3(nx, ny, nz);
      nrm.push(nn[0], nn[1], nn[2]);
    }
  }
  const stride = rad + 1;
  for (let i = 0; i < segs; i++) {
    for (let j = 0; j < rad; j++) {
      const a = i * stride + j, b = a + 1, c = a + stride, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return { pos: pos, nrm: nrm, idx: idx };
}

// front z of the deformed head surface at (x, y)
function faceZ(Hd, x, y) {
  const uy = (y - Hd.cy) / Hd.ry;
  const f = shapeF(uy, Hd.jaw, Hd.cheek);
  const ux = x / (f * Hd.rx);
  const q = 1 - ux * ux - uy * uy;
  return q > 0 ? Hd.rz * f * Math.sqrt(q) : 0;
}

function boxg(w, h, d) { return hw.kit.primitives.box(w, h, d); }

// ---- material/mesh registry ---------------------------------------------------------------
const MESH = {};
function def(name, geom, color, opts) {
  const o = opts || {};
  const mesh = hw.kit.mesh({ geom: geom });
  const mat = { mesh: mesh, color: color, emissive: o.emissive || 0 };
  if (o.specular !== undefined) { mat.specular = o.specular; mat.shininess = o.shininess; }
  hw.kit.material(mat);
  MESH[name] = mesh;
  return mesh;
}

const draws = [];
function addDraw(out, mesh, x, y, z, rx, ry, rz, s) {
  out.push({
    m: mesh,
    p: [x || 0, y || 0, z || 0],
    r: [rx || 0, ry || 0, rz || 0],
    s: s === undefined ? 1 : s
  });
}
function put(mesh, x, y, z, rx, ry, rz, s) {
  addDraw(draws, mesh, x, y, z, rx, ry, rz, s);
}
function local(mesh, x, y, z, rx, ry, rz, s) {
  return { m: mesh, p: [x || 0, y || 0, z || 0], r: [rx || 0, ry || 0, rz || 0], s: s === undefined ? 1 : s };
}
// place a character part list into out, uniformly scaled around the ground plane (y=0) so
// k=1.0 is jeongho (172cm) and k=157/172=0.913 is lena (157cm) with both pairs of boots on y~0.
function placeChar(baseX, baseZ, yaw, list, out, k) {
  const sc = k === undefined ? 1 : k;
  const c = Math.cos(yaw), s = Math.sin(yaw);
  for (let i = 0; i < list.length; i++) {
    const q = list[i];
    const wx = q.p[0] * c + q.p[2] * s;
    const wz = -q.p[0] * s + q.p[2] * c;
    out.push({
      m: q.m,
      p: [baseX + wx * sc, q.p[1] * sc, baseZ + wz * sc],
      r: [q.r[0], q.r[1] + yaw, q.r[2]],
      s: q.s * sc
    });
  }
}

// ---- shared palettes ----------------------------------------------------------------------
const EYE_W = [0.99, 0.98, 0.96];
const PUPIL = [0.05, 0.045, 0.05];
const GLINT = [1.0, 1.0, 1.0];
const BOOT = [0.40, 0.25, 0.15];
const SNOW = [0.68, 0.78, 0.92];

// ============================ JEONGHO (Korean man, ~172cm) =================================
const MAN_SKIN = [0.95, 0.79, 0.67];
const MAN_SKIN_SH = [0.925, 0.745, 0.625];
const MAN_HAIR = [0.095, 0.09, 0.115];
const MAN_HAIR_HI = [0.15, 0.14, 0.18];
const MAN_COAT = [0.23, 0.26, 0.22];
const MAN_COAT_DK = [0.15, 0.185, 0.16];
const SHEAR = [0.50, 0.34, 0.19];
const MAN_CREAM = [0.95, 0.89, 0.76];
const MAN_SCARF = [0.18, 0.21, 0.31];
const MAN_PANTS = [0.16, 0.17, 0.21];
const MAN_GLOVE = [0.14, 0.15, 0.18];
const MAN_IRIS_RIM = [0.11, 0.07, 0.05];
const MAN_IRIS = [0.24, 0.15, 0.095];
const MAN_LASH = [0.10, 0.068, 0.06];
const MAN_BROW = [0.11, 0.085, 0.08];
const MAN_LIP = [0.70, 0.41, 0.37];
const SILVER = [0.78, 0.81, 0.86];

const JH = { cy: 1.77, rx: 0.225, ry: 0.235, rz: 0.212, jaw: 0.22, cheek: 0.03 };
const J_EYE_X = 0.083, J_EYE_Y = 1.802;

def("m_boot_shaft", ell(0.10, 0.13, 0.10), BOOT);
def("m_boot_foot", ell(0.11, 0.072, 0.17), BOOT);
def("m_boot_cuff", ell(0.112, 0.038, 0.112), MAN_COAT_DK);
def("m_leg", cone(0.08, 0.08, 0.092, 0.092, 0.48, 12), MAN_PANTS);
def("m_coat", cone(0.345, 0.235, 0.305, 0.21, 0.80, 22), MAN_COAT);
def("m_hem", cone(0.355, 0.245, 0.345, 0.238, 0.10, 22), MAN_COAT_DK);
def("m_zipper", boxg(0.028, 0.70, 0.025), MAN_COAT_DK);
def("m_sweater", ell(0.072, 0.095, 0.026, 8, 14), MAN_CREAM);
def("m_pocket", boxg(0.13, 0.12, 0.03), MAN_COAT_DK);
def("m_shear_lapel", ell(0.048, 0.095, 0.028, 8, 14), SHEAR);
def("m_shear_collar", torusY(0.208, 0.068, 22, 9), SHEAR);
def("m_scarf", torusY(0.148, 0.052, 22, 9), MAN_SCARF);
def("m_scarf_tail", lockGeom([-0.06, 1.50, 0.165], [-0.085, 1.42, 0.205], [-0.075, 1.33, 0.225], [-0.065, 1.24, 0.215], 0.044, 0.36, 1, 12, 8), MAN_SCARF);
def("m_sleeve", cone(0.10, 0.10, 0.112, 0.112, 0.56, 14), MAN_COAT);
def("m_cuff", ell(0.104, 0.04, 0.104, 8, 14), MAN_COAT_DK);
def("m_glove", ell(0.082, 0.098, 0.088, 10, 14), MAN_GLOVE);
def("m_neck", cone(0.088, 0.088, 0.082, 0.082, 0.16, 12), MAN_SKIN);
def("m_head", headGeom(JH.rx, JH.ry, JH.rz, JH.jaw, JH.cheek, 20, 30), MAN_SKIN);
def("m_ear", ell(0.032, 0.052, 0.030, 8, 12), MAN_SKIN);
def("m_sclera", ell(0.044, 0.044, 0.014, 10, 16), EYE_W);
def("m_iris_rim", ell(0.027, 0.030, 0.008, 10, 16), MAN_IRIS_RIM);
def("m_iris", ell(0.024, 0.027, 0.008, 10, 16), MAN_IRIS);
def("m_pupil", ell(0.011, 0.014, 0.006, 8, 12), PUPIL);
def("m_glint", ell(0.008, 0.0095, 0.0035, 8, 12), GLINT, { emissive: 0.25 });
def("m_glint_s", ell(0.004, 0.0045, 0.0025, 6, 10), GLINT, { emissive: 0.2 });
def("m_lash", torusZ(0.046, 0.0045, Math.PI * 0.17, Math.PI * 0.83, 16, 6), MAN_LASH);
def("m_nose", ell(0.019, 0.021, 0.015, 10, 14), MAN_SKIN_SH);
// brows and smiles: smooth spindle arcs (thin, tapered ends)
function browGeom(Hd, side, y0, yPeak, y1, xIn, xOut, r) {
  const xm = (xIn + xOut) / 2;
  const p0 = [side * xIn, y0, faceZ(Hd, side * xIn, y0) + 0.006];
  const p1 = [side * (xIn + (xm - xIn) * 0.6), yPeak, faceZ(Hd, side * xm, yPeak) + 0.011];
  const p2 = [side * (xm + (xOut - xm) * 0.4), yPeak - 0.002, faceZ(Hd, side * xOut, y1) + 0.008];
  const p3 = [side * xOut, y1, faceZ(Hd, side * xOut, y1) + 0.004];
  return lockGeom(p0, p1, p2, p3, r, 0.62, 1, 12, 6);
}
function smileGeom(Hd, yCorner, yDip, halfW, r, flat) {
  const p0 = [-halfW, yCorner, faceZ(Hd, -halfW, yCorner) + 0.005];
  const p1 = [-halfW * 0.42, yDip, faceZ(Hd, 0, yDip) + 0.012];
  const p2 = [halfW * 0.42, yDip, faceZ(Hd, 0, yDip) + 0.012];
  const p3 = [halfW, yCorner, faceZ(Hd, halfW, yCorner) + 0.005];
  return lockGeom(p0, p1, p2, p3, r, flat, 1, 16, 7);
}
const m_browL = browGeom(JH, -1, 1.855, 1.863, 1.850, 0.036, 0.145, 0.0050);
const m_browR = browGeom(JH, 1, 1.855, 1.863, 1.850, 0.036, 0.145, 0.0050);
def("m_brow_l", m_browL, MAN_BROW);
def("m_brow_r", m_browR, MAN_BROW);
def("m_smile", smileGeom(JH, 1.712, 1.700, 0.040, 0.0046, 0.85), MAN_LIP);

// short hair: smooth cap + side-swept layered fringe locks
def("m_hair_cap", ell(0.252, 0.218, 0.232, 16, 26), MAN_HAIR);
def("m_hair_back", ell(0.232, 0.195, 0.125, 12, 20), MAN_HAIR);
def("m_hair_lock1", lockGeom([-0.06, 2.05, 0.045], [0.05, 2.03, 0.11], [0.16, 1.97, 0.145], [0.214, 1.865, 0.075], 0.066, 0.6, 0, 16, 9), MAN_HAIR);
def("m_hair_lock2", lockGeom([-0.075, 2.045, 0.05], [-0.145, 2.01, 0.115], [-0.20, 1.945, 0.135], [-0.224, 1.85, 0.075], 0.056, 0.6, 0, 16, 9), MAN_HAIR);
def("m_hair_lock3", lockGeom([-0.02, 2.052, 0.06], [0.035, 2.01, 0.13], [0.085, 1.95, 0.165], [0.11, 1.885, 0.15], 0.040, 0.52, 0, 14, 8), MAN_HAIR);
def("m_hair_lock4", lockGeom([0.01, 2.035, 0.07], [0.08, 1.99, 0.14], [0.155, 1.94, 0.15], [0.195, 1.88, 0.11], 0.036, 0.52, 0, 14, 8), MAN_HAIR);
def("m_hair_crown", lockGeom([-0.12, 2.025, 0.0], [-0.02, 2.06, 0.07], [0.10, 2.04, 0.08], [0.19, 1.97, 0.06], 0.052, 0.5, 0, 14, 8), MAN_HAIR);
def("m_hair_sideL", lockGeom([-0.215, 1.94, 0.06], [-0.245, 1.86, 0.07], [-0.242, 1.79, 0.06], [-0.215, 1.735, 0.035], 0.038, 0.65, 0, 12, 8), MAN_HAIR);
def("m_hair_sideR", lockGeom([0.215, 1.94, 0.06], [0.245, 1.86, 0.07], [0.242, 1.79, 0.06], [0.215, 1.735, 0.035], 0.038, 0.65, 0, 12, 8), MAN_HAIR);
def("m_hair_hi1", lockGeom([0.0, 2.055, 0.085], [0.07, 2.015, 0.135], [0.135, 1.965, 0.155], [0.175, 1.91, 0.135], 0.011, 0.42, 0, 12, 6), MAN_HAIR_HI);
def("m_hair_hi2", lockGeom([-0.085, 2.035, 0.09], [-0.13, 2.0, 0.13], [-0.17, 1.95, 0.143], [-0.195, 1.895, 0.125], 0.010, 0.42, 0, 12, 6), MAN_HAIR_HI);

// thin round silver wire glasses: separate draw list, mystery moments only (t3)
def("m_ring", torusZ(0.061, 0.0068, 0, TAU, 26, 7), SILVER, { specular: 1.2, shininess: 48 });
def("m_bridge", boxg(0.044, 0.007, 0.007), SILVER, { specular: 1.2, shininess: 48 });
def("m_temple", boxg(0.007, 0.007, 0.235), SILVER, { specular: 1.2, shininess: 48 });

const manParts = [
  // boots
  local(MESH.m_boot_shaft, -0.15, 0.135, 0.0),
  local(MESH.m_boot_shaft, 0.15, 0.135, 0.0),
  local(MESH.m_boot_foot, -0.15, 0.068, 0.065),
  local(MESH.m_boot_foot, 0.15, 0.068, 0.065),
  local(MESH.m_boot_cuff, -0.15, 0.25, 0.0),
  local(MESH.m_boot_cuff, 0.15, 0.25, 0.0),
  // legs + parka
  local(MESH.m_leg, -0.145, 0.51, 0.0),
  local(MESH.m_leg, 0.145, 0.51, 0.0),
  local(MESH.m_coat, 0.0, 1.10, 0.0),
  local(MESH.m_hem, 0.0, 0.70, 0.0),
  local(MESH.m_zipper, 0.0, 1.08, 0.232),
  local(MESH.m_sweater, 0.0, 1.33, 0.205),
  local(MESH.m_pocket, -0.16, 0.87, 0.215),
  local(MESH.m_pocket, 0.16, 0.87, 0.215),
  // shearling collar + navy scarf
  local(MESH.m_shear_collar, 0.0, 1.455, -0.01),
  local(MESH.m_scarf, 0.0, 1.535, 0.0),
  // arms
  local(MESH.m_sleeve, -0.385, 1.13, 0.01, 0, 0, -0.13),
  local(MESH.m_sleeve, 0.385, 1.13, 0.01, 0, 0, 0.13),
  local(MESH.m_cuff, -0.425, 0.835, 0.025, 0, 0, -0.13),
  local(MESH.m_cuff, 0.425, 0.835, 0.025, 0, 0, 0.13),
  local(MESH.m_glove, -0.44, 0.74, 0.04, 0, 0, -0.13),
  local(MESH.m_glove, 0.44, 0.74, 0.04, 0, 0, 0.13),
  // neck + head + ears
  local(MESH.m_neck, 0.0, 1.57, 0.0),
  local(MESH.m_head, 0.0, JH.cy, 0.0),
  local(MESH.m_ear, -0.212, 1.785, 0.002),
  local(MESH.m_ear, 0.212, 1.785, 0.002),
  // eyes (mostly embedded in the face, large warm iris, big highlight)
  local(MESH.m_sclera, -J_EYE_X, J_EYE_Y, 0.189, 0, -0.13, 0),
  local(MESH.m_sclera, J_EYE_X, J_EYE_Y, 0.189, 0, 0.13, 0),
  local(MESH.m_iris_rim, -J_EYE_X, J_EYE_Y - 0.006, 0.1975, 0, -0.13, 0),
  local(MESH.m_iris_rim, J_EYE_X, J_EYE_Y - 0.006, 0.1975, 0, 0.13, 0),
  local(MESH.m_iris, -J_EYE_X, J_EYE_Y - 0.006, 0.1992, 0, -0.13, 0),
  local(MESH.m_iris, J_EYE_X, J_EYE_Y - 0.006, 0.1992, 0, 0.13, 0),
  local(MESH.m_pupil, -J_EYE_X, J_EYE_Y - 0.006, 0.2012, 0, -0.13, 0),
  local(MESH.m_pupil, J_EYE_X, J_EYE_Y - 0.006, 0.2012, 0, 0.13, 0),
  local(MESH.m_glint, -J_EYE_X - 0.008, J_EYE_Y + 0.003, 0.205, 0, 0, 0),
  local(MESH.m_glint, J_EYE_X - 0.008, J_EYE_Y + 0.003, 0.205, 0, 0, 0),
  local(MESH.m_glint_s, -J_EYE_X + 0.009, J_EYE_Y - 0.016, 0.204, 0, 0, 0),
  local(MESH.m_glint_s, J_EYE_X + 0.009, J_EYE_Y - 0.016, 0.204, 0, 0, 0),
  // soft upper lash/lid arc
  local(MESH.m_lash, -J_EYE_X, J_EYE_Y, 0.199, 0, -0.13, 0),
  local(MESH.m_lash, J_EYE_X, J_EYE_Y, 0.199, 0, 0.13, 0),
  // brows, nose, warm thin smile
  local(MESH.m_brow_l, 0, 0, 0),
  local(MESH.m_brow_r, 0, 0, 0),
  local(MESH.m_nose, 0.0, 1.752, faceZ(JH, 0, 1.752) - 0.003),
  local(MESH.m_smile, 0, 0, 0),
  // short black layered hair
  local(MESH.m_hair_cap, 0.0, 1.835, -0.045),
  local(MESH.m_hair_back, 0.0, 1.81, -0.17),
  local(MESH.m_hair_lock1, 0, 0, 0),
  local(MESH.m_hair_lock2, 0, 0, 0),
  local(MESH.m_hair_lock3, 0, 0, 0),
  local(MESH.m_hair_lock4, 0, 0, 0),
  local(MESH.m_hair_crown, 0, 0, 0),
  local(MESH.m_hair_sideL, 0, 0, 0),
  local(MESH.m_hair_sideR, 0, 0, 0),
  local(MESH.m_hair_hi1, 0, 0, 0),
  local(MESH.m_hair_hi2, 0, 0, 0)
];

// thin silver wire glasses placed just in front of the eyes
const manGlasses = [
  local(MESH.m_ring, -J_EYE_X, J_EYE_Y - 0.004, 0.232, 0, -0.13, 0),
  local(MESH.m_ring, J_EYE_X, J_EYE_Y - 0.004, 0.232, 0, 0.13, 0),
  local(MESH.m_bridge, 0.0, J_EYE_Y + 0.006, 0.234),
  local(MESH.m_temple, -0.158, J_EYE_Y - 0.004, 0.11, 0, -0.16, 0),
  local(MESH.m_temple, 0.158, J_EYE_Y - 0.004, 0.11, 0, 0.16, 0)
];

// ============================ LENA (Russian woman, ~157cm) ================================
const W_SKIN = [0.99, 0.915, 0.865];
const W_SKIN_SH = [0.965, 0.845, 0.79];
const W_HAIR = [0.72, 0.30, 0.12];
const W_HAIR_DK = [0.57, 0.22, 0.085];
const W_HAIR_HI = [0.84, 0.42, 0.17];
const W_IRIS_RIM = [0.16, 0.28, 0.18];
const W_IRIS = [0.39, 0.63, 0.39];
const W_IRIS_LO = [0.64, 0.86, 0.54];
const W_BROW = [0.50, 0.22, 0.10];
const W_LASH = [0.22, 0.10, 0.07];
const W_LIP = [0.83, 0.40, 0.42];
const MINT = [0.55, 0.83, 0.70];
const MINT_DK = [0.43, 0.70, 0.59];
const W_CREAM = [0.96, 0.91, 0.80];
const W_PEARL = [0.99, 0.98, 0.95];
const LEGGING = [0.22, 0.19, 0.26];
const BOOT_FUR = [0.91, 0.85, 0.74];

const LH = { cy: 1.75, rx: 0.215, ry: 0.225, rz: 0.205, jaw: 0.30, cheek: 0.05 };
const L_EYE_X = 0.082, L_EYE_Y = 1.785;

def("w_boot_shaft", ell(0.088, 0.12, 0.092), BOOT);
def("w_boot_foot", ell(0.098, 0.065, 0.15), BOOT);
def("w_boot_fur", ell(0.102, 0.038, 0.102), BOOT_FUR);
def("w_leg", cone(0.068, 0.068, 0.078, 0.078, 0.42, 12), LEGGING);
def("w_coat", cone(0.218, 0.168, 0.272, 0.19, 0.36, 22), MINT);
def("w_skirt", cone(0.365, 0.295, 0.212, 0.162, 0.56, 24), MINT);
def("w_waist", torusY(0.205, 0.024, 22, 8), MINT_DK);
def("w_scarf", torusY(0.152, 0.052, 24, 9), W_CREAM);
def("w_scarf_wrap", torusY(0.140, 0.038, 22, 9), W_CREAM);
def("w_scarf_knot", ell(0.052, 0.048, 0.034, 10, 14), W_CREAM);
def("w_scarf_tail", lockGeom([-0.10, 1.43, 0.175], [-0.125, 1.36, 0.205], [-0.105, 1.27, 0.225], [-0.085, 1.18, 0.22], 0.052, 0.36, 1, 14, 8), W_CREAM);
def("w_sleeve", cone(0.078, 0.078, 0.094, 0.094, 0.52, 14), MINT);
def("w_cuff", ell(0.086, 0.032, 0.086, 8, 14), W_CREAM);
def("w_glove", ell(0.070, 0.088, 0.074, 10, 14), W_CREAM);
def("w_neck", cone(0.074, 0.074, 0.070, 0.070, 0.16, 12), W_SKIN);
def("w_head", headGeom(LH.rx, LH.ry, LH.rz, LH.jaw, LH.cheek, 20, 30), W_SKIN);
def("w_ear", ell(0.038, 0.058, 0.034, 8, 12), W_SKIN);
def("w_pearl", ell(1, 1, 1, 8, 12), W_PEARL, { specular: 1.4, shininess: 64 });
// eyes: mostly embedded, big hazel-green iris touching lower lid, dark rim, lower green glow, big glints
def("w_sclera", ell(0.050, 0.056, 0.016, 10, 16), EYE_W);
def("w_iris_rim", ell(0.035, 0.042, 0.009, 12, 18), W_IRIS_RIM);
def("w_iris", ell(0.030, 0.037, 0.009, 12, 18), W_IRIS);
def("w_iris_lo", ell(0.013, 0.010, 0.0035, 8, 12), W_IRIS_LO, { emissive: 0.12 });
def("w_pupil", ell(0.015, 0.021, 0.007, 10, 14), PUPIL);
def("w_glint", ell(0.0105, 0.0125, 0.004, 8, 12), GLINT, { emissive: 0.25 });
def("w_glint_s", ell(0.005, 0.006, 0.003, 6, 10), GLINT, { emissive: 0.2 });
def("w_lash", torusZ(0.053, 0.0055, Math.PI * 0.14, Math.PI * 0.86, 18, 6), W_LASH);
def("w_nose", ell(0.017, 0.018, 0.015, 10, 14), W_SKIN_SH);
const w_browL = browGeom(LH, -1, 1.840, 1.850, 1.839, 0.038, 0.145, 0.0042);
const w_browR = browGeom(LH, 1, 1.840, 1.850, 1.839, 0.038, 0.145, 0.0042);
def("w_brow_l", w_browL, W_BROW);
def("w_brow_r", w_browR, W_BROW);
def("w_smile", smileGeom(LH, 1.704, 1.689, 0.042, 0.0050, 0.85), W_LIP);
def("w_band", bandArc(0.210, 0.205, 0.030, Math.PI * 0.08, Math.PI * 0.92, 30, 10), W_CREAM);
// hair: smooth cap + long layered wavy locks (no ball/sausage clumps)
def("w_hair_cap", ell(0.238, 0.21, 0.232, 16, 26), W_HAIR);
def("w_hair_back", ell(0.238, 0.36, 0.13, 14, 22), W_HAIR_DK);
def("w_hair_low", ell(0.205, 0.25, 0.105, 12, 18), W_HAIR_DK);
def("w_hair_backL", lockGeom([-0.10, 1.92, -0.13], [-0.20, 1.72, -0.22], [-0.18, 1.40, -0.21], [-0.22, 1.18, -0.17], 0.090, 0.75, 0, 16, 9), W_HAIR);
def("w_hair_backL2", lockGeom([-0.16, 1.30, -0.15], [-0.22, 1.15, -0.14], [-0.20, 0.99, -0.11], [-0.14, 0.90, -0.09], 0.055, 0.7, 0, 12, 8), W_HAIR);
def("w_hair_backR", lockGeom([0.10, 1.92, -0.13], [0.20, 1.72, -0.22], [0.18, 1.40, -0.21], [0.22, 1.16, -0.17], 0.090, 0.75, 0, 16, 9), W_HAIR);
def("w_hair_backR2", lockGeom([0.16, 1.30, -0.15], [0.22, 1.14, -0.14], [0.20, 0.98, -0.11], [0.14, 0.90, -0.09], 0.055, 0.7, 0, 12, 8), W_HAIR);
def("w_hair_frameL", lockGeom([-0.155, 1.93, 0.075], [-0.248, 1.87, 0.04], [-0.238, 1.70, 0.045], [-0.205, 1.50, 0.12], 0.046, 0.68, 0, 14, 8), W_HAIR);
def("w_hair_frameR", lockGeom([0.16, 1.93, 0.075], [0.25, 1.87, 0.04], [0.242, 1.70, 0.045], [0.21, 1.50, 0.12], 0.046, 0.68, 0, 14, 8), W_HAIR);
def("w_hair_chestL", lockGeom([-0.205, 1.88, 0.02], [-0.285, 1.70, 0.03], [-0.235, 1.44, 0.115], [-0.255, 1.16, 0.195], 0.058, 0.74, 0, 16, 9), W_HAIR);
def("w_hair_chestR", lockGeom([0.21, 1.88, 0.02], [0.288, 1.70, 0.035], [0.238, 1.44, 0.115], [0.258, 1.14, 0.195], 0.058, 0.74, 0, 16, 9), W_HAIR);
def("w_hair_frontL", lockGeom([-0.17, 1.86, 0.015], [-0.228, 1.60, 0.125], [-0.19, 1.33, 0.195], [-0.15, 1.02, 0.235], 0.044, 0.7, 0, 16, 9), W_HAIR);
def("w_hair_frontR", lockGeom([0.175, 1.86, 0.015], [0.232, 1.60, 0.13], [0.192, 1.32, 0.195], [0.155, 1.04, 0.235], 0.044, 0.7, 0, 16, 9), W_HAIR);
def("w_hair_wispL", lockGeom([-0.205, 1.88, 0.105], [-0.228, 1.80, 0.12], [-0.214, 1.70, 0.135], [-0.182, 1.60, 0.145], 0.018, 0.62, 0, 12, 7), W_HAIR);
def("w_hair_wispR", lockGeom([0.20, 1.885, 0.105], [0.224, 1.80, 0.12], [0.210, 1.70, 0.135], [0.18, 1.605, 0.145], 0.018, 0.62, 0, 12, 7), W_HAIR);
// side-swept bangs across the forehead (part on her right), soft broad layers
def("w_bang1", lockGeom([-0.06, 2.03, 0.05], [0.05, 2.035, 0.12], [0.16, 1.96, 0.155], [0.235, 1.84, 0.105], 0.075, 0.56, 0, 16, 9), W_HAIR);
def("w_bang2", lockGeom([-0.08, 2.015, 0.06], [-0.15, 2.0, 0.115], [-0.215, 1.93, 0.135], [-0.24, 1.81, 0.10], 0.055, 0.56, 0, 16, 9), W_HAIR);
def("w_bang3", lockGeom([0.0, 2.02, 0.085], [0.075, 1.985, 0.145], [0.115, 1.92, 0.165], [0.12, 1.855, 0.155], 0.042, 0.52, 0, 14, 8), W_HAIR);
def("w_bang4", lockGeom([-0.10, 1.99, 0.075], [-0.045, 1.955, 0.145], [0.005, 1.91, 0.17], [0.025, 1.865, 0.16], 0.032, 0.52, 0, 14, 8), W_HAIR);
def("w_bang5", lockGeom([-0.095, 2.005, 0.06], [-0.155, 1.975, 0.115], [-0.195, 1.925, 0.145], [-0.215, 1.865, 0.135], 0.040, 0.52, 0, 14, 8), W_HAIR);
def("w_bang6", lockGeom([-0.025, 2.01, 0.08], [0.035, 1.975, 0.145], [0.07, 1.92, 0.168], [0.082, 1.875, 0.16], 0.034, 0.5, 0, 14, 8), W_HAIR);
// copper highlight strands
def("w_hi_bang1", lockGeom([0.015, 2.028, 0.095], [0.085, 2.005, 0.14], [0.145, 1.968, 0.165], [0.19, 1.915, 0.145], 0.011, 0.4, 0, 12, 6), W_HAIR_HI);
def("w_hi_sideL", lockGeom([-0.245, 1.85, 0.085], [-0.262, 1.68, 0.09], [-0.235, 1.46, 0.13], [-0.248, 1.22, 0.18], 0.012, 0.42, 0, 14, 6), W_HAIR_HI);
def("w_hi_sideR", lockGeom([0.25, 1.85, 0.085], [0.265, 1.68, 0.095], [0.24, 1.46, 0.135], [0.252, 1.20, 0.185], 0.012, 0.42, 0, 14, 6), W_HAIR_HI);
def("w_hi_front", lockGeom([0.20, 1.66, 0.135], [0.212, 1.48, 0.175], [0.188, 1.29, 0.21], [0.165, 1.12, 0.23], 0.011, 0.42, 0, 14, 6), W_HAIR_HI);
def("w_hi_crown", lockGeom([-0.08, 2.02, 0.02], [-0.15, 1.98, 0.075], [-0.212, 1.90, 0.10], [-0.24, 1.80, 0.085], 0.012, 0.42, 0, 12, 6), W_HAIR_HI);

const womanParts = [
  // boots
  local(MESH.w_boot_shaft, -0.135, 0.12, 0.0),
  local(MESH.w_boot_shaft, 0.135, 0.12, 0.0),
  local(MESH.w_boot_foot, -0.135, 0.06, 0.06),
  local(MESH.w_boot_foot, 0.135, 0.06, 0.06),
  local(MESH.w_boot_fur, -0.135, 0.235, 0.0),
  local(MESH.w_boot_fur, 0.135, 0.235, 0.0),
  // legs + mint A-line wool coat
  local(MESH.w_leg, -0.128, 0.47, 0.0),
  local(MESH.w_leg, 0.128, 0.47, 0.0),
  local(MESH.w_skirt, 0.0, 0.88, 0.0),
  local(MESH.w_coat, 0.0, 1.30, 0.0),
  local(MESH.w_waist, 0.0, 1.14, 0.0),
  // cream knit scarf wrap + knot + soft tail, pearl buttons
  local(MESH.w_scarf, 0.0, 1.48, 0.0),
  local(MESH.w_scarf_wrap, 0.0, 1.435, 0.0),
  local(MESH.w_scarf_knot, -0.115, 1.44, 0.135),
  local(MESH.w_pearl, 0.0, 1.175, 0.168, 0, 0, 0, 0.026),
  local(MESH.w_pearl, 0.0, 1.045, 0.198, 0, 0, 0, 0.026),
  local(MESH.w_pearl, 0.0, 0.915, 0.232, 0, 0, 0, 0.026),
  local(MESH.w_pearl, 0.0, 0.79, 0.272, 0, 0, 0, 0.026),
  // arms
  local(MESH.w_sleeve, -0.33, 1.14, 0.01, 0, 0, -0.14),
  local(MESH.w_sleeve, 0.33, 1.14, 0.01, 0, 0, 0.14),
  local(MESH.w_cuff, -0.37, 0.875, 0.025, 0, 0, -0.14),
  local(MESH.w_cuff, 0.37, 0.875, 0.025, 0, 0, 0.14),
  local(MESH.w_glove, -0.385, 0.785, 0.04, 0, 0, -0.14),
  local(MESH.w_glove, 0.385, 0.785, 0.04, 0, 0, 0.14),
  // neck + head + pearl earrings (in front of side hair so they read)
  local(MESH.w_neck, 0.0, 1.51, 0.0),
  local(MESH.w_head, 0.0, LH.cy, 0.0),
  local(MESH.w_ear, -0.203, 1.755, 0.0),
  local(MESH.w_ear, 0.203, 1.755, 0.0),
  local(MESH.w_pearl, -0.22, 1.635, 0.105, 0, 0, 0, 0.032),
  local(MESH.w_pearl, 0.22, 1.635, 0.105, 0, 0, 0, 0.032),
  // eyes (large, embedded, hazel-green with dark rim + lower green glow + big glints)
  local(MESH.w_sclera, -L_EYE_X, L_EYE_Y, 0.181, 0, -0.12, 0),
  local(MESH.w_sclera, L_EYE_X, L_EYE_Y, 0.181, 0, 0.12, 0),
  local(MESH.w_iris_rim, -L_EYE_X, L_EYE_Y - 0.011, 0.1925, 0, -0.12, 0),
  local(MESH.w_iris_rim, L_EYE_X, L_EYE_Y - 0.011, 0.1925, 0, 0.12, 0),
  local(MESH.w_iris, -L_EYE_X, L_EYE_Y - 0.011, 0.195, 0, -0.12, 0),
  local(MESH.w_iris, L_EYE_X, L_EYE_Y - 0.011, 0.195, 0, 0.12, 0),
  local(MESH.w_pupil, -L_EYE_X, L_EYE_Y - 0.011, 0.1975, 0, -0.12, 0),
  local(MESH.w_pupil, L_EYE_X, L_EYE_Y - 0.011, 0.1975, 0, 0.12, 0),
  local(MESH.w_iris_lo, -L_EYE_X + 0.002, L_EYE_Y - 0.034, 0.201, 0, 0, 0),
  local(MESH.w_iris_lo, L_EYE_X + 0.002, L_EYE_Y - 0.034, 0.201, 0, 0, 0),
  local(MESH.w_glint, -L_EYE_X - 0.011, L_EYE_Y + 0.004, 0.203, 0, 0, 0),
  local(MESH.w_glint, L_EYE_X - 0.011, L_EYE_Y + 0.004, 0.203, 0, 0, 0),
  local(MESH.w_glint_s, -L_EYE_X + 0.012, L_EYE_Y - 0.022, 0.202, 0, 0, 0),
  local(MESH.w_glint_s, L_EYE_X + 0.012, L_EYE_Y - 0.022, 0.202, 0, 0, 0),
  // soft upper lash line
  local(MESH.w_lash, -L_EYE_X, L_EYE_Y, 0.193, 0, -0.12, 0),
  local(MESH.w_lash, L_EYE_X, L_EYE_Y, 0.193, 0, 0.12, 0),
  // thin arched copper brows, small button nose, small soft rose smile
  local(MESH.w_brow_l, 0, 0, 0),
  local(MESH.w_brow_r, 0, 0, 0),
  local(MESH.w_nose, 0.0, 1.737, faceZ(LH, 0, 1.737) - 0.004),
  local(MESH.w_smile, 0, 0, 0),
  // long wavy copper-red layered hair (smooth locks, no freckles)
  local(MESH.w_hair_cap, 0.0, 1.81, -0.055),
  local(MESH.w_hair_back, 0.0, 1.44, -0.185),
  local(MESH.w_hair_low, 0.0, 1.14, -0.165),
  local(MESH.w_hair_backL, 0, 0, 0),
  local(MESH.w_hair_backL2, 0, 0, 0),
  local(MESH.w_hair_backR, 0, 0, 0),
  local(MESH.w_hair_backR2, 0, 0, 0),
  local(MESH.w_hair_frameL, 0, 0, 0),
  local(MESH.w_hair_frameR, 0, 0, 0),
  local(MESH.w_hair_chestL, 0, 0, 0),
  local(MESH.w_hair_chestR, 0, 0, 0),
  local(MESH.w_hair_frontL, 0, 0, 0),
  local(MESH.w_hair_frontR, 0, 0, 0),
  local(MESH.w_hair_wispL, 0, 0, 0),
  local(MESH.w_hair_wispR, 0, 0, 0),
  local(MESH.w_bang1, 0, 0, 0),
  local(MESH.w_bang2, 0, 0, 0),
  local(MESH.w_bang3, 0, 0, 0),
  local(MESH.w_bang4, 0, 0, 0),
  local(MESH.w_bang5, 0, 0, 0),
  local(MESH.w_bang6, 0, 0, 0),
  local(MESH.w_hi_bang1, 0, 0, 0),
  local(MESH.w_hi_sideL, 0, 0, 0),
  local(MESH.w_hi_sideR, 0, 0, 0),
  local(MESH.w_hi_front, 0, 0, 0),
  local(MESH.w_hi_crown, 0, 0, 0),
  // cream knit headband across the crown, in front of the bang roots
  local(MESH.w_band, 0.0, 1.82, 0.125)
];

// place the two characters: jeongho 172cm = scale 1.0, lena 157cm = scale 157/172 ~ 0.913
// (jeongho is ~1.095x taller). Both origins are on y=0 (boot soles at y~-0.005).
const JEONGHO_X = -0.62;
const LENA_X = 0.62;
const LENA_K = 157 / 172;
const charDraws = [];
placeChar(JEONGHO_X, 0.0, 0.17, manParts, charDraws, 1.0);
placeChar(LENA_X, 0.0, -0.17, womanParts, charDraws, LENA_K);
// mystery shot: both turn slightly inward toward each other and the matryoshka prop;
// glasses are placed into their own list and drawn only for the mystery shot
const charDrawsM = [];
placeChar(-0.66, 0.0, 0.32, manParts, charDrawsM, 1.0);
placeChar(0.66, 0.0, -0.32, womanParts, charDrawsM, LENA_K);
const mysteryGlasses = [];
placeChar(-0.66, 0.0, 0.32, manGlasses, mysteryGlasses, 1.0);

// ============================ ST. PETERSBURG WINTER SET =====================================
// snow ground + drifts
def("ground", hw.kit.primitives.plane(34, 34), SNOW);
put(MESH.ground, 0, 0, 0);
def("drift", ell(1.30, 0.13, 0.75, 8, 16), [0.80, 0.87, 0.95]);
put(MESH.drift, -2.1, 0.03, 0.25);
put(MESH.drift, 2.2, 0.03, 0.45);
put(MESH.drift, -0.3, 0.02, -1.35);
put(MESH.drift, 1.5, 0.03, -1.9, 0, 0.4, 0);

// night skyline blocks with snow caps + warm windows
def("bldgA", boxg(1.9, 4.2, 1.2), [0.09, 0.13, 0.27]);
def("bldgB", boxg(1.7, 5.4, 1.2), [0.14, 0.12, 0.29]);
def("bldgC", boxg(1.9, 4.6, 1.2), [0.08, 0.16, 0.25]);
def("bldgD", boxg(2.0, 6.0, 1.2), [0.11, 0.12, 0.31]);
def("bldgE", boxg(1.8, 4.8, 1.2), [0.10, 0.14, 0.23]);
def("roofSnow", boxg(1.96, 0.10, 1.26), [0.86, 0.90, 0.97]);
const bldgs = [
  { m: MESH.bldgA, x: -3.7, y: 2.1, z: -4.2, h: 4.2, d: 1.2 },
  { m: MESH.bldgB, x: -1.7, y: 2.7, z: -4.6, h: 5.4, d: 1.2 },
  { m: MESH.bldgC, x: 0.7, y: 2.3, z: -4.8, h: 4.6, d: 1.2 },
  { m: MESH.bldgD, x: 2.9, y: 3.0, z: -4.4, h: 6.0, d: 1.2 },
  { m: MESH.bldgE, x: 5.2, y: 2.4, z: -4.1, h: 4.8, d: 1.2 }
];
def("winWarm", boxg(0.18, 0.26, 0.04), [1.0, 0.80, 0.42], { emissive: 0.85 });
def("winAmber", boxg(0.18, 0.26, 0.04), [1.0, 0.62, 0.30], { emissive: 0.8 });
for (let bi = 0; bi < bldgs.length; bi++) {
  const b = bldgs[bi];
  put(b.m, b.x, b.y, b.z);
  put(MESH.roofSnow, b.x, b.y + b.h / 2 + 0.05, b.z);
  const front = b.z + b.d / 2 + 0.025;
  const rows = Math.floor((b.h - 0.9) / 0.72);
  for (let ri = 0; ri < rows; ri++) {
    for (let ci = 0; ci < 2; ci++) {
      if (((bi * 7 + ri * 5 + ci * 3) % 4) === 0) continue;
      const wx = b.x + (ci === 0 ? -0.42 : 0.42);
      const wy = b.y - b.h / 2 + 0.75 + ri * 0.72;
      put(((bi + ri + ci) % 3 === 0) ? MESH.winAmber : MESH.winWarm, wx, wy, front);
    }
  }
}

// fairy-light posts + bulbs
def("post", cone(0.055, 0.055, 0.045, 0.045, 2.7, 10), [0.16, 0.18, 0.24]);
def("bulbWarm", ell(0.075, 0.085, 0.075, 6, 10), [1.0, 0.82, 0.42], { emissive: 0.92 });
def("bulbRed", ell(0.070, 0.080, 0.070, 6, 10), [1.0, 0.36, 0.30], { emissive: 0.82 });
def("bulbMint", ell(0.070, 0.080, 0.070, 6, 10), [0.55, 1.0, 0.72], { emissive: 0.75 });
put(MESH.post, -3.55, 1.35, -2.40);
put(MESH.post, 3.55, 1.35, -2.40);
for (let i = 0; i < 13; i++) {
  const u = i / 12;
  const bx = -3.3 + 6.6 * u;
  const by = 2.62 - 0.22 * (1 - (u * 2 - 1) * (u * 2 - 1));
  const bm = (i % 3 === 0) ? MESH.bulbWarm : ((i % 3 === 1) ? MESH.bulbRed : MESH.bulbMint);
  put(bm, bx, by, -2.40);
}

// New Year tree at the right side
const TX = 2.55, TZ = -1.55;
def("trunk", cone(0.12, 0.12, 0.10, 0.10, 0.50, 12), [0.32, 0.20, 0.12]);
def("tree1", cone(0.72, 0.72, 0.0, 0.0, 0.85, 18), [0.08, 0.34, 0.22]);
def("tree2", cone(0.58, 0.58, 0.0, 0.0, 0.78, 18), [0.10, 0.40, 0.25]);
def("tree3", cone(0.42, 0.42, 0.0, 0.0, 0.68, 18), [0.08, 0.34, 0.22]);
def("star", ell(0.10, 0.12, 0.06, 8, 12), [1.0, 0.86, 0.36], { emissive: 0.95 });
def("ornRed", ell(1, 1, 1, 8, 12), [0.95, 0.25, 0.25], { emissive: 0.25, specular: 0.9, shininess: 48 });
def("ornGold", ell(1, 1, 1, 8, 12), [1.0, 0.80, 0.34], { emissive: 0.35, specular: 0.9, shininess: 48 });
def("ornMint", ell(1, 1, 1, 8, 12), [0.58, 0.95, 0.77], { emissive: 0.25, specular: 0.9, shininess: 48 });
put(MESH.trunk, TX, 0.25, TZ);
put(MESH.tree1, TX, 0.80, TZ);
put(MESH.tree2, TX, 1.28, TZ);
put(MESH.tree3, TX, 1.70, TZ);
put(MESH.star, TX, 2.10, TZ);
const ORNS = [
  [-0.38, 0.66, 0.34], [0.30, 0.62, 0.40], [-0.10, 0.88, 0.46],
  [0.36, 0.98, 0.34], [-0.30, 1.16, 0.36], [0.10, 1.30, 0.42],
  [-0.20, 1.44, 0.34], [0.22, 1.58, 0.28], [-0.05, 1.72, 0.30],
  [0.14, 1.86, 0.20], [-0.18, 1.94, 0.16], [0.02, 1.10, 0.50]
];
for (let i = 0; i < ORNS.length; i++) {
  const om = (i % 3 === 0) ? MESH.ornRed : ((i % 3 === 1) ? MESH.ornGold : MESH.ornMint);
  put(om, TX + ORNS[i][0], ORNS[i][1], TZ + ORNS[i][2], 0, 0, 0, 0.065);
}

// deterministic snowfall (integer LCG, fixed arithmetic only)
function lcg(seed) {
  let x = (seed * 1103515245 + 12345) % 2147483648;
  if (x < 0) x = x + 2147483648;
  return x / 2147483648;
}
def("flake", ell(1, 1, 1, 6, 8), [0.94, 0.97, 1.0], { emissive: 0.30 });
for (let i = 0; i < 56; i++) {
  const fx = -4.2 + lcg(i * 5 + 1) * 8.4;
  const fy = 0.18 + lcg(i * 5 + 2) * 2.9;
  const fz = -2.6 + lcg(i * 5 + 3) * 2.62;
  const fs = 0.014 + lcg(i * 5 + 4) * 0.022;
  put(MESH.flake, fx, fy, fz, 0, 0, 0, fs);
}

// ============================ MYSTERY PROP (mystery_glasses shot only) ======================
// Original prop: an old glowing matryoshka held between jeongho and lena, with faint teal/violet
// sparkles. Built from the same kit meshes; drawn only when shot.mystery is true.
const MAT_DEEP = [0.14, 0.42, 0.52];
const MAT_CREAM = [0.96, 0.86, 0.70];
const MAT_RED = [0.85, 0.30, 0.28];
const MAT_GOLD = [1.0, 0.80, 0.38];
const MAT_DARK = [0.08, 0.06, 0.10];
def("matBody", ell(0.145, 0.195, 0.145, 14, 20), MAT_DEEP, { emissive: 0.30 });
def("matHead", ell(0.105, 0.105, 0.105, 14, 20), MAT_CREAM, { emissive: 0.35 });
def("matScarf", torusY(0.090, 0.036, 20, 8), MAT_RED, { emissive: 0.30 });
def("matBand", torusY(0.105, 0.018, 20, 8), MAT_GOLD, { emissive: 0.85 });
def("matFlower", ell(0.034, 0.034, 0.014, 8, 12), MAT_GOLD, { emissive: 0.95 });
def("matEye", ell(0.012, 0.016, 0.008, 6, 10), MAT_DARK);
def("glowTeal", ell(1, 1, 1, 6, 8), [0.40, 1.0, 0.92], { emissive: 1.0 });
def("glowViolet", ell(1, 1, 1, 6, 8), [0.76, 0.52, 1.0], { emissive: 1.0 });
def("glowGold", ell(1, 1, 1, 6, 8), [1.0, 0.84, 0.42], { emissive: 1.0 });

const MAT_X = 0.0, MAT_Y = 1.40, MAT_Z = 0.50, MAT_K = 0.90;
function matLocal(mesh, lx, ly, lz, rx, ry, rz, s) {
  return local(mesh, MAT_X + lx * MAT_K, MAT_Y + ly * MAT_K, MAT_Z + lz * MAT_K,
    rx, ry, rz, (s === undefined ? 1 : s) * MAT_K);
}
const mysteryExtra = [
  matLocal(MESH.matBody, 0.0, -0.02, 0.0),
  matLocal(MESH.matHead, 0.0, 0.20, 0.0),
  matLocal(MESH.matScarf, 0.0, 0.10, 0.0),
  matLocal(MESH.matBand, 0.0, -0.13, 0.0),
  matLocal(MESH.matFlower, 0.0, -0.04, 0.142),
  matLocal(MESH.matEye, -0.038, 0.215, 0.095),
  matLocal(MESH.matEye, 0.038, 0.215, 0.095)
];
// faint teal/violet sparkles floating around the prop and the pair
const SPARKS = [
  [7, -0.28, 1.64, 0.46, 0.028],
  [8, 0.30, 1.22, 0.46, 0.032],
  [9, 0.02, 1.74, 0.44, 0.022],
  [7, -0.10, 1.14, 0.50, 0.020],
  [8, -0.98, 1.88, 0.30, 0.026],
  [7, 0.30, 1.62, 0.36, 0.024],
  [8, 0.44, 1.94, 0.30, 0.022],
  [9, 0.96, 1.30, 0.34, 0.022]
];
const SPARK_MESH = [MESH.matBody, MESH.matHead, MESH.matScarf, MESH.matBand, MESH.matFlower,
  MESH.matEye, MESH.matBody, MESH.glowTeal, MESH.glowViolet, MESH.glowGold];
for (let i = 0; i < SPARKS.length; i++) {
  const sp = SPARKS[i];
  addDraw(mysteryExtra, SPARK_MESH[sp[0]], sp[1], sp[2], sp[3], 0, 0, 0, sp[4]);
}

// ---- shot cameras, grades, lighting -------------------------------------------------------
// Per-shot hw.kit.light / camera / postFX, all existing hw.kit features.
// Soft warm clay look: high ambient, gentle contrast, 3/4 closeups (never a flat frontal mugshot).
const SHOTS = [
  { name: "wide_two_shot", pos: [0.18, 1.18, 3.55], look: [0.0, 1.02, 0.0], fov: 34,
    light: { dir: [-0.35, 0.72, 0.65], color: [1.0, 0.94, 0.86], intensity: 1.0, ambient: 0.58 },
    grade: { vignette: 0.26, brightness: 1.05, contrast: 1.03, saturation: 1.14, bloom: 0.28, bloomThreshold: 0.82 } },
  { name: "jeongho_closeup", pos: [-0.10, 1.95, 1.42], look: [-0.62, 1.77, 0.0], fov: 33,
    light: { dir: [-0.30, 0.68, 0.68], color: [1.0, 0.94, 0.87], intensity: 1.0, ambient: 0.58 },
    grade: { vignette: 0.30, brightness: 1.05, contrast: 1.03, saturation: 1.08, bloom: 0.28, bloomThreshold: 0.82 } },
  { name: "lena_closeup", pos: [1.30, 1.80, 1.36], look: [0.62, 1.59, 0.02], fov: 33,
    light: { dir: [0.18, 0.70, 0.70], color: [1.0, 0.95, 0.88], intensity: 1.02, ambient: 0.58 },
    grade: { vignette: 0.30, brightness: 1.06, contrast: 1.02, saturation: 1.12, bloom: 0.30, bloomThreshold: 0.82 } },
  { name: "mystery_glasses", pos: [0.10, 1.54, 2.68], look: [0.0, 1.42, 0.06], fov: 32, mystery: true,
    light: { dir: [-0.20, 0.58, 0.80], color: [0.95, 0.96, 1.0], intensity: 1.06, ambient: 0.57 },
    grade: { vignette: 0.36, brightness: 1.05, contrast: 1.04, saturation: 1.18, bloom: 0.46, bloomThreshold: 0.76 } },
  { name: "warm_two_shot", pos: [0.78, 1.42, 3.18], look: [0.0, 1.16, 0.0], fov: 35,
    light: { dir: [-0.30, 0.66, 0.72], color: [1.0, 0.90, 0.76], intensity: 1.04, ambient: 0.58 },
    grade: { vignette: 0.30, brightness: 1.05, contrast: 1.03, saturation: 1.16, bloom: 0.34, bloomThreshold: 0.80 } }
];

console.log("TEASER CHAR jeongho: about 172cm Korean man, soft rounded face with tidy jaw, short black layered side-swept hair, gentle embedded eyes with soft lid line and thin arched brows, small button nose, warm thin smile, no glasses day-to-day with thin round silver wire glasses only in mystery moments, charcoal/olive parka with brown shearling collar, cream knit, navy scarf, gloves, brown boots, matte clay");
console.log("TEASER CHAR lena: about 157cm (0.913x jeongho height) Russian woman, soft egg/heart face with warm porcelain skin and no 3D freckles in preview, large embedded hazel-green eyes with soft upper lash line and big highlights, thin copper arched brows, small button nose, small soft rose smile, long smooth layered copper-red wavy hair with highlight strands, cream knit headband, pearl earrings and buttons, mint A-line wool coat, cream scarf/gloves, dark leggings, brown fur boots, matte clay");

const normalDraws = charDraws.concat(draws);
const mysteryDraws = charDrawsM.concat(draws, mysteryExtra, mysteryGlasses);
for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  const list = shot.mystery ? mysteryDraws : normalDraws;
  hw.kit.light(shot.light);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  hw.kit.postFX(cv, shot.grade);
  for (let i = 0; i < list.length; i++) {
    const d = list[i];
    hw.kit.draw(cv, { mesh: d.m, camera: cam, pos: d.p, rot: d.r, scale: d.s });
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") + " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER FRAME t=" + t + " shot=" + shot.name + " draws=" + list.length + " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
