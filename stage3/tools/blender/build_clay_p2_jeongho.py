# Blender 5.x headless build script for the teaser clay Jeongho bust (POC round 7, v5f private-reference likeness pass 6).
# Run from stage3 (default output: stage3/assets/teaser/clay_p2/r3/jeongho/):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py
# Or with an explicit output folder (never touches the default P2 r2 asset folder):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py -- <outdir>
#
# Builds an original clay/vinyl-doll bust named Jeongho from analytic primitives only:
#   narrower taller soft-oval face (shorter lower chin, RZ_BOT 0.882) parametric head with an integrated
#   human nose sculpt field (no separate nose parts, no cheek blush patches, no nose-tip blush), gentle
#   bright smiling dark-brown eyes (v5f: sclera 0.033 x 0.0155 (x narrowed so side white is minimal) with
#   z 0.0155 < iris radius 0.0175 so the iris fills the opening vertically, iris diameter 0.035 centred
#   at local z -0.0006 (down so the iris bottom meets the sclera edge, no white slit), upper lid hood
#   covers only the top ~13%, thinner subtler hidden lower-lid sliver (rz 0.0024 at z -0.0198), gentle
#   convex-arc lash r 0.0015, crisp 0.0040 highlight, 3.0 deg outer tilt), thick relaxed natural
#   straight-gentle-arch brows (#3B2D26, r 0.0121->0.0090, arch 0.0050, x 0.060..0.150), natural
#   fuller dusty-rose lips (#E9B6A7, roughness 0.90, outward-flipped lip lock normals, half width 0.081,
#   upper 0.0078x0.0096, lower 0.0104x0.0116) with softer lifted corners, compact anatomical layered ears (base + C-helix rim + antihelix + crus + concha
#   recess + tragus + lobe, shifted forward so both show in 3/4, no earrings), thin wire glasses (2
#   round rims major 0.0655 tube 0.0032 with 56x10 smooth torus segments + arched raised bridge + 2
#   gently curved temples hooking over the ear top + small hinge beads, existing clay_pupil material
#   only, no new slot), clay-coil layered hair (hidden thin scalp base with small part notch + 16
#   volume coil clumps + 20 surface coils + 9 fringe clumps + 1 left temple coil; v5f: separated
#   rounded-tip bang clumps (width 0.030..0.034, thick 0.020..0.023 with blunt rounded end taper
#   0.66/0.60) split at the observer-left off-center part into left short bangs + right long sweeps
#   with 4 distinct rounded staggered clump tips (right A az -69 pol 72, B az -47 pol 73, C az -27
#   pol 72, outer rounded end D az -15 pol 75; left tips az -124 pol 71 and az -139 pol 69), fillers
#   ending at pol 63 so 2-3 small V notches show narrow forehead skin between clumps (local scalp
#   hairline recedes to pol 65..66 there) while the forehead stays mostly covered, smoother tucked crown/part-side start points (crown start taper
#   0.24/0.22, low-off strand_07/17) so there is no step/knob on the left crown outline,
#   narrower dispersed highlight strands, layered overlapping asymmetric crown clumps, tight short
#   sides/back with exposed ears, no right-temple hook, base #38302D + highlight #6A5A53),
#   olive/charcoal parka (lathe torso + set-in loft sleeves + placket + 3 buttons + zipper pull),
#   open-front shirred fleece collar (C band around back/shoulders + 2 broad flat front lapels + shoulder
#   fleece volumes + 48 small densely embedded staggered tufts, fleece surface not ball necklace),
#   cream knit turtleneck 2-roll, navy scarf (2 neat loops + flat tail + 4 fringe strands).
# Deterministic manual merge into a single mesh 'clay_jeongho' with 24 P2 per-prim Principled BSDF material slots,
# analytic dominant-axis UVs, two deterministic embedded 1024x1024 tangent-space normal maps
# (clay grain/fingerprints + felt/wool fiber) shared across material slots, exports a
# constraint-clean GLB for hwaro glb.rs:
#   no extensions, single embedded buffer without uri, 2 embedded PNG images/textures
#   (normalTexture only), no skins/animations/morph targets, TRIANGLES with
#   POSITION/NORMAL/TEXCOORD_0 + indices, 24 material slots (19 with normalTexture -> pbr_prims=19).
# Writes jeongho_clay.glb, build_meta.json, README.md into the output folder.
# Deterministic: no random module, no numpy.random, no clock, no external processes,
# no external data files (normal-map PNGs are generated in a system temp dir, loaded, and removed).
import atexit
import bpy
import hashlib
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import zlib

import numpy as np
from mathutils import Euler, Matrix, Vector

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
if len(args) > 1:
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py [-- <outdir>]")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE3_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if args and args[0]:
    out_dir = os.path.abspath(args[0])
else:
    out_dir = os.path.join(STAGE3_DIR, "assets", "teaser", "clay_p2", "r3", "jeongho")
os.makedirs(out_dir, exist_ok=True)
glb_path = os.path.join(out_dir, "jeongho_clay.glb")
meta_path = os.path.join(out_dir, "build_meta.json")
readme_path = os.path.join(out_dir, "README.md")
BUILD_DATE = "2026-12-17"
MESH_NAME = "clay_jeongho"

PALETTE_HEX = {
    "clay_skin": "#F7E0CF",
    "clay_blush": "#EDBFA8",
    "clay_brow_mouth": "#3B2D26",
    "clay_lips": "#E9B6A7",
    "clay_hair_black": "#38302D",
    "clay_hair_highlight": "#6A5A53",
    "clay_parka_olive": "#5F6F5A",
    "clay_fur_brown": "#9B7856",
    "clay_knit_cream": "#F1E6CE",
    "clay_scarf_navy": "#394870",
    "clay_button": "#C19A5F",
    "clay_sclera": "#F8F0E4",
    "clay_iris_brown": "#6E4B35",
    "clay_pupil": "#1D1715",
}
PALETTE_ROUGHNESS = {
    "clay_skin": 0.86,
    "clay_blush": 0.88,
    "clay_brow_mouth": 0.86,
    "clay_lips": 0.90,
    "clay_hair_black": 0.88,
    "clay_hair_highlight": 0.86,
    "clay_parka_olive": 0.91,
    "clay_fur_brown": 0.94,
    "clay_knit_cream": 0.93,
    "clay_scarf_navy": 0.90,
    "clay_button": 0.88,
    "clay_sclera": 0.90,
    "clay_iris_brown": 0.89,
    "clay_pupil": 0.86,
}
# Material -> shared normal-map image name (None = smooth clay / glossy eye layers, no normal map).
MATERIAL_NORMAL = {
    "clay_skin": "clay_normal",
    "clay_blush": "clay_normal",
    "clay_brow_mouth": "clay_normal",
    "clay_lips": None,
    "clay_hair_black": "fiber_normal",
    "clay_hair_highlight": "fiber_normal",
    "clay_parka_olive": "fiber_normal",
    "clay_fur_brown": "fiber_normal",
    "clay_knit_cream": "fiber_normal",
    "clay_scarf_navy": "fiber_normal",
    "clay_button": "clay_normal",
    "clay_sclera": None,
    "clay_iris_brown": None,
    "clay_pupil": None,
}
NORMAL_MAP_SIZE = 1024
MIN_MATERIALS, MAX_MATERIALS = 8, 14
TRIANGLE_BUDGET = 90000  # P2 r1: 8 added fine hair strands push the v5f 78.5k to ~82k; cap raised to 90k
HEIGHT_RANGE = (1.10, 1.36)
EXPECTED_PBR_PRIMS = 19

# ---- P2 (2026-12-22): primitive slot contract --------------------------------------------------
# Single mesh + one glTF primitive per (part group x base material). Each primitive has its own
# Principled BSDF material slot cloned from the base palette entry (same hex / roughness / shared
# normal-map image -> still exactly 2 embedded images and 2 textures). Prim order is fixed here.
PRIM_SPECS = [
    ("head", "clay_skin_head", "clay_skin"),
    ("ear_skin_L", "clay_skin_ear_l", "clay_skin"),
    ("ear_skin_R", "clay_skin_ear_r", "clay_skin"),
    ("ear_concha_L", "clay_blush_concha_l", "clay_blush"),
    ("ear_concha_R", "clay_blush_concha_r", "clay_blush"),
    ("neck", "clay_skin_neck", "clay_skin"),
    ("eye_sclera", "clay_sclera", "clay_sclera"),
    ("eye_iris", "clay_iris_brown", "clay_iris_brown"),
    ("eye_pupil", "clay_pupil", "clay_pupil"),
    ("glasses", "clay_glasses", "clay_pupil"),
    ("lid", "clay_lid", "clay_skin"),
    ("brow", "clay_brow_mouth", "clay_brow_mouth"),
    ("lips", "clay_lips", "clay_lips"),
    ("hair_front_black", "clay_hair_black_front", "clay_hair_black"),
    ("hair_front_highlight", "clay_hair_highlight_front", "clay_hair_highlight"),
    ("hair_side_black", "clay_hair_black_side", "clay_hair_black"),
    ("hair_back_black", "clay_hair_black_back", "clay_hair_black"),
    ("hair_fine_black", "clay_hair_black_fine", "clay_hair_black"),
    ("hair_fine_highlight", "clay_hair_highlight_fine", "clay_hair_highlight"),
    ("collar", "clay_fur_brown", "clay_fur_brown"),
    ("collar_knit", "clay_knit_cream", "clay_knit_cream"),
    ("collar_scarf", "clay_scarf_navy", "clay_scarf_navy"),
    ("outfit_rest", "clay_parka_olive", "clay_parka_olive"),
    ("outfit_button", "clay_button", "clay_button"),
]
PRIM_ORDER = [p[0] for p in PRIM_SPECS]
PRIM_SLOT = {p[0]: p[1] for p in PRIM_SPECS}
PRIM_BASE = {p[0]: p[2] for p in PRIM_SPECS}
SLOT_BASE = {p[1]: p[2] for p in PRIM_SPECS}
EXPECTED_PRIMS = len(PRIM_SPECS)


def prim_of_part(name, mat):
    if name == "head":
        return "head"
    if name.startswith("neck"):
        return "neck"
    if name.startswith("ear_concha_"):
        return "ear_concha_L" if name.endswith("_l") else "ear_concha_R"
    if name.startswith("ear_"):
        return "ear_skin_L" if name.endswith("_l") else "ear_skin_R"
    if name.startswith("glasses_"):
        return "glasses"
    if name.startswith("upper_lid_") or name.startswith("lower_lid_"):
        return "lid"
    if name in ("lip_upper", "lip_lower"):
        return "lips"
    if mat == "clay_brow_mouth":
        return "brow"
    if name.startswith("sclera_") or name.startswith("eye_hi_"):
        return "eye_sclera"
    if name.startswith("iris_rim_") or name.startswith("pupil_"):
        return "eye_pupil"
    if name.startswith("iris_"):
        return "eye_iris"
    if name.startswith("hair_"):
        if name.startswith("hair_coil_strand_"):
            grp = "fine"
        elif name == "hair_coil_temple_l":
            grp = "side"
        elif name == "hair_scalp":
            grp = "back"
        elif name.startswith("hair_coil_vol_"):
            idx = int(name.split("_")[-1])
            if idx in (10, 12, 15):
                grp = "side"
            elif idx in (6, 7, 8, 9, 11):
                grp = "back"
            else:
                grp = "front"
        elif name.startswith("hair_coil_fringe_"):
            grp = "front"
        else:
            raise RuntimeError("unclassified hair part " + name)
        col = "black" if mat == "clay_hair_black" else "highlight"
        key = "hair_%s_%s" % (grp, col)
        if key not in PRIM_SLOT:
            raise RuntimeError("missing hair prim " + key)
        return key
    if mat == "clay_fur_brown":
        return "collar"
    if mat == "clay_knit_cream":
        return "collar_knit"
    if mat == "clay_scarf_navy":
        return "collar_scarf"
    if mat == "clay_parka_olive":
        return "outfit_rest"
    if mat == "clay_button":
        return "outfit_button"
    raise RuntimeError("unclassified part %s (%s)" % (name, mat))


def hex_to_linear_rgba(h):
    h = h.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in vals]
    return (lin[0], lin[1], lin[2], 1.0)


# ---- Deterministic texture synthesis (numpy + integer hashing only; no np.random) -----------
def tex_hash_u(x, seed):
    x = np.asarray(x).astype(np.uint64)
    h = (x + np.uint64(seed)) * np.uint64(0x9E3779B97F4A7C15)
    h ^= h >> np.uint64(30)
    h *= np.uint64(0xBF58476D1CE4E5B9)
    h ^= h >> np.uint64(27)
    h *= np.uint64(0x94D049BB133111EB)
    h ^= h >> np.uint64(31)
    return h


def tex_hash2(ix, iy, seed):
    ix64 = np.asarray(ix).astype(np.uint64) & np.uint64(0xFFFFFFFF)
    iy64 = np.asarray(iy).astype(np.uint64) & np.uint64(0xFFFFFFFF)
    h = ix64 * np.uint64(374761393) + iy64 * np.uint64(668265263) \
        + np.uint64(seed & 0xFFFFFFFF) * np.uint64(2246822519)
    h ^= h >> np.uint64(33)
    h *= np.uint64(0xFF51AFD7ED558CCD)
    h ^= h >> np.uint64(33)
    h *= np.uint64(0xC4CEB9FE1A85EC53)
    h ^= h >> np.uint64(33)
    return h


def tex_f01(h):
    return (h >> np.uint64(40)).astype(np.float64) / 16777216.0


def tex_scalar(seed, salt):
    return float(tex_f01(tex_hash_u(np.array([salt], dtype=np.int64), seed))[0])


def value_noise(x, y, seed):
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx = x - x0
    fy = y - y0
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    c00 = tex_f01(tex_hash2(x0, y0, seed))
    c10 = tex_f01(tex_hash2(x0 + 1, y0, seed))
    c01 = tex_f01(tex_hash2(x0, y0 + 1, seed))
    c11 = tex_f01(tex_hash2(x0 + 1, y0 + 1, seed))
    a = c00 + (c10 - c00) * ux
    b = c01 + (c11 - c01) * ux
    return a + (b - a) * uy


def fbm(x, y, seed, octaves, gain=0.5, lac=2.0):
    total = np.zeros(x.shape, dtype=np.float64)
    amp = 1.0
    norm = 0.0
    fx = x.copy()
    fy = y.copy()
    for o in range(octaves):
        total += amp * (value_noise(fx, fy, seed + o * 101) * 2.0 - 1.0)
        norm += amp
        amp *= gain
        fx = fx * lac
        fy = fy * lac
    return total / norm


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blur3(a):
    return (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5.0


def build_clay_height(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    h = np.zeros((n, n), dtype=np.float64)
    # 1. soft clay body undulation + medium lumps
    h += 0.34 * fbm(xx / 96.0, yy / 96.0, 3101, 3)
    h += 0.24 * fbm(xx / 26.0, yy / 26.0, 3207, 3)
    # 2. fine clay grain (deterministic integer hash, slightly smoothed)
    grain = tex_f01(tex_hash2(xx.astype(np.int64), yy.astype(np.int64), 3301))
    # P2 r1: stronger clay grain (0.17->0.24, value_noise 0.10->0.13) for a readable sculpted clay surface
    h += 0.24 * (grain - 0.5) + 0.13 * (value_noise(xx / 3.1, yy / 3.1, 3311) - 0.5)
    # 3. shallow hand / tool presses (broad soft dents)
    for i in range(11):
        cx = 90.0 + tex_scalar(3401, i * 5 + 0) * (n - 180)
        cy = 90.0 + tex_scalar(3401, i * 5 + 1) * (n - 180)
        ang = tex_scalar(3401, i * 5 + 2) * math.pi
        la = 34.0 + 58.0 * tex_scalar(3401, i * 5 + 3)
        lb = 12.0 + 22.0 * tex_scalar(3401, i * 5 + 4)
        ca, sa = math.cos(ang), math.sin(ang)
        dx = xx - cx
        dy = yy - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        h -= 0.42 * np.exp(-(u / la) ** 2 - (v / lb) ** 2)
    # 4. fingerprint swirl patches (5): arched ridges, 5.2..6.6 px period, local soft mask
    for i in range(5):
        cx = 150.0 + tex_scalar(3501, i * 6 + 0) * (n - 300)
        cy = 150.0 + tex_scalar(3501, i * 6 + 1) * (n - 300)
        ang = tex_scalar(3501, i * 6 + 2) * math.pi
        rr = 46.0 + 26.0 * tex_scalar(3501, i * 6 + 3)
        period = 5.2 + 1.4 * tex_scalar(3501, i * 6 + 4)
        arch = 34.0 + 26.0 * tex_scalar(3501, i * 6 + 5)
        ca, sa = math.cos(ang), math.sin(ang)
        dx = xx - cx
        dy = yy - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        r = np.sqrt((u / rr) ** 2 + (v / (rr * 0.86)) ** 2)
        m = 1.0 - smoothstep(0.62, 1.0, r)
        warp = 4.5 * fbm(xx / 14.0, yy / 14.0, 3511 + i, 2)
        d = np.sqrt(u * u + (v + arch) ** 2) + warp
        ridges = 0.5 + 0.5 * np.sin(2.0 * math.pi * d / period)
        h += 0.26 * m * (ridges ** 1.5)
    return h


def build_fiber_height(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    h = np.zeros((n, n), dtype=np.float64)
    # soft wool body noise + fine felt fuzz
    h += 0.30 * fbm(xx / 58.0, yy / 58.0, 4101, 3)
    h += 0.22 * fbm(xx / 15.0, yy / 15.0, 4203, 3)
    fine = tex_f01(tex_hash2(xx.astype(np.int64), yy.astype(np.int64), 4309))
    h += 0.30 * (blur3(fine) - 0.5)
    # short wavy felt/wool fibers: length 8..28 px, width 1..3 px, mostly raised ridges
    nfib = 760
    for i in range(nfib):
        cx = tex_scalar(4401, i * 8 + 0) * n
        cy = tex_scalar(4401, i * 8 + 1) * n
        ang = tex_scalar(4401, i * 8 + 2) * 2.0 * math.pi
        length = 8.0 + 20.0 * tex_scalar(4401, i * 8 + 3)
        width = 1.0 + 2.0 * tex_scalar(4401, i * 8 + 4)
        curve = (tex_scalar(4401, i * 8 + 5) - 0.5) * 1.5
        amp = 0.28 + 0.34 * tex_scalar(4401, i * 8 + 6)
        if tex_scalar(4401, i * 8 + 7) < 0.28:
            amp = -amp * 0.6
        ca, sa = math.cos(ang), math.sin(ang)
        half = length * 0.5 + 4.0 * width + 3.0
        x0 = int(max(0, math.floor(cx - half)))
        x1 = int(min(n, math.ceil(cx + half)))
        y0 = int(max(0, math.floor(cy - half)))
        y1 = int(min(n, math.ceil(cy + half)))
        if x1 <= x0 or y1 <= y0:
            continue
        px = xx[y0:y1, x0:x1] - cx
        py = yy[y0:y1, x0:x1] - cy
        u = px * ca + py * sa
        v = -px * sa + py * ca
        vc = curve * (u / length) * (u / length) * length * 0.5
        dv = v - vc
        inside = np.clip(1.0 - np.abs(u) / (length * 0.5), 0.0, 1.0)
        taper = np.sqrt(inside)
        d2 = dv * dv + (np.maximum(np.abs(u) - length * 0.5, 0.0)) ** 2
        ridge = np.exp(-d2 / (width * width)) * (taper > 0)
        h[y0:y1, x0:x1] += amp * 0.5 * ridge
    return h


def height_to_normal_stats(height, max_tilt_deg, cap_percentile):
    # Central differences on the height grid (row y increases downward = glTF UV +v).
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    gmag = np.sqrt(gx * gx + gy * gy)
    cap = math.tan(math.radians(max_tilt_deg))
    scale = cap / max(float(np.percentile(gmag, cap_percentile)), 1e-12)
    gx *= scale
    gy *= scale
    gmag *= scale
    over = gmag > cap
    retune = np.where(over, cap / np.maximum(gmag, 1e-12), 1.0)
    gx *= retune
    gy *= retune
    gmag *= retune
    inv = 1.0 / np.sqrt(1.0 + gx * gx + gy * gy)
    nx = -gx * inv
    ny = -gy * inv
    nz = inv
    r = np.clip(np.rint(255.0 * (0.5 + 0.5 * nx)), 0, 255).astype(np.uint8)
    g = np.clip(np.rint(255.0 * (0.5 + 0.5 * ny)), 0, 255).astype(np.uint8)
    b = np.clip(np.rint(255.0 * (0.5 + 0.5 * nz)), 0, 255).astype(np.uint8)
    rgb = np.stack([r, g, b], axis=-1)
    stats = {
        "mean_r": round(float(r.mean()), 2),
        "mean_g": round(float(g.mean()), 2),
        "mean_b": round(float(b.mean()), 2),
        "max_tilt_deg": round(math.degrees(math.atan(float(gmag.max()))), 2),
        "p50_tilt_deg": round(math.degrees(math.atan(float(np.median(gmag)))), 2),
        "p90_tilt_deg": round(math.degrees(math.atan(float(np.percentile(gmag, 90)))), 2),
        "clamped_percent": round(100.0 * float(over.mean()), 2),
        "target_max_tilt_deg": max_tilt_deg,
        "cap_percentile": cap_percentile,
    }
    return rgb, stats


def png_chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png_rgb(path, rgb):
    h, w, channels = rgb.shape
    if channels != 3:
        raise RuntimeError("png writer expects RGB")
    rows = bytearray()
    for row in range(h):
        rows.append(0)  # filter type 0 (None) per scanline
        rows.extend(rgb[row].tobytes())
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) \
        + png_chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)
    return data


def png_info(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("not a PNG")
    pos = 8
    idat = bytearray()
    w = h = bd = ct = inter = None
    while pos + 8 <= len(data):
        ln, typ = struct.unpack_from(">I4s", data, pos)
        chunk = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct, _comp, _filt, inter = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat.extend(chunk)
        elif typ == b"IEND":
            break
    if w is None or bd != 8 or inter != 0 or ct not in (2, 6):
        raise RuntimeError("unsupported PNG header")
    raw = zlib.decompress(bytes(idat))
    channels = 3 if ct == 2 else 4
    if len(raw) != h * (1 + w * channels):
        raise RuntimeError("PNG scanline data size mismatch")
    return w, h, ct, channels


# Generate the two normal-map PNGs in a system temp dir (outside the worktree).
tmpdir = tempfile.mkdtemp(prefix="hwaro_clay_jeongho_")
atexit.register(shutil.rmtree, tmpdir, True)
tex_stats = {}
normal_images = {}
normal_specs = (
    ("clay_normal", lambda n: build_clay_height(n), 24.0, 90.0),
    ("fiber_normal", lambda n: build_fiber_height(n), 38.0, 90.0),
)
for tex_name, height_fn, target_tilt, cap_pct in normal_specs:
    rgb, st = height_to_normal_stats(height_fn(NORMAL_MAP_SIZE), target_tilt, cap_pct)
    png_path = os.path.join(tmpdir, tex_name + ".png")
    write_png_rgb(png_path, rgb)
    img = bpy.data.images.load(png_path, check_existing=False)
    img.name = tex_name
    img.colorspace_settings.name = "Non-Color"
    normal_images[tex_name] = img
    tex_stats[tex_name] = st
    print("CLAY_JEONGHO_TEX %s mean_b=%.2f max_tilt_deg=%.2f p50=%.2f p90=%.2f clamped=%.2f%%" % (
        tex_name, st["mean_b"], st["max_tilt_deg"], st["p50_tilt_deg"], st["p90_tilt_deg"], st["clamped_percent"]))


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def clay_material(name, rgba, roughness, normal_img=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.5  # default: avoids KHR_materials_specular
    if normal_img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = normal_img
        tex.interpolation = "Linear"
        tex.projection = "FLAT"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(tex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = rgba
    return mat


def assign_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def mesh_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_placer(scale, rot, loc):
    rot_m = Euler(rot, "XYZ").to_matrix()
    lx, ly, lz = loc
    sx, sy, sz = scale

    def place(x, y, z):
        p = rot_m @ Vector((x * sx, y * sy, z * sz))
        return (p.x + lx, p.y + ly, p.z + lz)

    return place


def ellipsoid(name, radius, location, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), segments=20, rings=12):
    # Deterministic analytic UV sphere (rings = stacks, segments = sectors), baked transform.
    place = make_placer(scale, rot, location)
    verts = [place(0.0, 0.0, radius)]
    for r in range(1, rings):
        phi = math.pi * r / rings
        z = math.cos(phi) * radius
        rr = math.sin(phi) * radius
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append(place(rr * math.cos(th), rr * math.sin(th), z))
    verts.append(place(0.0, 0.0, -radius))
    faces = []
    top = 0
    bot = len(verts) - 1
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((top, 1 + s, 1 + s1))
    for r in range(rings - 2):
        row = 1 + r * segments
        nxt = row + segments
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((row + s, nxt + s, nxt + s1, row + s1))
    last = 1 + (rings - 2) * segments
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot, last + s1, last + s))
    return mesh_object(name, verts, faces)


def oriented_ellipsoid(name, radii, origin, u, v, w, segments=16, rings=10):
    # Deterministic analytic ellipsoid with explicit orthonormal-ish axes (u, v, w) and radii (ru, rv, rw).
    # Used for anatomical ear layers where the ear frame is mirrored for the left side.
    ox, oy, oz = origin
    ru, rv, rw = radii
    flip = (u.cross(v)).dot(w) < 0.0

    def place(lx, ly, lz):
        p = u * (lx * ru) + v * (ly * rv) + w * (lz * rw)
        return (ox + p.x, oy + p.y, oz + p.z)

    verts = [place(0.0, 0.0, 1.0)]
    for r in range(1, rings):
        phi = math.pi * r / rings
        zz = math.cos(phi)
        rr = math.sin(phi)
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append(place(rr * math.cos(th), rr * math.sin(th), zz))
    verts.append(place(0.0, 0.0, -1.0))
    faces = []
    top = 0
    bot = len(verts) - 1
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((top, 1 + s, 1 + s1))
    for r in range(rings - 2):
        row = 1 + r * segments
        nxt = row + segments
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((row + s, nxt + s, nxt + s1, row + s1))
    last = 1 + (rings - 2) * segments
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot, last + s1, last + s))
    if flip:
        faces = [tuple(reversed(f)) for f in faces]
    return mesh_object(name, verts, faces)


def torus(name, major, minor, location, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0), seg_major=28, seg_min=10):
    # Deterministic analytic torus in the local XY plane (hole axis = local Z), baked transform.
    place = make_placer(scale, rot, location)
    verts = []
    faces = []
    for i in range(seg_major):
        a = 2.0 * math.pi * i / seg_major
        ca, sa = math.cos(a), math.sin(a)
        for j in range(seg_min):
            b = 2.0 * math.pi * j / seg_min
            rr = major + minor * math.cos(b)
            verts.append(place(rr * ca, rr * sa, minor * math.sin(b)))
    for i in range(seg_major):
        i1 = (i + 1) % seg_major
        for j in range(seg_min):
            j1 = (j + 1) % seg_min
            faces.append((i * seg_min + j, i1 * seg_min + j, i1 * seg_min + j1, i * seg_min + j1))
    return mesh_object(name, verts, faces)


def lathe(name, profile, segments, scale=(1.0, 1.0, 1.0), location=(0.0, 0.0, 0.0)):
    # Deterministic lathe revolution around local Z from a (radius, z) profile; centre caps included.
    place = make_placer(scale, (0.0, 0.0, 0.0), location)
    verts = []
    faces = []
    n = len(profile)
    for (r, z) in profile:
        for s in range(segments):
            a = 2.0 * math.pi * s / segments
            verts.append(place(r * math.cos(a), r * math.sin(a), z))
    for i in range(n - 1):
        for s in range(segments):
            a0 = i * segments + s
            a1 = i * segments + (s + 1) % segments
            b0 = (i + 1) * segments + s
            b1 = (i + 1) * segments + (s + 1) % segments
            faces.append((a0, a1, b1, b0))
    bot_c = len(verts)
    verts.append(place(0.0, 0.0, profile[0][1]))
    top_c = len(verts)
    verts.append(place(0.0, 0.0, profile[-1][1]))
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot_c, s1, s))
        faces.append((top_c, (n - 1) * segments + s, (n - 1) * segments + s1))
    return mesh_object(name, verts, faces)


def catmull_rom(points, samples_per_seg):
    pts = [Vector(p) for p in points]
    out = []
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, n - 1)]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2 = t * t
            t3 = t2 * t
            p = 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                       + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
            out.append(p)
    out.append(pts[-1])
    return out


def swept_tube(name, points, radius, radial=10, samples_per_seg=6, end_radius=None):
    # Deterministic swept tube along a Catmull-Rom curve with parallel-transport frames and rounded caps.
    smp = catmull_rom(points, samples_per_seg)
    n = len(smp)
    tangents = []
    for i in range(n):
        if i == 0:
            t = smp[1] - smp[0]
        elif i == n - 1:
            t = smp[-1] - smp[-2]
        else:
            t = smp[i + 1] - smp[i - 1]
        tangents.append(t.normalized())
    verts = []
    nrm = None
    for i in range(n):
        t = tangents[i]
        if nrm is None:
            ax = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            nrm = (ax - t * ax.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        rloc = radius
        if end_radius is not None:
            u = i / float(max(n - 1, 1))
            rloc = radius + (end_radius - radius) * u
        for j in range(radial):
            th = 2.0 * math.pi * j / radial
            p = smp[i] + nrm * (math.cos(th) * rloc) + b * (math.sin(th) * rloc)
            verts.append((p.x, p.y, p.z))
    faces = []
    for i in range(n - 1):
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((i * radial + j, i * radial + j1, (i + 1) * radial + j1, (i + 1) * radial + j))
    r_end = radius if end_radius is None else end_radius
    c0 = smp[0] - tangents[0] * (radius * 0.8)
    c1 = smp[-1] + tangents[-1] * (r_end * 0.8)
    i0 = len(verts)
    verts.append((c0.x, c0.y, c0.z))
    i1 = len(verts)
    verts.append((c1.x, c1.y, c1.z))
    last = (n - 1) * radial
    for j in range(radial):
        j1 = (j + 1) % radial
        faces.append((i0, j1, j))
        faces.append((i1, last + j, last + j1))
    return mesh_object(name, verts, faces)


def swept_lock(name, points, width_r, thick_r, radial=12, samples_per_seg=8,
               end_width=0.6, end_thick=0.55, center=None, start_width=1.0, start_thick=1.0, flip=False):
    # Deterministic flattened lock along a Catmull-Rom curve; thickness follows radial direction from center.
    smp = catmull_rom(points, samples_per_seg)
    n = len(smp)
    c = Vector(center) if center is not None else Vector((0.0, 0.0, 0.0))
    tangents = []
    for i in range(n):
        if i == 0:
            t = smp[1] - smp[0]
        elif i == n - 1:
            t = smp[-1] - smp[-2]
        else:
            t = smp[i + 1] - smp[i - 1]
        tangents.append(t.normalized())
    verts = []
    ring_tr = []
    prev_n = None
    for i in range(n):
        t = tangents[i]
        rad = smp[i] - c
        nrm = rad - t * rad.dot(t)
        if nrm.length < 1e-6:
            if prev_n is None:
                ax = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                nrm = ax - t * ax.dot(t)
            else:
                nrm = prev_n - t * prev_n.dot(t)
        nrm.normalize()
        prev_n = nrm
        b = t.cross(nrm).normalized()
        u = i / float(max(n - 1, 1))
        if start_width == 1.0 and start_thick == 1.0:
            wr = width_r + (width_r * end_width - width_r) * u
            tr = thick_r + (thick_r * end_thick - thick_r) * u
        else:
            grow_w = sstep(0.0, 0.28, u)
            grow_t = sstep(0.0, 0.28, u)
            tail_w = sstep(0.30, 1.0, u)
            tail_t = sstep(0.30, 1.0, u)
            wr = width_r * (start_width + (1.0 - start_width) * grow_w) * (1.0 + (end_width - 1.0) * tail_w)
            tr = thick_r * (start_thick + (1.0 - start_thick) * grow_t) * (1.0 + (end_thick - 1.0) * tail_t)
        ring_tr.append(tr)
        for j in range(radial):
            th = 2.0 * math.pi * j / radial
            p = smp[i] + b * (math.cos(th) * wr) + nrm * (math.sin(th) * tr)
            verts.append((p.x, p.y, p.z))
    faces = []
    for i in range(n - 1):
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((i * radial + j, i * radial + j1, (i + 1) * radial + j1, (i + 1) * radial + j))
    c0 = smp[0] - tangents[0] * (ring_tr[0] * 0.75)
    c1 = smp[-1] + tangents[-1] * (ring_tr[-1] * 0.75)
    i0 = len(verts)
    verts.append((c0.x, c0.y, c0.z))
    i1 = len(verts)
    verts.append((c1.x, c1.y, c1.z))
    last = (n - 1) * radial
    for j in range(radial):
        j1 = (j + 1) % radial
        faces.append((i0, j1, j))
        faces.append((i1, last + j, last + j1))
    if flip:
        faces = [tuple(reversed(f)) for f in faces]
    return mesh_object(name, verts, faces)


# ---- Jeongho anatomy constants (round 7 / v5f: narrower sclera x minimal side white, fuller dusty-rose lips, clearly separated rounded clump-tip bangs with staggered tips and V notches) ----
HEAD_LIFT = 0.040
HEAD_C = Vector((0.0, 0.0, 0.925))
HEAD_RX = 0.245
HEAD_RY = 0.258
HEAD_RZ = 0.311
HEAD_RZ_BOT = 0.882
EYE_Z = 0.893 + HEAD_LIFT
NOSE_Z = 0.840 + HEAD_LIFT
LIP_Z = 0.766 + HEAD_LIFT
# P2 r1: IPD reduced (EYE_X 0.102 -> 0.086), round wire rims follow the new eye centres.
EYE_X = 0.086
# P2 r1: larger ears (EAR_SCALE 0.94 -> 1.22, ~1.30x vs v5f; centre moved slightly outward/up) so the
# helix C-curve and lobe read at 1/2 face height scale; glasses temple hook re-derived over the new ear top.
# P2 r3 (user-approved B-plan exception round, ear-only target): EAR_C.x 0.284 -> 0.270 moves the ear base
# inward so the ear base plate touches/embeds into the head side (gap <= 0) and protrusion drops below r2 0.0701m;
# EAR_SCALE 1.22 kept (earH/faceW 0.304 preserved), concha moves with ear, glasses temple hook is EAR_C-derived.
EAR_C = Vector((0.270, -0.046, 0.900))
EAR_TILT_DEG = 10.5
EAR_SCALE = 1.22
# P2 r1: eye assembly x/z scale (sclera/iris/pupil/lids/lash/highlight) ~ +35%.
EYE_SCALE = 1.35
# v5c: hidden thin scalp base ellipsoid hugs the narrower oval head; coils provide all silhouette/texture.
# Hair ellipsoid z factor 0.992; layered crown coils (peak off 0.042) give the ~1.294 total height and
# overlapping clumps instead of a smooth cap.
HAIR_C = Vector((HEAD_C.x, HEAD_C.y, HEAD_C.z))
HAIR_R = (HEAD_RX * 1.02, HEAD_RY * 1.015, HEAD_RZ * 0.992)
# v5f keeps the v5d thin wire round glasses (rims in the XZ plane, centre z = EYE_Z + 0.008, plane 0.018 in front of
# the face surface at the eye, each rim wrapped 12 deg about Z to follow the face; rim major 0.0655 (outer
# diameter 0.1374), tube 0.0032, bridge/temple wire 0.0030, small hinge bead 0.0040).
GLASSES_RIM_X = EYE_X
GLASSES_RIM_MAJOR = 0.0655
GLASSES_RIM_MINOR = 0.0032
GLASSES_BRIDGE_MINOR = 0.0030
GLASSES_TEMPLE_MINOR = 0.0030
GLASSES_HINGE_R = 0.0040
GLASSES_RIM_ZOFF = 0.008
GLASSES_FRONT_OFFSET = 0.018
GLASSES_RIM_WRAP_DEG = 12.0
# (az_deg, pol_deg) control points around the hairline (smoothstep interpolated); az 0=+X, 90=+Y(back), -90=-Y(front).
# v5f: scalp base front hairline sits at pol ~65..68 across the forehead (local recess pol 65..66 at the
# bang V-notch azimuths so forehead skin shows between the separated clumps); a deeper small part notch sits
# at az -102..-99 (pol 57..58); sides sit higher (pol 75..80) so the ears stay exposed; nape pol 98..104.
HAIRLINE_ANCHORS = [
    (-180.0, 79.0), (-170.0, 79.0), (-160.0, 77.0), (-150.0, 75.0), (-140.0, 72.0), (-132.0, 66.0),
    (-120.0, 67.0), (-112.0, 65.0), (-106.0, 62.0), (-102.0, 57.0), (-99.0, 58.0), (-94.0, 66.0),
    (-84.0, 68.0), (-72.0, 66.0), (-60.0, 65.0), (-48.0, 65.0), (-36.0, 66.0), (-26.0, 70.0),
    (-18.0, 75.0), (-8.0, 79.0), (0.0, 80.0), (15.0, 85.0), (30.0, 92.0), (55.0, 98.0), (90.0, 104.0),
    (125.0, 98.0), (155.0, 90.0), (170.0, 80.0), (180.0, 79.0),
]
NOSE_BRIDGE_TOP = 0.985


def sstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def head_z(h):
    if h >= 0.0:
        # v5a: slightly lowered, rounder crown (top -5.5% above h 0.35; face features sit below h 0.35).
        return HEAD_C.z + h * HEAD_RZ * (1.0 - 0.055 * sstep(0.35, 1.0, h))
    return HEAD_C.z + h * HEAD_RZ * HEAD_RZ_BOT


def head_h(z):
    return (z - HEAD_C.z) / (HEAD_RZ if z >= HEAD_C.z else HEAD_RZ * HEAD_RZ_BOT)


def head_taper(h):
    # v5c narrower soft-oval face: lower taper 0.070 (softer jaw inflation), top 0.060, cheek gain +3.7%
    # centered h -0.23 window 0.31 so the cheeks stay softly rounded without a puffed potato cheek.
    lower = sstep(0.10, -1.0, h)
    top = sstep(0.55, 1.0, h)
    cheek = math.exp(-((h + 0.23) / 0.31) ** 2)
    return (1.0 - 0.075 * lower) * (1.0 - 0.060 * top) * (1.0 + 0.036 * cheek)


def head_depth(h):
    # v5b: slightly softer lower-face flattening (0.022 -> 0.018) keeps the jaw/chin full and round.
    return 1.0 - 0.018 * sstep(-0.05, -1.0, h)


def head_chin_bump(h):
    # v5a: wider, softer chin advance (used with 0.012 in head_map_dir/head_surface_point).
    return sstep(-0.12, -0.55, h) * (1.0 - sstep(-0.82, -1.0, h))


def nose_sculpt(x, z):
    # Integrated human-nose sculpt field: forward (-Y) displacement of the single head mesh surface.
    # Reusable helper: bridge slope between the brows -> round tip -> two alae -> nostril/underside
    # recess -> shallow philtrum groove. There are NO separate nose parts; the surface itself reads
    # as a human nose through smooth shading and silhouette.
    disp = 0.0
    span = NOSE_BRIDGE_TOP - NOSE_Z
    u = max(0.0, min(1.0, (NOSE_BRIDGE_TOP - z) / span))
    if z <= NOSE_BRIDGE_TOP + 0.018:
        top_fade = 1.0 - sstep(NOSE_BRIDGE_TOP - 0.012, NOSE_BRIDGE_TOP + 0.014, z)
        # P2 r1: softer bridge -> tip connection (lower amp 0.0120 -> 0.0110, wider fade window, shallower
        # tip_blend so the bridge melts into the tip without a step line).
        amp_b = 0.0075 + 0.0112 * (u ** 1.25)
        wid_b = 0.0165 + 0.0130 * u
        tip_blend = 1.0 - 0.62 * sstep(NOSE_Z + 0.042, NOSE_Z - 0.012, z)
        disp += top_fade * tip_blend * amp_b * math.exp(-(x / wid_b) ** 2)
    # P2 r1: gentler rounded tip (protrusion 0.0245 -> 0.0205, x width 0.0235 -> 0.0215, softer z tail 0.0225)
    disp += 0.0205 * math.exp(-(x / 0.0215) ** 2 - ((z - NOSE_Z) / 0.0225) ** 2)
    # P2 r1: softer, slightly narrower alae (+/-0.0270, width 0.0155, protrusion 0.0100) blended into the tip
    for sx in (1.0, -1.0):
        disp += 0.0100 * math.exp(-((x - sx * 0.0270) / 0.0155) ** 2 - ((z - (NOSE_Z - 0.005)) / 0.014) ** 2)
    # Alar crease grooves (softer, moved inward with the narrower tip)
    for sx in (1.0, -1.0):
        disp -= 0.0014 * math.exp(-((x - sx * 0.0175) / 0.0055) ** 2 - ((z - (NOSE_Z - 0.002)) / 0.013) ** 2)
    # gentle alar-facial groove (soft negative gaussian beside the wings at x +/-0.040, z NOSE_Z-0.012)
    for sx in (1.0, -1.0):
        disp -= 0.0030 * math.exp(-((x - sx * 0.040) / 0.0065) ** 2 - ((z - (NOSE_Z - 0.012)) / 0.010) ** 2)
    # Nostril underside recesses (softer, +/-0.0115)
    for sx in (1.0, -1.0):
        disp -= 0.0056 * math.exp(-((x - sx * 0.0115) / 0.0058) ** 2 - ((z - (NOSE_Z - 0.0145)) / 0.0055) ** 2)
    disp -= 0.0030 * math.exp(-(x / 0.011) ** 2 - ((z - (NOSE_Z - 0.0175)) / 0.0066) ** 2)
    # Shallow philtrum / columella groove below the nose toward the upper lip
    disp -= 0.0020 * math.exp(-(x / 0.0055) ** 2 - ((z - (NOSE_Z - 0.028)) / 0.012) ** 2)
    return disp


def head_map_dir(d):
    h = d.z
    taper = head_taper(h)
    x = d.x * HEAD_RX * taper
    z = head_z(h)
    y = HEAD_C.y + d.y * HEAD_RY * head_depth(h)
    front = max(0.0, -d.y)
    y -= 0.012 * (front ** 1.2) * head_chin_bump(h)
    y -= sstep(0.05, 0.35, front) * nose_sculpt(x, z)
    return (x, y, z)


def head_mesh(name, segments=92, rings=56):
    verts = [head_map_dir(Vector((0.0, 0.0, 1.0)))]
    for r in range(1, rings):
        phi = math.pi * r / rings
        zc = math.cos(phi)
        rr = math.sin(phi)
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append(head_map_dir(Vector((rr * math.cos(th), rr * math.sin(th), zc))))
    verts.append(head_map_dir(Vector((0.0, 0.0, -1.0))))
    faces = []
    top = 0
    bot = len(verts) - 1
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((top, 1 + s, 1 + s1))
    for r in range(rings - 2):
        row = 1 + r * segments
        nxt = row + segments
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((row + s, nxt + s, nxt + s1, row + s1))
    last = 1 + (rings - 2) * segments
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot, last + s1, last + s))
    return mesh_object(name, verts, faces)


def head_surface_point(x, z):
    h = max(-0.999, min(0.999, head_h(z)))
    taper = head_taper(h)
    dx = x / (HEAD_RX * taper)
    rem = 1.0 - dx * dx - h * h
    if rem <= 1e-6:
        rem = 1e-6
    dy = -math.sqrt(rem)
    y = HEAD_C.y + dy * HEAD_RY * head_depth(h)
    front = -dy
    y -= 0.012 * (front ** 1.2) * head_chin_bump(h)
    y -= sstep(0.05, 0.35, front) * nose_sculpt(x, z)
    return Vector((x, y, z))


def head_surface_y(x, z):
    return head_surface_point(x, z).y


def head_normal(x, z):
    eps = 1e-3
    p = head_surface_point(x, z)
    px = head_surface_point(x + eps, z) - head_surface_point(x - eps, z)
    pz = head_surface_point(x, z + eps) - head_surface_point(x, z - eps)
    n = px.cross(pz)
    if n.length < 1e-8:
        n = Vector((x / (HEAD_RX * HEAD_RX), p.y / (HEAD_RY * HEAD_RY), (z - HEAD_C.z) / (HEAD_RZ * HEAD_RZ)))
    n.normalize()
    return p.y, n


def head_hair_pt(x, z, off):
    p = head_surface_point(x, z)
    _, n = head_normal(x, z)
    return tuple(p + n * off)


def hair_pt(az_deg, pol_deg, off=0.0):
    # Point on the scalp ellipsoid; az 0=+X, 90=+Y(back), -90=-Y(front); pol from +Z pole.
    a = math.radians(az_deg)
    t = math.radians(pol_deg)
    d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    p = HAIR_C + Vector((HAIR_R[0] * d.x, HAIR_R[1] * d.y, HAIR_R[2] * d.z))
    nrm = Vector((d.x / HAIR_R[0], d.y / HAIR_R[1], d.z / HAIR_R[2])).normalized()
    return tuple(p + nrm * off)


def hair_coil_dir(az_deg, pol_deg, off):
    # Convenience: hair coil control point + its outward scalp normal (for surface-aligned offsets).
    a = math.radians(az_deg)
    t = math.radians(pol_deg)
    d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    p = HAIR_C + Vector((HAIR_R[0] * d.x, HAIR_R[1] * d.y, HAIR_R[2] * d.z))
    nrm = Vector((d.x / HAIR_R[0], d.y / HAIR_R[1], d.z / HAIR_R[2])).normalized()
    return p + nrm * off


def hairline_pol(az_deg):
    # Asymmetric variable hairline: lifted front (~62..66 deg), further lifted at the part side
    # (az -100..-115 -> 53..55 deg, exposes forehead triangle), sides/above ears ~93, nape ~127.
    a = ((az_deg + 180.0) % 360.0) - 180.0
    A = HAIRLINE_ANCHORS
    for i in range(len(A) - 1):
        a0, p0 = A[i]
        a1, p1 = A[i + 1]
        if a0 <= a <= a1:
            t = (a - a0) / (a1 - a0)
            t = t * t * (3.0 - 2.0 * t)
            return p0 + (p1 - p0) * t
    return A[-1][1]


def hair_cap_off(az, pol):
    # Hidden thin scalp base: a low 0.004..0.008 clearance off the skull only to stop skin showing
    # between the coil locks (no cap silhouette / no old ridge waves).
    t = math.radians(pol)
    fade = math.sin(t) ** 0.6
    wave = math.sin(math.radians(6.0 * az + 16.0 * pol))
    return 0.0058 + fade * (0.0009 * wave)


def hair_cap_mesh(name, segments=48, rings=16):
    # Hidden thin scalp base shell (variable hairline) + tucked inner rim row.
    verts = [hair_pt(0.0, 0.0, 0.0)]
    for r in range(1, rings + 1):
        fr = r / float(rings)
        for s in range(segments):
            az = 360.0 * s / segments
            pol = fr * hairline_pol(az)
            verts.append(hair_pt(az, pol, hair_cap_off(az, pol)))
    rim_start = len(verts)
    for s in range(segments):
        az = 360.0 * s / segments
        pol = hairline_pol(az) + 2.0
        verts.append(hair_pt(az, pol, -0.004))
    faces = []
    top = 0
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((top, 1 + s, 1 + s1))
    for r in range(rings - 1):
        row = 1 + r * segments
        nxt = row + segments
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((row + s, nxt + s, nxt + s1, row + s1))
    last = 1 + (rings - 1) * segments
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((last + s, rim_start + s, rim_start + s1, last + s1))
    return mesh_object(name, verts, faces)


# ---- Parka torso / sleeves / neck profiles ---------------------------------------------------
PARKA_PROFILE = [  # P2 r1: shoulder corner rounded with inserted midpoints (z 0.466/0.494/0.514/0.531)
    (0.236, 0.000),
    (0.242, 0.040),
    (0.245, 0.080),
    (0.246, 0.125),
    (0.246, 0.175),
    (0.244, 0.230),
    (0.240, 0.285),
    (0.235, 0.340),
    (0.228, 0.390),
    (0.219, 0.432),
    (0.207, 0.466),
    (0.191, 0.494),
    (0.171, 0.514),
    (0.149, 0.531),
    (0.126, 0.548),
    (0.109, 0.566),
    (0.108, 0.572),
]
PARKA_SY = 0.62
# Sleeve centers sit outside the slimmer torso: inner edge overlaps the torso by 0.008..0.012 at every
# contact ring (no gap) while the outer silhouette clearly stands out from the body.
ARM_PROFILE = [  # (center_x magnitude, center_y, radius, z) — P2 r1: extra shoulder transition row
    (0.292, 0.000, 0.066, 0.000),
    (0.309, 0.000, 0.076, 0.050),
    (0.318, 0.000, 0.082, 0.130),
    (0.318, 0.000, 0.084, 0.220),
    (0.310, 0.000, 0.082, 0.310),
    (0.296, 0.000, 0.076, 0.380),
    (0.273, 0.000, 0.066, 0.435),
    (0.250, 0.000, 0.055, 0.472),
    (0.224, 0.000, 0.045, 0.500),
    (0.196, 0.000, 0.034, 0.522),
    (0.166, 0.000, 0.023, 0.538),
    (0.133, 0.000, 0.013, 0.549),
    (0.111, 0.000, 0.006, 0.556),
]
NECK_PROFILE = [  # P2 r1: radius -18% (0.098/0.095/0.093/0.095/0.096 -> ~0.080/0.078/0.076/0.078/0.079), top 0.730 -> 0.720
    (0.0804, 0.545),
    (0.0779, 0.600),
    (0.0763, 0.650),
    (0.0779, 0.700),
    (0.0787, 0.720),
]


def profile_at(profile, z):
    for i in range(len(profile) - 1):
        r0, z0 = profile[i]
        r1, z1 = profile[i + 1]
        if z0 <= z <= z1:
            u = (z - z0) / (z1 - z0) if z1 > z0 else 0.0
            return r0 + (r1 - r0) * u
    return profile[0][0] if z < profile[0][1] else profile[-1][0]


def parka_radius_at(z):
    return profile_at(PARKA_PROFILE, z)


def parka_front_y(z):
    return -PARKA_SY * parka_radius_at(z)


def arm_mesh(name, side, profile, segments=24):
    # Puffy sleeve as a circular loft whose center bends inward toward the shoulder at the top.
    verts = []
    faces = []
    n = len(profile)
    for (cx, cy, r, z) in profile:
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append((side * cx + r * math.cos(th), cy + r * math.sin(th), z))
    for i in range(n - 1):
        for s in range(segments):
            s1 = (s + 1) % segments
            a0 = i * segments + s
            a1 = i * segments + s1
            b0 = (i + 1) * segments + s
            b1 = (i + 1) * segments + s1
            faces.append((a0, a1, b1, b0))
    bot = len(verts)
    verts.append((side * profile[0][0], profile[0][1], profile[0][3]))
    top = len(verts)
    verts.append((side * profile[-1][0], profile[-1][1], profile[-1][3]))
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot, s1, s))
        faces.append((top, (n - 1) * segments + s, (n - 1) * segments + s1))
    return mesh_object(name, verts, faces)


clear_scene()

MATS = {}
for name, hx in PALETTE_HEX.items():
    nimg = normal_images[MATERIAL_NORMAL[name]] if MATERIAL_NORMAL.get(name) else None
    # base-name helper datablock (unused by the exported mesh; prefixed so it never collides with a P2 slot name)
    MATS[name] = clay_material("base_" + name, hex_to_linear_rgba(hx), PALETTE_ROUGHNESS[name], nimg)
SLOT_MATS = {}
for _pn, _sn, _bn in PRIM_SPECS:
    _nimg = normal_images[MATERIAL_NORMAL[_bn]] if MATERIAL_NORMAL.get(_bn) else None
    SLOT_MATS[_pn] = clay_material(_sn, hex_to_linear_rgba(PALETTE_HEX[_bn]), PALETTE_ROUGHNESS[_bn], _nimg)

parts = []


def add_part(obj, mat_name, shape_desc):
    if mat_name not in MATS:
        raise RuntimeError("unknown material " + mat_name)
    assign_mat(obj, MATS[mat_name])
    parts.append({"obj": obj, "name": obj.name, "material": mat_name, "shape": shape_desc})


# ---- Body: olive/charcoal parka torso, set-in sleeves, placket, buttons, zipper pull -------
add_part(lathe("parka_body", PARKA_PROFILE, 40, scale=(1.0, PARKA_SY, 1.0), location=(0.0, 0.0, 0.0)),
         "clay_parka_olive", "lathe (broad-shoulder olive parka torso, flat cut hem at z=0)")
add_part(arm_mesh("parka_arm_r", 1.0, ARM_PROFILE), "clay_parka_olive",
         "custom loft (right set-in sleeve rolling into shoulder, flat cut hem at z=0)")
add_part(arm_mesh("parka_arm_l", -1.0, ARM_PROFILE), "clay_parka_olive",
         "custom loft (left set-in sleeve rolling into shoulder, flat cut hem at z=0)")

placket_pts = []
for i in range(9):
    u = i / 8.0
    pz = 0.030 + 0.500 * u
    placket_pts.append((0.0, parka_front_y(pz) - 0.006, pz))
add_part(swept_lock("placket", placket_pts, 0.022, 0.012, radial=10, samples_per_seg=4,
                    end_width=0.85, end_thick=0.75, center=(0.0, 0.12, 0.28)),
         "clay_parka_olive", "swept flattened lock (front placket strip)")

for bname, bz in (("button_top", 0.400), ("button_mid", 0.310), ("button_low", 0.220)):
    by = parka_front_y(bz) - 0.017
    add_part(ellipsoid(bname, 0.024, (0.0, by, bz), scale=(1.0, 0.50, 1.0), segments=14, rings=8),
             "clay_button", "ellipsoid (front placket toggle button)")

add_part(ellipsoid("zipper_pull", 0.016, (0.0, parka_front_y(0.505) - 0.020, 0.505),
                   scale=(0.70, 0.45, 1.55), segments=12, rings=8),
         "clay_button", "ellipsoid (tall zipper pull above top button)")

add_part(lathe("neck", NECK_PROFILE, 20, scale=(1.0, 0.94, 1.0), location=(0.0, 0.005, 0.0)),
         "clay_skin", "lathe (thicker short neck between chin and turtleneck)")

# ---- Round 6 (v4) reusable helpers: ear anatomy, clay hair coils, shear collar tufts --------
def ear_origin(side):
    return Vector((side * EAR_C.x, EAR_C.y, EAR_C.z))


def ear_axes(side):
    # Right-handed-ish local ear frame: o = outward (tilted slightly forward), w = back (flares out), up.
    t = math.radians(EAR_TILT_DEG)
    o = Vector((side * math.cos(t), -math.sin(t), 0.0))
    w = Vector((side * math.sin(t), math.cos(t), 0.0))
    return o, w, Vector((0.0, 0.0, 1.0))


def ear_pt(side, lx, ly, lz):
    # Local ear coords: lx outward thickness, ly front(-)/back(+) width, lz up (v5a: compact 0.94x, close-set).
    o, w, up = ear_axes(side)
    v = ear_origin(side) + o * (lx * EAR_SCALE) + w * (ly * EAR_SCALE) + up * (lz * EAR_SCALE)
    return (v.x, v.y, v.z)


def ear_ellipsoid(name, side, local_center, radii, segments=16, rings=10):
    o, w, up = ear_axes(side)
    origin = ear_pt(side, *local_center)
    sradii = tuple(r * EAR_SCALE for r in radii)
    return oriented_ellipsoid(name, sradii, origin, o, w, up, segments, rings)


def ear_helix_points(side):
    # C-shaped helix rim curve: front-upper curl -> top -> back -> lower-back near the lobe.
    local = [
        (0.010, -0.026, 0.030), (0.009, -0.016, 0.044), (0.008, 0.002, 0.050),
        (0.007, 0.022, 0.043), (0.005, 0.036, 0.026), (0.004, 0.041, 0.004),
        (0.003, 0.038, -0.020), (0.002, 0.028, -0.040), (0.002, 0.014, -0.050),
    ]
    return [ear_pt(side, *q) for q in local]


def ear_antihelix_points(side):
    # Parallel inner ridge that bends down toward the concha.
    local = [
        (0.0190, -0.004, 0.028), (0.0195, 0.012, 0.028), (0.0200, 0.020, 0.014),
        (0.0200, 0.021, -0.002), (0.0190, 0.016, -0.016),
    ]
    return [ear_pt(side, *q) for q in local]


def ear_crus_points(side):
    # Short crus ridge branching from the antihelix into the concha bowl.
    local = [(0.0200, 0.018, 0.002), (0.0205, 0.008, -0.002), (0.0205, -0.002, -0.006)]
    return [ear_pt(side, *q) for q in local]


def hair_coil(name, coords, width_r, thick_r, mat, desc, radial=10, samples=7,
              end_w=0.34, end_t=0.32, start_w=1.0, start_t=1.0):
    # Reusable clay-coil lock: coords = [(az_deg, pol_deg, off), ...] on the scalp ellipsoid.
    # Thickness follows the radial direction from HAIR_C, width crosses the flow, tip tapers.
    pts = [tuple(hair_coil_dir(az, pol, off)) for (az, pol, off) in coords]
    obj = swept_lock(name, pts, width_r, thick_r, radial=radial, samples_per_seg=samples,
                     end_width=end_w, end_thick=end_t, center=(HAIR_C.x, HAIR_C.y, HAIR_C.z),
                     start_width=start_w, start_thick=start_t)
    add_part(obj, mat, desc)


def ribbon_point_at(pts, u):
    # Deterministic polyline sample (u in 0..1) used to stagger collar tufts along a ribbon.
    u = max(0.0, min(1.0, u))
    seg = len(pts) - 1
    f = u * seg
    i = min(int(f), seg - 1)
    t = f - i
    a = Vector(pts[i])
    b = Vector(pts[i + 1])
    return a + (b - a) * t


def collar_tuft(name, center, radius, scale, rot, tags):
    # Small surface-aligned fleece tuft ellipsoid (deterministic shirred collar texture).
    obj = ellipsoid(name, radius, center, scale=scale, rot=rot, segments=14, rings=8)
    add_part(obj, "clay_fur_brown", "ellipsoid (staggered fleece tuft on shirred collar, r %.3f %s)" % (radius, tags))


# ---- Neckwear: cream knit turtleneck 2 rolls -> neat navy scarf -> open shirred fleece collar ----
add_part(lathe("neck", NECK_PROFILE, 20, scale=(1.0, 0.94, 1.0), location=(0.0, 0.005, 0.0)),
         "clay_skin", "lathe (thicker short neck between chin and turtleneck)")

add_part(torus("knit_outer_roll", 0.116, 0.038, (0.0, 0.000, 0.590), scale=(1.0, 0.95, 0.96),
               rot=(math.radians(2.0), 0.0, 0.0), seg_major=32, seg_min=10),
         "clay_knit_cream", "torus (outer cream knit turtleneck roll)")
add_part(torus("knit_inner_roll", 0.100, 0.027, (0.0, 0.000, 0.605), scale=(1.0, 0.95, 0.96),
               rot=(math.radians(-2.0), 0.0, 0.0), seg_major=32, seg_min=10),
         "clay_knit_cream", "torus (inner cream knit turtleneck roll hugging neck)")

# Neat thinner navy scarf loops (kept distinct from the open brown collar below/around).
add_part(torus("scarf_loop_lower", 0.162, 0.030, (0.0, -0.004, 0.560), scale=(1.02, 0.95, 0.93),
               rot=(math.radians(5.0), 0.0, math.radians(2.0)), seg_major=32, seg_min=12),
         "clay_scarf_navy", "torus (lower neat navy scarf loop around collar)")
add_part(torus("scarf_loop_upper", 0.146, 0.026, (0.0, -0.002, 0.585), scale=(1.01, 0.95, 0.92),
               rot=(math.radians(-4.0), 0.0, math.radians(-2.0)), seg_major=32, seg_min=12),
         "clay_scarf_navy", "torus (upper neat navy scarf loop around neck)")

tail_pts = [
    (0.004, -0.150, 0.584), (0.008, -0.166, 0.548), (0.011, parka_front_y(0.500) - 0.030, 0.500),
    (0.013, parka_front_y(0.450) - 0.032, 0.450), (0.015, parka_front_y(0.400) - 0.032, 0.400),
    (0.016, parka_front_y(0.350) - 0.032, 0.350), (0.018, parka_front_y(0.300) - 0.030, 0.300),
    (0.019, parka_front_y(0.262) - 0.028, 0.262),
]
add_part(swept_lock("scarf_tail", tail_pts, 0.036, 0.015, radial=12, samples_per_seg=6,
                    end_width=0.90, end_thick=0.85, center=(0.010, 0.150, 0.420)),
         "clay_scarf_navy", "swept flattened lock (slim navy scarf tail hanging in collar opening)")
for fi, fx in enumerate((-0.010, 0.008, 0.026, 0.044)):
    fpts = [(fx, parka_front_y(0.266) - 0.034, 0.266),
            (fx + 0.004 * (1 if fi % 2 == 0 else -1), parka_front_y(0.240) - 0.034, 0.240),
            (fx + 0.002 * (1 if fi % 2 == 0 else -1), parka_front_y(0.214) - 0.034, 0.214)]
    add_part(swept_tube("scarf_fringe_%d" % fi, fpts, 0.0062, radial=6, samples_per_seg=4, end_radius=0.0042),
             "clay_scarf_navy", "swept tube (scarf tail fringe strand)")

# ---- Open-front shirred fleece collar (C band + 2 broad flat lapels + shoulder fleece + 48 tufts) ----
band_angles = (-50.0, -22.0, 10.0, 45.0, 75.0, 90.0, 105.0, 135.0, 170.0, 202.0, 230.0)
band_rx, band_ry = 0.186, 0.146
band_pts = []
for ang in band_angles:
    a = math.radians(ang)
    band_pts.append((band_rx * math.cos(a), 0.006 + band_ry * math.sin(a), 0.575 + 0.011 * math.sin(a)))
BAND_THICK = 0.027
add_part(swept_lock("shear_collar_band", band_pts, 0.045, BAND_THICK, radial=12, samples_per_seg=6,
                    end_width=0.84, end_thick=0.72, center=(0.0, 0.006, 0.575)),
         "clay_fur_brown", "swept flattened ribbon (open C fleece collar band around neck back and shoulders, gap at front)")

lapel_zs = (0.558, 0.535, 0.508, 0.480, 0.452, 0.436)
lapel_xs = (0.118, 0.114, 0.110, 0.104, 0.098, 0.094)
LAPEL_WIDTH = 0.050
LAPEL_THICK = 0.023
lapel_paths = {}
for side, sname in ((1.0, "r"), (-1.0, "l")):
    lpts = [(side * lx, parka_front_y(lz) - 0.022, lz) for lx, lz in zip(lapel_xs, lapel_zs)]
    lapel_paths[side] = lpts
    add_part(swept_lock("shear_lapel_" + sname, lpts, LAPEL_WIDTH, LAPEL_THICK, radial=12, samples_per_seg=6,
                        end_width=0.88, end_thick=0.76, center=(side * 0.095, 0.160, 0.500)),
             "clay_fur_brown", "swept flattened ribbon (broad flat front fleece lapel width 0.100 thick 0.046 opening inward, bottom z=0.436)")

for side, sname in ((1.0, "r"), (-1.0, "l")):
    add_part(ellipsoid("fur_shoulder_" + sname, 0.050, (side * 0.152, 0.020, 0.560),
                       scale=(1.18, 1.05, 0.82), rot=(0.0, side * math.radians(10.0), 0.0),
                       segments=18, rings=10),
             "clay_fur_brown", "ellipsoid (soft fleece shoulder volume blending band into shoulder)")

tuft_i = 0
# v4b: 48 small dense tufts (r 0.015..0.021) embedded 40..55% into the fleece ribbon surface
# (deterministic shrink/stagger; low scale variance) so the collar reads as a soft fleece surface.
# 24 band tufts: 3 staggered rows x 8 around the C band.
for ti in range(24):
    row = ti % 3
    idx = ti // 3
    ang = -46.0 + 272.0 * idx / 7.0 + (row - 1) * 10.0
    a = math.radians(ang)
    drop = (-0.027, 0.0, 0.027)[row]
    tv = 0.015 + 0.006 * ((idx * 3 + row * 2 + 1) % 7) / 6.0
    embed = 0.40 + 0.15 * ((idx * 5 + row * 3) % 5) / 4.0
    sc = (0.64 + 0.06 * ((idx + row) % 3) / 2.0,
          1.10 + 0.08 * ((idx * 2 + row) % 3) / 2.0,
          0.96 + 0.05 * ((idx + 2 * row) % 3) / 2.0)
    r_rad = tv * sc[0]
    dr = BAND_THICK - r_rad * (2.0 * embed - 1.0)
    tz = 0.575 + 0.011 * math.sin(a) + drop + 0.002 * math.sin(2.0 * a)
    tx = (band_rx + dr) * math.cos(a)
    ty = 0.006 + (band_ry + dr) * math.sin(a)
    collar_tuft("fur_tuft_%02d" % tuft_i, (tx, ty, tz), tv, sc, (0.0, 0.0, a),
                "band row%d" % row)
    tuft_i += 1
# 24 lapel tufts (12 per lapel): 3 staggered columns x 4 rows on the outer lapel face.
for side, sname in ((1.0, "r"), (-1.0, "l")):
    for col in range(3):
        xoff = side * (-0.030 + 0.030 * col)
        for ri in range(4):
            u = min(0.97, 0.09 + 0.82 * ri / 3.0 + (0.11 if col == 1 else 0.0))
            base = ribbon_point_at(lapel_paths[side], u)
            tv = 0.015 + 0.006 * ((col * 5 + ri * 3 + 1) % 7) / 6.0
            embed = 0.40 + 0.15 * ((col * 3 + ri * 2 + 1) % 5) / 4.0
            sc = (1.08 + 0.08 * ((ri + col) % 3) / 2.0,
                  0.64 + 0.06 * ((ri * 2 + col) % 3) / 2.0,
                  0.96 + 0.05 * ((ri + 2 * col) % 3) / 2.0)
            r_th = tv * sc[1]
            tx = base.x + xoff
            ty = base.y - LAPEL_THICK + r_th * (2.0 * embed - 1.0)
            tz = base.z + 0.003 * math.sin(3.0 * u + col)
            collar_tuft("fur_tuft_%02d" % tuft_i, (tx, ty, tz), tv, sc,
                        (0.0, 0.0, side * math.radians(-8.0)),
                        "lapel %s col%d" % (sname, col))
            tuft_i += 1

# ---- Head (single mesh with integrated nose sculpt and no separate nose parts) -------------
add_part(head_mesh("head", segments=92, rings=56), "clay_skin",
         "deformed asymmetric parametric ellipsoid with integrated nose sculpt field (92x56: slightly clearer bridge link from between the brows, less bulbous round tip, low wider alae, alar-facial groove, nostril/underside recess, columella/philtrum groove; v5f narrower soft-oval face with shorter lower chin RZ_BOT 0.882, soft jaw, rounded chin, lowered crown, no separate nose parts)")

# ---- Layered anatomical ears: base + C-helix rim + antihelix + crus + concha recess + tragus + lobe ----
for side, sname in ((1.0, "r"), (-1.0, "l")):
    add_part(ear_ellipsoid("ear_base_" + sname, side, (0.0, 0.0, 0.0), (0.024, 0.047, 0.058),
                           segments=18, rings=12),
             "clay_skin", "oriented ellipsoid (ear base plate embedded on head side, tilted back/out)")
    add_part(swept_tube("ear_helix_" + sname, ear_helix_points(side), 0.0094 * EAR_SCALE, radial=8,
                        samples_per_seg=6, end_radius=0.0064 * EAR_SCALE),
             "clay_skin", "swept tube (C-shaped helix rim from front-upper curl over top/back down to lobe, v5a compact 0.94x)")
    add_part(swept_tube("ear_antihelix_" + sname, ear_antihelix_points(side), 0.0068 * EAR_SCALE, radial=8,
                        samples_per_seg=6, end_radius=0.0046 * EAR_SCALE),
             "clay_skin", "swept tube (antihelix inner ridge parallel to helix, descending toward concha)")
    add_part(swept_tube("ear_crus_" + sname, ear_crus_points(side), 0.0054 * EAR_SCALE, radial=8,
                        samples_per_seg=5, end_radius=0.0038 * EAR_SCALE),
             "clay_skin", "swept tube (short crus ridge branching into concha)")
    add_part(ear_ellipsoid("ear_concha_" + sname, side, (0.0220, -0.006, -0.004), (0.0036, 0.014, 0.021),
                           segments=14, rings=10),
             "clay_blush", "oriented ellipsoid (recessed concha inner-ear layer, very subtle clay_blush)")
    add_part(ear_ellipsoid("ear_tragus_" + sname, side, (0.0140, -0.032, -0.004), (0.011, 0.0085, 0.0145),
                           segments=14, rings=10),
             "clay_skin", "oriented ellipsoid (small tragus flap at front-lower ear)")
    add_part(ear_ellipsoid("ear_lobe_" + sname, side, (0.0060, 0.004, -0.050), (0.013, 0.020, 0.016),
                           segments=16, rings=10),
             "clay_skin", "oriented ellipsoid (soft rounded earlobe at bottom of ear)")

# Ear surface vertices (local == world) kept for the glasses temple clearance contract check.
EAR_CHECK_VERTS = []
for _p in parts:
    if _p["name"].startswith("ear_"):
        for _v in _p["obj"].data.vertices:
            EAR_CHECK_VERTS.append((_v.co.x, _v.co.y, _v.co.z))

# ---- Clay doll face v5f: narrow-sclera clear gentle dark-brown smiling eyes, natural soft brows, fuller dusty-rose smile ----
# v5f: sclera x narrowed 0.035 -> 0.033 (0.033 x 0.0095 x 0.0155) so the visible side white beside the
# 0.035 iris is minimal; sclera z 0.0155 is still SHORTER than the iris radius 0.0175 so almost no white
# shows above/below; iris lowered to local z -0.0006 so the iris bottom reaches past the sclera edge (no
# white slit under the iris); outer eye tilt 2.8 -> 3.0 deg; upper-lid hood lower edge local z 0.0130
# covers only the top ~13% of the iris; lower lid keeps the thinner, subtler sliver (0.036 x 0.0090 x
# 0.0024 at z -0.0198, tucked behind and just below the sclera bottom); upper lash = gentle
# centre-convex smile crescent r 0.0015 with <=1 deg outer lift; crisp 0.0040 upper-left iris highlight.
# P2 r1: eye assembly uniformly enlarged in x/z by EYE_SCALE (1.35); depth (y radii) kept so layering stays valid.
ULID_RX, ULID_RZ, ULID_CZ = 0.044 * EYE_SCALE, 0.0105 * EYE_SCALE, 0.0235 * EYE_SCALE
for side, sname in ((1.0, "r"), (-1.0, "l")):
    ex = EYE_X * side
    py, nrm = head_normal(ex, EYE_Z)
    P = Vector((ex, py, EYE_Z))
    q = nrm.to_track_quat("-Y", "Z")
    rot_m = q.to_matrix() @ Matrix.Rotation(-side * math.radians(3.0), 3, "Y")
    rot_e = rot_m.to_euler()
    rot_xyz = (rot_e.x, rot_e.y, rot_e.z)

    def eye_center(lc):
        return tuple(P + rot_m @ Vector(lc))

    def eye_layer(part_name, mat_name, radii, local_center, segments, rings, desc):
        obj = ellipsoid(part_name, 1.0, eye_center(local_center), scale=radii, rot=rot_xyz,
                        segments=segments, rings=rings)
        add_part(obj, mat_name, desc)

    ES = EYE_SCALE
    eye_layer("sclera_" + sname, "clay_sclera", (0.033 * ES, 0.0095, 0.0155 * ES), (0.0, 0.0, 0.0), 24, 12,
              "ellipsoid (P2 r1: soft almond clay sclera x1.35, face-normal aligned, 3.0 deg outer lift, x radius 0.0446, vertical 0.0209, depth 0.0095)")
    eye_layer("iris_rim_" + sname, "clay_pupil", (0.0175 * ES, 0.0042, 0.0175 * ES), (0.0, -0.0076, -0.0006 * ES), 20, 10,
              "ellipsoid (P2 r1: dark espresso iris rim x1.35, diameter 0.0473, centred -0.0008 so the bottom meets the sclera edge)")
    eye_layer("iris_" + sname, "clay_iris_brown", (0.0150 * ES, 0.0038, 0.0150 * ES), (0.0, -0.0090, -0.0006 * ES), 20, 10,
              "ellipsoid (P2 r1: deep warm brown iris diameter 0.0405)")
    eye_layer("pupil_" + sname, "clay_pupil", (0.0068 * ES, 0.0028, 0.0076 * ES), (0.0, -0.0107, -0.0006 * ES), 14, 8,
              "ellipsoid (P2 r1: warm dark pupil 0.0184 x 0.0205)")
    hi_x, hi_z = -0.0050 * ES, 0.0076 * ES
    iris_cy, iris_ry, iris_cz = -0.0090, 0.0038, -0.0006 * ES
    iris_rx, iris_rz = 0.0150 * ES, 0.0150 * ES
    rel_z = hi_z - iris_cz
    under = math.sqrt(max(1.0 - (hi_x / iris_rx) ** 2 - (rel_z / iris_rz) ** 2, 1e-6))
    iris_surf_y = iris_cy - iris_ry * under
    hi_cy = (iris_surf_y - 0.0006) + 0.0012
    eye_layer("eye_hi_" + sname, "clay_sclera", (0.0040 * ES, 0.0014, 0.0041 * ES), (hi_x, hi_cy, hi_z), 12, 8,
              "ellipsoid (P2 r1: crisp clay_sclera eye highlight 0.0054, upper-left iris spot)")
    eye_layer("upper_lid_" + sname, "clay_skin", (ULID_RX, 0.0080, ULID_RZ), (0.0, -0.0045, ULID_CZ), 20, 12,
              "ellipsoid (P2 r1: flat flush skin upper eyelid hood x1.35, lower edge covers only the iris top ~13%)")
    eye_layer("lower_lid_" + sname, "clay_skin", (0.036 * ES, 0.0090, 0.0024 * ES), (0.0, 0.0045, -0.0198 * ES), 20, 10,
              "ellipsoid (P2 r1: thin subtle lower lid sliver x1.35 tucked deep behind and just below the sclera bottom)")
    lash_pts = []
    for i in range(7):
        u = i / 6.0
        lx = -side * 0.024 * ES + side * 0.050 * ES * u
        edge_z = ULID_CZ - ULID_RZ * math.sqrt(max(1.0 - (lx / ULID_RX) ** 2, 0.0))
        lz = edge_z - 0.0007 + 0.0015 * ES * (math.sin(math.pi * u) ** 1.2) + 0.0006 * ES * u
        ly = -0.0128 + 0.0018 * ((2.0 * u - 1.0) ** 2)
        lash_pts.append(eye_center((lx, ly, lz)))
    add_part(swept_tube("upper_lash_" + sname, lash_pts, 0.0018, radial=8, samples_per_seg=4, end_radius=0.0017),
             "clay_brow_mouth", "swept tube (P2 r1: gentle centre-convex smile-arc upper lash line r 0.0018->0.0017, outer lift <=1 deg)")

# Brows v5f: thick, relaxed, natural straight-to-gentle-arch brows (r 0.0121 -> 0.0090), lower arch 0.0050,
# softer brown #3B2D26, outer end x 0.150 with a fuller outer radius so the tail is not thin, sunk 0.004
# into the skin. Inner end x 0.060; clear of the rim tube (contract-checked in 3D).
BROW_RADIUS = 0.0121
BROW_END_RADIUS = 0.0090
BROW_CENTER_PTS = []
for side, sname in ((1.0, "r"), (-1.0, "l")):
    brow_pts = []
    for i in range(7):
        u = i / 6.0
        bx = side * (0.044 + 0.090 * u)  # P2 r1: brow range shifted inward with the smaller IPD
        bz = 0.926 + HEAD_LIFT + 0.0050 * (math.sin(math.pi * (u ** 0.85)) ** 1.2) + 0.0030 * u
        by = head_surface_y(bx, bz) + 0.004
        brow_pts.append((bx, by, bz))
        BROW_CENTER_PTS.append((bx, by, bz))
    add_part(swept_tube("brow_" + sname, brow_pts, BROW_RADIUS, radial=10, samples_per_seg=4, end_radius=BROW_END_RADIUS),
             "clay_brow_mouth", "swept tube (thick relaxed natural straight-gentle-arch brow r 0.0121->0.0090, arch 0.0050, x 0.060..0.150, fuller rounded outer taper)")

# Lips v5f: natural fuller dusty-rose (#E9B6A7, roughness 0.90) with outward-facing (flipped) swept-lock
# normals and slightly reduced forward protrusion so the lip surface receives key light instead of shading
# as a dark brick band; warm closed smile (half width 0.081) with gentle corner lift 0.0120,
# fuller clay lip volume (upper 0.0078x0.0096, lower 0.0104x0.0116, lower fuller), clearer mouth line r 0.0015,
# subtle cupid's bow.
MOUTH_HALF = 0.081
MOUTH_LIFT = 0.0120
mouth_pts = []
for i in range(9):
    sx = -MOUTH_HALF + 2.0 * MOUTH_HALF * i / 8.0
    u = sx / MOUTH_HALF
    sz = LIP_Z + MOUTH_LIFT * u * u
    sy = head_surface_y(sx, sz) - 0.0155
    mouth_pts.append((sx, sy, sz))
add_part(swept_tube("mouth_line", mouth_pts, 0.0015, radial=8, samples_per_seg=4, end_radius=0.0015),
         "clay_brow_mouth", "swept tube (clear soft close-mouth line r 0.0015 with gently lifted corners)")

lip_upper_pts = []
for i in range(7):
    sx = -0.077 + 0.154 * i / 6.0
    u = sx / 0.077
    zline = LIP_Z + MOUTH_LIFT * u * u
    sz = zline + 0.0078 * (1.0 - u * u) - 0.0015 * (1.0 - u * u) * math.cos(2.0 * math.pi * sx / 0.060)
    sy = head_surface_y(sx, sz) - 0.0078
    lip_upper_pts.append((sx, sy, sz))
add_part(swept_lock("lip_upper", lip_upper_pts, 0.0078, 0.0096, radial=12, samples_per_seg=6,
                    end_width=0.48, end_thick=0.50, center=(0.0, 0.10, LIP_Z), flip=True),
         "clay_lips", "swept flattened lock (fuller cupid's-bow upper lip 0.0078x0.0096, half 0.077, outward-flipped normals)")

lip_lower_pts = []
for i in range(7):
    sx = -0.074 + 0.148 * i / 6.0
    u = sx / 0.074
    zline = LIP_Z + MOUTH_LIFT * u * u
    sz = zline - 0.0084 * (1.0 - u * u)
    sy = head_surface_y(sx, sz) - 0.0096
    lip_lower_pts.append((sx, sy, sz))
add_part(swept_lock("lip_lower", lip_lower_pts, 0.0104, 0.0116, radial=14, samples_per_seg=6,
                    end_width=0.48, end_thick=0.50, center=(0.0, 0.10, LIP_Z), flip=True),
         "clay_lips", "swept flattened lock (fuller natural lower lip 0.0104x0.0116, half 0.074, outward-flipped normals)")

# ---- v5f (v5d geometry kept): thin wire glasses: 2 smooth round rims + raised arched bridge + 2 gently curved temples + small hinge beads ----
GLASSES_Y = head_surface_y(GLASSES_RIM_X, EYE_Z + GLASSES_RIM_ZOFF) - GLASSES_FRONT_OFFSET
GLASSES_Z = EYE_Z + GLASSES_RIM_ZOFF
GLASSES_WRAP = math.radians(GLASSES_RIM_WRAP_DEG)
GLASSES_OUTER = (GLASSES_RIM_MAJOR * math.cos(GLASSES_WRAP), GLASSES_RIM_MAJOR * math.sin(GLASSES_WRAP))
RIM_OUTER_X = GLASSES_RIM_X + GLASSES_OUTER[0]
RIM_OUTER_Y = GLASSES_Y + GLASSES_OUTER[1]
RIM_INNER_X = GLASSES_RIM_X - GLASSES_OUTER[0]
RIM_INNER_Y = GLASSES_Y - GLASSES_OUTER[1]
RIM_RING_PTS = []
for _side in (1.0, -1.0):
    for _i in range(72):
        _a = 2.0 * math.pi * _i / 72
        _lx = GLASSES_RIM_MAJOR * math.cos(_a)
        _lz = GLASSES_RIM_MAJOR * math.sin(_a)
        RIM_RING_PTS.append((_side * GLASSES_RIM_X + _lx * math.cos(GLASSES_WRAP),
                             GLASSES_Y + _lx * _side * math.sin(GLASSES_WRAP),
                             GLASSES_Z + _lz))
for side, sname in ((1.0, "r"), (-1.0, "l")):
    add_part(torus("glasses_rim_" + sname, GLASSES_RIM_MAJOR, GLASSES_RIM_MINOR,
                   (side * GLASSES_RIM_X, GLASSES_Y, GLASSES_Z), scale=(1.0, 1.0, 1.0),
                   rot=(math.pi / 2.0, 0.0, side * GLASSES_WRAP), seg_major=56, seg_min=10),
             "clay_pupil", "torus (thin round wire rim ring, major 0.0655, outer diameter 0.1374, tube 0.0032, 56x10 smooth segments, 12 deg face wrap)")
    add_part(ellipsoid("glasses_hinge_" + sname, GLASSES_HINGE_R, (side * RIM_OUTER_X, RIM_OUTER_Y, GLASSES_Z),
                       scale=(0.80, 1.20, 0.80), segments=12, rings=8),
             "clay_pupil", "ellipsoid (small restrained hinge bead at outer rim / temple joint)")
# Arched bridge: rises above the nose root (centre z = GLASSES_Z + 0.014, pushed slightly forward).
BRIDGE_ARCH_Z = 0.014
BRIDGE_HALF = 0.686 * RIM_INNER_X
bridge_pts = [(-RIM_INNER_X, RIM_INNER_Y, GLASSES_Z + 0.001),
              (-BRIDGE_HALF, RIM_INNER_Y - 0.0040, GLASSES_Z + 0.008),
              (0.0, RIM_INNER_Y - 0.0060, GLASSES_Z + BRIDGE_ARCH_Z),
              (BRIDGE_HALF, RIM_INNER_Y - 0.0040, GLASSES_Z + 0.008),
              (RIM_INNER_X, RIM_INNER_Y, GLASSES_Z + 0.001)]
add_part(swept_tube("glasses_bridge", bridge_pts, GLASSES_BRIDGE_MINOR, radial=8, samples_per_seg=4,
                    end_radius=GLASSES_BRIDGE_MINOR),
         "clay_pupil", "swept tube (thin raised arched bridge over the nose root, r 0.0030)")

TEMPLE_CENTER_PTS = []
for side, sname in ((1.0, "r"), (-1.0, "l")):
    tpts = [(side * RIM_OUTER_X, RIM_OUTER_Y, GLASSES_Z)]
    for tx, tz in ((0.176, 0.9435), (0.200, 0.9465), (0.222, 0.9500), (0.236, 0.9520)):
        tpts.append((side * tx, head_surface_y(tx, tz) - 0.014, tz))
    # P2 r1: rise smoothly over the larger ear top (EAR_C/EAR_SCALE derived) and hook behind it.
    _ear_top_x = EAR_C.x + (0.983 * 0.008 + 0.182 * 0.002) * EAR_SCALE
    _ear_top_z = EAR_C.z + 0.050 * EAR_SCALE + 0.0094 * EAR_SCALE
    tpts.append((side * round(_ear_top_x + 0.008, 3), -0.060, round(_ear_top_z + 0.010, 3)))
    tpts.append((side * round(_ear_top_x + 0.020, 3), -0.030, round(_ear_top_z + 0.014, 3)))
    tpts.append((side * round(_ear_top_x + 0.022, 3), -0.002, round(_ear_top_z + 0.006, 3)))
    tpts.append((side * round(_ear_top_x + 0.019, 3), 0.016, round(_ear_top_z - 0.004, 3)))
    for tp in tpts:
        TEMPLE_CENTER_PTS.append(tp)
    add_part(swept_tube("glasses_temple_" + sname, tpts, GLASSES_TEMPLE_MINOR, radial=8, samples_per_seg=6,
                        end_radius=GLASSES_TEMPLE_MINOR),
             "clay_pupil", "swept tube (thin gently upward-curving temple arm from outer rim rising over the upper ear top and hooking behind it, r 0.0030)")

# ---- Clay-coil layered hair v5f: hidden scalp base + 16 volume coils + 20 surface strands + 9 fringe + 1 temple (separated staggered clump tips, short pol-63 fillers, narrow V skin notches) ----
add_part(hair_cap_mesh("hair_scalp", segments=48, rings=16), "clay_hair_black",
         "hidden thin scalp base shell hugging the skull (clearance ~0.004..0.008, low variable hairline across the full forehead with a small part notch near az -101; no helmet silhouette)")

volume_coils = [
    ("hair_coil_vol_00", [(-93, 32, 0.014), (-85, 45, 0.028), (-70, 53, 0.032), (-55, 60, 0.032), (-40, 67, 0.030), (-31, 70, 0.026), (-27, 72, 0.022)],
     0.032, 0.022, "clay_hair_black", "clay coil volume clump (right long bang clump C from observer-left off-center part sweeping to right outer brow, rounded downward lobe tip az -27 pol 72)"),
    ("hair_coil_vol_01", [(-91, 32, 0.014), (-87, 45, 0.026), (-80, 52, 0.028), (-72, 57, 0.028), (-64, 61, 0.026), (-57, 63, 0.022)],
     0.026, 0.018, "clay_hair_black", "clay coil volume clump (right bang filler between clumps A and B ending short at az -57 pol 63 so a narrow V notch of forehead skin opens between the tips)"),
    ("hair_coil_vol_02", [(-90, 36, 0.014), (-88, 50, 0.028), (-83, 57, 0.030), (-78, 63, 0.030), (-72, 68, 0.028), (-69, 72, 0.024)],
     0.031, 0.021, "clay_hair_black", "clay coil volume clump (inner right bang clump A, distinct rounded downward lobe tip az -69 pol 72)"),
    ("hair_coil_vol_03", [(-92, 34, 0.014), (-80, 46, 0.028), (-62, 54, 0.030), (-44, 61, 0.030), (-28, 68, 0.028), (-19, 72, 0.024), (-15, 75, 0.018)],
     0.030, 0.020, "clay_hair_black", "clay coil volume clump (right outer bang sweep to right temple, rounded blunt outer end az -15 pol 75 clear above the ear)"),
    ("hair_coil_vol_04", [(-94, 36, 0.012), (-90, 47, 0.026), (-80, 54, 0.030), (-68, 60, 0.030), (-57, 66, 0.028), (-50, 70, 0.026), (-47, 73, 0.024)],
     0.033, 0.022, "clay_hair_black", "clay coil volume clump (right mid bang clump B, distinct rounded downward lobe tip az -47 pol 73 above the right eye)"),
    ("hair_coil_vol_05", [(-92, 36, 0.014), (-87, 46, 0.026), (-79, 53, 0.028), (-70, 58, 0.026), (-62, 61, 0.026), (-55, 63, 0.022)],
     0.026, 0.018, "clay_hair_black", "clay coil volume clump (right bang filler between clumps B and C ending short at az -55 pol 63 so a narrow V notch of forehead skin separates the tips)"),
    ("hair_coil_vol_06", [(-150, 14, -0.006), (-138, 18, 0.006), (-108, 15, 0.041), (-80, 16, 0.042), (-52, 22, 0.039), (-26, 32, 0.032), (-6, 43, 0.022)],
     0.038, 0.029, "clay_hair_black", "clay coil volume clump (layered crown top clump, asymmetric peak on the part side, start tucked low into the crown mass)"),
    ("hair_coil_vol_07", [(-174, 18, -0.012), (-146, 24, -0.004), (-108, 22, 0.018), (-72, 24, 0.034), (-36, 30, 0.032), (0, 38, 0.028), (38, 44, 0.020)],
     0.036, 0.027, "clay_hair_black", "clay coil volume clump (second crown top clump layered behind vol_06, start tucked low)"),
    ("hair_coil_vol_08", [(-140, 26, -0.004), (-114, 28, 0.012), (-82, 30, 0.034), (-50, 38, 0.034), (-22, 48, 0.030), (2, 58, 0.024)],
     0.034, 0.025, "clay_hair_black", "clay coil volume clump (lower front crown layer overlapping under vol_06, smoothed low start)"),
    ("hair_coil_vol_09", [(18, 34, 0.020), (44, 30, 0.030), (76, 32, 0.032), (108, 38, 0.028), (138, 42, 0.022), (160, 46, 0.016)],
     0.034, 0.025, "clay_hair_black", "clay coil volume clump (lower back-right crown layer overlapping vol_07)"),
    ("hair_coil_vol_10", [(-34, 42, 0.022), (-24, 52, 0.026), (-14, 62, 0.024), (-6, 70, 0.020), (-2, 77, 0.014), (4, 84, 0.010)],
     0.030, 0.022, "clay_hair_black", "clay coil volume clump (right side/back layered coil ending above the ear, right ear exposed)"),
    ("hair_coil_vol_11", [(84, 42, 0.020), (88, 58, 0.024), (90, 74, 0.022), (90, 90, 0.018), (90, 102, 0.010)],
     0.032, 0.024, "clay_hair_black", "clay coil volume clump (center back layered coil tapering to nape)"),
    ("hair_coil_vol_12", [(150, 42, 0.020), (166, 52, 0.024), (180, 64, 0.022), (190, 76, 0.016), (194, 82, 0.010)],
     0.032, 0.023, "clay_hair_black", "clay coil volume clump (left back/side layered coil ending above the ear, left ear exposed)"),
    ("hair_coil_vol_13", [(-104, 30, 0.004), (-106, 44, 0.024), (-112, 53, 0.030), (-118, 61, 0.030), (-122, 67, 0.028), (-124, 71, 0.024)],
     0.030, 0.021, "clay_hair_black", "clay coil volume clump (left short bang 1 from the part toward left temple, rounded tip az -124 pol 71, start tucked low)"),
    ("hair_coil_vol_14", [(-105, 38, 0.004), (-109, 49, 0.022), (-118, 56, 0.026), (-128, 62, 0.026), (-136, 67, 0.022), (-139, 69, 0.018)],
     0.028, 0.019, "clay_hair_black", "clay coil volume clump (left short bang 2 above left outer brow, rounded tip az -139 pol 69; V notch gap from bang 1, start tucked low)"),
    ("hair_coil_vol_15", [(-104, 30, 0.004), (-112, 48, 0.024), (-124, 57, 0.028), (-136, 64, 0.026), (-148, 70, 0.022), (-160, 75, 0.016), (-170, 80, 0.010)],
     0.030, 0.021, "clay_hair_black", "clay coil volume clump (left temple sweep from the part down to the left ear top, rounded tip)"),
]
BANG_TIP_PTS = []
BANG_VOL_NAMES = ("hair_coil_vol_00", "hair_coil_vol_01", "hair_coil_vol_02", "hair_coil_vol_03",
                  "hair_coil_vol_04", "hair_coil_vol_05", "hair_coil_vol_13", "hair_coil_vol_14",
                  "hair_coil_vol_15")
CROWN_TAPER_NAMES = ("hair_coil_vol_06", "hair_coil_vol_07", "hair_coil_vol_08", "hair_coil_vol_09", "hair_coil_vol_11")
for nm, coords, w, t, mat, desc in volume_coils:
    if nm in CROWN_TAPER_NAMES:
        hair_coil(nm, coords, w, t, mat, desc, radial=10, end_w=0.26, end_t=0.24, start_w=0.24, start_t=0.22)
    elif nm in BANG_VOL_NAMES:
        # P2 r1: bang locks narrower (x0.86), sharper taper (end 0.66/0.60 -> 0.46/0.42) so gaps open
        hair_coil(nm, coords, w * 0.86, t * 0.92, mat, desc, radial=10, end_w=0.46, end_t=0.42, start_w=0.36, start_t=0.30)
    else:
        hair_coil(nm, coords, w, t, mat, desc, radial=10, end_w=0.26, end_t=0.24)
    if nm in BANG_VOL_NAMES:
        BANG_TIP_PTS.append(hair_coil_dir(coords[-1][0], coords[-1][1], coords[-1][2]))

surface_coils = [
    ("hair_coil_strand_00", [(-94, 32, 0.028), (-90, 42, 0.030), (-81, 49, 0.030), (-70, 56, 0.028), (-60, 62, 0.024), (-53, 66, 0.020), (-49, 69, 0.018)], 0.017, 0.011, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (right clump B top sweep flow highlight, stops above the clump tip)"),
    ("hair_coil_strand_01", [(-93, 38, 0.027), (-85, 47, 0.028), (-73, 54, 0.026), (-58, 61, 0.026), (-44, 66, 0.022), (-36, 69, 0.018)], 0.016, 0.011, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (right clump C top sweep flow highlight, stops above the clump tip)"),
    ("hair_coil_strand_02", [(-92, 44, 0.026), (-87, 52, 0.026), (-82, 59, 0.024), (-77, 63, 0.020), (-73, 66, 0.018)], 0.015, 0.010, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (inner right clump A flow highlight, stops above the tip)"),
    ("hair_coil_strand_03", [(-105, 36, 0.014), (-107, 44, 0.020), (-113, 52, 0.022), (-119, 59, 0.022), (-123, 65, 0.022), (-125, 69, 0.020)], 0.021, 0.013, "clay_hair_black", "surface coil strand (left short bang sweep, stops above tip 1, tucked low start)"),
    ("hair_coil_strand_04", [(-104, 44, 0.014), (-107, 51, 0.020), (-113, 57, 0.022), (-120, 63, 0.020), (-128, 66, 0.018)], 0.015, 0.011, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (left short bang lower flow highlight, tucked low start)"),
    ("hair_coil_strand_05", [(-132, 22, 0.024), (-104, 20, 0.034), (-74, 22, 0.036), (-44, 30, 0.032), (-20, 40, 0.026), (0, 49, 0.020)], 0.016, 0.011, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (layered crown front flow highlight dispersed into a strand, not a plate)"),
    ("hair_coil_strand_06", [(-80, 20, 0.028), (-50, 24, 0.032), (-18, 32, 0.030), (10, 42, 0.026), (34, 52, 0.020)], 0.021, 0.013, "clay_hair_black", "surface coil strand (crown right flow)"),
    ("hair_coil_strand_07", [(-156, 26, -0.010), (-140, 26, 0.002), (-114, 22, 0.018), (-88, 20, 0.020)], 0.019, 0.012, "clay_hair_black", "surface coil strand (crown left flow, buried tucked start so no step on the left crown outline)"),
    ("hair_coil_strand_08", [(40, 22, 0.024), (72, 20, 0.028), (104, 24, 0.028), (134, 34, 0.024), (158, 42, 0.018)], 0.021, 0.013, "clay_hair_black", "surface coil strand (back crown flow)"),
    ("hair_coil_strand_09", [(-32, 44, 0.022), (-20, 54, 0.024), (-10, 64, 0.022), (-4, 72, 0.018), (-2, 78, 0.012)], 0.015, 0.011, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (right side tight flow above the ear)"),
    ("hair_coil_strand_10", [(24, 46, 0.022), (30, 58, 0.024), (34, 70, 0.020), (36, 82, 0.014)], 0.019, 0.012, "clay_hair_black", "surface coil strand (right back flow)"),
    ("hair_coil_strand_11", [(80, 42, 0.022), (86, 58, 0.024), (88, 72, 0.020), (88, 88, 0.014), (88, 99, 0.010)], 0.019, 0.012, "clay_hair_black", "surface coil strand (center back flow)"),
    ("hair_coil_strand_12", [(136, 42, 0.022), (146, 58, 0.024), (152, 72, 0.020), (154, 84, 0.014), (154, 92, 0.010)], 0.019, 0.012, "clay_hair_black", "surface coil strand (left back flow)"),
    ("hair_coil_strand_13", [(166, 44, 0.022), (176, 56, 0.022), (184, 68, 0.020), (192, 76, 0.016), (198, 82, 0.010)], 0.019, 0.012, "clay_hair_black", "surface coil strand (left side tight flow above the ear)"),
    ("hair_coil_strand_14", [(52, 44, 0.020), (58, 56, 0.022), (62, 68, 0.020), (62, 80, 0.012)], 0.018, 0.012, "clay_hair_black", "surface coil strand (right back upper)"),
    ("hair_coil_strand_15", [(112, 42, 0.020), (120, 54, 0.022), (128, 66, 0.020), (132, 78, 0.012)], 0.018, 0.012, "clay_hair_black", "surface coil strand (left back upper)"),
    ("hair_coil_strand_16", [(-58, 42, 0.024), (-48, 50, 0.026), (-39, 56, 0.024), (-31, 61, 0.020), (-26, 65, 0.016)], 0.015, 0.011, "clay_hair_highlight", "clay_hair_highlight narrow surface strand (right temple/top flow filler, stops above clump C tip)"),
    ("hair_coil_strand_17", [(-126, 44, 0.000), (-124, 50, 0.002), (-111, 54, 0.002), (-98, 57, 0.002)], 0.018, 0.012, "clay_hair_black", "surface coil strand (left bang top filler, low tucked/tapered so no stray knob, step or ledge on the left crown outline)"),
    ("hair_coil_strand_18", [(156, 44, 0.020), (168, 56, 0.020), (176, 68, 0.016), (180, 78, 0.010)], 0.018, 0.012, "clay_hair_black", "surface coil strand (left side back flow)"),
    ("hair_coil_strand_19", [(0, 44, 0.020), (8, 56, 0.022), (14, 68, 0.016), (16, 80, 0.010)], 0.018, 0.012, "clay_hair_black", "surface coil strand (right side back flow)"),
    # P2 r1: 8 additional fine strands (narrower, sharper ends) so thin hair lines mix with the clumps.
    ("hair_coil_strand_20", [(-93, 40, 0.030), (-86, 49, 0.031), (-75, 56, 0.029), (-63, 63, 0.025), (-53, 68, 0.021)], 0.0095, 0.0065, "clay_hair_highlight", "P2 fine surface strand (right bang flow)"),
    ("hair_coil_strand_21", [(-92, 46, 0.028), (-86, 54, 0.027), (-79, 60, 0.024), (-73, 65, 0.020)], 0.0088, 0.0062, "clay_hair_black", "P2 fine surface strand (inner right bang)"),
    ("hair_coil_strand_22", [(-104, 40, 0.016), (-106, 48, 0.022), (-112, 56, 0.024), (-120, 63, 0.022), (-127, 68, 0.019)], 0.0096, 0.0066, "clay_hair_highlight", "P2 fine surface strand (left bang flow)"),
    ("hair_coil_strand_23", [(-130, 24, 0.026), (-104, 22, 0.036), (-76, 24, 0.037), (-46, 32, 0.033), (-22, 42, 0.027)], 0.0094, 0.0064, "clay_hair_highlight", "P2 fine surface strand (crown front flow)"),
    ("hair_coil_strand_24", [(-88, 20, 0.030), (-60, 24, 0.034), (-30, 32, 0.031), (-2, 42, 0.026), (22, 52, 0.020)], 0.0098, 0.0068, "clay_hair_black", "P2 fine surface strand (crown right flow)"),
    ("hair_coil_strand_25", [(28, 44, 0.023), (34, 56, 0.024), (38, 68, 0.021), (40, 80, 0.015)], 0.0092, 0.0064, "clay_hair_highlight", "P2 fine surface strand (right back flow)"),
    ("hair_coil_strand_26", [(146, 44, 0.022), (156, 58, 0.023), (162, 72, 0.019), (164, 84, 0.013)], 0.0092, 0.0064, "clay_hair_black", "P2 fine surface strand (left back flow)"),
    ("hair_coil_strand_27", [(-22, 46, 0.022), (-12, 56, 0.024), (-4, 66, 0.021), (0, 76, 0.015)], 0.0090, 0.0062, "clay_hair_black", "P2 fine surface strand (right side flow)"),
]
BANG_STRAND_NAMES = ("hair_coil_strand_00", "hair_coil_strand_01", "hair_coil_strand_02", "hair_coil_strand_03",
                     "hair_coil_strand_04", "hair_coil_strand_16", "hair_coil_strand_17")
STRAND_TAPER_NAMES = ("hair_coil_strand_05", "hair_coil_strand_06", "hair_coil_strand_07", "hair_coil_strand_08",
                      "hair_coil_strand_17")
for nm, coords, w, t, mat, desc in surface_coils:
    lifted = [(az, pol, off + 0.012) for (az, pol, off) in coords]
    if nm in STRAND_TAPER_NAMES:
        hair_coil(nm, lifted, w * 0.90, (t + 0.002) * 0.90, mat, desc, radial=8, end_w=0.22, end_t=0.20, start_w=0.42, start_t=0.42)
    elif nm in BANG_STRAND_NAMES:
        hair_coil(nm, lifted, w * 0.90, (t + 0.002) * 0.90, mat, desc, radial=8, end_w=0.34, end_t=0.30, start_w=0.52, start_t=0.46)
    else:
        hair_coil(nm, lifted, w * 0.90, (t + 0.002) * 0.90, mat, desc, radial=8, end_w=0.22, end_t=0.20)
    if nm in BANG_STRAND_NAMES:
        BANG_TIP_PTS.append(hair_coil_dir(coords[-1][0], coords[-1][1], coords[-1][2] + 0.012))

fringe_coils = [
    ("hair_coil_fringe_00", [(-92, 36, 0.030), (-82, 44, 0.032), (-66, 52, 0.032), (-50, 59, 0.030), (-36, 66, 0.026), (-29, 70, 0.022), (-28, 72, 0.018)],
     0.032, 0.022, "clay_hair_black", "clay coil fringe clump (right bang clump C overlapping rounded downward lobe tip at az -28 pol 72, width 0.032 thick 0.022)"),
    ("hair_coil_fringe_01", [(-91, 42, 0.028), (-83, 48, 0.030), (-72, 55, 0.028), (-60, 62, 0.028), (-52, 68, 0.024), (-47, 73, 0.020)],
     0.032, 0.021, "clay_hair_black", "clay coil fringe clump (right bang clump B overlapping rounded downward lobe tip at az -47 pol 73, width 0.032 thick 0.021)"),
    ("hair_coil_fringe_02", [(-91, 46, 0.026), (-85, 53, 0.026), (-80, 58, 0.024), (-75, 63, 0.020), (-72, 66, 0.018)],
     0.022, 0.016, "clay_hair_highlight", "clay_hair_highlight clay coil fringe clump (narrow inner right bang highlight following the lip of clump A, stops above the tip)"),
    ("hair_coil_fringe_03", [(-94, 48, 0.024), (-89, 53, 0.024), (-84, 57, 0.022), (-79, 60, 0.020), (-75, 63, 0.018)],
     0.026, 0.018, "clay_hair_black", "clay coil fringe clump (center-right short rounded filler ending high at pol 63 leaving the part-side notch)"),
    ("hair_coil_fringe_04", [(-104, 46, 0.018), (-107, 53, 0.026), (-113, 60, 0.026), (-119, 66, 0.024), (-122, 71, 0.020)],
     0.030, 0.020, "clay_hair_black", "clay coil fringe clump (left short bang 1 rounded clump above left brow, tip az -122 pol 71, low tucked start)"),
    ("hair_coil_fringe_05", [(-105, 42, 0.018), (-110, 49, 0.026), (-119, 55, 0.028), (-128, 61, 0.026), (-135, 66, 0.022), (-139, 69, 0.018)],
     0.030, 0.020, "clay_hair_black", "clay coil fringe clump (left short bang 2 rounded clump sweeping out, tip az -139 pol 69, narrow V gap to bang 1, low tucked start)"),
    ("hair_coil_fringe_06", [(-106, 38, 0.016), (-114, 46, 0.024), (-128, 54, 0.026), (-142, 61, 0.024), (-155, 67, 0.020), (-164, 72, 0.016)],
     0.030, 0.020, "clay_hair_black", "clay coil fringe clump (left outer bang clump to left temple, rounded tip, low tucked start)"),
    ("hair_coil_fringe_07", [(-90, 42, 0.028), (-74, 48, 0.028), (-56, 55, 0.028), (-39, 62, 0.026), (-24, 68, 0.024), (-17, 71, 0.020), (-14, 73, 0.018)],
     0.030, 0.020, "clay_hair_black", "clay coil fringe clump (right outer bang layer following clump D and above the right temple, rounded tip az -14 pol 73, clear of rim)"),
    ("hair_coil_fringe_08", [(-90, 55, 0.024), (-85, 60, 0.024), (-80, 63, 0.022), (-75, 65, 0.018), (-72, 66, 0.016)],
     0.020, 0.015, "clay_hair_highlight", "clay_hair_highlight narrow clay coil fringe clump (short center-right flow highlight above clump A)"),
    ("hair_coil_temple_l", [(-105, 47, 0.022), (-112, 55, 0.024), (-124, 62, 0.022), (-138, 68, 0.020), (-152, 73, 0.016), (-164, 78, 0.010)],
     0.018, 0.013, "clay_hair_black", "clay coil left temple strand from part down to left ear top (tapered, no detached tip)"),
]
for nm, coords, w, t, mat, desc in fringe_coils:
    is_temple = (nm == "hair_coil_temple_l")
    if is_temple:
        hair_coil(nm, coords, w, t, mat, desc, radial=8, end_w=0.18, end_t=0.16)
    elif mat == "clay_hair_highlight":
        hair_coil(nm, coords, w * 0.88, t * 0.94, mat, desc, radial=8, end_w=0.40, end_t=0.36)
    else:
        hair_coil(nm, coords, w * 0.88, t * 0.94, mat, desc, radial=8, end_w=0.44, end_t=0.38)
    BANG_TIP_PTS.append(hair_coil_dir(coords[-1][0], coords[-1][1], coords[-1][2]))

# ---- Deterministic manual merge (P2: one material slot per part-group x base material) --------
mats = [SLOT_MATS[nm] for nm in PRIM_ORDER]
prim_index = {nm: i for i, nm in enumerate(PRIM_ORDER)}
all_verts = []
all_faces = []
all_mat_ids = []
meta_parts = []
prim_part_tris = [0] * len(PRIM_ORDER)
for part in parts:
    obj = part["obj"]
    mesh = obj.data
    prim_name = prim_of_part(part["name"], part["material"])
    pi = prim_index[prim_name]
    part_tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    prim_part_tris[pi] += part_tris
    meta_parts.append({
        "name": part["name"],
        "material": part["material"],
        "prim": prim_name,
        "slot": PRIM_SLOT[prim_name],
        "shape": part["shape"],
        "source_vertices": len(mesh.vertices),
        "source_triangles": part_tris,
    })
    base_i = len(all_verts)
    for v in mesh.vertices:
        p = obj.matrix_world @ v.co
        all_verts.append((p.x, p.y, p.z))
    for poly in mesh.polygons:
        all_faces.append(tuple(base_i + vi for vi in poly.vertices))
        all_mat_ids.append(pi)

merged_mesh = bpy.data.meshes.new(MESH_NAME)
merged_mesh.from_pydata(all_verts, [], all_faces)
merged_mesh.update()
for m in mats:
    merged_mesh.materials.append(m)
for poly, mi in zip(merged_mesh.polygons, all_mat_ids):
    poly.material_index = mi
prop = bpy.data.objects.new(MESH_NAME, merged_mesh)
bpy.context.collection.objects.link(prop)
for part in parts:
    bpy.data.objects.remove(part["obj"], do_unlink=True)
for mesh in list(bpy.data.meshes):
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
prop.name = MESH_NAME
prop.data.name = MESH_NAME
prop.location = (0.0, 0.0, 0.0)
prop.rotation_euler = (0.0, 0.0, 0.0)
prop.scale = (1.0, 1.0, 1.0)

# Smooth shading for every face.
for poly in merged_mesh.polygons:
    poly.use_smooth = True

# Blender Z-up bbox of the merged mesh.
bmin = [min(v[i] for v in all_verts) for i in range(3)]
bmax = [max(v[i] for v in all_verts) for i in range(3)]

# Deterministic analytic UV projection: dominant face-normal axis planar projection into [0.02, 0.98].
uv_layer = merged_mesh.uv_layers.new(name="UVMap")
for poly in merged_mesh.polygons:
    n = poly.normal
    ax = max(abs(n.x), abs(n.y), abs(n.z))
    if abs(n.x) == ax:
        amin, amax, bmin2, bmax2 = bmin[1], bmax[1], bmin[2], bmax[2]
        ia, ib = 1, 2
    elif abs(n.y) == ax:
        amin, amax, bmin2, bmax2 = bmin[0], bmax[0], bmin[2], bmax[2]
        ia, ib = 0, 2
    else:
        amin, amax, bmin2, bmax2 = bmin[0], bmax[0], bmin[1], bmax[1]
        ia, ib = 0, 1
    sa = max(amax - amin, 1e-9)
    sb = max(bmax2 - bmin2, 1e-9)
    for li in poly.loop_indices:
        co = merged_mesh.vertices[merged_mesh.loops[li].vertex_index].co
        u = 0.02 + 0.96 * ((co[ia] - amin) / sa)
        v = 0.02 + 0.96 * ((co[ib] - bmin2) / sb)
        uv_layer.data[li].uv = (min(0.98, max(0.02, u)), min(0.98, max(0.02, v)))

bpy.ops.object.select_all(action="DESELECT")
prop.select_set(True)
bpy.context.view_layer.objects.active = prop

# ---- Export GLB ----------------------------------------------------------------------------
bpy.ops.export_scene.gltf(
    filepath=glb_path,
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_yup=True,
    export_texcoords=True,
    export_normals=True,
    export_tangents=False,
    export_materials="EXPORT",
    export_extras=False,
    export_cameras=False,
    export_lights=False,
    export_animations=False,
    export_skins=False,
    export_morph=False,
    export_vertex_color="NONE",
    export_draco_mesh_compression_enable=False,
    export_meshopt_compression_enable=False,
    export_use_gltfpack=False,
)
# Temp PNG files are no longer needed after the exporter embeds them.
shutil.rmtree(tmpdir, ignore_errors=True)

# Blender's glTF exporter creates one texture entry per material even when the image datablock is
# shared; deduplicate texture entries by (source, sampler) and remap normalTexture.index so the
# GLB carries exactly 2 textures (one per embedded normal-map image).
_raw_export = open(glb_path, "rb").read()
_magic, _ver, _tlen = struct.unpack_from("<4sII", _raw_export, 0)
_jlen, _jtype = struct.unpack_from("<II", _raw_export, 12)
if _magic != b"glTF" or _ver != 2 or _jtype != 0x4E4F534A or _tlen != len(_raw_export):
    raise RuntimeError("bad exported GLB header")
_doc = json.loads(_raw_export[20:20 + _jlen].decode("utf-8"))
_texs = _doc.get("textures", [])
_uniq = []
_key_to_idx = {}
_remap = []
for _t in _texs:
    _key = (_t.get("source"), _t.get("sampler"))
    if _key not in _key_to_idx:
        _key_to_idx[_key] = len(_uniq)
        _uniq.append(_t)
    _remap.append(_key_to_idx[_key])
if len(_uniq) != len(_texs):
    for _m in _doc.get("materials", []):
        _nt = _m.get("normalTexture")
        if isinstance(_nt, dict) and "index" in _nt:
            _nt["index"] = _remap[int(_nt["index"])]
        _bt = _m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if isinstance(_bt, dict) and "index" in _bt:
            _bt["index"] = _remap[int(_bt["index"])]
    _doc["textures"] = _uniq
    _jbytes = json.dumps(_doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    _pad = (4 - (len(_jbytes) % 4)) % 4
    _jbytes += b" " * _pad
    _bin_tail = _raw_export[20 + _jlen:]
    _new_total = 12 + 8 + len(_jbytes) + len(_bin_tail)
    _out = struct.pack("<4sII", b"glTF", 2, _new_total) + struct.pack("<II", len(_jbytes), 0x4E4F534A) \
        + _jbytes + _bin_tail
    with open(glb_path, "wb") as _f:
        _f.write(_out)

# ---- Inspect GLB and enforce contracts (fail loudly on any violation) ----------------------
problems = []
checks = {}
raw = open(glb_path, "rb").read()
if len(raw) < 20:
    raise RuntimeError("GLB too small")
magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
if magic != b"glTF" or version != 2 or total_len != len(raw):
    raise RuntimeError("bad GLB header")
jlen, jtype = struct.unpack_from("<II", raw, 12)
if jtype != 0x4E4F534A:
    raise RuntimeError("first chunk is not JSON")
doc = json.loads(raw[20:20 + jlen].decode("utf-8"))
bin_chunk_len = len(raw) - 20 - jlen - 8 if len(raw) >= 20 + jlen + 8 else -1
bin_start = 20 + jlen + 8
bin_data = raw[bin_start:bin_start + max(bin_chunk_len, 0)]

ext_used = doc.get("extensionsUsed") or []
ext_req = doc.get("extensionsRequired") or []
checks["extensions_zero"] = len(ext_used) == 0 and len(ext_req) == 0
if not checks["extensions_zero"]:
    problems.append("extensionsUsed/Required present: %s / %s" % (ext_used, ext_req))
checks["no_root_extensions"] = "extensions" not in doc
if not checks["no_root_extensions"]:
    problems.append("root extensions present")

section_ext = []
for section in ("scene", "scenes", "nodes", "meshes", "materials", "accessors", "bufferViews",
                "buffers", "images", "textures", "samplers", "skins", "animations", "cameras"):
    sec = doc.get(section)
    items = sec if isinstance(sec, list) else ([sec] if isinstance(sec, dict) else [])
    for i, item in enumerate(items):
        if isinstance(item, dict) and item.get("extensions"):
            section_ext.append("%s[%d]" % (section, i))
checks["no_section_extensions"] = len(section_ext) == 0
if section_ext:
    problems.append("section extensions present: " + ", ".join(section_ext))

buffers = doc.get("buffers", [])
buffer_ok = (
    len(buffers) == 1 and isinstance(buffers[0], dict)
    and "uri" not in buffers[0]
    and buffers[0].get("byteLength") == bin_chunk_len
)
checks["single_buffer_embedded"] = buffer_ok
if not buffer_ok:
    problems.append("buffer contract failed: count=%d byteLength=%s expected=%s" % (
        len(buffers), buffers[0].get("byteLength") if buffers else None, bin_chunk_len))

# Embedded normal-map PNGs: 2 images, 1024x1024, RGBA decode 4 MiB each / 8 MiB total.
images = doc.get("images", [])
buffer_views = doc.get("bufferViews", [])
img_names = []
img_decoded = []
imgs_ok = len(images) == 2
for i, im in enumerate(images):
    if not isinstance(im, dict) or "uri" in im or im.get("mimeType") != "image/png" or "bufferView" not in im:
        imgs_ok = False
        problems.append("image %d must be an embedded image/png bufferView without uri" % i)
        img_names.append("")
        img_decoded.append(0)
        continue
    bv = buffer_views[im["bufferView"]]
    off = bv.get("byteOffset", 0)
    ln = bv.get("byteLength", 0)
    data = bin_data[off:off + ln]
    nm = str(im.get("name", "")).replace(".png", "").split("/")[-1].lower()
    img_names.append(nm)
    try:
        w, h, ct, ch = png_info(data)
        if w != NORMAL_MAP_SIZE or h != NORMAL_MAP_SIZE:
            imgs_ok = False
            problems.append("image %d is %dx%d, expected %dx%d" % (i, w, h, NORMAL_MAP_SIZE, NORMAL_MAP_SIZE))
        img_decoded.append(w * h * 4)
    except Exception as exc:
        imgs_ok = False
        problems.append("image %d PNG decode failed: %s" % (i, exc))
        img_decoded.append(0)
if set(img_names) != {"clay_normal", "fiber_normal"}:
    imgs_ok = False
    problems.append("embedded image names %s != clay_normal/fiber_normal" % img_names)
if any(d != 4 * 1024 * 1024 for d in img_decoded) or sum(img_decoded) != 8 * 1024 * 1024:
    imgs_ok = False
    problems.append("decoded RGBA image bytes %s (expected 4 MiB each, 8 MiB total)" % img_decoded)
checks["images_two_embedded_png_1024"] = imgs_ok

textures = doc.get("textures", [])
texs_ok = len(textures) == 2
for t in textures:
    if not isinstance(t, dict) or not (0 <= int(t.get("source", -1)) < len(images)):
        texs_ok = False
samplers = doc.get("samplers", [])
if len(samplers) > 2:
    texs_ok = False
for t in textures:
    if isinstance(t, dict) and "sampler" in t and not (0 <= int(t.get("sampler")) < len(samplers)):
        texs_ok = False
if not texs_ok:
    problems.append("textures contract failed: textures=%d samplers=%d" % (len(textures), len(samplers)))
checks["textures_two"] = texs_ok

checks["no_skins_anims"] = len(doc.get("skins", [])) == 0 and len(doc.get("animations", [])) == 0
if not checks["no_skins_anims"]:
    problems.append("skins/animations present")
checks["no_cameras"] = len(doc.get("cameras", [])) == 0
if not checks["no_cameras"]:
    problems.append("cameras present")


def find_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(find_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(find_key(v, key) for v in obj)
    return False


checks["no_external_uris"] = not find_key(doc, "uri")
if not checks["no_external_uris"]:
    problems.append("external uri present in GLB JSON")

meshes = doc.get("meshes", [])
nodes = doc.get("nodes", [])
prims = [p for m in meshes for p in m.get("primitives", [])]
triangles = 0
attr_ok = True
mode_ok = True
index_ok = True
for i, p in enumerate(prims):
    if p.get("mode", 4) != 4:
        mode_ok = False
    attrs = p.get("attributes", {})
    for need in ("POSITION", "NORMAL", "TEXCOORD_0"):
        if need not in attrs:
            attr_ok = False
    if "indices" not in p:
        index_ok = False
    else:
        acc = doc["accessors"][p["indices"]]
        if acc.get("count", 0) % 3 != 0:
            index_ok = False
        triangles += acc.get("count", 0) // 3
checks["triangles_mode"] = mode_ok and len(prims) > 0
checks["attributes_complete"] = attr_ok
checks["indices_present"] = index_ok
if not checks["triangles_mode"]:
    problems.append("primitives missing or non-TRIANGLES mode")
if not checks["attributes_complete"]:
    problems.append("primitive missing POSITION/NORMAL/TEXCOORD_0")
if not checks["indices_present"]:
    problems.append("primitive missing indices or index count not multiple of 3")

checks["single_mesh_named_clay_jeongho"] = (
    len(meshes) == 1 and meshes[0].get("name") == MESH_NAME and len(nodes) == 1 and nodes[0].get("name") == MESH_NAME
)
if not checks["single_mesh_named_clay_jeongho"]:
    problems.append("expected single node/mesh %s, got meshes=%s nodes=%s" % (
        MESH_NAME, [m.get("name") for m in meshes], [n.get("name") for n in nodes]))

verts = sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims) if attr_ok else 0
mat_docs = doc.get("materials", [])
checks["material_slots_expected"] = len(mat_docs) == EXPECTED_PRIMS
if not checks["material_slots_expected"]:
    problems.append("material count %d != expected %d P2 prim slots" % (len(mat_docs), EXPECTED_PRIMS))

# P2 prim table + triangles from GLB primitives (glTF primitive index order).
slot_to_prim = {PRIM_SLOT[nm]: nm for nm in PRIM_ORDER}
prim_meta = []
prim_ok = len(prims) == EXPECTED_PRIMS
for _gi, _p in enumerate(prims):
    _mname = mat_docs[_p.get("material", -1)].get("name") if 0 <= _p.get("material", -1) < len(mat_docs) else None
    _tc = doc["accessors"][_p["indices"]].get("count", 0) // 3 if "indices" in _p else 0
    _pname = slot_to_prim.get(_mname, "?")
    prim_meta.append({"name": _pname, "index": _gi, "material": _mname, "triangles": _tc})
    if _gi >= len(PRIM_ORDER) or _pname != PRIM_ORDER[_gi] or _mname != PRIM_SLOT.get(_pname) \
            or _tc != prim_part_tris[_gi]:
        prim_ok = False
        problems.append("prim slot mismatch at glTF prim %d: name=%s material=%s tris=%d expected %s/%s/%d" % (
            _gi, _pname, _mname, _tc,
            PRIM_ORDER[_gi] if _gi < len(PRIM_ORDER) else "?",
            PRIM_SLOT.get(PRIM_ORDER[_gi]) if _gi < len(PRIM_ORDER) else "?",
            prim_part_tris[_gi] if _gi < len(PRIM_ORDER) else -1))
if sum(pr["triangles"] for pr in prim_meta) != triangles:
    prim_ok = False
    problems.append("prim triangle sum != total triangles")
checks["prims_contract_ok"] = prim_ok

# Palette / PBR checks: names (slot table), linear baseColorFactor, roughness 0.84..0.94, metallic 0.
palette_ok = True
mat_names_out = [m.get("name") for m in mat_docs]
if set(mat_names_out) != set(SLOT_BASE.keys()) or len(mat_names_out) != len(SLOT_BASE):
    palette_ok = False
    problems.append("material names mismatch: %s" % mat_names_out)
used_mat_ids = set(p.get("material", -1) for p in prims)
if used_mat_ids != set(range(len(mat_docs))):
    palette_ok = False
    problems.append("some material slots unused: %s" % sorted(used_mat_ids))
for m in mat_docs:
    name = m.get("name")
    if name not in SLOT_BASE:
        continue
    base_name = SLOT_BASE[name]
    pbr = m.get("pbrMetallicRoughness", {})
    exp = hex_to_linear_rgba(PALETTE_HEX[base_name])[:3]
    got = pbr.get("baseColorFactor", [1, 1, 1, 1])[:3]
    if any(abs(got[i] - exp[i]) > 0.002 for i in range(3)):
        palette_ok = False
        problems.append("baseColorFactor mismatch for %s: %s != %s" % (name, got, exp))
    rough = pbr.get("roughnessFactor", 1.0)
    if not (0.84 - 1e-4 <= rough <= 0.94 + 1e-4) or abs(rough - PALETTE_ROUGHNESS[base_name]) > 1e-4:
        palette_ok = False
        problems.append("roughness mismatch for %s: %s (base %s)" % (name, rough, PALETTE_ROUGHNESS[base_name]))
    if abs(pbr.get("metallicFactor", 1.0)) > 1e-6:
        palette_ok = False
        problems.append("metallicFactor non-zero for %s" % name)
    if "baseColorTexture" in pbr or "metallicRoughnessTexture" in pbr \
            or "occlusionTexture" in m or "emissiveTexture" in m:
        palette_ok = False
        problems.append("material %s has a non-normal texture slot" % name)
checks["palette_pbr_ok"] = palette_ok

# Normal-map slot mapping: only normalTexture, expected image per material, no other texture slots.
normal_ok = len(textures) == 2
used_tex = set()
pbr_prims = 0
for p in prims:
    mi = p.get("material", -1)
    if 0 <= mi < len(mat_docs):
        m = mat_docs[mi]
        if isinstance(m.get("normalTexture"), dict):
            pbr_prims += 1
for m in mat_docs:
    name = m.get("name")
    expected = MATERIAL_NORMAL.get(SLOT_BASE.get(name))
    pbr = m.get("pbrMetallicRoughness", {})
    if "baseColorTexture" in pbr or "metallicRoughnessTexture" in pbr \
            or "occlusionTexture" in m or "emissiveTexture" in m:
        normal_ok = False
    nt = m.get("normalTexture")
    if expected is None:
        if nt is not None:
            normal_ok = False
            problems.append("material %s must have no normalTexture" % name)
    else:
        if not isinstance(nt, dict):
            normal_ok = False
            problems.append("material %s missing normalTexture (%s)" % (name, expected))
            continue
        ti = int(nt.get("index", -1))
        if not (0 <= ti < len(textures)):
            normal_ok = False
            problems.append("material %s normalTexture index out of range" % name)
            continue
        used_tex.add(ti)
        src = int(textures[ti].get("source", -1))
        got_name = img_names[src] if 0 <= src < len(img_names) else ""
        if got_name != expected:
            normal_ok = False
            problems.append("material %s normal map %s != %s" % (name, got_name, expected))
        if abs(float(nt.get("scale", 1.0)) - 1.0) > 1e-6:
            normal_ok = False
            problems.append("material %s normalTexture.scale != 1" % name)
if len(used_tex) != 2:
    normal_ok = False
    problems.append("expected both textures referenced by normalTexture, used=%s" % sorted(used_tex))
if pbr_prims != EXPECTED_PBR_PRIMS:
    normal_ok = False
    problems.append("expected pbr_prims=%d, got %d" % (EXPECTED_PBR_PRIMS, pbr_prims))
checks["normal_texture_mapping_ok"] = normal_ok

# Normal map statistics guide (clay: mean B 245..253, max tilt 19..24 deg; fiber: 235..248, 32..38).
clay_st = tex_stats["clay_normal"]
fiber_st = tex_stats["fiber_normal"]
stats_ok = (
    245.0 <= clay_st["mean_b"] <= 253.0 and 19.0 <= clay_st["max_tilt_deg"] <= 24.25
    and 235.0 <= fiber_st["mean_b"] <= 248.0 and 32.0 <= fiber_st["max_tilt_deg"] <= 38.25
)
checks["normal_map_stats_guide"] = stats_ok
if not stats_ok:
    problems.append("normal map stats out of guide: clay=%s fiber=%s" % (clay_st, fiber_st))

# Geometry bbox from GLB POSITION accessors (glTF Y-up), and compare with Blender mesh bbox.
gmin = [1e9, 1e9, 1e9]
gmax = [-1e9, -1e9, -1e9]
bbox_ok = True
for p in prims:
    acc = doc["accessors"][p["attributes"]["POSITION"]]
    mn, mx = acc.get("min"), acc.get("max")
    if mn is None or mx is None:
        bbox_ok = False
        continue
    for i in range(3):
        gmin[i] = min(gmin[i], mn[i])
        gmax[i] = max(gmax[i], mx[i])
height = gmax[1] - gmin[1] if bbox_ok else (bmax[2] - bmin[2])
checks["scalar_triangles"] = len(prims) > 0 and all("targets" not in p for p in prims)
checks["triangle_budget_90k"] = 0 < triangles <= TRIANGLE_BUDGET
if not checks["triangle_budget_90k"]:
    problems.append("triangle count %d outside budget 1..%d" % (triangles, TRIANGLE_BUDGET))
checks["height_1_10_1_36"] = HEIGHT_RANGE[0] <= height <= HEIGHT_RANGE[1]
if not checks["height_1_10_1_36"]:
    problems.append("bust height %.4f outside %.2f..%.2f" % (height, HEIGHT_RANGE[0], HEIGHT_RANGE[1]))

# Expected Blender->glTF (Y-up) bbox: (x, z, -y).
exp_min = [bmin[0], bmin[2], -bmax[1]]
exp_max = [bmax[0], bmax[2], -bmin[1]]
if bbox_ok:
    for i in range(3):
        if abs(gmin[i] - exp_min[i]) > 1e-3 or abs(gmax[i] - exp_max[i]) > 1e-3:
            bbox_ok = False
            problems.append("glTF bbox mismatch axis %d: got %s..%s expected %s..%s" % (
                i, gmin[i], gmax[i], exp_min[i], exp_max[i]))
checks["bbox_matches_mesh"] = bbox_ok

# Required part coverage (Jeongho v5a bust composition).
part_names = set(p["name"] for p in meta_parts)
required_part_groups = {
    "head": ["head"],
    "eyes": ["sclera_r", "sclera_l", "iris_rim_r", "iris_rim_l", "iris_r", "iris_l",
             "pupil_r", "pupil_l", "eye_hi_r", "eye_hi_l", "upper_lid_r", "upper_lid_l",
             "lower_lid_r", "lower_lid_l", "upper_lash_r", "upper_lash_l"],
    "brows": ["brow_r", "brow_l"],
    "lips": ["lip_upper", "lip_lower", "mouth_line"],
    "ears_anatomy": ["ear_base_r", "ear_base_l", "ear_helix_r", "ear_helix_l",
                     "ear_antihelix_r", "ear_antihelix_l", "ear_crus_r", "ear_crus_l",
                     "ear_concha_r", "ear_concha_l", "ear_tragus_r", "ear_tragus_l",
                     "ear_lobe_r", "ear_lobe_l"],
    "hair_scalp_base": ["hair_scalp"],
    "hair_coil_volume": ["hair_coil_vol_%02d" % i for i in range(16)],
    "hair_coil_surface": ["hair_coil_strand_%02d" % i for i in range(20)],
    "hair_fringe_temple": ["hair_coil_fringe_%02d" % i for i in range(9)] + ["hair_coil_temple_l"],
    "hair_highlight": ["hair_coil_strand_00", "hair_coil_strand_01", "hair_coil_strand_02",
                       "hair_coil_strand_04", "hair_coil_strand_05", "hair_coil_strand_09",
                       "hair_coil_strand_16", "hair_coil_fringe_02", "hair_coil_fringe_08"],
    "neck": ["neck"],
    "turtleneck": ["knit_inner_roll", "knit_outer_roll"],
    "scarf_navy": ["scarf_loop_upper", "scarf_loop_lower", "scarf_tail"] + ["scarf_fringe_%d" % i for i in range(4)],
    "shear_collar": ["shear_collar_band", "shear_lapel_r", "shear_lapel_l",
                     "fur_shoulder_r", "fur_shoulder_l"] + ["fur_tuft_%02d" % i for i in range(48)],
    "parka_olive": ["parka_body", "parka_arm_r", "parka_arm_l", "placket",
                    "button_top", "button_mid", "button_low", "zipper_pull"],
    "glasses_wire": ["glasses_rim_r", "glasses_rim_l", "glasses_bridge", "glasses_temple_r",
                     "glasses_temple_l", "glasses_hinge_r", "glasses_hinge_l"],
}
missing_groups = []
for g, names in required_part_groups.items():
    if not all(nm in part_names for nm in names):
        missing_groups.append(g)
# Coil/tuft count ranges (v5c): volume 14..16 (16), surface 18..24 (20), fringe 7..10 (9, rounded-tip bang clumps),
# collar tufts 42..50 (48).
coil_counts_ok = (
    14 <= len([nm for nm in part_names if nm.startswith("hair_coil_vol_")]) <= 16
    and 24 <= len([nm for nm in part_names if nm.startswith("hair_coil_strand_")]) <= 34
    and 7 <= len([nm for nm in part_names if nm.startswith("hair_coil_fringe_")]) <= 10
    and 42 <= len([nm for nm in part_names if nm.startswith("fur_tuft_")]) <= 50
)
# Head part must carry the integrated nose sculpt description and be the only head/facial skin mass.
head_desc_ok = any(p["name"] == "head" and "integrated nose sculpt" in p["shape"] for p in meta_parts)
checks["composition_parts_present"] = len(missing_groups) == 0 and coil_counts_ok and head_desc_ok
if missing_groups:
    problems.append("missing composition part groups: %s" % missing_groups)
if not coil_counts_ok:
    problems.append("v5c coil/tuft counts out of design range")
if not head_desc_ok:
    problems.append("head part missing integrated nose sculpt description")

# v5 absences: no cheek blush patches, nose-tip blush, separate nose/nose_bridge/nose_wing parts,
# no old torus fur collar / big puffs / old hair cap/ridge structures, no headband/earrings/pearl;
# glasses/spectacles are now allowed and their round-wire construction is enforced below.
forbidden_tokens = ("headband", "earring", "pearl", "hair_tip",
                    "nose", "blush_", "fur_puff", "fur_collar_band", "hair_cap",
                    "hair_fringe", "hair_sweep", "hair_part_", "hair_strand_", "pantecho")
part_mat = {p["name"]: p["material"] for p in meta_parts}
bad_parts = [nm for nm in part_names if any(tok in nm.lower() for tok in forbidden_tokens)]
bad_fur_torus = [p["name"] for p in meta_parts if p["material"] == "clay_fur_brown" and "torus" in p["shape"].lower()]
blush_parts = sorted(p["name"] for p in meta_parts if p["material"] == "clay_blush")
blush_only_concha = blush_parts == ["ear_concha_l", "ear_concha_r"]
# Verify the nose is real sculpted head geometry (integrated protrusion beyond the base ellipsoid surface).
_nh = head_h(NOSE_Z)
_base_front_y = HEAD_C.y - math.sqrt(max(1.0 - _nh * _nh, 1e-6)) * HEAD_RY * head_depth(_nh)
_nose_protrusion = _base_front_y - head_surface_point(0.0, NOSE_Z).y
nose_sculpt_ok = 0.020 <= _nose_protrusion <= 0.045
# v5f thin wire glasses (v5d geometry kept): both rims + raised arched bridge + 2 temples + 2 small hinges present, existing dark
# material only, round outer diameter 0.130..0.142, rim major 0.0645..0.0670 (0.0655), rim tube 0.0030..0.0034,
# bridge and temple wire 0.0028..0.0032, centres +/-0.101..0.102 with z = EYE_Z+0.006..0.008 (0.008), rim plane
# 0.012..0.020 in front of the face surface, bridge arch centre z = EYE_Z+0.018..0.026, brows clear behind the rim
# tube, bangs above rim top, temples clear of the head surface and ear (no penetration).
_glasses_names = ("glasses_rim_r", "glasses_rim_l", "glasses_bridge", "glasses_temple_r", "glasses_temple_l",
                  "glasses_hinge_r", "glasses_hinge_l")
_glasses_mats = ("clay_pupil", "clay_brow_mouth")
_glasses_present = all(nm in part_names for nm in _glasses_names)
_glasses_mat_ok = all(part_mat.get(nm) in _glasses_mats for nm in _glasses_names)
_rim_outer_d = 2.0 * (GLASSES_RIM_MAJOR + GLASSES_RIM_MINOR)
_bridge_centre_z = GLASSES_Z + BRIDGE_ARCH_Z
_glasses_dims_ok = (
    0.130 <= _rim_outer_d <= 0.142 and 0.0030 <= GLASSES_RIM_MINOR <= 0.0034
    and 0.0645 <= GLASSES_RIM_MAJOR <= 0.0670
    and 0.0028 <= GLASSES_BRIDGE_MINOR <= 0.0032 and 0.0028 <= GLASSES_TEMPLE_MINOR <= 0.0032
    and abs(GLASSES_RIM_X - 0.086) <= 1e-9 and abs(GLASSES_RIM_X - EYE_X) <= 1e-9 and 0.006 <= (GLASSES_Z - EYE_Z) <= 0.009
    and 0.012 <= (head_surface_y(GLASSES_RIM_X, GLASSES_Z) - GLASSES_Y) <= 0.020
    and 0.018 <= (_bridge_centre_z - EYE_Z) <= 0.026
)
_temple_ok = sum(1 for nm in part_names if nm.startswith("glasses_temple_")) == 2
_rim_ok = all("torus" in p["shape"].lower() for p in meta_parts if p["name"].startswith("glasses_rim_"))


def _head_signed_clearance(px, py, pz):
    # Inverse of head_map_dir for the upper face/side (temple points, h > 0: no chin/nose offset there):
    # normalized radius excess scaled by the local horizontal head radius (metres outside the skin).
    hh = head_h(pz)
    for _ in range(4):
        if pz >= HEAD_C.z:
            hh = (pz - HEAD_C.z) / (HEAD_RZ * (1.0 - 0.055 * sstep(0.35, 1.0, hh)))
        else:
            hh = (pz - HEAD_C.z) / (HEAD_RZ * HEAD_RZ_BOT)
    hh = max(-0.999, min(0.999, hh))
    taper = head_taper(hh)
    ax = HEAD_RX * taper
    ay = HEAD_RY * head_depth(hh)
    norm = math.sqrt((px / ax) ** 2 + ((py - HEAD_C.y) / ay) ** 2 + hh * hh)
    return (norm - 1.0) * min(ax, ay)


_head_temple_clear = min(_head_signed_clearance(*tp) for tp in TEMPLE_CENTER_PTS)
_ear_temple_clear = min(math.sqrt((tp[0] - ev[0]) ** 2 + (tp[1] - ev[1]) ** 2 + (tp[2] - ev[2]) ** 2)
                        for tp in TEMPLE_CENTER_PTS for ev in EAR_CHECK_VERTS)
_temple_clear_ok = (_head_temple_clear >= GLASSES_TEMPLE_MINOR + 0.0010
                    and _ear_temple_clear >= GLASSES_TEMPLE_MINOR + 0.0025)
_brow_clear = min(math.sqrt((bx - rx) ** 2 + (by - ry) ** 2 + (bz - rz) ** 2)
                  for (bx, by, bz) in BROW_CENTER_PTS for (rx, ry, rz) in RIM_RING_PTS)
_brow_clear_ok = _brow_clear >= BROW_RADIUS + GLASSES_RIM_MINOR + 0.0005
_rim_top_outer = GLASSES_Z + GLASSES_RIM_MAJOR + GLASSES_RIM_MINOR
_bang_clear = min([_rz for (_bx, _by, _rz) in BANG_TIP_PTS
                   if abs(abs(_bx) - GLASSES_RIM_X) <= GLASSES_RIM_MAJOR * 0.75] or [_rim_top_outer + 1.0])
_bang_clear_ok = _bang_clear >= _rim_top_outer + 0.004
_glasses_wire_ok = (_glasses_present and _glasses_mat_ok and _glasses_dims_ok and _temple_ok
                    and _rim_ok and _brow_clear_ok and _bang_clear_ok and _temple_clear_ok)
checks["v5_absences_glasses_nose_sculpt_ok"] = (
    len(bad_parts) == 0 and len(bad_fur_torus) == 0 and blush_only_concha and nose_sculpt_ok and _glasses_wire_ok
)
if bad_parts:
    problems.append("forbidden absent parts present: %s" % bad_parts)
if bad_fur_torus:
    problems.append("torus fur collar parts still present: %s" % bad_fur_torus)
if not blush_only_concha:
    problems.append("clay_blush must be limited to subtle ear concha recesses, got %s" % blush_parts)
if not nose_sculpt_ok:
    problems.append("integrated nose sculpt protrusion %.4f outside 0.028..0.045" % _nose_protrusion)
if not _glasses_wire_ok:
    problems.append("v5f glasses wire check failed (present=%s mat=%s dims=%s temples=%s rim=%s brow_clear=%.4f bang_z=%.4f rim_top=%.4f head_temple_clear=%.4f ear_temple_clear=%.4f)" % (
        _glasses_present, _glasses_mat_ok, _glasses_dims_ok, _temple_ok, _rim_ok, _brow_clear, _bang_clear, _rim_top_outer, _head_temple_clear, _ear_temple_clear))

part_mat = {p["name"]: p["material"] for p in meta_parts}
eye_expected = (
    ("sclera_", "clay_sclera"), ("iris_rim_", "clay_pupil"), ("iris_", "clay_iris_brown"),
    ("pupil_", "clay_pupil"), ("eye_hi_", "clay_sclera"), ("lower_lid_", "clay_skin"),
)
eye_ok = True
for prefix, mat_name in eye_expected:
    for suffix in ("r", "l"):
        if part_mat.get(prefix + suffix) != mat_name:
            eye_ok = False
strand_like = [p for p in meta_parts if p["name"].startswith("hair_coil_strand_")
               or p["name"].startswith("hair_coil_fringe_") or p["name"] == "hair_coil_temple_l"]
hl_count = sum(1 for p in strand_like if p["material"] == "clay_hair_highlight")
hl_frac = hl_count / float(max(len(strand_like), 1))
highlight_frac_ok = 0.25 <= hl_frac <= 0.40
concha_skin_ok = all(part_mat.get("ear_concha_" + s) == "clay_blush" for s in ("r", "l"))
checks["eye_layer_materials_ok"] = eye_ok and highlight_frac_ok and concha_skin_ok
if not eye_ok:
    problems.append("eye layer part/material mapping mismatch")
if not highlight_frac_ok:
    problems.append("hair highlight strand fraction %.3f outside 0.25..0.40" % hl_frac)
if not concha_skin_ok:
    problems.append("ear concha material mismatch")

# External dependency count: all data embedded, no external URIs.
checks["external_file_dependencies_zero"] = (
    checks["no_external_uris"] and checks["images_two_embedded_png_1024"]
    and checks["textures_two"] and checks["single_buffer_embedded"]
)
all_checks_pass = all(bool(v) for v in checks.values()) and not problems

if problems or not all_checks_pass:
    for msg in problems:
        print("CLAY_JEONGHO_BUILD PROBLEM:", msg)
    print("CLAY_JEONGHO_BUILD FAIL problems=%d checks=%s" % (len(problems), json.dumps(checks, sort_keys=True)))
    raise RuntimeError("clay jeongho GLB contract failed: " + "; ".join(problems) if problems else "internal check failed")

md5 = hashlib.md5(raw).hexdigest()
glb_bytes = len(raw)

meta = {
    "asset": "jeongho_clay.glb",
    "generator": "stage3/tools/blender/build_clay_p2_jeongho.py",
    "p2_round": "r3",
    "prim_contract": "P2 single mesh + (part group x base material) primitive slots + shared 2 textures; prims[] records name/index/material/triangles",
    "build_date": BUILD_DATE,
    "blender_version": bpy.app.version_string,
    "purpose": f"Jeongho clay bust 1st POC v5f (round 7 private-reference likeness pass 6) for the teaser: original clay/vinyl-doll bust in the Rena clay studio/style family: narrower taller soft-oval parametric head (HEAD_RX 0.245, HEAD_RY 0.258, HEAD_RZ 0.311, lower RZ factor 0.882 -> chin z 0.651 (shorter chin), lower taper 0.075, cheek +3.6% window 0.31 centred h -0.23, top 0.060, chin advance 0.012, crown lowered 5.5% above h 0.35, depth 0.018; LIP_Z 0.806) with integrated human nose sculpt field (NOSE_BRIDGE_TOP 0.985, slightly clearer bridge link amp 0.0080->0.0220 width 0.0155->0.030, less bulbous round tip gaussian width 0.0235 z width 0.0205 protrusion 0.0245, low wider alae +/-0.0285 width 0.0140 protrusion 0.011, alar crease grooves, alar-facial groove -0.0033 at +/-0.042 z NOSE_Z-0.012, nostril underside recess -0.0062 at +/-0.012, columella/philtrum; measured protrusion {_nose_protrusion:.4f}; NO separate nose/nose_bridge/nose_wing/nose_tip_blush parts and NO cheek blush patches; clay_blush only on subtle ear concha), clear gentle bright dark-brown smiling eyes (v5f: sclera 0.033x0.0095x0.0155 (x narrowed so the side white beside the 0.035 iris is minimal) vertical radius 0.0155 < iris 0.0175 so almost no white shows above/below; iris rim diameter 0.035 centred local z -0.0006 (slightly lowered so the iris bottom meets the sclera edge, minimal lower white slit), iris 0.0150x0.0150, pupil 0.0068, flat flush skin upper lid hood 0.044x0.0080x0.0105 centre z 0.0235 lower edge z 0.0130 covering only the iris top ~13%, lower lid a thinner subtler sliver 0.036x0.0090x0.0024 centre z -0.0198 tucked deep behind and just below the sclera bottom, thin gentle centre-convex smile-arc upper lash r 0.0015 with <=1 deg outer lift, crisp highlight 0.0040 at upper-left iris, 3.0 deg outer tilt), thick relaxed natural straight-gentle-arch brows (#3B2D26, radius 0.0121->0.0090, arch height 0.0050, x 0.060..0.150, fuller rounded outer tail, sunk 0.004 into the skin, clear of rim tube), fuller natural dusty-rose lips (#E9B6A7, roughness 0.90, outward-flipped swept-lock normals so key light hits the lip surface) (half width 0.081, gentle corner lift 0.0120, fuller upper 0.0078x0.0096 half 0.077, fuller lower 0.0104x0.0116 half 0.074, clearer mouth line r 0.0015 pushed forward, subtle cupid bow), brighter peach skin (#F7E0CF), anatomical layered ears compact 0.94x at centre (+/-0.264, -0.046, 0.902) tilt 10.5 deg (base plate + C helix rim + antihelix ridge + crus + concha recess + tragus + lobe, shifted forward so both show in 3/4, no earrings), thin wire glasses (2 smooth 56x10-segment torus rims major 0.0655 tube 0.0032 outer diameter 0.1374 at +/-0.102, z EYE_Z+0.008, plane 0.018 in front of the face, 12 deg face wrap; thin raised arched bridge r 0.0030 centre z EYE_Z+0.022 pushed forward; 2 thin gently upward-curving temples r 0.0030 following the head side (tx 0.176..0.236) and rising over the upper ear top to hook behind it; 2 small restrained hinge beads 0.0040; existing clay_pupil material only, no new material slot), clay-coil layered hair (hidden thin scalp base clearance 0.004..0.008 with front hairline pol 65..68 (local recess pol 65..66 at the bang V notches) and small part notch pol ~57..58 near az -101 + 16 volume coil clumps + 20 surface strands (7 highlight + lift 0.012) + 9 fringe clumps (2 highlight) + 1 left temple coil, coil sampling 7; v5f: separated rounded-tip bang clumps (width 0.030..0.034, thick 0.020..0.023, blunt rounded end taper 0.66/0.60; start taper 0.40/0.34) split at the observer-left off-centre part into 2 left short bangs (tips az -124 pol 71 and az -139 pol 69) and right long sweeps separated into 4 distinct rounded staggered clump tips (A az -69 pol 72, B az -47 pol 73, C az -27 pol 72, outer rounded end D az -15 pol 75) with short filler layers (0.026x0.018) ending at pol 63 so 2-3 small V notches of forehead skin show between clumps and beside the part notch (forehead still mostly covered), smoother tucked crown/part-side start points (crown start taper 0.24/0.22, low-off strand_07/17) so there is no step/knob on the left crown outline, layered overlapping crown clumps 2 layers with mild asymmetry peak off 0.042 on the part side and total height ~1.294, narrower dispersed highlight strands (width 0.015..0.022, highlight fraction 30%), short sides/back ending above the ears with exposed ears, no long right-temple hook, base #38302D + highlight #6A5A53), deep olive slim parka with separated set-in sleeves (overlap 0.008..0.012, center max 0.318, radius max 0.084)/placket/3 buttons/zipper pull, open-front shirred fleece collar (C band around neck/shoulders width 0.045 thick 0.027 + 2 broad flat front lapels width 0.050 thick 0.023 ending z 0.436 + 2 shoulder fleece volumes + 48 small deterministic staggered tufts r 0.015..0.021 embedded 40..55% into the fleece surface, warm tan brown #9B7856), bright cream knit turtleneck 2 rolls (major 0.116/0.100), neat navy scarf (loops major 0.162/0.146 + slim tail + 4 fringe strands)",
    "origin": "procedural analytic geometry + deterministic generated normal maps; external data 0; no external file dependencies; no private photo/blob copied",
    "palette_hex": PALETTE_HEX,
    "palette_linear": {k: [round(c, 6) for c in hex_to_linear_rgba(v)[:3]] for k, v in PALETTE_HEX.items()},
    "palette_roughness": PALETTE_ROUGHNESS,
    "material_normal_map": MATERIAL_NORMAL,
    "normal_textures": {
        "size": [NORMAL_MAP_SIZE, NORMAL_MAP_SIZE],
        "images": img_names,
        "decoded_rgba_bytes_each": 4 * 1024 * 1024,
        "decoded_rgba_bytes_total": sum(img_decoded),
        "stats": tex_stats,
    },
    "parts": meta_parts,
    "part_count": len(meta_parts),
    "prims": prim_meta,
    "prim_count": len(prim_meta),
    "vertices": verts,
    "triangles": triangles,
    "primitives": len(prims),
    "pbr_prims": pbr_prims,
    "materials": len(mat_docs),
    "images": len(images),
    "textures": len(textures),
    "nodes": len(nodes),
    "bbox": {
        "blender_zup": {"min": [round(v, 5) for v in bmin], "max": [round(v, 5) for v in bmax]},
        "gltf_yup": {"min": [round(v, 5) for v in gmin], "max": [round(v, 5) for v in gmax]},
        "size_blender": [round(bmax[i] - bmin[i], 5) for i in range(3)],
        "height_gltf_y": round(height, 5),
    },
    "axes": "Blender Z-up, front -Y; glTF export Y-up, front +Z (camera looks at front from +Z)",
    "scale": "1 unit = 1 m convention; bust height %.3f units (1.10..1.36 range); origin near bottom center (z=0 hem)" % height,
    "glb_md5": md5,
    "glb_bytes": glb_bytes,
    "checks_passed": sum(1 for v in checks.values() if v),
    "checks_total": len(checks),
    "checks_all_pass": all_checks_pass,
    "checks": checks,
    "limits": [
        "static single mesh bust, no skins/animations/morph targets",
        "P2 24 primitive-slot Principled BSDF materials (pbr_prims=19: clay_normal x9, fiber_normal x10; smooth x5); 2 shared embedded 1024x1024 normal maps (clay_normal/fiber_normal), no baseColor/roughness/occlusion/emissive textures",
        "TEXCOORD_0 is a deterministic dominant-axis global planar projection, not a per-part UV atlas; normal maps are shared across materials and not localized per part",
        "normal maps are generated deterministically in-script (numpy integer hash, no np.random) and embedded in the GLB; no external data files",
        "Bevel/Subdivision modifiers not used; analytic primitives generated with direct segment density",
        "Head is a single parametric ellipsoid (92x56) with an integrated human nose sculpt field and NO separate nose parts or cheek/nose-tip color patches; ears are 7-layer anatomy per side (v5f keeps 0.94x scale, center +/-0.264/-0.046/0.902, 10.5 deg tilt); glasses are thin round wire 56x10-segment torus rims (major 0.0655, outer diameter 0.1374, tube 0.0032) + raised arched bridge + 2 gently curved temples hooking over the ear top + 2 small hinge beads in existing clay_pupil material; hair is a hidden thin scalp base + 16 volume clay coils + 20 surface coils + 9 fringe coils + 1 left temple coil (separated rounded-tip bang clumps with 4 staggered tip lobes (A/B/C + rounded outer end D) and narrow V skin notches split at the observer-left off-center part, short pol-63 fillers, tucked/tapered coil starts, smoother left crown start, narrower dispersed highlights, layered asymmetric crown clumps, tight sides keeping the ears visible, no helmet shell); collar is an open C band + 2 broad flat lapels + 2 shoulder fleece volumes + 48 small embedded deterministic tufts (no torus/puffs); bust is cut flat at z=0 (no hands/forearms)"
    ],
}
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=False)
    f.write("\n")

check_lines = "\n".join("- `%s`: %s" % (k, "true" if v else "false") for k, v in checks.items())
readme = f"""# jeongho_clay.glb — 정호 클레이 흉상 (1차 POC, v5f 라운드 7)

- **용도**: 티저용 정호 클레이/비닐 인형 흉상 **1차 POC v5f(7차 비공개 레퍼런스 특징 대조 6차 패스)** — 좁고 세로로 긴 소프트 타원 얼굴(HEAD_RX 0.245·HEAD_RZ 0.311·하관 RZ 0.882로 턱 길이 축소, 볼 gain +3.6%로 부푼 볼 완화, 둥근 턱) + 뚜렷하게 분리된 둥근 끝 코일 클럼프 7~9개(폭 0.030~0.034·두께 0.020~0.023, 둥근 끝 taper 0.66/0.60)가 관찰자 왼쪽 오프센터 파트에서 좌측 짧은 뱅 2개 + 우측 긴 뱅으로 갈라지고 4개의 뚜렷한 둥근 아래로 향한 클럼프 팁을 엇갈리게 배치(우측 A az −69 pol 72·B az −47 pol 73·C az −27 pol 72·바깥 둥근 끝 D az −15 pol 75, 좌측 −124 pol 71·−139 pol 69)하고 필러(filler 끝 pol 63)를 짧게 줄여 2~3곳의 작은 V 홈에 이마 피부가 좁게 보이게 이마를 덮음 + 파트 노치 + 2층 겹침 정수리 클럼프(비대칭, 전체 높이 ~1.294) + 코일 시작 캡 매립·taper(정수리 시작 0.24/0.22, 뱅 시작 0.40/0.34, low-off strand_07/17로 왼쪽 정수리 실루엣 단차/혹 정리) + 짧은 옆·뒤(귀 노출, 오른쪽 관자 갈고리 제거), 흑갈색 #38302D + 하이라이트 #6A5A53, 가는 와이어 안경(림 tube 0.0032·아치 브리지·귀 상단으로 올라가 거는 얇은 템플·작은 힌지), 또렷하고 온화한 미소 눈(흰자 x 0.033·세로 0.0155 < 홍채 반지름 0.0175로 좌우·위아래 흰자 최소·홍채 지름 0.035 중앙 −0.0006로 살짝 내려 아랫 흰자 틈 최소·윗눈꺼풀 후드는 홍채 상단 약 13%만 덮음·아랫눈꺼풀은 더 얇은 0.0024 슬리버를 흰자 아래/뒤에 숨겨 눈가방·밝은 띠 제거·중앙이 완만히 볼록한 미소 아크 위 속눈썹선 r 0.0015 바깥 상승 ≤1°·또렷한 0.0040 하이라이트·3.0° 틸트), 두껍고 편안한 자연스러운 곧은~완만 아치 눈썹(#3B2D26, r 0.0121→0.0090, 아치 0.0050, x 0.060~0.150, 바깥끝 둥글고 두껍게), 콧대·콧방울·비익 홈·콧구멍 아래 오목·인중이 읽히는 덜 부푼 사람 코(콧대 연결 약간 또렷, 오목 −0.0062, 비익 홈 −0.0033), 자연스러운 더스티 로즈(#E9B6A7, roughness 0.90, swept_lock 법선 반전으로 빛을 받게 보정)의 도톰한 클레이 입술(반폭 0.081·입꼬리 상승 0.0120·윗입술 0.0078×0.0096·아랫입술 0.0104×0.0116·또렷한 입 선 r 0.0015), 밝고 화사한 살구빛 피부(#F7E0CF), 앞으로 당긴 7층 해부 귀(0.94배·±0.264·y -0.046·10.5°, 3/4에서 양쪽 다 보임, 귀걸이 없음). 유지: 볼 연지·코끝 점·별도 코 파트 없음, 열린 앞깃 셔링 양털 칼라(C 밴드+라펠 2+어깨 플리스 2+tuft 48), 크림 터틀넥 2겹·네이비 목도리·올리브 파카·분리 set-in 소매·플래킷·단추 3·지퍼 풀, 씬 카메라·조명·postFX·로그. 정호 최종 캐릭터 자산이 아니다(구성·스타일 확인용 임시 자산, 사용자 시각 승인 대기).
- **출처**: 전부 `stage3/tools/blender/build_clay_p2_jeongho.py`의 analytic geometry(비대칭 변형 파라메트릭 head + nose_sculpt 필드 / ear frame 기반 레이어 / hair_coil swept lock / open shear ribbon / ellipsoid tuft / lathe / torus / swept tube / lofted sleeve)와 스크립트 내 결정론적 노멀맵 합성으로 계산. 외부 모델·스캔·이미지·텍스처 데이터 0, 외부 파일 의존 0. 비공개 사진·블롭은 저장소·에셋에 포함·복사하지 않음(특징 관찰만, 빌드 입력 0).
- **구성({len(meta_parts)}파트)**: 손으로 빚은 듯한 좁고 세로로 긴 소프트 타원 얼굴(head 단일 메시 92×56; HEAD_RX 0.245·RY 0.258·RZ 0.311, 하관 RZ 0.882(턱 z≈0.651, 턱 길이 축소), 아래 7.5% taper, 볼 +3.6%(중심 h -0.23·창 0.31), 상부 6% 축소, 아래 1.8% 얕아짐, 앞턱 0.012 부드러운 전진, h>0.35 정수리 5.5% 낮춤, LIP_Z 0.806) 표면에 **일체형 사람 코 sculpt 필드** — NOSE_BRIDGE_TOP 0.985, 눈썹 사이에서 또렷해진 콧대(폭 0.0155→0.030, 돌출 0.0080→0.0220), 덜 부푼 둥근 코끝 가우시안(폭 0.0235·z 폭 0.0205·돌출 0.0245), 살짝 낮고 넓은 콧방울(±0.0285, 폭 0.0140, 돌출 0.011), 콧방울 경계 홈(−0.0018), 비익 홈(−0.0033, x ±0.042·z NOSE_Z−0.012), 콧구멍 아래 오목(−0.0062·±0.012, 중심 −0.0030), 콜루멜라/인중 홈(−0.0020); 코 돌출 실측 ≈{_nose_protrusion:.3f}. 별도 nose·nose_bridge·nose_wing·nose_tip_blush 파트 없음. 3.0° 바깥쪽 상승 틸트의 부드러운 아몬드 흰자(0.033×0.0095×0.0155, x를 줄여 0.035 홍채 옆 좌우 흰자 최소·세로 반지름 0.0155 < 홍채 반지름 0.0175라 위아래 흰자 거의 없음)와 짙은 에스프레소 림(지름 0.035, local z −0.0006로 살짝 내려 홍채 하단이 흰자 아래 경계에 맞닿아 아랫 흰자 틈 최소)·짙은 따뜻한 갈색 홍채(#6E4B35, 0.0150×0.0150)·동공(0.0068)·또렷한 흰 하이라이트(0.0040, 홍채 좌상단)·홍채 상단 약 13%만 덮는 납작한 flush 피부 윗눈꺼풀 후드(0.044×0.0080×0.0105, local z 0.0235 → 아래 경계 ≈0.0130)·흰자 아래·뒤에 숨긴 더 얇고 은은한 아랫눈꺼풀 슬리버(0.036×0.0090×0.0024, local z −0.0198; 밝은 띠·눈가방 없음)·중앙이 살짝 볼록한 완만한 미소 아크의 얇은 위 속눈썹선(r 0.0015, 바깥꼬리 상승 ≤1°), 두껍고 편안한 자연스러운 곧은~완만 아치 눈썹(bx 0.060+0.090u, 반지름 0.0121→0.0090, z 0.926+LIFT+0.0050sin(πu^0.85)^1.2+0.0030u, 색 #3B2D26, 바깥끝 x 0.150, 피부에 0.004 매립, 림 튜브와 3D 클리어런스 확인), 입꼬리 상승(0.0120u²·반폭 0.081)의 부드러운 미소와 자연스러운 더스티 로즈(#E9B6A7, roughness 0.90, swept_lock 법선을 바깥 방향으로 반전하고 돌출을 약간 줄여 빛을 받게 함)의 도톰한 윗입술(반폭 0.077, 0.0078×0.0096, 은은한 컵윗보우)·자연스러운 아랫입술(반폭 0.074, 0.0104×0.0116, 아랫입술이 더 도톰)·또렷한 입 선(반폭 0.081, r 0.0015, 앞으로 살짝 돌출해 경계를 선명하게). 볼 연지·코끝 블러시·얼굴 원형 색 패치 0.
- **안경(가는 와이어, 기존 clay_pupil 재질만·새 슬롯 없음)**: 둥근 림 2개(매끄러운 56×10 분할 토러스 major 0.0655·tube 0.0032 → 외경 지름 0.1374, 중심 x ±0.102·z EYE_Z+0.008, 얼굴 앞면에서 0.018 전방, 각 12° 안면 wrap) + 콧등 위로 살짝 올라간 얇은 **아치 브리지**(r 0.0030, 중심 z GLASSES_Z+0.014 = EYE_Z+0.022, 중심이 앞으로 0.006, 양 림 안쪽 모서리 연결) + **템플 암 2개**(r 0.0030, 바깥 림에서 머리 옆면을 0.014 클리어런스로 따라 완만히 위로 휘어 올라가(tx 0.176..0.236, z 0.9435→0.9520) 위쪽 귀 상단(z≈0.96)을 넘어 귀 뒤로 살짝 훅킹; 머리·귀 표면과 관통 없음) + 작고 절제된 **힌지 비드** 2개(0.0040). 눈썹·눈·머리·귀와 교차/관통 없음(빌드 시 림 링↔눈썹 중심선·앞머리 끝 z 클리어런스·템플↔머리/귀 표면 클리어런스 검사).
- **귀(해부 레이어, 양쪽 노출·귀걸이 없음)**: 각 귀 중심 (±0.264, -0.046, 0.902), 10.5° 뒤·밖 회전, 전체 0.94배 축소·밀착, v5b에서 앞(y -0.046)으로 당겨 3/4에서 먼쪽(왼쪽) 귀도 얇게 보이고 오른쪽 귀는 짧은 옆머리로 덜 가림(v5c 유지). ① 귀 바닥 판(얇은 타원체 0.0226×0.0442×0.0545, 머리 옆면에 안쪽 매립) ② **헬릭스 림**(위·뒤 가장자리를 따라 C자로 말리는 swept tube r 0.0088→0.0060, 앞 위 말림에서 귓불 쪽 아래 뒤까지) ③ **대이각**(헬릭스 안쪽 평행 융기 r 0.0064→0.0043, 아래로 concha로 향함) ④ 이각 crus(r 0.0051→0.0036) ⑤ **이수 concha** 오목 표현(얇은 clay_blush 타원체 0.0034×0.0132×0.0197, 살짝 매립; clay_blush는 이 두 곳에만 사용) ⑥ 이주 tragus 작은 타원체 ⑦ 둥근 귓불 lobe.
- **헤어(점토 코일 레이어, 모자/헬멧 금지)**: 블랙 #38302D + 완화된 하이라이트 #6A5A53. ㉠ 숨은 얇은 두피 베이스(hair_scalp, 헤어 타원체 RX×1.02/RY×1.015/RZ×0.992, 오프셋 0.004~0.008; 앞면 헤어라인 pol 65~68(뱅 V 홈 az 부근은 pol 65~66로 국소 후퇴)·파트 홈 pol 57~58, 옆 75~80로 귀 노출, 뒷목 98~104) ㉡ **볼륨 코일 16개**(swept_lock, width 0.028~0.038, thick 0.019~0.029, radial 10, sample 7, 뱅 클럼프 둥근 끝 taper 0.66/0.60, 시작 0.40/0.34 taper로 매립, 크라운 시작은 0.24/0.22 taper·low-off로 매립): 관찰자 왼쪽 오프센터 파트(az≈-101)에서 갈라지는 우측 긴 뱅 6개(vol_00..05)가 4개의 뚜렷한 둥근 아래로 향한 팁을 엇갈리게 배치 — A(az −69, pol 72)·B(az −47, pol 73)·C(az −27, pol 72)·바깥 둥근 끝 D(az −15, pol 75) — 하고, 짧은 필러(vol_01 az −57 pol 63, vol_05 az −55 pol 63, 0.026×0.018)가 V 홈 아래로 이마 피부가 좁게 보이게 한다 + 좌측 짧은 뱅 2개(vol_13 팁 az −124 pol 71, vol_14 팁 az −139 pol 69, 사이 좁은 V 홈) + 왼쪽 관자 스웁 1개(vol_15) + 2층 겹침 크라운 클럼프 4개(vol_06..09, 비대칭 피크 off 0.042·정수리 전체 높이 ≈1.294, 시작점 low-off로 매립) + 옆·뒤 3개(vol_10,11,12, 모두 귀 위 pol 82~84에서 taper되어 귀 노출) ㉢ **표면 코일 가닥 20개**(width 0.015~0.023, thick 0.011~0.016, radial 8, 끝 taper, 볼륨 코일 위 +0.012, 7개가 clay_hair_highlight; 하이라이트 가닥은 폭 0.015~0.022로 좁혀 큰 판 대신 가닥 흐름으로 분산, strand_07/17은 low-offset 시작 taper로 왼쪽 정수리 단차/혹 제거) ㉣ **프린지·템플** — 둥근 끝 앞머리 클럼프 9개(fringe_00..08, width 0.020~0.032, thick 0.015~0.022, non-highlight end taper 0.64/0.58, 파트 좌우로 겹치는 층; fringe_00/01이 팁 C/B를 보강하고 fringe_03은 pol 63에서 끝나 파트 옆 노치를 만들며 fringe_07은 D를 따라 둥근 끝을 보강한다; fringe_02·08 하이라이트 0.020~0.022) + 왼 템플 코일 1개(temple_l: 파트에서 왼 옆·귀 상단까지 taper). 하이라이트 비율 9/30 = 30.0%. 오른쪽 관자로 길게 늘어진 갈고리/덩어리 옆머리 없음(귀 위 짧게 정리). 코일 끝 taper와 겹침으로 층·흐름·앞머리 실루엣.
- **복장**: 딥 올리브 파카(#5F6F5A) — 슬림 몸통 lathe(가슴 최대 Rx 0.246, 밑단 0.236) + 몸통과 분리되어 바깥으로 선 set-in 소매 2개(중심 x 최대 0.318, 반지름 최대 0.084, 몸통 겹침 0.008~0.012로 틈 없음, 바닥 평면 절단) + 앞 플래킷 스트립 + 단추 3개(clay_button #C19A5F) + 지퍼 풀. **열린 앞깃 셔링 양털 칼라**(clay_fur_brown 웜 탠-브라운 #9B7856) — 목 뒤·어깨를 감싸는 두툼한 C자 밴드(열린 링 swept ribbon, 반지름 0.186×0.146, 높이 0.090·두께 0.054, 앞 중심 넓게 벌어짐) + 앞가슴 양쪽으로 열리는 넓고 평평한 납작 라펠 2개(왼/오른쪽 x≈±0.118→±0.094, y는 parka 앞면−0.022, 폭 0.100·두께 0.046, 아래 끝 z=0.436) + 어깨 플리스 볼륨 2개 + 결정론적 스태거 배치 **양털 tuft 48개**(밴드 8×3열 + 라펠 12×2; r 0.015~0.021, 표면에 40~55% 매립된 작은 ellipsoid 융기, scale 편차 축소 + 납작한 fleece 로브: 밴드 0.64~0.70/1.10~1.18/0.96~1.01·라펠 1.08~1.16/0.64~0.70/0.96~1.01, 밴드 3열·라펠 3열 스태거). 도넛 토러스 칼라·큰 소시지 퍼프 10개·낡은 퍼프 없음. 밝은 크림 니트 터틀넥(#F1E6CE) 2겹 롤(outer major 0.116 minor 0.038 z 0.648, inner major 0.100 minor 0.027 z 0.676, scale 1.0/0.95/0.96). 단정해진 네이비 목도리(#394870) — 얇은 루프 2겹(upper major 0.146 minor 0.026 z 0.603, lower major 0.162 minor 0.030 z 0.576) + 라펠 사이로 떨어지는 슬림 꼬리(width_r 0.036) + 가슴 아래 프린지 4가닥. 레이어 순서(안→밖): 목 피부 → 크림 터틀넥 → 남색 목도리 → 브라운 셔링 칼라 → 올리브 파카.
- **재질**: P2 **24 prim 슬롯**(부위×기본재질 1:1, build_meta `prims[]`와 GLB primitive 순서 일치; pbr_prims=19) — 기본 팔레트 14색(clay_skin #F7E0CF, clay_blush #EDBFA8, clay_brow_mouth #3B2D26, clay_lips #E9B6A7, clay_hair_black #38302D, clay_hair_highlight #6A5A53, clay_parka_olive #5F6F5A, clay_fur_brown #9B7856, clay_knit_cream #F1E6CE, clay_scarf_navy #394870, clay_button #C19A5F, clay_sclera #F8F0E4, clay_iris_brown #6E4B35, clay_pupil #1D1715)를 부위별 슬롯(clay_skin_head/ear_l/ear_r/neck/lid, clay_blush_concha_l/r, clay_glasses, clay_hair_*(front/side/back/fine), collar_knit, collar_scarf, outfit_rest, outfit_button 등)으로 복제·공유한다(임베드 텍스처 2장 공유). hex 팔레트를 sRGB→linear 변환한 baseColorFactor, roughness 0.84~0.94, metallic 0, Specular IOR Level 0.5.
- **임베드 노멀맵 2장(1024×1024 PNG, normalTexture 전용)**: `clay_normal`(부드러운 클레이 그레인 + 얕은 손자국/툴 프레스 + 지문 소용돌이 패치 5개, 평균 B {clay_st["mean_b"]:.2f}, 최대 기울기 {clay_st["max_tilt_deg"]:.2f}°)과 `fiber_normal`(짧고 구불구불한 펠트/울 섬유 융기 760개 + 부드러운 울 노이즈, 평균 B {fiber_st["mean_b"]:.2f}, 최대 기울기 {fiber_st["max_tilt_deg"]:.2f}°). 공유 이미지 2장 → 텍스처 2개, 엔진 텍스처 메모리 8 MiB(디코드 RGBA 4 MiB×2; mip 포함 약 10.7 MiB, 실측 texture_bytes는 스모크 로그 참조).
  - 매핑(pbr_prims=19: clay_normal 9, fiber_normal 10): clay_normal → clay_skin_head/ear_l/ear_r/neck/lid, clay_blush_concha_l/r, clay_brow_mouth, clay_button. fiber_normal → clay_hair_*(front/side/back/fine) 슬롯 6, clay_fur_brown, clay_knit_cream, clay_scarf_navy, clay_parka_olive. 노멀맵 없음(매끈 슬롯 5) → clay_lips, clay_sclera, clay_iris_brown, clay_pupil, clay_glasses.

## 빌드

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py
```

출력 폴더를 바꾸려면 인자를 준다(기본 P2 r3 폴더를 덮어쓰지 않음):

```sh
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py -- run/clay_p2_jeongho_build2
```

생성 파일: `jeongho_clay.glb`, `build_meta.json`, `README.md`. 노멀맵 PNG는 시스템 임시 디렉터리에 생성해 Blender 이미지로 로드한 뒤 export 후 삭제한다(작업 트리에 남기지 않음).

## 검증

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py && /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py -- run/clay_p2_jeongho_rebuild && md5 -q assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb run/clay_p2_jeongho_rebuild/jeongho_clay.glb
```

스크립트는 GLB를 export한 뒤 내부 계약 {len(checks)}개(extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer uri 없음, 임베드 PNG 2장 1024×1024·디코드 4 MiB×2, textures 2개·normalTexture 전용·재질별 기대 이미지 매핑·pbr_prims=19, skins/animations/cameras 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0·indices, 단일 메시 `clay_jeongho`, material 24 P2 슬롯과 팔레트/PBR, 노멀맵 통계 가이드, scalar triangles·triangle_budget_90k, bbox·높이 1.10~1.36, v5f 필수 구성 파트 그룹(안경 와이어 포함)·코일/tuft 수 범위(volume 14~16·strand 24~34·fringe 7~10·tuft 42~50)·head 일체형 nose sculpt, 연지/코끝 블러시/별도 코/토러스 칼라/큰 퍼프/구 캡·ridge·머리띠·귀걸이 부재(안경 허용), 가는 와이어 안경 검사(림 2·아치 브리지·템플 2·작은 힌지·기존 재질·치수 major 0.0645~0.0670/외경 0.130~0.142/minor 0.0030~0.0034/wire 0.0028~0.0032·눈썹/앞머리/머리·귀 클리어런스), clay_blush는 concha 전용, 눈 레이어·하이라이트 비율 재질, 외부 파일 의존 0)을 자체 검사해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다. 검사 실패 시 빌드는 실패로 종료되며 출력 GLB는 계약 미검증 파일이므로 사용하면 안 된다.

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `{md5}` |
| GLB bytes | {glb_bytes} |
| vertices (POSITION accessor 합) | {verts} |
| triangles | {triangles} |
| primitives / pbr_prims / material slots | {len(prims)} / {pbr_prims} / {len(mat_docs)} |
| images / textures (임베드 PNG 1024×1024) | {len(images)} / {len(textures)} |
| 이미지 디코드 바이트 (RGBA, 각/합계) | {img_decoded[0] if img_decoded else 0} / {sum(img_decoded)} |
| 노멀맵 통계 | clay_normal meanB {clay_st["mean_b"]:.2f} maxTilt {clay_st["max_tilt_deg"]:.2f}° · fiber_normal meanB {fiber_st["mean_b"]:.2f} maxTilt {fiber_st["max_tilt_deg"]:.2f}° |
| Blender bbox min / max | ({bmin[0]:.4f}, {bmin[1]:.4f}, {bmin[2]:.4f}) / ({bmax[0]:.4f}, {bmax[1]:.4f}, {bmax[2]:.4f}) |
| glTF bbox min / max (Y-up) | ({gmin[0]:.4f}, {gmin[1]:.4f}, {gmin[2]:.4f}) / ({gmax[0]:.4f}, {gmax[1]:.4f}, {gmax[2]:.4f}) |
| 흉상 전체 높이 (glTF Y) | {height:.4f} |
| 계약 검사 | {sum(1 for v in checks.values() if v)} / {len(checks)} 통과 (checks={len(checks)}_all_pass) |
| 빌더 | Blender {bpy.app.version_string} |

## 축·스케일

- Blender: Z-up, 정면 -Y. glTF export: Y-up, 정면 +Z (카메라는 +Z에서 정면을 본다).
- 1 unit = 1 m 관례, 흉상 전체 높이 약 {height:.3f} unit(허용 1.10~1.36, 목표 1.30~1.35). 원점은 바닥 중심 근처(파카 몸통·소매 절단면 z=0).

## 계약 검사 (script 자체 수행 {len(checks)}개, 전부 통과 시에만 출력)

{check_lines}

## 한계

- 단일 정적 메시 `clay_jeongho`, 스킨·애니메이션·모프타깃 없음.
- 노멀맵 2종은 전역 dominant-axis 평면 UV 투영을 공유하는 1024×1024 맵이라 지문이 부위별로 국소 배치된 것은 아니고, 실루엣을 깨는 실제 섬유 메시/보풀은 없다.
- PBR clay 경로(`hw_clay_pbr`)는 baseColor/normal/occlusion/emissive 텍스처만 사용하고 metallic-roughness/roughness는 무시한다. 노멀맵은 normalTexture 슬롯으로만 들어간다.
- TEXCOORD_0는 면 법선 지배축 기반 결정론적 평면 투영이다(부위별 아틀라스 아님). 노멀맵 이음새가 실루엣 근처에서 보일 수 있다.
- Bevel/Subdivision 모디파이어는 쓰지 않았다. analytic 프리미티브를 필요한 segment 수로 직접 생성해 정점 예산과 결정론을 확보했다.
- 클레이/비닐 인형 POC 스타일이며 사실적 해부·섬세한 머리카락·의상 디테일은 의도적으로 없다.
"""
with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme)

print(
    "CLAY_JEONGHO_BUILD ok path=%s outdir=%s bytes=%d md5=%s verts=%d tris=%d materials=%d images=%d textures=%d pbr_prims=%d height=%.4f checks=%d_all_pass"
    % (glb_path, out_dir, glb_bytes, md5, verts, triangles, len(mat_docs), len(images), len(textures), pbr_prims, height, len(checks))
)