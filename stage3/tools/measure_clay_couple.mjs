#!/usr/bin/env node
// measure_clay_couple.mjs — deterministic neck/placement measurement for teaser clay couple (Stage 12 G1).
// Zero dependencies (Node built-ins only). Reads the four existing GLBs + body build_meta.json:
//   - bust neck base ring from the clay_skin primitive (bottom-most ring, y == min y of the primitive)
//   - body neck seam validation from the *_skin_mat primitive top ring vs build_meta seam contract
//   - placement translation = body seam point - bust neck-base point (scale 1, yaw 0 = both files face +Z)
// Output: human-readable lines plus a JS PLACE snippet. No files are written.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);

const CLAY = {
  jeongho: P("assets/teaser/clay/jeongho/jeongho_clay.glb"),
  rena: P("assets/teaser/clay/rena_clay.glb"),
};
const BODY = {
  jeongho: { glb: P("assets/teaser/body/jeongho_body.glb"), meta: P("assets/teaser/body/build_meta.json"), key: "jeongho" },
  rena: { glb: P("assets/teaser/body/lena_body.glb"), meta: P("assets/teaser/body/build_meta.json"), key: "lena" },
};

function md5(file) {
  return crypto.createHash("md5").update(fs.readFileSync(file)).digest("hex");
}

function loadGLB(file) {
  const b = fs.readFileSync(file);
  const jl = b.readUInt32LE(12);
  const json = JSON.parse(b.slice(20, 20 + jl).toString("utf8"));
  const off = 20 + jl;
  const bl = b.readUInt32LE(off);
  const bin = b.slice(off + 8, off + 8 + bl);
  function accessor(i) {
    const a = json.accessors[i];
    const bv = json.bufferViews[a.bufferView];
    const comps = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
    const ct = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }[a.componentType];
    const base = (bv.byteOffset || 0) + (a.byteOffset || 0);
    const stride = bv.byteStride || comps * ct;
    const out = [];
    for (let n = 0; n < a.count; n++) {
      const o = base + n * stride;
      const v = [];
      for (let c = 0; c < comps; c++) {
        let val;
        if (a.componentType === 5126) val = bin.readFloatLE(o + c * 4);
        else if (a.componentType === 5125) val = bin.readUInt32LE(o + c * 4);
        else if (a.componentType === 5123) val = bin.readUInt16LE(o + c * 2);
        else val = bin.readUInt8(o + c);
        v.push(val);
      }
      out.push(v);
    }
    return out;
  }
  return { json, accessor, bytes: b.length };
}

function loadGLBAccessor(gltfFile, accessorIndex) {
  return loadGLB(gltfFile).accessor(accessorIndex);
}

function primByMaterial(gltfFile, matName) {
  const { json, accessor } = loadGLB(gltfFile);
  for (let mi = 0; mi < json.meshes.length; mi++) {
    const mesh = json.meshes[mi];
    for (let pi = 0; pi < mesh.primitives.length; pi++) {
      const prim = mesh.primitives[pi];
      if (json.materials[prim.material].name === matName) {
        return {
          pos: accessor(prim.attributes.POSITION),
          indices: prim.indices !== undefined ? accessor(prim.indices) : null,
          primIndex: pi,
          nodeName: (json.nodes[0] && json.nodes[0].name ? json.nodes[0].name : "mesh") + "/" + pi,
        };
      }
    }
  }
  throw new Error("material not found: " + matName + " in " + gltfFile);
}

// Least-squares circle fit in the XZ plane (Kasa): returns center (cx, cz) and radius.
function circleFitXZ(pts) {
  let Sxx = 0, Sxz = 0, Szz = 0, Sx = 0, Sz = 0, Sr2x = 0, Sr2z = 0, Sr2 = 0;
  for (const p of pts) {
    const x = p[0], z = p[2], r2 = x * x + z * z;
    Sxx += x * x; Sxz += x * z; Szz += z * z; Sx += x; Sz += z;
    Sr2x += r2 * x; Sr2z += r2 * z; Sr2 += r2;
  }
  const n = pts.length;
  const M = [[Sxx, Sxz, Sx, -Sr2x], [Sxz, Szz, Sz, -Sr2z], [Sx, Sz, n, -Sr2]];
  for (let i = 0; i < 3; i++) {
    let piv = i;
    for (let r = i + 1; r < 3; r++) if (Math.abs(M[r][i]) > Math.abs(M[piv][i])) piv = r;
    [M[i], M[piv]] = [M[piv], M[i]];
    for (let r = 0; r < 3; r++) {
      if (r === i) continue;
      const f = M[r][i] / M[i][i];
      for (let c = i; c < 4; c++) M[r][c] -= f * M[i][c];
    }
  }
  const A = M[0][3] / M[0][0], B = M[1][3] / M[1][1], C = M[2][3] / M[2][2];
  const cx = -A / 2, cz = -B / 2;
  return { cx, cz, r: Math.sqrt(Math.max(0, cx * cx + cz * cz - C)) };
}

// Ring analysis: vertices in a thin y band. Center = least-squares circle fit in XZ after
// dropping any center-cap vertex (r < 0.5 * median r about the initial fit center);
// perimeter = angularly sorted closed polygon length (true 3D distances).
function ringStats(pts) {
  const fit0 = circleFitXZ(pts);
  const r0 = pts.map((p) => Math.hypot(p[0] - fit0.cx, p[2] - fit0.cz)).sort((a, b) => a - b);
  const rmed = r0[Math.floor(r0.length / 2)];
  const outer = pts.filter((p) => Math.hypot(p[0] - fit0.cx, p[2] - fit0.cz) >= 0.5 * rmed);
  const fit = circleFitXZ(outer);
  let sy = 0;
  for (const p of outer) sy += p[1];
  const cy = sy / outer.length;
  const cx = fit.cx, cz = fit.cz;
  const sorted = outer
    .map((p) => ({ a: Math.atan2(p[2] - cz, p[0] - cx), p }))
    .sort((u, v) => u.a - v.a);
  let perim = 0;
  for (let i = 0; i < sorted.length; i++) {
    const a = sorted[i].p, b = sorted[(i + 1) % sorted.length].p;
    perim += Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
  }
  const ors = outer.map((p) => Math.hypot(p[0] - cx, p[2] - cz));
  return {
    bandY: cy, count: pts.length, ringCount: outer.length,
    center: [cx, cy, cz],
    rMin: Math.min(...ors), rMean: ors.reduce((a, b) => a + b, 0) / ors.length, rMax: Math.max(...ors),
    perimeter: perim,
    equivRadius: perim / (2 * Math.PI),
  };
}

function band(pts, ylo, yhi) {
  return pts.filter((p) => p[1] >= ylo && p[1] <= yhi);
}

function bbox(pts) {
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const p of pts) for (let k = 0; k < 3; k++) {
    if (p[k] < mn[k]) mn[k] = p[k];
    if (p[k] > mx[k]) mx[k] = p[k];
  }
  return { min: mn, max: mx, center: mn.map((v, k) => (v + mx[k]) / 2), size: mn.map((v, k) => mx[k] - v) };
}

const f4 = (v) => Number(v.toFixed(4));
const f6 = (v) => Number(v.toFixed(6));

console.log("== measure_clay_couple (scale=1, yaw=0, both assets front +Z) ==");
const out = { assets: {}, busts: {}, bodies: {}, place: {} };

for (const [name, file] of Object.entries(CLAY)) {
  out.assets["clay_" + name] = { path: path.relative(ROOT, file), bytes: fs.statSync(file).size, md5: md5(file) };
}
for (const [name, b] of Object.entries(BODY)) {
  out.assets["body_" + name] = { path: path.relative(ROOT, b.glb), bytes: fs.statSync(b.glb).size, md5: md5(b.glb) };
}
for (const [k, v] of Object.entries(out.assets)) {
  console.log("ASSET " + k + " md5=" + v.md5 + " bytes=" + v.bytes + " path=" + v.path);
}

const bodyMeta = JSON.parse(fs.readFileSync(BODY.jeongho.meta, "utf8"));
// Per-character seam contract lives at build_meta.characters.<key>.seam.
const seams = {
  jeongho: bodyMeta.characters.jeongho.seam,
  rena: bodyMeta.characters.lena.seam,
};
for (const [who, s] of Object.entries(seams)) {
  if (!s) throw new Error("seam contract not found in body build_meta for " + who);
  console.log("BODY_SEAM_CONTRACT " + who + " seamY=" + s.body_seam_y_m.toFixed(5) + " centerX=" + s.center_x_m.toFixed(5) + " centerZ=" + s.center_z_m.toFixed(5) + " perim=" + s.body_perimeter_m.toFixed(4) + " ringVerts=" + s.ring_vertices);
}

for (const [who, file] of Object.entries(CLAY)) {
  const skin = primByMaterial(file, "clay_skin");
  const pos = skin.pos;
  const bb = bbox(pos);
  const ymin = bb.min[1];
  const eps = 1e-4;
  const bottomBand = band(pos, ymin - eps, ymin + eps);
  const rs = ringStats(bottomBand);
  // head shell estimate: skin vertices above the neck top band, below the hair crown (y >= 0.66).
  const headBand = band(pos, 0.66, 1.18);
  const hb = bbox(headBand);
  // full-bust bounds from all primitives' accessor min/max (file metadata, local space).
  const { json } = loadGLB(file);
  let fullMin = [1e9, 1e9, 1e9], fullMax = [-1e9, -1e9, -1e9];
  for (const mesh of json.meshes) for (const prim of mesh.primitives) {
    const a = json.accessors[prim.attributes.POSITION];
    for (let k = 0; k < 3; k++) { fullMin[k] = Math.min(fullMin[k], a.min[k]); fullMax[k] = Math.max(fullMax[k], a.max[k]); }
  }
  const hairPts = [];
  for (const mesh of json.meshes) for (const prim of mesh.primitives) {
    if (!/hair/.test(json.materials[prim.material].name)) continue;
    const pos = loadGLBAccessor(file, prim.attributes.POSITION);
    for (const p of pos) hairPts.push(p);
  }
  const hairBox = hairPts.length ? bbox(hairPts) : null;
  const res = {
    primIndex: skin.primIndex, nodeName: skin.nodeName, skinBounds: bb,
    neckBase: { y: rs.bandY, center: rs.center, ringCount: rs.ringCount, rMin: rs.rMin, rMean: rs.rMean, rMax: rs.rMax, perimeter: rs.perimeter, equivRadius: rs.equivRadius },
    headShellBox: hb, hairBox: hairBox, fullBounds: { min: fullMin, max: fullMax },
  };
  out.busts[who] = res;
  console.log("BUST " + who + " prim=" + skin.primIndex + " node=" + skin.nodeName + " skinY=[" + f4(bb.min[1]) + "," + f4(bb.max[1]) + "]");
  console.log("  neckBase y=" + f6(rs.bandY) + " center=(" + f6(rs.center[0]) + "," + f6(rs.center[1]) + "," + f6(rs.center[2]) + ") ringVerts=" + rs.ringCount + " rMin=" + f6(rs.rMin) + " rMean=" + f6(rs.rMean) + " rMax=" + f6(rs.rMax) + " perim=" + f6(rs.perimeter) + " equivR=" + f6(rs.equivRadius));
  console.log("  headShell y[0.66,1.18] bboxCenter=(" + f4(hb.center[0]) + "," + f4(hb.center[1]) + "," + f4(hb.center[2]) + ") size=(" + f4(hb.size[0]) + "," + f4(hb.size[1]) + "," + f4(hb.size[2]) + ")");
  console.log("  fullBounds min=[" + fullMin.map(f4).join(",") + "] max=[" + fullMax.map(f4).join(",") + "]");
  if (hairBox) console.log("  hairBox x=[" + f4(hairBox.min[0]) + "," + f4(hairBox.max[0]) + "] y=[" + f4(hairBox.min[1]) + "," + f4(hairBox.max[1]) + "] z=[" + f4(hairBox.min[2]) + "," + f4(hairBox.max[2]) + "] width=" + f4(hairBox.size[0]));
}

for (const [who, b] of Object.entries(BODY)) {
  const skinMat = who === "jeongho" ? "jeongho_skin_mat" : "lena_skin_mat";
  const skin = primByMaterial(b.glb, skinMat);
  const seam = seams[who];
  const top = band(skin.pos, seam.body_seam_y_m - 1e-4, seam.body_seam_y_m + 1e-4);
  const rs = ringStats(top);
  const bb = bbox(skin.pos);
  const outfitMat = who === "jeongho" ? "jeongho_outfit_mat" : "lena_outfit_mat";
  const outfit = primByMaterial(b.glb, outfitMat);
  // shoulder width proxy: torso slice 8..12 cm below the seam (arms angle down below this band)
  const shBand = outfit.pos.filter((p) => p[1] >= seam.body_seam_y_m - 0.12 && p[1] <= seam.body_seam_y_m - 0.08);
  const shBox = bbox(shBand);
  const collarBand = outfit.pos.filter((p) => p[1] >= seam.body_seam_y_m - 0.02 && p[1] <= seam.body_seam_y_m + 1e-4);
  let collarRmax = 0;
  for (const p of collarBand) collarRmax = Math.max(collarRmax, Math.hypot(p[0], p[2] - seam.center_z_m));
  const outfitTopY = Math.max(...outfit.pos.map((p) => p[1]));
  out.bodies[who] = {
    skinPrimIndex: skin.primIndex, seamContract: seam,
    shoulderProxy: { ylo: seam.body_seam_y_m - 0.12, yhi: seam.body_seam_y_m - 0.08, width: shBox.size[0], xmin: shBox.min[0], xmax: shBox.max[0] },
    collarTop: { outfitTopY: outfitTopY, gapToSeam: seam.body_seam_y_m - outfitTopY, rMax: collarRmax, bandYlo: seam.body_seam_y_m - 0.02, bandYhi: seam.body_seam_y_m + 1e-4, bandCount: collarBand.length },
    measuredTopRing: { y: rs.bandY, center: rs.center, ringCount: rs.ringCount, rMin: rs.rMin, rMean: rs.rMean, rMax: rs.rMax, perimeter: rs.perimeter },
    skinBounds: bb,
  };
  console.log("BODY " + who + " prim=" + skin.primIndex + " skinTopY=" + f6(bb.max[1]) + " contractSeamY=" + f6(seam.body_seam_y_m) + " dy=" + f6(Math.abs(bb.max[1] - seam.body_seam_y_m)));
  console.log("  topRing y=" + f6(rs.bandY) + " center=(" + f6(rs.center[0]) + "," + f6(rs.center[1]) + "," + f6(rs.center[2]) + ") ringVerts=" + rs.ringCount + " rMin=" + f6(rs.rMin) + " rMax=" + f6(rs.rMax) + " perim=" + f6(rs.perimeter) + " (contract perim=" + f6(seam.body_perimeter_m) + " d=" + f6(Math.abs(rs.perimeter - seam.body_perimeter_m)) + ", dCenterZ=" + f6(Math.abs(rs.center[2] - seam.center_z_m)) + ")");
  console.log("  skinBounds x=[" + f4(bb.min[0]) + "," + f4(bb.max[0]) + "] y=[" + f4(bb.min[1]) + "," + f4(bb.max[1]) + "] z=[" + f4(bb.min[2]) + "," + f4(bb.max[2]) + "]");
  console.log("  shoulderProxy slice=[" + f4(shBox.min[1]) + "," + f4(shBox.max[1]) + "] width=" + f4(shBox.size[0]) + " x=[" + f4(shBox.min[0]) + "," + f4(shBox.max[0]) + "]");
  console.log("  collarTop outfitMaxY=" + f6(outfitTopY) + " gapToSeam=" + f6(seam.body_seam_y_m - outfitTopY) + " outerRmax(rel seamZ, top 2cm)=" + f6(collarRmax) + " bandVerts=" + collarBand.length);
}

console.log("== PLACE constants: translation = bodySeamPoint - bustNeckBasePoint (scale 1, yaw 0) ==");
for (const who of Object.keys(CLAY)) {
  const nb = out.busts[who].neckBase.center;
  const s = out.bodies[who].seamContract;
  const t = [s.center_x_m - nb[0], s.body_seam_y_m - nb[1], s.center_z_m - nb[2]];
  out.place[who] = { scale: 1, yaw: 0, translation: t, bustRef: nb, bodyRef: [s.center_x_m, s.body_seam_y_m, s.center_z_m] };
  console.log("  " + who + ": bustRef=(" + f6(nb[0]) + "," + f6(nb[1]) + "," + f6(nb[2]) + ") bodyRef=(" + f6(s.center_x_m) + "," + f6(s.body_seam_y_m) + "," + f6(s.center_z_m) + ") => translate=(" + f6(t[0]) + "," + f6(t[1]) + "," + f6(t[2]) + ")");
}
const fb = out.busts;
const headAbove = {
  jeongho: fb.jeongho.fullBounds.max[1] - fb.jeongho.neckBase.center[1],
  rena: fb.rena.fullBounds.max[1] - fb.rena.neckBase.center[1],
};
const totalTop = {
  jeongho: out.place.jeongho.translation[1] + fb.jeongho.fullBounds.max[1],
  rena: out.place.rena.translation[1] + fb.rena.fullBounds.max[1],
};
console.log("== PROPORTIONS (diagnostic only; old 15cm+/-3cm height rule is discarded) ==");
console.log("  bustHeightAboveSeam jeongho=" + f4(headAbove.jeongho) + " rena=" + f4(headAbove.rena));
console.log("  assembledTopY jeongho=" + f4(totalTop.jeongho) + " rena=" + f4(totalTop.rena) + " diff=" + f4(totalTop.jeongho - totalTop.rena));
console.log("  headShellWidth jeongho=" + f4(fb.jeongho.headShellBox.size[0]) + " rena=" + f4(fb.rena.headShellBox.size[0]));
console.log("  headShellCenterZ jeongho=" + f4(fb.jeongho.headShellBox.center[2]) + " rena=" + f4(fb.rena.headShellBox.center[2]) + " (neckBaseZ jeongho=" + f4(fb.jeongho.neckBase.center[2]) + " rena=" + f4(fb.rena.neckBase.center[2]) + ")");
console.log("  neckCircumferenceRatio bust/body: jeongho=" + f4(fb.jeongho.neckBase.perimeter / out.bodies.jeongho.seamContract.body_perimeter_m) + " rena=" + f4(fb.rena.neckBase.perimeter / out.bodies.rena.seamContract.body_perimeter_m));
console.log("  headShellWidth/shoulderWidth: jeongho=" + f4(fb.jeongho.headShellBox.size[0] / out.bodies.jeongho.shoulderProxy.width) + " rena(skin)=" + f4(fb.rena.headShellBox.size[0] / out.bodies.rena.shoulderProxy.width) + " rena(hair)=" + f4(fb.rena.hairBox.size[0] / out.bodies.rena.shoulderProxy.width));
console.log("  headsTall(assembledTop/bustHeightAboveSeam): jeongho=" + f4(totalTop.jeongho / headAbove.jeongho) + " rena=" + f4(totalTop.rena / headAbove.rena));
console.log("  collarTop gapToSeam: jeongho=" + f6(out.bodies.jeongho.collarTop.gapToSeam) + " rena=" + f6(out.bodies.rena.collarTop.gapToSeam) + " outerRmax jeongho=" + f6(out.bodies.jeongho.collarTop.rMax) + " rena=" + f6(out.bodies.rena.collarTop.rMax));
console.log("  neckRadius/collarRmax margin: jeongho=" + f6(out.bodies.jeongho.collarTop.rMax - fb.jeongho.neckBase.rMax) + " rena=" + f6(out.bodies.rena.collarTop.rMax - fb.rena.neckBase.rMax));
console.log("  headCenterZ - bodySeamZ (after placement, forward offset): jeongho=" + f4(fb.jeongho.headShellBox.center[2] + out.place.jeongho.translation[2] - out.bodies.jeongho.seamContract.center_z_m) + " rena=" + f4(fb.rena.headShellBox.center[2] + out.place.rena.translation[2] - out.bodies.rena.seamContract.center_z_m));
console.log("PLACE_JS");
console.log("const PLACE = {");
for (const who of Object.keys(CLAY)) {
  const t = out.place[who].translation;
  console.log("  " + who + ": { pos: [" + f6(t[0]) + ", " + f6(t[1]) + ", " + f6(t[2]) + "], yaw: 0.0, scale: 1.0 },");
}
console.log("};");
