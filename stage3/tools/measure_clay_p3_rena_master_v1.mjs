#!/usr/bin/env node
// measure_clay_p3_rena_master_v1.mjs — S0-gate numeric report for rena_master_v1.glb (S1 remodel build).
// Follows measure_clay_p3_rena_color1.mjs conventions: read-only GLB + adjacent build_meta.json,
// meta<->GLB prim contract, color contract by material slot name, stdout report only.
// Frame: glTF Y-up, front +Z, x = left-right. S0 refs: docs/design/pilot-12s-v1-remodel-v1.md
// (master_metrics.json md5 34b7c1ee20f0d055e62ef95d4d632855). Tolerances are S0 proposal bands (assumptions).
// Usage (from stage3): node tools/measure_clay_p3_rena_master_v1.mjs [master_v1 | <path/to.glb>]
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);
const ARG = process.argv[2] || "master_v1";
let GLB, META;
if (ARG === "master_v1") {
  GLB = P("assets", "teaser", "clay_p3", "rena_master_v1", "rena_master_v1.glb");
  META = P("assets", "teaser", "clay_p3", "rena_master_v1", "build_meta.json");
} else {
  GLB = path.resolve(ARG);
  META = path.join(path.dirname(GLB), "build_meta.json");
}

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
const bbox = (pts) => {
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const p of pts) for (let k = 0; k < 3; k++) { if (p[k] < mn[k]) mn[k] = p[k]; if (p[k] > mx[k]) mx[k] = p[k]; }
  return { mn, mx, size: [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]], center: [(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, (mn[2] + mx[2]) / 2] };
};
const mean = (a) => a.reduce((s, v) => s + v, 0) / Math.max(a.length, 1);
const lin2srgb = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);

// S0 targets (docs/design/pilot-12s-v1-remodel-v1.md; master_metrics.json md5 34b7c1ee20f0d055e62ef95d4d632855)
const S0 = {
  faceW_over_faceH: 0.763, forehead_over_faceW: 232 / 489, chin_lower_over_faceW: 100 / 489, jaw30_over_faceW: 147 / 489,
  eye_frac_from_chin: 0.558, ipd_over_faceW: 256.8 / 489, iris_dia_over_ipd: 0.295, pupil_iris_area: 0.13,
  brow_above_eye_over_faceH: 0.169, brow_span_over_faceW: 0.337,
  nose_len_over_faceH: 148.6 / 641,
  lips_w_over_faceW: 223 / 489, lips_frac_from_chin: 0.211,
  neck_len_over_faceH: 0.435, neck_width_over_faceW: 170 / 489,
  hair_len_over_faceH: 1383 / 641, hair_taper: 0.585, hair_taper_band: [0.50, 0.70],
  stud_count: 2, stud_d_over_faceW: 0.036,
  hex: { hair: "#8B3C1A", skin: "#E7A882", lips: "#BB5945", top: "#D9A797", iris_outer: "#72501E", iris_inner: "#5E451D" },
};
const EXPECT_HEX = {
  clay_p3_head: "#E7A882", clay_p3_ear_left: "#E7A882", clay_p3_ear_right: "#E7A882", clay_p3_neck: "#E7A882", clay_p3_lid: "#E7A882",
  clay_p3_eye_sclera: "#F5EADF", clay_p3_eye_iris: "#72501E", clay_p3_eye_pupil: "#2B211C", clay_p3_brow: "#883C19", clay_p3_lips: "#BB5945",
  clay_p3_hair_cap: "#8B3C1A", clay_p3_hair_fine: "#8B3C1A", clay_p3_earring: "#C7AD94", clay_p3_collar: "#D9A797", clay_p3_coat: "#D9A797",
};

const { json, acc, bytes } = loadGLB(GLB);
const meta = JSON.parse(fs.readFileSync(META, "utf8"));
const mats = json.materials;
const prims = json.meshes[0].primitives.map((p, gi) => ({
  gi, material: mats[p.material].name, pos: acc(p.attributes.POSITION),
  tris: json.accessors[p.indices].count / 3, verts: json.accessors[p.attributes.POSITION].count,
  nt: mats[p.material].normalTexture ? mats[p.material].normalTexture.index : null,
}));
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
  if (mp.index !== i || mp.name !== gp.name || mp.material !== gp.material || mp.triangles !== gp.tris) throw new Error("meta prims[] vs GLB mismatch @" + i);
}

const gates = [];
const gate = (name, achieved, target, tol, unit) => {
  let ok;
  if (typeof achieved === "number" && Number.isFinite(achieved)) {
    ok = Array.isArray(tol) ? (achieved >= tol[0] && achieved <= tol[1]) : Math.abs(achieved - target) <= tol;
  } else ok = achieved === target;
  gates.push({ name, achieved, target, tol, ok });
  console.log(" S0_GATE " + name.padEnd(30) + " achieved=" + (typeof achieved === "number" ? f4(achieved) : achieved) + (unit || "") + " target=" + (Array.isArray(target) ? target.join("..") : (typeof target === "number" ? f4(target) : target)) + (unit || "") + " tol=" + (Array.isArray(tol) ? "band" : "±" + tol) + " " + (ok ? "PASS" : "FAIL"));
  return ok;
};

console.log("== measure_clay_p3_rena_master_v1 (S1 master build vs S0 gates; glTF Y-up, front +Z, x = left-right) ==");
console.log(" file=" + GLB.replace(ROOT + "/", "") + " bytes=" + bytes + " glb_md5=" + meta.glb_md5 + " p3_round=" + meta.p3_round + " build_date=" + meta.build_date);
console.log(" s0_approval=" + JSON.stringify(meta.s0_approval && meta.s0_approval.status) + " master_md5=" + (meta.s0_source && meta.s0_source.master_md5) + " metrics_md5=" + (meta.s0_source && meta.s0_source.metrics_md5));
const texIdx = new Set(prims.map((p) => p.nt).filter((v) => v !== null));
console.log(" structure(metaContract=OK " + prims.length + " pairs): prims=" + prims.length + " materials=" + mats.length + " images=" + json.images.length + " textures=" + json.textures.length +
  " pbr_prims=" + prims.filter((p) => p.nt !== null).length + " normalTex=" + [...texIdx].sort().join(",") + " totalTris=" + prims.reduce((s, p) => s + p.tris, 0));

let colorMaxDiff = 0, colorMismatch = 0;
const colorHex = {};
for (const m of mats) {
  const c = (m.pbrMetallicRoughness || {}).baseColorFactor || [1, 1, 1, 1];
  const rgb = [0, 1, 2].map((k) => Math.max(0, Math.min(255, Math.round(lin2srgb(c[k]) * 255))));
  const hex = "#" + rgb.map((v) => v.toString(16).padStart(2, "0")).join("").toUpperCase();
  colorHex[m.name] = hex;
  const exp = EXPECT_HEX[m.name];
  if (!exp) { colorMismatch++; continue; }
  const er = [parseInt(exp.slice(1, 3), 16), parseInt(exp.slice(3, 5), 16), parseInt(exp.slice(5, 7), 16)];
  for (let k = 0; k < 3; k++) colorMaxDiff = Math.max(colorMaxDiff, Math.abs(rgb[k] - er[k]));
  if (hex !== exp) colorMismatch++;
}
const colorOk = colorMismatch === 0 && Object.keys(colorHex).length === 15 && Object.keys(EXPECT_HEX).every((k) => colorHex[k] === EXPECT_HEX[k]);
console.log(" colorContract(S0): materials=" + mats.length + " maxChannelDiff=" + colorMaxDiff + " mismatches=" + colorMismatch + " all15Exact=" + colorOk +
  " [iris=#72501E(S0 inner " + S0.hex.iris_inner + ") hair=" + colorHex.clay_p3_hair_cap + " skin=" + colorHex.clay_p3_head + " lips=" + colorHex.clay_p3_lips + " top=" + colorHex.clay_p3_coat + "]");
gate("color_all15_exact", colorOk, true, 0);

// ---- head / face silhouette ----
const head = byName.head.pos;
const hb = bbox(head);
const faceW = hb.size[0], chinY = hb.mn[1], headTop = hb.mx[1];
const hairPts = byName.hair_cap.pos;
const hairB = bbox(hairPts);

// eye block first (needed for eye line and brow split)
const iris = byName.eye_iris.pos;
const irisL = iris.filter((p) => p[0] < 0), irisR = iris.filter((p) => p[0] > 0);
const iBL = bbox(irisL), iBR = bbox(irisR);
const IPD = Math.abs(mean(irisR.map((p) => p[0])) - mean(irisL.map((p) => p[0])));
const eyeY = mean([mean(irisL.map((p) => p[1])), mean(irisR.map((p) => p[1]))]);
const irisDiaV = (iBL.size[1] + iBR.size[1]) / 2;       // vertical in-plane diameter (un-foreshortened; S0 iris is round)
const irisDiaH = (iBL.size[0] + iBR.size[0]) / 2;       // front-projected horizontal diameter (scaffold eye yaw foreshortens it)

// front hairline apex: lowest front-centre hair cap vertex (cap only; back curtain has z<0)
const frontRim = hairPts.filter((p) => Math.abs(p[0]) <= 0.004 && p[2] > 0.05 && p[1] > 0.95);
const hairlineY = frontRim.length ? Math.min(...frontRim.map((p) => p[1])) : NaN;
const faceH = hairlineY - chinY;
console.log(" head: faceW=" + f4(faceW) + " hairline_apexY=" + f4(hairlineY) + " chinY=" + f4(chinY) + " faceH=" + f4(faceH) + " headTopY=" + f4(headTop) + " (front-rim verts=" + frontRim.length + ")");
// silhouette width by head vertex height levels (linear interpolation between rings)
const lvl = new Map();
for (const p of head) {
  const k = Math.round(p[1] * 1000) / 1000;
  if (!lvl.has(k)) lvl.set(k, [1e9, -1e9]);
  const o = lvl.get(k); o[0] = Math.min(o[0], p[0]); o[1] = Math.max(o[1], p[0]);
}
const levels = [...lvl.entries()].map(([y, o]) => ({ y, w: o[1] - o[0] })).sort((a, b) => a.y - b.y);
const widthAt = (y) => {
  if (y <= levels[0].y || y >= levels[levels.length - 1].y) return 0;
  for (let i = 0; i < levels.length - 1; i++) if (y >= levels[i].y && y <= levels[i + 1].y) {
    const t = (y - levels[i].y) / (levels[i + 1].y - levels[i].y);
    return levels[i].w + (levels[i + 1].w - levels[i].w) * t;
  }
  return 0;
};
gate("faceW_over_faceH", faceW / faceH, S0.faceW_over_faceH, 0.03);
const yForehead = hairlineY - 0.120 * faceH;
const yChinLower = chinY + 0.0312 * faceH;   // S0 y764 = chin(784)-20px -> 20/641
const yJaw30 = chinY + 0.0468 * faceH;       // S0 chin-30px -> 30/641
console.log(" silhouette widths: forehead(y=" + f4(yForehead) + ")=" + f4(widthAt(yForehead)) + " chin_lower(y=" + f4(yChinLower) + ")=" + f4(widthAt(yChinLower)) + " jaw30(y=" + f4(yJaw30) + ")=" + f4(widthAt(yJaw30)) + " m");
gate("forehead_width_over_faceW", widthAt(yForehead) / faceW, S0.forehead_over_faceW, 0.06);
gate("chin_lower_over_faceW", widthAt(yChinLower) / faceW, S0.chin_lower_over_faceW, 0.03);
gate("jaw30_over_faceW", widthAt(yJaw30) / faceW, S0.jaw30_over_faceW, 0.03);

// ---- eyes ----
gate("eye_line_frac_from_chin", (eyeY - chinY) / faceH, S0.eye_frac_from_chin, 0.03);
gate("ipd_over_faceW", IPD / faceW, S0.ipd_over_faceW, 0.03);
gate("iris_dia_over_ipd", irisDiaV / IPD, S0.iris_dia_over_ipd, 0.025);
// pupil cluster: points within 0.0095 m of the iris centre in 3D (pupil ellipsoid max radius 0.0091; rim inner ring >= 0.0107)
const pupilPrim = byName.eye_pupil.pos;
const pupilDia = [];
const pupilCounts = [];
for (const [side, ipts, ib] of [[-1, irisL, iBL], [1, irisR, iBR]]) {
  const c = [mean(ipts.map((p) => p[0])), mean(ipts.map((p) => p[1])), mean(ipts.map((p) => p[2]))];
  const g = pupilPrim.filter((p) => Math.sign(p[0]) === side);
  const inner = g.filter((p) => Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2]) < 0.0095);
  const ibb = bbox(inner);
  pupilDia.push(ibb.size[1]);
  pupilCounts.push(inner.length);
}
const pupilDiaAvg = mean(pupilDia);
console.log(" eyes: iris centers L(" + f4(iBL.center[0]) + "," + f4(eyeY) + ") R(" + f4(iBR.center[0]) + "," + f4(eyeY) + ") IPD=" + f4(IPD) +
  " irisDia(vertical/geometric)=" + f4(irisDiaV) + " irisDia(front-proj x)=" + f4(irisDiaH) + " pupilDia(vertical)=" + f4(pupilDiaAvg) + " pupilVerts(side)=" + pupilCounts.join("/"));
gate("pupil_iris_area_ratio", (pupilDiaAvg / irisDiaV) ** 2, S0.pupil_iris_area, 0.05);

// ---- brows (p3_feature prim also holds mouth_line below eye line) ----
const feat = byName.brow.pos;
const browPts = feat.filter((p) => p[1] > eyeY + 0.008);
const bwL = browPts.filter((p) => p[0] < 0), bwR = browPts.filter((p) => p[0] > 0);
const bL = bbox(bwL), bR = bbox(bwR);
const browCount = (bwL.length > 20 ? 1 : 0) + (bwR.length > 20 ? 1 : 0);
gate("brow_components(left=1,right=1)", browCount, S0.stud_count, 0);
const browY = (bL.center[1] + bR.center[1]) / 2;
gate("brow_above_eye_over_faceH", (browY - eyeY) / faceH, S0.brow_above_eye_over_faceH, 0.045);
gate("brow_span_over_faceW", mean([bL.size[0], bR.size[0]]) / faceW, S0.brow_span_over_faceW, 0.06);
console.log(" brows: count=" + browCount + " L x[" + f4(bL.mn[0]) + "," + f4(bL.mx[0]) + "] y[" + f4(bL.mn[1]) + "," + f4(bL.mx[1]) + "] R x[" + f4(bR.mn[0]) + "," + f4(bR.mx[0]) + "]");

// ---- neck ----
const neckPts = byName.neck.pos;
const collarPts = byName.collar.pos, cb = bbox(collarPts);
const neckLen = chinY - cb.mx[1];
const neckMidY = chinY - 0.5 * neckLen;
const neckBand = neckPts.filter((p) => Math.abs(p[1] - neckMidY) <= 0.012);
const neckW = neckBand.length ? Math.max(...neckBand.map((p) => p[0])) - Math.min(...neckBand.map((p) => p[0])) : 0;
gate("neck_len_over_faceH", neckLen / faceH, S0.neck_len_over_faceH, 0.035);
gate("neck_width_over_faceW", neckW / faceW, S0.neck_width_over_faceW, 0.03);
console.log(" neck: chinY=" + f4(chinY) + " collarTopY=" + f4(cb.mx[1]) + " visibleLen=" + f4(neckLen) + " midWidth(" + neckBand.length + " verts y=" + f4(neckMidY) + ")=" + f4(neckW));

// ---- integrated nose midline (color1 convention) ----
const lipsPts = byName.lips.pos, lb = bbox(lipsPts);
const lipY = lb.center[1];
const midline = head.filter((p) => Math.abs(p[0]) < 0.0015 && p[2] > 0.0 && p[1] > chinY + 0.03 && p[1] < hairlineY + 0.02).sort((a, b) => b[1] - a[1]);
let tip = midline[0], maxStep = 0;
for (let i = 0; i < midline.length; i++) {
  if (midline[i][2] > tip[2]) tip = midline[i];
  if (i > 0) maxStep = Math.max(maxStep, Math.abs(midline[i][2] - midline[i - 1][2]));
}
const sidePts = head.filter((p) => Math.abs(p[0]) >= 0.075 && Math.abs(p[0]) <= 0.100 && p[1] >= eyeY - 0.07 && p[1] <= eyeY - 0.01);
const faceRefZ = sidePts.length ? Math.max(...sidePts.map((p) => p[2])) : NaN;
const noseLen = eyeY - tip[1];
console.log(" nose(mesh midline |x|<0.0015, front): verts=" + midline.length + " tipY=" + f4(tip[1]) + " tipZ=" + f4(tip[2]) + " sideRefZ=" + f4(faceRefZ) +
  " protrusion=" + f4(tip[2] - faceRefZ) + " maxVertStep=" + f4(maxStep) + " length(eyeY-tipY)=" + f4(noseLen));
gate("nose_len_over_faceH", Math.abs(noseLen) / faceH, S0.nose_len_over_faceH, 0.05);

// ---- lips ----
gate("lips_width_over_faceW", lb.size[0] / faceW, S0.lips_w_over_faceW, 0.06);
gate("lips_y_frac_from_chin", (lipY - chinY) / faceH, S0.lips_frac_from_chin, 0.03);
console.log(" lips: w=" + f4(lb.size[0]) + " h=" + f4(lb.size[1]) + " center=(" + f4(lb.center[0]) + "," + f4(lipY) + ") hex=" + colorHex.clay_p3_lips);

// ---- studs ----
const studPts = byName.earring.pos;
const sL = bbox(studPts.filter((p) => p[0] < 0)), sR = bbox(studPts.filter((p) => p[0] > 0));
const studCount = (studPts.filter((p) => p[0] < 0).length > 10 ? 1 : 0) + (studPts.filter((p) => p[0] > 0).length > 10 ? 1 : 0);
const studD = (sL.size[0] + sR.size[0]) / 2;
gate("stud_count(left+right=2)", studCount, S0.stud_count, 0);
gate("stud_diam_over_faceW", studD / faceW, S0.stud_d_over_faceW, 0.012);
console.log(" studs: count=" + studCount + " L center(" + f4(sL.center[0]) + "," + f4(sL.center[1]) + ") R center(" + f4(sR.center[0]) + "," + f4(sR.center[1]) + ") diam=" + f4(studD) + " hex=" + colorHex.clay_p3_earring);

// ---- hair (hair_cap prim = cap + curtain merged; xspan band method) ----
const hairTop = hairB.mx[1], hairBot = hairB.mn[1], hairLen = hairTop - hairBot;
gate("hair_len_over_faceH", hairLen / faceH, S0.hair_len_over_faceH, 0.15);
const xspanBand = (f, halfFrac) => {
  const yc = hairTop - f * hairLen, half = halfFrac * hairLen;
  const xs = hairPts.filter((p) => Math.abs(p[1] - yc) <= half).map((p) => p[0]);
  return xs.length ? Math.max(...xs) - Math.min(...xs) : 0;
};
const hairMidW = xspanBand(0.50, 0.02);
const endSamples = [0.90, 0.92, 0.94, 0.96].map((f) => xspanBand(f, 0.01));
const hairEndW = mean(endSamples);
const taper = hairMidW > 0 ? hairEndW / hairMidW : 0;
gate("hair_taper(endBand0.90-0.96/mid0.50)", taper, S0.hair_taper, S0.hair_taper_band);
console.log(" hair: topY=" + f4(hairTop) + " bottomY=" + f4(hairBot) + " len=" + f4(hairLen) + " midW(0.50)=" + f4(hairMidW) + " endW(0.90..0.96 mean)=" + f4(hairEndW) + " taper=" + f3(taper) + " hex=" + colorHex.clay_p3_hair_cap);
console.log(" hair center part: builder constants HAIR_PART_X=+0.0044 m (right), PART_AZ=-90 (front centre); not decidable from merged vertex cloud");

// ---- prim inventory ----
const coatB = bbox(byName.coat.pos);
console.log(" top: coat y[" + f4(coatB.mn[1]) + "," + f4(coatB.mx[1]) + "] x[" + f4(coatB.mn[0]) + "," + f4(coatB.mx[0]) + "] collarTopY=" + f4(cb.mx[1]) + " hex=" + colorHex.clay_p3_coat + "/" + colorHex.clay_p3_collar);
console.log(" prims:");
for (const p of prims) {
  const bb = bbox(p.pos);
  console.log("  [" + String(p.gi).padStart(2) + "] " + p.name.padEnd(11) + " mat=" + p.material.padEnd(22) + " tris=" + String(p.tris).padStart(5) + " verts=" + String(p.verts).padStart(5) +
    " y[" + f4(bb.mn[1]) + "," + f4(bb.mx[1]) + "] x[" + f4(bb.mn[0]) + "," + f4(bb.mx[0]) + "] z[" + f4(bb.mn[2]) + "," + f4(bb.mx[2]) + "]");
}
const pass = gates.filter((g) => g.ok).length;
console.log(" S0_GATE_SUMMARY pass=" + pass + " fail=" + (gates.length - pass) + " total=" + gates.length);
for (const g of gates) if (!g.ok) console.log("  S0_GATE_FAIL " + g.name + " achieved=" + (typeof g.achieved === "number" ? f4(g.achieved) : g.achieved) + " target=" + (Array.isArray(g.target) ? g.target.join("..") : g.target) + " tol=" + (Array.isArray(g.tol) ? "band" : "±" + g.tol));
