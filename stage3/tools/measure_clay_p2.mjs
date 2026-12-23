#!/usr/bin/env node
// measure_clay_p2.mjs — P2 reconstruct measurement from the P2 GLBs directly (no builder constants,
// no tolerance band). Round path = argv[2] if given, default "r2" (input round; r1 measured via `node
// tools/measure_clay_p2.mjs r1`). Reads:
//   assets/teaser/clay_p2/<round>/jeongho/jeongho_clay.glb (+ build_meta.json)
//   assets/teaser/clay_p2/<round>/rena/rena_clay.glb       (+ build_meta.json)
//   assets/teaser/body/{jeongho,lena}_body.glb             (+ build_meta.json seam contract)
// Prim labels come from build_meta prims[] matched by material slot name (array order never trusted);
// GLB primitive order is then asserted equal to build_meta prims[] order.
// Reports the P2 primitive table (name/index/material/triangles/vertices/bbox), texture sharing proof
// (2 images / 2 textures, every normalTexture index in {0,1}), and the 3D geometry metrics in the GLB
// head-local frame (glTF Y-up, front +Z, x = left-right). Output: stdout only (redirect to
// run/measure_clay_p2.out). Read-only.
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);
const ROUND = process.argv[2] || "r2";
const BUST = {
  jeongho: {
    glb: P("assets/teaser/clay_p2/" + ROUND + "/jeongho/jeongho_clay.glb"),
    meta: P("assets/teaser/clay_p2/" + ROUND + "/jeongho/build_meta.json"),
  },
  rena: {
    glb: P("assets/teaser/clay_p2/" + ROUND + "/rena/rena_clay.glb"),
    meta: P("assets/teaser/clay_p2/" + ROUND + "/rena/build_meta.json"),
  },
};
const BODY = {
  jeongho: { glb: P("assets/teaser/body/jeongho_body.glb"), meta: P("assets/teaser/body/build_meta.json"), key: "jeongho" },
  rena: { glb: P("assets/teaser/body/lena_body.glb"), meta: P("assets/teaser/body/build_meta.json"), key: "lena" },
};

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

const f4 = (v) => Number(v.toFixed(4));
const f3 = (v) => Number(v.toFixed(3));
const f2 = (v) => Number(v.toFixed(2));
const bbox = (pts) => {
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const p of pts) for (let k = 0; k < 3; k++) { if (p[k] < mn[k]) mn[k] = p[k]; if (p[k] > mx[k]) mx[k] = p[k]; }
  return { mn, mx, size: [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]], center: [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2] };
};
const mean = (arr) => arr.reduce((s, v) => s + v, 0) / Math.max(arr.length, 1);
const linfit = (pts) => {
  let sx = 0, sy = 0, sxx = 0, sxy = 0, n = 0;
  for (const p of pts) { sx += p[0]; sy += p[1]; sxx += p[0] * p[0]; sxy += p[0] * p[1]; n++; }
  if (n < 2) return 0;
  return (n * sxy - sx * sy) / (n * sxx - sx * sx);
};

console.log("== measure_clay_p2 (P2 " + ROUND + " GLB direct; glTF Y-up, front +Z, x = left-right) ==");
const PLACE = {};
for (const [who, cfg] of Object.entries(BUST)) {
  const { json, accessor, bytes } = loadGLB(cfg.glb);
  const meta = JSON.parse(fs.readFileSync(cfg.meta, "utf8"));
  const mesh = json.meshes[0];
  const prims = mesh.primitives.map((p, gi) => {
    const mdoc = json.materials[p.material];
    const pos = accessor(p.attributes.POSITION);
    const tris = json.accessors[p.indices].count / 3;
    return { gi, material: mdoc.name, pos, tris, verts: pos.length, nt: mdoc.normalTexture ? mdoc.normalTexture.index : null };
  });
  // F3: label primitives by material slot name from build_meta (not by array position), then assert
  // GLB order == build_meta prims[] order and fields match one pair at a time.
  const primMeta = meta.prims || [];
  const matToName = {};
  for (const mp of primMeta) {
    if (!mp.material || matToName[mp.material]) throw new Error("duplicate/missing slot material in build_meta: " + mp.material);
    matToName[mp.material] = mp.name;
  }
  if (primMeta.length !== prims.length) throw new Error("prim count mismatch meta=" + primMeta.length + " glb=" + prims.length);
  const byName = {};
  for (const p of prims) {
    const nm = matToName[p.material];
    if (!nm) throw new Error("GLB primitive material not in build_meta: " + p.material);
    if (byName[nm]) throw new Error("duplicate prim name " + nm);
    p.name = nm;
    byName[nm] = p;
  }
  for (let i = 0; i < prims.length; i++) {
    const mp = primMeta[i], gp = prims[i];
    if (mp.index !== i || mp.name !== gp.name || mp.material !== gp.material || mp.triangles !== gp.tris) {
      throw new Error("build_meta prims[] vs GLB mismatch at " + i + ": meta=" + JSON.stringify(mp) +
        " glb=" + gp.name + "/" + gp.material + "/" + gp.tris);
    }
  }
  const texIdx = new Set(prims.map((p) => p.nt).filter((v) => v !== null));
  const normalCount = prims.filter((p) => p.nt !== null).length;

  console.log("===== " + who + " =====");
  console.log(" file=" + cfg.glb.replace(ROOT + "/", "") + " bytes=" + bytes + " md5=" + meta.glb_md5);
  console.log(" structure: nodes=" + json.nodes.length + " meshes=" + json.meshes.length + " prims=" + prims.length +
    " materials=" + json.materials.length + " images=" + json.images.length + " textures=" + json.textures.length +
    " pbr_prims=" + normalCount + " normalTextureIndices=[" + [...texIdx].sort().join(",") + "]" +
    " imagesShared=" + (json.images.length === 2 && json.textures.length === 2 && texIdx.size === 2));
  console.log(" prims:");
  for (const p of prims) {
    const bb = bbox(p.pos);
    console.log("  [" + String(p.gi).padStart(2) + "] " + p.name.padEnd(20) + " mat=" + p.material.padEnd(26) +
      " tris=" + String(p.tris).padStart(5) + " verts=" + String(p.verts).padStart(5) +
      " bbox x[" + f4(bb.mn[0]) + "," + f4(bb.mx[0]) + "] y[" + f4(bb.mn[1]) + "," + f4(bb.mx[1]) +
      "] z[" + f4(bb.mn[2]) + "," + f4(bb.mx[2]) + "]");
  }
  const all = prims.flatMap((p) => p.pos);
  const full = bbox(all);
  console.log(" bust bbox: x[" + f4(full.mn[0]) + "," + f4(full.mx[0]) + "] y[" + f4(full.mn[1]) + "," + f4(full.mx[1]) +
    "] z[" + f4(full.mn[2]) + "," + f4(full.mx[2]) + "] height=" + f4(full.size[1]));

  const head = byName.head.pos;
  const headBox = bbox(head);
  const faceW = headBox.size[0];
  const sclera = byName.eye_sclera.pos;
  const sL = bbox(sclera.filter((p) => p[0] < 0)), sR = bbox(sclera.filter((p) => p[0] > 0));
  const eyeW = (sL.size[0] + sR.size[0]) / 2, eyeH = (sL.size[1] + sR.size[1]) / 2;
  const irisPrim = byName.eye_iris.pos;
  const irisL = irisPrim.filter((p) => p[0] < 0), irisR = irisPrim.filter((p) => p[0] > 0);
  const IPD = Math.abs(mean(irisR.map((p) => p[0])) - mean(irisL.map((p) => p[0])));
  const eyeY = (bbox(sclera).mn[1] + bbox(sclera).mx[1]) / 2;
  const lips = bbox(byName.lips.pos);
  const mouthW = lips.size[0], lipH = lips.size[1];

  console.log(" face: faceW(head prim x)=" + f4(faceW) + " m; head bbox y[" + f4(headBox.mn[1]) + "," + f4(headBox.mx[1]) + "]");
  console.log(" eye: eyeW=" + f4(eyeW) + " eyeH=" + f4(eyeH) + " IPD(iris mean x)=" + f4(IPD) +
    " eyeY=" + f4(eyeY) + " | eyeW/faceW=" + f3(eyeW / faceW) + " IPD/faceW=" + f3(IPD / faceW) +
    " gap/eyeW=" + f3((IPD - eyeW) / eyeW) + " eyeH/faceW=" + f3(eyeH / faceW));
  console.log(" mouth: mouthW=" + f4(mouthW) + " lipH=" + f4(lipH) + " | mouthW/faceW=" + f3(mouthW / faceW) + " lipH/faceW=" + f3(lipH / faceW));

  // Nose: Rena has a dedicated clay_nose prim; Jeongho's nose is an integrated sculpt field inside head.
  const noseBandLo = eyeY - 0.085, noseBandHi = eyeY - 0.022;
  const sidePts = head.filter((p) => Math.abs(p[0]) >= 0.075 && Math.abs(p[0]) <= 0.125 && p[1] >= noseBandLo && p[1] <= noseBandHi);
  const refZ = Math.max(...sidePts.map((p) => p[2]));
  let noseTipZ, noseTipY, alarW, tipW, noseLen, protrusion;
  if (byName.nose) {
    const nb = bbox(byName.nose.pos);
    noseTipZ = nb.mx[2];
    protrusion = noseTipZ - refZ;
    alarW = nb.size[0];
    noseLen = eyeY - nb.mn[1];
    const front = byName.nose.pos.filter((p) => p[2] >= noseTipZ - 0.010);
    tipW = Math.max(...front.map((p) => p[0])) - Math.min(...front.map((p) => p[0]));
    noseTipY = byName.nose.pos.reduce((best, p) => (p[2] > best[2] ? p : best), byName.nose.pos[0])[1];
    console.log(" nose (clay_nose prim): alarW=" + f4(alarW) + " tipW(front 10mm slice)=" + f4(tipW) + " noseLen(eyeY-noseMinY)=" + f4(noseLen) +
      " frontZ=" + f4(noseTipZ) + " faceRefZ(side max)=" + f4(refZ) + " protrusion=" + f4(protrusion) +
      " | alarW/faceW=" + f3(alarW / faceW) + " tipW/faceW=" + f3(tipW / faceW));
  } else {
    const relief = head.filter((p) => Math.abs(p[0]) <= 0.06 && p[1] >= noseBandLo && p[1] <= noseBandHi && p[2] > refZ + 0.001);
    noseTipZ = Math.max(...relief.map((p) => p[2]));
    protrusion = noseTipZ - refZ;
    const front = relief.filter((p) => p[2] >= noseTipZ - 0.010);
    tipW = Math.max(...front.map((p) => p[0])) - Math.min(...front.map((p) => p[0]));
    const half = relief.filter((p) => p[2] >= refZ + 0.5 * protrusion);
    alarW = Math.max(...half.map((p) => p[0])) - Math.min(...half.map((p) => p[0]));
    const low = relief.filter((p) => p[2] >= refZ + 0.35 * protrusion);
    noseLen = eyeY - Math.min(...low.map((p) => p[1]));
    noseTipY = relief.reduce((best, p) => (p[2] > best[2] ? p : best), relief[0])[1];
    console.log(" nose (head integrated sculpt field, virtual region |x|<=0.06 y[eyeY-0.085,eyeY-0.022]): alarW(half-protrusion x-span)=" + f4(alarW) +
      " tipW(front 10mm slice)=" + f4(tipW) + " noseLen=" + f4(noseLen) + " frontZ=" + f4(noseTipZ) + " faceRefZ(side max)=" + f4(refZ) +
      " protrusion=" + f4(protrusion) + " | alarW/faceW=" + f3(alarW / faceW) + " tipW/faceW=" + f3(tipW / faceW) + " noseL/lowerFace=" + f3(noseLen / (eyeY - headBox.mn[1])));
  }
  if (byName.nose) console.log(" noseL/lowerFace=" + f3(noseLen / (eyeY - headBox.mn[1])));

  const earsL = byName.ear_skin_L.pos, earsR = byName.ear_skin_R.pos;
  const ears = [...earsL, ...earsR];
  const ebL = bbox(earsL), ebR = bbox(earsR), eb = bbox(ears);
  // F4: contract definition — earW = ears prim bbox X width (left-right), earH = Y height, earDepth = Z (front-back).
  const earW = (ebL.size[0] + ebR.size[0]) / 2;
  const earH = (ebL.size[1] + ebR.size[1]) / 2;
  const earDepth = (ebL.size[2] + ebR.size[2]) / 2;
  const earMidY = eb.center[1];
  const headAtEar = head.filter((p) => Math.abs(p[1] - earMidY) <= 0.012);
  const headHalfX = Math.max(...headAtEar.map((p) => Math.abs(p[0])));
  const earMaxX = Math.max(...ears.map((p) => Math.abs(p[0])));
  // Ear/head contact gap in the ear-height band (ear center y +/- 0.06): ear_skin inner |x| min minus head |x| max.
  // gap <= 0 means the ear skin touches / embeds into the head side (negative = overlap depth).
  const earBandLo = eb.center[1] - 0.06, earBandHi = eb.center[1] + 0.06;
  const headInEarBand = head.filter((p) => p[1] >= earBandLo && p[1] <= earBandHi);
  const headMaxAbsXBand = Math.max(...headInEarBand.map((p) => Math.abs(p[0])));
  const earInBand = ears.filter((p) => p[1] >= earBandLo && p[1] <= earBandHi);
  const earInnerMinAbsX = Math.min(...earInBand.map((p) => Math.abs(p[0])));
  const earGap = earInnerMinAbsX - headMaxAbsXBand;
  console.log(" ear: earH=" + f4(earH) + " earW(X bbox width)=" + f4(earW) + " earDepth(Z front-back)=" + f4(earDepth) +
    " earTopY=" + f4(eb.mx[1]) +
    " earTopAboveEye=" + f4(eb.mx[1] - eyeY) + " earMaxAbsX=" + f4(earMaxX) + " headHalfAtEar=" + f4(headHalfX) +
    " protrusion=" + f4(earMaxX - headHalfX) +
    " | earH/faceW=" + f3(earH / faceW) + " earW/faceW=" + f3(earW / faceW) + " earDepth/faceW=" + f3(earDepth / faceW) +
    " earTopAboveEye/faceW=" + f3((eb.mx[1] - eyeY) / faceW));
  console.log(" earGap(ear_skin inner |x| min - head |x| max in ear band y[" + f4(earBandLo) + "," + f4(earBandHi) + "]): gap=" +
    f4(earGap) + " m (earInnerMinAbsX=" + f4(earInnerMinAbsX) + " headMaxAbsXband=" + f4(headMaxAbsXBand) +
    "; gap<=0 = contact/embed)");

  const neck = byName.neck.pos;
  const nb = bbox(neck);
  const ringStats = (pts) => {
    const cx = mean(pts.map((p) => p[0])), cz = mean(pts.map((p) => p[2]));
    const r = pts.map((p) => Math.hypot(p[0] - cx, p[2] - cz));
    return { cx, cz, rMean: mean(r), rMin: Math.min(...r), rMax: Math.max(...r) };
  };
  const botRing = ringStats(neck.filter((p) => p[1] <= nb.mn[1] + 1e-4));
  const ringYs = [...new Set(neck.map((p) => Math.round(p[1] * 1e4) / 1e4))].sort((a, b) => a - b);
  const midY = (nb.mn[1] + nb.mx[1]) / 2;
  const nearYs = ringYs.slice().sort((a, b) => Math.abs(a - midY) - Math.abs(b - midY)).slice(0, 2);
  const midPts = neck.filter((p) => nearYs.some((yy) => Math.abs(p[1] - yy) <= 1e-3));
  const midRing = ringStats(midPts);
  const midRingY = mean(midPts.map((p) => p[1]));
  const collarPrim = prims.find((p) => p.name === "collar");
  const collarTopY = Math.max(...collarPrim.pos.map((q) => q[1]));
  const knitPrim = prims.find((p) => p.name === "collar_knit");
  const knitTopY = knitPrim ? Math.max(...knitPrim.pos.map((q) => q[1])) : null;
  const chinY = headBox.mn[1];
  const lowerFace = eyeY - chinY;
  const neckExposed = chinY - collarTopY;
  console.log(" neck prim rings y=[" + ringYs.map((v) => f4(v)).join(",") + "]; baseRing y=" + f4(nb.mn[1]) + " center=(" + f4(botRing.cx) + "," + f4(botRing.cz) + ") diam=" + f4(2 * botRing.rMean) +
    " | midRing(nearest rings) y=" + f4(midRingY) + " diam=" + f4(2 * midRing.rMean) + " rMean=" + f4(midRing.rMean) + " neckW/faceW=" + f3((2 * midRing.rMean) / faceW));
  console.log(" neckExposed(standalone, chinY - outer collar prim maxY): chinY=" + f4(chinY) + " collarTopY=" + f4(collarTopY) + " exposed=" + f4(neckExposed) +
    " lowerFace=" + f4(lowerFace) + " exposed/lowerFace=" + f3(neckExposed / lowerFace) +
    (knitTopY !== null ? " | inner knit roll topY=" + f4(knitTopY) : ""));

  const hairPrims = prims.filter((p) => p.name.startsWith("hair_"));
  const hairBox = bbox(hairPrims.flatMap((p) => p.pos));
  console.log(" hair: prims=" + hairPrims.map((p) => p.name + "(" + p.tris + "t)").join(" + ") +
    " | hairW=" + f4(hairBox.size[0]) + " hairW/faceW=" + f3(hairBox.size[0] / faceW) + " topY=" + f4(hairBox.mx[1]));

  // Bust's own shoulder silhouette (outfit_rest prim): top profile on |x| bins, fixed-interval drop + corner turn.
  const outfit = byName.outfit_rest.pos;
  const bins = [];
  for (let x0 = 0.10; x0 <= 0.30; x0 += 0.01) {
    const pts = outfit.filter((p) => Math.abs(p[0]) >= x0 && Math.abs(p[0]) < x0 + 0.01 && p[1] > 0.35 && p[1] < 0.64);
    if (pts.length) bins.push({ x: x0 + 0.005, top: Math.max(...pts.map((p) => p[1])) });
  }
  let drop = -1, xS = null;
  for (let i = 1; i < bins.length; i++) {
    if (bins[i].x < 0.13 || bins[i].x > 0.27) continue;
    const d = bins[i - 1].top - bins[i].top;
    if (d > drop) { drop = d; xS = bins[i].x; }
  }
  const topAt = (xlo, xhi) => {
    const pts = outfit.filter((p) => Math.abs(p[0]) >= xlo && Math.abs(p[0]) <= xhi && p[1] > 0.35 && p[1] < 0.64);
    return pts.length ? Math.max(...pts.map((p) => p[1])) : NaN;
  };
  const innerPts = bins.filter((b) => b.x >= 0.10 && b.x <= xS);
  const outerPts = bins.filter((b) => b.x >= xS && b.x <= 0.29);
  const innerDeg = Math.atan(Math.abs(linfit(innerPts.map((b) => [b.x, b.top])))) * 180 / Math.PI;
  const outerDeg = Math.atan(Math.abs(linfit(outerPts.map((b) => [b.x, b.top])))) * 180 / Math.PI;
  const fixedDrop = topAt(xS - 0.02, xS - 0.015) - topAt(xS + 0.015, xS + 0.02);
  console.log(" bust shoulder(outfit_rest top profile |x| 0.10..0.30, shoulderPoint=max 0.01-bin drop in 0.13..0.27): shoulderPoint x=" + f3(xS) +
    " maxBinDrop=" + f4(drop) + " innerSlope=" + f2(innerDeg) + " deg outerSlope=" + f2(outerDeg) +
    " cornerTurn=" + f2(outerDeg - innerDeg) + " deg fixedIntervalDrop[xS-0.02..xS+0.02]=" + f4(fixedDrop) + " m");

  const nst = meta.normal_textures.stats;
  console.log(" grain(normal map stats, from build_meta): clay_normal meanB=" + f2(nst.clay_normal.mean_b) + " p50Tilt=" + f2(nst.clay_normal.p50_tilt_deg) +
    " deg maxTilt=" + f2(nst.clay_normal.max_tilt_deg) + " deg | fiber_normal meanB=" + f2(nst.fiber_normal.mean_b) + " p50Tilt=" + f2(nst.fiber_normal.p50_tilt_deg) + " deg");

  PLACE[who] = { neckBase: [botRing.cx, nb.mn[1], botRing.cz] };
  console.log(" neckBasePoint(standalone bust) = [" + f4(botRing.cx) + ", " + f4(nb.mn[1]) + ", " + f4(botRing.cz) + "]");
  console.log(" primScaleCheck: sum(prims.triangles)=" + prims.reduce((s, p) => s + p.tris, 0) + " totalTriangles=" + meta.triangles + " sumVerts=" + prims.reduce((s, p) => s + p.verts, 0));
}

// Body B1 shoulder proxy + seam contract + PLACE re-derivation (new P2 scene only; existing scene untouched).
console.log("== body B1 seam / shoulder / PLACE (new preview scene only) ==");
const bodyMeta = JSON.parse(fs.readFileSync(BODY.jeongho.meta, "utf8"));
const seams = { jeongho: bodyMeta.characters.jeongho.seam, rena: bodyMeta.characters.lena.seam };
for (const [who, cfg] of Object.entries(BODY)) {
  const { json, accessor } = loadGLB(cfg.glb);
  const seam = seams[who];
  const prim = json.meshes[0].primitives.find((p) => json.materials[p.material].name.endsWith("outfit_mat"));
  const outfit = accessor(prim.attributes.POSITION);
  const bandPts = outfit.filter((p) => p[1] >= seam.body_seam_y_m - 0.12 && p[1] <= seam.body_seam_y_m - 0.08);
  const shoulderW = bbox(bandPts).size[0];
  const bins = [];
  for (let x0 = 0.10; x0 <= 0.50; x0 += 0.02) {
    const pts = outfit.filter((p) => Math.abs(p[0]) >= x0 && Math.abs(p[0]) < x0 + 0.02 && p[1] > seam.body_seam_y_m - 0.45 && p[1] < seam.body_seam_y_m + 0.01);
    if (pts.length) bins.push({ x: x0 + 0.01, top: Math.max(...pts.map((p) => p[1])) });
  }
  let drop = -1, xS = null;
  for (let i = 1; i < bins.length; i++) {
    if (bins[i].x < 0.25) continue;
    const d = bins[i - 1].top - bins[i].top;
    if (d > drop) { drop = d; xS = bins[i].x; }
  }
  const topAt = (xlo, xhi) => {
    const pts = outfit.filter((p) => Math.abs(p[0]) >= xlo && Math.abs(p[0]) <= xhi && p[1] > seam.body_seam_y_m - 0.45 && p[1] < seam.body_seam_y_m + 0.01);
    return pts.length ? Math.max(...pts.map((p) => p[1])) : NaN;
  };
  const innerPts = bins.filter((b) => b.x >= 0.12 && b.x <= xS - 0.02);
  const outerPts = bins.filter((b) => b.x >= xS + 0.02 && b.x <= xS + 0.12);
  const innerDeg = Math.atan(Math.abs(linfit(innerPts.map((b) => [b.x, b.top])))) * 180 / Math.PI;
  const outerDeg = Math.atan(Math.abs(linfit(outerPts.map((b) => [b.x, b.top])))) * 180 / Math.PI;
  const fixedDrop = topAt(xS - 0.02, xS - 0.015) - topAt(xS + 0.015, xS + 0.02);
  const faceW = who === "jeongho" ? 0.49 : 0.39;
  console.log(" " + who + " B1: seam=(x " + f4(seam.center_x_m) + ", y " + f4(seam.body_seam_y_m) + ", z " + f4(seam.center_z_m) + ")" +
    " shoulderW proxy(y seam-10cm)=" + f4(shoulderW) + " shoulderPoint x=" + f3(xS) + " innerSlope=" + f2(innerDeg) +
    " deg outerSlope=" + f2(outerDeg) + " deg cornerTurn=" + f2(outerDeg - innerDeg) + " deg fixedIntervalDrop=" + f4(fixedDrop) + " m" +
    " (body-only reference; faceW/shoulderW=" + f3(faceW / shoulderW) + ")");
  const nb = PLACE[who].neckBase;
  PLACE[who].place = [seam.center_x_m - nb[0], seam.body_seam_y_m - nb[1], seam.center_z_m - nb[2]];
  console.log(" PLACE " + who + ": bodySeam(" + f4(seam.center_x_m) + ", " + f4(seam.body_seam_y_m) + ", " + f4(seam.center_z_m) +
    ") - neckBase(" + f4(nb[0]) + ", " + f4(nb[1]) + ", " + f4(nb[2]) + ") = [" + f4(PLACE[who].place[0]) + ", " + f4(PLACE[who].place[1]) + ", " + f4(PLACE[who].place[2]) + "] (scale 1, yaw 0)");
}
console.log("== done ==");
