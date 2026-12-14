// Stage 3 texlight scene: kit only. A PNG (assets/tex_checker.png) is loaded through
// hw.kit.texture and bound with hw.kit.material's texture field; one scene-wide directional light
// plus ambient comes from hw.kit.light, whose numbers are plain JS state a tween drives, so the
// same cube face is lit at frame 0 and ambient-only at frame 12: intensity scales the diffuse
// term only, so turning the light off leaves the ambient floor visible. No raw geometry op here.
const W = params.width;
const H = params.height;
const CLEAR = [0.02, 0.02, 0.04, 1.0];
const N = hw.frames();

const cv = hw.canvas(W, H, CLEAR);

// texture first: the host decodes the PNG, uploads it once, and returns an id
const tex = hw.kit.texture("assets/tex_checker.png");
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [1.0, 0.96, 0.90], emissive: 0, texture: tex });

// the light is a plain object: hw.kit.light(init) returns it, the tween mutates its numbers, and
// the per-frame hw.kit.light(light) call pushes the current values into the renderer
const light = hw.kit.light({ dir: [0.30, 0.60, 0.75], color: [1.0, 0.97, 0.92], intensity: 1.0, ambient: 0.15 });
hw.kit.tween(light, {
  from: { intensity: 1.0 },
  to: { intensity: 0.0 },
  dur: 12,
  ease: "linear",
  loop: false
});

const cam = hw.kit.camera({ fov: 50, pos: [0, 0.35, 3.4], lookAt: [0, 0, 0] });

let probes = 0;
for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  hw.kit.light(light);
  hw.kit.draw(cv, { mesh: cube, camera: cam, rot: [0.15, 0.35, 0], scale: 1.7 });

  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  if (t === 0 || t === 12) {
    console.log("TEXLIGHT t=" + t +
      " intensity=" + light.intensity.toFixed(4) +
      " ambient=" + light.ambient.toFixed(4) +
      " center=" + info.center.join(","));
    probes = probes + 1;
  }
}
console.log("texlight scene done frames", N, "probes", probes, "texture", tex);
