// Teaser clay couple — Stage 12 G1 diagnostic scene (assembly of clay busts on body B1, scale 1).
// Kit-only, deterministic (no RNG / wall-clock calls). Loads 4 GLBs at once:
//   assets/teaser/clay/jeongho/jeongho_clay.glb  (bust, 14 primitives; clothing prims dropped)
//   assets/teaser/clay/rena_clay.glb             (bust, 15 primitives; clothing prims dropped)
//   assets/teaser/body/jeongho_body.glb          (body B1, 106 nodes / 1 skinned mesh / 2 prims)
//   assets/teaser/body/lena_body.glb             (body B1, 106 nodes / 1 skinned mesh / 2 prims)
// Selective-render contract: hw.kit.gltf returns one draw node per glb primitive named
// "<mesh>/<primIndex>" (stage3/src/glb.rs:3111, stage3/src/engine.rs:3043-3050). We keep the
// head/neck/face/hair/earring primitives and drop the bust's own coat/parka/scarf primitives so the
// body B1 outfit is the only clothing. Body B1 is drawn in its rest pose (pose(0, "testpose")).
// PLACE is computed by tools/measure_clay_couple.mjs:
//   translation = bodySeamPoint(build_meta characters.<who>.seam) - bustNeckBasePoint(clay_skin min-y ring)
//   scale = 1.0 (no shrinking), yaw = 0.0 (both GLBs face +Z; front cameras sit on +Z).
// Shots (6 x 1920x1080): t=0..4 G1 diagnostics (jeongho front/3-4 neck, rena front/3-4 neck,
// pair half-body wide), t=5 G2 hero: 2-person waist-up 3/4 representative cut with v6.2 bokeh/sparkles
// and a full-coverage backdrop wall (no visible sphere edge). Actor yaw rotates the body+bust pair
// rigidly about the body origin so PLACE neck alignment holds for any yaw (0 for diagnostics).
// Look follows teaser_clay_rena_scene.js v6.2: night-teal backdrop, warm key, strong clay rim,
// ACES/bloom/vignette, aa 1, outline omitted (aa2 with 4 assets at 1080p HDR needs 142.7MB > 128MiB cap).
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.030, 0.045, 0.070, 1.0];
const cv = hw.canvas(W, H, CLEAR);

// ---- PLACE: scale 1, yaw 0 (front +Z), translation from measure_clay_couple.mjs --------------
// jeongho: bodySeam (0, 1.47610, -0.09919) - bustNeckBase (0, 0.545, -0.005) = (0, 0.93110, -0.09419)
// rena:    bodySeam (0, 1.33589, -0.09321) - bustNeckBase (0, 0.545, -0.005) = (0, 0.79089, -0.08821)
const PLACE = {
  jeongho: { pos: [0.0, 0.9311, -0.09419], yaw: 0.0, scale: 1.0 },
  rena: { pos: [0.0, 0.79089, -0.08821], yaw: 0.0, scale: 1.0 }
};

// Primitive keep lists (material slots kept for the head assembly; everything else is clothing).
// jeongho drop: 6 parka_olive, 7 fur_brown, 8 knit_cream, 9 scarf_navy, 10 button
// rena    drop: 6 coat_mint, 7 knit_cream, 9 button
const KEEP = {
  jeongho: [0, 1, 2, 3, 4, 5, 11, 12, 13],
  rena: [0, 1, 2, 3, 4, 5, 8, 10, 11, 12, 13, 14]
};

const ASSETS = {
  jeongho: {
    bust: hw.kit.gltf("assets/teaser/clay/jeongho/jeongho_clay.glb"),
    body: hw.kit.gltf("assets/teaser/body/jeongho_body.glb"),
    bustMesh: "clay_jeongho"
  },
  rena: {
    bust: hw.kit.gltf("assets/teaser/clay/rena_clay.glb"),
    body: hw.kit.gltf("assets/teaser/body/lena_body.glb"),
    bustMesh: "clay_rena"
  }
};

function primIndex(nodeName) {
  const k = nodeName.lastIndexOf("/");
  return k < 0 ? -1 : parseInt(nodeName.slice(k + 1), 10);
}
function selectBustNodes(model, keep) {
  const kept = [];
  const dropped = [];
  for (let i = 0; i < model.nodes.length; i++) {
    const nd = model.nodes[i];
    const pi = primIndex(nd.name);
    if (keep.indexOf(pi) >= 0) { kept.push(nd); } else { dropped.push(nd); }
  }
  return { kept: kept, dropped: dropped };
}

const SEL = {};
for (const who of Object.keys(ASSETS)) {
  const a = ASSETS[who];
  SEL[who] = {
    bustKept: selectBustNodes(a.bust, KEEP[who]).kept,
    bustDropped: selectBustNodes(a.bust, KEEP[who]).dropped
  };
  const keptNames = [];
  for (let i = 0; i < SEL[who].bustKept.length; i++) keptNames.push(SEL[who].bustKept[i].name);
  const dropNames = [];
  for (let i = 0; i < SEL[who].bustDropped.length; i++) dropNames.push(SEL[who].bustDropped[i].name);
  console.log("TEASER CLAY COUPLE " + who + " bust=" + a.bust.path + " prims=" + a.bust.prims.length +
    " nodes=" + a.bust.nodes.length + " kept=" + keptNames.join(",") + " dropped=" + dropNames.join(",") +
    " body=" + a.body.path + " bodyPrims=" + a.body.prims.length + " bodyNodes=" + a.body.nodes.length +
    " place=" + PLACE[who].pos.join(",") + " yaw=" + PLACE[who].yaw + " scale=" + PLACE[who].scale);
}

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.56, grain: 0.055, grainScale: 16, rim: 0.42 } });

const GRADE = {
  aa: 1, exposure: 1.18, tonemap: "aces", bloom: 0.46, bloomThreshold: 0.60,
  brightness: 1.035, contrast: 1.10, saturation: 1.10, vignette: 0.22
};
const LIGHT = {
  dir: [-0.36, 0.50, 0.80], color: [1.0, 0.86, 0.70], intensity: 1.30, ambient: 0.44,
  shadow: false
};

// Deep night-teal backdrop wall (same construction as the Rena clay v6.2 scene; no bokeh orbs so
// the diagnostic seam/collar silhouette stays readable).
const WALL_MESH = hw.kit.mesh({ geom: hw.kit.primitives.sphere(1.0, 16) });
hw.kit.material({ mesh: WALL_MESH, color: [0.075, 0.105, 0.140], emissive: 0.10 });
const WALL_POS = [-1.26, 0.42, -8.25], WALL_SCALE = 6.0;

// ---- G2 hero backdrop: wide box wall that fully covers the 3/4 hero frustum (no sphere edge) ----
// Camera ray corners at the wall plane z=-2.8 span x[-3.9,1.7], y[-0.3,3.1]; the 16x10 box at
// y-center 1.6 covers x[-8,8], y[-3.4,6.6] with margin. Night-teal v6.2 palette.
const HERO_WALL_MESH = hw.kit.mesh({ geom: hw.kit.primitives.box(16.0, 10.0, 0.12) });
hw.kit.material({ mesh: HERO_WALL_MESH, color: [0.055, 0.105, 0.155], emissive: 0.10 });
const HERO_WALL_POS = [0.0, 1.6, -2.8];

// v6.2 low-saturation two-tier bokeh palette (emissive validated 0..1 by hw.kit.material).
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
// Fixed asymmetric layout: [kind, x, y, z, radius]. Warm cluster upper-left, cool cluster right,
// one coral accent; all centers/edges are inside the frame and clear of the actor silhouettes.
const HERO_BOKEH = [
  ["amberSoft", -2.559, 2.444, -1.850, 0.0785],
  ["amberHot", -1.940, 2.554, -1.550, 0.0460],
  ["cream", -2.895, 2.171, -1.950, 0.0433],
  ["amberHot", -1.603, 2.633, -1.700, 0.0318],
  ["amberSoft", -2.553, 1.776, -1.450, 0.0408],
  ["tealSoft", 0.898, 2.347, -1.750, 0.0591],
  ["tealHot", 1.193, 2.122, -1.850, 0.0447],
  ["tealSoft", 0.506, 2.496, -1.550, 0.0323],
  ["coralHot", 1.230, 1.387, -1.500, 0.0293]
];
const HERO_SPARKLES = [
  ["sparkCream", -2.321, 2.711, -1.900, 0.0103],
  ["sparkAmber", -1.814, 2.469, -1.650, 0.0089],
  ["sparkCream", -2.754, 1.952, -1.800, 0.0093],
  ["sparkCream", 1.007, 2.564, -1.850, 0.0084],
  ["sparkAmber", 1.298, 1.830, -1.700, 0.0072],
  ["sparkCream", 0.215, 2.516, -1.600, 0.0070]
];
const ORB_MESH = {};
for (const kind of Object.keys(ORB_PALETTE)) {
  const p = ORB_PALETTE[kind];
  const mesh = hw.kit.mesh({ geom: hw.kit.primitives.sphere(1.0, p.seg) });
  hw.kit.material({ mesh: mesh, color: p.color, emissive: p.emissive });
  ORB_MESH[kind] = mesh;
}
const ORB_GROUPS = [HERO_BOKEH, HERO_SPARKLES];

// ---- G2 P1 relight hero (t=6) --------------------------------------------------------------
// Chest-up crop (bottom world y ~1.15/1.17; hands/forearms below frame), head top margin ~122 px.
// Minimal backdrop wall covering the frustum at z=-2.8 including the left extreme -3.90:
// footprint x[-3.66,1.48] y[-0.07,3.02] -> wall x[-3.90,1.58] y[-0.17,3.12] = 5.48 x 3.29,
// center [-1.16, 1.475, -2.8]. Shadow ortho sphere: r=3.58 -> big 3.77 (texel 7.4 mm) vs big 10.06
// (texel 19.6 mm) for the 16x10 hero v1 wall.
// rena hair prim 4 clay_hair_copper / prim 5 clay_hair_deep only. hw.kit.draw color REPLACES the
// material base factor (u.color = d.color, not a multiply), so pass the final linear base colour =
// GLB baseColorFactor * [0.88, 1.06, 1.40] (~25% chroma toward luminance, same perceived value).
const RELIGHT_HAIR_COLOR = {
  4: [0.642805, 0.342532, 0.218297], // [0.73046076, 0.32314321, 0.15592647] * tint
  5: [0.382055, 0.165282, 0.098504]  // [0.43415365, 0.15592647, 0.07036009] * tint
};
const RELIGHT_WALL_MESH = hw.kit.mesh({ geom: hw.kit.primitives.box(5.48, 3.29, 0.12) });
hw.kit.material({ mesh: RELIGHT_WALL_MESH, color: [0.055, 0.105, 0.155], emissive: 0.10 });
const RELIGHT_WALL_POS = [-1.16, 1.475, -2.8];
const RELIGHT_SPARKLES = [
  ["sparkCream", -2.020, 2.605, -1.800, 0.0092],
  ["sparkAmber", -1.069, 2.586, -1.650, 0.0078],
  ["sparkCream", -2.322, 2.049, -1.550, 0.0080],
  ["sparkCream", 0.508, 2.362, -1.750, 0.0078],
  ["sparkAmber", 0.990, 2.213, -1.700, 0.0066],
  ["sparkCream", 0.773, 2.481, -1.600, 0.0062]
];
const RELIGHT_ORB_GROUPS = [RELIGHT_SPARKLES];
// Shadow was attempted (shadow:true, minimal wall, shadow map 1024^2 = 4,194,304 B; budget
// 68,083,024 B passed) but rejected: the only salient cast shadow was Jeongho's head shadow clipped
// by the wall's right edge as a dark blob in the lower-right corner (no readable self-shadow gain
// on the figures). Fallback per plan: shadow:false with the side-lit key/ambient/rim adjustment kept.
const LIGHT_RELIGHT = {
  dir: [-0.56, 0.44, 0.70], color: [1.0, 0.86, 0.70], intensity: 1.38, ambient: 0.36,
  shadow: false
};

// Diagnostic shots. Actors offsets are relative to the stage origin; PLACE.pos is added to the bust.
const SHOTS = [
  { name: "diag_jeongho_front_neck", actors: [{ who: "jeongho", x: 0.0, z: 0.0 }],
    pos: [0.0, 1.55, 1.30], look: [0.0, 1.53, -0.05], fov: 26 },
  { name: "diag_jeongho_34_neck", actors: [{ who: "jeongho", x: 0.0, z: 0.0 }],
    pos: [0.86, 1.60, 1.06], look: [0.0, 1.52, -0.05], fov: 26 },
  { name: "diag_rena_front_neck", actors: [{ who: "rena", x: 0.0, z: 0.0 }],
    pos: [0.0, 1.44, 1.18], look: [0.0, 1.42, -0.05], fov: 26 },
  { name: "diag_rena_34_neck", actors: [{ who: "rena", x: 0.0, z: 0.0 }],
    pos: [0.78, 1.48, 0.96], look: [0.0, 1.40, -0.05], fov: 26 },
  { name: "diag_pair_wide", actors: [{ who: "jeongho", x: -0.66, z: 0.0 }, { who: "rena", x: 0.66, z: 0.0 }],
    pos: [0.0, 1.58, 3.15], look: [0.0, 1.50, 0.0], fov: 30 },
  // G2 hero representative cut: waist-up 3/4 camera, heads clear of the top (Jeongho hair top NDC
  // y=0.804 -> ~106 px margin), crop at world y~0.97/0.98 (waist), both figures inside frame.
  // Actor yaw +0.14/-0.10 turns the pair slightly inward; camera azimuth ~14.9 deg off +Z.
  { name: "hero_pair_34", hero: true,
    actors: [{ who: "jeongho", x: -0.51, z: 0.02, yaw: 0.14 }, { who: "rena", x: 0.49, z: -0.20, yaw: -0.10 }],
    pos: [0.62, 1.86, 2.38], look: [-0.02, 1.68, -0.03], fov: 30 },
  // G2 P1 relight: chest-up 3/4 crop (bottom world y ~1.15/1.17), heads clear of the top
  // (~122 px), pair spaced -0.55/+0.53 so inner arms separate at the bottom (gap ~0.23 NDC).
  // Sparkles only (no bokeh discs), minimal backdrop wall, shadow off (tried; see LIGHT_RELIGHT),
  // cooler/less-saturated rena hair.
  { name: "hero_relight", relight: true,
    actors: [{ who: "jeongho", x: -0.55, z: 0.02, yaw: 0.14 }, { who: "rena", x: 0.53, z: -0.20, yaw: -0.10 }],
    pos: [0.531, 1.925, 2.044], look: [-0.02, 1.77, -0.03], fov: 30 }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  if (shot.relight) {
    hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.56, grain: 0.055, grainScale: 16, rim: 0.48 } });
  }
  hw.kit.light(shot.relight ? LIGHT_RELIGHT : LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  let draws = 0, orbDraws = 0;
  if (shot.hero || shot.relight) {
    const bgMesh = shot.relight ? RELIGHT_WALL_MESH : HERO_WALL_MESH;
    const bgPos = shot.relight ? RELIGHT_WALL_POS : HERO_WALL_POS;
    const orbGroups = shot.relight ? RELIGHT_ORB_GROUPS : ORB_GROUPS;
    hw.kit.draw(cv, { mesh: bgMesh, camera: cam, pos: bgPos, rot: [0, 0, 0], scale: 1.0 });
    draws++;
    for (let g = 0; g < orbGroups.length; g++) {
      const list = orbGroups[g];
      for (let i = 0; i < list.length; i++) {
        const o = list[i];
        hw.kit.draw(cv, {
          mesh: ORB_MESH[o[0]], camera: cam,
          pos: [o[1], o[2], o[3]], rot: [0, 0, 0], scale: o[4]
        });
        draws++;
        orbDraws++;
      }
    }
  } else {
    hw.kit.draw(cv, { mesh: WALL_MESH, camera: cam, pos: WALL_POS, rot: [0, 0, 0], scale: WALL_SCALE });
    draws++;
  }
  let bustDraws = 0, bodyDraws = 0;
  for (let ai = 0; ai < shot.actors.length; ai++) {
    const act = shot.actors[ai];
    const who = act.who;
    const A = ASSETS[who];
    const pl = PLACE[who];
    const yaw = act.yaw || 0.0;
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const kept = SEL[who].bustKept;
    // Rigid yaw about the actor (body) origin: rotate the PLACE offset with the same rotation so
    // the bust neck base stays on the body seam for any actor yaw.
    const bustDx = pl.pos[0] * cy + pl.pos[2] * sy;
    const bustDz = -pl.pos[0] * sy + pl.pos[2] * cy;
    for (let i = 0; i < kept.length; i++) {
      const nd = kept[i];
      const bdraw = {
        mesh: nd.mesh, camera: cam,
        pos: [act.x + bustDx, pl.pos[1], act.z + bustDz],
        rot: [0.0, pl.yaw + yaw, 0.0],
        scale: pl.scale
      };
      if (shot.relight && who === "rena") {
        const pi = primIndex(nd.name);
        if (pi === 4 || pi === 5) { bdraw.color = RELIGHT_HAIR_COLOR[pi]; }
      }
      hw.kit.draw(cv, bdraw);
      draws++;
      bustDraws++;
    }
    const posed = A.body.pose(0.0, "testpose");
    for (let i = 0; i < posed.length; i++) {
      const nd = posed[i];
      const np = nd.pos || [0, 0, 0];
      const nr = nd.rot || [0, 0, 0];
      const bodyDx = np[0] * cy + np[2] * sy;
      const bodyDz = -np[0] * sy + np[2] * cy;
      hw.kit.draw(cv, {
        mesh: nd.mesh, camera: cam,
        pos: [act.x + bodyDx, np[1], act.z + bodyDz],
        rot: [nr[0], nr[1] + yaw, nr[2]],
        scale: 1.0
      });
      draws++;
      bodyDraws++;
    }
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER FRAME t=" + t + " shot=" + shot.name + " draws=" + draws +
    " bustDraws=" + bustDraws + " bodyDraws=" + bodyDraws + " orbDraws=" + orbDraws +
    " shadow=" + ((shot.relight && LIGHT_RELIGHT.shadow) ? "on" : "off") +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
