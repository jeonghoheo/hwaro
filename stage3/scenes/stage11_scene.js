// Stage 11 main scene: 22 frames covering clay/toon/wrap/rim/grain, glTF clay (legacy + PBR),
// PBR clay shadow, clay+legacy shadow, depth outline, post+outline, SSAA+outline HDR/bloom,
// and legacy restore.
// 320x240 default in smoke_stage11.sh. Logs S11 NEG_CAUGHT (2), S11 FRAME x22; no Math.random / wall clock.
const W = params.width;
const H = params.height;
const N = hw.frames();
const CLEAR = [0.03, 0.04, 0.06, 1.0];
const cv = hw.canvas(W, H, CLEAR);

const cubeA = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cubeA, color: [0.8, 0.5, 0.3] });
const cubeCyan = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cubeCyan, color: [0.2, 0.7, 0.9] });
const sphere = hw.kit.mesh({ geom: hw.kit.primitives.sphere(0.9, 16) });
hw.kit.material({ mesh: sphere, color: [0.8, 0.8, 0.8] });
const gltfTex = hw.kit.gltf("assets/gltf_tex.glb");
const gltfPbrRough = hw.kit.gltf("assets/gltf_pbr9_roughness.glb");
const shadowPlane = hw.kit.mesh({ shape: "plane", size: 4 });
hw.kit.material({ mesh: shadowPlane, color: [0.8, 0.85, 0.9] });
const shadowCube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: shadowCube, color: [0.9, 0.5, 0.3] });

const L_REF = { dir: [0.4, 0.5, 0.8], color: [1, 1, 1], intensity: 1, ambient: 0.25 };
const L_TOON = { dir: [0.3, 0.4, 0.85], color: [1, 1, 1], intensity: 1, ambient: 0.25 };
const L_WRAP = { dir: [0.8660254, 0, 0.5], color: [1, 1, 1], intensity: 1, ambient: 0.25 };
const L_GRAIN = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 1, ambient: 0.25 };
const L_FLAT = { dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 };
const L_SHADOW = { dir: [0.4, 0.6, 0.8], color: [1, 1, 1], intensity: 1, ambient: 0.25 };
const OUTLINE_RED = { width: 1, color: [1, 0, 0], threshold: 0.08 };

function drawGltf(cam, model) {
  const m = model || gltfTex;
  for (let i = 0; i < m.nodes.length; i++) {
    const n = m.nodes[i];
    hw.kit.draw(cv, { mesh: n.mesh, camera: cam, pos: n.pos, rot: n.rot, scale: n.scale });
  }
}

for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  let probe = "";
  if (t === 0) {
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeA, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "legacy_ref";
  } else if (t === 1) {
    try {
      hw.kit.clay({ toon: 5 });
      console.log("S11 NEG_CAUGHT no which=clay");
    } catch (e) {
      console.log("S11 NEG_CAUGHT yes which=clay");
    }
    try {
      hw.kit.postFX(cv, { aa: 3.5 });
      console.log("S11 NEG_CAUGHT no which=postFX");
    } catch (e) {
      console.log("S11 NEG_CAUGHT yes which=postFX");
    }
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeA, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "clay_reset_same";
  } else if (t === 2) {
    hw.kit.clay({ toon: { bands: 3, softness: 0.02 }, clay: false });
    hw.kit.light(L_TOON);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.5], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: sphere, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "toon_sphere";
  } else if (t === 3) {
    hw.kit.clay({ toon: false, clay: { wrap: 0.5, grain: 0, rim: 0, grainScale: 9 } });
    hw.kit.light(L_WRAP);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeA, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "clay_wrap";
  } else if (t === 4) {
    hw.kit.clay({ toon: false, clay: { wrap: 0, grain: 0, rim: 0 } });
    hw.kit.light(L_TOON);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.5], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: sphere, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "clay_norim";
  } else if (t === 5) {
    hw.kit.clay({ toon: false, clay: { wrap: 0, grain: 0, rim: 0.6 } });
    hw.kit.light(L_TOON);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.5], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: sphere, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "clay_rim";
  } else if (t === 6) {
    hw.kit.clay({ toon: false, clay: { grain: 0.6, grainScale: 10, wrap: 0, rim: 0 } });
    hw.kit.light(L_GRAIN);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeA, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "clay_grain";
  } else if (t === 7) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    drawGltf(cam);
    probe = "clay_tex_off";
  } else if (t === 8) {
    hw.kit.clay({ toon: { bands: 3, softness: 0.1 }, clay: { wrap: 0.35, grain: 0.25, grainScale: 9, rim: 0.15 } });
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    drawGltf(cam);
    probe = "clay_tex_on";
  } else if (t === 9) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, {});
    hw.kit.light(L_FLAT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeCyan, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "outline_off";
  } else if (t === 10) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, { outline: { width: 1, color: [1, 0, 0], threshold: 0.08 } });
    hw.kit.light(L_FLAT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeCyan, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "outline_on";
  } else if (t === 11) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, { outline: { width: 2, color: [1, 0, 0], threshold: 0.08 } });
    hw.kit.light(L_FLAT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeCyan, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "outline_w2";
  } else if (t === 12) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, {
      vignette: 0, brightness: 0.5, contrast: 1, saturation: 1,
      exposure: 1.2, tonemap: "reinhard", bloom: 0, bloomThreshold: 1.0,
      outline: { width: 1, color: [1, 0, 0], threshold: 0.08 }
    });
    hw.kit.light(L_FLAT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeCyan, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "outline_postfx";
  } else if (t === 13) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, {
      vignette: 0, brightness: 1, contrast: 1, saturation: 1,
      aa: 2, exposure: 1.1, tonemap: "reinhard", bloom: 0.0, bloomThreshold: 1.0,
      outline: { width: 1, color: [1, 0, 0], threshold: 0.08 }
    });
    hw.kit.light(L_FLAT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeCyan, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "aa2_outline_hdr";
  } else if (t === 14) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, {
      vignette: 0, brightness: 1, contrast: 1, saturation: 1,
      aa: 2, exposure: 1.0, tonemap: "none", bloom: 0.5, bloomThreshold: 0.3,
      outline: { width: 1, color: [1, 0, 0], threshold: 0.08 }
    });
    hw.kit.light(L_FLAT);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeCyan, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "aa2_outline_bloom";
  } else if (t === 15) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.postFX(cv, {});
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: cubeA, camera: cam, pos: [0, 0, 0], scale: 1 });
    probe = "restore_legacy";
  } else if (t === 16) {
    hw.kit.clay({ toon: false, clay: false });
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    drawGltf(cam, gltfPbrRough);
    probe = "clay_pbr_off";
  } else if (t === 17) {
    hw.kit.clay({ toon: false, clay: { wrap: 0.35, grain: 0, rim: 0.15, grainScale: 9 } });
    hw.kit.light(L_REF);
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    drawGltf(cam, gltfPbrRough);
    probe = "clay_pbr_on";
  } else if (t === 18) {
    hw.kit.clay({ toon: false, clay: { wrap: 0, grain: 0, rim: 0 } });
    hw.kit.light(Object.assign({ shadow: false }, L_SHADOW));
    const cam = hw.kit.camera({ fov: 50, pos: [0, 1.2, 4], lookAt: [0, 0.3, 0] });
    hw.kit.draw(cv, { mesh: shadowPlane, camera: cam, pos: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: shadowCube, camera: cam, pos: [0, 0.7, 0] });
    probe = "clay_shadow_off";
  } else if (t === 19) {
    hw.kit.clay({ toon: false, clay: { wrap: 0, grain: 0, rim: 0 } });
    hw.kit.light(Object.assign({ shadow: true }, L_SHADOW));
    const cam = hw.kit.camera({ fov: 50, pos: [0, 1.2, 4], lookAt: [0, 0.3, 0] });
    hw.kit.draw(cv, { mesh: shadowPlane, camera: cam, pos: [0, 0, 0] });
    hw.kit.draw(cv, { mesh: shadowCube, camera: cam, pos: [0, 0.7, 0] });
    probe = "clay_shadow_on";
  } else if (t === 20) {
    hw.kit.clay({ toon: false, clay: { wrap: 0.35, grain: 0, rim: 0.15 } });
    hw.kit.light(Object.assign({ shadow: false }, L_REF));
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    drawGltf(cam, gltfPbrRough);
    probe = "clay_pbr_shadow_off";
  } else if (t === 21) {
    hw.kit.clay({ toon: false, clay: { wrap: 0.35, grain: 0, rim: 0.15 } });
    hw.kit.light(Object.assign({ shadow: true }, L_REF));
    const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
    drawGltf(cam, gltfPbrRough);
    probe = "clay_pbr_shadow_on";
  } else {
    throw new Error("stage11 scene: unknown frame " + t);
  }
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) {
    throw new Error("frame " + t + " pixel self-check failed: center=" + info.center.join(",") +
      " expected=" + info.expected.join(",") + " corner=" + info.corner.join(","));
  }
  console.log("S11 FRAME t=" + t + " probe=" + probe + " center=" + info.center.join(",") +
    " corner=" + info.corner.join(","));
}
console.log("stage11 scene done frames=" + N);
