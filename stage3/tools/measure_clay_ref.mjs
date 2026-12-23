#!/usr/bin/env node
// measure_clay_ref.mjs — X/style reference 2D measurements (P2-1 rebuild criteria evidence).
// Reproducible: landmark pixel coordinates were read from 50px/200px grid overlays of the 19
// style-refs JPGs (grids in stage3/artifacts/clay_ref/grids/), pixel values are from ffmpeg raw
// rgb24 decode of the source JPGs. Still images have no video timestamps (no video files exist).
// Private couple photos are never read by this script.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";

const REFROOT = "/Users/heojeongho/.local/share/opencode/files/references/hwaro-teaser/style-refs";
const OUT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../artifacts/clay_ref");
const FFMPEG = "/opt/homebrew/bin/ffmpeg";

// Landmark pixel coordinates (x right, y down), read from grid overlays. ±10 px reading uncertainty.
// faceW: cheek/temple contour width at eye level excluding hair/ears.
// eye centers: iris/pupil centers; eyeW: lash-corner to lash-corner fissure width.
// noseW: alar outer width; noseBaseY: subnasale; chinY: chin bottom.
// earH: ear top-to-lobe height; earTopAboveEye: eye-line Y minus ear-top Y (positive = above eyes).
// neckW: neck width at mid visible neck; collarY: collar/shoulder line at neck side.
// shoulderW: outer deltoid to outer deltoid; slope: shoulder line drop from collar to shoulder (deg).
const REFS = {
  "anime-2026-12-16/anime_style_01.jpg": {
    faceW: 327, eyeY: 456, eyeCenterL: 270, eyeCenterR: 460, eyeWL: 108, eyeWR: 100,
    noseW: 36, noseBaseY: 552, chinY: 706, mouthW: 84,
    neckW: 138, collarY: 862, chinToCollarY: 862, shoulderW: 707, shoulderSlopeDeg: 17,
    hairPatch: [380, 90, 140, 110]
  },
  "anime-2026-12-16/anime_style_04.jpg": {
    faceW: 260, eyeY: 290, eyeCenterL: null, eyeCenterR: null, eyeWL: null, eyeWR: null,
    noseW: null, noseBaseY: 350, chinY: 460, mouthW: 45,
    earH: 110, earW: 55, earTopAboveEye: 45, neckW: 80, collarY: 560, shoulderSlopeDeg: 18,
    hairPatch: [520, 350, 120, 150]
  },
  "anime-2026-12-16/anime_style_05.jpg": {
    faceW: 175, eyeY: 195, eyeCenterL: null, eyeCenterR: null, eyeWL: null, eyeWR: null,
    noseW: null, noseBaseY: 245, chinY: 300, mouthW: 60,
    earH: 60, earW: 40, earTopAboveEye: 25, neckW: 75, collarY: 360, shoulderW: 405, shoulderSlopeDeg: 29,
    hairPatch: null
  },
  "anime-2026-12-16/anime_style_06.jpg": {
    faceW: 185, eyeY: 213, eyeCenterL: 305, eyeCenterR: 410, eyeWL: 75, eyeWR: 68,
    noseW: 14, noseBaseY: 268, chinY: 367, mouthW: 55,
    earH: 110, earW: 35, earTopAboveEye: 23, neckW: 72, collarY: 420, shoulderW: 560, shoulderSlopeDeg: 12,
    hairPatch: [560, 360, 130, 160]
  },
  "anime-2026-12-16/anime_style_07.jpg": {
    faceW: 310, eyeY: 325, eyeCenterL: 188, eyeCenterR: 362, eyeWL: 98, eyeWR: 90,
    noseW: 52, noseBaseY: 420, chinY: 558, mouthW: 100,
    earH: 128, earW: 55, earTopAboveEye: 3, neckW: 130, collarY: 640,
    hairPatch: null
  },
  "anime-2026-12-16/anime_style_08.jpg": {
    faceW: 305, eyeY: 390, eyeCenterL: 298, eyeCenterR: 428, eyeWL: 85, eyeWR: 85,
    noseW: 40, noseBaseY: 470, chinY: 562, mouthW: 78,
    earH: 135, earW: 45, earTopAboveEye: 25, neckW: null, collarY: null, shoulderW: 600, shoulderSlopeDeg: 24,
    hairPatch: null
  },
  "anime-2026-12-16/anime_style_11.jpg": {
    faceW: 390, eyeY: 410, eyeCenterL: 340, eyeCenterR: 505, eyeWL: 110, eyeWR: 85,
    noseW: 35, noseBaseY: 470, chinY: 620, mouthW: 130,
    earH: 140, earW: 100, earTopAboveEye: 60, neckW: 135, collarY: 720, shoulderW: 730, shoulderSlopeDeg: 12,
    hairPatch: [600, 170, 100, 130]
  },
  "anime-2026-12-16/anime_style_16.jpg": {
    faceW: 435, eyeY: 985, eyeCenterL: 460, eyeCenterR: 705, eyeWL: 145, eyeWR: 140,
    noseW: 35, noseBaseY: 1080, chinY: 1215, mouthW: 140,
    neckW: 130, collarY: 1380, hairPatch: [90, 850, 160, 150]
  },
  "anime-2026-12-16/anime_style_10.jpg": {
    faceW: null, eyeY: null, eyeCenterL: null, eyeCenterR: null, eyeWL: null, eyeWR: null,
    noseW: null, noseBaseY: null, chinY: null, mouthW: null, hairPatch: [110, 320, 80, 240]
  },
  "anime-2026-12-16/anime_style_14.jpg": {
    faceW: 95, eyeY: 415, eyeCenterL: null, eyeCenterR: null, eyeWL: null, eyeWR: null,
    noseW: null, noseBaseY: null, chinY: 480, mouthW: null,
    shoulderW: 305, shoulderSlopeDeg: 25, hairPatch: null
  }
};

// Hair lock samples read from grid overlays: [frame, root width px, tip width px, note]
const HAIR_LOCKS = [
  ["anime_style_01.jpg", 34, 2, "front fringe lock root->pointed tip"],
  ["anime_style_01.jpg", 8, 1, "thin stray strand"],
  ["anime_style_04.jpg", 22, 2, "long right-side lock taper"],
  ["anime_style_06.jpg", 42, 3, "large wave lock root->tip"],
  ["anime_style_11.jpg", 26, 2, "fringe/side lock"],
  ["anime_style_16.jpg", 32, 3, "curl ribbon width root->tip"],
  ["anime_style_16.jpg", 6, 1, "fine curl line"]
];

function jpegDims(buf) {
  let i = 2;
  while (i < buf.length) {
    if (buf[i] !== 0xff) { i++; continue; }
    const m = buf[i + 1];
    if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) {
      return [buf.readUInt16BE(i + 7), buf.readUInt16BE(i + 5)];
    }
    i += 2 + buf.readUInt16BE(i + 2);
  }
  return null;
}

function decodeRGB(file) {
  const r = spawnSync(FFMPEG, ["-v", "error", "-i", file, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], { maxBuffer: 1 << 28 });
  if (r.status !== 0) throw new Error("ffmpeg decode failed: " + file + " " + r.stderr.toString().slice(0, 200));
  return r.stdout;
}

function rgbToHsv(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
  let h = 0;
  if (d > 0) {
    if (mx === r) h = ((g - b) / d) % 6;
    else if (mx === g) h = (b - r) / d + 2;
    else h = (r - g) / d + 4;
    h *= 60; if (h < 0) h += 360;
  }
  return [h, mx === 0 ? 0 : d / mx, mx];
}
function median(a) { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; }

const rows = [];
const metrics = {};
function pushMetric(k, v) { if (v !== null && Number.isFinite(v)) (metrics[k] = metrics[k] || []).push(v); }

console.log("== measure_clay_ref (style-refs only; private folder untouched) ==");
console.log("REF             dims      faceW  eyeW/F  IPD/F  gap/E  noseW/F  noseL/LF  mouth/F  earH/F  earAboveEye/F  neckW/F  neckExp/LF  shW/F  slopeDeg  hairS(med) hairV(med) hairHue");
for (const [rel, d] of Object.entries(REFS)) {
  const file = path.join(REFROOT, rel);
  const buf = fs.readFileSync(file);
  const dims = jpegDims(buf);
  const eyeW = d.eyeWL && d.eyeWR ? (d.eyeWL + d.eyeWR) / 2 : null;
  const IPD = d.eyeCenterL && d.eyeCenterR ? Math.abs(d.eyeCenterR - d.eyeCenterL) : null;
  const lowerFace = d.chinY && d.eyeY ? d.chinY - d.eyeY : null;
  const r = {
    eyeW_F: eyeW && d.faceW ? eyeW / d.faceW : null,
    IPD_F: IPD && d.faceW ? IPD / d.faceW : null,
    gap_E: IPD && eyeW ? (IPD - eyeW) / eyeW : null,
    noseW_F: d.noseW && d.faceW ? d.noseW / d.faceW : null,
    noseL_LF: d.noseBaseY && d.eyeY && lowerFace ? (d.noseBaseY - d.eyeY) / lowerFace : null,
    mouth_F: d.mouthW && d.faceW ? d.mouthW / d.faceW : null,
    earH_F: d.earH && d.faceW ? d.earH / d.faceW : null,
    earW_F: d.earW && d.faceW ? d.earW / d.faceW : null,
    earAbove_F: d.earTopAboveEye && d.faceW ? d.earTopAboveEye / d.faceW : null,
    neckW_F: d.neckW && d.faceW ? d.neckW / d.faceW : null,
    neckExp_LF: d.collarY && d.chinY && d.eyeY ? (d.collarY - d.chinY) / (d.chinY - d.eyeY) : null,
    shW_F: d.shoulderW && d.faceW ? d.faceW / d.shoulderW : null,
    slope: d.shoulderSlopeDeg ?? null
  };
  let hs = null, hv = null, hh = null;
  if (d.hairPatch) {
    const rgb = decodeRGB(file);
    const [W, H] = dims;
    const [px, py, pw, ph] = d.hairPatch;
    const S = [], V = [], Hu = [];
    for (let y = py; y < Math.min(H, py + ph); y += 2) {
      for (let x = px; x < Math.min(W, px + pw); x += 2) {
        const o = (y * W + x) * 3;
        const [h, s, v] = rgbToHsv(rgb[o], rgb[o + 1], rgb[o + 2]);
        if (s < 0.08 || v < 0.08) continue;
        S.push(s); V.push(v); Hu.push(h);
      }
    }
    if (S.length) { hs = median(S); hv = median(V); hh = median(Hu); }
  }
  console.log(rel.split("/")[1].padEnd(15) + " " + dims.join("x").padEnd(9) +
    " " + String(d.faceW ?? "-").padStart(5) +
    " " + fmt(r.eyeW_F, 3).padStart(6) + " " + fmt(r.IPD_F, 3).padStart(5) + " " + fmt(r.gap_E, 2).padStart(5) +
    " " + fmt(r.noseW_F, 3).padStart(7) + " " + fmt(r.noseL_LF, 2).padStart(8) + " " + fmt(r.mouth_F, 3).padStart(7) +
    " " + fmt(r.earH_F, 3).padStart(6) + " " + fmt(r.earW_F, 3).padStart(6) + " " + fmt(r.earAbove_F, 3).padStart(13) + " " + fmt(r.neckW_F, 3).padStart(11) +
    " " + fmt(r.neckExp_LF, 2).padStart(9) + " " + fmt(r.shW_F, 3).padStart(5) + " " + fmt(r.slope, 0).padStart(8) +
    " " + fmt(hs, 3).padStart(10) + " " + fmt(hv, 3).padStart(10) + " " + fmt(hh, 0).padStart(8));
  // aggregate
  pushMetric("eyeW/faceW", r.eyeW_F); pushMetric("IPD/faceW", r.IPD_F); pushMetric("gap/eyeW", r.gap_E);
  pushMetric("noseW/faceW", r.noseW_F); pushMetric("noseL/lowerFace", r.noseL_LF); pushMetric("mouthW/faceW", r.mouth_F);
  pushMetric("earH/faceW", r.earH_F); pushMetric("earW/faceW", r.earW_F); pushMetric("earTopAboveEye/faceW", r.earAbove_F);
  pushMetric("neckW/faceW", r.neckW_F); pushMetric("neckExposed/lowerFace", r.neckExp_LF);
  pushMetric("faceW/shoulderW", r.shW_F); pushMetric("shoulderSlopeDeg", r.slope);
  if (hs !== null) { pushMetric("hairS_median", hs); pushMetric("hairV_median", hv); pushMetric("hairHue_median", hh); }
  rows.push({ file: rel, r, hs, hv, hh });
}
function fmt(v, n) { return v === null || v === undefined ? "-" : Number(v).toFixed(n); }

console.log("== AGGREGATE (min / median / max; tolerance band = min*0.9 .. max*1.1 for ±10% reading error) ==");
for (const [k, arr] of Object.entries(metrics)) {
  const mn = Math.min(...arr), mx = Math.max(...arr), md = median(arr);
  console.log(k.padEnd(26) + " n=" + arr.length + " min=" + mn.toFixed(3) + " median=" + md.toFixed(3) + " max=" + mx.toFixed(3) +
    "  tolBand=[" + (mn * 0.9).toFixed(3) + ", " + (mx * 1.1).toFixed(3) + "]");
}
console.log("== HAIR LOCK SAMPLES (px; ratio to faceW; root/tip taper) ==");
const lockRatios = [];
for (const [name, root, tip, note] of HAIR_LOCKS) {
  const rel = Object.keys(REFS).find(k => k.endsWith(name));
  const fw = REFS[rel].faceW;
  console.log(" " + name + " root=" + root + "px tip=" + tip + "px root/faceW=" + (root / fw).toFixed(3) +
    " taper(root/tip)=" + (root / tip).toFixed(1) + "x  (" + note + ")");
  if (fw) lockRatios.push({ rootF: root / fw, taper: root / tip });
}
console.log(" hairLockRootWidth/faceW: min=" + Math.min(...lockRatios.map(x => x.rootF)).toFixed(3) +
  " median=" + median(lockRatios.map(x => x.rootF)).toFixed(3) + " max=" + Math.max(...lockRatios.map(x => x.rootF)).toFixed(3));
console.log(" hairLockTaper(root/tip): min=" + Math.min(...lockRatios.map(x => x.taper)).toFixed(1) +
  " median=" + median(lockRatios.map(x => x.taper)).toFixed(1) + " max=" + Math.max(...lockRatios.map(x => x.taper)).toFixed(1));
console.log("NOTE still images only (no video files/timestamps in the reference archive); private couple photos excluded (names only).");
