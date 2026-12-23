// Teaser clay couple P2 r3 preview scene (2026-12-22; user-approved B-plan exception round 1 — ear-only target).
// Copy of teaser_clay_p2_preview.js (r2 scene untouched) with r3 GLB paths only; cameras, lights, grade, PLACE,
// KEEP lists and shots are byte-identical to r2. r1/r2 assets/artifacts preserved.
// Kit-only, deterministic (no RNG / wall-clock calls). Loads 4 GLBs at once:
//   assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb (P2 r3 single mesh, 24 prims, shared 2 textures)
//   assets/teaser/clay_p2/r3/rena/rena_clay.glb        (P2 r3 single mesh, 25 prims, shared 2 textures)
//   assets/teaser/body/jeongho_body.glb                (body B1, rest pose)
//   assets/teaser/body/lena_body.glb                   (body B1, rest pose)
// 4 gate cuts per character = BUST ONLY (no B1; all prims incl. collar + outfit_rest so the shoulder
// silhouette is judged on the bust's own clothing): front face close-up, 3/4 face close-up, side
// profile, front half-body. Frame 8 is the extra B1 assembly seam diagnostic (not a gate cut): bust
// prims kept = head/face/ears/neck/eyes/lids/brow/lips/freckles/hair/collar (outfit_rest + outfit_button
// dropped) over body B1.
// PLACE re-derived in tools/measure_clay_p2.mjs (P2 r3 neck base ring center (0, 0.545, -0.005) and
// body build_meta seam): jeongho [0, 0.93110, -0.09419], rena [0, 0.79089, -0.08821] (scale 1, yaw 0).
// Existing scenes/smokes/assets are untouched.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.030, 0.045, 0.070, 1.0];
const cv = hw.canvas(W, H, CLEAR);

const PLACE = {
  jeongho: { pos: [0.0, 0.9311, -0.09419], yaw: 0.0, scale: 1.0 },
  rena: { pos: [0.0, 0.79089, -0.08821], yaw: 0.0, scale: 1.0 }
};
// Assembly seam cut keeps every bust prim except outfit_rest / outfit_button (B1 supplies the torso).
// jeongho: prim 22 outfit_rest, 23 outfit_button dropped; rena: prim 23 outfit_rest, 24 outfit_button dropped.
const KEEP_ASSEMBLY = {
  jeongho: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
  rena: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]
};

const BUST = {
  jeongho: hw.kit.gltf("assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb"),
  rena: hw.kit.gltf("assets/teaser/clay_p2/r3/rena/rena_clay.glb")
};
const BODY = {
  jeongho: hw.kit.gltf("assets/teaser/body/jeongho_body.glb"),
  rena: hw.kit.gltf("assets/teaser/body/lena_body.glb")
};

function primIndex(nodeName) {
  const k = nodeName.lastIndexOf("/");
  return k < 0 ? -1 : parseInt(nodeName.slice(k + 1), 10);
}
function selectNodes(model, keep) {
  const kept = [], dropped = [];
  for (let i = 0; i < model.nodes.length; i++) {
    const nd = model.nodes[i];
    const pi = primIndex(nd.name);
    if (keep.indexOf(pi) >= 0) kept.push(nd); else dropped.push(nd);
  }
  return { kept: kept, dropped: dropped };
}
const SEL = {};
for (const who of Object.keys(BUST)) {
  const s = selectNodes(BUST[who], KEEP_ASSEMBLY[who]);
  SEL[who] = s;
  const kn = [], dn = [];
  for (let i = 0; i < s.kept.length; i++) kn.push(s.kept[i].name);
  for (let i = 0; i < s.dropped.length; i++) dn.push(s.dropped[i].name);
  console.log("TEASER P2 LOAD " + who + " path=" + BUST[who].path + " bytes=" + BUST[who].bytes +
    " prims=" + BUST[who].prims.length + " nodes=" + BUST[who].nodes.length +
    " body=" + BODY[who].path + " bodyPrims=" + BODY[who].prims.length + " bodyNodes=" + BODY[who].nodes.length +
    " place=" + PLACE[who].pos.join(",") + " assemblyKept=" + kn.join(",") + " assemblyDropped=" + dn.join(","));
}

hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.56, grain: 0.055, grainScale: 16, rim: 0.42 } });
const GRADE = {
  aa: 1, exposure: 1.18, tonemap: "aces", bloom: 0.46, bloomThreshold: 0.60,
  brightness: 1.035, contrast: 1.10, saturation: 1.10, vignette: 0.22
};
const LIGHT = {
  dir: [-0.36, 0.50, 0.80], color: [1.0, 0.86, 0.70], intensity: 1.30, ambient: 0.44, shadow: false
};

// Night-teal backdrop box, positioned opposite the camera behind the subject for every cut.
const WALL_MESH = hw.kit.mesh({ geom: hw.kit.primitives.box(8.0, 6.0, 0.12) });
hw.kit.material({ mesh: WALL_MESH, color: [0.055, 0.105, 0.155], emissive: 0.10 });
const PAIR_WALL_MESH = hw.kit.mesh({ geom: hw.kit.primitives.box(5.48, 3.29, 0.12) });
hw.kit.material({ mesh: PAIR_WALL_MESH, color: [0.055, 0.105, 0.155], emissive: 0.10 });

// Fixed preview cuts (1920x1080, fov 26 vertical, same light/grade/clay for every cut).
const SHOTS = [
  { name: "jeongho_front", who: "jeongho", cut: "front",
    pos: [0.0, 0.985, 1.69], look: [0.0, 0.97, 0.0], fov: 26 },
  { name: "jeongho_34", who: "jeongho", cut: "34",
    pos: [0.845, 0.985, 1.464], look: [0.0, 0.97, 0.0], fov: 26 },
  { name: "jeongho_side", who: "jeongho", cut: "side",
    pos: [1.69, 0.985, 0.0], look: [0.0, 0.97, 0.0], fov: 26 },
  { name: "jeongho_half", who: "jeongho", cut: "half",
    pos: [0.0, 0.70, 2.90], look: [0.0, 0.68, 0.0], fov: 26 },
  { name: "rena_front", who: "rena", cut: "front",
    pos: [0.0, 0.94, 1.56], look: [0.0, 0.94, 0.0], fov: 26 },
  { name: "rena_34", who: "rena", cut: "34",
    pos: [0.78, 0.94, 1.351], look: [0.0, 0.94, 0.0], fov: 26 },
  { name: "rena_side", who: "rena", cut: "side",
    pos: [1.56, 0.94, 0.0], look: [0.0, 0.94, 0.0], fov: 26 },
  { name: "rena_half", who: "rena", cut: "half",
    pos: [0.0, 0.64, 2.82], look: [0.0, 0.62, 0.0], fov: 26 },
  // Extra B1 assembly seam cut (not a gate cut): same framing as the couple hero_relight recut.
  { name: "assembly_pair", who: "pair", cut: "assembly",
    actors: [{ who: "jeongho", x: -0.55, z: 0.02, yaw: 0.14 }, { who: "rena", x: 0.53, z: -0.20, yaw: -0.10 }],
    pos: [0.531, 1.925, 2.044], look: [-0.02, 1.77, -0.03], fov: 30 }
];

for (let t = 0; t < N; t++) {
  const shot = SHOTS[t % SHOTS.length];
  hw.kit.tick(t);
  hw.kit.light(LIGHT);
  hw.kit.postFX(cv, GRADE);
  const cam = hw.kit.camera({ fov: shot.fov, pos: shot.pos, lookAt: shot.look });
  let draws = 0, bustDraws = 0, bodyDraws = 0;
  if (shot.cut === "assembly") {
    hw.kit.draw(cv, { mesh: PAIR_WALL_MESH, camera: cam, pos: [-1.16, 1.475, -2.8], rot: [0, 0, 0], scale: 1.0 });
    draws++;
    for (let ai = 0; ai < shot.actors.length; ai++) {
      const act = shot.actors[ai];
      const who = act.who;
      const pl = PLACE[who];
      const yaw = act.yaw || 0.0;
      const cy = Math.cos(yaw), sy = Math.sin(yaw);
      const kept = SEL[who].kept;
      const bustDx = pl.pos[0] * cy + pl.pos[2] * sy;
      const bustDz = -pl.pos[0] * sy + pl.pos[2] * cy;
      for (let i = 0; i < kept.length; i++) {
        const nd = kept[i];
        hw.kit.draw(cv, {
          mesh: nd.mesh, camera: cam,
          pos: [act.x + bustDx, pl.pos[1], act.z + bustDz],
          rot: [0.0, pl.yaw + yaw, 0.0], scale: pl.scale
        });
        draws++; bustDraws++;
      }
      const posed = BODY[who].pose(0.0, "testpose");
      for (let i = 0; i < posed.length; i++) {
        const nd = posed[i];
        const np = nd.pos || [0, 0, 0];
        const nr = nd.rot || [0, 0, 0];
        const bodyDx = np[0] * cy + np[2] * sy;
        const bodyDz = -np[0] * sy + np[2] * cy;
        hw.kit.draw(cv, {
          mesh: nd.mesh, camera: cam,
          pos: [act.x + bodyDx, np[1], act.z + bodyDz],
          rot: [nr[0], nr[1] + yaw, nr[2]], scale: 1.0
        });
        draws++; bodyDraws++;
      }
    }
  } else {
    const az = Math.atan2(shot.pos[0], shot.pos[2]);
    hw.kit.draw(cv, {
      mesh: WALL_MESH, camera: cam,
      pos: [-Math.sin(az) * 2.0, 1.0, -Math.cos(az) * 2.0], rot: [0, az, 0], scale: 1.0
    });
    draws++;
    const model = BUST[shot.who];
    for (let i = 0; i < model.nodes.length; i++) {
      const nd = model.nodes[i];
      hw.kit.draw(cv, { mesh: nd.mesh, camera: cam, pos: [0.0, 0.0, 0.0], rot: [0.0, 0.0, 0.0], scale: 1.0 });
      draws++; bustDraws++;
    }
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("TEASER P2 FRAME t=" + t + " shot=" + shot.name + " cut=" + shot.cut + " draws=" + draws +
    " bustDraws=" + bustDraws + " bodyDraws=" + bodyDraws +
    " center=" + info.center.join(",") + " corner=" + info.corner.join(","));
}
