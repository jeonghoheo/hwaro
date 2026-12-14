# stage3/assets

Two files, kept in-tree because the smokes render them:

| file | source | licence |
| --- | --- | --- |
| `Box.glb` (1664 bytes) | [Khronos glTF-Sample-Assets `Models/Box/glTF-Binary/Box.glb`](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/Box/glTF-Binary/Box.glb) | CC BY 4.0, © 2017 Cesium — https://creativecommons.org/licenses/by/4.0/ |
| `tex_checker.png` (182 bytes) | authored here: 64x64 RGBA, 8 px cells, grey 235/58, opaque, written with `python3` + `zlib` | none needed |
| `tex_hf512.png` (395,066 bytes) | authored here: 512x512 RGBA high-frequency greyscale noise (every pixel differs), written with `python3` + `zlib`; fixture for the mip-chain test | none needed |

What the file contains: one mesh, one primitive, 24 vertices / 12 triangles, `POSITION` + `NORMAL`,
`unsigned_short` indices, one material with `baseColorFactor = [0.8, 0, 0, 1]`, and a single root
node that rotates the geometry by -90° about X (`matrix` form). That is exactly the subset
`src/glb.rs` accepts, so the file doubles as the fixture for the loader's own unit tests and for
`smoke_gltf.sh`.

Path rule: scene scripts address assets relative to the stage3 root (`hw.kit.gltf("assets/Box.glb")`).
Anything absolute or reaching outside the stage3 root (`..`) is rejected before the file is opened.

The checker is the fixture for the texture path: 8 px cells make the sampled texel obvious in a
downscaled frame. Rebuild md5 is `2ab173aa29a62e21bfd838cebfabd6bf`.