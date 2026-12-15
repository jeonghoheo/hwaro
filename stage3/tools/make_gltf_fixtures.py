#!/usr/bin/env python3
"""Deterministic fixture generator for Stage 6/7 glTF tests.

Writes the checked-in positive fixtures under stage3/assets/ and, with --negatives DIR,
the rejection fixtures the smoke submits as jobs. Only the Python standard library is used;
the one embedded JPEG is a fixed base64 constant produced once (16x16, two colour halves),
so the bytes depend only on this file and rerunning it reproduces the same md5.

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

Stage 7 authored positives (single central quad each, small embedded images):
gltf_jpeg.glb: 1.7x1.7 quad, embedded 16x16 JPEG baseColor (left half (220,40,40), right
  half (40,160,220)), baseColorFactor white. Base-colour only => legacy (non-PBR) path.
gltf_camera.glb: 1.7x1.7 textured quad (shared quadrant PNG, baseColorFactor 0.8) plus one
  perspective entry in the "cameras" array (glTF cameras are accepted and ignored).
gltf_alpha_mask.glb: 8x8 RGBA baseColor PNG, RGB (255,100,0), left half alpha 255 / right
  half alpha 0; alphaMode MASK, alphaCutoff 0.5, metallicFactor 0 => PBR path.
gltf_alpha_blend.glb: 8x8 RGBA baseColor PNG, RGB (255,100,0), alpha 128 everywhere;
  alphaMode BLEND, doubleSided true, metallicFactor 0 => PBR blend path.
gltf_pbr_mr.glb: 0.4x0.4 quad, 8x8 metallicRoughness PNG: left (metallic 0, roughness 1),
  right (metallic 1, roughness 64/255 ~= 0.25); metallicFactor 1, roughnessFactor 1,
  baseColorFactor white, no other texture slots.
gltf_pbr_occlusion.glb: 1.7x1.7 quad, 8x8 occlusion PNG solid grey 128; occlusionTexture
  strength 0.5, baseColorFactor white, metallicFactor 0, roughnessFactor 1.
gltf_pbr_emissive.glb: 1.7x1.7 quad, 8x8 emissive PNG solid (255,128,0); emissiveFactor
  [0.5,0.5,0.5], baseColorFactor [0,0,0,1], metallicFactor 0, roughnessFactor 1.
gltf_pbr_normal.glb: 1.7x1.7 quad, 8x8 normal PNG: left flat (128,128,255), right tilted
  (200,100,255); baseColorFactor grey [0.5,0.5,0.5,1], metallicFactor 0, roughnessFactor 1.

Negative fixtures (--negatives DIR; each must make the job fail with the named message):
  neg_webp_mime.glb            mimeType image/webp          -> "image/webp"
  neg_image_uri.glb            image.uri (external/data)    -> "uri"
  neg_alpha_invalid.glb        alphaMode INVALID             -> "alphaMode"
  neg_texcoord1.glb            normalTexture texCoord 1      -> "TEXCOORD_0"
  neg_missing_texcoord.glb     baseColorTexture w/o uv      -> "TEXCOORD_0"
  neg_anim_weights.glb         animation path weights       -> "weights"
  neg_anim_interpolation.glb   interpolation BEZIER         -> "interpolation"
  neg_anim_scale_nonuniform.glb scale keys [1,2,1]          -> "uniform world scale"
  neg_texture_budget.glb       2x 4096x4096 solid PNG (128 MiB decoded) -> "texture_budget_exceeded"
"""
import base64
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
# Stage 7 authored positives (single central quad + small embedded image, base64 JPEG constant)
# ---------------------------------------------------------------------------------------------
# 16x16 JPEG, quality 95, 4:4:4: left half (220,40,40), right half (40,160,220). Generated once
# outside this script and embedded so the generator stays standard-library only.
JPEG_B64 = (
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAIBAQEBAQIBAQECAgICAgQDAgICAgUEBAMEBgUGBgYFBgYGBwkIBgcJBwYGCAsICQoK"
    "CgoKBggLDAsKDAkKCgr/2wBDAQICAgICAgUDAwUKBwYHCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoKCgoK"
    "CgoKCgoKCgr/wAARCAAQABADAREAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUF"
    "BAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVW"
    "V1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi"
    "4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAEC"
    "AxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVm"
    "Z2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq"
    "8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD53r8HP9aD6Ur/AFAP+ZM+a6/y/P8ApsPpSv8AUA/5kz//2Q=="
)


def make_png_rgba(w, h, pixel_fn):
    """8-bit RGBA PNG (filter None) built from pixel_fn(x, y) -> (r,g,b[,a])."""
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        for x in range(w):
            p = pixel_fn(x, y)
            rows.extend((p[0], p[1], p[2], p[3] if len(p) > 3 else 255))
    raw = bytes(rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def quad_accessors(bb, half):
    """UV-mapped quad [-half,half]^2 at z=0 (u right, v down; glTF top-left origin)."""
    positions = [-half, -half, 0.0, half, -half, 0.0, half, half, 0.0, -half, half, 0.0]
    normals = [0.0, 0.0, 1.0] * 4
    uv = [0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]
    idx = [0, 1, 2, 0, 2, 3]
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    uv_bv = bb.add_view(f32s(uv), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    return [
        {
            "bufferView": pos_bv,
            "componentType": 5126,
            "count": 4,
            "type": "VEC3",
            "min": [-half, -half, 0.0],
            "max": [half, half, 0.0],
        },
        {"bufferView": nrm_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
        {"bufferView": uv_bv, "componentType": 5126, "count": 4, "type": "VEC2"},
        {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
    ]


def make_single_quad(image_bytes, mime, material, name, half=0.85, img_name="tex", extra=None):
    bb = BinBuilder()
    acc = quad_accessors(bb, half)
    img_bv = bb.add_view(image_bytes)
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage7 make_gltf_fixtures.py"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "quad", "mesh": 0}],
        "meshes": [
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                        "indices": 3,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [material],
        "textures": [{"source": 0, "sampler": 0}],
        "images": [{"name": img_name, "bufferView": img_bv, "mimeType": mime}],
        "samplers": [
            {"name": "nearest_clamp", "magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}
        ],
        "accessors": acc,
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    if extra:
        doc.update(extra)
    return build_glb(doc, bb.data)


def make_jpeg():
    jpeg = base64.b64decode(JPEG_B64)
    mat = {
        "name": "jpeg_mat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0},
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
        },
    }
    return make_single_quad(jpeg, "image/jpeg", mat, "jpeg_quad", img_name="jpeg_blocks")


def make_camera():
    mat = {
        "name": "cam_mat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0},
            "baseColorFactor": [0.8, 0.8, 0.8, 1.0],
        },
    }
    extra = {
        "cameras": [
            {
                "name": "ignored_cam",
                "type": "perspective",
                "perspective": {"yfov": 0.8, "aspectRatio": 1.3333, "znear": 0.1, "zfar": 100.0},
            }
        ]
    }
    return make_single_quad(make_png(), "image/png", mat, "cam_quad", img_name="quadrants", extra=extra)


def make_alpha_mask():
    def px(x, y):
        return (255, 100, 0, 255 if x < 4 else 0)

    mat = {
        "name": "mask_mat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0},
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 1.0,
        },
        "alphaMode": "MASK",
        "alphaCutoff": 0.5,
    }
    return make_single_quad(make_png_rgba(8, 8, px), "image/png", mat, "mask_quad", img_name="mask")


def make_alpha_blend():
    def px(x, y):
        return (255, 100, 0, 128)

    mat = {
        "name": "blend_mat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0},
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 1.0,
        },
        "alphaMode": "BLEND",
        "doubleSided": True,
    }
    return make_single_quad(make_png_rgba(8, 8, px), "image/png", mat, "blend_quad", img_name="blend")


def make_pbr_mr():
    def px(x, y):
        if x < 4:
            return (0, 255, 0, 255)  # roughness = 1.0, metallic = 0.0
        return (0, 64, 255, 255)  # roughness = 64/255 ~= 0.25, metallic = 1.0

    mat = {
        "name": "mr_mat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 1.0,
            "roughnessFactor": 1.0,
            "metallicRoughnessTexture": {"index": 0},
        },
    }
    return make_single_quad(
        make_png_rgba(8, 8, px), "image/png", mat, "mr_quad", half=0.2, img_name="metallic_roughness"
    )


def make_pbr_occlusion():
    def px(x, y):
        return (128, 128, 128, 255)

    mat = {
        "name": "occ_mat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 1.0,
        },
        "occlusionTexture": {"index": 0, "strength": 0.5},
    }
    return make_single_quad(make_png_rgba(8, 8, px), "image/png", mat, "occ_quad", img_name="occlusion")


def make_pbr_emissive():
    def px(x, y):
        return (255, 128, 0, 255)

    mat = {
        "name": "em_mat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [0.0, 0.0, 0.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 1.0,
        },
        "emissiveFactor": [0.5, 0.5, 0.5],
        "emissiveTexture": {"index": 0},
    }
    return make_single_quad(make_png_rgba(8, 8, px), "image/png", mat, "em_quad", img_name="emissive")


def make_pbr_normal():
    def px(x, y):
        if x < 4:
            return (128, 128, 255, 255)
        return (200, 100, 255, 255)

    mat = {
        "name": "nrm_mat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [0.5, 0.5, 0.5, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 1.0,
        },
        "normalTexture": {"index": 0, "scale": 1.0},
    }
    return make_single_quad(make_png_rgba(8, 8, px), "image/png", mat, "nrm_quad", img_name="normal")


# ---------------------------------------------------------------------------------------------
# Stage 9 authored positives (GGX PBR roughness grid, translucent blend pair, mask shadow quad)
# ---------------------------------------------------------------------------------------------
def make_pbr9_roughness():
    # 8x8 metallicRoughness (linear upload, nearest/clamp): columns 0-1 G=26 (rough 0.102),
    # 2-3 G=89 (0.349), 4-5 G=166 (0.651), 6-7 G=255 (1.0); rows y<4 B=0 (metallic 0),
    # y>=4 B=255 (metallic 1). Base colour white, metallicFactor/roughnessFactor 1.
    g_cols = [26, 26, 89, 89, 166, 166, 255, 255]

    def px(x, y):
        return (0, g_cols[x], 0 if y < 4 else 255, 255)

    mat = {
        "name": "pbr9_roughness_mat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 1.0,
            "roughnessFactor": 1.0,
            "metallicRoughnessTexture": {"index": 0},
        },
    }
    return make_single_quad(
        make_png_rgba(8, 8, px),
        "image/png",
        mat,
        "pbr9_roughness_quad",
        half=1.0,
        img_name="metallic_roughness",
    )


def make_pbr9_blend2():
    # Two overlapping BLEND quads as separate mesh nodes: near (z=+0.5, red) and far (z=0, blue).
    # alphaMode BLEND, doubleSided, 0.5 alpha factors, shared 8x8 MR texture (roughness 1,
    # metallic 0) so both primitives force the PBR path and JS can reverse the node draw order.
    bb = BinBuilder()
    acc = quad_accessors(bb, 0.8)
    img_bv = bb.add_view(make_png_rgba(8, 8, lambda x, y: (0, 255, 0, 255)))
    mats = [
        {
            "name": "pbr9_near_red",
            "pbrMetallicRoughness": {
                "baseColorFactor": [1.0, 0.0, 0.0, 0.5],
                "metallicFactor": 0.0,
                "roughnessFactor": 1.0,
                "metallicRoughnessTexture": {"index": 0},
            },
            "alphaMode": "BLEND",
            "doubleSided": True,
        },
        {
            "name": "pbr9_far_blue",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.0, 0.0, 1.0, 0.5],
                "metallicFactor": 0.0,
                "roughnessFactor": 1.0,
                "metallicRoughnessTexture": {"index": 0},
            },
            "alphaMode": "BLEND",
            "doubleSided": True,
        },
    ]
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage9 make_gltf_fixtures.py"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [
            {"name": "near", "mesh": 0, "translation": [0.0, 0.0, 0.5]},
            {"name": "far", "mesh": 1, "translation": [0.0, 0.0, 0.0]},
        ],
        "meshes": [
            {
                "name": "near_quad",
                "primitives": [
                    {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}
                ],
            },
            {
                "name": "far_quad",
                "primitives": [
                    {"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 1}
                ],
            },
        ],
        "materials": mats,
        "textures": [{"source": 0, "sampler": 0}],
        "images": [{"name": "metallic_roughness", "bufferView": img_bv, "mimeType": "image/png"}],
        "samplers": [
            {"name": "nearest_clamp", "magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}
        ],
        "accessors": acc,
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_pbr9_mask_shadow():
    # gltf_alpha_mask style: 8x8 RGBA baseColor (255,100,0), left alpha 255 / right alpha 0,
    # alphaMode MASK cutoff 0.5, metallic 0, roughness 1, single 1.7x1.7 quad.
    def px(x, y):
        return (255, 100, 0, 255 if x < 4 else 0)

    mat = {
        "name": "pbr9_mask_shadow_mat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0},
            "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 1.0,
        },
        "alphaMode": "MASK",
        "alphaCutoff": 0.5,
    }
    return make_single_quad(
        make_png_rgba(8, 8, px),
        "image/png",
        mat,
        "pbr9_mask_shadow_quad",
        half=0.85,
        img_name="mask_shadow",
    )


# ---------------------------------------------------------------------------------------------
# Stage 8 skins + morph targets (Khronos 10/10)
# ---------------------------------------------------------------------------------------------
S8_COLOR = [0.2, 0.8, 0.4, 1.0]
S8_SIN45 = 0.7071067811865476


def _s8_mat():
    return {"name": "s8_mat", "pbrMetallicRoughness": {"baseColorFactor": S8_COLOR}}


def _s8_asset():
    return {"version": "2.0", "generator": "hwaro-stage8 make_gltf_fixtures.py"}


def _s8_skin_geometry(indexed=True, flat_u8=False):
    """Left rect x[-0.9,0.1] and right rect x[0.1,0.9], y[-0.2,0.2], z=0."""
    left = [(-0.9, -0.2), (0.1, -0.2), (0.1, 0.2), (-0.9, 0.2)]
    right = [(0.1, -0.2), (0.9, -0.2), (0.9, 0.2), (0.1, 0.2)]
    corners = [(0, 1, 2), (0, 2, 3)]
    if indexed:
        verts = left + right
        joints = [[0, 0, 0, 0]] * 4 + [[0, 1, 0, 0]] * 4
        weights = [[1.0, 0.0, 0.0, 0.0]] * 4 + [[0.0, 1.0, 0.0, 0.0]] * 4
        idx = []
        for base in (0, 4):
            for tri in corners:
                idx.extend(base + k for k in tri)
        return verts, joints, weights, idx
    # non-indexed triangle soup matching the indexed flat-normal expansion order
    verts = []
    joints = []
    weights = []
    for base, side in ((0, 0), (4, 1)):
        for tri in corners:
            for k in tri:
                x, y = (left if side == 0 else right)[k]
                verts.append((x, y))
                joints.append([0, side, 0, 0])
                weights.append([1.0 if side == 0 else 0.0, 1.0 if side == 1 else 0.0, 0.0, 0.0])
    return verts, joints, weights, None


def _skin_ibms():
    # joint0 rest T(-0.5) inverse = T(+0.5); joint1 rest T(+0.5) inverse = T(-0.5)
    ident = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
    ibm0 = list(ident)
    ibm0[12] = 0.5
    ibm1 = list(ident)
    ibm1[12] = -0.5
    return ibm0 + ibm1


def make_skin():
    bb = BinBuilder()
    verts, joints, weights, idx = _s8_skin_geometry(indexed=True)
    positions = [c for x, y in verts for c in (x, y, 0.0)]
    normals = [c for _ in verts for c in (0.0, 0.0, 1.0)]
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    joints_bv = bb.add_view(struct.pack("<32H", *[j for row in joints for j in row]), 34962)
    weights_bv = bb.add_view(f32s([w for row in weights for w in row]), 34962)
    idx_bv = bb.add_view(struct.pack("<12H", *idx), 34963)
    ibm_bv = bb.add_view(f32s(_skin_ibms()))
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    rot_bv = bb.add_view(f32s([0.0, 0.0, 0.0, 1.0, 0.0, 0.0, S8_SIN45, S8_SIN45]))
    doc = {
        "asset": _s8_asset(),
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "rig", "children": [1, 2, 3]},
            {"name": "skinned", "mesh": 0, "skin": 0, "translation": [1.5, 0.5, 0.0]},
            {"name": "joint0", "translation": [-0.5, 0.0, 0.0]},
            {"name": "joint1", "translation": [0.5, 0.0, 0.0]},
        ],
        "meshes": [
            {
                "name": "skin_quad",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "JOINTS_0": 2, "WEIGHTS_0": 3},
                        "indices": 4,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "skins": [{"name": "two_bone", "joints": [2, 3], "inverseBindMatrices": 5, "skeleton": 0}],
        "animations": [
            {
                "name": "Rotate",
                "channels": [{"sampler": 0, "target": {"node": 3, "path": "rotation"}}],
                "samplers": [{"input": 6, "output": 7, "interpolation": "LINEAR"}],
            }
        ],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 8, "type": "VEC3", "min": [-0.9, -0.2, 0.0], "max": [0.9, 0.2, 0.0]},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 8, "type": "VEC3"},
            {"bufferView": joints_bv, "componentType": 5123, "count": 8, "type": "VEC4"},
            {"bufferView": weights_bv, "componentType": 5126, "count": 8, "type": "VEC4"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 12, "type": "SCALAR"},
            {"bufferView": ibm_bv, "componentType": 5126, "count": 2, "type": "MAT4"},
            {"bufferView": time_bv, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"bufferView": rot_bv, "componentType": 5126, "count": 2, "type": "VEC4"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_skin_flat():
    bb = BinBuilder()
    verts, joints, weights, _idx = _s8_skin_geometry(indexed=False, flat_u8=True)
    positions = [c for x, y in verts for c in (x, y, 0.0)]
    pos_bv = bb.add_view(f32s(positions), 34962)
    joints_bv = bb.add_view(struct.pack("<48H", *[j for row in joints for j in row]), 34962)
    wbytes = bytearray()
    for row in weights:
        wbytes.extend((int(round(row[0] * 255)), int(round(row[1] * 255)), int(round(row[2] * 255)), int(round(row[3] * 255))))
    weights_bv = bb.add_view(bytes(wbytes), 34962)
    ibm_bv = bb.add_view(f32s(_skin_ibms()))
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    rot_bv = bb.add_view(f32s([0.0, 0.0, 0.0, 1.0, 0.0, 0.0, S8_SIN45, S8_SIN45]))
    doc = {
        "asset": _s8_asset(),
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "rig", "children": [1, 2, 3]},
            {"name": "skinned", "mesh": 0, "skin": 0, "translation": [1.5, 0.5, 0.0]},
            {"name": "joint0", "translation": [-0.5, 0.0, 0.0]},
            {"name": "joint1", "translation": [0.5, 0.0, 0.0]},
        ],
        "meshes": [
            {
                "name": "skin_flat_quad",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "JOINTS_0": 1, "WEIGHTS_0": 2},
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "skins": [{"name": "two_bone", "joints": [2, 3], "inverseBindMatrices": 3, "skeleton": 0}],
        "animations": [
            {
                "name": "Rotate",
                "channels": [{"sampler": 0, "target": {"node": 3, "path": "rotation"}}],
                "samplers": [{"input": 4, "output": 5, "interpolation": "LINEAR"}],
            }
        ],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 12, "type": "VEC3", "min": [-0.9, -0.2, 0.0], "max": [0.9, 0.2, 0.0]},
            {"bufferView": joints_bv, "componentType": 5123, "count": 12, "type": "VEC4"},
            {"bufferView": weights_bv, "componentType": 5121, "normalized": True, "count": 12, "type": "VEC4"},
            {"bufferView": ibm_bv, "componentType": 5126, "count": 2, "type": "MAT4"},
            {"bufferView": time_bv, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"bufferView": rot_bv, "componentType": 5126, "count": 2, "type": "VEC4"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def _s8_quad_arrays(half=0.6):
    positions = [-half, -half, 0.0, half, -half, 0.0, half, half, 0.0, -half, half, 0.0]
    normals = [0.0, 0.0, 1.0] * 4
    idx = [0, 1, 2, 0, 2, 3]
    return positions, normals, idx


def make_morph():
    bb = BinBuilder()
    positions, normals, idx = _s8_quad_arrays()
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    t0p_bv = bb.add_view(f32s([0.4, 0.0, 0.0] * 4))
    # NORMAL deltas tilt the base +Z normal: weights [1,1] -> normalize([1,1,1])
    t0n_bv = bb.add_view(f32s([1.0, 0.0, 0.0] * 4))
    t1p_bv = bb.add_view(f32s([0.0, 0.4, 0.0] * 4))
    t1n_bv = bb.add_view(f32s([0.0, 1.0, 0.0] * 4))
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    w_bv = bb.add_view(f32s([0.0, 0.0, 1.0, 1.0]))
    doc = {
        "asset": _s8_asset(),
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "morph_node", "mesh": 0}],
        "meshes": [
            {
                "name": "morph_quad",
                "weights": [0.0, 0.0],
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                        "targets": [{"POSITION": 3, "NORMAL": 4}, {"POSITION": 5, "NORMAL": 6}],
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "animations": [
            {
                "name": "Morph",
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "weights"}}],
                "samplers": [{"input": 7, "output": 8, "interpolation": "LINEAR"}],
            }
        ],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-0.6, -0.6, 0.0], "max": [0.6, 0.6, 0.0]},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
            {"bufferView": t0p_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": t0n_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": t1p_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": t1n_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": time_bv, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"bufferView": w_bv, "componentType": 5126, "count": 4, "type": "SCALAR"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_morph_cubic():
    bb = BinBuilder()
    positions, normals, idx = _s8_quad_arrays()
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    tp_bv = bb.add_view(f32s([2.0, 0.0, 0.0] * 4))
    tn_bv = bb.add_view(f32s([0.0, 0.0, 0.3] * 4))
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    # key0: in 0, value 0, out 1; key1: in 0, value 1, out 0 -> t=0.5 weight 0.625
    w_bv = bb.add_view(f32s([0.0, 0.0, 1.0, 0.0, 1.0, 0.0]))
    doc = {
        "asset": _s8_asset(),
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "cubic_node", "mesh": 0}],
        "meshes": [
            {
                "name": "cubic_quad",
                "weights": [0.0],
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                        "targets": [{"POSITION": 3, "NORMAL": 4}],
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "animations": [
            {
                "name": "Cubic",
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "weights"}}],
                "samplers": [{"input": 5, "output": 6, "interpolation": "CUBICSPLINE"}],
            }
        ],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-0.6, -0.6, 0.0], "max": [0.6, 0.6, 0.0]},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
            {"bufferView": tp_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": tn_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": time_bv, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"bufferView": w_bv, "componentType": 5126, "count": 6, "type": "SCALAR"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def make_morph_skin():
    bb = BinBuilder()
    positions, normals, idx = _s8_quad_arrays()
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    tp_bv = bb.add_view(f32s([0.4, 0.0, 0.0] * 4))
    tn_bv = bb.add_view(f32s([0.0, 0.0, 0.5] * 4))
    joints_bv = bb.add_view(struct.pack("<16H", *([0, 0, 0, 0] * 4)), 34962)
    weights_bv = bb.add_view(f32s([1.0, 0.0, 0.0, 0.0] * 4), 34962)
    ibm = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
    ibm_bv = bb.add_view(f32s(ibm))
    doc = {
        "asset": _s8_asset(),
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "rig", "children": [1, 2]},
            {"name": "morph_skinned", "mesh": 0, "skin": 0, "weights": [1.0]},
            {"name": "joint", "rotation": [0.0, 0.0, S8_SIN45, S8_SIN45]},
        ],
        "meshes": [
            {
                "name": "morph_skin_quad",
                "weights": [0.0],
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "JOINTS_0": 5, "WEIGHTS_0": 6},
                        "indices": 2,
                        "material": 0,
                        "targets": [{"POSITION": 3, "NORMAL": 4}],
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "skins": [{"name": "one_bone", "joints": [2], "inverseBindMatrices": 7}],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-0.6, -0.6, 0.0], "max": [0.6, 0.6, 0.0]},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
            {"bufferView": tp_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": tn_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": joints_bv, "componentType": 5123, "count": 4, "type": "VEC4"},
            {"bufferView": weights_bv, "componentType": 5126, "count": 4, "type": "VEC4"},
            {"bufferView": ibm_bv, "componentType": 5126, "count": 1, "type": "MAT4"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return build_glb(doc, bb.data)


def _s8_skin_neg_base():
    bb = BinBuilder()
    verts, joints, weights, idx = _s8_skin_geometry(indexed=True)
    positions = [c for x, y in verts for c in (x, y, 0.0)]
    normals = [c for _ in verts for c in (0.0, 0.0, 1.0)]
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    joints_bv = bb.add_view(struct.pack("<32H", *[j for row in joints for j in row]), 34962)
    weights_bv = bb.add_view(f32s([w for row in weights for w in row]), 34962)
    idx_bv = bb.add_view(struct.pack("<12H", *idx), 34963)
    ibm_bv = bb.add_view(f32s(_skin_ibms()))
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage8 make_gltf_fixtures.py (negative)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "rig", "children": [1, 2, 3]},
            {"name": "skinned", "mesh": 0, "skin": 0},
            {"name": "joint0", "translation": [-0.5, 0.0, 0.0]},
            {"name": "joint1", "translation": [0.5, 0.0, 0.0]},
        ],
        "meshes": [
            {
                "name": "neg_skin_quad",
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "JOINTS_0": 2, "WEIGHTS_0": 3},
                        "indices": 4,
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "skins": [{"name": "two_bone", "joints": [2, 3], "inverseBindMatrices": 5}],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 8, "type": "VEC3", "min": [-0.9, -0.2, 0.0], "max": [0.9, 0.2, 0.0]},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 8, "type": "VEC3"},
            {"bufferView": joints_bv, "componentType": 5123, "count": 8, "type": "VEC4"},
            {"bufferView": weights_bv, "componentType": 5126, "count": 8, "type": "VEC4"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 12, "type": "SCALAR"},
            {"bufferView": ibm_bv, "componentType": 5126, "count": 2, "type": "MAT4"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return bb, doc


def make_neg_skin_joints1():
    bb, doc = _s8_skin_neg_base()
    attrs = doc["meshes"][0]["primitives"][0]["attributes"]
    attrs["JOINTS_1"] = 2
    attrs["WEIGHTS_1"] = 3
    return build_glb(doc, bb.data)


def make_neg_skin_bad_ibm_count():
    bb, doc = _s8_skin_neg_base()
    doc["accessors"][5]["count"] = 1
    return build_glb(doc, bb.data)


def make_neg_skin_joint_oob():
    bb, doc = _s8_skin_neg_base()
    off = bb.views[2]["byteOffset"]
    struct.pack_into("<H", bb.data, off, 2)
    return build_glb(doc, bb.data)


def make_neg_skin_weight_negative():
    bb, doc = _s8_skin_neg_base()
    off = bb.views[3]["byteOffset"]
    struct.pack_into("<f", bb.data, off, -0.5)
    return build_glb(doc, bb.data)


def make_neg_skin_weights_count():
    bb, doc = _s8_skin_neg_base()
    doc["accessors"][3]["count"] = 7
    return build_glb(doc, bb.data)


def make_neg_skin_multi_instance_conflict():
    bb, doc = _s8_skin_neg_base()
    doc["nodes"][0]["children"] = [1, 2, 3, 4]
    doc["nodes"].append({"name": "skinned2", "mesh": 0, "skin": 0})
    return build_glb(doc, bb.data)


def _s8_morph_neg_base():
    bb = BinBuilder()
    positions, normals, idx = _s8_quad_arrays()
    pos_bv = bb.add_view(f32s(positions), 34962)
    nrm_bv = bb.add_view(f32s(normals), 34962)
    idx_bv = bb.add_view(struct.pack("<6H", *idx), 34963)
    t0p_bv = bb.add_view(f32s([0.4, 0.0, 0.0] * 4))
    t0n_bv = bb.add_view(f32s([0.0, 0.0, 0.5] * 4))
    t1p_bv = bb.add_view(f32s([0.0, 0.4, 0.0] * 4))
    t1n_bv = bb.add_view(f32s([0.0, 0.0, 0.25] * 4))
    time_bv = bb.add_view(f32s([0.0, 1.0]))
    w_bv = bb.add_view(f32s([0.0, 0.0, 1.0, 1.0]))
    doc = {
        "asset": {"version": "2.0", "generator": "hwaro-stage8 make_gltf_fixtures.py (negative)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "morph_node", "mesh": 0}],
        "meshes": [
            {
                "name": "neg_morph_quad",
                "weights": [0.0, 0.0],
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": 0,
                        "targets": [{"POSITION": 3, "NORMAL": 4}, {"POSITION": 5, "NORMAL": 6}],
                    }
                ],
            }
        ],
        "materials": [_s8_mat()],
        "animations": [
            {
                "name": "Morph",
                "channels": [{"sampler": 0, "target": {"node": 0, "path": "weights"}}],
                "samplers": [{"input": 7, "output": 8, "interpolation": "LINEAR"}],
            }
        ],
        "accessors": [
            {"bufferView": pos_bv, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-0.6, -0.6, 0.0], "max": [0.6, 0.6, 0.0]},
            {"bufferView": nrm_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": idx_bv, "componentType": 5123, "count": 6, "type": "SCALAR"},
            {"bufferView": t0p_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": t0n_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": t1p_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": t1n_bv, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": time_bv, "componentType": 5126, "count": 2, "type": "SCALAR", "min": [0.0], "max": [1.0]},
            {"bufferView": w_bv, "componentType": 5126, "count": 4, "type": "SCALAR"},
        ],
        "bufferViews": bb.views,
        "buffers": [{"byteLength": len(bb.data)}],
    }
    return bb, doc


def make_neg_morph_target_count_mismatch():
    bb, doc = _s8_morph_neg_base()
    doc["meshes"][0]["primitives"].append(
        {
            "attributes": {"POSITION": 0, "NORMAL": 1},
            "indices": 2,
            "material": 0,
            "targets": [{"POSITION": 3, "NORMAL": 4}],
        }
    )
    return build_glb(doc, bb.data)


def make_neg_morph_weights_scalar_count():
    bb, doc = _s8_morph_neg_base()
    doc["accessors"][8]["count"] = 3
    return build_glb(doc, bb.data)


def make_neg_morph_weights_cubic_count():
    bb, doc = _s8_morph_neg_base()
    doc["animations"][0]["samplers"][0]["interpolation"] = "CUBICSPLINE"
    return build_glb(doc, bb.data)


def make_neg_morph_node_weights_len():
    bb, doc = _s8_morph_neg_base()
    doc["nodes"][0]["weights"] = [0.0]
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


def make_neg_webp_mime():
    bb, doc = _neg_textured_base()
    doc["images"][0]["mimeType"] = "image/webp"
    return build_glb(doc, bb.data)


def make_neg_image_uri():
    bb, doc = _neg_textured_base()
    doc["images"][0] = {"name": "external", "uri": "neg.png", "mimeType": "image/png"}
    return build_glb(doc, bb.data)


def make_neg_alpha_invalid():
    bb, doc = _neg_textured_base()
    doc["materials"][0]["alphaMode"] = "INVALID"
    return build_glb(doc, bb.data)


def make_neg_texcoord1():
    bb, doc = _neg_textured_base()
    doc["materials"][0]["normalTexture"] = {"index": 0, "texCoord": 1}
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


def _solid_png_4096(rgba=(32, 64, 128, 255)):
    """4096x4096 8-bit RGBA solid PNG, streamed through zlib so generation stays fast/small.
    Decoded size is 4096*4096*4 = 67,108,864 bytes. Two embedded images (134,217,728 bytes)
    already fill the 128 MiB cap; the job's canvas pushes the glTF upload over TEXTURE_CAP_BYTES."""
    w = h = 4096
    row = b"\x00" + bytes(rgba) * w  # filter None, solid RGBA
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
    # Two distinct 4096x4096 images (baseColor sRGB + emissive sRGB) so the loader resolves two
    # textures: 2 * 67,108,864 = 134,217,728 bytes = the 128 MiB cap before the canvas is added.
    img0_bv = bb.add_view(_solid_png_4096((32, 64, 128, 255)))
    img1_bv = bb.add_view(_solid_png_4096((64, 128, 32, 255)))
    doc["images"] = [
        {"name": "budget0", "bufferView": img0_bv, "mimeType": "image/png"},
        {"name": "budget1", "bufferView": img1_bv, "mimeType": "image/png"},
    ]
    doc["textures"] = [{"source": 0, "sampler": 0}, {"source": 1, "sampler": 0}]
    doc["materials"][0]["emissiveTexture"] = {"index": 1}
    doc["buffers"][0]["byteLength"] = len(bb.data)
    return build_glb(doc, bb.data)


NEGATIVES = {
    "neg_webp_mime.glb": make_neg_webp_mime,
    "neg_image_uri.glb": make_neg_image_uri,
    "neg_alpha_invalid.glb": make_neg_alpha_invalid,
    "neg_texcoord1.glb": make_neg_texcoord1,
    "neg_missing_texcoord.glb": make_neg_missing_texcoord,
    "neg_anim_weights.glb": make_neg_anim_weights,
    "neg_anim_interpolation.glb": make_neg_anim_interpolation,
    "neg_anim_scale_nonuniform.glb": make_neg_anim_scale_nonuniform,
    "neg_texture_budget.glb": make_neg_texture_budget,
    "neg_skin_joints1.glb": make_neg_skin_joints1,
    "neg_skin_bad_ibm_count.glb": make_neg_skin_bad_ibm_count,
    "neg_skin_joint_oob.glb": make_neg_skin_joint_oob,
    "neg_skin_weight_negative.glb": make_neg_skin_weight_negative,
    "neg_skin_weights_count.glb": make_neg_skin_weights_count,
    "neg_morph_target_count_mismatch.glb": make_neg_morph_target_count_mismatch,
    "neg_morph_weights_scalar_count.glb": make_neg_morph_weights_scalar_count,
    "neg_morph_weights_cubic_count.glb": make_neg_morph_weights_cubic_count,
    "neg_morph_node_weights_len.glb": make_neg_morph_node_weights_len,
    "neg_skin_multi_instance_conflict.glb": make_neg_skin_multi_instance_conflict,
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
            print("writes the twenty positive fixtures to assets/ and, with --negatives, the 19 negative ones to DIR")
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
        ("gltf_jpeg.glb", make_jpeg()),
        ("gltf_camera.glb", make_camera()),
        ("gltf_alpha_mask.glb", make_alpha_mask()),
        ("gltf_alpha_blend.glb", make_alpha_blend()),
        ("gltf_pbr_mr.glb", make_pbr_mr()),
        ("gltf_pbr_occlusion.glb", make_pbr_occlusion()),
        ("gltf_pbr_emissive.glb", make_pbr_emissive()),
        ("gltf_pbr_normal.glb", make_pbr_normal()),
        ("gltf_skin.glb", make_skin()),
        ("gltf_skin_flat.glb", make_skin_flat()),
        ("gltf_morph.glb", make_morph()),
        ("gltf_morph_cubic.glb", make_morph_cubic()),
        ("gltf_morph_skin.glb", make_morph_skin()),
        ("gltf_pbr9_roughness.glb", make_pbr9_roughness()),
        ("gltf_pbr9_blend2.glb", make_pbr9_blend2()),
        ("gltf_pbr9_mask_shadow.glb", make_pbr9_mask_shadow()),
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
