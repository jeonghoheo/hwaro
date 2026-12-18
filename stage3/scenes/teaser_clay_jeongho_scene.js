// Teaser clay Jeongho bust — 1080p one-cut POC render (round 7 / v5f private-reference likeness pass 6, Stage 11 clay/toon + AA).
// Kit-only, deterministic (no RNG / wall-clock calls). Loads the Blender-built
// assets/teaser/clay/jeongho/jeongho_clay.glb (single head mesh with integrated human nose sculpt and
// no cheek/tip color patches, narrower taller soft-oval face, gentle bright dark-brown smiling eyes with
// sclera x 0.033 x 0.0155 (minimal side white beside the 0.035 iris), iris lowered to z -0.0006
// (minimal lower white slit), thinner subtler tucked lower-lid sliver (0.0024), r 0.0015 lash,
// 3.0 deg outer tilt and crisp 0.0040 highlight, thick relaxed natural straight-gentle-arch #3B2D26
// brows (r 0.0121->0.0090, arch 0.0050, x 0.060..0.150), natural fuller dusty-rose lips (#E9B6A7,
// roughness 0.90, outward-flipped swept-lock normals, half width 0.081, upper 0.0078x0.0096, lower
// 0.0104x0.0116, mouth line r 0.0015) with soft warm smile, thin wire glasses (2 rims tube 0.0032 +
// raised arched bridge + 2 ear-hooking temples + small hinges, existing clay_pupil material),
// compact anatomical layered ears (0.94x, 10.5 deg tilt, shifted forward y -0.046 so both show in 3/4),
// clay-coil layered hair (hidden scalp base with part notch + 16 volume coil clumps + 20 surface coils +
// 9 fringe clumps with clay_hair_highlight + left temple coil; separated rounded-tip bang clumps
// (width 0.030..0.034, thick 0.020..0.023) split at the observer-left off-center part (left short bangs +
// right long sweep) into 4 clear staggered rounded tips (A pol 72, B pol 73, C pol 72, D pol 75; left
// 71/69) with short pol-63 fillers and narrow V notches showing forehead skin, smoothed left crown
// outline, layered asymmetric crown clumps, short sides keeping ears visible, #38302D + #6A5A53),
// olive parka + open-front shirred fleece collar (C band + 2 broad flat lapels + shoulder fleece + 48 tufts)
// + cream knit turtleneck + neat navy scarf; 14 material slots / pbr_prims=10, 2 embedded normal maps:
// clay grain, wool fiber), renders a 3/4 bust portrait against a warm studio clear with soft key/fill,
// clay wrap/grain/rim and AA.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.88, 0.81, 0.72, 1.0];
const cv = hw.canvas(W, H, CLEAR);

const model = hw.kit.gltf("assets/teaser/clay/jeongho/jeongho_clay.glb");
console.log("TEASER CLAY JEONGHO path=" + model.path + " bytes=" + model.bytes +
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
  name: "clay_jeongho_34", pos: [0.36, 0.755, 2.90], look: [0.0, 0.665, 0.0], fov: 30,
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
