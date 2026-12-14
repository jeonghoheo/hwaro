#!/usr/bin/env python3
"""Deterministic fixture generator for Stage 6 glTF tests.

Writes the checked-in positive fixtures under stage3/assets/ and, with --negatives DIR,
the rejection fixtures the smoke submits as jobs. Only the Python standard library is used;
the bytes depend only on this file, so rerunning it reproduces the same md5.

Positive fixture structure (what smoke_gltfext.sh derives its expectations from)
--------------------------------------------------------------------------------
Common embedded image: 8x8 RGBA PNG (`make_png`). Texels are 2x2 quadrants plus a grey
block, all sRGB encoded:
  TL (x<4, y<4) red (255,0,0)      TR (x>=4, y<4) green (0,255,0)
  BL (x<4, y>=4) blue (0,0,255)    BR (x>=4, y>=4) yellow (255,255,0)
  centre x,y in {3,4}: grey (128,128,128)  -> 8-bit grey proves the sRGB->linear decode
glTF uv origin is top-left (u right, v down), matching WebGPU: u=0 left, v=0 top.
The quad geometry is [-0.85,0.85]^2 at z=0 with NORMAL +Z, indices two triangles.

gltf_tex.glb: nodes "left" (-1.05,0,0) and "right" (+1.05,0,0), uv 0..1. One image and one
  texture with a nearest/clamp sampler are shared by both materials; baseColorFactor is
  [1,1,1,1] left and [0.5,1,0.5,1] right. 8x8 image => level0 256 bytes, no mip chain.
gltf_wrap.glb: nodes "clamp" (-1.05,0,0) and "repeat" (+1.05,0,0), same image, uv 0..2.
  Texture 0 uses clamp, texture 1 uses repeat (two uploads because the sampler differs).
  At uv u=1.25 the clamp quad samples the last column (u=1) while repeat samples column 2.
gltf_anim.glb: parent "rig" (children [1]) -> child "mesh_node" (mesh 0), a 1.2x0.6 quad.
  Keys: one input accessor [0,1] seconds for every sampler.
  "Move"  node 0 translation LINEAR  (-1,0,0) -> (+1,0,0)
  "Spin"  node 1 rotation    LINEAR  identity -> 90 deg about +Z (slerp gives 45 deg at 0.5)
  "Pulse" node 1 scale       CUBICSPLINE zero tangents 1 -> 1.5 (value at 0.5 is 1.25)
  Material baseColorFactor [0.8,0.8,0.8,1].  No image/texture. duration 1 s.
gltf_anim_tex.glb: parent "mover" (-0.6,0,0) -> child "quad" (mesh 0), the same 1.7x1.7
  textured quad and shared image; animation "Move" moves the parent -0.6 -> +0.6 over 1 s.

Negative fixtures (--negatives DIR; each must make the job fail with the named message):
  neg_jpeg_mime.glb            mimeType image/jpeg          -> "image/jpeg"
  neg_image_uri.glb            image.uri (external/data)    -> "uri"
  neg_alpha_blend.glb          alphaMode BLEND               -> "BLEND"
  neg_normal_texture.glb       material.normalTexture       -> "normalTexture"
  neg_missing_texcoord.glb     baseColorTexture w/o uv      -> "TEXCOORD_0"
  neg_anim_weights.glb         animation path weights       -> "weights"
  neg_anim_interpolation.glb   interpolation BEZIER         -> "interpolation"
  neg_anim_scale_nonuniform.glb scale keys [1,2,1]          -> "uniform world scale"
  neg_texture_budget.glb       4096x4096 solid PNG (~64 MiB) -> "texture_budget_exceeded"
"""
import hashlib
import json
import os
import struct
import sys
import zlib

W = H = 8


def quadrant_rgba(x, y):
    # 2x2 quadrants: TL red, TR green, BL blue, BR yellow; a 2x2 gray (128) block in the centre.
    if x in (3, 4) and y in (3, 4):
        return (128, 128, 128, 255)
    if x < 4 and y < 4:
        return (255, 0, 0, 255)
    if x >= 4 and y < 4:
        return (0, 255, 0, 255)
    if x < 4 and y >= 4:
        return (0, 0, 255, 255)
    return (255, 255, 0, 255)


def make_png():
    rows = bytearray()
    for y in range(H):
        rows.append(0)  # filter type None
        for x in range(W):
            rows.extend(quadrant_rgba(x, y))
    raw = bytes(rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


class BinBuilder:
    def __init__(self):
        self.data = bytearray()
        self.views = []

    def add_view(self, payload, target=None):
        while len(self.data) % 4 != 0:
            self.data.append(0)
        off = len(self.data)
        self.data.extend(payload)
        view = {"buffer": 0, "byteOffset": off, "byteLength": len(payload)}
        if target is not None:
            view["target"] = target
        self.views.append(view)
        return len(self.views) - 1


def f32s(values):
    return struct.pack("<%df" % len(values), *values)


def build_glb(doc, bin_bytes):
    j = json.dumps(doc, separators=(",", ":"), sort_keys=False).encode("utf-8")
    while len(j) % 4 != 0:
        j += b" "
    b = bytes(bin_bytes)
    while len(b) % 4 != 0:
        b += b"\x00"
    total = 12 + 8 + len(j) + (8 + len(b) if b else 0)
    out = bytearray()
    out += struct.pack("<III", 0x46546C67, 2, total)
    out += struct.pack("<II", len(j), 0x4E4F534A) + j
    if b:
        out += struct.pack("<II", len(b), 0x004E4942) + b
    return bytes(out)


def common_geometry(uv_values):
    bb = BinBuilder()
    positions = [
        -0.85, -0.85, 0.0,
        0.85, -0.85, 0.0,
        0.85, 0.85, 0.0,
        -0.85, 0.85, 0.0,
    ]
    normals = [
        0.0, 0.0, 1.0,
        0.0, 0.0, 1.0,
        0.0, 0.0, 1.0,
        0.0, 0.0, 1.0,
    ]
    idx = [0, 1, 2, 0, 2, 3]
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    uv_bv = bb.add_view(f32s(uv_values), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    return bb, positions, pos_bv, nrm_bv, uv_bv, idx_bv


def accessors(pos_count, pos_bv, nrm_bv, uv_bv, idx_bv):
    return [
        {
            "bufferView": pos_bv,
            "componentType": 5126,
            "count": pos_count,
            "type": "VEC3",
            "min": [-0.85, -0.85, 0.0],
            "max": [0.85, 0.85, 0.0],
        },
        {"bufferView": nrm_bv, "componentType": 5126, "count": pos_count, "type": "VEC3"},
        {"bufferView": uv_bv, "componentType": 5126, "count": pos_count, "type": "VEC2"},
        {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
    ]


def make_tex():
    # u=0 left, v=0 top (glTF top-left origin; corner order BL, BR, TR, TL)
    uv = [0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]
    bb, _pos, pos_bv, nrm_bv, uv_bv, idx_bv = common_geometry(uv)
    img_bv = bb.add_view(make_png())
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage6 make_gltf_fixtures.py"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [
            {"name": "left", "mesh": 0, "translation": [-1.05, 0.0, 0.0]},
            {"name": "right", "mesh": 1, "translation": [1.05, 0.0, 0.0]},
        ],
        "meshes": [
            {
                "name": "left_quad",
                "primitives": [
                    {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}
                ],
            },
            {
                "name": "right_quad",
                "primitives": [
                    {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 1}
                ],
            },
        ],
        "materials": [
            {
                "name": "left_mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                },
            },
            {
                "name": "right_mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "baseColorFactor": [0.5, 1.0, 0.5, 1.0],
                },
            },
        ],
        "textures": [{"source": 0, "sampler": 0}],
        "images": [{"name": "quadrants", "bufferView": img_bv, "mimeType": "image/png"}],
        "samplers": [
            {"name": "nearest_clamp", "magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}
        ],
        "accessors": accessors(4, pos_bv, nrm_bv, uv_bv, idx_bv),
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_wrap():
    # uv 0..2 across the quad so one texture tile edge repeats (Repeat) or stretches (ClampToEdge)
    uv = [0.0, 2.0, 2.0, 2.0, 2.0, 0.0, 0.0, 0.0]
    bb, _pos, pos_bv, nrm_bv, uv_bv, idx_bv = common_geometry(uv)
    img_bv = bb.add_view(make_png())
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage6 make_gltf_fixtures.py"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [
            {"name": "clamp", "mesh": 0, "translation": [-1.05, 0.0, 0.0]},
            {"name": "repeat", "mesh": 1, "translation": [1.05, 0.0, 0.0]},
        ],
        "meshes": [
            {
                "name": "clamp_quad",
                "primitives": [
                    {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}
                ],
            },
            {
                "name": "repeat_quad",
                "primitives": [
                    {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 1}
                ],
            },
        ],
        "materials": [
            {
                "name": "clamp_mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                },
            },
            {
                "name": "repeat_mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 1},
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                },
            },
        ],
        "textures": [
            {"source": 0, "sampler": 0},
            {"source": 0, "sampler": 1},
        ],
        "images": [{"name": "quadrants", "bufferView": img_bv, "mimeType": "image/png"}],
        "samplers": [
            {"name": "nearest_clamp", "magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071},
            {"name": "nearest_repeat", "magFilter": 9728, "minFilter": 9728, "wrapS": 10497, "wrapT": 10497},
        ],
        "accessors": accessors(4, pos_bv, nrm_bv, uv_bv, idx_bv),
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_anim():
    # Parent "rig" (translation animated by Move) + child "mesh_node" holding a 1.2 x 0.6 quad.
    # Animations: Move (parent translation LINEAR -1 -> +1), Spin (child rotation LINEAR quaternion
    # 0 -> 90 deg about Z), Pulse (child scale CUBICSPLINE zero tangents 1 -> 1.5). All 1 second.
    bb = BinBuilder()
    hw, hh = 0.6, 0.3
    positions = [-hw, -hh, 0.0, hw, -hh, 0.0, hw, hh, 0.0, -hw, hh, 0.0]
    normals = [0.0, 0.0, 1.0] * 4
    idx = [0, 1, 2, 0, 2, 3]
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    move_bv = bb.add_view(f32s([-1.0, 0.0, 0.0, 1.0, 0.0, 0.0]))
    s = 0.7071067811865476
    spin_bv = bb.add_view(f32s([0.0, 0.0, 0.0, 1.0, 0.0, 0.0, s, s]))
    # CUBICSPLINE: per key [in-tangent, value, out-tangent]; zero tangents -> smooth 1 -> 1.5
    pulse_vals = []
    for k, sc in ((0, 1.0), (1, 1.5)):
        pulse_vals.extend([0.0, 0.0, 0.0])  # in-tangent
        pulse_vals.extend([sc, sc, sc])  # value
        pulse_vals.extend([0.0, 0.0, 0.0])  # out-tangent
    pulse_bv = bb.add_view(f32s(pulse_vals))
    accessors = [
        {
            "bufferView": pos_bv,
            "componentType": 5126,
            "count": 4,
            "type": "VEC3",
            "min": [-hw, -hh, 0.0],
            "max": [hw, hh, 0.0],
        },
        {"bufferView": nrm_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
        {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
        {
            "bufferView": time_bv,
            "componentType": 5126,
            "count": 2,
            "type": "SCALAR",
            "min": [0.0],
            "max": [1.0],
        },
        {"bufferView": move_bv, "componentType": 5126, "count": 2, "type": "VEC3"},
        {"bufferView": spin_bv, "componentType": 5126, "count": 2, "type": "VEC4"},
        {"bufferView": pulse_bv, "componentType": 5126, "count": 6, "type": "VEC3"},
    ]
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage6 make_gltf_fixtures.py"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "rig", "children": [1], "translation": [0.0, 0.0, 0.0]},
            {"name": "mesh_node", "mesh": 0},
        ],
        "meshes": [
            {
                "name": "anim_quad",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {"name": "gray", "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.8, 0.8, 1.0]}}
        ],
        "animations": [
            {
                "name": "Move",
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}],
                "samplers": [{"input": 3, "output": 4, "interpolation": "LINEAR"}],
            },
            {
                "name": "Spin",
                "channels": [{"sampler": 0, "target": {"node": 1, "path": "rotation"}}],
                "samplers": [{"input": 3, "output": 5, "interpolation": "LINEAR"}],
            },
            {
                "name": "Pulse",
                "channels": [{"sampler": 0, "target": {"node": 1, "path": "scale"}}],
                "samplers": [{"input": 3, "output": 6, "interpolation": "CUBICSPLINE"}],
            },
        ],
        "accessors": accessors,
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_anim_tex():
    # S6-A quadrant texture quad (nearest clamp, uv 0..1) under a parent node animated by Move:
    # parent translation LINEAR x -0.6 -> +0.6 over 1 second.
    uv = [0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]
    bb, _pos, pos_bv, nrm_bv, uv_bv, idx_bv = common_geometry(uv)
    img_bv = bb.add_view(make_png())
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    move_bv = bb.add_view(f32s([-0.6, 0.0, 0.0, 0.6, 0.0, 0.0]))
    acc = accessors(4, pos_bv, nrm_bv, uv_bv, idx_bv)
    acc.extend(
        [
            {
                "bufferView": time_bv,
                "componentType": 5126,
                "count": 2,
                "type": "SCALAR",
                "min": [0.0],
                "max": [1.0],
            },
            {"bufferView": move_bv, "componentType": 5126, "count": 2, "type": "VEC3"},
        ]
    )
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage6 make_gltf_fixtures.py"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "mover", "children": [1], "translation": [-0.6, 0.0, 0.0]},
            {"name": "quad", "mesh": 0},
        ],
        "meshes": [
            {
                "name": "anim_tex_quad",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": "tex_mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                },
            }
        ],
        "textures": [{"source": 0, "sampler": 0}],
        "images": [{"name": "quadrants", "bufferView": img_bv, "mimeType": "image/png"}],
        "samplers": [
            {"name": "nearest_clamp", "magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}
        ],
        "animations": [
            {
                "name": "Move",
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}],
                "samplers": [{"input": 4, "output": 5, "interpolation": "LINEAR"}],
            }
        ],
        "accessors": acc,
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


# ---------------------------------------------------------------------------------------------
# negative fixtures: minimal mutations of the positive subset, each tripping one loader check
# ---------------------------------------------------------------------------------------------
def _neg_textured_base():
    """Quad + embedded PNG + one texture/material, valid until a case mutates one field."""
    uv = [0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]
    bb, _pos, pos_bv, nrm_bv, uv_bv, idx_bv = common_geometry(uv)
    img_bv = bb.add_view(make_png())
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage6 make_gltf_fixtures.py (negative)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "quad", "mesh": 0}],
        "meshes": [
            {
                "name": "neg_quad",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": "neg_mat",
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": 0},
                    "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                },
            }
        ],
        "textures": [{"source": 0, "sampler": 0}],
        "images": [{"name": "quadrants", "bufferView": img_bv, "mimeType": "image/png"}],
        "samplers": [{"magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}],
        "accessors": accessors(4, pos_bv, nrm_bv, uv_bv, idx_bv),
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return bb, doc


def make_neg_jpeg_mime():
    bb, doc = _neg_textured_base()
    doc["images"][0]["mimeType"] = "image/jpeg"
    return build_glb(doc, bb.data)


def make_neg_image_uri():
    bb, doc = _neg_textured_base()
    doc["images"][0] = {"name": "external", "uri": "neg.png", "mimeType": "image/png"}
    return build_glb(doc, bb.data)


def make_neg_alpha_blend():
    bb, doc = _neg_textured_base()
    doc["materials"][0]["alphaMode"] = "BLEND"
    return build_glb(doc, bb.data)


def make_neg_normal_texture():
    bb, doc = _neg_textured_base()
    doc["materials"][0]["normalTexture"] = {"index": 0}
    return build_glb(doc, bb.data)


def make_neg_missing_texcoord():
    bb, doc = _neg_textured_base()
    del doc["meshes"][0]["primitives"][0]["attributes"]["TEXCOORD_0"]
    return build_glb(doc, bb.data)


def _neg_anim_base(path, interpolation, output_values):
    """Triangle mesh at node 1, one animation channel targeting node 1 with the given path."""
    bb = BinBuilder()
    positions = [-0.3, -0.2, 0.0, 0.3, -0.2, 0.0, 0.0, 0.3, 0.0]
    normals = [0.0, 0.0, 1.0] * 3
    idx = [0, 1, 2]
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    idx_bv = bb.add_view(struct.pack("<3H", *idx), 34963)
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    out_bv = bb.add_view(f32s(output_values))
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage6 make_gltf_fixtures.py (negative)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "root", "children": [1]}, {"name": "mesh_node", "mesh": 0}],
        "meshes": [{"name": "neg_tri", "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2}]}],
        "animations": [
            {
                "name": "Bad",
                "channels": [{"sampler": 0, "target": {"node": 1, "path": path}}],
                "samplers": [{"input": 3, "output": 4, "interpolation": interpolation}],
            }
        ],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 3, "type": "SCALAR"},
            {"bufferView": time_bv, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"bufferView": out_bv, "componentType": 5126, "count": 2, "type": "VEC3"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_neg_anim_weights():
    return _neg_anim_base("weights", "LINEAR", [0.0, 0.0, 0.0, 0.5, 0.0, 0.0])


def make_neg_anim_interpolation():
    return _neg_anim_base("translation", "BEZIER", [0.0, 0.0, 0.0, 0.5, 0.0, 0.0])


def make_neg_anim_scale_nonuniform():
    # both keys non-uniform so the initial pose(0, 0) already rejects the world scale
    return _neg_anim_base("scale", "LINEAR", [1.0, 2.0, 1.0, 1.0, 2.0, 1.0])


def _solid_png_4096():
    """4096x4096 8-bit RGBA solid PNG, streamed through zlib so generation stays fast/small.
    Decoded size is 4096*4096*4 = 67,108,864 bytes, at the 64 MiB cap by itself; the probe job
    also holds a 64x64 canvas, so the glTF upload exceeds TEXTURE_CAP_BYTES."""
    w = h = 4096
    row = b"\x00" + bytes((32, 64, 128, 255)) * w  # filter None, solid RGBA
    comp = zlib.compressobj(9)
    idat = bytearray()
    for _ in range(h):
        idat.extend(comp.compress(row))
    idat.extend(comp.flush())

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", bytes(idat))
        + chunk(b"IEND", b"")
    )


def make_neg_texture_budget():
    bb, doc = _neg_textured_base()
    img_bv = bb.add_view(_solid_png_4096())
    doc["images"][0]["bufferView"] = img_bv
    doc["buffers"][0]["byteLength"] = len(bb.data)
    return build_glb(doc, bb.data)


NEGATIVES = {
    "neg_jpeg_mime.glb": make_neg_jpeg_mime,
    "neg_image_uri.glb": make_neg_image_uri,
    "neg_alpha_blend.glb": make_neg_alpha_blend,
    "neg_normal_texture.glb": make_neg_normal_texture,
    "neg_missing_texcoord.glb": make_neg_missing_texcoord,
    "neg_anim_weights.glb": make_neg_anim_weights,
    "neg_anim_interpolation.glb": make_neg_anim_interpolation,
    "neg_anim_scale_nonuniform.glb": make_neg_anim_scale_nonuniform,
    "neg_texture_budget.glb": make_neg_texture_budget,
}

def main():
    neg_dir = None
    argv = sys.argv[1:]
    i = 0
    while i < len(argv):
        if argv[i] == "--negatives":
            i += 1
            if i >= len(argv):
                print("usage: make_gltf_fixtures.py [--negatives DIR]")
                return 2
            neg_dir = argv[i]
        elif argv[i] in ("-h", "--help"):
            print("usage: make_gltf_fixtures.py [--negatives DIR]")
            print("writes the four positive fixtures to assets/ and, with --negatives, the 9 negative ones to DIR")
            return 0
        else:
            print("unknown argument: %s" % argv[i])
            return 2
        i += 1

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets = os.path.join(root, "assets")
    os.makedirs(assets, exist_ok=True)
    fixtures = (
        ("gltf_tex.glb", make_tex()),
        ("gltf_wrap.glb", make_wrap()),
        ("gltf_anim.glb", make_anim()),
        ("gltf_anim_tex.glb", make_anim_tex()),
    )
    for name, data in fixtures:
        path = os.path.join(assets, name)
        with open(path, "wb") as f:
            f.write(data)
        print("%s size=%d md5=%s" % (path, len(data), hashlib.md5(data).hexdigest()))

    if neg_dir is not None:
        os.makedirs(neg_dir, exist_ok=True)
        for name, build in NEGATIVES.items():
            data = build()
            path = os.path.join(neg_dir, name)
            with open(path, "wb") as f:
                f.write(data)
            print("%s size=%d md5=%s" % (path, len(data), hashlib.md5(data).hexdigest()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
