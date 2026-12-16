// Stage 11 AA scene: single frame, 2D triangle + 3D sphere/cube, colors are pure 0/255 so
// mixed edge pixels can be counted. aa picks 2/4/1 for 320x240 / 160x120 / 640x480; all 4:3.
const W = params.width;
const H = params.height;
const CLEAR = [0.04, 0.05, 0.08, 1.0];
const cv = hw.canvas(W, H, CLEAR);
let aa = 1;
if (W === 320 && H === 240) aa = 2;
else if (W === 160 && H === 120) aa = 4;
hw.kit.postFX(cv, { aa: aa });
hw.kit.light({ dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 });
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
// 2D white triangle (fractions of W/H so NDC is the same at every resolution)
hw.tri(cv, [0.03 * W, 0.95 * H, 0.45 * W, 0.10 * H, 0.22 * W, 0.92 * H], [1, 1, 1, 1]);
const sphere = hw.kit.mesh({ geom: hw.kit.primitives.sphere(0.95, 16) });
hw.kit.material({ mesh: sphere, color: [1, 0, 0] });
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0, 1, 0] });
hw.kit.draw(cv, { mesh: sphere, camera: cam, pos: [0, 0, 0], scale: 1 });
hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [1.45, 0.8, 0], scale: 0.75 });
const info = hw.renderFramePng(cv, "frame_%04d.png");
if (!info.ok) {
  throw new Error("aa frame self-check failed: center=" + info.center.join(",") +
    " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
}
console.log("S11AA FRAME w=" + W + " h=" + H + " aa=" + aa + " center=" + info.center.join(",") +
  " corner=" + info.corner.join(","));
