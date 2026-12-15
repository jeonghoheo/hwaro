// Stage 9 scene: opt-in GGX PBR (4 lights + procedural hemisphere IBL), PBR BLEND sortBlend and
// MASK maskShadow. 19 frames, one probe/unit per frame; deterministic (no Math.random, no clock).
//
//   t=0  legacy       roughness grid, brdf legacy, 1 light, Stage 7 approximation reference
//   t=1  ggx_rough    roughness grid, brdf ggx, 1 light, IBL 0; 8 patches vs GGX reference
//   t=2  peak0        GGX pure-specular peak at roughness 0.102 band (black draw colour override)
//   t=3  peak1        roughness 0.349 peak
//   t=4  peak2        roughness 0.651 peak
//   t=5  peak3        roughness 1.0 peak (peaks must decrease monotonically)
//   t=6  ext2         GGX main light + 2 additional lights (sum reference)
//   t=7  ibl_up       GGX IBL only, quad tilted +0.644 Y normal (sky side)
//   t=8  ibl_down     GGX IBL only, quad tilted -0.644 Y normal (ground side)
//   t=9  ibl_off_up   IBL intensity 0 control, up tilt
//   t=10 ibl_off_down IBL intensity 0 control, down tilt (probe diff 0)
//   t=11 blend_sorted_nf  sortBlend=true, draw near then far -> far-first sorted
//   t=12 blend_sorted_fn  sortBlend=true, draw far then near -> identical PNG
//   t=13 blend_unsorted_nf sortBlend=false, near then far
//   t=14 blend_unsorted_fn sortBlend=false, far then near -> differs
//   t=15 blend_shadow_off BLEND quads over wall, shadow off
//   t=16 blend_shadow_on  same, shadow on; covered pixels unchanged, BLEND casts no shadow
//   t=17 mask_shadow_off  MASK quad over wall, shadow on, maskShadow=false -> wall lit under cutout
//   t=18 mask_shadow_on   same, maskShadow=true -> opaque half casts shadow into the cutout view
//
// Perf mode: seeds 9101 (GGX + 4 lights + IBL) and 9102 (legacy OFF) render 8 frames of the
// roughness quad scaled to fill 320x240 for the render_ms median ratio check.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.03, 0.04, 0.06, 1.0];
const CAM_POS = [0, 0, 3.2];
const FOV = 50;

function norm3(v) {
  const l = Math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
  if (l <= 1e-12) return [0, 0, 1];
  return [v[0] / l, v[1] / l, v[2] / l];
}

// ---- perf mode (seed selects GGX vs OFF; same scene and draw count) --------------------------
if (Number(seed) === 9101 || Number(seed) === 9102) {
  const ggx = Number(seed) === 9101;
  const cv = hw.canvas(W, H, CLEAR);
  const cam = hw.kit.camera({ fov: FOV, pos: CAM_POS, lookAt: [0, 0, 0] });
  const rough = hw.kit.gltf("assets/gltf_pbr9_roughness.glb");
  hw.kit.light({ dir: [0, 0, 1], color: [1, 1, 1], intensity: 1, ambient: 0.25, shadow: false });
  if (ggx) {
    hw.kit.pbr({
      brdf: "ggx",
      ibl: { intensity: 1, sky: [0.8, 0.9, 1.0], ground: [0.1, 0.08, 0.06] },
      lights: [
        { dir: [0.5, 0.3, 0.8], color: [1, 1, 1], intensity: 0.5 },
        { dir: [-0.4, 0.5, 0.7], color: [0.6, 0.8, 1], intensity: 0.5 },
        { dir: [0.2, -0.6, 0.7], color: [1, 0.7, 0.5], intensity: 0.5 }
      ],
      sortBlend: false,
      maskShadow: false
    });
  } else {
    hw.kit.pbr({
      brdf: "legacy",
      ibl: { intensity: 0, sky: [1, 1, 1], ground: [0.25, 0.25, 0.25] },
      lights: [],
      sortBlend: false,
      maskShadow: false
    });
  }
  const node = rough.nodes[0];
  for (let t = 0; t < N; t++) {
    hw.kit.tick(t);
    hw.kit.draw(cv, { mesh: node.mesh, camera: cam, pos: [0, 0, 0], rot: [0, 0, 0], scale: 3.0 });
    const info = hw.renderFramePng(cv, "frame_%04d.png");
    if (!info.ok) {
      throw new Error("perf frame " + t + " pixel self-check failed: center=" + info.center.join(","));
    }
  }
  console.log("PBR9_PERF mode=" + (ggx ? "ggx" : "off") + " frames=" + N + " w=" + W + " h=" + H);
} else {
  const cv = hw.canvas(W, H, CLEAR);
  const cam = hw.kit.camera({ fov: FOV, pos: CAM_POS, lookAt: [0, 0, 0] });
  const PPU = (H / 2.0) / (3.2 * Math.tan(Math.PI * FOV / 360.0));

  const rough = hw.kit.gltf("assets/gltf_pbr9_roughness.glb");
  const blend = hw.kit.gltf("assets/gltf_pbr9_blend2.glb");
  const mask = hw.kit.gltf("assets/gltf_pbr9_mask_shadow.glb");

  function nodeNamed(model, name) {
    for (let i = 0; i < model.nodes.length; i++) {
      const n = model.nodes[i].name;
      if (n === name || n.indexOf(name + "/") === 0) return model.nodes[i];
    }
    return model.nodes[0];
  }
  const roughNode = rough.nodes[0];
  const blendNear = nodeNamed(blend, "near");
  const blendFar = nodeNamed(blend, "far");
  const maskNode = mask.nodes[0];

  const wall = hw.kit.mesh({ geom: hw.kit.primitives.plane(4, 4) });
  const WALL_COLOR = [0.6, 0.62, 0.66];
  hw.kit.material({ mesh: wall, color: WALL_COLOR, emissive: 0 });

  const SKY = [0.8, 0.9, 1.0];
  const GROUND = [0.04, 0.06, 0.03];
  const EXT2 = [
    { dir: [0.6, 0.3, 0.7], color: [1.0, 0.6, 0.3], intensity: 0.5 },
    { dir: [-0.5, 0.4, 0.5], color: [0.3, 0.8, 1.0], intensity: 0.4 }
  ];
  const PEAK_PX = [100, 140, 180, 220];
  const PEAK_PY = 80;
  const SHADOW_LIGHT = [-0.5, 0.15, 1.0];

  const LIGHT_ONE = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 1, ambient: 0.25 };
  const LIGHT_EXT2 = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0.8, ambient: 0.1 };
  const LIGHT_NONE = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 0 };
  const LIGHT_AMB1 = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 };
  const LIGHT_SHADOW = { dir: SHADOW_LIGHT, color: [1, 1, 1], intensity: 1, ambient: 0.25 };

  const STEPS = [
    { probe: "legacy", brdf: "legacy", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_ONE, shadow: false },
    { probe: "ggx_rough", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_ONE, shadow: false },
    { probe: "peak0", peakCol: 0, brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, shadow: false },
    { probe: "peak1", peakCol: 1, brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, shadow: false },
    { probe: "peak2", peakCol: 2, brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, shadow: false },
    { probe: "peak3", peakCol: 3, brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, shadow: false },
    { probe: "ext2", brdf: "ggx", ibl: 0, lights: EXT2, sortBlend: false, maskShadow: false, light: LIGHT_EXT2, shadow: false },
    { probe: "ibl_up", brdf: "ggx", ibl: 1, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_NONE, shadow: false },
    { probe: "ibl_down", brdf: "ggx", ibl: 1, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_NONE, shadow: false },
    { probe: "ibl_off_up", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_NONE, shadow: false },
    { probe: "ibl_off_down", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_NONE, shadow: false },
    { probe: "blend_sorted_nf", brdf: "ggx", ibl: 0, lights: [], sortBlend: true, maskShadow: false, light: LIGHT_AMB1, shadow: false },
    { probe: "blend_sorted_fn", brdf: "ggx", ibl: 0, lights: [], sortBlend: true, maskShadow: false, light: LIGHT_AMB1, shadow: false },
    { probe: "blend_unsorted_nf", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_AMB1, shadow: false },
    { probe: "blend_unsorted_fn", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_AMB1, shadow: false },
    { probe: "blend_shadow_off", brdf: "ggx", ibl: 0, lights: [], sortBlend: true, maskShadow: false, light: LIGHT_SHADOW, shadow: false },
    { probe: "blend_shadow_on", brdf: "ggx", ibl: 0, lights: [], sortBlend: true, maskShadow: false, light: LIGHT_SHADOW, shadow: true },
    { probe: "mask_shadow_off", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: false, light: LIGHT_SHADOW, shadow: true },
    { probe: "mask_shadow_on", brdf: "ggx", ibl: 0, lights: [], sortBlend: false, maskShadow: true, light: LIGHT_SHADOW, shadow: true }
  ];

  function worldAtPixel(px, py) {
    return [
      (px + 0.5 - W / 2.0) / PPU,
      (H / 2.0 - (py + 0.5)) / PPU
    ];
  }

  function drawMesh(mesh, pos, rot, scale, color) {
    const o = { mesh: mesh, camera: cam, pos: pos || [0, 0, 0], rot: rot || [0, 0, 0], scale: scale === undefined ? 1 : scale };
    if (color !== undefined) o.color = color;
    hw.kit.draw(cv, o);
  }

  function drawWall() {
    drawMesh(wall, [0, 0, -0.5], [Math.PI / 2, 0, 0], 1, undefined);
  }

  function drawBlendPair(nearFirst) {
    if (nearFirst) {
      drawMesh(blendNear.mesh, blendNear.pos, blendNear.rot, blendNear.scale, undefined);
      drawMesh(blendFar.mesh, blendFar.pos, blendFar.rot, blendFar.scale, undefined);
    } else {
      drawMesh(blendFar.mesh, blendFar.pos, blendFar.rot, blendFar.scale, undefined);
      drawMesh(blendNear.mesh, blendNear.pos, blendNear.rot, blendNear.scale, undefined);
    }
  }

  for (let t = 0; t < N; t++) {
    const s = STEPS[t];
    hw.kit.tick(t);

    // frame-local light: peak frames aim the light so H = +Z at the probe pixel
    let light = s.light;
    let peakPx = 100;
    let peakPy = 80;
    let peakLdir = null;
    if (s.probe === "peak0" || s.probe === "peak1" || s.probe === "peak2" || s.probe === "peak3") {
      peakPx = PEAK_PX[s.peakCol];
      peakPy = PEAK_PY;
      const wp = worldAtPixel(peakPx, peakPy);
      peakLdir = norm3([wp[0], wp[1], 3.2]);
      light = { dir: peakLdir, color: [1, 1, 1], intensity: 1, ambient: 0 };
    }
    hw.kit.light({
      dir: light.dir,
      color: light.color,
      intensity: light.intensity,
      ambient: light.ambient,
      shadow: s.shadow
    });

    // sticky host pbr config re-pushed in full every frame (identical values log nothing)
    const pbrOpts = {
      brdf: s.brdf,
      ibl: {
        intensity: s.ibl,
        sky: t >= 7 ? SKY : [1, 1, 1],
        ground: t >= 7 ? GROUND : [0.25, 0.25, 0.25]
      },
      lights: s.lights,
      sortBlend: s.sortBlend,
      maskShadow: s.maskShadow
    };
    hw.kit.pbr(pbrOpts);
    if (t === 0) {
      // duplicate same-value call: must not emit a second PBR9_UNIFORM or mode line
      hw.kit.pbr({
        brdf: "legacy",
        ibl: { intensity: 0, sky: [1, 1, 1], ground: [0.25, 0.25, 0.25] },
        lights: [],
        sortBlend: false,
        maskShadow: false
      });
    }

    let px = 100;
    let py = 80;
    let extraLog = "";
    if (s.probe === "legacy" || s.probe === "ggx_rough" || s.probe === "ext2") {
      drawMesh(roughNode.mesh, roughNode.pos, roughNode.rot, roughNode.scale, undefined);
      px = 100; py = 80;
    } else if (s.probe === "peak0" || s.probe === "peak1" || s.probe === "peak2" || s.probe === "peak3") {
      drawMesh(roughNode.mesh, roughNode.pos, roughNode.rot, roughNode.scale, [0, 0, 0, 1]);
      px = peakPx; py = peakPy;
      extraLog = " ldir=" + peakLdir.join(",");
    } else if (s.probe === "ibl_up" || s.probe === "ibl_off_up") {
      drawMesh(roughNode.mesh, [0, 0, 0], [-0.7, 0, 0], 1, undefined);
      px = 220; py = 80;
    } else if (s.probe === "ibl_down" || s.probe === "ibl_off_down") {
      drawMesh(roughNode.mesh, [0, 0, 0], [0.7, 0, 0], 1, undefined);
      px = 220; py = 80;
    } else if (s.probe === "blend_sorted_nf") {
      drawBlendPair(true); px = 160; py = 120;
    } else if (s.probe === "blend_sorted_fn") {
      drawBlendPair(false); px = 160; py = 120;
    } else if (s.probe === "blend_unsorted_nf") {
      drawBlendPair(true); px = 160; py = 120;
    } else if (s.probe === "blend_unsorted_fn") {
      drawBlendPair(false); px = 160; py = 120;
    } else if (s.probe === "blend_shadow_off" || s.probe === "blend_shadow_on") {
      drawWall();
      drawBlendPair(true);
      px = 160; py = 120;
    } else if (s.probe === "mask_shadow_off" || s.probe === "mask_shadow_on") {
      drawWall();
      drawMesh(maskNode.mesh, maskNode.pos, maskNode.rot, maskNode.scale, undefined);
      px = 168; py = 120;
    }

    const info = hw.renderFramePng(cv, "frame_%04d.png");
    if (!info.ok) {
      throw new Error("frame " + t + " pixel self-check failed: probe=" + s.probe +
        " center=" + info.center.join(",") + " expected=" + info.expected.join(",") +
        " corner=" + info.corner.join(","));
    }
    const cfg = s.brdf + ":" + (1 + s.lights.length) + ":" + s.ibl + ":" +
      s.sortBlend + ":" + s.maskShadow;
    console.log("PBR9_FRAME t=" + t + " probe=" + s.probe + " cfg=" + cfg +
      " px=" + px + "," + py + " w=" + W + " h=" + H +
      " cam=0,0,3.2 fov=50 clear=" + CLEAR[0] + "," + CLEAR[1] + "," + CLEAR[2] + extraLog);
  }
  console.log("pbr9 scene done frames=" + N);
}
