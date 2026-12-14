// Stage 7 phase 3a scene: JPEG baseColor, ignored glTF cameras, PBR texture slots (metallic/
// roughness, occlusion, emissive, normal) and alpha MASK/BLEND, one authored fixture per frame.
//
//   t=0 jpeg       assets/gltf_jpeg.glb          - embedded 16x16 JPEG, left/right colour halves,
//                  legacy (non-PBR) path; checks Rgba8UnormSrgb decode within JPEG loss tolerance.
//   t=1 camera     assets/gltf_camera.glb        - textured quad + cameras[] array ignored.
//   t=2 mr         assets/gltf_pbr_mr.glb        - MR PNG (left metal 0/rough 1, right metal 1/
//                  rough 0.25), camera z=3.2, light [0,0,1] ambient 0.2 intensity 1.
//   t=3 occlusion  assets/gltf_pbr_occlusion.glb - grey 128 occlusion, strength 0.5, ambient 0.8,
//                  intensity 0.
//   t=4 emissive   assets/gltf_pbr_emissive.glb  - sRGB (255,128,0) emissive x factor 0.5, light
//                  independent (baseColorFactor black).
//   t=5 normal     assets/gltf_pbr_normal.glb    - flat (left) vs tilted (right) normal map under
//                  light dir [0.6,0,0.8]; roughness 1 keeps spec at 0.
//   t=6 alpha_mask assets/gltf_alpha_mask.glb    - left alpha 255 / right alpha 0, MASK cutoff 0.5;
//                  ambient 1 intensity 0.
//   t=7 alpha_blend assets/gltf_alpha_blend.glb  - alpha 128/255, BLEND doubleSided true; ambient 1
//                  intensity 0, result is src*alpha + clear*(1-alpha) in linear canvas space.
//
// Every frame logs GLTF7 with the light, camera, quad size, clear colour and node pose it used;
// smoke_gltf7.sh derives every expected pixel from those logged numbers and the fixture formulas.
// Deterministic: no Math.random, no wall clock.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.03, 0.04, 0.06, 1.0];

const cv = hw.canvas(W, H, CLEAR);
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });

const models = {
  jpeg: hw.kit.gltf("assets/gltf_jpeg.glb"),
  camera: hw.kit.gltf("assets/gltf_camera.glb"),
  mr: hw.kit.gltf("assets/gltf_pbr_mr.glb"),
  occlusion: hw.kit.gltf("assets/gltf_pbr_occlusion.glb"),
  emissive: hw.kit.gltf("assets/gltf_pbr_emissive.glb"),
  normal: hw.kit.gltf("assets/gltf_pbr_normal.glb"),
  alpha_mask: hw.kit.gltf("assets/gltf_alpha_mask.glb"),
  alpha_blend: hw.kit.gltf("assets/gltf_alpha_blend.glb")
};

function light(dir, intensity, ambient) {
  return { dir: dir, color: [1, 1, 1], intensity: intensity, ambient: ambient };
}

const STEPS = [
  { probe: "jpeg", model: "assets/gltf_jpeg.glb", quad: 1.7, light: light([0, 0, 1], 1, 0.25) },
  { probe: "camera", model: "assets/gltf_camera.glb", quad: 1.7, light: light([0, 0, 1], 1, 0.25) },
  { probe: "mr", model: "assets/gltf_pbr_mr.glb", quad: 0.4, light: light([0, 0, 1], 1, 0.2) },
  { probe: "occlusion", model: "assets/gltf_pbr_occlusion.glb", quad: 1.7, light: light([0, 0, 1], 0, 0.8) },
  { probe: "emissive", model: "assets/gltf_pbr_emissive.glb", quad: 1.7, light: light([0, 0, 1], 1, 0.25) },
  { probe: "normal", model: "assets/gltf_pbr_normal.glb", quad: 1.7, light: light([0.6, 0, 0.8], 1, 0.2) },
  { probe: "alpha_mask", model: "assets/gltf_alpha_mask.glb", quad: 1.7, light: light([0, 0, 1], 0, 1) },
  { probe: "alpha_blend", model: "assets/gltf_alpha_blend.glb", quad: 1.7, light: light([0, 0, 1], 0, 1) }
];

function poseLog(nodes) {
  const out = [];
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    out.push(n.name + ":pos=" + n.pos.join(",") + ":rot=" + n.rot.join(",") + ":scale=" + n.scale);
  }
  return out.join(";");
}

function drawNodes(nodes) {
  for (let i = 0; i < nodes.length; i++) {
    const n = nodes[i];
    hw.kit.draw(cv, { mesh: n.mesh, camera: cam, pos: n.pos, rot: n.rot, scale: n.scale });
  }
}

for (let t = 0; t < N; t++) {
  const s = STEPS[t];
  hw.kit.tick(t);
  const L = hw.kit.light(s.light);
  const model = models[s.probe];
  drawNodes(model.nodes);
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("GLTF7 t=" + t + " probe=" + s.probe + " model=" + s.model +
    " dir=" + L.dir.join(",") + " color=" + L.color.join(",") +
    " intensity=" + L.intensity + " ambient=" + L.ambient +
    " cam=0,0,3.2 fov=50 w=" + W + " h=" + H + " quad=" + s.quad +
    " clear=" + CLEAR[0] + "," + CLEAR[1] + "," + CLEAR[2] +
    " nodes=" + poseLog(model.nodes) + " center=" + info.center.join(","));
}
console.log("gltf7 scene done frames=" + N + " models=" + STEPS.length);
