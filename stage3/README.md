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
    bash stage3/smoke_gltf7.sh # Stage 7: glTF JPEG / PBR texture slots / alpha MASK+BLEND / cameras (8 frames) -> GLTF7 SMOKE OK
    bash stage3/smoke_gltf8.sh # Stage 8: glTF skins + morph targets/weights (9 frames, 10 negatives) -> GLTF8 SMOKE OK
    bash stage3/smoke_pbr9.sh # Stage 9: opt-in GGX PBR / 4 lights / hemisphere IBL / sortBlend / maskShadow (19 frames, 6 negatives) -> PBR9 SMOKE OK
    bash stage3/smoke_stage10.sh # Stage 10: contact sheet / poseBlend+loop / camera up / hwagent / MCP stdio -> STAGE10 SMOKE OK
    bash stage3/smoke_stage11.sh # Stage 11: opt-in clay/toon + depth outline + SSAA + PBR clay + clay shadow + 1080p budget (22 frames, 18 negatives) -> STAGE11 SMOKE OK
    bash stage3/smoke_agentloop.sh # agent loop: 6 MCP tools, hwaro_wait progress, attach full/small/none, TypeScript, timeout, line:column -> AGENTLOOP SMOKE OK pass=21 fail=0
    bash stage3/smoke_mcp.sh  # MCP stdio E2E (6 tools) x2 isolated roots, 48 frames @24fps -> MCP SMOKE OK pass=10 fail=0
    bash stage3/tear/run.sh   # 8 deterministic contracts on child daemons -> TEAR CONTRACT OK (8)

## Agent loop: PsychoScript 0.10, limits, hwaro_wait + preview attach (2026-12-16)

Plan: `docs/design/agent-loop-plan.md`, API facts: `docs/research/psychoscript-0.10.0-api.md`.

- **PsychoScript 0.10.0** (`psychoscript = "=0.10.0"`, `psychoscript-std = "=0.8.0"`): scenes compile through
  `compile_with(CompileOptions::new().typescript(typescript).line_offset(prelude_lines))` and run with explicit
  `Limits` — `Clock::ThreadCpu` (host render work is not charged), `timeout_ms` default 30000 or
  `params.script_timeout_ms` (1..=600000), `slice_ms=5000`, `max_steps=50_000_000`,
  `max_heap_bytes=268435456`, `max_output_bytes=1048576`, `max_result_bytes=65536`,
  `max_source_bytes=1048576`. Diagnostics are human-readable:
  `psychoscript failed at {line}:{col} ({kind}): {message} [hint: ...]` (line/col are the scene's own
  lines; the prelude offset is removed). `outcome.warnings` and `outcome.truncated` become log lines.
  `typescript: true` on `hwaro_render` / `create_session` enables erasable TypeScript and is stored on
  the `Session` (`#[serde(default, skip_serializing_if = "is_false")]`); old session JSON stays valid.
- **MCP (6 tools)**: `hwaro_wait` polls a job every 25ms until a terminal status. With
  `params._meta.progressToken` it emits `notifications/progress` lines (progressToken/progress/total/message,
  progress = frames_done, total = frames_total; first state, then only when frames_done increases).
  Optional `timeout_ms` (1..=3600000) returns
  `ok=true, done=false, timed_out=true` and the current status; omitted waits until the job ends. Done uses
  the same builder as `hwaro_result` plus `waited_ms`/`polls`/`progress_notifications`; failed/canceled
  are terminal with `isError=true` (`canceled`: `ok=false`, `note="job canceled (terminal)"`).
- **Preview attach**: `hwaro_result` and `hwaro_wait(done)` accept `attach: "full"|"small"|"none"` (default
  `small`). Source is the job's `contact_sheet.png` when the file exists, else the first sorted
  `frame_*.png` in `frames_dir`/`artifacts_dir`. `full` is the original PNG bytes; `small` caps the longer
  side at 512px with deterministic integer box averaging (original reused when both sides are <=512);
  `none` adds no image block. The image is content block 1 (`{type:"image", data:<standard base64, no
  newlines>, mimeType:"image/png"}`); content block 0 stays the JSON text and
  `structuredContent.attach` carries `{mode, attached, source, path, width, height, bytes, source_width,
  source_height, scaled, reason?}`. Non-done/failed jobs never attach.
- **Verification**: `bash smoke_agentloop.sh` (Rust-only helper `examples/mcp_agentloop.rs`, no python3/jq)
  measures `AGENTLOOP SMOKE OK pass=21 fail=0`; `bash tear/run.sh --node` and `bash tear/run.sh` (tear
  CLI, @anomaly/tear 0.3.0) both add contract `h/script` (`TEAR CONTRACT OK (8)`, 6/6 test files).
  `cargo test --release` = 51 passed; `MCP SMOKE OK pass=10 fail=0`, `STAGE10 SMOKE OK`,
  `STAGE11 SMOKE OK`, `PBR9 SMOKE OK`, `GLTF7 SMOKE OK`; existing `smoke_mcp` MP4 md5/bytes and
  `regress.sh` `BASELINE OK (4)` are unchanged.

## MCP E2E smoke + demo (unit ②/MCP)

- **Scene** — `scenes/mcp_demo_scene.js` is kit-only (`hw.kit.camera/light/mesh/material/gltf/draw`,
  `hw.kit.tick`): `assets/BoxTextured.glb` on the left and `assets/BoxAnimated.glb` on the right on
  a kit plane floor, with a gentle orbiting camera and a warm directional light. The animated pose is
  sampled as a seamless loop `time = (t / N) * duration, pose(time, 0)`; no `Math.random`, no wall
  clock, no raw geometry ops. Dimensions come from `params.width/height` (Stage 10 MCP
  `hwaro_render` accepts width/height 1..=4096 and optional contact_sheet; omitted values keep the
  daemon defaults), and the frame contract holds every frame (centre ray hits the floor, top-left
  corner stays clear sky).
- **Smoke** — `bash smoke_mcp.sh` builds (`run/mcp_build.log`), then runs
  `target/release/examples/mcp_client` twice against isolated roots `run/mcp_root1` and
  `run/mcp_root2` with `HWARO_ROOT`, `HWARO_BIN`, `HWARO_SCRIPT`, `HWARO_MCP_FRAMES=48`,
  `HWARO_MCP_SEED=20260104`, `HWARO_MCP_LONG_FRAMES=1200` (so the cancel-running step catches a
  live job and stops at a frame boundary). Outputs are teed to `run/mcp_run1.log` / `run/mcp_run2.log`;
  each daemon is shut down over its own socket with `{"op":"shutdown"}` and the socket/process is
  checked gone. Checks (kept in `run/mcp_checks.log`, all `run/mcp_*` ignored): `MCP SMOKE OK
  pass=10 fail=0` in both logs, `hwaro_result` MP4 path/bytes on disk, `ffprobe -v error
  -count_frames -select_streams v:0 -show_entries stream=nb_read_frames,r_frame_rate -of csv=p=0`
  → `24/1,48`, MP4 md5 equal across the two runs, 48/48 PNG md5 equal, `frame_0000.png` present.
  Representative run-1 artifacts are copied to `artifacts/mcp/` (`frame_*.png`, `result.json`,
  `mcp_demo.mp4`). On failure the script tails the logs and exits 1 with `MCP SMOKE FAILED`.
- **Measured (2026-12-14, Apple M1)** — `bash smoke_mcp.sh` exit 0, last line
  `MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1`.
  Both runs: 78,573 B, 48 frames @ 24/1 fps, ffprobe `24/1,48`, 48/48 PNGs identical; daemon/socket
  gone after each run. Run-1 step wall_ms from `run/mcp_run1.log`: initialize 284,
  notifications/initialized 284, tools/list 0, hwaro_render 63 (daemon_spawn_ms 62),
  hwaro_status 441, hwaro_result 378 (render ${rj.render_ms} + encode ${rj.encode_ms} ms inside daemon), hwaro_snapshot 0,
  cancel(queued) 0 ms, cancel(running) 60 ms (`frames_at_stop=0/1200`, artifacts removed),
  snapshot(load) 182, total `client_wall_ms=1036` (run 2: 551 ms). Scene log: `size=640x480`,
  `duration=3.70833`, centre/corner `41,49,64` / `11,15,26`, one TEXTURE upload for BoxTextured.
- **Demo GIF** — `../docs/images/mcp_gltf.gif` (105,635 B, 256x192, 12fps, 24 frames, loop) is
  generated from the MCP-rendered MP4 `artifacts/mcp/mcp_demo.mp4` (md5
  `aad847a858c42ead5cfe277df2d9ea18`), not from a separate socket render. Regenerate from `stage3/`:
  ```sh
  ffmpeg -y -i artifacts/mcp/mcp_demo.mp4 \
    -vf "fps=12,scale=256:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5" \
    -loop 0 ../docs/images/mcp_gltf.gif
  ```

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

- `hw.kit.camera({fov, near, far, pos, lookAt, up})` — host op. Perspective + view matrix, returns a camera id. `up` defaults to `[0,1,0]`; Stage 10 forwards it and rejects non-finite (`hw: up must be a finite number`), zero (`hw: kit.camera up must be a finite non-zero vector`) and view-parallel (`hw: kit.camera up must not be parallel to the view direction`) values. The view matrix and camera basis use the same up.
- `hw.kit.mesh({shape: "cube"|"plane", size})` — host op. Geometry -> vertex/index buffers, returns a mesh id.
- `hw.kit.material({mesh, color, emissive, texture, detail})` — host op. Base colour + emissive on a mesh; a later call replaces it. `texture` is a `hw.kit.texture` id, and the opt-in `detail` id is sampled at uv*2 (repeat) and multiplied into the base colour. A direct call on a glTF mesh loaded onto the Stage 7 PBR path releases its PBR state and installs the legacy material path.
- `hw.kit.texture(path | {path}, {mip, srgb})` — host op. Both options default off: `{mip: true}` builds the full mip chain (trilinear, budget charged for the whole chain) and `{srgb: true}` uploads as `Rgba8UnormSrgb` instead of `Rgba8Unorm`. They combine: `{mip, srgb}` builds the chain through the sRGB blit pipeline so every level stays `Rgba8UnormSrgb` (linear-light filtering), and an sRGB base can take a unorm `detail`.
- `hw.kit.draw(canvas, {mesh, camera, pos, rot, scale, color})` — host op. One draw call; `color` overrides the material for that draw.
- `hw.kit.gltf(path)` — host op `hw.loadGlb` + **JS prelude**. Reads one `.glb` (path relative to the stage3 root; absolute paths and `..` are refused) into one mesh per primitive, loads each primitive's material state (`baseColorFactor`/`baseColorTexture`, PBR texture slots, `emissiveFactor`, `alphaMode`, `doubleSided`) directly onto the mesh (legacy path for base-colour-only OPAQUE materials, Stage 7 PBR path otherwise; glTF `cameras` are ignored and the scene camera stays `hw.kit.camera`), and returns `{path, bytes, generator, prims, nodes, animations, duration, pose}`. Every node carries `{name, mesh, pos, rot, scale, color, texture}` (texture id 0 = none); `animations` is `[{name, duration}]`; `pose(time, animation?, opts?)` samples an animation (seconds, index or name; static files ignore time) and returns the posed node list. Stage 10 adds `wrapTime(animation, time, opts)` and `pose(t, animation, opts)` with `opts = {loop: "clamp"|"repeat"|"pingpong", start, end}` (defaults clamp/0/duration; `0 <= start < end <= duration`), plus `poseBlend([{animation, time, weight}])` for 1..=8 weighted clips (translation/scale/morph weights linear, rotations weighted nlerp normalized in clip order; a single clip is bit-identical to `pose`). Omitting `opts` keeps the old `pose(time, animation)` path.
- `hw.kit.pbr({brdf, ibl, lights, sortBlend, maskShadow})` — host op. Stage 9 opt-in PBR state (sticky, defaults legacy/IBL off/no extra lights/no sort/no maskShadow); see the Stage 9 section below.
- `hw.kit.clay({toon, clay})` — host op. Stage 11 opt-in clay/toon state (sticky, default both off; fields and validation in the Stage 11 section below).
- `hw.kit.postFX(cv, {vignette, brightness, contrast, saturation, exposure, tonemap, bloom, bloomThreshold, aa, outline})` — host op. Stage 11 adds `aa` (integer 1..=4 SSAA, default 1) and `outline` (depth-based 3D outline, default off); see the Stage 11 section.
- `hw.kit.tween(target, {from, to, dur, ease, loop})` — **JS prelude**. Pure interpolation of numeric fields; `loop: false|true|"pingpong"`; `dur` in frames.
- `hw.kit.tick(t)` — **JS prelude**. Advances every tween to frame `t`.
- `hw.kit.eases` — **JS prelude**. The 12 easing names.

Easings (12): `linear, quadIn, quadOut, quadInOut, cubicIn, cubicOut, cubicInOut, inSine, outSine,
inOutSine, outBack, inOutBack`. No GSAP code; only the API shape is GSAP-inspired.

Frame contract: `hw.canvas` / `hw.renderFramePng` stay the frame API. Kit draws are per-frame — the
engine consumes them when a frame is rendered.

## glTF subset (`.glb` only)

`src/glb.rs` is a hand-written container reader (12-byte header + JSON chunk + BIN chunk) on top of
`serde_json`; Stage 7 adds only the embedded JPEG decoder (`jpeg-decoder`, MIT/Apache-2.0).
Supported: `meshes` `POSITION` (required) + `NORMAL` (optional — flat normals are synthesised when
absent) + `TEXCOORD_0`, `indices` as u8/u16/u32 (absent = sequential), primitive mode `TRIANGLES`,
node `translation`/`rotation` quaternion/`scale` or a 4x4 `matrix`, scene 0 traversal, material
`baseColorFactor` + `baseColorTexture` (embedded PNG or JPEG, `bufferView` + `image/png` or
`image/jpeg`, including indexed palette PNGs), `metallicRoughnessTexture` + `metallicFactor`/`roughnessFactor`,
`normalTexture` + `scale`, `occlusionTexture` + `strength`, `emissiveTexture` + `emissiveFactor`,
`alphaMode` `OPAQUE`/`MASK` (`alphaCutoff`)/`BLEND`, `doubleSided` (accepted; all pipelines use
`cull_mode: None` so rendering is always double-sided), `cameras` (accepted and ignored — the camera
is `hw.kit.camera`), glTF sampler enum mapping (wrap Clamp/Mirror/Repeat, mag/min Nearest/Linear,
`*Mipmap*` builds the full mip chain), and node animations (`translation`, `rotation`, `scale`;
`LINEAR`/`STEP`/`CUBICSPLINE`; quaternion slerp shortest path).

Base colour and emissive images upload as `Rgba8UnormSrgb`; metallicRoughness/normal/occlusion upload
as linear `Rgba8Unorm` (the same image used in both roles is uploaded once per `(image, sampler, srgb)`
combination). Every texture slot requires `TEXCOORD_0`; missing slots use a 1x1 fallback (white, or
flat normal `(128,128,255)`) that is not charged to the texture budget. A material takes the Stage 7
PBR pipeline when it has an extra texture slot, non-zero `emissiveFactor`, or a non-OPAQUE `alphaMode`;
base-colour-only OPAQUE materials keep the legacy path unchanged.

Two internal modes: files without `animations` keep the Stage 3 flatten path (node scale baked
into the geometry, node rotation converted to the engine's `rot` Euler triple `Ry*Rx*Rz`, one mesh
cached per primitive+transform); files with `animations` keep the node hierarchy and local TRS,
upload each primitive once unscaled, and `pose(t, anim)` composes parent*local, decomposes to
`(pos, rot, scale)`, and requires a uniform world scale (non-uniform/zero/mirrored animated scale is
an explicit error). Stage 8 adds CPU skins (`JOINTS_0`/`WEIGHTS_0`, IBM, up to 4 influences) and
CPU morph targets/weights (`POSITION`/`NORMAL` deltas, `TANGENT` ignored, LINEAR/STEP/CUBICSPLINE
weights). Refused with an explicit error: `JOINTS_1`/`WEIGHTS_1`, extensions, sparse
accessors, external buffers/images (`uri`), WebP/KTX2 images, `TEXCOORD_1+`, non-triangle modes,
mirrored transforms, non-uniform animated world scale, and a deform primitive shared by multiple
node instances. glTF cameras are accepted and ignored (see above).

Stage 10 adds animation authoring on top of the same loader: the JS prelude wraps loop/range time (clamp/repeat/pingpong) and `poseBlend` sends 1..=8 clips to `__hw.gltfPoseBlend` (finite time, finite weight >= 0, positive finite weight sum, shortest-path weighted nlerp normalized, single clip delegates to `pose` bit-identically). CPU deform still runs through `apply_gltf_deform` once and keeps the duplicate-deform-primitive limit. Errors are explicit (out-of-range animation index/name, valid clip count, weight/range/loop checks).

`assets/Box.glb` — Khronos glTF-Sample-Assets `Box`, © 2017 Cesium, CC BY 4.0; the Stage 6
authored fixtures `assets/gltf_{tex,wrap,anim,anim_tex}.glb` and the Stage 7 authored fixtures
`assets/gltf_{jpeg,camera,alpha_mask,alpha_blend,pbr_mr,pbr_occlusion,pbr_emissive,pbr_normal}.glb`
and Stage 8 authored fixtures `assets/gltf_{skin,skin_flat,morph,morph_cubic,morph_skin}.glb`
come from `tools/make_gltf_fixtures.py` (see `assets/README.md`). The hardening adds the unchanged
Khronos samples `assets/BoxTextured.glb` and `assets/BoxAnimated.glb` (same source/licence) for
`smoke_gltfhard.sh`; `scenes/gltf_scene.js` draws Box.glb, `scenes/gltfext_scene.js` drives the
Stage 6 smoke, `scenes/gltfhard_scene.js` drives the hardening smoke, and
`scenes/gltf7_scene.js` drives `smoke_gltf7.sh`; `scenes/gltf8_scene.js` drives `smoke_gltf8.sh`.

## Engine choices

- **Matrices: written here, no dependency.** `m4_perspective` (WebGPU depth range 0..1),
  `m4_look_at`, `m4_model`, `m4_mul` in `src/engine.rs`; no glam — about 90 lines instead of another
  dependency, and the daemon stays at wgpu + png + jpeg-decoder (MIT/Apache-2.0) + serde.
- **Depth:** one `Depth32Float` texture per canvas, `LessEqual`, cleared to 1.0 before the 2D pass
  (2D runs with depth off). `DepthChannel::Second` packing keeps it inside the same 128MB cap.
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
  Every upload counts against the same 128 MB `TEXTURE_CAP_BYTES` budget as the canvases.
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
- **Self-check:** the engine's analytic probe uses the scene light and traces the centre along the
  camera forward axis and the (0,0) corner along that pixel's ray from the camera basis. A corner
  ray that hits no draw must be clear; a hit checks coverage (textured/PBR, shadowed, or near a face
  edge) or the analytic colour (untextured interior). A textured draw falls back to coverage-only
  (a filtered PNG cannot be reproduced analytically) rather than pretending to an exact colour.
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
  The 9th negative fixture `neg_texture_budget.glb` (now 2× 4096×4096 embedded PNG = 134,217,728 B
  decoded + canvas > the 128 MiB cap, regenerated by `tools/make_gltf_fixtures.py`) fails the job at
  runtime with `texture_budget_exceeded` (`needs 134217728 bytes for 2 texture(s)`, cap `134217728`);
  `smoke_gltfext.sh` reports 9/9 negatives. Stage 6 code changes 0.
- **Limits at Stage 6** (Stage 7 below adds JPEG, PBR texture slots, alpha MASK/BLEND and ignored
  cameras) — no skins/skeletal, morph targets, animation weights/blending, full metallic-roughness
  BRDF, WebP/KTX2, Draco/meshopt/KHR extensions, texture transforms, external URIs, non-uniform
  animated scale. External-file coverage is limited to two Khronos samples for Stage 6; only the
  9986 mipmap filter has a rendered-frame proof (9984/9985/9987 stay enum unit tests).

## glTF JPEG, PBR texture slots, alpha MASK/BLEND, cameras (Stage 7)

Plan: `docs/design/stage7-plan.md`. The legacy baseColor-only OPAQUE path stays bit-for-bit; the
Stage 7 changes are opt-in by material features. Fixtures are authored by
`tools/make_gltf_fixtures.py` (python3 stdlib only, deterministic).

- **Images** — `decode_png` + `decode_jpeg` (`jpeg-decoder`, RGB/Luma to RGBA8) behind
  `decode_image(mime, bytes, name)`; `TEX_MAX_PX` and the same decode-error path apply. Per-slot roles:
  baseColor/emissive upload `Rgba8UnormSrgb`, metallicRoughness/normal/occlusion upload linear
  `Rgba8Unorm`; dedup key is `(image_index, sampler, srgb)`. All needed slot textures are decoded and
  budget-checked before any state changes; missing slots use the uncharged 1x1 fallbacks (white / flat
  normal). Existing `TEXTURE` log lines keep their format (linear slots show `format=Rgba8Unorm`).
- **Parser** — `Material` now carries `emissive`, `metallic`, `roughness`, optional
  metallicRoughness/normal(+scale)/occlusion(+strength)/emissive texture uses, `alphaMode`
  (`OPAQUE`/`MASK`/`BLEND`), `alphaCutoff` and `doubleSided`. All `textureInfo` accepts only
  `texCoord` 0 and rejects extensions; a material with any texture slot requires `TEXCOORD_0`.
  `cameras` is accepted and ignored (scene cameras come from `hw.kit.camera`). Stage 8 skins,
  morph targets/weights, `JOINTS_1`/`WEIGHTS_1`, extensions, sparse accessors, external URIs,
  WebP/KTX2, `TEXCOORD_1+` and non-TRIANGLES are handled or rejected explicitly (see Stage 8).
- **Engine / PBR paths** — 8 PBR pipeline variants: (target `Rgba8Unorm` / `Rgba16Float` HDR) ×
  (shadow / no shadow) × (opaque-mask / blend). Blend variants use `BlendState::ALPHA_BLENDING`,
  `depth_write_enabled=false`, `depth_compare=LessEqual`; all pipelines keep `cull_mode: None`, so
  `doubleSided` is accepted but has no visual effect. PBR binds 5 sampler+texture pairs at group 1
  (`bgl_pbr`), shadow map at group 2 when shadowed, uniform grows 288 -> 336 bytes (`pbr0/pbr1/pbr2`
  tail: metallic, roughness, occlusion_strength, alpha_cutoff; emissiveFactor rgb, normal_scale;
  alpha_mode_code, base_alpha_factor). Opaque/mask PBR draws run before PBR blend draws in the same
  colour pass; blend draws are unsorted (glTF primitive order), and non-OPAQUE PBR meshes are excluded
  from the shadow depth pass.
- **PBR shading (approximate, documented)** — `base = baseColorFactor.rgb * baseTex.rgb`,
  `alpha = baseColorFactor.a * baseTex.a`; MASK discards when `alpha < alphaCutoff`, BLEND outputs
  alpha, OPAQUE outputs 1. `roughness = clamp(roughnessFactor * mrTex.g, 0, 1)`,
  `metallic = clamp(metallicFactor * mrTex.b, 0, 1)`. Normal map uses a screen-derivative TBN
  (`dpdx`/`dpdy` of world position and uv; degenerate determinant falls back to the original normal).
  `occ = mix(1, occTex.r, occlusion_strength)`, `em = emissiveFactor * emTex.rgb`,
  `k = ambient*occ + (1-ambient)*max(dot(n,L),0)*intensity*vis`,
  `diffuse = base*(1-metallic)*light.rgb*k`,
  `spec = light.rgb*mix(0.04, base, metallic) * (1-ambient) * max(dot(n,H),0)^shin * (1-roughness) * intensity * vis`
  with `shin = 128 + (4-128)*roughness`, and `rgb = diffuse + spec + em`. This is not a full
  metallic-roughness BRDF/IBL (single directional light + ambient only).
- **Self-check** — PBR primitives count as sampled for coverage. The centre ray stays on the camera
  forward axis; the (0,0) corner ray is built from the camera basis and checks clear when it hits no
  draw, coverage when it hits a sampled/PBR, shadowed, or edge pixel, and the analytic colour on an
  untextured interior. If a frame contains PBR alpha (MASK/BLEND), both the centre and strict corner
  checks relax and `PBR_ALPHA_WAIVER` is logged once per canvas (pixel assertions live in
  `smoke_gltf7.sh`).
- **Fixtures (8 authored positives)** — `gltf_jpeg.glb` (16x16 embedded JPEG baseColor, legacy path),
  `gltf_camera.glb` (textured quad + `cameras[]`), `gltf_alpha_mask.glb` (MASK cutoff 0.5),
  `gltf_alpha_blend.glb` (BLEND alpha 128/255, doubleSided), `gltf_pbr_mr.glb` (metallicRoughness map),
  `gltf_pbr_occlusion.glb` (occlusion map + strength 0.5), `gltf_pbr_emissive.glb` (emissive map +
  emissiveFactor), `gltf_pbr_normal.glb` (flat vs tilted normal map).
- **Smoke** — `bash smoke_gltf7.sh` (in `stage3`): 8 frames in one job, rendered twice for
  determinism (8/8 PNG md5 equal, ffprobe frames=8), 8 `TEXTURE` uploads, PBR formula/pixel checks,
  `GLTF_PBR` lines for the six PBR fixtures, and one `PBR_ALPHA_WAIVER`; expected output
  `GLTF7 SMOKE OK`. `smoke_gltfext.sh` reports 9/9 negatives (WebP mime, image uri, invalid alphaMode,
  texCoord 1, missing TEXCOORD_0, animation weights, unknown interpolation, non-uniform animated
  scale, texture budget over cap).
- **Logs** — `GLTF_PBR path=<path> prims=<n> pbr_prims=<n> jpeg_images=<n> textures=<n>` is emitted
  when a load has PBR primitives; `PBR_ALPHA_WAIVER analytic centre+corner self-check relaxed on PBR alpha
  (MASK/BLEND) frames; smoke_gltf7 asserts the masked/blended pixels` is
  emitted once per canvas.
- **Probe status (2026-12-14)** — final Khronos 10-sample re-probe passed **8/10** (target met):
  Duck, Avocado, BoomBox, DamagedHelmet, WaterBottle, Lantern, CesiumMilkTruck, AlphaBlendModeTest
  pass; failures are Fox (skins) and AnimatedMorphCube (morph/weights). The probe harness now draws
  every `model.nodes` entry with a bbox-derived auto-fit scale/center (`fit_scale = 1.6/max_extent`,
  camera `lookAt=center*S`, `pos=center*S+[0,0,3.2]`, fov 50) and logs `fit_scale=... center=...
  nodes_drawn=...` in `PROBE_MODEL`; this fixes BoomBox's subpixel footprint (~0.02 units) under the
  earlier fixed camera. Prior state: 64 MiB -> 128 MiB texture cap, 4-byte padding of glTF index
  buffers, and generalized corner pixel self-check; the earlier intermediate runs (initial 2/10 and
  7 passing) are recorded in `docs/research/gltf-coverage.md`. GLBs stay in ignored `run/gltf_probe/samples/` and are not
  committed.

## glTF skins + morph targets/weights (Stage 8)

Plan: `docs/design/stage8-plan.md`. CPU skinning + CPU morph reuse the existing vertex buffer and
pipeline; no WGSL/bind-group/new dependency. Fixtures are authored by `tools/make_gltf_fixtures.py`
(python3 stdlib only, deterministic). Attachments without deform data keep the old path/logs/md5.

- **Parser** — `skins` (non-empty joint node list, optional MAT4 IBM accessor, optional skeleton;
  joint nodes must be reachable from scene 0; max 128 joints), `node.skin`, `JOINTS_0` VEC4
  u8/u16 + `WEIGHTS_0` VEC4 f32 or normalized u8/u16 (together, count==vertices, joint index in
  range, finite/non-negative/positive-sum weights normalized), `JOINTS_1`/`WEIGHTS_1` explicit
  error, flat-normal expansion duplicates JOINTS/WEIGHTS/morph deltas by original vertex index.
  Primitive `targets` allow POSITION/NORMAL VEC3 deltas (TANGENT accepted and ignored), all mesh
  primitives must share target count, max 32; default weights `node.weights > mesh.weights > 0`
  with length/finite/non-negative checks; animation path `weights` is SCALAR with LINEAR/STEP
  `keys*T` or CUBICSPLINE `3*keys*T` layout `[in_t, value, out_t]` per key (Hermite, no
  normalization); weights channel on a node without morph targets is rejected.
- **Deform** — `jointMatrix_i = world(joint_i) * IBM_i` (column-vector, column-major); local morph
  first then skin. Skinned nodes ignore their own world transform and emit world-space deformed
  geometry with `Inst pos=0/rot=0/scale=1`; normals use inverse-transpose 3x3 (fallback upper 3x3)
  and normalize; flat-normal meshes recompute face normals from deformed positions. Static files
  apply rest-pose skin and default morph weights at load; animated files apply initial pose at load
  and re-apply on every `pose(t, anim?)`. A deform primitive drawn by more than one node instance
  is an explicit error.
- **Engine** — `apply_gltf_deform` writes pos+normal to the existing `vbuf` and refreshes
  `Mesh::tris` together; load applies initial deform, `gltfPose` re-applies pose deform. Existing
  deform-less primitives keep their upload/draw/log path byte-identical.
- **Logs** — `GLTF_SKIN path=<path> skins=<S> joints=<J> skinned_prims=<P> max_influences=4`
  (J = total joint entries across skins) and
  `GLTF_MORPH path=<path> morph_prims=<P> targets=<T> weight_channels=<C>` (T = max targets per
  morph primitive, C = weights channels across animations), emitted once per load only when the
  feature is present.
- **Fixtures (5 authored positives)** — `gltf_skin.glb`, `gltf_skin_flat.glb`, `gltf_morph.glb`,
  `gltf_morph_cubic.glb`, `gltf_morph_skin.glb` (md5s in `assets/README.md`); 10 negatives are
  generated into `run/gltf8_neg/`.
- **Smoke** — `bash smoke_gltf8.sh` (in `stage3`): 9 frames in one job, rendered twice for
  determinism (9/9 PNG md5 equal, ffprobe frames=9), each frame names its light explicitly
  (frames 0..7 ambient-only, frame 8 directional intensity 1 / ambient 0.25), skin t=0/t=1 rotation
  pixel/position checks, flat-normal + normalized u8 weights md5-identical to the f32/NORMAL
  fixture at t=0/t=1, morph t=0/t=1 and CUBICSPLINE Hermite mid 0.625 edge checks, static
  morph-then-skin order check, frame 8 morphed NORMAL (`normalize([1,1,1])`) lambert pixel match,
  `GLTF_SKIN`/`GLTF_MORPH` logs, 10 negative fixture errors with daemon survival; expected
  output `GLTF8 SMOKE OK`. Unit tests cover 90° X skin normal inverse-transpose, non-uniform
  scale joint normal inverse-transpose, morph NORMAL deltas, flat-normal recomputation, and a
  scale=2 static morph normal.
- **Deform transaction** — `apply_gltf_deform` validates every deform instance (duplicate prim,
  buffer/mesh, vertex counts) in a first pass and only writes `vbuf`/`tris` in a second pass, so
  a late error commits no partial deform.
- **Probe status (2026-12-15)** — Khronos 10-sample re-probe passed **10/10** (`coverage.json`
  `render_ok=10`, `failed=[]`); Fox (`skins=1 joints=24 skinned_prims=1`) and AnimatedMorphCube
  (`morph_prims=1 targets=2 weight_channels=1`) are `status=done`/`result_status=done` with
  PNG+MP4. Probe auto-fit now includes node TRS max scale (`fit_scale = 1.6/(max_extent*scale)`)
  so AnimatedMorphCube's node scale 100 stays inside `hw.kit.draw` 0..1000; details in
  `docs/research/gltf-coverage.md`.

## opt-in GGX PBR, 4 lights, hemisphere IBL, sortBlend and maskShadow (Stage 9)

Plan: `docs/design/stage9-plan.md`. Every addition is opt-in through `hw.kit.pbr`; jobs that never
call it keep the previous uniform tail (zeros), pipeline path, logs and pixels. Fixtures are authored
by `tools/make_gltf_fixtures.py` (python3 stdlib only, deterministic).

- **API** — `hw.kit.pbr({brdf, ibl, lights, sortBlend, maskShadow})` (host op `__hw.pbr`, JS wrapper
  `return __hw.pbr(opts || {})`). Defaults: `brdf "legacy"` (mode 0), `ibl {intensity: 0, sky: [1,1,1],
  ground: [0.25,0.25,0.25]}`, `lights []`, `sortBlend false`, `maskShadow false`. The call is sticky
  (omitted fields keep their prior value), validates everything first and commits atomically; an
  error leaves the prior state unchanged. Validation: `brdf` must be `"legacy"` or `"ggx"`;
  `ibl.intensity` 0..=8; `ibl.sky`/`ground` length-3 finite channels 0..=8; `lights` array of at
  most 3 entries (replaces the prior extra-light list; empty allowed), each `dir` required length-3
  finite non-zero, `color` default `[1,1,1]` channels 0..=8, `intensity` default 1 in 0..=8;
  `sortBlend`/`maskShadow` booleans only. Violations fail the job with `hw: kit.pbr ...` named errors.
- **Uniform tail** — `UNIFORM_BYTES` grows 336 -> 480 B by appending 9 vec4 (144 B) after the
  existing fields (offsets 0..336 unchanged): `pbr3` (x mode 0/1, y ibl_intensity, z total light
  count 1+extras, w 0), `ibl_sky`, `ibl_ground`, and `ext_light0..2_dir`/`ext_light0..2_col`
  (dir xyz / rgb colour, w intensity). Legacy/off and non-PBR draws write zeros to the tail, so
  legacy arithmetic stays bit-identical.
- **Logs** — once per job on the first successful `hw.kit.pbr`: `PBR9_UNIFORM bytes=480
  slot_align=<u32> ualign=<u32>`; on each actual config change (same values re-pushed = no line):
  `PBR9 mode=<legacy|ggx> lights_total=<1+len> ibl=<intensity> sort_blend=<true|false>
  mask_shadow=<true|false>`.
- **GGX path** — `fs3p`/`fs3p_shadow` branch `if (u.pbr3.x > 0.5)` and call only
  `hw_pbr_shade_ggx(in, vis)` else only `hw_pbr_shade(in, vis)` (the legacy helper body is
  unchanged). Sampling/TBN/normal-map/alpha order mirrors the legacy helper. With
  `r = clamp(rough, 0.04, 1)`, `a = r*r`, `a2 = a*a`, `f0 = mix(0.04, base, metallic)`,
  `NdotV = max(dot(n,V),0)`, each directional light (`L = normalize(dir)`, `H = normalize(L+V)`,
  skip when `NdotL<=0 || NdotV<=0`):
  `D = a2 / (PI * max(NdotH*NdotH*(a2-1)+1, 1e-6)^2)` (PI = 3.14159265),
  `k = (r+1)^2 / 8`, `G1(x) = x / (x*(1-k)+k)`, `G = G1(NdotL)*G1(NdotV)`,
  `F = f0 + (1-f0)*(1-VdotH)^5`,
  `diffuse = (1-F)*(1-metallic)*base/PI`, `spec = D*G*F / max(4*NdotL*NdotV, 1e-6)`,
  contribution `= (diffuse+spec) * light_color * NdotL * vis`. The main light uses
  `u.light.xyz`/`u.lcol.rgb*u.lcol.w`/`vis`; up to 3 extras use `ext_lightj_dir`/`ext_lightj_col`
  with `vis = 1` (no shadows), unrolled by `u.pbr3.z`. Ambient is kept separately:
  `diff_amb = base*(1-metallic)*light.rgb*ambient*occ`. Procedural hemisphere IBL:
  `ibl_scale = ibl_intensity*occ`; `hemi(axis) = mix(ground, sky, clamp(0.5+0.5*axis.y,0,1))*ibl_scale`;
  `ibl_diff = base*(1-metallic)*hemi(n)`; `R = reflect(-V, n)`; `ibl_spec = env_brdf*hemi(R)`.
  Karis EnvBRDF approximation (UE4 2014): `c0 = (-1, -0.0275, -0.572, 0.022)`,
  `c1 = (1, 0.0425, 1.04, -0.04)`, `rr = r*c0 + c1`,
  `a004 = min(rr.x*rr.x, exp2(-9.28*clamp(NdotV,0,1)))*rr.x + rr.y`,
  `AB = vec2(-1.04, 1.04)*a004 + rr.zw`, `env_brdf = f0*AB.x + AB.y`. Final
  `rgb = direct + diff_amb + ibl_diff + ibl_spec + em`; MASK discard/BLEND alpha/OPAQUE alpha
  order is unchanged.
- **BLEND / MASK** — `sortBlend: true` sorts the PBR BLEND draw list by world-space mesh-bounds
  center depth along the camera forward axis, descending (far first), tie-broken by draw index
  (`f32::total_cmp`, helper `blend_sort_order`); `false` keeps draw order. `maskShadow: true`
  adds the depth-only `pipeline_shadow_pbr_mask` (`fs_shadow_mask`, alpha cutout discard) for
  MASK meshes in the shadow pass; BLEND is still excluded; `false` keeps the prior behavior.
  Shadow map stays 1024² Depth32Float with 3x3 PCF, strength and bias unchanged.
- **Fixtures (3 authored positives)** — `gltf_pbr9_roughness.glb` md5
  `ac014b6322a03dae0bcfcc770519c17b` (4 roughness bands x 2 metallic rows),
  `gltf_pbr9_blend2.glb` md5 `c2b7940eb723e86a677030e64633c9f3` (two BLEND quads near/far),
  `gltf_pbr9_mask_shadow.glb` md5 `a71697656e2acd3ab17dade31937efd4` (MASK cutout quad).
- **Smoke** — `bash smoke_pbr9.sh` (in `stage3`): 19 frames at 320x240 in one job, rendered twice
  for determinism (19/19 PNGs identical, ffprobe 19 frames, MP4 6791 bytes), then 3x GGX vs 3x OFF
  8-frame perf jobs and 6 negative configs. Measured from `run/pbr9_checks.log` and the smoke
  output: legacy / GGX / GGX+2-extra-light reference worst channel diff 0/255 (each of 8 probes
  diff=0); pure-specular GGX peaks strictly decrease 255 > 55 > 5 > 1; IBL sky vs ground probe diff
  163/255 (up=(172,195,215) down=(45,53,52)) and intensity-0 control diff 0/255; `sortBlend=true`
  near/far orders share PNG md5 `e73c983c3a6cade3816bd70f79c9ab41` while `sortBlend=false` differ
  (`caeae6b0f4abbf8b698a6dd98663a586` vs `e73c983c3a6cade3816bd70f79c9ab41`), BLEND centre
  sorted (129,3,68) vs unsorted (66,3,131), covered pixels differ 0 with BLEND shadow on/off;
  `maskShadow=true` cutout target shadowed diff 112/255 (off=(140,145,154) on=(38,40,42)), MASK
  opaque surface (133,18,1) unchanged; one `PBR9_UNIFORM bytes=480 slot_align=512 ualign=256` line
  and 9 `PBR9 mode=...` lines (ggx, lights_total 1/3, ibl 0/1, sort_blend false/true,
  mask_shadow false/true); perf median `render_ms` GGX=43.0 vs OFF=23.0 ratio=1.870 <= 2.0
  (ggx=[42.0, 43.0, 43.0] off=[24.0, 23.0, 23.0]); 6 negatives (lights 4 entries, zero dir, ibl
  intensity 9, ibl sky out of range, brdf invalid, sortBlend type error) each fail their job with
  the named error and the daemon survives. Expected output `PBR9 SMOKE OK`.
- **Limits** — IBL is a procedural hemisphere only (no texture/cubemap IBL); the up to 3 extra
  lights cast no shadows; only MASK can cast shadows and only when `maskShadow: true` is opted in
  (BLEND never casts); PCF stays 3x3 on a 1024² map; `sortBlend` sorts whole meshes by bounds
  center (intersecting triangles/meshes are not depth-sorted); GGX roughness is clamped to a minimum
  of 0.04; the default BRDF remains the Stage 7 legacy approximation.

## Stage 10: contact sheet, glTF loop/poseBlend, camera up, MCP/hwagent surface

Plan: `docs/design/stage10-plan.md`. All additions are opt-in; legacy paths, logs, baseline md5 and
existing smoke strings stay unchanged. No new Rust/Python dependency; `Cargo.toml` only registers
the `hwagent` and `mcp_stage10` examples.

- **Contact sheet (opt-in)** — `Params.contact_sheet: Option<ContactSheetCfg {tiles=12, tile_width=160,
  cols: Option<u32>}>` (override replaces the whole object). Validation prefix `contact sheet: `
  with `bad_params`: tiles 1..=32, tile_width 16..=512, cols 1..=8, sheet dimensions <=4096 each,
  memory estimate (sheet + one frame RGBA) <= 128 MiB. Plan: `T=min(tiles,frames)`;
  `idx_k=floor(k*(frames-1)/(T-1))` (T=1 -> [0]); default cols `min(T,ceil(sqrt(T)))`; rows
  `ceil(T/cols)`; tile height `max(1,floor((tile_width*frame_h+frame_w/2)/frame_w))`; row-major
  nearest-neighbour tiles with background `[16,16,16,255]` and no text labels. Output
  `artifacts/<job>/contact_sheet.png`. `result.json` always carries
  `frame_pattern:"frame_%04d.png"`, and only opted-in jobs add `contact_sheet:{path,bytes,width,
  height,tiles,cols,rows,tile_width,tile_height,frame_indices,ms}`; jobs without it create neither
  the file nor the field.
- **glTF loop/range + poseBlend** — `wrapTime(animation,time,opts)` and `pose(t,animation,opts)`
  support clamp/repeat/pingpong within `0 <= start < end <= duration`; invalid loop/range/time fail
  with explicit errors. `poseBlend(clips)` accepts 1..=8 clips; translation/scale/morph weights are
  weighted linear averages and rotations are shortest-path weighted nlerp normalized in clip order
  (single clip delegates to `pose` bit-identically). Host op `__hw.gltfPoseBlend` validates finite
  time, finite weight >= 0 and positive finite sum; deform runs once through the existing
  `apply_gltf_deform`.
- **Camera up** — `hw.kit.camera({..., up})` forwards `up` (default `[0,1,0]`); non-finite values
  fail in the host number validation (`num_at`/`opt_vec3`; `hw: up must be a finite number`), zero vectors fail as `hw: kit.camera up
  must be a finite non-zero vector`, view-parallel vectors fail as `hw: kit.camera up must not be
  parallel to the view direction`. View matrix and basis share the same up; default path is
  unchanged.
- **MCP surface** — `hwaro_render` schema adds `width`/`height` (integer 1..=4096) and
  `contact_sheet` (tiles 1..=32, tile_width 16..=512, cols 1..=8, additionalProperties false),
  echoes width/height/contact_sheet, and updates the script description/instructions for hw.kit,
  `pose`/`wrapTime`/`poseBlend`, `renderFramePng`, `frames`. `hwaro_result` adds
  `frames_dir`, `artifacts_dir`, `frame_pattern`, `png_count`, `contact_sheet` (+exists),
  `js_log_lines`, `js_log_tail` (last 20 lines), `texture_bytes`; failed jobs return
  `ok:false` with `isError:true`, terminal `error`, and `note:"job failed (terminal)"`
  (no poll guidance).
- **hwagent** — `--sheet-tiles N --sheet-tile-width W --sheet-cols C` send `contact_sheet`
  (omitted fields default 12/160), copy `contact_sheet.png` into `--out`, and add the
  `contact_sheet` object/check to `summary.json`. `--expect-same A,B` declares intentional
  identical frame md5 pairs (stage10 t0=t1); `--min-nonbg-pct P` overrides the legacy 1/3
  non-background sample threshold; FRAME log counting accepts any `<TAG> FRAME ...` line.
  `--run-root` must be the daemon's root when using an existing daemon socket.
- **Verification helper** — `target/release/examples/mcp_stage10`: `sheet <png> <artifacts_dir>
  <frames> <tiles> <tile_width> <cols>` checks every sheet pixel against the nearest-neighbour
  formula and result.json metadata; `pixel <png> <x> <y> <r> <g> <b> [tol]` checks one colour;
  `mcp <hwarod> <root>` drives real stdio JSON-RPC and cleans its root socket.
- **Scene/smoke** — `scenes/stage10_scene.js` (8 frames: single pose/blend, TRS blend, skin blend,
  morph blend, top-down/roll camera up, pose repeat; logs S10 WRAP/WRAP_POSE/BLEND_TRS/FRAME),
  `scenes/stage10_negative_scene.js` (seed-selected negative call), and `smoke_stage10.sh`
  (self namespace `run/stage10_*`/`artifacts/stage10*`, zero interpreter/JSON-processor tokens,
  last line `STAGE10 SMOKE OK`). Smoke covers: 2 full renders 8/8 PNG md5 + sheet md5; sheet
  metadata/tile pixels error 0; results frame_pattern/contact_sheet fields; t0/t1 md5 identical;
  exact S10 log lines; pixel checks for skin center `51,204,102`, morph shift (+x/+y via edge
  probes), top-down red top-right / green bottom-left, rolled red top / green right; contact_sheet
  off creates no file/field; 6 bad contact_sheet configs rejected with daemon survival; 8 negative
  animation/camera errors with later normal job done; hwagent `HAGENT OK` + copied sheet/summary
  check; MCP stdio `MCP10 OK pass=14 fail=0` and root cleanup.
- **Measured (2026-12-15, Apple M1)** — `cargo test --release` 38 passed, 0 failed; `bash
  smoke_stage10.sh` exit 0 `STAGE10 SMOKE OK`; 320x240 8-frame sheet 128x96 / 536 B / md5
  `b0998f860ed838ef7f7739b4f14e657a` / indices [0,2,4,7]; t0=t1 md5
  `752f65e931c049a2b4f645eb699ce422`; hwagent summary contact_sheet md5 same; `BASELINE OK (4)`;
  `MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573
  fps=24/1`; `TEAR CONTRACT OK (7)`; all older smoke scripts OK. Khronos 10-sample cache
  (`run/gltf_probe/samples`) was absent this round, so that probe was not re-run (unverified).
- **Limits** — no text/frame-number labels or GIF/thumbnails; sheet PNG md5 is build/machine-specific
  (only same-machine 2-render md5 is gated, not in baseline manifest); memory-cap "exceed" is
  unreachable under the current 4096 dimension caps (max estimate equals 128 MiB); non-finite up is
  rejected by host number validation (`num_at`/`opt_vec3`) before camera_op's checks; poseBlend is limited to 1..=8
  clips and keeps the CPU deform single-pass/duplicate-primitive limits.

## Stage 11: opt-in clay/toon shading, depth outline, SSAA

Plan: `docs/design/stage11-plan.md`. All additions are opt-in; frames that never call `hw.kit.clay`
and never pass `postFX` `aa`/`outline` keep the legacy path, logs, baseline md5 and old smoke
strings unchanged. No new dependency; `Cargo.toml` only registers the `stage11_check` example and
`Cargo.lock` is unchanged.

- **`hw.kit.clay(opts)`** — host op `__hw.clay`, global sticky `State.clay_cfg`.
  `{toon: false|true|{bands,softness}, clay: false|true|{grain,grainScale,wrap,rim}}`. Defaults:
  toon off (bands 3, softness 0.12), clay off (grain 0.25, grainScale 9, wrap 0.35, rim 0.15).
  `true` resets to defaults; an object sets `on=true` and updates only named fields; omitted fields
  keep stored values; all fields validate before one atomic commit; identical re-call logs nothing.
  Returns `{ok,toon,bands,softness,clay,wrap,grain,grainScale,rim}`. First successful call per job
  logs `CLAY11_UNIFORM bytes=32 binding=1` once; every real change logs
  `CLAY11 toon=<on|off> bands=<int> softness=<f32> clay=<on|off> wrap=<f32> grain=<f32> grainScale=<f32> rim=<f32>`
  (stored values, even when off). Validation errors: `hw: kit.clay expects an options object`,
  `... toon bands must be an integer within 2..=8`, `... toon softness must be within 0..=0.5`,
  `... toon must be a boolean or object`, `... clay grain must be within 0..=1`,
  `... clay grainScale must be within 0.5..=64`, `... clay wrap must be within 0..=1`,
  `... clay rim must be within 0..=1`, `... clay must be a boolean or object`.
- **`hw.kit.postFX(cv, {..., aa, outline})`** — prelude forwards `aa`/`outline` only when explicitly
  present; `postFX` replaces the whole per-canvas FX/HDR/finish config. `aa`: integer 1..=4
  (default 1); before commit the canvas size is checked against `w*aa > 8192 || h*aa > 8192`
  (`hw: postFX aa <aa> internal size <W>x<H> exceeds 8192`); bad value:
  `hw: postFX aa must be an integer within 1..=4`. `outline`: omitted/null/false = off; `true` =
  `{width:2, color:[0.08,0.07,0.10], threshold:0.08}`; object overrides fields. `width` integer
  1..=8, `color` [r,g,b] finite 0..=1, `threshold` 0.01..=1; errors are
  `hw: postFX outline width must be an integer within 1..=8`,
  `hw: postFX outline color must be [r,g,b] within 0..=1`,
  `hw: postFX outline threshold must be within 0.01..=1`,
  `hw: postFX outline must be a boolean or object`. Return object adds `aa` (number) and
  `outline` (bool). While finish is active, a change logs once per frame:
  `FINISH11 aa=<n> outline=<on|off> width=<w> threshold=<t> color=<r>,<g>,<b>` (outline off prints
  zeros); switching finish off resets the logged state silently.
- **Formulas and scope (plan §2.1)** — `ClayU` is a separate 32-byte uniform at group 0 binding 1
  (`c0=[style_on,toon_on,bands,softness]`, `c1=[wrap_eff,grain_eff,scale_eff,rim_eff]`; toon-only
  writes `[0,0,9,0]`). The existing per-draw uniform stays 480 B (`PBR9_UNIFORM bytes=480`
  unchanged); each fragment branches on `clay.c0.x > 0.5`, and the else branch is the original
  arithmetic. `clay_albedo(base,wp) = base * (1 + (value_noise(wp*scale) - 0.5) * grain)`, with the
  fixed 32-bit hash (`wrapping_mul/add`, shifts 13/16/15/13, `>>8 / 16777215`) and fixed
  trilinear mix order x->y->z; `toon(x)` = `(floor(t)+smoothstep(0.5-s,0.5+s,frac(t)))/bands`
  for `t=clamp(x,0,1)*bands`, `s=max(softness,0.0001)`; `clay_light` uses
  `d=max((dot(n,L)+wrap)/(1+wrap),0)*vis`, optional toon, `k=ambient+(1-ambient)*d*intensity`,
  and `rgb = albedo*light_rgb*k + albedo*light_rgb*rim*pow(1-max(dot(n,V),0),3)*0.5`.
  Legacy clay covers the six entries `fs3`, `fs3t`, `fs3td`, `fs3_shadow`, `fs3t_shadow`,
  `fs3td_shadow` (base = sampled colour; adds `b*emissive`; existing specular highlight kept,
  shadow variants use `hw_spec_vis`). PBR clay covers `fs3p` and `fs3p_shadow` via `hw_clay_pbr`:
  it samples base/normal/occlusion/emissive and the TBN normal map only; **metallic-roughness,
  BRDF/GGX, extra lights, IBL and metallic/roughness specular are not used under clay**;
  alpha/MASK/BLEND wrapper handling stays in `fs3p`. The Rust CPU mirror in `stage11_check`
  reproduces the same hash/noise ops.
- **SSAA/outline pipeline** — `finish.on() = aa > 1 || outline.is_some()`; when false no pass, no
  allocation and no log changes. When true, at most 3 submits per frame with fixed order and fixed
  sum order:
  1. scene submit #1: `aa>1` renders into transient SSAA colour+depth (`W*aa` x `H*aa`) and
     includes an optional depth min-resolve into `R32Float depth_lin`; `aa==1` renders into a
     transient base at output size and reuses `cv.depth`; the shadow pass (if any) stays in submit
     #1. `ss_depth` is destroyed and uncharged right after submit #1.
  2. colour resolve submit #2 (only `aa>1`): `fsresolve` box-averages `s*s` `textureLoad`
     samples into output-size base; `ss_tex` is destroyed and uncharged after.
  3. post/outline submit #3: HDR (with optional half-res bloom; `cv.hdr_tex` is not allocated) or
     legacy FX writes into a transient `graded` when an outline follows, else into the canvas;
     the depth-based outline pass then writes the canvas. `fsoutline` takes 4 depth taps at
     `±width` (clamped), linearises with `near*far / max(far - z*(far-near),1e-4)` using near/far
     from the first draw camera (default 0.1/200), and writes the outline colour when the max
     relative depth difference exceeds `threshold`. It is a depth-based **3D** pass: 2D `hw.tri`
     does not write depth and is not outlined; it runs after tonemap/grade so the colour is exact
     display-space. Readback always copies the final canvas; transient textures are destroyed and
     uncharged after readback. All transient bytes are charged to the same 128 MiB cap
     (`texture_budget_exceeded: finish <name> <W>x<H> needs <n> bytes, job already holds <held> bytes, cap is <cap> bytes`).
- **Waivers** — active clay frames log `CLAY11_WAIVER clay/toon shading active; analytic pixel
  self-check waived; smoke_stage11 asserts the pixels` once per canvas; active finish frames log
  `FINISH11_WAIVER finish passes active (aa or outline); analytic pixel self-check waived;
  smoke_stage11 asserts the pixels` once per canvas. Those frames report `ok=true` with
  center/corner kept as real reference pixels; scenes still throw on `!info.ok`.
- **Verification helper/scenes/smoke** — `examples/stage11_check.rs` (std+`png`, no serde) provides
  `pixel`, `dims`, `toon`, `wrap`, `rim`, `grain` (CPU hash/noise mirror), `outline`, `box`, `diff`,
  `same` plus `outline_postfx`, `blended`, `pixdiff`, `brighter`. `scenes/stage11_scene.js` is
  22 deterministic frames at 320x240 (t0 legacy, t1 invalid-call try/catch + reset identical,
  t2 toon sphere, t3 wrap cube, t4/t5 rim off/on, t6 grain cube, t7/t8 legacy textured glTF clay
  off/on (`clay_tex_off`/`clay_tex_on`), t9-t14 outline width/postFX/aa2 HDR/bloom, t15 restore identical, t16/t17
  `gltf_pbr9_roughness.glb` PBR clay off/on, t18/t19 clay+legacy shadow plane/cube off/on,
  t20/t21 PBR clay shadow off/on `fs3p_shadow` branch identical to t17).
  `scenes/stage11_hd_scene.js` renders one 1920x1080 worst-case finish frame (aa=2, outline
  width=2, shadow, bloom, clay+toon) for the budget measurement. `scenes/stage11_aa_scene.js`
  renders a 2D white triangle + red sphere + green cube with aa=2/4/1 at 320x240/160x120/640x480.
  `scenes/stage11_negative_scene.js` selects 18 invalid calls by seed. `smoke_stage11.sh` uses
  only `run/stage11_*` and `artifacts/stage11`, has zero external interpreter/JSON-processor
  tokens, and ends with `STAGE11 SMOKE OK`.
- **Measured (2026-12-15, MacBook Air M1)** — `cargo test --release` **42 passed, 0 failed**;
  `bash smoke_stage11.sh` exit 0 `STAGE11 SMOKE OK` (메인 재검증 6.68 s, 실행마다 변동; 이전 메인 회차 6.38 s, 워커 회차 ~7 s; log `run/stage11_smoke_main.log`);
  main scene 22/22 PNG md5 identical across 2 renders, t0=t1=t15 md5
  `f4815582340e7b967b853ae1c9d1d34b`, distinct md5 count 18; `CLAY11_UNIFORM` exactly 1, 11
  `CLAY11 toon=` state lines, 4 `FINISH11 aa=` lines (aa=1 width1/width2, aa=2 width1),
  `CLAY11_WAIVER`=1, `FINISH11_WAIVER`=1, `S11 NEG_CAUGHT` yes x2, 22 `S11 FRAME` probes;
  toon levels `[768,2658,5883,4913]` total 14592 mid ratio 0.0254; wrap center (153,96,57)
  k=0.75; rim center max diff 1, edge bright pixels 3899 (max gain 62.0); grain 3600 px CPU mirror
  max diff 1, red variance 692.99; glTF clay diff 23331 px; outline w1 588 px / w2 1168 px
  (ratio >1.5), 0 non-outline changes, 0 outside frontier, center same; t12 center (25,58,66),
  t13 center (46,111,127), t14 center (51,229,255), t14 vs t9 bloom halo at (198,120) +13.0 avg;
  PBR clay (`gltf_pbr9_roughness.glb`) t17 four MR patches (128,90)/(192,90)/(128,150)/(192,150)
  all (224,224,224) vs wrap k=0.878178 tol 4 (uniform, MR ignored), t16/t17 diff 16384 px,
  t20/t21 PBR clay shadow off/on branches identical to t17; clay+legacy shadow t19 dark plane
  (109,118) = (51,54,57) = base*0.25, lit plane (160,200) = (136,145,153) = k 0.667814 in both
  t18/t19 (t18 also lit at 109,118), t18/t19 diff 4876 px;
  AA 320 md5 `2cc432abbaf9a4656816a289037084fc` and 160 md5
  `696b65354a17ca396061351bd4745f2b` (2 renders each); blended 320=679 / 160=510; box
  320->640 and 160->640 max diff 0.500 <= 2; 18/18 negative seeds failed with named errors, ping
  and normal render done; perf reference 320x240 22f `render_ms=71`, 1080p aa=2 outline HDR 1f
  `render_ms=48` (main re-run; measured after transient frees `texture_bytes=16588800`); 1080p worst-case
  `scenes/stage11_hd_scene.js` (aa=2 + outline width=2 + shadow + bloom + clay/toon) 2 renders
  done, both 1920x1080, PNG md5 `1830b4d1da2478a91f75a713dd2a2b74` identical,
  `render_ms=195/194` avg 194 (timing varies per run; earlier main run 194/194, worker runs 191/193, 195/196), `texture_bytes=24930304` (< 128 MiB), js_log has
  `FINISH11 aa=2 outline=on width=2`, `CLAY11_WAIVER`, `FINISH11_WAIVER`;
  `BASELINE OK (4)`;
  `MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573`;
  `TEAR CONTRACT OK (7)`; all 13 older smokes OK (`run/stage11_old_*.log`); asset md5
  `325549f2...`/`17c11ec8...`/`01cad277...` and `baseline/manifest.json` unchanged; `Cargo.lock`
  unchanged; `git diff --check` clean.
- **Defect caught and fixed** — the first verification run of an `aa=1` outline-only frame (no
  HDR/FX) panicked in the finish path at `post_target` selection because it unwrapped `graded_view`
  whenever `outline` was set, even though no post pass had allocated it. Fixed to unwrap only when
  `oc.is_some() && post_active`; smoke and all gates re-run afterward.
- **Unverified / limits** — `gltf_tex.glb` is a baseColor-only OPAQUE material
  (`needs_pbr=false`), so t7/t8 (`clay_tex_off`/`clay_tex_on`) exercise the legacy textured clay path; the PBR clay path
  (`fs3p`/`fs3p_shadow`) is verified with `gltf_pbr9_roughness.glb` (base white,
  metallic-roughness only; t16/t17 `fs3p`, t20/t21 `fs3p_shadow` with no occluder so vis=1),
  but PBR clay with non-white normal/occlusion/emissive maps or textured PBR clay remains
  unverified beyond this fixture. `outline` is depth-based 3D-only (2D `hw.tri` excluded, first
  draw camera near/far), `aa` is 1..=4 with internal <=8192 and the 128 MiB budget, and finish
  frames pay transient allocations plus up to 3 submits per frame. On an early-return finish error
  (budget exceed etc., job-failure path) transient bytes already charged for that frame may stay
  uncharged-back until the engine/daemon restarts. The 1080p worst-case sample
  (aa=2 + outline + shadow + bloom + clay/toon) is measured/verified at 1920x1080 only; higher
  resolutions, aa=3/4 combinations, and shadow+finish at other resolutions remain unverified.
