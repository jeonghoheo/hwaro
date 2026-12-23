#!/usr/bin/env node
// measure_clay_p3_rena_b.mjs — P3 Rena prototype round B numeric report from the P3 GLB directly (no builder
// constants, no tolerance band). Reads assets/teaser/clay_p3/rena_proto/{rena_proto.glb,build_meta.json}.
// Reports: structure + meta<->GLB prim contract, neutral-gray palette, proportion (faceW / coat shoulder
// width, head height), ear height/embed gap/protrusion, neck diameter/exposure, coat shoulder corner,
// integrated nose midline profile continuity (bridge->tip), hair cap surface groove variation and fine
// strand count. Output: stdout only (redirect to run/measure_clay_p3_rena_b.out). Read-only.
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);
const GLB = P("assets/teaser/clay_p3/rena_proto_b/rena_proto_b.glb");
const META = P("assets/teaser/clay_p3/rena_proto_b/build_meta.json");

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
  return { json, acc, bytes: b.length };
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

const { json, acc, bytes } = loadGLB(GLB);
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

// neutral gray palette
let neutralMaxDiff = 0;
const grays = [];
for (const m of mats) {
  const c = (m.pbrMetallicRoughness || {}).baseColorFactor || [1, 1, 1, 1];
  neutralMaxDiff = Math.max(neutralMaxDiff, Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]));
  grays.push(Math.round(lin2srgb(c[0]) * 255));
}
console.log(" neutral palette: materials=" + mats.length + " channelSpreadMax=" + neutralMaxDiff.toExponential(2) +
  " sRGB8gray=[" + Math.min(...grays) + ".." + Math.max(...grays) + "] valueRatio=" + (Math.max(...grays) / Math.min(...grays)).toFixed(3));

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
// round B: lower band gaps — az occupancy from hair_cap TRIANGLES in the low band region (y <= 0.505; the upper
// single sheet ends at y >= ~0.535 everywhere, so this slab contains only the split lower bands).
const hc = byName.hair_cap;
const hcPos = hc.pos, hcIdx = hc.ides;
const azOf = (p) => Math.atan2(p[2] - 0.012, p[0]) * 180 / Math.PI;
const NBINS = 1800; // 0.1 deg bins from -180..180
const occ = new Int32Array(NBINS);
let triLow = 0;
for (let i = 0; i + 2 < hcIdx.length; i += 3) {
  const p0 = hcPos[hcIdx[i]], p1 = hcPos[hcIdx[i + 1]], p2 = hcPos[hcIdx[i + 2]];
  if (Math.max(p0[1], p1[1], p2[1]) > 0.505) continue;
  const a0 = azOf(p0), a1 = azOf(p1), a2 = azOf(p2);
  const lo = Math.min(a0, a1, a2), hi = Math.max(a0, a1, a2);
  if (hi - lo > 20) continue; // sanity: skip wrap artifacts
  triLow++;
  for (let b = Math.floor((lo + 180) * 10); b <= Math.ceil((hi + 180) * 10) && b < NBINS; b++) if (b >= 0) occ[b] = 1;
}
const runs = [];
let cur = null;
for (let b = 0; b < NBINS; b++) {
  if (occ[b] && cur === null) cur = [b, b];
  else if (occ[b] && cur !== null) cur[1] = b;
  else if (!occ[b] && cur !== null) { runs.push(cur); cur = null; }
}
if (cur !== null) runs.push(cur);
const gapsB = [];
for (let i = 1; i < runs.length; i++) gapsB.push((runs[i][0] - runs[i - 1][1]) * 0.1);
const bandPts = hcPos.filter((p) => p[1] <= 0.505);
const rMeanB = mean(bandPts.map((p) => Math.hypot(p[0], p[2] - 0.012)));
console.log(" hair lower bands (triangles y<=0.505, az occupancy 0.1deg): lowTris=" + triLow + " bandsDetected=" + runs.length +
  " realGaps=" + gapsB.length +
  " minGapDeg=" + (gapsB.length ? Math.min(...gapsB).toFixed(2) : "n/a") +
  " maxGapDeg=" + (gapsB.length ? Math.max(...gapsB).toFixed(2) : "n/a") +
  " meanGapDeg=" + (gapsB.length ? mean(gapsB).toFixed(2) : "n/a") + " rBand=" + f4(rMeanB) +
  " minGapMm=" + (gapsB.length ? (rMeanB * Math.min(...gapsB) * Math.PI / 180 * 1000).toFixed(1) : "n/a") +
  " (lowerSplitRealGap>0=" + (gapsB.length >= 3 && Math.min(...gapsB) > 0.2) + ")");
const nst = meta.normal_textures.stats;
console.log(" grain(normal map stats): clay_normal meanB=" + f2(nst.clay_normal.mean_b) + " p50Tilt=" + f2(nst.clay_normal.p50_tilt_deg) +
  " | fiber_normal meanB=" + f2(nst.fiber_normal.mean_b) + " p50Tilt=" + f2(nst.fiber_normal.p50_tilt_deg));
console.log(" noseSculpt(build_meta): protrusion=" + meta.nose_sculpt.protrusion_m + " maxStep2mm=" + meta.nose_sculpt.max_step_2mm + " continuous=" + meta.nose_sculpt.continuous);
console.log("== done ==");
