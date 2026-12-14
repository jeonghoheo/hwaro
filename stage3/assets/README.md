# stage3/assets

Files kept in-tree because the smokes render them (Stage 6 fixtures are listed separately below):

| file | source | licence |
| --- | --- | --- |
| `Box.glb` (1664 bytes) | [Khronos glTF-Sample-Assets `Models/Box/glTF-Binary/Box.glb`](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/Box/glTF-Binary/Box.glb) | CC BY 4.0, © 2017 Cesium — https://creativecommons.org/licenses/by/4.0/ |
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

The eight negative fixtures (JPEG mime, image uri, BLEND, normalTexture, missing TEXCOORD_0,
weights path, unknown interpolation, non-uniform animated scale) are generated on demand into
`run/gltfext_neg/` by `python3 tools/make_gltf_fixtures.py --negatives run/gltfext_neg`; they are
not committed. Each one fails its job with the loader error named in that script's docstring.