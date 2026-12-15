# stage3/assets

Files kept in-tree because the smokes render them (Stage 6/7 authored fixtures are listed separately below):

| file | source | licence |
| --- | --- | --- |
| `Box.glb` (1664 bytes) | [Khronos glTF-Sample-Assets `Models/Box/glTF-Binary/Box.glb`](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/Box/glTF-Binary/Box.glb) | CC BY 4.0, © 2017 Cesium — https://creativecommons.org/licenses/by/4.0/ |
| `BoxTextured.glb` (5956 bytes) | [Khronos glTF-Sample-Assets `Models/BoxTextured/glTF-Binary/BoxTextured.glb`](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/BoxTextured/glTF-Binary/BoxTextured.glb) | CC BY 4.0, © 2017 Cesium — https://creativecommons.org/licenses/by/4.0/ |
| `BoxAnimated.glb` (11944 bytes) | [Khronos glTF-Sample-Assets `Models/BoxAnimated/glTF-Binary/BoxAnimated.glb`](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/BoxAnimated/glTF-Binary/BoxAnimated.glb) | CC BY 4.0, © 2017 Cesium — https://creativecommons.org/licenses/by/4.0/ |
| `tex_checker.png` (182 bytes) | authored here: 64x64 RGBA, 8 px cells, grey 235/58, opaque, written with `python3` + `zlib` | none needed |
| `tex_hf512.png` (395,066 bytes) | authored here: 512x512 RGBA high-frequency greyscale noise (every pixel differs), written with `python3` + `zlib`; fixture for the mip-chain test | none needed |

What the file contains: one mesh, one primitive, 24 vertices / 12 triangles, `POSITION` + `NORMAL`,
`unsigned_short` indices, one material with `baseColorFactor = [0.8, 0, 0, 1]`, and a single root
node that rotates the geometry by -90° about X (`matrix` form). That is the Stage 3 subset;
the file doubles as the fixture for the loader's own unit tests and for `smoke_gltf.sh`.

Path rule: scene scripts address assets relative to the stage3 root (`hw.kit.gltf("assets/Box.glb")`).
Anything absolute or reaching outside the stage3 root (`..`) is rejected before the file is opened.

The checker is the fixture for the texture path: 8 px cells make the sampled texel obvious in a
downscaled frame. Rebuild md5 is `2ab173aa29a62e21bfd838cebfabd6bf`.

`BoxTextured.glb` (md5 `81b635f879b8095e5eba7d255cabb3ab`) is the Khronos `BoxTextured` sample
unchanged (COLLADA2GLTF): one cube primitive with `TEXCOORD_0` and an embedded 256x256 8-bit
**palette** PNG (color type 3, 32-entry PLTE, uv 0..6 tiles). Its sampler uses `magFilter=9729`
(linear), `minFilter=9986` (NearestMipmapLinear), wrap repeat — the loader builds the full 9-level mip
chain (`level0=262144` bytes, `bytes=349524` for the chain) and uploads it `Rgba8UnormSrgb`. It is
the rendered glTF *Mipmap* sampler fixture of `smoke_gltfhard.sh`.

`BoxAnimated.glb` (md5 `98dc0ea4fd7fd556ff1c250d5dd2087b`) is the Khronos `BoxAnimated` sample
unchanged (COLLADA2GLTF): an inner box (mesh 0, child of node 2 under nodes 0/1) and a static outer
box (mesh 1, node 3), both `baseColorFactor`-only materials, plus one **unnamed** animation of
duration ≈3.70833 s: node 2 rotation LINEAR over 1.25..2.5 s (identity → 180° about X) and node 0
translation LINEAR over 0..3.70833 s (y: 0 → 2.52 → 2.52 → 0). `smoke_gltfhard.sh` renders pose
frames and checks them against these keys.

### Stage 6 glTF fixtures (`gltf_*.glb`)

All four are authored here by `tools/make_gltf_fixtures.py` (python3 standard library only,
deterministic; rerunning reproduces the md5 below). They are the checked-in inputs of
`smoke_gltfext.sh`; the script's comments and the generator docstring document the texel layout,
node placement and animation keys the smoke derives its expectations from.

| file | md5 | content |
| --- | --- | --- |
| `gltf_tex.glb` (1840 bytes) | `026281048ee754edbbacf61cb594dc8f` | two quads sharing one embedded 8x8 quadrant PNG (nearest/clamp); baseColorFactor [1,1,1,1] and [0.5,1,0.5,1] |
| `gltf_wrap.glb` (1956 bytes) | `3e261f85a55df92092c1ec156fc7135e` | the same image on clamp and repeat samplers, uv 0..2 |
| `gltf_anim.glb` (2060 bytes) | `3a6c2b6d2cbd3c779f395ac4ea8f1248` | parent/child hierarchy with 1 s Move (translation), Spin (rotation slerp) and Pulse (CUBICSPLINE scale) |
| `gltf_anim_tex.glb` (2016 bytes) | `ae16b124a0fe601dfb0c5f5c4eef9fb6` | textured quad under an animated parent (texture survives animation) |

### Stage 7 glTF fixtures (`gltf_*.glb`)

All eight are authored here by `tools/make_gltf_fixtures.py` (python3 standard library only,
deterministic; rerunning reproduces the md5 below). They are the checked-in inputs of
`smoke_gltf7.sh`; the generator docstring documents their texel layouts.

| file | md5 | content |
| --- | --- | --- |
| `gltf_jpeg.glb` (2084 bytes) | `4ea7bc58c26ade5f75020cf3168b86a5` | 1.7x1.7 quad, embedded 16x16 JPEG baseColor (left red, right blue-ish), baseColorFactor white; legacy non-PBR path |
| `gltf_camera.glb` (1648 bytes) | `3ebdbf71681194ab05211e5f401cfe03` | textured quad with quadrant PNG + `cameras[]` perspective entry (accepted and ignored) |
| `gltf_alpha_mask.glb` (1576 bytes) | `939ff9f1bd37c62a7a75e1e614736872` | 8x8 RGBA baseColor PNG, left alpha 255 / right alpha 0, alphaMode MASK cutoff 0.5, PBR path |
| `gltf_alpha_blend.glb` (1576 bytes) | `d7463e9923dce9a1d8412dd0ffc2d39f` | 8x8 RGBA baseColor PNG, alpha 128, alphaMode BLEND, doubleSided true, PBR blend path |
| `gltf_pbr_mr.glb` (1548 bytes) | `606f3ecdff8da12d8e1980922c5a0074` | metallicRoughness PNG: left metal 0/rough 1, right metal 1/rough 64/255 |
| `gltf_pbr_occlusion.glb` (1552 bytes) | `69b2563cb1163d9242a271f994e49a63` | occlusion PNG grey 128 with occlusion strength 0.5 |
| `gltf_pbr_emissive.glb` (1564 bytes) | `38460f8ee478d8f48d4115272776922c` | emissive PNG (255,128,0) with emissiveFactor [0.5,0.5,0.5] and black baseColor |
| `gltf_pbr_normal.glb` (1548 bytes) | `f30a9fed2678d61584e93bfcac43d668` | normal PNG: left flat (128,128,255), right tilted (200,100,255) |

The nine negative fixtures (3 Stage 6 rejections replaced by Stage 7 ones — JPEG mime, BLEND and
normalTexture are now supported — so the set is `neg_webp_mime.glb` image/webp,
`neg_image_uri.glb` image.uri, `neg_alpha_invalid.glb` alphaMode INVALID, `neg_texcoord1.glb`
normalTexture texCoord 1, `neg_missing_texcoord.glb`, `neg_anim_weights.glb`,
`neg_anim_interpolation.glb`, `neg_anim_scale_nonuniform.glb`, and `neg_texture_budget.glb`
embedded-texture budget overflow via two 4096x4096 solid PNGs (134,217,728 B = 128 MiB) at the 128 MiB cap + canvas) are generated
on demand into `run/gltfext_neg/` by `python3 tools/make_gltf_fixtures.py --negatives run/gltfext_neg`;
they are not committed. Each one fails its job with the loader error named in that script's docstring
(`neg_texture_budget.glb` → `texture_budget_exceeded`).

### Stage 8 glTF fixtures (`gltf_skin*.glb`, `gltf_morph*.glb`)

All five are authored here by `tools/make_gltf_fixtures.py` (python3 standard library only,
deterministic; rerunning reproduces the md5 below). They are the checked-in inputs of
`smoke_gltf8.sh`.

| file | md5 | content |
| --- | --- | --- |
| `gltf_skin.glb` | `56be34573e3ae5c3e396a453ff14891e` | 2-bone indexed two-quad strip, NORMAL +Z, `JOINTS_0` u16, `WEIGHTS_0` f32, 2 identity-at-rest IBM translations, 1 s LINEAR joint rotation (90° about Z around pivot x=0.5) |
| `gltf_skin_flat.glb` | `62e85b328ed7045ee779d7b140160d0f` | same geometry/algorithm without NORMAL (flat-normal expansion) and non-indexed, `JOINTS_0` u16, normalized u8 `WEIGHTS_0` — the Fox path |
| `gltf_morph.glb` | `e57c89457d82833827f64073fb8e1c3c` | quad with 2 morph targets (POSITION deltas +0.4 x / +0.4 y; NORMAL deltas [1,0,0] / [0,1,0] tilt +Z to normalize([1,1,1]) at weights [1,1]), mesh weights [0,0], 1 s LINEAR weights channel (keys [0,0] -> [1,1]) |
| `gltf_morph_cubic.glb` | `37e5f20a9a353652d3af1496080ebf1c` | quad with 1 morph target (POSITION/NORMAL deltas), 2-key CUBICSPLINE weights `[in,value,out]` giving weight 0.625 at t=0.5 |
| `gltf_morph_skin.glb` | `a4ccfc77d6e11adba8835251102caa6e` | static combined fixture: node weights [1] override mesh weights [0], local morph (+0.4 x) then 90° Z single-bone skin |

The Stage 8 negative fixtures (10: `neg_skin_joints1.glb` `JOINTS_1`/`WEIGHTS_1`,
`neg_skin_bad_ibm_count.glb` IBM count, `neg_skin_joint_oob.glb` joint index,
`neg_skin_weight_negative.glb`, `neg_skin_weights_count.glb`,
`neg_morph_target_count_mismatch.glb`, `neg_morph_weights_scalar_count.glb`,
`neg_morph_weights_cubic_count.glb`, `neg_morph_node_weights_len.glb`,
`neg_skin_multi_instance_conflict.glb`) are generated on demand into `run/gltf8_neg/` by
`python3 tools/make_gltf_fixtures.py --negatives run/gltf8_neg`; they are not committed.

### Stage 9 glTF fixtures (`gltf_pbr9_*.glb`)

All three are authored here by `tools/make_gltf_fixtures.py` (python3 standard library only,
deterministic; rerunning reproduces the md5 below). They are the checked-in inputs of
`smoke_pbr9.sh`.

| file | md5 | content |
| --- | --- | --- |
| `gltf_pbr9_roughness.glb` (1592 bytes) | `ac014b6322a03dae0bcfcc770519c17b` | 2.0x2.0 quad, 8x8 linear metallicRoughness PNG: 4 roughness columns (G=26/89/166/255) x metallic rows (top B=0, bottom B=255), base white, factors 1 |
| `gltf_pbr9_blend2.glb` (1996 bytes) | `c2b7940eb723e86a677030e64633c9f3` | two 1.6x1.6 BLEND quads as separate mesh nodes (near z=+0.5 red, far z=0 blue), alpha 0.5, doubleSided, shared linear MR texture (rough 1, metal 0) |
| `gltf_pbr9_mask_shadow.glb` (1608 bytes) | `a71697656e2acd3ab17dade31937efd4` | 1.7x1.7 quad, 8x8 RGBA baseColor PNG RGB (255,100,0), left alpha 255 / right alpha 0, alphaMode MASK cutoff 0.5, metallic 0, roughness 1 |