// Stage 0 scene: every value the PNG must reflect comes from JS.
const W = 640;
const H = 480;
const CLEAR = [0.10, 0.20, 0.30, 1.0];
const TRI_COLOR = [0.90, 0.45, 0.10, 1.0];
const VERTS = [120, 80, 520, 120, 320, 400];

const cv = hw.canvas(W, H, CLEAR);
hw.tri(cv, VERTS, TRI_COLOR);

const pixels = new Uint8Array(W * H * 4);
const info = hw.renderPng(cv, "out/frame.png", pixels);
console.log("rendered", info.w, info.h, info.bytes);
console.log("sink alpha at center", pixels[(H / 2) * W * 4 + (W / 2) * 4 + 3]);
