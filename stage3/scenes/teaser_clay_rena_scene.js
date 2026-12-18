// Teaser clay Rena bust — 1080p one-cut POC render (round 7 v5 micro polish, Stage 11 clay/toon + AA).
// Kit-only, deterministic (no RNG / wall-clock calls). Loads the Blender-built
// assets/teaser/clay/rena_clay.glb (narrow tall oval face with smooth front relief and fuller
// softer cheeks, bright pink fair skin, brighter open soft-lidded almond grey-hazel eyes with
// upper/lower lids, fuller natural arched brows, defined natural mid nose, brighter rose closed
// no-teeth smile with faint lip line, subtle widely scattered freckles, natural ears + small pearl
// studs, smooth single-dome center-part calmer copper hair with 17 overlapped crown clumps, 8 wavy
// chest-front locks and 8 fine strand ribs + 2 embedded normal maps: clay grain and felt/wool
// fiber), renders a 3/4 bust portrait against a warm studio clear with soft key/fill, clay
// wrap/grain/rim and AA.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.88, 0.81, 0.72, 1.0];
const cv = hw.canvas(W, H, CLEAR);

const model = hw.kit.gltf("assets/teaser/clay/rena_clay.glb");
console.log("TEASER CLAY RENA path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " generator=" + model.generator);

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.56, grain: 0.055, grainScale: 16, rim: 0.15 } });

const GRADE = {
  aa: 2, exposure: 1.0, tonemap: "none", bloom: 0.0, bloomThreshold: 0.90,
  brightness: 1.035, contrast: 1.02, saturation: 0.99, vignette: 0.035,
  outline: { width: 1, color: [0.20, 0.13, 0.10], threshold: 0.08 }
};
const LIGHT = {
  dir: [-0.34, 0.52, 0.78], color: [1.0, 0.975, 0.945], intensity: 1.06, ambient: 0.62,
  shadow: false
};
const SHOT = {
  name: "clay_rena_34", pos: [0.35, 0.738, 2.85], look: [0.0, 0.648, 0.0], fov: 30,
  rot: [0.0, -0.26, 0.0], scale: 1.0
};

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: SHOT.fov, pos: SHOT.pos, lookAt: SHOT.look });
  let draws = 0;
  for (let i = 0; i < model.nodes.length; i++) {
    const node = model.nodes[i];
    const np = node.pos || [0, 0, 0];
    hw.kit.draw(cv, {
      mesh: node.mesh, camera: cam,
      pos: np, rot: SHOT.rot, scale: SHOT.scale
    });
    draws++;
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER FRAME t=" + t + " shot=" + SHOT.name + " draws=" + draws +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}