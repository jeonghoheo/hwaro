// Teaser clay Rena bust — 1080p one-cut cinematic pass v6.2 (Stage 11 clay/toon + AA).
// Kit-only, deterministic (no RNG / wall-clock calls). Loads the Blender-built
// assets/teaser/clay/rena_clay.glb (round 7 v5 likeness bust, 15 materials, 2 embedded normal maps)
// and stages it against a deep night-teal gradient backdrop sphere, warm studio key light, strong
// clay rim, ACES/bloom/vignette grade and an asymmetric low-key cluster of soft background orbs.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.030, 0.045, 0.070, 1.0];
const cv = hw.canvas(W, H, CLEAR);

const model = hw.kit.gltf("assets/teaser/clay/rena_clay.glb");
console.log("TEASER CLAY RENA path=" + model.path + " bytes=" + model.bytes +
  " prims=" + model.prims.length + " nodes=" + model.nodes.length + " generator=" + model.generator);

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.56, grain: 0.055, grainScale: 16, rim: 0.42 } });

// Outline is omitted on purpose: with HDR (exposure/ACES/bloom) + aa=2 the 128MB job texture
// budget cannot also hold the 1920x1080 R32F depth_lin outline target; aa=2 SSAA is kept.
const GRADE = {
  aa: 2, exposure: 1.18, tonemap: "aces", bloom: 0.46, bloomThreshold: 0.60,
  brightness: 1.035, contrast: 1.10, saturation: 1.10, vignette: 0.22
};
const LIGHT = {
  dir: [-0.36, 0.50, 0.80], color: [1.0, 0.86, 0.70], intensity: 1.30, ambient: 0.44,
  shadow: false
};
const SHOT = {
  name: "clay_rena_34", pos: [0.40, 0.73, 2.62], look: [0.0, 0.655, 0.0], fov: 29,
  rot: [0.0, -0.30, 0.0], scale: 1.0
};

// Deep night-teal backdrop wall: one large distant sphere seated behind the orb plane so its front
// shell never occludes them; the key light gives a soft left-bright / right-dark teal gradient.
const WALL_MESH = hw.kit.mesh({ geom: hw.kit.primitives.sphere(1.0, 16) });
hw.kit.material({ mesh: WALL_MESH, color: [0.055, 0.105, 0.155], emissive: 0.10 });
const WALL_POS = [-1.26, 0.42, -8.25], WALL_SCALE = 6.0;

// Low-saturation, low-luminance bokeh palette. hw.kit.material validates emissive to 0..1, so
// warm/cool families use two tiers (hot 0.80..0.95, soft 0.30..0.45).
const ORB_PALETTE = {
  amberHot: { color: [0.58, 0.27, 0.10], emissive: 0.85, seg: 16 },
  amberSoft: { color: [0.35, 0.17, 0.08], emissive: 0.35, seg: 16 },
  cream: { color: [0.55, 0.45, 0.32], emissive: 0.82, seg: 16 },
  tealHot: { color: [0.14, 0.24, 0.36], emissive: 0.92, seg: 16 },
  tealSoft: { color: [0.06, 0.13, 0.22], emissive: 0.35, seg: 16 },
  coralHot: { color: [0.50, 0.22, 0.17], emissive: 0.80, seg: 16 },
  sparkCream: { color: [0.80, 0.70, 0.52], emissive: 0.95, seg: 8 },
  sparkAmber: { color: [0.75, 0.42, 0.19], emissive: 0.95, seg: 8 }
};

// Fixed asymmetric layout: [kind, x, y, z, radius]. Warm cluster upper-left (lamp side),
// cool cluster right, one coral accent; all spheres stay inside the 16:9 frame with margin.
const BOKEH = [
  ["amberSoft", -1.18, 1.44, -1.62, 0.090],
  ["amberHot", -0.90, 1.25, -1.35, 0.058],
  ["cream", -1.32, 1.20, -1.72, 0.050],
  ["amberHot", -0.72, 1.42, -1.55, 0.040],
  ["amberSoft", -0.76, 1.16, -1.18, 0.046],
  ["tealSoft", 1.20, 1.24, -1.55, 0.072],
  ["tealHot", 1.38, 0.94, -1.70, 0.055],
  ["tealSoft", 1.04, 0.58, -1.25, 0.046],
  ["coralHot", -1.08, 0.68, -1.25, 0.045]
];
const SPARKLES = [
  ["sparkCream", -1.48, 1.38, -1.78, 0.013],
  ["sparkAmber", -0.62, 1.52, -1.65, 0.012],
  ["sparkCream", -1.05, 1.62, -1.75, 0.011],
  ["sparkCream", 1.12, 1.42, -1.68, 0.013],
  ["sparkAmber", 1.46, 0.68, -1.55, 0.012],
  ["sparkCream", -0.42, 1.26, -1.45, 0.010]
];

const ORB_MESH = {};
for (const kind of Object.keys(ORB_PALETTE)) {
  const p = ORB_PALETTE[kind];
  const mesh = hw.kit.mesh({ geom: hw.kit.primitives.sphere(1.0, p.seg) });
  hw.kit.material({ mesh: mesh, color: p.color, emissive: p.emissive });
  ORB_MESH[kind] = mesh;
}
const ORB_GROUPS = [BOKEH, SPARKLES];

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: SHOT.fov, pos: SHOT.pos, lookAt: SHOT.look });
  let draws = 0;
  hw.kit.draw(cv, { mesh: WALL_MESH, camera: cam, pos: WALL_POS, rot: [0, 0, 0], scale: WALL_SCALE });
  draws++;
  for (let g = 0; g < ORB_GROUPS.length; g++) {
    const list = ORB_GROUPS[g];
    for (let i = 0; i < list.length; i++) {
      const o = list[i];
      hw.kit.draw(cv, {
        mesh: ORB_MESH[o[0]], camera: cam,
        pos: [o[1], o[2], o[3]], rot: [0, 0, 0], scale: o[4]
      });
      draws++;
    }
  }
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
