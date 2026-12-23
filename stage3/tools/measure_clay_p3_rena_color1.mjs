#!/usr/bin/env node
// measure_clay_p3_rena_color1.mjs — face color1 numeric report (copy of measure_clay_p3_rena_face3.mjs; neutral-gray gate replaced by color_contract gate; all geometry metrics kept).
// embedded PNG md5 / primPosMd5[15] additions). No builder constants, no tolerance band.
// Usage: node tools/measure_clay_p3_rena_color1.mjs [loop1|face1|face2|face3|color1|b|<path/to.glb>]
//   no arg / loop1 => assets/teaser/clay_p3/rena_loop1/rena_loop1.glb + its build_meta.json (baseline)
//   face1          => assets/teaser/clay_p3/rena_face1/rena_face1.glb + its build_meta.json (R1 accepted / R2 baseline)
//   face2          => assets/teaser/clay_p3/rena_face2/rena_face2.glb + its build_meta.json (R2 accepted / R3 baseline)
//   face3          => assets/teaser/clay_p3/rena_face3/rena_face3.glb + its build_meta.json (R3 baseline)
//   color1         => assets/teaser/clay_p3/rena_color1/rena_color1.glb + its build_meta.json (color1 candidate)
//   b              => assets/teaser/clay_p3/rena_proto_b/rena_proto_b.glb (round B)
//   <path.glb>     => that GLB + <same dir>/build_meta.json
// Reports: structure + meta<->GLB prim contract, neutral-gray palette, proportion (faceW / coat shoulder
// width, head height), ear height/embed gap/protrusion, neck diameter/exposure, coat shoulder corner,
// integrated nose midline profile continuity (bridge->tip), hair cap surface groove variation and fine
// strand count. Output: stdout only (redirect to run/measure_clay_p3_rena_b.out). Read-only.
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);
const ARG = process.argv[2] || "loop1";
let GLB, META;
if (ARG === "b") { GLB = P("assets", "teaser", "clay_p3", "rena_proto_b", "rena_proto_b.glb"); META = P("assets", "teaser", "clay_p3", "rena_proto_b", "build_meta.json"); }
else if (ARG === "loop1") { GLB = P("assets", "teaser", "clay_p3", "rena_loop1", "rena_loop1.glb"); META = P("assets", "teaser", "clay_p3", "rena_loop1", "build_meta.json"); }
else if (ARG === "face1") { GLB = P("assets", "teaser", "clay_p3", "rena_face1", "rena_face1.glb"); META = P("assets", "teaser", "clay_p3", "rena_face1", "build_meta.json"); }
else if (ARG === "face2") { GLB = P("assets", "teaser", "clay_p3", "rena_face2", "rena_face2.glb"); META = P("assets", "teaser", "clay_p3", "rena_face2", "build_meta.json"); }
else if (ARG === "face3") { GLB = P("assets", "teaser", "clay_p3", "rena_face3", "rena_face3.glb"); META = P("assets", "teaser", "clay_p3", "rena_face3", "build_meta.json"); }
else if (ARG === "color1") { GLB = P("assets", "teaser", "clay_p3", "rena_color1", "rena_color1.glb"); META = P("assets", "teaser", "clay_p3", "rena_color1", "build_meta.json"); }
else { GLB = path.resolve(ARG); META = path.join(path.dirname(GLB), "build_meta.json"); }

function loadGLB(file) {
  const b = fs.readFileSync(file);
  const jl = b.readUInt32LE(12);
  const json = JSON.parse(b.slice(20, 20 + jl).toString("utf8"));
  const off = 20 + jl;
  const bl = b.readUInt32LE(off);
  const bin = b.slice(off + 8, off + 8 + bl);
  function acc(i) {
    const a = json.accessors[i], bv = json.bufferViews[a.bufferView];
    const comps = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
    const ct = { 5126: 4, 5125: 4, 5123: 2, 5121: 1 }[a.componentType];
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
  return { json, acc, bytes: b.length, bin: bin, raw: b };
}

const f4 = (v) => Number(v.toFixed(4));
const f3 = (v) => Number(v.toFixed(3));
const f2 = (v) => Number(v.toFixed(2));
const bbox = (pts) => {
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const p of pts) for (let k = 0; k < 3; k++) { if (p[k] < mn[k]) mn[k] = p[k]; if (p[k] > mx[k]) mx[k] = p[k]; }
  return { mn, mx, size: [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]], center: [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2] };
};
const mean = (a) => a.reduce((s, v) => s + v, 0) / Math.max(a.length, 1);
const linfit = (pts) => {
  let sx = 0, sy = 0, sxx = 0, sxy = 0, n = 0;
  for (const p of pts) { sx += p[0]; sy += p[1]; sxx += p[0] * p[0]; sxy += p[0] * p[1]; n++; }
  return n < 2 ? 0 : (n * sxy - sx * sy) / (n * sxx - sx * sx);
};
const lin2srgb = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);

const { json, acc, bytes, bin } = loadGLB(GLB);
const meta = JSON.parse(fs.readFileSync(META, "utf8"));
const mats = json.materials;
const prims = json.meshes[0].primitives.map((p, gi) => ({
  gi, material: mats[p.material].name, pos: acc(p.attributes.POSITION), ides: acc(p.indices).map((x) => x[0]),
  tris: json.accessors[p.indices].count / 3, verts: json.accessors[p.attributes.POSITION].count,
  nt: mats[p.material].normalTexture ? mats[p.material].normalTexture.index : null
}));
// label by material slot name from build_meta (never by array order), then assert order/fields
const matToName = {};
for (const mp of meta.prims) {
  if (!mp.material || matToName[mp.material]) throw new Error("bad meta prims material " + mp.material);
  matToName[mp.material] = mp.name;
}
if (meta.prims.length !== prims.length) throw new Error("prim count mismatch meta=" + meta.prims.length + " glb=" + prims.length);
const byName = {};
for (const p of prims) {
  const nm = matToName[p.material];
  if (!nm || byName[nm]) throw new Error("prim label mismatch " + p.material);
  p.name = nm; byName[nm] = p;
}
for (let i = 0; i < prims.length; i++) {
  const mp = meta.prims[i], gp = prims[i];
  if (mp.index !== i || mp.name !== gp.name || mp.material !== gp.material || mp.triangles !== gp.tris) {
    throw new Error("meta prims[] vs GLB mismatch at " + i);
  }
}
console.log("== measure_clay_p3_rena_b (P3 rena prototype round B; A reference: cowlOuterW 0.4614, eyeW/faceW 0.176, eyeH 0.0330, faceW/coatW 0.358, ear protrusion 0.0051, neck exposed 0.0584) round " + meta.p3_round + "; glTF Y-up, front +Z, x = left-right) ==");
console.log(" file=" + GLB.replace(ROOT + "/", "") + " bytes=" + bytes + " md5=" + meta.glb_md5);
const texIdx = new Set(prims.map((p) => p.nt).filter((v) => v !== null));
console.log(" structure: nodes=" + json.nodes.length + " meshes=" + json.meshes.length + " prims=" + prims.length +
  " materials=" + json.materials.length + " images=" + json.images.length + " textures=" + json.textures.length +
  " pbr_prims=" + prims.filter((p) => p.nt !== null).length + " normalTextureIndices=[" + [...texIdx].sort().join(",") +
  "] imagesShared=" + (json.images.length === 2 && json.textures.length === 2 && texIdx.size === 2) +
  " metaPrimGate=OK(" + prims.length + " pairs)");

// face color1: color contract replaces the neutral-gray gate (expected per-slot sRGB8 hex; sources in color doc)
const COLOR1_EXPECT = {
  clay_p3_head: "#F7E1DB", clay_p3_ear_left: "#F7E1DB", clay_p3_ear_right: "#F7E1DB", clay_p3_neck: "#F7E1DB",
  clay_p3_lid: "#F7E1DB", clay_p3_eye_sclera: "#F5EADF", clay_p3_eye_iris: "#9A9470", clay_p3_eye_pupil: "#2B211C",
  clay_p3_brow: "#A76B53", clay_p3_lips: "#F5C2BB", clay_p3_hair_cap: "#DE9A6E", clay_p3_hair_fine: "#DE9A6E",
  clay_p3_earring: "#C9B38F", clay_p3_collar: "#F1E4CB", clay_p3_coat: "#9CBFAD"
};
let colorMaxDiff = 0, colorMismatch = 0;
const colorHex = {};
for (const m of mats) {
  const c = (m.pbrMetallicRoughness || {}).baseColorFactor || [1, 1, 1, 1];
  const rgb = [0, 1, 2].map((k) => Math.max(0, Math.min(255, Math.round(lin2srgb(c[k]) * 255))));
  const hex = "#" + rgb.map((v) => v.toString(16).padStart(2, "0")).join("").toUpperCase();
  colorHex[m.name] = hex;
  const exp = COLOR1_EXPECT[m.name];
  if (!exp) { colorMismatch++; continue; }
  const er = [parseInt(exp.slice(1, 3), 16), parseInt(exp.slice(3, 5), 16), parseInt(exp.slice(5, 7), 16)];
  for (let k = 0; k < 3; k++) colorMaxDiff = Math.max(colorMaxDiff, Math.abs(rgb[k] - er[k]));
  if (hex !== exp) colorMismatch++;
}
const colorOk = colorMismatch === 0 && Object.keys(colorHex).length === 15 && Object.keys(COLOR1_EXPECT).every((k) => colorHex[k] === COLOR1_EXPECT[k]);
console.log(" colorContract: materials=" + mats.length + " maxChannelDiff=" + colorMaxDiff + " mismatches=" + colorMismatch + " all15Exact=" + colorOk + " (expected map from color doc: P2 Rena palette refs)");
console.log(" paletteHex(15): " + mats.map((m) => m.name.replace("clay_p3_", "") + "=" + colorHex[m.name]).join(" "));
for (const p of prims) {
  const bb = bbox(p.pos);
  console.log("  [" + String(p.gi).padStart(2) + "] " + p.name.padEnd(12) + " mat=" + p.material.padEnd(22) +
    " tris=" + String(p.tris).padStart(5) + " verts=" + String(p.verts).padStart(5) +
    " bbox x[" + f4(bb.mn[0]) + "," + f4(bb.mx[0]) + "] y[" + f4(bb.mn[1]) + "," + f4(bb.mx[1]) + "] z[" + f4(bb.mn[2]) + "," + f4(bb.mx[2]) + "]");
}
const all = prims.flatMap((p) => p.pos);
const full = bbox(all);
console.log(" bust bbox: x[" + f4(full.mn[0]) + "," + f4(full.mx[0]) + "] y[" + f4(full.mn[1]) + "," + f4(full.mx[1]) + "] z[" + f4(full.mn[2]) + "," + f4(full.mx[2]) + "] height=" + f4(full.size[1]) +
  " totalTris=" + prims.reduce((s, p) => s + p.tris, 0));

const head = byName.head.pos;
const headBox = bbox(head);
const faceW = headBox.size[0];
const coat = byName.coat.pos;
const coatBox = bbox(coat);
const sclera = byName.eye_sclera.pos;
const sB = bbox(sclera);
const eyeY = (sB.mn[1] + sB.mx[1]) / 2;
const sL = bbox(sclera.filter((p) => p[0] < 0)), sR = bbox(sclera.filter((p) => p[0] > 0));
const eyeW = (sL.size[0] + sR.size[0]) / 2, eyeH = (sL.size[1] + sR.size[1]) / 2;
const iris = byName.eye_iris.pos;
const iL = iris.filter((p) => p[0] < 0), iR = iris.filter((p) => p[0] > 0);
const IPD = Math.abs(mean(iR.map((p) => p[0])) - mean(iL.map((p) => p[0])));
const lips = bbox(byName.lips.pos);
console.log(" proportion: faceW(head x)=" + f4(faceW) + " headH(head y)=" + f4(headBox.size[1]) +
  " coatShoulderW(coat prim x)=" + f4(coatBox.size[0]) +
  " | faceW/coatShoulderW=" + f3(faceW / coatBox.size[0]) + " (P2 baseline faceW/B1 shoulder proxy 0.629; P2 bust coat x 0.742 -> 0.526)");
console.log(" eye: eyeW=" + f4(eyeW) + " eyeH=" + f4(eyeH) + " IPD(iris mean x)=" + f4(IPD) + " eyeY=" + f4(eyeY) +
  " | eyeW/faceW=" + f3(eyeW / faceW) + " IPD/faceW=" + f3(IPD / faceW) + " gap/eyeW=" + f3((IPD - eyeW) / eyeW));
console.log(" mouth: mouthW=" + f4(lips.size[0]) + " lipH=" + f4(lips.size[1]) + " | mouthW/faceW=" + f3(lips.size[0] / faceW));

// ears (single curved plate each, embedded)
const earsL = byName.ear_left.pos, earsR = byName.ear_right.pos;
const ebL = bbox(earsL), ebR = bbox(earsR), eb = bbox([...earsL, ...earsR]);
const earH = (ebL.size[1] + ebR.size[1]) / 2, earW = (ebL.size[0] + ebR.size[0]) / 2, earDepth = (ebL.size[2] + ebR.size[2]) / 2;
const earMidY = eb.center[1];
const band = 0.012;
const headAtEar = head.filter((p) => Math.abs(p[1] - earMidY) <= band);
const headHalfAtEar = Math.max(...headAtEar.map((p) => Math.abs(p[0])));
const earMaxX = Math.max(...earsL.map((p) => Math.abs(p[0])), ...earsR.map((p) => Math.abs(p[0])));
const bandLo = earMidY - 0.06, bandHi = earMidY + 0.06;
const headMaxAbsXBand = Math.max(...head.filter((p) => p[1] >= bandLo && p[1] <= bandHi).map((p) => Math.abs(p[0])));
const earAll = [...earsL, ...earsR];
const earInnerMinAbsX = Math.min(...earAll.filter((p) => p[1] >= bandLo && p[1] <= bandHi).map((p) => Math.abs(p[0])));
const earGap = earInnerMinAbsX - headMaxAbsXBand;
console.log(" ear: earH=" + f4(earH) + " earW(X)=" + f4(earW) + " earDepth(Z)=" + f4(earDepth) + " earTopY=" + f4(eb.mx[1]) +
  " earTopAboveEye=" + f4(eb.mx[1] - eyeY) + " earMaxAbsX=" + f4(earMaxX) + " headHalfAtEar=" + f4(headHalfAtEar) +
  " protrusion=" + f4(earMaxX - headHalfAtEar) + " | earH/faceW=" + f3(earH / faceW) + " earTopAboveEye/faceW=" + f3((eb.mx[1] - eyeY) / faceW));
console.log(" earGap(ear inner |x| min - head |x| max in ear band y[" + f4(bandLo) + "," + f4(bandHi) + "]): gap=" + f4(earGap) +
  " m (earInnerMinAbsX=" + f4(earInnerMinAbsX) + " headMaxAbsXband=" + f4(headMaxAbsXBand) + "; negative = embedded/contact)");

// neck + exposure
const neck = byName.neck.pos;
const nb = bbox(neck);
const ringStats = (pts) => {
  const cx = mean(pts.map((p) => p[0])), cz = mean(pts.map((p) => p[2]));
  const r = pts.map((p) => Math.hypot(p[0] - cx, p[2] - cz));
  return { cx, cz, rMean: mean(r) };
};
const ringYs = [...new Set(neck.map((p) => Math.round(p[1] * 1e4) / 1e4))].sort((a, b) => a - b);
const midY = (nb.mn[1] + nb.mx[1]) / 2;
const nearYs = ringYs.slice().sort((a, b) => Math.abs(a - midY) - Math.abs(b - midY)).slice(0, 2);
const midPts = neck.filter((p) => nearYs.some((yy) => Math.abs(p[1] - yy) <= 1e-3));
const midRing = ringStats(midPts);
const midRingY = mean(midPts.map((p) => p[1]));
const chinY = headBox.mn[1];
const collarTopY = Math.max(...byName.collar.pos.map((p) => p[1]));
const lowerFace = eyeY - chinY;
console.log(" neck: rings y=[" + ringYs.map((v) => f4(v)).join(",") + "] midRing y=" + f4(midRingY) + " diam=" + f4(2 * midRing.rMean) +
  " neckW/faceW=" + f3((2 * midRing.rMean) / faceW) + " | chinY=" + f4(chinY) + " collarTopY=" + f4(collarTopY) +
  " exposed=" + f4(chinY - collarTopY) + " exposed/lowerFace=" + f3((chinY - collarTopY) / lowerFace));

// shoulder corner of the coat silhouette (top profile on |x| 0.10..0.34)
const bins = [];
for (let x0 = 0.10; x0 <= 0.34; x0 += 0.01) {
  const pts = coat.filter((p) => Math.abs(p[0]) >= x0 && Math.abs(p[0]) < x0 + 0.01 && p[1] > 0.35 && p[1] < 0.64);
  if (pts.length) bins.push({ x: x0 + 0.005, top: Math.max(...pts.map((p) => p[1])) });
}
let drop = -1, xS = null;
for (let i = 1; i < bins.length; i++) {
  if (bins[i].x < 0.13 || bins[i].x > 0.30) continue;
  const d = bins[i - 1].top - bins[i].top;
  if (d > drop) { drop = d; xS = bins[i].x; }
}
const topAt = (xlo, xhi) => {
  const pts = coat.filter((p) => Math.abs(p[0]) >= xlo && Math.abs(p[0]) <= xhi && p[1] > 0.35 && p[1] < 0.64);
  return pts.length ? Math.max(...pts.map((p) => p[1])) : NaN;
};
const innerPts = bins.filter((b) => b.x >= 0.10 && b.x <= xS), outerPts = bins.filter((b) => b.x >= xS && b.x <= 0.33);
const innerDeg = Math.atan(Math.abs(linfit(innerPts.map((b) => [b.x, b.top])))) * 180 / Math.PI;
const outerDeg = Math.atan(Math.abs(linfit(outerPts.map((b) => [b.x, b.top])))) * 180 / Math.PI;
console.log(" shoulder(coat top profile): shoulderPoint x=" + f3(xS) + " innerSlope=" + f2(innerDeg) + " deg outerSlope=" + f2(outerDeg) +
  " deg cornerTurn=" + f2(outerDeg - innerDeg) + " deg fixedIntervalDrop[xS-0.02..xS+0.02]=" +
  f4(topAt(xS - 0.02, xS - 0.015) - topAt(xS + 0.015, xS + 0.02)) + " m");

// integrated nose profile: midline vertices (|x| very small, front side z>0)
const midline = head.filter((p) => Math.abs(p[0]) < 0.0015 && p[2] > 0.0 && p[1] > 0.74 && p[1] < 0.935).sort((a, b) => b[1] - a[1]);
const sidePts = head.filter((p) => Math.abs(p[0]) >= 0.075 && Math.abs(p[0]) <= 0.100 && p[1] >= 0.80 && p[1] <= 0.86);
const faceRefZ = Math.max(...sidePts.map((p) => p[2]));
let tip = midline[0], maxStep = 0, maxStepY = 0;
for (let i = 0; i < midline.length; i++) {
  if (midline[i][2] > tip[2]) tip = midline[i];
  if (i > 0) {
    const d = Math.abs(midline[i][2] - midline[i - 1][2]);
    if (d > maxStep) { maxStep = d; maxStepY = midline[i][1]; }
  }
}
console.log(" nose(head integrated sculpt, midline vertices |x|<0.0015, front): count=" + midline.length +
  " tip y=" + f4(tip[1]) + " frontZ=" + f4(tip[2]) + " faceRefZ(side max)=" + f4(faceRefZ) +
  " protrusion=" + f4(tip[2] - faceRefZ) + " maxStepBetweenMidlineVerts=" + f4(maxStep) + " m at y=" + f4(maxStepY) +
  " | protrusion/faceW=" + f3((tip[2] - faceRefZ) / faceW));
console.log(" nose profile (midline verts top->bottom, y : frontZ):");
console.log("  " + midline.map((p) => f4(p[1]) + ":" + f4(p[2])).join("  "));

// hair cap surface grooves (radial variation on a crown band) + sheet/fine inventory
const hairCap = byName.hair_cap.pos;
// crown-back band: safely inside the cap (back hairline pol 92..118 deg, away from the forehead edge)
const hairBand = hairCap.filter((p) => p[1] >= 0.960 && p[1] <= 0.980 && p[2] <= -0.060);
const azBins = new Map();
for (const p of hairBand) {
  const ang = Math.atan2(p[2] - 0.012, p[0]) * 180 / Math.PI;
  const k = Math.round(ang / 3.0);
  const r = Math.hypot(p[0], p[2] - 0.012);
  if (!azBins.has(k)) azBins.set(k, []);
  azBins.get(k).push(r);
}
const azKeys = [...azBins.keys()].sort((a, b) => a - b);
const rSeries = azKeys.map((k) => mean(azBins.get(k)));
// detrend the elliptical base shape with a wide moving average; the residual is the groove displacement
const W = 8;
const resid = rSeries.map((r, i) => {
  const lo = Math.max(0, i - W), hi = Math.min(rSeries.length, i + W + 1);
  let s = 0;
  for (let k = lo; k < hi; k++) s += rSeries[k];
  return r - s / (hi - lo);
});
const grooveAmp = Math.max(...resid.map((v) => Math.abs(v)));
let peaks = 0;
for (let i = 1; i < resid.length - 1; i++) {
  if (resid[i] > resid[i - 1] && resid[i] >= resid[i + 1] && resid[i] > grooveAmp * 0.35) peaks++;
}
const rMin = Math.min(...rSeries), rMax = Math.max(...rSeries);
const fineParts = (meta.parts || []).filter((p) => p.material === "p3_hair_fine");
const sheetParts = (meta.parts || []).filter((p) => p.material === "p3_hair");
console.log(" hair: sheetParts=" + sheetParts.map((p) => p.name).join(",") + " (p3_hair tris=" + byName.hair_cap.tris + ")" +
  " fineStrands=" + fineParts.length + " (p3_hair_fine tris=" + byName.hair_fine.tris + ")" +
  " thickLockParts=" + (meta.parts || []).filter((p) => /crown|long|hair_side_|hair_front_|rib/i.test(p.name)).length);
console.log(" hairCap grooves at crown-back band y[0.960,0.980] z<=-0.06: azBins(3deg)=" + azKeys.length + " rawRadialRange=" + f4(rMax - rMin) +
  " m detrendedGrooveAmp=" + f4(grooveAmp) + " m (" + f2(grooveAmp * 1000) + " mm) peakCount=" + peaks +
  " (surface displacement grooves present=" + (peaks >= 3 && grooveAmp >= 0.0008) + ")");

// round B: cowl roll outer width (cowl prim bbox x) vs A 0.4614 (-20% target -> 0.369 +/- 2%p)
const cowlBox = bbox(byName.collar.pos);
const cowlW = cowlBox.size[0];
console.log(" cowl: outerWidth(cowl prim x)=" + f4(cowlW) + " m vs A 0.4614 -> ratio=" + f3(cowlW / 0.4614) + " (target 0.80 +/-0.02) cowlH=" + f4(cowlBox.size[1]));
// ===== hairTail block v8 (plane cross-section slice + 10-slot band grouping; identical for B baseline and loop1) =====
{
  const hc = byName.hair_cap;
  const hcPos = hc.pos, hcIdx = hc.ides;
  const azOf = (p) => Math.atan2(p[2] + 0.012, p[0]) * 180 / Math.PI;
  const radOf = (p) => Math.hypot(p[0], p[2] + 0.012);
  const fOff = (p) => constUnused(p);
  function constUnused(p) { return p; }
  const NBIN = 3600;
  function planeSlice(ym) {
    // cross-section of the hair prim at the horizontal plane y = ym: az occupancy intervals from triangle-plane segments
    const occ = new Uint8Array(NBIN);
    let segs = 0;
    for (let i = 0; i + 2 < hcIdx.length; i += 3) {
      const a = hcPos[hcIdx[i]], b = hcPos[hcIdx[i + 1]], c = hcPos[hcIdx[i + 2]];
      const da = a[1] - ym, db = b[1] - ym, dc = c[1] - ym;
      if ((da > 0 && db > 0 && dc > 0) || (da < 0 && db < 0 && dc < 0)) continue;
      const pts = [];
      const E = [[a, b, da, db], [b, c, db, dc], [c, a, dc, da]];
      for (const [p, q, dp, dq] of E) {
        if ((dp > 0 && dq < 0) || (dp < 0 && dq > 0)) {
          const t = dp / (dp - dq);
          pts.push([p[0] + t * (q[0] - p[0]), p[2] + t * (q[2] - p[2])]);
        }
      }
      if (pts.length < 2) continue;
      const AZ = (pt) => Math.atan2(pt[1] + 0.012, pt[0]) * 180 / Math.PI;
      const a1 = AZ(pts[0]), a2 = AZ(pts[1]);
      const lo = Math.min(a1, a2), hi = Math.max(a1, a2);
      if (hi - lo > 25 || lo < -170 || hi > -10) continue;
      segs++;
      for (let k = Math.floor((lo + 180) * 10); k <= Math.ceil((hi + 180) * 10) && k < NBIN; k++) if (k >= 0) occ[k] = 1;
    }
    const runs = [];
    let cur = null;
    for (let k = 0; k < NBIN; k++) {
      if (occ[k] && cur === null) cur = [k, k];
      else if (occ[k] && cur !== null) cur[1] = k;
      else if (!occ[k] && cur !== null) { runs.push({ a0: cur[0] / 10 - 180, a1: cur[1] / 10 - 180, w: (cur[1] - cur[0] + 1) / 10 }); cur = null; }
    }
    if (cur !== null) runs.push({ a0: cur[0] / 10 - 180, a1: cur[1] / 10 - 180, w: (cur[1] - cur[0] + 1) / 10 });
    const gaps = [];
    for (let i = 1; i < runs.length; i++) gaps.push(+(runs[i].a0 - runs[i - 1].a1).toFixed(2));
    const covered = runs.reduce((s, r) => s + r.w, 0);
    return { runs, gaps, segs, coveredFrac: covered / 144.0, maxRun: runs.length ? Math.max(...runs.map((r) => r.w)) : 0,
      minGap: gaps.length ? Math.min(...gaps) : -1 };
  }
  // G4 slice: scan horizontal planes y 0.43..0.72 (0.002 step); keep valid split-only slices (no sheet run >25 deg, covered<0.95),
  // pick the one with the most band runs, tie-break larger min gap.
  let best = null;
  for (let y = 0.43; y <= 0.72 + 1e-9; y += 0.002) {
    const s = planeSlice(y);
    const valid = s.runs.length >= 8 && s.gaps.length >= 7 && s.maxRun < 25 && s.coveredFrac < 0.95 && s.minGap > 0.2;
    if (!valid) continue;
    if (!best || s.runs.length > best.s.runs.length || (s.runs.length === best.s.runs.length && s.minGap > best.s.minGap)) best = { y, s };
  }
  const S = best ? best.s : null;
  const sliceValid = !!S && S.runs.length >= 8 && S.gaps.length >= 7 && S.maxRun < 25 && S.coveredFrac < 0.95;
  if (S) {
    console.log(" hairTail slice(planeCrossSection): ymid=" + f3(best.y) + " segs=" + S.segs + " bandsDetected=" + S.runs.length +
      " realGaps=" + S.gaps.length + " minGapDeg=" + S.minGap.toFixed(2) + " meanGapDeg=" + mean(S.gaps).toFixed(2) +
      " maxRunDeg=" + S.maxRun.toFixed(2) + " coveredFrac=" + S.coveredFrac.toFixed(3) + " sliceValid(splitOnly,noSheetMixed)=" + sliceValid);
  } else {
    console.log(" hairTail slice(planeCrossSection): no valid slice found sliceValid=false");
  }
  // 10 equal azimuth slots over the measured curtain span (band grouping: slot k = nearest band az range)
  const seen = new Set();
  const uq = [];
  for (const p of hcPos) {
    const k = Math.round(p[0] * 1e5) + "," + Math.round(p[1] * 1e5) + "," + Math.round(p[2] * 1e5);
    if (seen.has(k)) continue;
    seen.add(k);
    const a = azOf(p), r = radOf(p);
    if (p[1] > 0.30 && p[1] <= 0.70 && a > -170 && a < -10) uq.push({ y: p[1], az: a, r, x: p[0], z: p[2] });
  }
  const azLo = Math.min(...uq.map((o) => o.az)), azHi = Math.max(...uq.map((o) => o.az));
  const NB = 10, slotW = (azHi - azLo) / NB;
  const bands = [];
  for (let k = 0; k < NB; k++) {
    const a0 = azLo + slotW * k, a1 = a0 + slotW, c = (a0 + a1) / 2;
    const bv = uq.filter((o) => o.az >= a0 - 0.03 && o.az <= a1 + 0.03);
    if (bv.length < 20) { bands.push(null); continue; }
    const yMin = Math.min(...bv.map((o) => o.y));
    const azr = bv.map((o) => o.az);
    const wSplit = Math.max(...azr) - Math.min(...azr);   // band's widest row = row at split (t=0.72)
    // tip az width: bottom 0.036 m window (covers scallop +-0.015 + row slope + one row)
    const tip = bv.filter((o) => o.y <= yMin + 0.036);
    const taz = tip.map((o) => o.az);
    const wTip = Math.max(...taz) - Math.min(...taz);
    // bottom outline scallop: min y per 0.5 deg az bin within bottom 0.030 m, linear detrend, half-range
    const bins = new Map();
    for (const o of bv.filter((q) => q.y <= yMin + 0.030)) { const kk = Math.round(o.az * 2); if (!bins.has(kk)) bins.set(kk, []); bins.get(kk).push(o.y); }
    const keys = [...bins.keys()].sort((a, b) => a - b);
    const xs = keys.map((kk) => kk / 2), ys = keys.map((kk) => Math.min(...bins.get(kk)));
    let sc = null;
    if (xs.length >= 4) {
      const mx = mean(xs), my = mean(ys);
      let num = 0, den = 0;
      for (let j = 0; j < xs.length; j++) { num += (xs[j] - mx) * (ys[j] - my); den += (xs[j] - mx) ** 2; }
      const slp = den > 1e-9 ? num / den : 0;
      const res = ys.map((y, j) => y - (my + slp * (xs[j] - mx)));
      sc = (Math.max(...res) - Math.min(...res)) / 2;
    }
    // tip thickness: pair outer/inner layers by (y,az) signature in the bottom 8 mm
    const tp = new Map();
    for (const o of bv.filter((q) => q.y <= yMin + 0.008)) {
      const key = Math.round(o.y * 2000) + "_" + Math.round(o.az * 18);
      if (!tp.has(key)) tp.set(key, []);
      tp.get(key).push(o.r);
    }
    const spreads = [];
    for (const arr of tp.values()) if (arr.length >= 2) spreads.push(Math.max(...arr) - Math.min(...arr));
    // T3: band-centre az line (+-1.7 deg) max radius (split/bend plateau) vs lowest 12 mm radius
    const cl = bv.filter((o) => Math.abs(o.az - c) <= 1.7);
    const rMax = cl.length ? Math.max(...cl.map((o) => o.r)) : null;
    const ycMin = cl.length ? Math.min(...cl.map((o) => o.y)) : null;
    const botCl = cl.filter((o) => o.y <= ycMin + 0.012);
    const rBot = botCl.length ? mean(botCl.map((o) => o.r)) : null;
    bands.push({ k, n: bv.length, yMin, wSplit, wTip, ratio: wSplit > 0 ? wTip / wSplit : null, sc,
      thick: spreads.length ? mean(spreads) : null, rMax, rBot, bv });
  }
  const valid = bands.filter(Boolean);
  const ratios = valid.map((b) => b.ratio).filter((v) => v !== null);
  const scs = valid.map((b) => b.sc).filter((v) => v !== null);
  const ths = valid.map((b) => b.thick).filter((v) => v !== null);
  const bottoms = valid.map((b) => b.yMin);
  const rSplit = mean(valid.map((b) => b.rMax).filter((v) => v !== null));
  const rBottom = mean(valid.map((b) => b.rBot).filter((v) => v !== null));
  console.log(" hairTail slots: bandsWithVerts=" + valid.length + " / 10 azLo=" + f2(azLo) + " azHi=" + f2(azHi) + " slotW=" + f2(slotW) +
    " vertsPerBandU=[" + bands.map((b) => b ? b.n : 0).join(",") + "] bandBottomY=[" + bands.map((b) => b ? f3(b.yMin) : "na").join(",") + "]");
  console.log(" hairTail T1 tipWidth: meanRatio(w_tip/w_split)=" + (ratios.length ? f3(mean(ratios)) : "n/a") +
    " maxRatio=" + (ratios.length ? f3(Math.max(...ratios)) : "n/a") + " meanWsplit=" + f3(mean(valid.map((b) => b.wSplit))) +
    " deg meanWtip=" + f3(mean(valid.map((b) => b.wTip))) + " deg perBandRatio=[" + bands.map((b) => b && b.ratio !== null ? f3(b.ratio) : "na").join(",") + "]");
  console.log(" hairTail T2 endHeight: spread(max-min band bottom y)=" + f4(Math.max(...bottoms) - Math.min(...bottoms)) +
    " m | perBandScallopAmp mean=" + (scs.length ? f4(mean(scs)) : "n/a") + " max=" + (scs.length ? f4(Math.max(...scs)) : "n/a") + " m (bottom outline, detrended)");
  console.log(" hairTail T3 drape: r_split(band-centre max radius mean)=" + f4(rSplit) + " m r_bottom(band-centre lowest 12mm mean)=" + f4(rBottom) +
    " m r_bottom-r_split=" + f4(rBottom - rSplit) + " m");
  console.log(" hairTail T4 tipThickness: mean=" + (ths.length ? f4(mean(ths)) : "n/a") + " m min=" + (ths.length ? f4(Math.min(...ths)) : "n/a") +
    " max=" + (ths.length ? f4(Math.max(...ths)) : "n/a") + " (paired outer/inner by (y,az), bottom 8mm)");
  // coat / collar clearance for the band vertices
  const lowVerts = valid.flatMap((b) => b.bv);
  const coatP = byName.coat.pos, collarP = byName.collar.pos;
  function minDistTo(pts, ref) {
    let md = 1e9, cnt2 = 0, cnt5 = 0;
    for (const p of pts) {
      let dmin = 1e9;
      for (const q of ref) {
        const dx = p.x - q[0], dy = p.y - q[1], dz = p.z - q[2];
        const d2 = dx * dx + dy * dy + dz * dz;
        if (d2 < dmin) dmin = d2;
      }
      const d = Math.sqrt(dmin);
      if (d < md) md = d;
      if (d < 0.002) cnt2++;
      if (d < 0.005) cnt5++;
    }
    return { md, cnt2, cnt5 };
  }
  const dCoat = minDistTo(lowVerts, coatP);
  const dCollar = minDistTo(lowVerts, collarP);
  console.log(" hairTail clip: unique curtain verts(y<=0.70)=" + lowVerts.length + " minDistToCoat=" + f4(dCoat.md) + " m (<2mm=" + dCoat.cnt2 + ",<5mm=" + dCoat.cnt5 +
    ") minDistToCollar=" + f4(dCollar.md) + " m (<2mm=" + dCollar.cnt2 + ",<5mm=" + dCollar.cnt5 + ") | clipFree(>=2mm)=" + (dCoat.md >= 0.002 && dCollar.md >= 0.002));
  // T6 fine-strand hug check: every unique fine-strand vertex must sit near the hair surface (nearest hair_cap unique vertex),
  // no lifted loops. Report bbox y too.
  {
    const seenF = new Set();
    const finePts = [];
    for (const p of byName.hair_fine.pos) {
      const k = Math.round(p[0] * 1e5) + "," + Math.round(p[1] * 1e5) + "," + Math.round(p[2] * 1e5);
      if (seenF.has(k)) continue;
      seenF.add(k);
      finePts.push(p);
    }
    const capU = [];
    const seenC = new Set();
    for (const p of hcPos) {
      const k = Math.round(p[0] * 1e5) + "," + Math.round(p[1] * 1e5) + "," + Math.round(p[2] * 1e5);
      if (seenC.has(k)) continue;
      seenC.add(k);
      if (p[1] > 0.35) capU.push(p);
    }
    let maxD = 0, sumD = 0;
    for (const p of finePts) {
      let dm = 1e9;
      for (const q of capU) {
        const dx = p[0] - q[0], dy = p[1] - q[1], dz = p[2] - q[2];
        const d2 = dx * dx + dy * dy + dz * dz;
        if (d2 < dm) dm = d2;
      }
      const d = Math.sqrt(dm);
      if (d > maxD) maxD = d;
      sumD += d;
    }
    const fineY = finePts.map((p) => p[1]);
    console.log(" hairFine hugcheck: uniqueFineVerts=" + finePts.length + " yRange=[" + f3(Math.min(...fineY)) + "," + f3(Math.max(...fineY)) +
      "] distToHairSurface(nearest unique hair vert) mean=" + f3(sumD / finePts.length) + " m max=" + f3(maxD) + " m | hugOK(max<=0.025)=" + (maxD <= 0.025));
  }
}

const nst = meta.normal_textures.stats;
console.log(" grain(normal map stats): clay_normal meanB=" + f2(nst.clay_normal.mean_b) + " p50Tilt=" + f2(nst.clay_normal.p50_tilt_deg) +
  " | fiber_normal meanB=" + f2(nst.fiber_normal.mean_b) + " p50Tilt=" + f2(nst.fiber_normal.p50_tilt_deg));
console.log(" noseSculpt(build_meta): protrusion=" + meta.nose_sculpt.protrusion_m + " maxStep2mm=" + meta.nose_sculpt.max_step_2mm + " continuous=" + meta.nose_sculpt.continuous);
// ===== face1 R0-A additions: normalScale / effP50Tilt / embedded PNG md5 / primPosMd5[15] =====
{
  const md5hex = (buf) => crypto.createHash("md5").update(buf).digest("hex");
  // normalTexture.scale per material (null = property absent => glTF default 1.0)
  const nsc = mats.map((m) => {
    const nt = m.normalTexture;
    const sc = nt && typeof nt.scale === "number" ? nt.scale : null;
    return { name: m.name, hasNT: !!nt, scale: sc };
  });
  console.log(" normalScale: " + nsc.map((x) => x.name + "=" + (x.hasNT ? (x.scale === null ? "1.0(absent)" : x.scale.toFixed(3)) : "none")).join(" "));
  const pbrN = nsc.filter((x) => x.hasNT);
  const dev = pbrN.filter((x) => x.name !== "clay_p3_head" && Math.abs((x.scale === null ? 1.0 : x.scale) - 1.0) > 1e-9);
  const hm = nsc.find((x) => x.name === "clay_p3_head");
  const headScale = hm && hm.hasNT ? (hm.scale === null ? 1.0 : hm.scale) : null;
  const othersAt1orAbsent = dev.length === 0;
  console.log(" normalScaleGate: head=" + (headScale === null ? "n/a" : headScale.toFixed(3)) + " pbrNormalSlots=" + pbrN.length +
    " othersAt1orAbsent=" + othersAt1orAbsent + " headOnlySelected=" +
    (headScale !== null && Math.abs(headScale - 1.0) > 1e-9 && othersAt1orAbsent) +
    " nonHeadDeviation=[" + dev.map((x) => x.name + "=" + (x.scale === null ? "absent" : x.scale)).join(",") + "]");
  // head effP50Tilt = atan(scale * tan(p50Tilt_deg)) with clay_normal p50Tilt from build_meta stats
  const p50c = meta.normal_textures.stats.clay_normal.p50_tilt_deg;
  const eff = headScale === null ? null : Math.atan(headScale * Math.tan(p50c * Math.PI / 180)) * 180 / Math.PI;
  console.log(" effP50Tilt(head): baseP50Tilt(clay_normal)=" + f2(p50c) + " deg headNormalScale=" + (headScale === null ? "n/a" : headScale.toFixed(3)) +
    " effP50Tilt=" + (eff === null ? "n/a" : f2(eff) + " deg") + " gate(8..12deg)=" + (eff !== null && eff >= 8.0 && eff <= 12.0));
  // embedded image PNG md5 (images stored as bufferViews)
  for (let ii = 0; ii < json.images.length; ii++) {
    const im = json.images[ii];
    const bv = json.bufferViews[im.bufferView];
    const start = bv.byteOffset || 0;
    const buf = bin.slice(start, start + bv.byteLength);
    console.log(" embeddedImage[" + ii + "] name=" + (im.name || "(none)") + " mime=" + im.mimeType + " bytes=" + bv.byteLength + " md5=" + md5hex(buf));
  }
  // primPosMd5[15]: per-prim POSITION rounded to 1e-5, lexicographically sorted, md5
  const ppm = [];
  for (const p of prims) {
    const rows = p.pos.map((v) => v.map((x) => String(Math.round(x * 1e5))).join(","));
    rows.sort();
    ppm.push(md5hex(Buffer.from(rows.join(";"), "utf8")));
  }
  console.log(" primPosMd5(15, POSITION rounded 1e-5, sorted, md5): " + ppm.map((h, i) => prims[i].name + "=" + h).join(" "));
  console.log(" primPosMd5_list=" + ppm.join(","));
}
// ===== face2 R2 additions: eyeOpening (left/right lid separation), irisRimW, irisW =====
{
  // eyeOpening definition (per side): split the lid prim vertices at the sclera bbox center y (eyeY);
  // upper lid = lid verts with y > eyeY, lower lid = lid verts with y <= eyeY;
  // opening_side = min(y of upper lid) - max(y of lower lid)  ("상안검 최저 y - 하안검 최고 y");
  // eyeOpening = mean(opening_left, opening_right).
  const lid = byName.lid.pos;
  const sides = [["left", lid.filter((p) => p[0] < 0)], ["right", lid.filter((p) => p[0] > 0)]];
  const opens = [];
  const detail = [];
  for (const [nm, pts] of sides) {
    const up = pts.filter((p) => p[1] > eyeY);
    const lo = pts.filter((p) => p[1] <= eyeY);
    const upMin = Math.min(...up.map((p) => p[1]));
    const loMax = Math.max(...lo.map((p) => p[1]));
    const open = upMin - loMax;
    opens.push(open);
    detail.push(nm + ":upperMinY=" + f4(upMin) + ",lowerMaxY=" + f4(loMax) + ",open=" + f4(open));
  }
  const eyeOpening = mean(opens);
  // irisRimW / irisW: per-eye x-span (split left/right x<0 / x>0 like eyeW, then mean) of the eye_pupil prim
  // (iris_rim + pupil share material p3_eye_pupil; rim is the outer x extent) and the eye_iris prim.
  const sideSpanMean = (pts) => {
    const L = pts.filter((p) => p[0] < 0), R = pts.filter((p) => p[0] > 0);
    return (bbox(L).size[0] + bbox(R).size[0]) / 2;
  };
  const rimPts = byName.eye_pupil.pos, irisPts = byName.eye_iris.pos;
  const rimL = bbox(rimPts.filter((p) => p[0] < 0)).size[0], rimR = bbox(rimPts.filter((p) => p[0] > 0)).size[0];
  const irL = bbox(irisPts.filter((p) => p[0] < 0)).size[0], irR = bbox(irisPts.filter((p) => p[0] > 0)).size[0];
  const irisRimW = sideSpanMean(rimPts), irisW = sideSpanMean(irisPts);
  console.log(" eye2: eyeOpening=" + f4(eyeOpening) + " m (splitLid at scleraCenterY=" + f4(eyeY) + "; " + detail.join("; ") + ")");
  console.log(" eye2Spans: irisRimW=" + f4(irisRimW) + " m (per-eye x-span mean of eye_pupil prim; left=" + f4(rimL) + ", right=" + f4(rimR) +
    ") irisW=" + f4(irisW) + " m (per-eye x-span mean of eye_iris prim; left=" + f4(irL) + ", right=" + f4(irR) + ")");
}
// ===== face3 R3 additions =====
{
  const headPtsAll = byName.head.pos;
  // ---- lips ----
  const lipsPts = byName.lips.pos;
  const lb = bbox(lipsPts);
  const hAtLips = headPtsAll.filter((p) => Math.abs(p[0]) < 0.005 && p[1] >= lb.mn[1] && p[1] <= lb.mx[1]);
  const headFrontAtLips = Math.max(...hAtLips.map((p) => p[2]));
  const lipProtrusion = lb.mx[2] - headFrontAtLips;
  const lipDepth = lb.size[2];
  const browPrimPts = byName.brow.pos; // p3_feature prim: brows + mouth_line
  const mouthLine = browPrimPts.filter((p) => p[1] < 0.80);
  const mlMaxZ = Math.max(...mouthLine.map((p) => p[2]));
  const mouthLineRecess = lb.mx[2] - mlMaxZ;
  console.log(" lip3: lipProtrusion=" + f4(lipProtrusion) + " m (lipsMaxZ=" + f4(lb.mx[2]) + " - headFrontAtLips=" + f4(headFrontAtLips) +
    " @|x|<0.005,y in lips bbox) lipDepth(lips bbox z range)=" + f4(lipDepth) + " m lipH=" + f4(lb.size[1]) + " mouthW=" + f4(lb.size[0]));
  console.log(" mouthLine3: mouthLineRecess=" + f4(mouthLineRecess) + " m (lipsMaxZ " + f4(lb.mx[2]) + " - mouth_line max z " + f4(mlMaxZ) + "; mouth_line verts=" + mouthLine.length + ")");

  // ---- nose front: 2mm x-profile raycast on head triangles at alar height y=0.7862 ----
  const HP = byName.head.pos, HI = byName.head.ides;
  function frontZAt(x, y) {
    let best = -1e9;
    for (let i = 0; i + 2 < HI.length; i += 3) {
      const a = HP[HI[i]], b = HP[HI[i + 1]], c = HP[HI[i + 2]];
      const x1 = b[0] - a[0], y1 = b[1] - a[1], x2 = c[0] - a[0], y2 = c[1] - a[1];
      const det = x1 * y2 - x2 * y1;
      if (Math.abs(det) < 1e-12) continue;
      const px = x - a[0], py = y - a[1];
      const u = (px * y2 - x2 * py) / det, v = (x1 * py - y1 * px) / det;
      if (u < -1e-9 || v < -1e-9 || u + v > 1 + 1e-9) continue;
      const z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]);
      if (z > best) best = z;
    }
    return best;
  }
  const Y_ALAR = 0.7862; // alar height = NOSE_Z - 0.003*SZ on the R0/R1/R2 baseline (NOSE_Z 0.78962, SZ 1.15385)
  const pxs = [], pzs = [];
  for (let x = 0; x <= 0.036 + 1e-9; x += 0.002) { pxs.push(Number(x.toFixed(4))); pzs.push(frontZAt(x, Y_ALAR)); }
  const chord = (x) => pzs[0] + (pzs[pzs.length - 1] - pzs[0]) * (x / 0.036);
  let alarProminence = -1e9, sw = 0, sxw = 0;
  for (let i = 0; i < pxs.length; i++) {
    const x = pxs[i];
    if (x < 0.010 - 1e-9 || x > 0.030 + 1e-9) continue;
    const r = pzs[i] - chord(x);
    if (r > alarProminence) alarProminence = r;
    if (r > 0) { sw += r; sxw += r * x; }
  }
  const alarPeakX = sw > 0 ? sxw / sw : NaN;
  // nostril depth: at the nostril column (|x| in 0.006..0.012), linear-in-y interpolation between the two
  // neighboring vertex rows (y ~0.7645 and ~0.7838) minus the vertex z at the nostril-center row (y ~0.7740), per side, then mean.
  const seenH = new Set(); const uH = [];
  for (const p of headPtsAll) {
    const k = p.map((v) => Math.round(v * 1e5)).join(",");
    if (seenH.has(k)) continue; seenH.add(k);
    if (Math.abs(p[0]) >= 0.006 && Math.abs(p[0]) <= 0.012 && p[1] >= 0.760 && p[1] <= 0.790 && p[2] > 0.15) uH.push(p);
  }
  const nostril = [];
  for (const sgn of [1, -1]) {
    const pts = uH.filter((p) => Math.sign(p[0]) === sgn);
    const lo = pts.filter((p) => p[1] < 0.770).sort((a, b) => a[1] - b[1]);
    const mi = pts.filter((p) => p[1] >= 0.770 && p[1] < 0.779).sort((a, b) => a[1] - b[1]);
    const hi = pts.filter((p) => p[1] >= 0.779).sort((a, b) => a[1] - b[1]);
    if (!lo.length || !mi.length || !hi.length) { nostril.push({ side: sgn, depth: null }); continue; }
    const L = lo[lo.length - 1], M = mi[0], H = hi[hi.length - 1];
    const fr = (M[1] - L[1]) / (H[1] - L[1]);
    const smooth = L[2] + fr * (H[2] - L[2]);
    nostril.push({ side: sgn, depth: smooth - M[2], y: [L[1], M[1], H[1]], x: M[0] });
  }
  const nostrilVals = nostril.map((o) => o.depth).filter((v) => v !== null);
  const nostrilDepth = nostrilVals.length ? mean(nostrilVals) : NaN;
  console.log(" noseFront3: alarProminence=" + f4(alarProminence) + " m alarPeakX=" + f4(alarPeakX) +
    " m (2mm x-profile raycast y=" + Y_ALAR + ", chord x=0..0.036, residual window 0.010..0.030, weighted centroid)");
  console.log(" nostrilDepth3=" + f4(nostrilDepth) + " m (vertical linear y-interp at nostril column minus center-row z; " +
    nostril.map((o) => (o.side > 0 ? "R" : "L") + ":" + (o.depth === null ? "n/a" : f4(o.depth)) + "@y[" + (o.y ? o.y.map((v) => f4(v)).join(",") : "") + "]").join(" ") + ")");

  // ---- brows ----
  const browV = browPrimPts.filter((p) => p[1] >= 0.82);
  const browHi = browV.filter((p) => p[1] > 0.84);
  const browGap = mean(browHi.map((p) => p[1])) - eyeY;
  const perSide = [];
  for (const sgn of [1, -1]) {
    const pts = browV.filter((p) => Math.sign(p[0]) === sgn);
    const axs = pts.map((p) => Math.abs(p[0]));
    const xmin = Math.min(...axs), xmax = Math.max(...axs), span = xmax - xmin;
    const x0 = xmin + 0.30 * span, x1 = xmin + 0.70 * span;
    const mid = pts.filter((p) => Math.abs(p[0]) >= x0 && Math.abs(p[0]) <= x1);
    const ysMid = mid.map((p) => p[1]);
    const thick = Math.max(...ysMid) - Math.min(...ysMid);
    const inner = pts.filter((p) => Math.abs(p[0]) <= xmin + 0.15 * span);
    const outer = pts.filter((p) => Math.abs(p[0]) >= xmax - 0.15 * span);
    const io = mean(inner.map((p) => p[1])) - mean(outer.map((p) => p[1]));
    perSide.push({ span, thick, io, nMid: mid.length });
  }
  const browThickness = mean(perSide.map((o) => o.thick));
  const browIO = mean(perSide.map((o) => o.io));
  const browXSpan = mean(perSide.map((o) => o.span));
  console.log(" brow3: browGap=" + f4(browGap) + " m (mean y of brow verts y>0.84 minus eyeY=" + f4(eyeY) + ") browThickness=" + f4(browThickness) +
    " m (per-side middle-x 40..70% band y-range; L/R=" + f4(perSide[1].thick) + "/" + f4(perSide[0].thick) + ")");
  console.log(" brow3b: browInnerMinusOuterZ(vertical y, inner 15% - outer 15%)=" + f4(browIO) + " m (L/R=" + f4(perSide[1].io) + "/" + f4(perSide[0].io) +
    ") browXSpan(per-side x extent mean)=" + f4(browXSpan) + " m (L/R=" + f4(perSide[1].span) + "/" + f4(perSide[0].span) + ")");

  // ---- palette hex per material (channel-spread 0 expected) ----
  const hexLine = mats.map((m) => {
    const c = (m.pbrMetallicRoughness || {}).baseColorFactor || [1, 1, 1, 1];
    const g = Math.round(lin2srgb(c[0]) * 255);
    return m.name.replace("clay_p3_", "") + "=#" + g.toString(16).padStart(2, "0").repeat(3);
  });
}
console.log("== done ==");
