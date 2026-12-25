#!/usr/bin/env node
// measure_clay_p3_rena_master_v3.mjs — S0-gate + v3-contract numeric report for rena_master_v3.glb (level-3 rebuild R1).
// Fork of measure_clay_p3_rena_master_v1.mjs: the S0 gates are kept (hair gates aggregate hair_cap + hair_lock); v3
// contract gates are added (17 slots, separate iris-inner slot, freckle + iris baseColorTexture, lock parts, texture
// refs, per-part UV). Frame: glTF Y-up, front +Z, x = left-right. S0 refs:
// docs/design/pilot-12s-v1-remodel-v1.md (master_metrics.json md5 34b7c1ee20f0d055e62ef95d4d632855). Tolerances are
// S0 proposal bands (assumptions). v3 contract: docs/design/pilot-12s-v1-remodel-v3-r1.md.
// Read-only GLB + adjacent build_meta.json, stdout report only.
// Usage (from stage3): node tools/measure_clay_p3_rena_master_v3.mjs [master_v3 | <path/to.glb>]
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);
const ARG = process.argv[2] || "master_v3";
let GLB, META;
if (ARG === "master_v3") {
  GLB = P("assets", "teaser", "clay_p3", "rena_master_v3", "rena_master_v3.glb");
  META = P("assets", "teaser", "clay_p3", "rena_master_v3", "build_meta.json");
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
  return { json, acc, bin, bytes: b.length };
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
// R3 RENDER-MATCH ALBEDO CORRECTIONS (docs/design/pilot-12s-v1-remodel-v3-r1.md R3 record; docs/review/pilot-12s-v1-remodel-v3-r3.md):
//   skin  S0 #E7A882 -> R3 #FFB59A  (R2 render forehead (210,154,97) yellow-shifted vs master target (231,168,130))
//   top   S0 #D9A797 -> R3 #FCC2B6  (R2 render top (190,138,109) grayish vs target (217,167,151))
//   hair  S0 #8B3C1A -> R3 #DDA988  (R2 #E6B594 rendered too blond; R3 copper between R1/R2, sampled vs master (173,111,76))
//   lips  S0 #BB5945 -> R3 #F8A698  (R2 render (180,96,83) vs master (189,91,72))
//   iris inner S0 #5E451D -> R3 #B87F36 (inner amber raised for inner/outer layer readability; outer #72501E stays S0)
//   Scene GRADE/LIGHT/clay unchanged. S0 measured hexes remain recorded in S0.hex; EXPECT_HEX + color_all17_exact use R3 targets.
//   R4 targets (docs/review/pilot-12s-v1-remodel-v3-r4.md): hair #CC8B78 (auburn-copper, iter2 after same-mask master sampling), lips #FFA39A (iter2),
//   iris OUTER #85803F (olive green-brown; S0 #72501E kept in S0.hex/iris outer_hex_s0), skin/top/iris-inner unchanged from R3.
//   R2 targets (hair #E6B594, lips #F7A8A0) and R1..R4 history are in the design doc records.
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
  render_match: { hair_s0: "#8B3C1A", hair_r2: "#E6B594", hair_r3: "#DDA988", hair_r4: "#CC8B78", lips_s0: "#BB5945", lips_r2: "#F7A8A0", lips_r3: "#F8A698", lips_r4: "#FFA39A",
                  skin_s0: "#E7A882", skin_r3: "#FFB59A", top_s0: "#D9A797", top_r3: "#FCC2B6", iris_outer_s0: "#72501E", iris_outer_r4: "#85803F",
                  iris_inner_s0: "#5E451D", iris_inner_r3: "#B87F36" },
};
const EXPECT_HEX = {
  clay_p3_head: "#FFB59A", clay_p3_ear_left: "#FFB59A", clay_p3_ear_right: "#FFB59A", clay_p3_neck: "#FFB59A", clay_p3_lid: "#FFB59A",
  clay_p3_eye_sclera: "#F5EADF", clay_p3_eye_iris: "#85803F", clay_p3_eye_iris_inner: "#B87F36", clay_p3_eye_pupil: "#2B211C",
  clay_p3_brow: "#883C19", clay_p3_lips: "#FFA39A", clay_p3_hair_cap: "#CC8B78", clay_p3_hair_lock: "#CC8B78",
  clay_p3_hair_fine: "#CC8B78", clay_p3_earring: "#C7AD94", clay_p3_collar: "#FCC2B6", clay_p3_coat: "#FCC2B6",
};
const EXPECT_N_SLOTS = 17;
const FRECKLE_REGIONS = [
  ["forehead", 430, 700, 180, 288], ["nose", 505, 630, 415, 560],
  ["cheek_left", 350, 480, 500, 615], ["cheek_right", 650, 788, 500, 615],
];

const { json, acc, bin, bytes } = loadGLB(GLB);
const meta = JSON.parse(fs.readFileSync(META, "utf8"));
const mats = json.materials;
const prims = json.meshes[0].primitives.map((p, gi) => ({
  gi, material: mats[p.material].name, pos: acc(p.attributes.POSITION),
  tris: json.accessors[p.indices].count / 3, verts: json.accessors[p.attributes.POSITION].count,
  nt: mats[p.material].normalTexture ? mats[p.material].normalTexture.index : null,
  bt: (mats[p.material].pbrMetallicRoughness || {}).baseColorTexture ? mats[p.material].pbrMetallicRoughness.baseColorTexture.index : null,
  attrs: p.attributes,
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
const gateV3 = (name, ok, detail) => {
  ok = !!ok;
  gates.push({ name, achieved: ok, target: true, tol: 0, ok });
  console.log(" V3_GATE " + name.padEnd(30) + " " + (ok ? "PASS" : "FAIL") + " " + (detail || ""));
  return ok;
};

console.log("== measure_clay_p3_rena_master_v3 (v3 level-3 rebuild R1 vs S0 gates + v3 contract; glTF Y-up, front +Z, x = left-right) ==");
console.log(" file=" + GLB.replace(ROOT + "/", "") + " bytes=" + bytes + " glb_md5=" + meta.glb_md5 + " p3_round=" + meta.p3_round + " contract=" + meta.contract_version + " build_date=" + meta.build_date);
console.log(" s0_approval=" + JSON.stringify(meta.s0_approval && meta.s0_approval.status) + " master_md5=" + (meta.s0_source && meta.s0_source.master_md5) + " metrics_md5=" + (meta.s0_source && meta.s0_source.metrics_md5));
console.log(" stage_status=" + meta.stage_status);
const texIdx = new Set(prims.map((p) => p.nt).filter((v) => v !== null));
console.log(" structure(metaContract=OK " + prims.length + " pairs): prims=" + prims.length + " materials=" + mats.length + " images=" + json.images.length + " textures=" + json.textures.length +
  " pbr_prims=" + prims.filter((p) => p.nt !== null).length + " basecolor_prims=" + prims.filter((p) => p.bt !== null).length +
  " normalTex=" + [...texIdx].sort().join(",") + " totalTris=" + prims.reduce((s, p) => s + p.tris, 0));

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
const colorOk = colorMismatch === 0 && Object.keys(colorHex).length === EXPECT_N_SLOTS && Object.keys(EXPECT_HEX).every((k) => colorHex[k] === EXPECT_HEX[k]);
console.log(" colorContract(S0): materials=" + mats.length + " maxChannelDiff=" + colorMaxDiff + " mismatches=" + colorMismatch + " all17Exact=" + colorOk +
  " [irisOuter=" + colorHex.clay_p3_eye_iris + " irisInner=" + colorHex.clay_p3_eye_iris_inner + " hairLock=" + colorHex.clay_p3_hair_lock + " skin=" + colorHex.clay_p3_head + " lips=" + colorHex.clay_p3_lips + " top=" + colorHex.clay_p3_coat + "]");
console.log(" albedoRenderMatch(R4): hair " + S0.render_match.hair_s0 + " -> " + S0.render_match.hair_r4 + " | lips " + S0.render_match.lips_s0 + " -> " + S0.render_match.lips_r4 + " | skin " + S0.render_match.skin_s0 + " -> " + S0.render_match.skin_r3 + " | top " + S0.render_match.top_s0 + " -> " + S0.render_match.top_r3 + " | irisOuter " + S0.render_match.iris_outer_s0 + " -> " + S0.render_match.iris_outer_r4 + " | irisInner " + S0.render_match.iris_inner_s0 + " -> " + S0.render_match.iris_inner_r3 + " (scene GRADE/LIGHT unchanged; reason in header + v3 doc R4 record)");
gate("color_all17_exact", colorOk, true, 0);

// ---- head / face silhouette ----
const head = byName.head.pos;
const hb = bbox(head);
const faceW = hb.size[0], chinY = hb.mn[1], headTop = hb.mx[1];
const hairPts = [...byName.hair_cap.pos, ...byName.hair_lock.pos];
const hairB = bbox(hairPts);

const iris = byName.eye_iris.pos;
const irisL = iris.filter((p) => p[0] < 0), irisR = iris.filter((p) => p[0] > 0);
const iBL = bbox(irisL), iBR = bbox(irisR);
const IPD = Math.abs(mean(irisR.map((p) => p[0])) - mean(irisL.map((p) => p[0])));
const eyeY = mean([mean(irisL.map((p) => p[1])), mean(irisR.map((p) => p[1]))]);
const irisDiaV = (iBL.size[1] + iBR.size[1]) / 2;
const irisDiaH = (iBL.size[0] + iBR.size[0]) / 2;

const frontRim = byName.hair_cap.pos.filter((p) => Math.abs(p[0]) <= 0.004 && p[2] > 0.05 && p[1] > 0.95);
const hairlineY = frontRim.length ? Math.min(...frontRim.map((p) => p[1])) : NaN;
const faceH = hairlineY - chinY;
console.log(" head: faceW=" + f4(faceW) + " hairline_apexY=" + f4(hairlineY) + " chinY=" + f4(chinY) + " faceH=" + f4(faceH) + " headTopY=" + f4(headTop) + " (front-rim verts=" + frontRim.length + ")");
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
const yChinLower = chinY + 0.0312 * faceH;
const yJaw30 = chinY + 0.0468 * faceH;
console.log(" silhouette widths: forehead(y=" + f4(yForehead) + ")=" + f4(widthAt(yForehead)) + " chin_lower(y=" + f4(yChinLower) + ")=" + f4(widthAt(yChinLower)) + " jaw30(y=" + f4(yJaw30) + ")=" + f4(widthAt(yJaw30)) + " m");
gate("forehead_width_over_faceW", widthAt(yForehead) / faceW, S0.forehead_over_faceW, 0.06);
gate("chin_lower_over_faceW", widthAt(yChinLower) / faceW, S0.chin_lower_over_faceW, 0.03);
gate("jaw30_over_faceW", widthAt(yJaw30) / faceW, S0.jaw30_over_faceW, 0.03);

// ---- eyes ----
gate("eye_line_frac_from_chin", (eyeY - chinY) / faceH, S0.eye_frac_from_chin, 0.03);
gate("ipd_over_faceW", IPD / faceW, S0.ipd_over_faceW, 0.03);
gate("iris_dia_over_ipd", irisDiaV / IPD, S0.iris_dia_over_ipd, 0.025);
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

// ---- brows ----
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

// ---- hair (v3: hair_cap + hair_lock prims merged; hair_fine excluded as in v1) ----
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
console.log(" hair(cap+lock): topY=" + f4(hairTop) + " bottomY=" + f4(hairBot) + " len=" + f4(hairLen) + " midW(0.50)=" + f4(hairMidW) + " endW(0.90..0.96 mean)=" + f4(hairEndW) + " taper=" + f3(taper) + " lockPrimTris=" + (byName.hair_lock ? byName.hair_lock.tris : 0));
console.log(" hair center part: builder PART_AZ=-90 (front centre), HAIR_PART_X=+0.0044 m (right); cap groove + lock roots recorded in meta.hair");

// ================= v3 contract gates =================
const images = json.images || [], textures = json.textures || [], samplers = json.samplers || [];
const imgName = (im) => String((im && im.name) || "").replace(".png", "").split("/").pop().toLowerCase();

function parsePng(buf) {
  if (buf.length < 8 || buf.slice(0, 8).toString("hex") !== "89504e470d0a1a0a") throw new Error("not png");
  let pos = 8, w = 0, h = 0, bd = 0, ct = 0, inter = 0;
  const idat = [];
  while (pos + 8 <= buf.length) {
    const ln = buf.readUInt32BE(pos), typ = buf.slice(pos + 4, pos + 8).toString("latin1");
    const chunk = buf.slice(pos + 8, pos + 8 + ln);
    pos += 12 + ln;
    if (typ === "IHDR") { w = chunk.readUInt32BE(0); h = chunk.readUInt32BE(4); bd = chunk[8]; ct = chunk[9]; inter = chunk[12]; }
    else if (typ === "IDAT") idat.push(chunk);
    else if (typ === "IEND") break;
  }
  if (bd !== 8 || inter !== 0 || (ct !== 2 && ct !== 6)) throw new Error("unsupported png ct=" + ct + " bd=" + bd + " inter=" + inter);
  const ch = ct === 2 ? 3 : 4;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * ch;
  const out = Buffer.alloc(h * stride);
  let prev = Buffer.alloc(stride);
  let p = 0;
  for (let y = 0; y < h; y++) {
    const ft = raw[p++];
    const line = raw.slice(p, p + stride); p += stride;
    const cur = Buffer.alloc(stride);
    for (let x = 0; x < stride; x++) {
      const a = x >= ch ? cur[x - ch] : 0;
      const b = prev[x];
      const c = x >= ch ? prev[x - ch] : 0;
      let v = line[x];
      if (ft === 1) v = (v + a) & 255;
      else if (ft === 2) v = (v + b) & 255;
      else if (ft === 3) v = (v + ((a + b) >> 1)) & 255;
      else if (ft === 4) { const pp = a + b - c; const pa = Math.abs(pp - a), pb = Math.abs(pp - b), pc = Math.abs(pp - c); v = (v + (pa <= pb && pa <= pc ? a : (pb <= pc ? b : c))) & 255; }
      cur[x] = v;
    }
    cur.copy(out, y * stride);
    prev = cur;
  }
  return { w, h, ch, rgb: out, stride };
}
function imageBytes(im) {
  if (!im || im.uri !== undefined || im.mimeType !== "image/png" || im.bufferView === undefined) throw new Error("embedded png required");
  const bv = json.bufferViews[im.bufferView];
  const o = bv.byteOffset || 0;
  return bin.slice(o, o + bv.byteLength);
}
function matByName(nm) { return mats.find((m) => m.name === nm); }
function pbrOf(m) { return (m && m.pbrMetallicRoughness) || {}; }
function baseTexInfo(m) {
  const bt = pbrOf(m).baseColorTexture;
  if (!bt || !(bt.index >= 0) || bt.index >= textures.length) return null;
  const tex = textures[bt.index];
  const src = tex.source;
  const im = images[src];
  return { textureIndex: bt.index, imageIndex: src, name: imgName(im), image: im };
}
const allAttrOk = prims.every((p) => p.attrs && p.attrs.TEXCOORD_0 !== undefined);

// 1. contract version + slot counts
gateV3("v3_contract_version", meta.contract_version === "v3" && meta.p3_round === "master_v3" && prims.length === EXPECT_N_SLOTS && mats.length === EXPECT_N_SLOTS && meta.prims.length === EXPECT_N_SLOTS,
  "contract=" + meta.contract_version + " round=" + meta.p3_round + " prims=" + prims.length + " mats=" + mats.length);

// 2. iris inner slot separated
const innerPrim = byName.eye_iris_inner, outerPrim = byName.eye_iris;
let irisInnerOk = false, irisInnerDetail = "missing";
if (innerPrim && outerPrim) {
  const ip = innerPrim.pos;
  const inL = ip.filter((p) => p[0] < -0.02), inR = ip.filter((p) => p[0] > 0.02);
  const innerDia = (bbox(inL).size[1] + bbox(inR).size[1]) / 2;
  const cmean = (pts) => [mean(pts.map((p) => p[0])), mean(pts.map((p) => p[1])), mean(pts.map((p) => p[2]))];
  const oi = cmean(outerPrim.pos), ii = cmean(ip);
  const rad = [oi[0], oi[1] - 0.845, oi[2]];
  const rl = Math.hypot(rad[0], rad[1], rad[2]);
  const proj = ((ii[0] - oi[0]) * rad[0] + (ii[1] - oi[1]) * rad[1] + (ii[2] - oi[2]) * rad[2]) / rl;
  irisInnerOk = inL.length > 30 && inR.length > 30 && innerDia < irisDiaV && proj > 0.0003;
  irisInnerDetail = "slotMat=" + innerPrim.material + " vertsL/R=" + inL.length + "/" + inR.length + " innerDiaV=" + f4(innerDia) + " outerDiaV=" + f4(irisDiaV) + " innerOutwardProj=+" + f4(proj) + " m";
}
gateV3("iris_inner_slot_separated", irisInnerOk, irisInnerDetail);

// 3. iris inner hex exact (S0 #5E451D)
gateV3("iris_inner_hex_exact", colorHex.clay_p3_eye_iris_inner === S0.render_match.iris_inner_r3 && colorHex.clay_p3_eye_iris === S0.render_match.iris_outer_r4,
  "inner=" + colorHex.clay_p3_eye_iris_inner + " (R3 target " + S0.render_match.iris_inner_r3 + "; S0 " + S0.render_match.iris_inner_s0 + ") outer=" + colorHex.clay_p3_eye_iris + " (R4 olive target " + S0.render_match.iris_outer_r4 + "; S0 " + S0.render_match.iris_outer_s0 + " kept in meta.iris.outer_hex_s0)");

// 4. freckle baseColorTexture on head (embedded PNG decoded: blobs present in all 4 S0 regions)
let freckleOk = false, freckleDetail = "missing";
try {
  const hm = matByName("clay_p3_head");
  const bt = baseTexInfo(hm);
  if (bt && bt.name === "freckle") {
    const png = parsePng(imageBytes(bt.image));
    const ch = png.ch, rgb = png.rgb;
    let nonwhite = 0;
    for (let i = 0; i < png.w * png.h; i++) {
      const r = rgb[i * ch], g = rgb[i * ch + 1], b = rgb[i * ch + 2];
      if (Math.min(r, g, b) < 250) nonwhite++;
    }
    const regs = {};
    let regOk = true;
    for (const [nm, x0, x1, y0, y1] of FRECKLE_REGIONS) {
      const tx0 = Math.floor(x0 * png.w / 1122), tx1 = Math.floor(x1 * png.w / 1122);
      const ty0 = Math.floor(y0 * png.h / 1402), ty1 = Math.floor(y1 * png.h / 1402);
      let cnt = 0;
      for (let y = ty0; y < ty1; y++) for (let x = tx0; x < tx1; x++) {
        const o = (y * png.w + x) * ch;
        if (Math.min(rgb[o], rgb[o + 1], rgb[o + 2]) < 250) cnt++;
      }
      regs[nm] = cnt;
      if (cnt < 20) regOk = false;
    }
    freckleOk = png.w <= 1024 && png.h <= 1024 && png.w === png.h && regOk && nonwhite >= 2000 && nonwhite <= 400000;
    freckleDetail = "image=" + bt.name + " " + png.w + "x" + png.h + " nonwhite=" + nonwhite + " regions=" + JSON.stringify(regs) + " texIndex=" + bt.textureIndex;
  } else freckleDetail = "head baseColorTexture=" + (bt ? bt.name : "none");
} catch (e) { freckleDetail = "decode error: " + e.message; }
gateV3("freckle_texture_head", freckleOk, freckleDetail);

// 5. iris texture referenced by outer + inner iris slots (shared texture entry, decoded variance)
let irisTexOk = false, irisTexDetail = "missing";
try {
  const bi = baseTexInfo(matByName("clay_p3_eye_iris"));
  const bn = baseTexInfo(matByName("clay_p3_eye_iris_inner"));
  if (bi && bn && bi.name === "iris" && bn.name === "iris" && bi.textureIndex === bn.textureIndex) {
    const png = parsePng(imageBytes(bi.image));
    const ch = png.ch, rgb = png.rgb;
    let mn = 255, mx = 0, sum = 0, sum2 = 0;
    const n = png.w * png.h;
    for (let i = 0; i < n; i++) {
      const v = rgb[i * ch];
      if (v < mn) mn = v;
      if (v > mx) mx = v;
      sum += v; sum2 += v * v;
    }
    const meanV = sum / n, std = Math.sqrt(Math.max(0, sum2 / n - meanV * meanV));
    irisTexOk = png.w <= 1024 && png.h <= 1024 && png.w === png.h && std > 4 && mn < 200 && mx >= 250;
    irisTexDetail = "outerTexIdx=" + bi.textureIndex + " innerTexIdx=" + bn.textureIndex + " image=iris " + png.w + "x" + png.h + " min=" + mn + " max=" + mx + " std=" + f3(std);
  } else irisTexDetail = "outer=" + (bi ? bi.name + "#" + bi.textureIndex : "none") + " inner=" + (bn ? bn.name + "#" + bn.textureIndex : "none");
} catch (e) { irisTexDetail = "decode error: " + e.message; }
gateV3("iris_texture_refs", irisTexOk, irisTexDetail);

// 6. texture / image inventory (4 embedded <=1024, all referenced, exact 3 baseColor slots, 11 normal slots, no other texture slots)
{
  const names = images.map(imgName).sort();
  const wantNames = ["clay_normal", "fiber_normal", "freckle", "iris"];
  let invOk = images.length === 4 && textures.length === 4 && JSON.stringify(names) === JSON.stringify(wantNames);
  let dimsOk = true;
  const dims = {};
  for (const im of images) {
    try { const p = parsePng(imageBytes(im)); dims[imgName(im)] = [p.w, p.h]; if (p.w > 1024 || p.h > 1024) dimsOk = false; }
    catch (e) { dimsOk = false; }
  }
  invOk = invOk && dimsOk;
  const usedSrc = new Set(textures.map((t) => t.source));
  const baseMats = mats.filter((m) => pbrOf(m).baseColorTexture).map((m) => m.name).sort();
  const normalMats = mats.filter((m) => m.normalTexture).map((m) => m.name).sort();
  const baseImagesByMat = {};
  for (const m of mats) { const bi = baseTexInfo(m); if (bi) baseImagesByMat[m.name] = bi.name; }
  let forbidden = false;
  for (const m of mats) {
    const pbr = pbrOf(m);
    if (pbr.metallicRoughnessTexture || m.occlusionTexture || m.emissiveTexture) forbidden = true;
  }
  const expBase = { clay_p3_head: "freckle", clay_p3_eye_iris: "iris", clay_p3_eye_iris_inner: "iris" };
  const baseMapOk = JSON.stringify(baseImagesByMat) === JSON.stringify(expBase) || (Object.keys(baseImagesByMat).length === 3 && Object.keys(expBase).every((k) => baseImagesByMat[k] === expBase[k]));
  invOk = invOk && usedSrc.size === 4 && baseMats.length === 3 && baseMapOk && normalMats.length === 11 && !forbidden && samplers.length <= 4 && allAttrOk;
  gateV3("texture_inventory_v3", invOk,
    "images=" + images.length + " " + JSON.stringify(dims) + " textures=" + textures.length + " usedSrc=" + usedSrc.size +
    " baseMats=" + baseMats.join("|") + " normalMats=" + normalMats.length + " forbiddenSlots=" + forbidden + " uvAll=" + allAttrOk);
}

// 7. lock parts present (meta + GLB prim + taper factors)
const lockMeta = meta.hair || {};
const lockMetaParts = (meta.parts || []).filter((p) => p.prim === "hair_lock").map((p) => p.name).sort();
const lockB = byName.hair_lock ? bbox(byName.hair_lock.pos) : null;
const lockOk = !!lockB && lockMeta.lock_parts >= 12 && lockMetaParts.length === lockMeta.lock_parts &&
  lockMetaParts.every((n) => n.startsWith("lock_")) && Array.isArray(lockMeta.lock_end_width_factors) &&
  lockMeta.lock_end_width_factors.length === lockMetaParts.length &&
  Math.max(...lockMeta.lock_end_width_factors) <= 0.50 && Math.min(...lockMeta.lock_end_width_factors) >= 0.30 &&
  lockB.mn[0] < -0.05 && lockB.mx[0] > 0.05 && lockB.mn[1] < 0.36 && lockB.mx[1] > 0.90 && byName.hair_lock.tris >= 5000;
gateV3("hair_lock_parts_present", lockOk,
  "lockParts=" + lockMetaParts.length + " tris=" + (byName.hair_lock ? byName.hair_lock.tris : 0) +
  " endFactors=[" + (lockMeta.lock_end_width_factors ? Math.min(...lockMeta.lock_end_width_factors).toFixed(2) + ".." + Math.max(...lockMeta.lock_end_width_factors).toFixed(2) : "?") + "]" +
  " bboxX=" + (lockB ? f4(lockB.mn[0]) + ".." + f4(lockB.mx[0]) : "?") + " bboxY=" + (lockB ? f4(lockB.mn[1]) + ".." + f4(lockB.mx[1]) : "?"));

// 8. lock-centred hair rule (cap + under backing only, no v1 banded curtain)
{
  const p3hair = (meta.parts || []).filter((p) => p.material === "p3_hair").map((p) => p.name).sort();
  const fineCnt = (meta.parts || []).filter((p) => p.material === "p3_hair_fine").length;
  const noCurtain = !(meta.parts || []).some((p) => /curtain/i.test(p.name));
  const ruleOk = JSON.stringify(p3hair) === JSON.stringify(["hair_cap", "hair_under"]) && fineCnt >= 6 && fineCnt <= 20 && noCurtain && lockMetaParts.length >= 12;
  gateV3("hair_rule_lock_centred", ruleOk, "p3_hairParts=" + p3hair.join("|") + " fineStrands=" + fineCnt + " curtainParts=0? " + noCurtain);
}

// 9. per-part UV: head UV accessor maps the front face into the master-pixel face box
{
  let uvOk = false, detail = "missing";
  if (byName.head && byName.head.attrs && byName.head.attrs.TEXCOORD_0 !== undefined) {
    const uvs = acc(byName.head.attrs.TEXCOORD_0);
    let faceBox = 0, blank = 0;
    let umin = 9, umax = -9, vmin = 9, vmax = -9;
    for (const [u, v] of uvs) {
      if (u < umin) umin = u; if (u > umax) umax = u; if (v < vmin) vmin = v; if (v > vmax) vmax = v;
      if (u >= 0.20 && u <= 0.85 && v >= 0.08 && v <= 0.60) faceBox++;
      if (Math.abs(u - 0.03) < 1e-3 && Math.abs(v - 0.97) < 1e-3) blank++;
    }
    uvOk = allAttrOk && faceBox >= 500 && blank >= 500;
    detail = "headUV verts=" + uvs.length + " faceBoxVerts=" + faceBox + " backBlankVerts=" + blank + " u[" + f3(umin) + "," + f3(umax) + "] v[" + f3(vmin) + "," + f3(vmax) + "]";
  }
  gateV3("head_uv_face_region", uvOk, detail);
}

// ---- prim inventory ----
const coatB = bbox(byName.coat.pos);
console.log(" top(v3): coat y[" + f4(coatB.mn[1]) + "," + f4(coatB.mx[1]) + "] x[" + f4(coatB.mn[0]) + "," + f4(coatB.mx[0]) + "] collarTopY=" + f4(cb.mx[1]) + " hex=" + colorHex.clay_p3_coat + "/" + colorHex.clay_p3_collar);
console.log(" prims:");
for (const p of prims) {
  const bb = bbox(p.pos);
  console.log("  [" + String(p.gi).padStart(2) + "] " + p.name.padEnd(13) + " mat=" + p.material.padEnd(24) + " tris=" + String(p.tris).padStart(5) + " verts=" + String(p.verts).padStart(5) +
    " y[" + f4(bb.mn[1]) + "," + f4(bb.mx[1]) + "] x[" + f4(bb.mn[0]) + "," + f4(bb.mx[0]) + "] z[" + f4(bb.mn[2]) + "," + f4(bb.mx[2]) + "]");
}
const pass = gates.filter((g) => g.ok).length;
console.log(" S0_GATE_SUMMARY pass=" + pass + " fail=" + (gates.length - pass) + " total=" + gates.length);
for (const g of gates) if (!g.ok) console.log("  S0_GATE_FAIL " + g.name + " achieved=" + (typeof g.achieved === "number" ? f4(g.achieved) : g.achieved) + " target=" + (Array.isArray(g.target) ? g.target.join("..") : g.target) + " tol=" + (Array.isArray(g.tol) ? "band" : "±" + g.tol));
