# stage3 — kit layer (Stage 3, first unit)

Stage 2 (untouched) gives a warm daemon + MP4 pipeline that only draws NDC triangles. Stage 3 adds
the minimum an agent needs to build a real 3D scene: a depth buffer, MVP matrices, one directional
lambert light, and the `hw.kit.*` layer in Psychoscript.

## Run it

    bash stage3/smoke.sh      # build -> daemon -> kit scene -> 120-frame MP4 -> pixel checks
    bash stage3/smoke_gltf.sh # the same, for the glb scene: model load -> coverage -> 2-render md5
    bash stage3/smoke_scenefinish.sh # Stage 5: specular / HDR finish / shadows (20 frames) -> SCENEFINISH SMOKE OK
    bash stage3/smoke_gltfext.sh # Stage 6: glTF embedded textures / samplers / node animation (17 frames) -> GLTFEXT SMOKE OK
    bash stage3/smoke_gltfhard.sh # Stage 6 hardening: external Khronos glTF / mipmap render (5 frames) -> GLTFHARD SMOKE OK
    bash stage3/tear/run.sh   # 7 deterministic contracts on child daemons -> TEAR CONTRACT OK (7)

## Daemon concurrency (unit ②/S4-C)

One daemon per root, and a live socket is never stolen:

- **Live socket:** before unlinking anything the daemon probes the socket with `UnixStream::connect`.
  A socket that answers belongs to a running daemon, so the newcomer logs
  `SOCKET IN USE <path> (pid=N) — refusing to start` and exits 2, leaving the file (and the owner) alone.
  Only a refused/dead socket is reclaimed (`stale socket removed`).
- **Root lock:** `root/run/hwaro.lock` holds the daemon pid; a second `daemon` on the same root (any
  socket) logs `ROOT IN USE <root> (pid=N) — refusing to start` and exits 2. A pid that fails
  `kill -0` is stale and is taken over. `mcp` never takes the lock (it is a client, and its auto-spawn
  path must stay open), and normal shutdown removes the lock.
- **Two daemons:** different roots + different sockets run side by side; the same script+seed renders
  the same frame md5 as a serial reference. Covered by the `concurrency` tear contract.

## kit API (injected as Psychoscript globals)

- `hw.kit.camera({fov, near, far, pos, lookAt, up})` — host op. Perspective + view matrix, returns a camera id.
- `hw.kit.mesh({shape: "cube"|"plane", size})` — host op. Geometry -> vertex/index buffers, returns a mesh id.
- `hw.kit.material({mesh, color, emissive, texture, detail})` — host op. Base colour + emissive on a mesh; a later call replaces it. `texture` is a `hw.kit.texture` id, and the opt-in `detail` id is sampled at uv*2 (repeat) and multiplied into the base colour.
- `hw.kit.texture(path | {path}, {mip, srgb})` — host op. Both options default off: `{mip: true}` builds the full mip chain (trilinear, budget charged for the whole chain) and `{srgb: true}` uploads as `Rgba8UnormSrgb` instead of `Rgba8Unorm`. They combine: `{mip, srgb}` builds the chain through the sRGB blit pipeline so every level stays `Rgba8UnormSrgb` (linear-light filtering), and an sRGB base can take a unorm `detail`.
- `hw.kit.draw(canvas, {mesh, camera, pos, rot, scale, color})` — host op. One draw call; `color` overrides the material for that draw.
- `hw.kit.gltf(path)` — host op `hw.loadGlb` + **JS prelude**. Reads one `.glb` (path relative to the stage3 root; absolute paths and `..` are refused) into one mesh per primitive, applies each primitive's `baseColorFactor`/`baseColorTexture` through `hw.kit.material`, and returns `{path, bytes, generator, prims, nodes, animations, duration, pose}`. Every node carries `{name, mesh, pos, rot, scale, color, texture}` (texture id 0 = none); `animations` is `[{name, duration}]`; `pose(time, animation?)` samples an animation (seconds, index or name; static files ignore time) and returns the posed node list.
- `hw.kit.tween(target, {from, to, dur, ease, loop})` — **JS prelude**. Pure interpolation of numeric fields; `loop: false|true|"pingpong"`; `dur` in frames.
- `hw.kit.tick(t)` — **JS prelude**. Advances every tween to frame `t`.
- `hw.kit.eases` — **JS prelude**. The 12 easing names.

Easings (12): `linear, quadIn, quadOut, quadInOut, cubicIn, cubicOut, cubicInOut, inSine, outSine,
inOutSine, outBack, inOutBack`. No GSAP code; only the API shape is GSAP-inspired.

Frame contract: `hw.canvas` / `hw.renderFramePng` stay the frame API. Kit draws are per-frame — the
engine consumes them when a frame is rendered.

## glTF subset (`.glb` only)

`src/glb.rs` is a hand-written container reader (12-byte header + JSON chunk + BIN chunk) on top of
`serde_json`; no new dependency. Supported: `meshes` `POSITION` (required) + `NORMAL` (optional —
flat normals are synthesised when absent) + `TEXCOORD_0`, `indices` as u8/u16/u32 (absent =
sequential), primitive mode `TRIANGLES`, node `translation`/`rotation` quaternion/`scale` or a 4x4
`matrix`, scene 0 traversal, material `baseColorFactor` + `baseColorTexture` (embedded PNG only,
`bufferView` + `image/png`, including indexed palette PNGs; sRGB upload), glTF sampler enum mapping (wrap Clamp/Mirror/Repeat,
mag/min Nearest/Linear, `*Mipmap*` builds the full mip chain), and node animations (`translation`,
`rotation`, `scale`; `LINEAR`/`STEP`/`CUBICSPLINE`; quaternion slerp shortest path).

Two internal modes: files without `animations` keep the Stage 3 flatten path (node scale baked
into the geometry, node rotation converted to the engine's `rot` Euler triple `Ry*Rx*Rz`, one mesh
cached per primitive+transform); files with `animations` keep the node hierarchy and local TRS,
upload each primitive once unscaled, and `pose(t, anim)` composes parent*local, decomposes to
`(pos, rot, scale)`, and requires a uniform world scale (non-uniform/zero/mirrored animated scale is
an explicit error). Refused with an explicit error: skins, animation `weights`/morph targets,
cameras, extensions, sparse accessors, external buffers/images (`uri`), JPEG/WebP images,
normal/occlusion/emissive/metallicRoughness textures, non-zero emissiveFactor, non-OPAQUE
alphaMode, non-triangle modes, mirrored transforms. `metallicFactor`/`roughnessFactor` are ignored
(no PBR shading).

`assets/Box.glb` — Khronos glTF-Sample-Assets `Box`, © 2017 Cesium, CC BY 4.0; the Stage 6
authored fixtures `assets/gltf_{tex,wrap,anim,anim_tex}.glb` come from
`tools/make_gltf_fixtures.py` (see `assets/README.md`). The hardening adds the unchanged Khronos
samples `assets/BoxTextured.glb` and `assets/BoxAnimated.glb` (same source/licence) for
`smoke_gltfhard.sh`; `scenes/gltf_scene.js` draws Box.glb, `scenes/gltfext_scene.js` drives the
Stage 6 smoke, and `scenes/gltfhard_scene.js` drives the hardening smoke.

## Engine choices

- **Matrices: written here, no dependency.** `m4_perspective` (WebGPU depth range 0..1),
  `m4_look_at`, `m4_model`, `m4_mul` in `src/engine.rs`; no glam — about 90 lines instead of another
  dependency, and the daemon stays at wgpu + png + serde.
- **Depth:** one `Depth32Float` texture per canvas, `LessEqual`, cleared to 1.0 before the 2D pass
  (2D runs with depth off). `DepthChannel::Second` packing keeps it inside the same 64MB cap.
- **Light:** `lambert = base * (ambient + (1-ambient) * max(dot(n, lightDir), 0))` with
  `ambient = 0.25`, plus `emissive`. Cube normals are face normals (flat shading).
- **Pixel self-check:** the host re-traces the centre ray of every frame against the same cube/plane
  the shader drew (`expected_center`) and compares it with the readback — a face hit strictly
  (tol 4/255); a hit near a face edge is an ambiguous pixel, so only "the centre is not background"
  is required there. The background corner is always compared with the clear colour (tol 2/255).
  The smoke decodes two PNGs independently and repeats both comparisons.

## Measured (Apple M1, Metal)

- cold build (all deps, release): ~72 s; incremental: ~0.2 s
- 120 frames render: ~0.16 s; ffmpeg encode: ~0.09 s; whole smoke: ~2 s
- MP4: 62,990 bytes, h264, 120 frames @24fps, 320x240

## Scene

`scenes/kit_scene.js` — orbiting camera (pingpong tween), spinning cube whose colour is tweened
through a cosine palette, floor plane. Zero raw geometry calls: `grep -c "hw.tri"` = 0 and
`grep -c "hw.reset"` = 0.

## Primitives + postFX (unit D)

- **Primitives (pure JS):** `hw.kit.primitives.box(w,h,d)`, `.sphere(r,seg=16)`, `.plane(w,h)` build
  `{pos,nrm,idx}` triangle arrays in the prelude; `hw.kit.mesh({ geom })` uploads them through the
  mesh path (`__hw.geometry`). Segment defaults are fixed, so the arrays are deterministic.
- **postFX (2-pass):** `hw.kit.postFX(canvas, { vignette, brightness, contrast, saturation })` sets
  per-canvas grading state; the host renders the scene into an offscreen texture and a fullscreen
  pass samples it (`__hw.postFX` sets the state). Saturation 0 = greyscale, vignette 0 = none.
  A canvas still at the identity grade `[0,1,1,1]` takes the original single pass (no-op path),
  so existing scenes are structurally preserved — but no byte baseline was captured, so
  byte-identity is **unverified**; regression smokes (kit, glTF, tear) pass.
- **Demo:** `scenes/postfx_scene.js` — kit-only sphere/box/plane with the grade, camera and prop
  spin tweened; `smoke_postfx.sh` verifies vignette falloff, greyscale spread 0, brightness gain,
  mp4 + 120/120 frame md5 determinism, artifacts kept in `artifacts/postfx/`.

## Texture + light (unit G)

- **Texture:** `hw.kit.texture(path | {path})` decodes one PNG through `__hw.texture` (the `png`
  crate already in the dependency list) and returns a texture id; `hw.kit.material({ mesh, color,
  texture })` binds it, so the fragment stage multiplies the sampled texel into the base colour.
  No path at all gives a built-in procedural 8x8 checker (64x64, grey 235/58), so a scene can show
  a texture without shipping a file. Kit primitives produce uvs; glTF primitives carry none, so
  `texture:` on a glb mesh is refused instead of guessed.
  Path rule is the loader's, unchanged: relative to the stage3 root, no `.`/`..`/absolute
  components, must end `.png`, canonicalised and re-checked with `starts_with(root)`, then read.
  Every upload counts against the same 64 MB `TEXTURE_CAP_BYTES` budget as the canvases.
- **Light:** `hw.kit.light({ dir, color, intensity, ambient })` sets the one scene-wide directional
  light (`__hw.light`). Lambert is `ambient + (1-ambient)*max(dot(n,L),0)*intensity`, and the
  light's `color` tints the diffuse term and the ambient floor; `intensity` scales the diffuse
  term only, so `intensity: 0` leaves an ambient-lit surface instead of a black one. The call
  returns its state object as plain JS (`{dir, color, intensity, ambient}`), which
  `hw.kit.tween` can drive and which a scene re-pushes each frame with `hw.kit.light(state)`.
  Ranges: `intensity` 0..8, `ambient` 0..1, `dir` must be non-zero.
- **No-effect invariant:** a scene that never calls either op keeps `dir = (-0.35,0.80,0.50)`,
  `color = (1,1,1)`, `intensity = 1`, `ambient = 0.25`, i.e. exactly the previous fixed constants
  (multiplying by 1.0 is exact), the uniform only grows 160 -> 176 bytes, and the textured pipeline
  is a separate entry point picked per draw — so existing scenes keep their shading and path. The
  kit/glTF/postFX/tear regressions below are the evidence.
- **Self-check:** the engine's analytic centre probe uses the scene light and, for a textured draw,
  falls back to coverage-only (a filtered PNG cannot be reproduced analytically) rather than
  pretending to an exact colour.
- **Demo:** `scenes/texlight_scene.js` — one textured cube, camera fixed, `intensity` tweened
  1 -> 0 over 12 frames with the ambient floor held at 0.15. `smoke_texlight.sh` decodes frames 0
  and 12 and requires: band mean luminance 102.3 -> 20.5 (4.99x), band p90-p10 125.1 (the checker is
  really sampled) and 25.0 with the light off, background corner equal to the clear colour, decoded
  centre == engine readback, 24/24 frame PNG md5 equal across two renders, mp4 md5 equal, the
  built-in checker renders with no file (p90-p10 164.0), and `../stage2/...`, `/etc/...`,
  `assets/does_not_exist.png` all refused before the file is opened. Output is kept in
  `artifacts/texlight/pass1|pass2`.
## Scene finish (Stage 5, all opt-in)

Plan: `docs/design/stage5-plan.md`. Every addition keeps the pre-Stage-5 path bit for bit when the
new fields are omitted; `regress.sh` (`BASELINE OK (4)`) is the no-effect gate, and
`smoke_scenefinish.sh` exercises 20 frames (S5-A t0-3, S5-B t4-12, S5-C t13-19) with two identical
renders and independent pixel assertions.

- **S5-A specular** — `hw.kit.material({..., specular, shininess})`: Blinn-Phong highlight
  `light.rgb * ((1-ambient) * specular * pow(max(dot(N, normalize(L+V)),0), shininess) * intensity)`,
  `specular` default 0 (off = exact old path), 0..=4; `shininess` default 32, 1..=256. Uniform grows
  176 -> 208 B (`eye`, `spec`). Pipeline variants stay 3 (uniform branch); `expected_center` mirrors
  the term on untextured draws. Measured: peak 91.7 -> 236.0, dark patch delta 0.00, light move shifts
  peak (145,90) -> (123,110); `specular:0` frame md5 == omitted frame.
- **S5-B HDR postFX v2** — `hw.kit.postFX(cv, {..., exposure, tonemap, bloom, bloomThreshold})`,
  all default off (`exposure 1`, `tonemap "none"`, `bloom 0`, `bloomThreshold 1.0`) keep the legacy
  8-bit path. Any non-default uses an Rgba16Float scene target (copies of the 2D/3D pipelines) and a
  composite pass: scene RGB -> + bloom -> * exposure -> Reinhard `c/(1+c)` or ACES Narkowicz fit ->
  existing brightness/contrast/saturation/vignette. Bloom = bright(x)=max(x-threshold,0) at half res,
  7-tap separable Gaussian H pass + V in composite (clamp-to-edge). Measured: exposure 102 -> 204,
  Reinhard(4)=204 vs none 255, ACES(4)=248, bloom halo 5.6 -> 68.3 with the corner unchanged.
  `bloom>0` frames waive the analytic centre probe (logged `POSTFX_HDR_WAIVER`); pixel checks live in
  the smoke. Budget charges HDR `w*h*8` + bloom half-res `ceil(w/2)*ceil(h/2)*8` once per canvas;
  `POSTFX_HDR` is logged once per settings change.
- **S5-C shadows** — `hw.kit.light({..., shadow})`: omitted/`false` off; `true` or
  `{on, strength (0..=1, default 1), bias (0..=0.05, default 0.002)}` on; state round-trips through
  `hw.kit.light(L)`. A 1024x1024 Depth32Float map (comparison sampler, LessEqual) is fitted to the
  frame's draw AABB with an orthographic light view (R = max(0.5, r*1.05+0.01), near 0.01, far
  2R+2, WebGPU depth 0..1), filled by a depth-only pass before colour, and sampled by 3x3 PCF
  (`textureSampleCompareLevel`, +/-1/1024). Six new shadow pipelines (plain/tex/detail x Rgba8/
  Rgba16Float); unshadowed pipelines untouched. `vis = 1 - strength*(1-pcf)` scales diffuse and
  specular only; ambient/emissive stay. Budget: 4,194,304 B charged once per job on the first frame
  that actually runs the depth pass (`shadow on && draws nonempty`). Shadow frames relax the centre
  probe to coverage (`SHADOW_WAIVER`); `SHADOW` log once per settings change. Measured:
  k_lit=0.8493 -> (130,134,143), k_sh=0.25 -> (38,40,42), 1116 interior pixels all match, lit floor
  max delta 0, strength 0.5 -> (84,87,93), light move centroid 183.4 -> 123.4.
- **Combination** — t19 runs specular + shadow + Reinhard + bloom together. Not supported/unchanged
  by design: glTF material extensions, multiple lights/shadows, CSM, IBL/SSAO/DOF, cube maps,
  compressed textures.

## glTF materials, embedded textures, node animation (Stage 6)

Plan: `docs/design/stage6-plan.md`. Files with `animations` absent keep the old flatten/bake path
bit for bit (`Box.glb` and `BASELINE OK (4)` are the gate); static textured files reuse the existing
textured pipeline. No new dependency; fixtures are authored by `tools/make_gltf_fixtures.py`
(python3 stdlib only, deterministic).

- **S6-A materials/textures** — `pbrMetallicRoughness.baseColorFactor` (RGBA) and
  `baseColorTexture`: embedded PNG only (`bufferView` + `mimeType: image/png`; `uri`/JPEG rejected),
  decoded by the existing `decode_png`, uploaded `Rgba8UnormSrgb` (hardware sRGB decode), full mip
  chain when the glTF sampler uses a `*Mipmap*` minFilter. Sampler enums map 1:1 to wgpu wrap/filter;
  `TEXCOORD_0` (FLOAT or normalized u8/u16 VEC2) goes to vertex buffer slot 1. Identical
  `(image, sampler)` pairs upload once per load (shared across nodes/materials); budget checks and
  charges the whole chain once (`texture_budget_exceeded` on overflow). Host log:
  `TEXTURE label=<path>#image<i> mip_levels=... format=Rgba8UnormSrgb bytes=... level0=...` per upload
  and one `GLTF path=... images=... textures=... animations=... duration=...` summary per load.
- **S6-B animation** — glTF `animations` channels targeting node `translation`/`rotation`/`scale`
  with `LINEAR`/`STEP`/`CUBICSPLINE`, quaternion shortest-path slerp, time clamped to the key
  range. Node hierarchy is composed per pose (parent*local) and decomposed to the engine's draw
  transform; animated world scale must be uniform. JS API: `const m = hw.kit.gltf(path)` exposes
  `animations: [{name, duration}]`, `duration`, and `m.pose(seconds, animationIndexOrName?)` (host op
  `__hw.gltfPose`; static files return their nodes without a host call). Materials/textures applied
  at load survive posing. Untextured animated draws go through the analytic centre mirror.
- **Measured (`smoke_gltfext.sh`, 17 frames)** — `gltf_tex.glb`: quadrant+factor pixels match
  sRGB->linear * lambert k * factor (grey texel 128 renders ~55 proving sRGB decode; 4 quadrants
  prove UV orientation); `gltf_wrap.glb`: clamp edge vs repeat tile distinct at u=1.25; Move centroid
  74.0 -> 159.5 -> 245.0 with end/negative clamp md5 equal, Spin slerp 45 deg (bbox 108x108, name pick
  md5 == index pick), Pulse scale^2 coverage 5304/8192/12012, anim_tex keeps quadrants; shared image
  = 1 TEXTURE line; `texture_bytes = canvas 614400 + 4*256 = 615424`; 8 negative fixtures fail with
  their named errors; 17/17 PNG md5 equal across two renders. Gates: `cargo test --release` 15/15,
  `GLTFEXT SMOKE OK`, `GLTF SMOKE OK`, `BASELINE OK (4)`, all earlier smokes OK, tear 7 contracts OK.
- **Hardening (2026-12-14)** — `smoke_gltfhard.sh` (5 frames, 2 renders identical 5/5) renders two
  unchanged Khronos samples: `BoxTextured.glb` (5956 B, md5 `81b635f8…`) with its 256×256
  indexed-palette PNG and minFilter 9986 sampler — TEXTURE `mip_levels=9 format=Rgba8UnormSrgb
  bytes=349524 level0=262144`, 9216 foreground px / 709 colours / 473 chromatic, `texture_bytes =
  canvas 614400 + 349524 = 963924`, GLTF summary `images=1 textures=1 animations=0`; and
  `BoxAnimated.glb` (11944 B, md5 `98dc0ea4…`) — one unnamed animation, duration 3.70833 s, node 2
  rotation LINEAR 1.25..2.5 s + node 0 translation LINEAR 0..3.70833 s; 4 pose frames t=0/1.25/1.875/end
  match the channel formulas (pos/rot err ≤1.6e-7), rendered bbox matches pose-projected bounds within
  1 px, outer/inner face pixels match logged light × baseColorFactor, changed pixels 12636/2564/946/2176.
  The smoke tees its Python check output (all measured numbers) to `run/gltfhard_checks.log`.
  Tear MBT `RUNS=5` (run in the main tree with its node_modules and the hardening binary): 5/5 test
  files, 7 contracts, 5179 ms, `TEAR CONTRACT OK (7)`.
  The 9th negative fixture `neg_texture_budget.glb` (4096×4096 PNG, 74152 B) fails the job at runtime
  with `texture_budget_exceeded`; `smoke_gltfext.sh` now reports 9/9 negatives. Code changes 0.
- **Limits** — no skins/skeletal, morph targets, camera, animation weights/blending, PBR
  metallic/roughness shading, normal/occlusion/emissive textures, alpha blend/mask, JPEG/WebP/KTX2,
  Draco/meshopt/KHR extensions, texture transforms, external URIs, non-uniform animated scale.
  External-file coverage is limited to those two Khronos samples; only the 9986 mipmap filter has a
  rendered-frame proof (9984/9985/9987 stay enum unit tests).
