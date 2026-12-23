#!/usr/bin/env node
// measure_clay_baseline.mjs — current POC baseline (clay jeongho v5f + rena v5 + body B1) for P2-1.
// Sources: GLB vertex accessors (clay_skin/clay_sclera/clay_iris*/clay_lips/clay_hair*), builder
// constants (tools/blender/build_clay_jeongho.py, build_clay_rena.py), body build_meta.json, and
// existing measure_clay_couple.mjs values (neck ring / collar top / shoulder proxy). Read-only.
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const P = (...a) => path.join(ROOT, ...a);

function load(f) {
  const b = fs.readFileSync(f);
  const jl = b.readUInt32LE(12);
  const j = JSON.parse(b.slice(20, 20 + jl).toString("utf8"));
  const off = 20 + jl;
  const bl = b.readUInt32LE(off);
  const bin = b.slice(off + 8, off + 8 + bl);
  function acc(i) {
    const a = j.accessors[i], bv = j.bufferViews[a.bufferView];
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
  const mats = {};
  j.meshes[0].primitives.forEach((p, pi) => { mats[j.materials[p.material].name] = { pi, pos: acc(p.attributes.POSITION) }; });
  return { j, mats };
}
const bbox = (pts) => {
  const mn = [9, 9, 9], mx = [-9, -9, -9];
  for (const p of pts) for (let k = 0; k < 3; k++) { if (p[k] < mn[k]) mn[k] = p[k]; if (p[k] > mx[k]) mx[k] = p[k]; }
  return { mn, mx, size: [mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]] };
};
const f3 = (v) => Number(v.toFixed(3));
function rgbToHsv(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
  let h = 0;
  if (d > 0) { if (mx === r) h = ((g - b) / d) % 6; else if (mx === g) h = (b - r) / d + 2; else h = (r - g) / d + 4; h *= 60; if (h < 0) h += 360; }
  return [h, mx === 0 ? 0 : d / mx, mx];
}
const hexHsv = (hex) => { const r = parseInt(hex.slice(1, 3), 16), g = parseInt(hex.slice(3, 5), 16), b = parseInt(hex.slice(5, 7), 16); return rgbToHsv(r, g, b); };
const linToSrgb8 = (c) => Math.round(255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055));
const linHsv = (c) => rgbToHsv(linToSrgb8(c[0]), linToSrgb8(c[1]), linToSrgb8(c[2]));

const BUST = {
  jeongho: {
    file: P("assets/teaser/clay/jeongho/jeongho_clay.glb"),
    headRx: 0.245, eyeZ: 0.933, noseZ: 0.880, lipZ: 0.806, chinZ: 0.651, // builder lines 727-735, purpose
    hairMats: ["clay_hair_black", "clay_hair_highlight"],
    irisMat: "clay_iris_brown",
    noseBuilder: { alarOuter: 2 * (0.0285 + 0.0140), tip: 2 * 0.0235, src: "build_clay_jeongho.py:828-831 (tip gaussian width 0.0235, alae x±0.0285 width 0.0140)" },
    earH: 0.1171, earTopY: 0.9571, earMaxX: 0.2912, earSrc: "GLB clay_skin |x|>0.26 y-range 0.840..0.9571 (ear-only verts)",
    hairLock: [
      ["bang clump (width 0.030..0.034 from build_meta purpose; width_r half-width)", 0.030, 0.034, 0.66, 0.60],
      ["highlight strand (width 0.015..0.022)", 0.015, 0.022, null, null]
    ],
    hairSrc: "build_meta purpose / build_clay_jeongho.py:21-30, 1533-1652 (end_w 0.66/0.60 bang clumps; 16 volume + 20 surface + 9 fringe coils)",
    hairHex: "#38302D", hairHex2: "#6A5A53"
  },
  rena: {
    file: P("assets/teaser/clay/rena_clay.glb"),
    headRx: 0.195, eyeZ: 0.878, noseZ: 0.816, lipZ: 0.765, chinZ: 0.654,
    hairMats: ["clay_hair_copper", "clay_hair_deep"],
    irisMat: "clay_iris_hazel",
    noseBuilder: { alarOuter: 2 * (0.0350 + 0.0090), tip: 2 * 0.0290, src: "build_clay_rena.py:1264+ nose_wing tube x 0.0135->0.0350 (radius 0.0100->0.0078), tip ellipsoid 0.0290 (build_meta purpose line 6)" },
    earH: 0.0868, earTopY: 0.8884, earMaxX: 0.2116, earSrc: "build_clay_rena.py:1264-1291 (helix top z 0.883+r0.0054=0.8884, lobe bottom 0.811-r0.0105*0.9=0.8016) + GLB skin max|x| 0.2116",
    hairLock: [
      ["outer long wave lock (width_r 0.036..0.044 -> full 0.072..0.088)", 0.072, 0.088, 0.56, 0.64],
      ["crown clump c01 (width_r 0.058..0.076 -> full 0.116..0.152)", 0.116, 0.152, 0.46, 0.46],
      ["chest-front lock (width_r 0.026..0.036 -> full 0.052..0.072)", 0.052, 0.072, 0.27, 0.31],
      ["strand rib (radius 0.0045..0.0052 -> dia 0.009..0.0104)", 0.009, 0.0104, null, null]
    ],
    hairSrc: "build_clay_rena.py:1064-1130, 1668-1670, 1953-2232; build_meta purpose line 6",
    hairHex: "#DE9A6E", hairHex2: "#B06E4B"
  }
};
const PLACE = { jeongho: { y: 0.9311 }, rena: { y: 0.79089 } };
const COLLAR_TOP = { jeongho: 1.473097, rena: 1.333526 };

console.log("== measure_clay_baseline (current v5f/v5 + body B1; P2-1 evidence) ==");
const summary = {};
for (const [who, cfg] of Object.entries(BUST)) {
  const { mats } = load(cfg.file);
  const skin = mats.clay_skin.pos;
  const skinBox = bbox(skin);
  const faceW = 2 * cfg.headRx;
  const headWithEarsW = skinBox.size[0];
  const hairBox = bbox([...mats[cfg.hairMats[0]].pos, ...mats[cfg.hairMats[1]].pos]);
  const sclera = mats.clay_sclera.pos;
  const scleraL = bbox(sclera.filter(p => p[0] < 0)), scleraR = bbox(sclera.filter(p => p[0] > 0));
  const eyeW = (scleraL.size[0] + scleraR.size[0]) / 2;
  const eyeH = (scleraL.size[1] + scleraR.size[1]) / 2;
  const iris = mats[cfg.irisMat].pos;
  const irisL = iris.filter(p => p[0] < 0), irisR = iris.filter(p => p[0] > 0);
  const cx = (pts) => pts.reduce((s, p) => s + p[0], 0) / pts.length;
  const IPD = Math.abs(cx(irisR) - cx(irisL));
  const lips = bbox(mats.clay_lips.pos);
  const mouthW = lips.size[0], lipH = lips.size[1];
  // neck ring mean radius (clay_skin min-y band, drop center cap r<0.02 around axis x=0,z=-0.005)
  const ymin = skinBox.mn[1];
  const ring = skin.filter(p => p[1] < ymin + 1e-4 && Math.hypot(p[0], p[2] + 0.005) > 0.02);
  const neckR = ring.reduce((s, p) => s + Math.hypot(p[0], p[2] + 0.005), 0) / ring.length;
  const neckDia = 2 * neckR;
  const lowerFace = cfg.eyeZ - cfg.chinZ;
  const noseBaseY = cfg.noseZ - (who === "jeongho" ? 0.0175 : 0.0075); // jh nostril/columella recess NOSE_Z-0.0175; rena columella center NOSE_Z-0.0075
  const noseLen = cfg.eyeZ - noseBaseY;
  const exposedNeck = cfg.chinZ + PLACE[who].y - COLLAR_TOP[who];
  const earAboveEye = cfg.earTopY - cfg.eyeZ;
  const earProtrusion = (cfg.earMaxX - cfg.headRx) / cfg.headRx;
  console.log("===== " + who + " =====");
  console.log(" faceW (2*HEAD_RX)=" + faceW.toFixed(3) + " m; head+ears width(GLB skin)=" + headWithEarsW.toFixed(4) + " m; hair width(GLB)=" + hairBox.size[0].toFixed(4) + " m");
  console.log(" eye: scleraW=" + eyeW.toFixed(4) + " m eyeH=" + eyeH.toFixed(4) + " m IPD(iris centers)=" + IPD.toFixed(4) + " m");
  console.log("  eyeW/faceW=" + f3(eyeW / faceW) + " IPD/faceW=" + f3(IPD / faceW) + " gap/eyeW=" + f3((IPD - eyeW) / eyeW) + " eyeH/faceW=" + f3(eyeH / faceW));
  console.log(" mouth: width=" + mouthW.toFixed(4) + " m height=" + lipH.toFixed(4) + " m; mouthW/faceW=" + f3(mouthW / faceW) + " lipH/faceW=" + f3(lipH / faceW));
  console.log(" nose (builder-derived): alarOuter=" + cfg.noseBuilder.alarOuter.toFixed(4) + " m tip=" + cfg.noseBuilder.tip.toFixed(4) + " m; alarW/faceW=" + f3(cfg.noseBuilder.alarOuter / faceW) + " tipW/faceW=" + f3(cfg.noseBuilder.tip / faceW) + "  [src: " + cfg.noseBuilder.src + "]");
  console.log(" noseLen(eye->subnasale)=" + noseLen.toFixed(4) + " m lowerFace(eye->chin)=" + lowerFace.toFixed(4) + " m; noseL/lowerFace=" + f3(noseLen / lowerFace));
  console.log(" ear: height=" + cfg.earH.toFixed(4) + " m earH/faceW=" + f3(cfg.earH / faceW) + " earTopAboveEye=" + earAboveEye.toFixed(4) + " m (" + f3(earAboveEye / faceW) + " faceW) protrusion/faceHalf=" + f3(earProtrusion) + "  [src: " + cfg.earSrc + "]");
  console.log(" neck: meanDia=" + neckDia.toFixed(4) + " m neckDia/faceW=" + f3(neckDia / faceW) + " exposedLen(assembled, chin->B1 collar)=" + exposedNeck.toFixed(4) + " m exposed/lowerFace=" + f3(exposedNeck / lowerFace));
  console.log(" hair: width/faceW=" + f3(hairBox.size[0] / faceW) + "; parts=" + (who === "jeongho" ? "16 volume coils + 20 surface + 9 fringe + 1 temple + scalp" : "87 parts (17 crown clumps + 16 long locks + 8 mid + 5 deep + 4 side + 8 chest + 16 ribs + 8 fine ribs + 4 flyaways + cap)"));
  for (const [name, lo, hi, ew0, ew1] of cfg.hairLock) {
    const taper = ew0 !== null && ew1 !== null ? [1 / Math.max(ew0, ew1), 1 / Math.min(ew0, ew1)] : null;
    console.log("  lock: " + name + " width/faceW=" + f3(lo / faceW) + ".." + f3(hi / faceW) + (taper ? " taper(root/tip)=" + f3(taper[0]) + ".." + f3(taper[1]) : " taper=n/a"));
  }
  const hsv1 = hexHsv(cfg.hairHex), hsv2 = hexHsv(cfg.hairHex2);
  console.log(" hair HSV: " + cfg.hairHex + " H=" + hsv1[0].toFixed(1) + " S=" + hsv1[1].toFixed(3) + " V=" + hsv1[2].toFixed(3) + " | " + cfg.hairHex2 + " S=" + hsv2[1].toFixed(3) + " V=" + hsv2[2].toFixed(3));
  summary[who] = { faceW, eyeW, IPD, mouthW, neckDia, exposedNeck, lowerFace, hairBoxW: hairBox.size[0] };
}
// relight tinted rena hair base (P1 scene final base) HSV
{
  const c1 = linHsv([0.642805, 0.342532, 0.218297]);
  const c2 = linHsv([0.382055, 0.165282, 0.098504]);
  console.log(" relight rena hair tinted base HSV: copper S=" + c1[1].toFixed(3) + " V=" + c1[2].toFixed(3) + " H=" + c1[0].toFixed(1) + "; deep S=" + c2[1].toFixed(3) + " V=" + c2[2].toFixed(3));
}
// Body B1 shoulder silhouette + shoulder width proxy
for (const [who, file, seam] of [["jeongho", P("assets/teaser/body/jeongho_body.glb"), 1.4761], ["lena", P("assets/teaser/body/lena_body.glb"), 1.33589]]) {
  const { j, mats } = load(file);
  const outfit = Object.entries(mats).find(([n]) => n.endsWith("outfit_mat"))[1].pos;
  const bins = [];
  for (let x0 = 0.10; x0 <= 0.50; x0 += 0.02) {
    const pts = outfit.filter(p => Math.abs(p[0]) >= x0 && Math.abs(p[0]) < x0 + 0.02 && p[1] > seam - 0.45 && p[1] < seam + 0.01);
    if (pts.length) bins.push({ x: x0 + 0.01, top: Math.max(...pts.map(p => p[1])) });
  }
  // shoulder width proxy: x extent in y band [seam-0.12, seam-0.08]
  const band = outfit.filter(p => p[1] >= seam - 0.12 && p[1] <= seam - 0.08);
  const bb = bbox(band);
  const shoulderW = bb.size[0];
  // shoulder point = bin boundary with largest single-bin top drop after x >= 0.24
  let drop = -1, xS = null;
  for (let i = 1; i < bins.length; i++) {
    if (bins[i].x < 0.25) continue;
    const d = bins[i - 1].top - bins[i].top;
    if (d > drop) { drop = d; xS = bins[i].x; }
  }
  const fit = (sel) => {
    const pts = bins.filter(b => sel(b.x));
    let sx = 0, sy = 0, sxx = 0, sxy = 0, n = 0;
    for (const p of pts) { sx += p.x; sy += p.top; sxx += p.x * p.x; sxy += p.x * p.top; n++; }
    const slope = (n * sxy - sx * sy) / (n * sxx - sx * sx);
    return { slope, n };
  };
  const inner = fit(x => x >= 0.14 && x <= xS - 0.02);
  const outer = fit(x => x >= xS + 0.02 && x <= xS + 0.12);
  const slopeDeg = Math.atan(Math.abs(inner.slope)) * 180 / Math.PI;
  const outerDeg = Math.atan(Math.abs(outer.slope)) * 180 / Math.PI;
  const cornerStep = (() => {
    const i = bins.findIndex(b => b.x === xS);
    return i > 0 ? bins[i - 1].top - bins[i].top : null;
  })();
  const faceW = who === "jeongho" ? 0.49 : 0.39;
  console.log("=== " + who + " body B1 shoulder ===");
  console.log(" shoulderW proxy(y seam-10cm)=" + shoulderW.toFixed(4) + " m; faceW/shoulderW=" + f3(faceW / shoulderW) + "; head+ears/shoulderW=" + f3((who === "jeongho" ? 0.5824 : 0.4232) / shoulderW) + "; hair/shoulderW=" + f3((who === "jeongho" ? 0.5457 : 0.6143) / shoulderW));
  console.log(" shoulder point x=" + xS.toFixed(3) + " m; inner slope=" + slopeDeg.toFixed(1) + " deg; outer arm slope=" + outerDeg.toFixed(1) + " deg; corner turn=" + (outerDeg - slopeDeg).toFixed(1) + " deg; top-drop at shoulder bin=" + cornerStep.toFixed(4) + " m (bin 0.02 m); shoulder corner rounding proxy ~0.02/faceW=" + f3(0.02 / faceW));
  console.log(" shoulder slope (deg): " + slopeDeg.toFixed(1) + " (X ref band 12-29, median 18)");
}
