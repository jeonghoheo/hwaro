// Stage 11 HD budget scene: 1920x1080 worst-case finish sample (aa=2 + outline + shadow + bloom,
// clay + toon) for the 128 MiB transient budget and render_ms measurement. 1 frame, deterministic.
const W = params.width;
const H = params.height;
const cv = hw.canvas(W, H, [0.03, 0.04, 0.06, 1.0]);
const floor = hw.kit.mesh({ shape: "plane", size: 6 });
hw.kit.material({ mesh: floor, color: [0.8, 0.85, 0.9] });
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.9, 0.5, 0.3] });

hw.kit.tick(0);
hw.kit.clay({ toon: { bands: 3, softness: 0.1 }, clay: { wrap: 0.35, grain: 0.25, grainScale: 9, rim: 0.15 } });
hw.kit.postFX(cv, {
  aa: 2, exposure: 1.0, tonemap: "reinhard", bloom: 0.4, bloomThreshold: 0.5,
  outline: { width: 2, color: [0.08, 0.07, 0.10], threshold: 0.08 }
});
hw.kit.light({ dir: [0.4, 0.6, 0.8], color: [1, 1, 1], intensity: 1, ambient: 0.25, shadow: true });
const cam = hw.kit.camera({ fov: 50, pos: [0, 1.2, 4], lookAt: [0, 0.3, 0] });
hw.kit.draw(cv, { mesh: floor, camera: cam, pos: [0, 0, 0] });
hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, 0.9, 0] });

const info = hw.renderFramePng(cv, "frame_%04d.png");
if (!info.ok) {
  throw new Error("hd frame pixel self-check failed: center=" + info.center.join(",") +
    " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
}
console.log("S11HD FRAME w=" + W + " h=" + H + " center=" + info.center.join(",") +
  " corner=" + info.corner.join(","));
