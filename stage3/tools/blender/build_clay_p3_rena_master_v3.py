# Blender 5.x headless build script for the teaser clay P3 rena MASTER v3 (2026-12-25 R1 — level-3 rebuild, contract v3).
# Fork of build_clay_p3_rena_master_v1.py. v3 scope only: cheeks/cheekbone/nose/jaw contour sculpt, shoulders+top
# structure (sloping merged shoulders, soft bust, crew knit band), lock-centred centre-part hair (tapered swept
# lock parts allowed as their own prim), separate iris-inner material slot (#5E451D), baseColorTexture freckle map +
# iris texture, per-part UV remap. Procedural only (no random module, no clock, no external data/downloads).
# Run from stage3 (default writes stage3/assets/teaser/clay_p3/rena_master_v3/):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_master_v3.py
# Or with an explicit output folder: ... build_clay_p3_rena_master_v3.py -- <outdir>
# Writes rena_master_v3.glb, build_meta.json, README.md into the output folder. Deterministic: 2 runs identical.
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
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/build_clay_p3_rena_master_v3.py [-- <outdir>]")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE3_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if args and args[0]:
    out_dir = os.path.abspath(args[0])
else:
    out_dir = os.path.join(STAGE3_DIR, "assets", "teaser", "clay_p3", "rena_master_v3")
os.makedirs(out_dir, exist_ok=True)
glb_path = os.path.join(out_dir, "rena_master_v3.glb")
meta_path = os.path.join(out_dir, "build_meta.json")
readme_path = os.path.join(out_dir, "README.md")
CONTRACT_VERSION = "v3"
BUILD_DATE = "2026-12-25"
MESH_NAME = "clay_rena_p3_master_v3"
NORMAL_MAP_SIZE = 1024
FRECKLE_TEX_SIZE = 1024
IRIS_TEX_SIZE = 512
TEXTURE_MAX_SIZE = 1024
EXPECTED_IMAGES = 4
TRIANGLE_BUDGET = 70000
HEIGHT_RANGE = (0.95, 1.24)
EXPECTED_PBR_PRIMS = 11
HEAD_NORMAL_STRENGTH = 0.65   # clay_p3_head slot only (normal map Strength); all other slots stay 1.0

# ---- v3 material bases: (hex, roughness, shared normal-map key or None, baseColorTexture key or None) ----
# ---- S0 master palette (from master_metrics.json, md5 34b7c1ee20f0d055e62ef95d4d632855; user-approved 2026-12-25) ----
P3_BASE = {
    "p3_skin_freckled": ("#FFB59A", 0.90, "clay_normal", "freckle"),   # R3 RENDER-MATCH ALBEDO (S0 #E7A882; R2 rendered forehead (210,154,97) vs master (231,168,130))
    "p3_skin": ("#FFB59A", 0.90, "clay_normal", None),                 # R3 render-match albedo (same as head skin)
    "p3_eye_light": ("#F5EADF", 0.90, None, None),                     # sclera not measured in S0 -> kept from scaffold
    "p3_eye_iris": ("#85803F", 0.90, None, "iris"),                    # R4 OLIVE GREEN-BROWN outside ring (S0 measured #72501E kept in meta/measure; render-match/readability correction) + R4 gradient iris texture
    "p3_eye_iris_inner": ("#B87F36", 0.90, None, "iris"),              # R3 render-match/readability albedo (S0 #5E451D; inner amber raised so inner/outer layers read; outer stays #72501E)
    "p3_eye_pupil": ("#2B211C", 0.90, None, None),                     # pupil + limbal rim ring
    "p3_feature": ("#883C19", 0.90, "clay_normal", None),              # S0 brow left #883C19 (brow + mouth line)
    "p3_lips": ("#FFA39A", 0.88, None, None),                          # R4 RENDER-MATCH ALBEDO iter2 (S0 measured #BB5945; iter1 lips rendered B low 61 vs target 72)
    "p3_hair": ("#CC8B78", 0.92, "fiber_normal", None),                # R4 RENDER-MATCH ALBEDO auburn-copper iter2 (iter1 #D18F5E too orange vs master same-mask sample; B raised)
    "p3_hair_lock": ("#CC8B78", 0.92, "fiber_normal", None),           # R4 render-match albedo (same hair family)
    "p3_hair_fine": ("#CC8B78", 0.92, "fiber_normal", None),           # R4 render-match albedo (same hair family)
    "p3_stud": ("#C7AD94", 0.88, None, None),                          # S0 stud L/R midpoint
    "p3_knit": ("#FCC2B6", 0.94, "fiber_normal", None),                # R3 RENDER-MATCH ALBEDO (S0 top #D9A797; target render (217,167,151))
    "p3_coat": ("#FCC2B6", 0.94, "fiber_normal", None),                # R3 render-match albedo (same top family)
}
# v3 primitive slots in fixed GLB primitive order (17): (prim name, material slot name, base key)
PRIM_SPECS = [
    ("head", "clay_p3_head", "p3_skin_freckled"),
    ("ear_left", "clay_p3_ear_left", "p3_skin"),
    ("ear_right", "clay_p3_ear_right", "p3_skin"),
    ("neck", "clay_p3_neck", "p3_skin"),
    ("eye_sclera", "clay_p3_eye_sclera", "p3_eye_light"),
    ("eye_iris", "clay_p3_eye_iris", "p3_eye_iris"),
    ("eye_iris_inner", "clay_p3_eye_iris_inner", "p3_eye_iris_inner"),
    ("eye_pupil", "clay_p3_eye_pupil", "p3_eye_pupil"),
    ("lid", "clay_p3_lid", "p3_skin"),
    ("brow", "clay_p3_brow", "p3_feature"),
    ("lips", "clay_p3_lips", "p3_lips"),
    ("hair_cap", "clay_p3_hair_cap", "p3_hair"),
    ("hair_lock", "clay_p3_hair_lock", "p3_hair_lock"),
    ("hair_fine", "clay_p3_hair_fine", "p3_hair_fine"),
    ("earring", "clay_p3_earring", "p3_stud"),
    ("collar", "clay_p3_collar", "p3_knit"),
    ("coat", "clay_p3_coat", "p3_coat"),
]
PRIM_ORDER = [p[0] for p in PRIM_SPECS]
PRIM_SLOT = {p[0]: p[1] for p in PRIM_SPECS}
PRIM_BASE = {p[0]: p[2] for p in PRIM_SPECS}
SLOT_BASE = {p[1]: p[2] for p in PRIM_SPECS}
EXPECTED_PRIMS = len(PRIM_SPECS)
EXPECTED_BASE_TEX_MATS = {"clay_p3_head": "freckle", "clay_p3_eye_iris": "iris", "clay_p3_eye_iris_inner": "iris"}


def prim_of_part(name, mat):
    if name == "head":
        return "head"
    if name == "ear_left":
        return "ear_left"
    if name == "ear_right":
        return "ear_right"
    if name == "neck":
        return "neck"
    if name.startswith("lock_"):
        return "hair_lock"
    if name.startswith("upper_lid_") or name.startswith("lower_lid_"):
        return "lid"
    if name.startswith("sclera_") or name.startswith("eye_hi_"):
        return "eye_sclera"
    if name.startswith("iris_inner_"):
        return "eye_iris_inner"
    if name.startswith("iris_rim_") or name.startswith("pupil_"):
        return "eye_pupil"
    if name.startswith("iris_"):
        return "eye_iris"
    if mat == "p3_feature":
        return "brow"
    if mat == "p3_lips":
        return "lips"
    if mat == "p3_hair":
        return "hair_cap"
    if mat == "p3_hair_lock":
        return "hair_lock"
    if mat == "p3_hair_fine":
        return "hair_fine"
    if mat == "p3_stud":
        return "earring"
    if mat == "p3_knit":
        return "collar"
    if mat == "p3_coat":
        return "coat"
    raise RuntimeError("unclassified P3 v3 part %s (%s)" % (name, mat))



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
    h = ix64 * np.uint64(374761393) + iy64 * np.uint64(668265263)         + np.uint64(seed & 0xFFFFFFFF) * np.uint64(2246822519)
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
    h += 0.34 * fbm(xx / 96.0, yy / 96.0, 1101, 3)
    h += 0.24 * fbm(xx / 26.0, yy / 26.0, 1207, 3)
    # 2. fine clay grain (deterministic integer hash, slightly smoothed)
    grain = tex_f01(tex_hash2(xx.astype(np.int64), yy.astype(np.int64), 1301))
    # P2 r1: stronger clay grain (0.17->0.24, value_noise 0.10->0.13) for a readable sculpted clay surface
    h += 0.24 * (grain - 0.5) + 0.13 * (value_noise(xx / 3.1, yy / 3.1, 1311) - 0.5)
    # 3. shallow hand / tool presses (broad soft dents)
    for i in range(11):
        cx = 90.0 + tex_scalar(1401, i * 5 + 0) * (n - 180)
        cy = 90.0 + tex_scalar(1401, i * 5 + 1) * (n - 180)
        ang = tex_scalar(1401, i * 5 + 2) * math.pi
        la = 34.0 + 58.0 * tex_scalar(1401, i * 5 + 3)
        lb = 12.0 + 22.0 * tex_scalar(1401, i * 5 + 4)
        ca, sa = math.cos(ang), math.sin(ang)
        dx = xx - cx
        dy = yy - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        h -= 0.42 * np.exp(-(u / la) ** 2 - (v / lb) ** 2)
    # 4. fingerprint swirl patches (5): arched ridges, 5.2..6.6 px period, local soft mask
    for i in range(5):
        cx = 150.0 + tex_scalar(1501, i * 6 + 0) * (n - 300)
        cy = 150.0 + tex_scalar(1501, i * 6 + 1) * (n - 300)
        ang = tex_scalar(1501, i * 6 + 2) * math.pi
        rr = 46.0 + 26.0 * tex_scalar(1501, i * 6 + 3)
        period = 5.2 + 1.4 * tex_scalar(1501, i * 6 + 4)
        arch = 34.0 + 26.0 * tex_scalar(1501, i * 6 + 5)
        ca, sa = math.cos(ang), math.sin(ang)
        dx = xx - cx
        dy = yy - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        r = np.sqrt((u / rr) ** 2 + (v / (rr * 0.86)) ** 2)
        m = 1.0 - smoothstep(0.62, 1.0, r)
        warp = 4.5 * fbm(xx / 14.0, yy / 14.0, 1511 + i, 2)
        d = np.sqrt(u * u + (v + arch) ** 2) + warp
        ridges = 0.5 + 0.5 * np.sin(2.0 * math.pi * d / period)
        h += 0.26 * m * (ridges ** 1.5)
    return h


def build_fiber_height(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    h = np.zeros((n, n), dtype=np.float64)
    # soft wool body noise + fine felt fuzz
    h += 0.30 * fbm(xx / 58.0, yy / 58.0, 2101, 3)
    h += 0.22 * fbm(xx / 15.0, yy / 15.0, 2203, 3)
    fine = tex_f01(tex_hash2(xx.astype(np.int64), yy.astype(np.int64), 2309))
    h += 0.30 * (blur3(fine) - 0.5)
    # short wavy felt/wool fibers: length 8..28 px, width 1..3 px, mostly raised ridges
    nfib = 760
    for i in range(nfib):
        cx = tex_scalar(2401, i * 8 + 0) * n
        cy = tex_scalar(2401, i * 8 + 1) * n
        ang = tex_scalar(2401, i * 8 + 2) * 2.0 * math.pi
        length = 8.0 + 20.0 * tex_scalar(2401, i * 8 + 3)
        width = 1.0 + 2.0 * tex_scalar(2401, i * 8 + 4)
        curve = (tex_scalar(2401, i * 8 + 5) - 0.5) * 1.5
        amp = 0.28 + 0.34 * tex_scalar(2401, i * 8 + 6)
        if tex_scalar(2401, i * 8 + 7) < 0.28:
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
tmpdir = tempfile.mkdtemp(prefix="hwaro_clay_p3_rena_")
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
    print("CLAY_P3_RENA_TEX %s mean_b=%.2f max_tilt_deg=%.2f p50=%.2f p90=%.2f clamped=%.2f%%" % (
        tex_name, st["mean_b"], st["max_tilt_deg"], st["p50_tilt_deg"], st["p90_tilt_deg"], st["clamped_percent"]))


# ---- Deterministic baseColor textures (v3: freckle map for head, iris gradient/fiber map for iris slots) ----
MASTER_W, MASTER_H = 1122, 1402
FRECKLE_REGIONS = (
    ("forehead", 430, 700, 180, 288, 100),
    ("nose", 505, 630, 415, 560, 63),
    ("cheek_left", 350, 480, 500, 615, 25),
    ("cheek_right", 650, 788, 500, 615, 42),
)


def build_freckle_tex(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    cov = np.zeros((n, n), dtype=np.float64)
    sx = n / float(MASTER_W)
    sy = n / float(MASTER_H)
    blobs = []
    for ri, (nm, x0, x1, y0, y1, cnt) in enumerate(FRECKLE_REGIONS):
        for i in range(cnt):
            k = ri * 1000 + i * 7
            px = x0 + (x1 - x0) * tex_scalar(4101, k + 0)
            py = y0 + (y1 - y0) * tex_scalar(4101, k + 1)
            rad = 0.70 + 0.70 * tex_scalar(4101, k + 2)     # R3 smaller dots: tex px sigma 0.70..1.40
            alpha = 0.30 + 0.26 * tex_scalar(4101, k + 3)   # R4 alpha 0.30..0.56 (contrast up slightly, size kept)
            blobs.append((nm, px * sx, py * sy, rad, alpha, k))
    for (nm, cx, cy, rad, alpha, k) in blobs:
        r = int(math.ceil(rad * 3.0)) + 1
        x0i = int(max(0, math.floor(cx - r))); x1i = int(min(n, math.ceil(cx + r) + 1))
        y0i = int(max(0, math.floor(cy - r))); y1i = int(min(n, math.ceil(cy + r) + 1))
        dx = xx[y0i:y1i, x0i:x1i] - cx
        dy = yy[y0i:y1i, x0i:x1i] - cy
        g = np.exp(-(dx * dx + dy * dy) / (2.0 * rad * rad))
        cov[y0i:y1i, x0i:x1i] = np.maximum(cov[y0i:y1i, x0i:x1i], alpha * g)
    core = np.array([186.0, 168.0, 138.0])   # R4 sRGB texel (warmer/darker so small dots read clearly against #FFB59A skin)
    out = 255.0 - cov[..., None] * (255.0 - core[None, None, :])
    rgb8 = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    per_region = {}
    for (nm, x0, x1, y0, y1, cnt) in FRECKLE_REGIONS:
        tx0 = int(x0 * sx); tx1 = int(x1 * sx); ty0 = int(y0 * sy); ty1 = int(y1 * sy)
        sub = rgb8[ty0:ty1, tx0:tx1]
        per_region[nm] = int((sub.min(axis=2) < 250).sum())
    nonwhite = int((rgb8.min(axis=2) < 250).sum())
    st = {"size": n, "blob_count": len(blobs), "regions_px": per_region, "nonwhite_px": nonwhite,
          "nonwhite_frac": round(nonwhite / float(n * n), 5), "core_srgb": [186, 168, 138], "style": "R4 small sharp high-contrast dots"}
    return rgb8, st


def build_iris_tex(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    cx = (xx + 0.5) / n * 2.0 - 1.0
    cy = (yy + 0.5) / n * 2.0 - 1.0
    r = np.sqrt(cx * cx + cy * cy)
    ang = np.arctan2(cy, cx)
    m = np.ones((n, n), dtype=np.float64)
    # R4 gradient iris: inner amber (bright centre) -> outer olive green-brown (outer material #85803F): the outer
    # visible annulus (texture r 0.58..0.92) is bright near the inner edge and deepens gently toward the outer edge,
    # with soft radial fibres; a thin dark limbal ring sits at the disc edge.
    k1 = np.floor((ang + math.pi) / (2.0 * math.pi) * 96.0).astype(np.int64)
    k2 = np.floor((ang + math.pi) / (2.0 * math.pi) * 192.0 + 0.5).astype(np.int64)
    h1 = tex_f01(tex_hash2(k1, np.zeros_like(k1), 5101))
    h2 = tex_f01(tex_hash2(k2, np.zeros_like(k2), 5203))
    fib = 0.55 * h1 + 0.45 * h2
    fib_env = smoothstep(0.52, 0.70, r) * (1.0 - smoothstep(0.90, 0.99, r))
    m *= 1.0 - 0.16 * fib_env * np.abs(2.0 * fib - 1.0) ** 1.5
    m *= 1.0 - 0.16 * smoothstep(0.66, 0.92, r)
    m *= 1.0 - 0.42 * smoothstep(0.92, 0.995, r)
    m = np.where(r <= 1.02, m, 1.0)
    g = np.clip(np.rint(255.0 * m), 0, 255).astype(np.uint8)
    rgb8 = np.stack([g, g, g], axis=-1)
    st = {"size": n, "min": int(g.min()), "max": int(g.max()), "mean": round(float(g.mean()), 2),
          "std": round(float(g.std()), 2),
          "pattern": "R4 gradient: bright centre (inner amber) -> bright-to-deep olive outer annulus with soft fibres, thin dark limbal ring; neutral gray multiplier (hue from baseColorFactor: inner #B87F36 / outer #85803F)"}
    return rgb8, st


base_images = {}
base_tex_stats = {}
for tex_name, size, fn in (("freckle", FRECKLE_TEX_SIZE, build_freckle_tex), ("iris", IRIS_TEX_SIZE, build_iris_tex)):
    rgb, st = fn(size)
    png_path = os.path.join(tmpdir, tex_name + ".png")
    write_png_rgb(png_path, rgb)
    img = bpy.data.images.load(png_path, check_existing=False)
    img.name = tex_name
    img.colorspace_settings.name = "sRGB"
    base_images[tex_name] = img
    base_tex_stats[tex_name] = st
    print("CLAY_P3_V3_BASETEX %s size=%d stats=%s" % (tex_name, size, json.dumps(st, sort_keys=True)))


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def clay_material(name, rgba, roughness, normal_img=None, normal_strength=1.0, base_img=None):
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
    if base_img is not None:
        btex = nt.nodes.new("ShaderNodeTexImage")
        btex.image = base_img
        btex.interpolation = "Linear"
        btex.projection = "FLAT"
        nt.links.new(btex.outputs["Color"], bsdf.inputs["Base Color"])
    if normal_img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = normal_img
        tex.interpolation = "Linear"
        tex.projection = "FLAT"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.space = "TANGENT"
        nmap.inputs["Strength"].default_value = float(normal_strength)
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
    rings = []
    nrm = None
    for i in range(n):
        t = tangents[i]
        if nrm is None:
            ax = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            nrm = (ax - t * ax.dot(t)).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        rings.append((smp[i], nrm, b))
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
               end_width=0.6, end_thick=0.55, center=None, start_w=1.0, start_t=1.0):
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
        wf = start_w + (1.0 - start_w) * sstep(0.0, 0.24, u)
        tf = start_t + (1.0 - start_t) * sstep(0.0, 0.42, u)
        wr = (width_r + (width_r * end_width - width_r) * u) * wf
        tr = (thick_r + (thick_r * end_thick - thick_r) * u) * tf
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
    return mesh_object(name, verts, faces)


# ---- Rena anatomy constants (round 7 v5: narrow tall adult oval face 0.39 wide x 0.53 tall with smoother fuller cheeks and softer jaw, brighter open soft-lidded almond grey-hazel eyes with lower lids, fuller natural arched brows, stronger natural mid nose, brighter rose closed smile, subtle widely scattered freckles, richer calmer copper wavy hair with 14 crown clumps + 8 chest-front locks) ----
HEAD_C = Vector((0.0, 0.0, 0.868))
HEAD_RX = 0.195
HEAD_RY = 0.270
HEAD_RZ = 0.315
HEAD_RZ_BOT = 0.68
EYE_Z = HEAD_C.z + 0.010      # 0.878
NOSE_Z = HEAD_C.z - 0.052     # 0.816
LIP_Z = HEAD_C.z - 0.114      # 0.754
EAR_Z = HEAD_C.z - 0.023      # 0.845
EAR_X = 0.195
EAR_Y = -0.030
HAIR_BODY_CY = 0.035
HAIR_CAP_SCALE = 1.050


def sstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def head_z(h):
    return HEAD_C.z + h * HEAD_RZ * (1.0 if h >= 0.0 else HEAD_RZ_BOT)


def head_h(z):
    return (z - HEAD_C.z) / (HEAD_RZ if z >= HEAD_C.z else HEAD_RZ * HEAD_RZ_BOT)


def head_taper(h):
    lower = sstep(0.10, -1.0, h)
    top = sstep(0.55, 1.0, h)
    cheek = math.exp(-((h + 0.30) / 0.24) ** 2)
    return (1.0 - 0.14 * lower) * (1.0 - 0.05 * top) * (1.0 + 0.020 * cheek)


def head_depth(h):
    return 1.0 - 0.045 * sstep(-0.05, -1.0, h)


def head_chin_bump(h):
    return sstep(-0.18, -0.58, h) * (1.0 - sstep(-0.80, -1.0, h))


def face_relief(x, z):
    # Round 7 v5 smooth deterministic front-face relief, shared identically by head_mesh (head_map_dir) and
    # head_surface_point: returns a Y offset (positive = recessed inward, negative = pushed forward).
    # (1) broad soft eye-socket recess around each eye (depth +0.0050), (2) gentle cheekbone fullness
    # (-0.0038) below/outside the eye, (3) subtle brow ridge (-0.0020) above the brows; mouth/chin natural.
    ax = abs(x)
    r_eye = 0.0050 * math.exp(-((ax - 0.070) / 0.036) ** 2 - ((z - EYE_Z) / 0.022) ** 2)
    r_cheek = -0.0042 * math.exp(-((ax - 0.112) / 0.046) ** 2 - ((z - 0.800) / 0.030) ** 2)
    r_brow = -0.0020 * math.exp(-((z - (EYE_Z + 0.052)) / 0.015) ** 2) * math.exp(-(ax / 0.105) ** 4)
    r_mouth_side = -0.0016 * math.exp(-((ax - 0.062) / 0.026) ** 2 - ((z - 0.772) / 0.022) ** 2)
    return r_eye + r_cheek + r_brow + r_mouth_side


def head_crown(h):
    # S0 master profile: narrow upper forehead/crown (face silhouette narrows quickly above brow line)
    return 1.0 - 0.52 * sstep(0.30, 0.95, h)


def head_map_dir(d):
    h = d.z
    taper = head_taper(h)
    hyp = math.sqrt(max(1.0 - h * h, 1e-12))
    k = head_wide(h) / hyp
    x = d.x * HEAD_RX * taper * head_crown(h) * k
    z = head_z(h)
    y = HEAD_C.y + d.y * HEAD_RY * head_depth(h) * k
    front = max(0.0, -d.y)
    y -= 0.016 * (front ** 1.2) * head_chin_bump(h)
    if front > 0.0:
        y += face_relief(x, z) * front
    return (x, y, z)


def head_mesh(name, segments=44, rings=28):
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
    dx = x / (HEAD_RX * taper * head_crown(h))
    rem = 1.0 - dx * dx - h * h
    if rem <= 1e-6:
        rem = 1e-6
    dy = -math.sqrt(rem)
    y = HEAD_C.y + dy * HEAD_RY * head_depth(h)
    y -= 0.016 * ((-dy) ** 1.2) * head_chin_bump(h)
    y += face_relief(x, z) * (-dy)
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


# ---- Copper scalp cap + smooth wave locks (round 7 v5) -------------------------------------
# Hairline pol_max by angular distance from the front (-90 az): front 55.5 .. temple 83 .. side 89 .. back 131.
# Smoother monotone PCHIP keys keep the hairline curve C1-smooth with no jagged wave or pointed notch.
HAIRLINE_KEYS = ((0.0, 55.5), (28.0, 61.0), (48.0, 72.0), (64.0, 83.0), (90.0, 89.0),
                 (110.0, 101.5), (130.0, 115.5), (150.0, 125.5), (166.0, 129.5), (180.0, 131.0))
HAIR_PART_X = 0.0044   # S0 centre-part offset +6.6 px = +0.0135*faceW = +0.0044 m (slightly right)
HAIR_PART_DEPTH = -0.0030
HAIR_PART_WIDTH = 0.010
HAIR_FAN_Y = 0.020
HAIR_CLUMP_LOBES = 10
HAIR_CLUMP_AMP = 0.015
HAIR_CAP_SEGMENTS = 120
HAIR_CAP_RINGS = 36


def _pchip_slopes(xs, ys):
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0] = d[0]
    m[-1] = d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0.0:
            m[i] = 0.0
        else:
            w1 = 2.0 * h[i] + h[i - 1]
            w2 = h[i] + 2.0 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    return m


_HL_ANG = [k[0] for k in HAIRLINE_KEYS]
_HL_POL = [k[1] for k in HAIRLINE_KEYS]
_HL_M = _pchip_slopes(_HL_ANG, _HL_POL)


def hairline_pol_max(az_deg):
    ang = abs(((az_deg + 90.0 + 180.0) % 360.0) - 180.0)
    if ang <= _HL_ANG[0]:
        return _HL_POL[0]
    if ang >= _HL_ANG[-1]:
        return _HL_POL[-1]
    for i in range(len(_HL_ANG) - 1):
        a0, a1 = _HL_ANG[i], _HL_ANG[i + 1]
        if ang <= a1:
            h = a1 - a0
            t = (ang - a0) / h
            t2 = t * t
            t3 = t2 * t
            h00 = 2.0 * t3 - 3.0 * t2 + 1.0
            h10 = t3 - 2.0 * t2 + t
            h01 = -2.0 * t3 + 3.0 * t2
            h11 = t3 - t2
            return h00 * _HL_POL[i] + h10 * h * _HL_M[i] + h01 * _HL_POL[i + 1] + h11 * h * _HL_M[i + 1]
    return _HL_POL[-1]


def hair_clump(p, t):
    # 10 thick smooth clump lobes radiating from the side part (x ~ -0.04) to the forehead, sides and back:
    # cosine lobes around the part fan axis, faded at the crown pole and before the hairline boundary, and
    # suppressed near the front part groove so the part stays clean. Amplitude 0.017 (0.012..0.018 guide).
    dx = p.x - HAIR_PART_X
    dy = p.y - HAIR_FAN_Y
    rho = math.hypot(dx, dy)
    theta = math.atan2(dy, dx)
    fade = sstep(0.10, 0.36, t) * (1.0 - sstep(0.90, 1.00, t))
    rho_fade = sstep(0.020, 0.095, rho)
    part_suppress = math.exp(-((p.x - HAIR_PART_X) / 0.028) ** 2) * (1.0 - sstep(0.02, 0.10, p.y))
    d = HAIR_CLUMP_AMP * math.cos(HAIR_CLUMP_LOBES * theta) * (1.0 - 0.75 * part_suppress)
    return fade * rho_fade * d


def hair_part_groove(p):
    # Soft thin center-part groove along x = 0 over the crown (gaussian, width 0.010, depth -0.0030), faded
    # out right at the forehead hairline boundary so the cap edge stays full-height and never notches upward.
    gx = math.exp(-((p.x - HAIR_PART_X) / HAIR_PART_WIDTH) ** 2)
    gy = sstep(-0.225, -0.180, p.y) * (1.0 - sstep(0.03, 0.12, p.y))
    gy *= 1.0 - sstep(1.150, 1.185, p.z)
    return HAIR_PART_DEPTH * gx * gy


def hair_scalp_point(az_deg, pol_deg, extra=0.0):
    pol_max = hairline_pol_max(az_deg)
    t = 0.0 if pol_max <= 0.0 else max(0.0, min(1.0, pol_deg / pol_max))
    a = math.radians(az_deg)
    th = math.radians(pol_deg)
    d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)))
    p_surf = Vector(head_map_dir(d))
    rad = p_surf - HEAD_C
    rdir = rad.normalized()
    base = HEAD_C + rad * HAIR_CAP_SCALE
    # Round 7 v5: the warm copper-brown deep under-cap carries a thin soft center-part groove (depth -0.0030,
    # width 0.010) along x=0 over the crown, faded out at the forehead hairline boundary so it never notches.
    interior = base + rdir * (extra + hair_part_groove(base))
    boundary = p_surf - rdir * 0.004
    s = 1.0 - sstep(0.72, 1.0, t)
    return boundary.lerp(interior, s)


def hair_cap_mesh(name, segments=HAIR_CAP_SEGMENTS, rings=HAIR_CAP_RINGS):
    # Closed scalp cap: 1.075x deformed scalp + 10 part-radiating clump lobes + soft part groove -0.005;
    # smooth monotone hairline boundary tucked -0.004 inside the head.
    verts = [tuple(hair_scalp_point(0.0, 0.0, 0.0))]
    for r in range(1, rings + 1):
        for s in range(segments):
            az = 360.0 * s / segments
            pol = hairline_pol_max(az) * r / rings
            p = hair_scalp_point(az, pol, 0.0)
            verts.append((p.x, p.y, p.z))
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
    return mesh_object(name, verts, faces)


def cap_strand_mesh(name, samples, radial=6):
    # Tapered half-buried relief ridge on the clumped cap surface: samples = [(point, radius), ...] already
    # placed on the cap surface with a variable center offset/radius so both ends sink flush into the cap.
    n = len(samples)
    centers = [s[0] for s in samples]
    radii = [s[1] for s in samples]
    tangents = []
    for i in range(n):
        if i == 0:
            tv = centers[1] - centers[0]
        elif i == n - 1:
            tv = centers[-1] - centers[-2]
        else:
            tv = centers[i + 1] - centers[i - 1]
        tangents.append(tv.normalized())
    verts = []
    nrm = None
    for i in range(n):
        tv = tangents[i]
        if nrm is None:
            ax = Vector((0.0, 0.0, 1.0)) if abs(tv.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            nrm = (ax - tv * ax.dot(tv)).normalized()
        else:
            nrm = (nrm - tv * nrm.dot(tv)).normalized()
        b = tv.cross(nrm).normalized()
        r = radii[i]
        p = centers[i]
        for j in range(radial):
            th = 2.0 * math.pi * j / radial
            q = p + nrm * (math.cos(th) * r) + b * (math.sin(th) * r)
            verts.append((q.x, q.y, q.z))
    faces = []
    for i in range(n - 1):
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((i * radial + j, i * radial + j1, (i + 1) * radial + j1, (i + 1) * radial + j))
    c0 = centers[0] - tangents[0] * (radii[0] * 0.8)
    c1 = centers[-1] + tangents[-1] * (radii[-1] * 0.8)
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


# Body-axis hair profile (center x=0, cy=HAIR_BODY_CY): z -> (rx, ry), linear interpolation.
HAIR_WAVE_PROFILE = [
    (1.10, 0.140, 0.142),
    (1.04, 0.190, 0.195),
    (0.98, 0.233, 0.238),
    (0.90, 0.256, 0.260),
    (0.80, 0.258, 0.254),
    (0.68, 0.260, 0.244),
    (0.56, 0.264, 0.240),
    (0.44, 0.262, 0.238),
]


def hair_wave_radii(z, radius_off=0.0):
    prof = HAIR_WAVE_PROFILE
    if z >= prof[0][0]:
        rx, ry = prof[0][1], prof[0][2]
    elif z <= prof[-1][0]:
        rx, ry = prof[-1][1], prof[-1][2]
    else:
        rx, ry = prof[-1][1], prof[-1][2]
        for i in range(len(prof) - 1):
            z0, rx0, ry0 = prof[i]
            z1, rx1, ry1 = prof[i + 1]
            if z0 >= z >= z1:
                u = (z0 - z) / (z0 - z1)
                rx = rx0 + (rx1 - rx0) * u
                ry = ry0 + (ry1 - ry0) * u
                break
    return rx + radius_off, ry + radius_off


def hair_wave_points(phi_deg, z_top, z_end, amp, cycles, phase, swirl_deg, n=28,
                     cx=0.0, cy=HAIR_BODY_CY, radius_off=0.0, root_tuck=0.012,
                     radial_amp=0.0, cycles2=1.5, phase2=0.0, end_curl=0.0):
    pts = []
    for i in range(n):
        t = i / float(n - 1)
        z = z_top + (z_end - z_top) * t
        rx, ry = hair_wave_radii(z, radius_off)
        tuck = root_tuck * (1.0 - sstep(0.0, 0.12, t))
        rx -= tuck
        ry -= tuck
        phi = math.radians(phi_deg + swirl_deg * (t ** 1.6))
        c, s = math.cos(phi), math.sin(phi)
        tx, ty = -rx * s, ry * c
        tl = math.hypot(tx, ty)
        tx /= tl
        ty /= tl
        wave = amp * (t ** 1.15) * math.sin(2.0 * math.pi * cycles * t + phase)
        if end_curl:
            wave += end_curl * (sstep(0.70, 1.0, t) ** 1.4)
        radial_w = radial_amp * (t ** 1.1) * math.sin(2.0 * math.pi * cycles2 * t + phase2)
        pts.append(Vector((cx + (rx + radial_w) * c + tx * wave,
                           cy + (ry + radial_w) * s + ty * wave, z)))
    return pts


def ellipse_lock_mesh(name, centers, wr_list, tr_list, radial=12, axis_xy=(0.0, HAIR_BODY_CY),
                      head_scale=0.75, tail_scale=0.75, lobes=0, groove=0.0, lobe_phase=math.pi / 2.0):
    # Deterministic swept elliptical section along explicit centers: cross-section frames come from the
    # vertical body axis (r_out = outward radial orthogonalized to the tangent, w = cross(t_vec, r_out)),
    # so locks stay smooth ribbons without flat folding or twist; both ends closed by center vertices.
    n = len(centers)
    tangents = []
    for i in range(n):
        if i == 0:
            tv = centers[1] - centers[0]
        elif i == n - 1:
            tv = centers[-1] - centers[-2]
        else:
            tv = centers[i + 1] - centers[i - 1]
        tangents.append(tv.normalized())
    verts = []
    for i in range(n):
        tv = tangents[i]
        p = centers[i]
        rad = Vector((p.x - axis_xy[0], p.y - axis_xy[1], 0.0))
        nrm = rad - tv * rad.dot(tv)
        if nrm.length < 1e-6:
            nrm = Vector((0.0, -1.0, 0.0)) - tv * Vector((0.0, -1.0, 0.0)).dot(tv)
        nrm.normalize()
        w = tv.cross(nrm)
        w.normalize()
        wr = wr_list[i]
        tr = tr_list[i]
        for j in range(radial):
            th = 2.0 * math.pi * j / radial
            lm = 1.0 + (groove * math.cos(lobes * th + lobe_phase) if lobes else 0.0)
            q = p + w * (math.cos(th) * wr * lm) + nrm * (math.sin(th) * tr * lm)
            verts.append((q.x, q.y, q.z))
    faces = []
    for i in range(n - 1):
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((i * radial + j, i * radial + j1, (i + 1) * radial + j1, (i + 1) * radial + j))
    c0 = centers[0] - tangents[0] * (tr_list[0] * head_scale)
    c1 = centers[-1] + tangents[-1] * (tr_list[-1] * tail_scale)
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


def hair_wave_factors(t, end_w=0.58, end_t=0.48, root=0.70):
    grow = root + (1.0 - root) * sstep(0.0, 0.18, t)
    shrink = sstep(0.62, 1.0, t)
    return grow * (1.0 + (end_w - 1.0) * shrink), grow * (1.0 + (end_t - 1.0) * shrink)


def hair_wave_lock(name, phi_deg, z_top, z_end, width_r, thick_r, amp, cycles, phase, swirl_deg,
                   n=28, radial=12, cx=0.0, cy=HAIR_BODY_CY, radius_off=0.0, end_w=0.58, end_t=0.48,
                   radial_amp=0.0, cycles2=1.5, phase2=0.0, root_tuck=0.012, lobes=0, groove=0.0,
                   lobe_phase=math.pi / 2.0, end_curl=0.0):
    centers = hair_wave_points(phi_deg, z_top, z_end, amp, cycles, phase, swirl_deg, n=n,
                               cx=cx, cy=cy, radius_off=radius_off, root_tuck=root_tuck,
                               radial_amp=radial_amp, cycles2=cycles2, phase2=phase2, end_curl=end_curl)
    wr_list = []
    tr_list = []
    for i in range(n):
        t = i / float(n - 1)
        fw, ft = hair_wave_factors(t, end_w=end_w, end_t=end_t)
        wr_list.append(width_r * fw)
        tr_list.append(thick_r * ft)
    return ellipse_lock_mesh(name, centers, wr_list, tr_list, radial=radial, axis_xy=(cx, cy),
                             lobes=lobes, groove=groove, lobe_phase=lobe_phase)


def hair_wave_strand(name, phi_deg, z_top, z_end, amp, cycles, phase, swirl_deg, radius=0.0052,
                     n=18, radial=6, cx=0.0, cy=HAIR_BODY_CY, radius_off=0.024,
                     radial_amp=0.0, cycles2=1.5, phase2=0.0):
    # Half-buried strand ridge in the valley between outer locks: same profile + radius offset (+0.024),
    # follow the nearest outer lock's tangential + radial wave, thin tapered tube (both ends sink inside).
    centers = hair_wave_points(phi_deg, z_top, z_end, amp, cycles, phase, swirl_deg, n=n,
                               cx=cx, cy=cy, radius_off=radius_off, root_tuck=0.030,
                               radial_amp=radial_amp, cycles2=cycles2, phase2=phase2)
    wr_list = []
    tr_list = []
    for i in range(n):
        t = i / float(n - 1)
        f = (0.55 + 0.45 * sstep(0.0, 0.20, t)) * (1.0 - 0.55 * sstep(0.62, 1.0, t))
        wr_list.append(radius * f)
        tr_list.append(radius * f)
    return ellipse_lock_mesh(name, centers, wr_list, tr_list, radial=radial, axis_xy=(cx, cy),
                             head_scale=0.6, tail_scale=0.6)


def hair_side_lock(name, side, way_xyz, width_r, thick_r, wave_x, cycles, phase,
                   root=0.68, samples_per_seg=6, radial=12):
    # Symmetric face-side layer lock on an explicit smooth Catmull-Rom path (side = +1 right / -1 left).
    # The path starts inside the scalp cap, sweeps beside the ear and ends in front of the shoulder;
    # a gentle horizontal +-wave_x wave (cycles) runs along the fall. width_r is the front-back ribbon
    # half-width, thick_r the lateral half-thickness; both ends taper smoothly (root 0.68, end 0.50/0.42).
    ctrl = [Vector((side * x, y, z)) for (x, y, z) in way_xyz]
    smp = catmull_rom(ctrl, samples_per_seg)
    n = len(smp)
    centers = []
    for i, p in enumerate(smp):
        t = i / float(n - 1)
        wv = wave_x * math.sin(2.0 * math.pi * cycles * t + phase)
        centers.append(Vector((p.x + side * wv, p.y, p.z)))
    wr_list = []
    tr_list = []
    for i in range(n):
        t = i / float(n - 1)
        fw, ft = hair_wave_factors(t, end_w=0.46, end_t=0.40, root=root)
        wr_list.append(width_r * fw)
        tr_list.append(thick_r * ft)
    return ellipse_lock_mesh(name, centers, wr_list, tr_list, radial=radial, axis_xy=(0.0, HAIR_BODY_CY))


COAT_PROFILE = [  # P2 r1: shoulder corner rounded with inserted midpoints (z 0.466/0.494/0.514/0.531)
    (0.238, 0.000),
    (0.246, 0.040),
    (0.248, 0.080),
    (0.246, 0.125),
    (0.242, 0.175),
    (0.237, 0.230),
    (0.231, 0.285),
    (0.224, 0.340),
    (0.216, 0.390),
    (0.208, 0.432),
    (0.197, 0.466),
    (0.183, 0.494),
    (0.164, 0.514),
    (0.143, 0.531),
    (0.120, 0.548),
    (0.104, 0.568),
    (0.104, 0.572),
]
COAT_SY = 0.64
ARM_PROFILE = [  # (center_x magnitude, center_y, radius, z)
    (0.286, 0.000, 0.062, 0.000),
    (0.290, 0.000, 0.074, 0.050),
    (0.291, 0.000, 0.080, 0.130),
    (0.289, 0.000, 0.082, 0.220),
    (0.284, 0.000, 0.081, 0.310),
    (0.276, 0.000, 0.076, 0.380),
    (0.264, 0.000, 0.067, 0.435),
    (0.252, 0.000, 0.059, 0.468),
    (0.237, 0.000, 0.048, 0.498),
    (0.223, 0.000, 0.036, 0.522),
    (0.213, 0.000, 0.023, 0.540),
    (0.207, 0.000, 0.012, 0.551),
    (0.205, 0.000, 0.006, 0.556),
]
NECK_PROFILE = [  # P2 r1: v5 +22% expansion reverted ~-20% (radii 0.0898/0.0850/0.0830/0.0869), z extent unchanged
    (0.0898, 0.545),
    (0.0850, 0.600),
    (0.0830, 0.655),
    (0.0869, 0.708),
]


def profile_at(profile, z):
    for i in range(len(profile) - 1):
        r0, z0 = profile[i]
        r1, z1 = profile[i + 1]
        if z0 <= z <= z1:
            u = (z - z0) / (z1 - z0) if z1 > z0 else 0.0
            return r0 + (r1 - r0) * u
    return profile[0][0] if z < profile[0][1] else profile[-1][0]


def coat_radius_at(z):
    return profile_at(COAT_PROFILE, z)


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

SLOT_MATS = {}
for _pn, _sn, _base in PRIM_SPECS:
    _hex, _rough, _nkey, _bkey = P3_BASE[_base]
    _nimg = normal_images[_nkey] if _nkey else None
    _bimg = base_images[_bkey] if _bkey else None
    _nstr = HEAD_NORMAL_STRENGTH if _pn == "head" else 1.0
    SLOT_MATS[_pn] = clay_material(_sn, hex_to_linear_rgba(_hex), _rough, _nimg, normal_strength=_nstr, base_img=_bimg)

parts = []


def add_part(obj, mat_name, shape_desc):
    if mat_name not in P3_BASE:
        raise RuntimeError("unknown P3 material " + mat_name)
    parts.append({"obj": obj, "name": obj.name, "material": mat_name, "shape": shape_desc})


# ---- P3 v3 anatomy constants (feature positions are expressed relative to HEAD_C) ---------------
HEAD_C = Vector((0.0, 0.0, 0.845))
HEAD_RX = 0.152
HEAD_RY = 0.190
HEAD_RZ = 0.225
HEAD_RZ_BOT = 0.88
SZ = HEAD_RZ / 0.195
SX = HEAD_RX / 0.132
SY = HEAD_RY / 0.156
EYE_X = 0.528 * HEAD_RX
EYE_Z = HEAD_C.z + 0.089 * HEAD_RZ           # R4: eye line from chin 0.558*faceH (S0 master; was 0.111)
NOSE_Z = HEAD_C.z - 0.313 * HEAD_RZ          # R4: nose length (eye->tip) 0.232*faceH (S0 master)
NOSE_BRIDGE_TOP = EYE_Z + 0.26667 * HEAD_RZ
LIP_Z = HEAD_C.z - 0.511 * HEAD_RZ           # R4: lips seam plane (R4 joined two-volume lips centre ~0.21*faceH from chin)
EAR_Z = HEAD_C.z - 0.06154 * HEAD_RZ
EAR_X = HEAD_RX * 0.990
EAR_Y = 0.010
EAR_H, EAR_W = 0.044, 0.020
EAR_ROT_DEG = 30.0
CHIN_Z = HEAD_C.z - HEAD_RZ * HEAD_RZ_BOT            # 0.647 (S0 master chin y)
FACE_PX_PER_M_X = 489.0 / (2.0 * HEAD_RX)            # S0 master face max width 489 px <-> 2*HEAD_RX
FACE_PX_PER_M_Y = 641.0 / 0.3912                     # S0 master face height 641 px <-> measured faceH 0.3912 m
FACE_CENTER_PX_X = 566.0                             # S0 master face midline x (px, 1122 wide)
CHIN_PX_Y = 784.0                                    # S0 master chin y (px, 1402 tall)
HAIR_BODY_CY = 0.004                                 # hair lock envelope axis y = HAIR_C.y


def sstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def head_z(h):
    return HEAD_C.z + h * HEAD_RZ * (1.0 if h >= 0.0 else HEAD_RZ_BOT)


def head_h(z):
    return (z - HEAD_C.z) / (HEAD_RZ if z >= HEAD_C.z else HEAD_RZ * HEAD_RZ_BOT)


def head_wide(h):
    # v4 R4 round-bottom chin: below h=-0.78 blend the sphere cross-section toward a superellipse (p=2.6) so the
    # lower face stays fuller and the chin tip closes in a rounded curve instead of a point (V impression).
    hyp = math.sqrt(max(1.0 - h * h, 0.0))
    if h >= -0.78:
        return hyp
    se = max(0.0, 1.0 - abs(h) ** 2.6) ** (1.0 / 2.6)
    t = sstep(-0.78, -0.98, h)
    return hyp + (se - hyp) * t


def head_taper(h):
    # v4 R4: superellipse bottom (head_wide) + two-stage jaw/chin cut keeps the S0 jaw30/chin_lower bands while the
    # chin tip below h -0.95 stays a full rounded curve; fuller cheek profile at cheek height.
    lower = sstep(0.05, -1.0, h)
    top = sstep(0.55, 1.0, h)
    cheek = math.exp(-((h + 0.25) / 0.30) ** 2)
    jaw = math.exp(-((h + 0.62) / 0.24) ** 2)
    cut = 0.42 * sstep(-0.86, -0.94, h) + 0.16 * sstep(-0.93, -1.0, h)
    return (1.0 - 0.20 * lower) * (1.0 - 0.05 * top) * (1.0 + 0.027 * cheek + 0.010 * jaw) * (1.0 - cut)


def head_depth(h):
    return 1.0 - 0.05 * sstep(-0.05, -1.0, h)


def head_chin_bump(h):
    return sstep(-0.15, -0.58, h) * (1.0 - sstep(-0.80, -1.0, h))


def face_relief(x, z):
    # v4 R4 face sculpt layers: round cheek apple under the eye + separate zygomatic (cheekbone) ridge layer +
    # separate lower-cheek (buccal) layer beside the mouth + under-cheekbone separation groove + round jaw & chin ball.
    # positive = recessed inward, negative = forward.
    ax = abs(x)
    r_eye = 0.0030 * SZ * math.exp(-((ax - EYE_X) / (0.026 * SX)) ** 2 - ((z - EYE_Z) / (0.017 * SZ)) ** 2)
    r_cheek = -0.0062 * SZ * math.exp(-((ax - 0.056 * SX) / (0.040 * SX)) ** 2 - ((z - (EYE_Z - 0.092 * SZ)) / (0.034 * SZ)) ** 2)
    r_cheekbone = -0.0058 * SZ * math.exp(-((ax - 0.100 * SX) / (0.030 * SX)) ** 2 - ((z - (EYE_Z - 0.040 * SZ)) / (0.018 * SZ)) ** 2)
    r_lowcheek = -0.0050 * SZ * math.exp(-((ax - 0.070 * SX) / (0.032 * SX)) ** 2 - ((z - (LIP_Z + 0.058 * SZ)) / (0.026 * SZ)) ** 2)
    r_hollow = 0.0028 * SZ * math.exp(-((ax - 0.114 * SX) / (0.020 * SX)) ** 2 - ((z - (EYE_Z - 0.150 * SZ)) / (0.026 * SZ)) ** 2)
    r_jaw = -0.0040 * SZ * math.exp(-((ax - 0.070 * SX) / (0.028 * SX)) ** 2 - ((z - (CHIN_Z + 0.050 * SZ)) / (0.022 * SZ)) ** 2)
    r_chin = -0.0052 * SZ * math.exp(-(x / (0.030 * SX)) ** 2 - ((z - (CHIN_Z + 0.026 * SZ)) / (0.020 * SZ)) ** 2)
    r_brow = -0.0014 * SZ * math.exp(-((z - (EYE_Z + 0.038 * SZ)) / (0.011 * SZ)) ** 2) * math.exp(-(ax / (0.075 * SX)) ** 4) * (1.0 - math.exp(-(ax / (0.010 * SX)) ** 2))
    r_temple = 0.0016 * SZ * math.exp(-((ax - 0.118 * SX) / (0.022 * SX)) ** 2 - ((z - (EYE_Z + 0.030 * SZ)) / (0.030 * SZ)) ** 2)
    r_mouth_side = -0.0018 * SZ * math.exp(-((ax - 0.058 * SX) / (0.020 * SX)) ** 2 - ((z - (LIP_Z + 0.020 * SZ)) / (0.014 * SZ)) ** 2)
    r_philtrum = 0.0010 * SZ * math.exp(-(x / (0.0065 * SX)) ** 2 - ((z - (LIP_Z + 0.032 * SZ)) / (0.016 * SZ)) ** 2)
    return r_eye + r_cheek + r_cheekbone + r_lowcheek + r_hollow + r_jaw + r_chin + r_brow + r_temple + r_mouth_side + r_philtrum


def nose_sculpt(x, z):
    # v4 R4 integrated nose: continuous rounded dorsum ridge from bridge to tip (stronger bridge), wide round tip
    # ball, fuller alar wings, deeper nostrils + alar crease; midline protrusion kept <= 0.030 m (builder check).
    disp = 0.0
    span = NOSE_BRIDGE_TOP - NOSE_Z
    u = max(0.0, min(1.0, (NOSE_BRIDGE_TOP - z) / span))
    if z <= NOSE_BRIDGE_TOP + 0.014 * SZ:
        top_fade = 1.0 - sstep(NOSE_BRIDGE_TOP - 0.008 * SZ, NOSE_BRIDGE_TOP + 0.010 * SZ, z)
        amp_b = 0.0050 + 0.0110 * u
        wid_b = (0.0100 + 0.0075 * u) * SX
        tip_blend = 1.0 - 0.50 * sstep(NOSE_Z + 0.024 * SZ, NOSE_Z - 0.008 * SZ, z)
        bump_b = 0.0018 * math.exp(-((u - 0.82) / 0.12) ** 2)
        disp += top_fade * tip_blend * (amp_b + 0.0018 * u + bump_b) * math.exp(-(x / wid_b) ** 2)
    disp += 0.0126 * math.exp(-(x / (0.0150 * SX)) ** 2 - ((z - (NOSE_Z + 0.002 * SZ)) / (0.0135 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp += 0.0112 * math.exp(-((x - sx * 0.0176 * SX) / (0.0110 * SX)) ** 2 - ((z - (NOSE_Z - 0.003 * SZ)) / (0.0092 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp -= 0.0028 * math.exp(-((x - sx * 0.0108 * SX) / (0.0034 * SX)) ** 2 - ((z - (NOSE_Z - 0.003 * SZ)) / (0.0080 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp -= 0.0040 * math.exp(-((x - sx * 0.0260 * SX) / (0.0036 * SX)) ** 2 - ((z - (NOSE_Z - 0.009 * SZ)) / (0.0065 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp -= 0.0046 * math.exp(-((x - sx * 0.0068 * SX) / (0.0036 * SX)) ** 2 - ((z - (NOSE_Z - 0.0100 * SZ)) / (0.0038 * SZ)) ** 2)
    disp -= 0.0028 * math.exp(-(x / (0.0066 * SX)) ** 2 - ((z - (NOSE_Z - 0.0122 * SZ)) / (0.0042 * SZ)) ** 2)
    disp -= 0.0020 * math.exp(-(x / (0.0040 * SX)) ** 2 - ((z - (NOSE_Z - 0.020 * SZ)) / (0.0085 * SZ)) ** 2)
    return disp


def head_crown(h):
    return 1.0 - 0.545 * sstep(0.30, 0.95, h)


def head_map_dir(d):
    h = d.z
    taper = head_taper(h)
    hyp = math.sqrt(max(1.0 - h * h, 1e-12))
    k = head_wide(h) / hyp
    x = d.x * HEAD_RX * taper * head_crown(h) * k
    z = head_z(h)
    y = HEAD_C.y + d.y * HEAD_RY * head_depth(h) * k
    front = max(0.0, -d.y)
    y -= 0.012 * (front ** 1.2) * head_chin_bump(h)
    if front > 0.0:
        y += face_relief(x, z) * front
        y -= sstep(0.03, 0.30, front) * nose_sculpt(x, z)
    return (x, y, z)


def head_mesh(name, segments=128, rings=80):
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
    w = head_wide(h)
    A = max(HEAD_RX * taper * head_crown(h) * w, 1e-6)
    dx = x / A
    rem = 1.0 - dx * dx
    if rem <= 1e-6:
        rem = 1e-6
    dy = -math.sqrt(rem)
    y = HEAD_C.y + dy * HEAD_RY * head_depth(h) * w
    y -= 0.012 * ((-dy) ** 1.2) * head_chin_bump(h)
    y += face_relief(x, z) * (-dy)
    y -= sstep(0.03, 0.30, -dy) * nose_sculpt(x, z)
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


# ---- Head (single mesh with v3 contour + integrated nose sculpt) --------------------------------
add_part(head_mesh("head", segments=128, rings=80), "p3_skin_freckled",
         "v3 parametric head 128x72: round cheek/cheekbone/jaw/chin contour sculpt + integrated continuous nose "
         "sculpt (bridge->tip->wings->nostrils); baseColorTexture freckle map via per-part head UV")


# ---- Ears: one curved relief plate per side, embedded in the head side ------------------------
EAR_ROT = math.radians(EAR_ROT_DEG)


def ear_pt3(side, t_off, ly, zz):
    x = side * (EAR_X + t_off * math.cos(EAR_ROT) + ly * math.sin(EAR_ROT))
    y = EAR_Y - t_off * math.sin(EAR_ROT) + ly * math.cos(EAR_ROT)
    return (x, y, zz)


def ear_plate(name, side):
    NR, NS = 9, 30

    def pt(b, a, layer):
        ly = b * math.cos(a) * EAR_W * (1.0 + 0.10 * max(0.0, -math.sin(a)))
        zz = EAR_Z + b * math.sin(a) * EAR_H
        ridge = 0.0062 * math.exp(-((b - 0.80) / 0.17) ** 2)
        ridge += 0.0019 * math.exp(-((b - 0.46) / 0.13) ** 2 - ((a - 2.45) / 0.75) ** 2)
        bowl = -0.0042 * math.exp(-((b - 0.16) / 0.40) ** 2) * (0.55 + 0.45 * math.cos(a - 0.35))
        lobe = 0.0018 * math.exp(-((b - 0.72) / 0.22) ** 2 - ((a + 1.35) / 0.6) ** 2)
        t = 0.0030 + max(0.0, ridge + bowl + lobe) + 0.0008 * (1.0 - b)
        edge = 1.0 - 0.55 * sstep(0.88, 1.0, b)
        if layer > 0:
            return ear_pt3(side, t * edge, ly, zz)
        return ear_pt3(side, -(0.0048 + 0.0016 * (1.0 - b)), ly, zz)

    verts = []
    faces = []

    def add_layer(layer):
        base = len(verts)
        verts.append(pt(0.0, 0.0, layer))
        for r in range(1, NR + 1):
            b = r / float(NR)
            for s in range(NS):
                a = 2.0 * math.pi * s / NS
                verts.append(pt(b, a, layer))
        return base

    out_b = add_layer(1)
    in_b = add_layer(-1)

    def faces_for(base):
        f = []
        for s in range(NS):
            s1 = (s + 1) % NS
            f.append((base, base + 1 + s, base + 1 + s1))
        for r in range(NR - 1):
            row = base + 1 + r * NS
            nxt = row + NS
            for s in range(NS):
                s1 = (s + 1) % NS
                f.append((row + s, nxt + s, nxt + s1, row + s1))
        return f

    fo = faces_for(out_b)
    fi = faces_for(in_b)
    if side < 0:
        fo = [tuple(reversed(t)) for t in fo]
    else:
        fi = [tuple(reversed(t)) for t in fi]
    faces += fo + fi
    orow = out_b + 1 + (NR - 1) * NS
    irow = in_b + 1 + (NR - 1) * NS
    for s in range(NS):
        s1 = (s + 1) % NS
        quad = (orow + s, irow + s, irow + s1, orow + s1)
        if side < 0:
            quad = tuple(reversed(quad))
        faces.append(quad)
    return mesh_object(name, verts, faces)


for side, pname in ((-1.0, "ear_left"), (1.0, "ear_right")):
    add_part(ear_plate(pname, side), "p3_skin",
             "single curved ear relief plate (embedded on head side, helix rim ridge + concha bowl + lobe, "
             "visible from the front, side hair tucked behind)")
for side, sname in ((-1.0, "l"), (1.0, "r")):
    add_part(ellipsoid("stud_" + sname, 0.0055, ear_pt3(side, 0.0108, -0.0055, EAR_Z - 0.0315),
                       segments=12, rings=8), "p3_stud",
             "small round pearl stud sphere on the lower-front ear plate (radii 0.0055, follows the rotated plate)")

# ---- Eyes: embedded round eyes, thin lids, separate iris-inner slot (v3) -----------------------
EYE_EMBED = 0.0046
EYE_INWARD = 0.0020      # R2: whole eye group 2.0 mm toward the nose (keeps IPD/faceW inside the S0 band)
IRIS_SHIFT_X = -0.0046   # R2: iris/pupil stack local x * side (world ~-3.7 mm inward) -> straight gaze, sclera on both sides
for side, sname in ((1.0, "r"), (-1.0, "l")):
    ex = side * (EYE_X - EYE_INWARD)
    py, nrm = head_normal(ex, EYE_Z)
    P = Vector((ex, py, EYE_Z)) - nrm * EYE_EMBED
    q = nrm.to_track_quat("-Y", "Z")
    rot_m = q.to_matrix()
    rot_e = rot_m.to_euler()
    rot_xyz = (rot_e.x, rot_e.y, rot_e.z)

    def eye_center(lc):
        return tuple(P + rot_m @ Vector(lc))

    def eye_layer(part_name, mat_name, radii, local_center, segments, rings, desc):
        obj = ellipsoid(part_name, 1.0, eye_center(local_center), scale=radii, rot=rot_xyz,
                        segments=segments, rings=rings)
        add_part(obj, mat_name, desc)

    ix = IRIS_SHIFT_X * side
    sx_ = 0.0025 * side   # local +X = +world x for both eyes -> side-signed = outward for each eye
    eye_layer("sclera_" + sname, "p3_eye_light", (0.0375, 0.0105, 0.0206), (sx_, 0.0, 0.0), 24, 12,
              "ellipsoid (embedded round clay sclera; R4 slightly taller opening 0.0206 so the iris sits inside white/lids)")
    eye_layer("iris_rim_" + sname, "p3_eye_pupil", (0.0212, 0.0032, 0.0217), (ix, -0.0073, 0.0), 18, 9,
              "ellipsoid (R4 thin limbal rim ring hugging the reduced iris)")
    eye_layer("iris_" + sname, "p3_eye_iris", (0.0190, 0.0034, 0.0211), (ix, -0.0086, 0.0), 16, 9,
              "ellipsoid (R4 iris outer olive green-brown #85803F; narrower horizontally; vertical 0.0211 keeps irisDia/IPD in S0 band)")
    eye_layer("iris_inner_" + sname, "p3_eye_iris_inner", (0.0124, 0.0026, 0.0128), (ix, -0.0100, 0.0), 16, 9,
              "ellipsoid (R4 inner amber #B87F36 disc; smooth texture gradient to the olive outer ring)")
    eye_layer("pupil_" + sname, "p3_eye_pupil", (0.0070, 0.0019, 0.0070), (ix, -0.0114, 0.0), 12, 8,
              "ellipsoid (R4 pupil r 0.0070 m; pupil/iris area ~0.11 in S0 band)")
    eye_layer("eye_hi_" + sname, "p3_eye_light", (0.0018, 0.0008, 0.0020), (ix - 0.0040, -0.0126, 0.0038), 10, 7,
              "ellipsoid (R4 small eye highlight, in front of pupil)")
    eye_layer("upper_lid_" + sname, "p3_skin", (0.0445, 0.0030, 0.0056), (0.0, -0.0016, 0.0196), 20, 9,
              "ellipsoid (R2 thinner smooth upper lid; reduced seam ridge)")
    eye_layer("lower_lid_" + sname, "p3_skin", (0.0395, 0.0024, 0.0034), (0.0, -0.0022, -0.0196), 20, 9,
              "ellipsoid (R2 thinner smooth lower lid; reduced seam ridge)")

# ---- Brows: single arched tapered ribbon per side + mouth line --------------------------------
def brow_centers_v3(side):
    cs = []
    for i in range(15):
        u = i / 14.0
        bx = side * (0.045 + 0.105 * u)                 # S0 brow span 0.045..0.150 m from centre
        bz = EYE_Z + 0.057 + 0.0165 * math.sin(math.pi * (0.06 + 0.88 * u)) - 0.0025 * u
        by = head_surface_y(bx, bz) - 0.0012
        cs.append(Vector((bx, by, bz)))
    return cs


for side, sname in ((1.0, "r"), (-1.0, "l")):
    cs = brow_centers_v3(side)
    wr, tr = [], []
    for i in range(len(cs)):
        u = i / float(len(cs) - 1)
        f = (0.52 + 0.48 * sstep(0.0, 0.20, u)) * (1.0 - 0.60 * sstep(0.55, 1.0, u))
        wr.append(0.0072 * f)
        tr.append(0.0050 * f)
    add_part(ellipse_lock_mesh("brow_" + sname, cs, wr, tr, radial=8, axis_xy=(0.0, 0.035), head_scale=0.55, tail_scale=0.55),
             "p3_feature",
             "v3 R2 single arched tapered brow ribbon (15 centres, stronger arch 0.0165 m peak u~0.56, half-height 0.0072 m mid, rounded inner head + tapered outer tail; clear below hairline)")

# ---- Lips: thinner soft rose lips with subtle smile -------------------------------------------
MOUTH_HALF = 0.0665   # S0 lips width 223/489 = 0.456*faceW ~ 0.139 m
MOUTH_LIFT = 0.0075

# v4 R4 lips (iter2): joined two-volume lip — the upper roll overhangs the fuller lower-lip roll by 0.8 mm and the
# rolls overlap in z by ~6 mm across the whole width, so no skin strip is visible; the overhang casts the boundary
# shadow line (shape shading, no dark tube); corners lifted (smile) and closed by recessed junction rolls.
up_c, up_w, up_t = [], [], []
for i in range(15):
    u = -1.0 + 2.0 * i / 14.0
    a = abs(u)
    sx = u * 0.0615
    sz = LIP_Z + 0.0020 + MOUTH_LIFT * u * u + 0.0030 * (1.0 - u * u) - 0.0011 * (1.0 - u * u) * math.cos(2.0 * math.pi * sx / 0.050)
    up_c.append(Vector((sx, head_surface_y(sx, sz) - 0.0026, sz)))
    f_mid = 1.0 - 0.08 * sstep(0.0, 0.75, a)
    f_corner = 1.0 - 0.78 * sstep(0.50, 1.0, a)
    f_end = 0.74 + 0.26 * (1.0 - sstep(0.0, 0.22, a))
    up_w.append(0.0088 * f_mid * f_corner * f_end)
    up_t.append(0.0076 * f_corner * f_end)
add_part(ellipse_lock_mesh("lip_upper", up_c, up_w, up_t, radial=12, axis_xy=(0.0, 0.0), head_scale=0.50, tail_scale=0.50),
         "p3_lips", "v3 R4 upper lip roll (overhangs lower lip 0.8 mm -> boundary shadow line; z overlap ~6 mm, cupid bow + smile lift 7.5 mm)")
lo_c, lo_w, lo_t = [], [], []
for i in range(15):
    u = -1.0 + 2.0 * i / 14.0
    a = abs(u)
    sx = u * 0.0600
    sz = LIP_Z - 0.0048 + MOUTH_LIFT * u * u - 0.0045 * (1.0 - u * u)
    lo_c.append(Vector((sx, head_surface_y(sx, sz) - 0.0014, sz)))
    f_corner = 1.0 - 0.76 * sstep(0.50, 1.0, a)
    f_end = 0.76 + 0.24 * (1.0 - sstep(0.0, 0.22, a))
    lo_w.append(0.0108 * f_corner * f_end)
    lo_t.append(0.0080 * f_corner * f_end)
add_part(ellipse_lock_mesh("lip_lower", lo_c, lo_w, lo_t, radial=12, axis_xy=(0.0, 0.0), head_scale=0.50, tail_scale=0.50),
         "p3_lips", "v3 R4 fuller lower-lip roll under the upper lip (no skin gap; overlaps upper roll in z the full width)")
for side, sfx in ((1.0, "r"), (-1.0, "l")):
    cz = LIP_Z + 0.0060
    cx = side * 0.0592
    cy = head_surface_y(cx, cz) - 0.0022
    add_part(ellipsoid("lip_corner_" + sfx, 1.0, (cx, cy, cz), scale=(0.0046, 0.0044, 0.0052), segments=12, rings=8),
             "p3_lips", "v3 R4 recessed corner junction roll (closes the lifted smile corner behind the lip fronts; no bead)")

# ---- Neck: normal length, trapezius flare into the crew band -----------------------------------
NECK_PROFILE = [
    (0.1120, 0.418),
    (0.1030, 0.444),
    (0.0910, 0.470),
    (0.0800, 0.496),
    (0.0700, 0.522),
    (0.0620, 0.548),
    (0.0572, 0.566),
    (0.0565, 0.590),
    (0.0575, 0.630),
    (0.0610, 0.680),
    (0.0652, 0.730),
]
add_part(lathe("neck", NECK_PROFILE, 28, scale=(1.0, 0.94, 1.0), location=(0.0, 0.005, 0.0)),
         "p3_skin", "v3 R4 neck lathe 28 seg: wider neck base (r 0.112 @ z 0.418) narrowing to 0.0572 @ 0.566; "
         "gate neck_len 0.158 m = 0.404*faceH (collar top 0.4890), mid width ~0.114 m")

# ---- v3 top: sloping shoulders, soft bust, merged sleeves, thicker crew knit band --------------
COAT_PROFILE = [
    (0.236, 0.000), (0.244, 0.028), (0.248, 0.066), (0.248, 0.108), (0.245, 0.150), (0.240, 0.192),
    (0.235, 0.235), (0.229, 0.275), (0.223, 0.310), (0.217, 0.342), (0.211, 0.372), (0.204, 0.399),
    (0.194, 0.423), (0.181, 0.444), (0.164, 0.461), (0.143, 0.475), (0.121, 0.484), (0.100, 0.484),
    (0.078, 0.487),
]
COAT_SY = 0.64
ARM_PROFILE = [
    (0.286, 0.0, 0.062, 0.000), (0.290, 0.0, 0.074, 0.045), (0.291, 0.0, 0.080, 0.115),
    (0.289, 0.0, 0.082, 0.190), (0.284, 0.0, 0.081, 0.260), (0.272, 0.0, 0.074, 0.320),
    (0.254, 0.0, 0.065, 0.365), (0.234, 0.0, 0.058, 0.405), (0.212, 0.0, 0.050, 0.440),
    (0.180, 0.0, 0.040, 0.462), (0.150, 0.0, 0.026, 0.478), (0.124, 0.0, 0.010, 0.486),
]


def top_body_mesh(name, profile, segments=48):
    # v3 crew-neck top torso: elliptical section loft + shaped slope to the neckline + soft front bust
    verts = []
    faces = []
    n = len(profile)
    for (rx, z) in profile:
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            x = rx * math.cos(th)
            y = rx * COAT_SY * math.sin(th)
            front = max(0.0, -math.sin(th))
            if front > 0.0:
                bust = 0.020 * math.exp(-((abs(x) - 0.086) / 0.055) ** 2 - ((z - 0.250) / 0.070) ** 2)
                y -= bust * (front ** 1.2)
            verts.append((x, y, z))
    for i in range(n - 1):
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((i * segments + s, i * segments + s1, (i + 1) * segments + s1, (i + 1) * segments + s))
    bot = len(verts)
    verts.append((0.0, 0.0, profile[0][1]))
    top = len(verts)
    verts.append((0.0, 0.0, profile[-1][1]))
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot, s1, s))
        faces.append((top, (n - 1) * segments + s, (n - 1) * segments + s1))
    return mesh_object(name, verts, faces)


def arm_mesh(name, side, profile, segments=24):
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


add_part(top_body_mesh("coat_body", COAT_PROFILE, 48), "p3_coat",
         "v3 top body 48 seg: sloping shoulders (profile z 0..0.480 narrowing to neckline r 0.078), soft bust "
         "bump 0.020 m at |x|~0.086 z~0.250, no dome sphere")
add_part(arm_mesh("coat_arm_r", 1.0, ARM_PROFILE, 24), "p3_coat",
         "v3 sleeve loft: top pulled inward along the shoulder slope (18-23 mm overlap into body, no separate blob)")
add_part(arm_mesh("coat_arm_l", -1.0, ARM_PROFILE, 24), "p3_coat", "v3 sleeve loft (left, mirrored)")
add_part(torus("crew_collar", 0.0940, 0.0175, (0.0, -0.002, 0.4715), scale=(1.0, 0.94, 1.0),
               rot=(0.0, 0.0, 0.0), seg_major=36, seg_min=12),
         "p3_knit", "v3 R4 thicker crew-neck knit band (torus major 0.094, minor 0.0175, top z 0.4890 = S0 neck gate floor limit 0.4905; visible neck 0.158 m = 0.404*faceH; band thicker instead of higher)")

# ---- Hair v3: centre part cap + inner under-layer + swept tapered locks (own prim) + fine strands ---
HAIR_C = Vector((HEAD_C.x, HEAD_C.y + 0.004, HEAD_C.z + 0.006))
HAIR_RX = HEAD_RX * 1.055
HAIR_RY = HEAD_RY * 1.055
HAIR_RZ = HEAD_RZ * 1.045
PART_AZ = -90.0   # S0 centre part at the front (az 0=+X, 90=+Y back, -90=-Y front)
HAIRLINE = [
    (-180.0, 88.0), (-170.0, 84.0), (-155.0, 72.0), (-145.0, 64.0), (-135.0, 56.0), (-125.0, 48.0),
    (-115.0, 42.0), (-105.0, 36.0), (-95.0, 34.0), (-90.0, 34.0), (-85.0, 34.0), (-75.0, 36.0),
    (-65.0, 42.0), (-55.0, 48.0), (-45.0, 56.0), (-35.0, 64.0), (-25.0, 72.0), (-10.0, 84.0),
    (0.0, 88.0), (10.0, 92.0), (35.0, 96.0), (60.0, 96.0), (80.0, 92.0), (90.0, 90.0),
    (100.0, 92.0), (120.0, 96.0), (145.0, 96.0), (170.0, 92.0), (180.0, 88.0),
]


def hairline_pol(az_deg):
    a = ((az_deg + 180.0) % 360.0) - 180.0
    A = HAIRLINE
    for i in range(len(A) - 1):
        a0, p0 = A[i]
        a1, p1 = A[i + 1]
        if a0 <= a <= a1:
            t = (a - a0) / (a1 - a0)
            t = t * t * (3.0 - 2.0 * t)
            return p0 + (p1 - p0) * t
    return A[-1][1]


def hair_cap_dir(az_deg, pol_deg):
    a = math.radians(az_deg)
    t = math.radians(pol_deg)
    d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    p = HAIR_C + Vector((HAIR_RX * d.x, HAIR_RY * d.y, HAIR_RZ * d.z))
    nrm = Vector((d.x / HAIR_RX, d.y / HAIR_RY, d.z / HAIR_RZ)).normalized()
    return p, nrm


def hair_cap_off(az_deg, pol_deg):
    # v3 R2 centre-part cap: narrow soft part groove (width 3.2 deg, depth 0.0030) + raised cover lid around the
    # part (cap overlaps the gap so no scalp shows), two side volume lobes, flow grooves.
    da = ((az_deg - PART_AZ + 180.0) % 360.0) - 180.0
    db = ((az_deg - (PART_AZ + 180.0) + 180.0) % 360.0) - 180.0
    part_f = -0.0024 * math.exp(-(da / 2.4) ** 2) * sstep(3.0, 10.0, pol_deg) * (1.0 - sstep(26.0, 33.5, pol_deg))
    part_b = -0.0024 * math.exp(-(db / 4.0) ** 2) * sstep(3.0, 12.0, pol_deg) * (1.0 - sstep(66.0, 88.0, pol_deg))
    cover = 0.0032 * math.exp(-(da / 13.0) ** 2) * sstep(6.0, 22.0, pol_deg) * (1.0 - sstep(26.0, 33.5, pol_deg))
    vol = 0.0054 * (math.sin(math.radians(da)) ** 2) * sstep(8.0, 30.0, pol_deg) * (1.0 - sstep(75.0, 110.0, pol_deg))
    g = math.radians(az_deg - PART_AZ)
    g_s = math.sin(3.0 * g) * 0.6
    grooves = (0.0018 * math.cos(12.0 * (g + 0.20 * g_s)) + 0.0007 * math.cos(25.0 * (g + 0.15 * g_s) + 1.1)) * sstep(4.0, 16.0, pol_deg) * (1.0 - 0.45 * sstep(70.0, 110.0, pol_deg))
    return 0.0080 + part_f + part_b + cover + vol + grooves


def hair_cap_mesh(name, segments=112, rings=26):
    verts = []
    faces = []
    p0, n0 = hair_cap_dir(0.0, 0.0)
    verts.append(tuple(p0 + n0 * 0.0090))
    for r in range(1, rings + 1):
        fr = r / float(rings)
        for s in range(segments):
            az = 360.0 * s / segments - 180.0
            pol = fr * hairline_pol(az)
            p, nrm = hair_cap_dir(az, pol)
            verts.append(tuple(p + nrm * hair_cap_off(az, pol)))
    rim_start = len(verts)
    for s in range(segments):
        az = 360.0 * s / segments - 180.0
        pol = hairline_pol(az) + 2.0
        p, nrm = hair_cap_dir(az, pol)
        verts.append(tuple(p + nrm * (-0.004)))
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


LOCK_ENVELOPE = [
    (1.075, 0.170), (1.000, 0.190), (0.900, 0.200), (0.780, 0.196), (0.660, 0.190),
    (0.550, 0.182), (0.440, 0.172), (0.360, 0.155), (0.280, 0.132), (0.235, 0.115),
]


def lock_env_r(z):
    P = LOCK_ENVELOPE
    if z >= P[0][0]:
        return P[0][1]
    if z <= P[-1][0]:
        return P[-1][1]
    for i in range(len(P) - 1):
        z0, r0 = P[i]
        z1, r1 = P[i + 1]
        if z0 >= z >= z1:
            u = (z0 - z) / (z0 - z1)
            return r0 + (r1 - r0) * u
    return P[-1][1]


def lock_root_scale(phi_deg, z_top):
    f = math.sqrt(max(0.0, 1.0 - ((z_top - HAIR_C.z) / HAIR_RZ) ** 2))
    a = math.radians(phi_deg)
    rc = math.sqrt((HAIR_RX * f * math.cos(a)) ** 2 + (HAIR_RY * f * math.sin(a)) ** 2) + 0.0065
    return min(0.98, (rc * 0.96) / lock_env_r(z_top))


def hair_under_pt(az_deg, t, layer=1):
    a = math.radians(az_deg)
    pol = hairline_pol(az_deg)
    p0, n0 = hair_cap_dir(az_deg, pol)
    r_top = math.hypot(p0.x, p0.y - HAIR_BODY_CY)
    z_top = p0.z - 0.006
    side_f = abs(math.cos(a))
    z_end = 0.425 + 0.030 * math.sin(math.radians(az_deg * 2.1 + 12.0)) + 0.018 * side_f
    z = z_top + (z_end - z_top) * t
    ph = math.radians(az_deg) * 1.3 + 0.4
    wave = 0.014 * math.sin(2.0 * math.pi * 1.6 * t + ph) * sstep(0.05, 0.22, t)
    groove = 0.0022 * math.cos(18.0 * a + 0.5 * ph) * sstep(0.06, 0.2, t)
    R = lock_env_r(z) * 0.86 + wave + groove
    thick = 0.0125 * (1.0 - 0.55 * t) + 0.0045
    Rl = R + layer * 0.5 * thick
    return (Rl * math.cos(a), HAIR_BODY_CY + Rl * math.sin(a), z)


def _hair_sheet(grid_pts, n_rows, n_cols):
    verts = []

    def add_layer(li):
        base = len(verts)
        for r in range(n_rows):
            for c in range(n_cols):
                verts.append(grid_pts[r][c][li])
        return base

    ob = add_layer(0)
    ib = add_layer(1)
    faces = []

    def idx(base, r, c):
        return base + r * n_cols + c

    for r in range(n_rows - 1):
        for c in range(n_cols - 1):
            a = idx(ob, r, c); b = idx(ob, r, c + 1); cc = idx(ob, r + 1, c + 1); d = idx(ob, r + 1, c)
            faces.append((a, d, cc, b))
            a2 = idx(ib, r, c); b2 = idx(ib, r, c + 1); c2 = idx(ib, r + 1, c + 1); d2 = idx(ib, r + 1, c)
            faces.append((a2, b2, c2, d2))
    for c in range(n_cols - 1):
        o0 = idx(ob, n_rows - 1, c); o1 = idx(ob, n_rows - 1, c + 1); i0 = idx(ib, n_rows - 1, c); i1 = idx(ib, n_rows - 1, c + 1)
        faces.append((o0, i0, i1, o1))
        t0 = idx(ob, 0, c); t1 = idx(ob, 0, c + 1); u0 = idx(ib, 0, c); u1 = idx(ib, 0, c + 1)
        faces.append((t0, t1, u1, u0))
    for r in range(n_rows - 1):
        o0 = idx(ob, r, 0); o1 = idx(ob, r + 1, 0); i0 = idx(ib, r, 0); i1 = idx(ib, r + 1, 0)
        faces.append((o0, o1, i1, i0))
        o0 = idx(ob, r, n_cols - 1); o1 = idx(ob, r + 1, n_cols - 1); i0 = idx(ib, r, n_cols - 1); i1 = idx(ib, r + 1, n_cols - 1)
        faces.append((o0, i0, i1, o1))
    return verts, faces


def hair_under_mesh(name, n_az=40, n_t=16, az_lo=16.0, az_hi=164.0):
    grid = []
    for it in range(n_t + 1):
        t = it / float(n_t)
        row = []
        for ia in range(n_az + 1):
            az = az_lo + (az_hi - az_lo) * ia / float(n_az)
            row.append((hair_under_pt(az, t, 1), hair_under_pt(az, t, -1)))
        grid.append(row)
    verts, faces = _hair_sheet(grid, n_t + 1, n_az + 1)
    return mesh_object(name, verts, faces)


LOCK_END_FACTORS = []


def ring_lock_center(phi_deg, z_top, z_end, wave_r, cycles, phase, swirl, lateral, t):
    z = z_top + (z_end - z_top) * t
    tuck = lock_root_scale(phi_deg, z_top)
    R = lock_env_r(z) * (tuck + (1.0 - tuck) * sstep(0.0, 0.16, t))
    R += wave_r * math.sin(2.0 * math.pi * cycles * t + phase) * sstep(0.10, 0.28, t)
    ph = math.radians(phi_deg + swirl * t)
    x = R * math.cos(ph)
    y = HAIR_BODY_CY + R * math.sin(ph)
    tw = lateral * math.sin(2.0 * math.pi * cycles * t + phase * 1.7 + 0.9) * sstep(0.15, 0.35, t)
    x += -math.sin(ph) * tw
    y += math.cos(ph) * tw
    return Vector((x, y, z)), ph


def lock_radius(r0, end_r, root, t):
    grow = root + (1.0 - root) * sstep(0.0, 0.20, t)
    shrink = sstep(0.45, 0.97, t)
    return r0 * grow * (1.0 + (end_r - 1.0) * shrink)


def ring_lock(name, phi_deg, z_top, z_end, r0, end_r=0.40, wave_r=0.020, cycles=2.25, phase=0.0,
              swirl=0.0, lateral=0.016, n=44, radial=10, root=0.70):
    # v3 R2 round-section wavy lock tube (wr == tr -> circular section; radial + lateral sinusoidal wave offsets;
    # root buried inside the cap for overlap; tapered tip).
    centers = []
    rr = []
    for i in range(n):
        t = i / float(n - 1)
        c, ph = ring_lock_center(phi_deg, z_top, z_end, wave_r, cycles, phase, swirl, lateral, t)
        centers.append(c)
        rr.append(lock_radius(r0, end_r, root, t))
    return ellipse_lock_mesh(name, centers, rr, rr, radial=radial, axis_xy=(0.0, HAIR_BODY_CY), head_scale=0.55, tail_scale=0.55)


def face_lock(name, way_xyz_list, r0, end_r=0.40, wave_x=0.011, wave_y=0.006, cycles=2.0, phase=0.0,
              root=0.62, radial=10, samples_per_seg=4):
    # v3 R2 round-section face-frame lock tube: explicit waypoints + lateral (x) / radial (y) wave offsets; root
    # under the cap, shoulder-front fall, tapered tip.
    smp = catmull_rom([Vector(p) for p in way_xyz_list], samples_per_seg)
    n = len(smp)
    centers = []
    rr = []
    for i in range(n):
        t = i / float(n - 1)
        p = smp[i]
        env = sstep(0.12, 0.34, t)
        wx = wave_x * math.sin(2.0 * math.pi * cycles * t + phase) * env
        wy = wave_y * math.sin(2.0 * math.pi * cycles * t + phase * 1.3 + 0.7) * env
        centers.append(Vector((p.x + wx, p.y + wy, p.z)))
        rr.append(lock_radius(r0, end_r, root, t))
    return ellipse_lock_mesh(name, centers, rr, rr, radial=radial, axis_xy=(0.0, HAIR_BODY_CY), head_scale=0.55, tail_scale=0.55)


add_part(hair_cap_mesh("hair_cap"), "p3_hair",
         "v3 R2 scalp cap (112x26): narrow centre part groove (3.2 deg, 3.0 mm) with raised cover lid, side volume lobes, flow grooves, flat wide front hairline")
add_part(hair_under_mesh("hair_under"), "p3_hair",
         "v3 inner under-layer sheet (sides+back az 16..164, z hairline -> ~0.42, 0.86x lock envelope) as volume backing under the locks")

RING_LOCKS = [
    ("lock_ring_16", 16.0, 0.975, 0.335, 0.034, 0.46, 0.026, 2.50, 0.3, 4.0),
    ("lock_ring_40", 40.0, 0.950, 0.255, 0.037, 0.48, 0.030, 2.75, 1.1, 6.0),
    ("lock_ring_64", 64.0, 0.940, 0.238, 0.037, 0.48, 0.028, 2.50, 2.1, 5.0),
    ("lock_ring_86", 86.0, 0.935, 0.268, 0.034, 0.46, 0.025, 2.25, 0.8, -3.0),
    ("lock_ring_164", 164.0, 0.975, 0.335, 0.034, 0.46, 0.026, 2.50, 0.3, -4.0),
    ("lock_ring_140", 140.0, 0.950, 0.255, 0.037, 0.48, 0.030, 2.75, 1.1, -6.0),
    ("lock_ring_116", 116.0, 0.940, 0.238, 0.037, 0.48, 0.028, 2.50, 2.1, -5.0),
    ("lock_ring_94", 94.0, 0.935, 0.268, 0.034, 0.46, 0.025, 2.25, 0.8, 3.0),
]
for (nm, phi, zt, ze, r0, er, wr, cyc, ph, sw) in RING_LOCKS:
    add_part(ring_lock(nm, phi, zt, ze, r0, end_r=er, wave_r=wr, cycles=cyc, phase=ph, swirl=sw, lateral=0.022, n=48, radial=10),
             "p3_hair_lock",
             "v4 R4 thick round-section S-wave lock tube layer1 (phi %.0f deg, z %.3f->%.3f, radius %.3f->x%.2f, radial wave %.3f m + lateral 0.022 m, %.2f cycles)" % (phi, zt, ze, r0, er, wr, cyc))
    LOCK_END_FACTORS.append(er)

MID_LOCKS = [
    ("lock_mid_28", 28.0, 0.975, 0.500, 0.028, 0.50, 0.024, 2.25, 0.9, 2.5),
    ("lock_mid_76", 76.0, 0.960, 0.470, 0.028, 0.50, 0.024, 2.25, 2.0, -2.0),
    ("lock_mid_88", 88.0, 0.955, 0.530, 0.027, 0.50, 0.022, 2.00, 1.2, 3.0),
    ("lock_mid_152", 152.0, 0.975, 0.500, 0.028, 0.50, 0.024, 2.25, 0.9, -2.5),
    ("lock_mid_104", 104.0, 0.960, 0.470, 0.028, 0.50, 0.024, 2.25, 2.0, 2.0),
    ("lock_mid_92", 92.0, 0.955, 0.530, 0.027, 0.50, 0.022, 2.00, 2.6, -3.0),
]
for (nm, phi, zt, ze, r0, er, wr, cyc, ph, sw) in MID_LOCKS:
    add_part(ring_lock(nm, phi, zt, ze, r0, end_r=er, wave_r=wr, cycles=cyc, phase=ph, swirl=sw, lateral=0.018, n=44, radial=10, root=0.68),
             "p3_hair_lock",
             "v4 R4 thick round-section S-wave lock tube layer2 (phi %.0f deg, z %.3f->%.3f, radius %.3f->x%.2f, radial wave %.3f m + lateral 0.018 m)" % (phi, zt, ze, r0, er, wr))
    LOCK_END_FACTORS.append(er)

FACE_LOCK_WAYS = {
    "face1": (
        ((0.006, -0.098, 1.050), (0.048, -0.140, 1.030), (0.102, -0.150, 1.004), (0.146, -0.126, 0.992),
         (0.160, -0.086, 0.966), (0.176, -0.048, 0.928), (0.188, 0.030, 0.868), (0.188, 0.064, 0.780),
         (0.178, 0.022, 0.668), (0.160, -0.052, 0.562), (0.150, -0.100, 0.470), (0.146, -0.122, 0.390),
         (0.140, -0.148, 0.285)),
        0.032, 0.50, 0.013, 0.009, 2.25, 0.5,
    ),
    "face2": (
        ((0.002, -0.096, 1.048), (0.044, -0.138, 1.026), (0.096, -0.146, 0.998), (0.142, -0.124, 0.988),
         (0.166, -0.084, 0.958), (0.180, -0.048, 0.920), (0.190, -0.008, 0.880), (0.196, 0.040, 0.805),
         (0.170, 0.030, 0.730), (0.130, -0.008, 0.655), (0.092, -0.036, 0.602), (0.074, -0.054, 0.558),
         (0.070, -0.074, 0.512), (0.072, -0.110, 0.468), (0.076, -0.142, 0.420), (0.082, -0.150, 0.365)),
        0.029, 0.50, 0.010, 0.008, 2.00, 1.6,
    ),
    "face3": (
        ((0.010, -0.098, 1.049), (0.060, -0.140, 1.022), (0.120, -0.146, 0.986), (0.162, -0.116, 0.972),
         (0.190, -0.066, 0.938), (0.192, 0.010, 0.872), (0.186, 0.050, 0.790), (0.176, 0.020, 0.690),
         (0.162, -0.040, 0.600), (0.150, -0.080, 0.520), (0.146, -0.108, 0.450), (0.146, -0.124, 0.385),
         (0.142, -0.140, 0.310)),
        0.030, 0.50, 0.012, 0.008, 2.00, 2.6,
    ),
}
for side, sfx in ((1.0, "r"), (-1.0, "l")):
    for key in ("face1", "face2", "face3"):
        base_pts, r0, er, wx, wy, cyc, ph = FACE_LOCK_WAYS[key]
        pts = [(side * x, y, z) for (x, y, z) in base_pts]
        add_part(face_lock("lock_%s_%s" % (key, sfx), pts, r0, end_r=er, wave_x=wx, wave_y=wy, cycles=cyc, phase=ph * side, root=0.72, radial=10, samples_per_seg=4),
                 "p3_hair_lock",
                 "v4 R4 thick round-section face-frame lock cell %s (%s): continuous root->shoulder-front, chunky S-wave, end x%.2f" % (key, sfx, er))
        LOCK_END_FACTORS.append(er)

# thin fine strands lie ON the ring lock surfaces (same waves + radius offset); no flyaway antennae
for k in range(len(RING_LOCKS)):
    nm, phi, zt, ze, r0, er, wr, cyc, ph, sw = RING_LOCKS[k]
    pts = []
    for j in range(9):
        t = 0.18 + 0.66 * j / 8.0
        c, phrad = ring_lock_center(phi, zt, ze, wr, cyc, ph, sw, 0.022, t)
        off = lock_radius(r0, er, 0.70, t) + 0.0016
        pts.append(Vector((c.x + math.cos(phrad) * off, c.y + math.sin(phrad) * off, c.z)))
    add_part(swept_tube("hair_fine_%02d" % k, pts, 0.0016, radial=5, samples_per_seg=3, end_radius=0.0012),
             "p3_hair_fine", "v3 R3 thin strand hugging a ring lock surface (same waves, radius +0.0016 m; no flyaway)")

# ---- Deterministic manual merge (v3: 17 material slots; per-face part record for UV remap) ----
mats = [SLOT_MATS[nm] for nm in PRIM_ORDER]
prim_index = {nm: i for i, nm in enumerate(PRIM_ORDER)}
all_verts = []
all_faces = []
all_mat_ids = []
all_face_part = []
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
        all_face_part.append(part["name"])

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

for poly in merged_mesh.polygons:
    poly.use_smooth = True

bmin = [min(v[i] for v in all_verts) for i in range(3)]
bmax = [max(v[i] for v in all_verts) for i in range(3)]
bspan = [max(bmax[i] - bmin[i], 1e-9) for i in range(3)]

# v3 per-part UV: head = master-pixel front planar (freckle map), iris outer/inner = local radial disc (iris map),
# every other part = dominant face-normal axis planar projection into [0.02, 0.98] (shared normal maps).
uv_layer = merged_mesh.uv_layers.new(name="UVMap")
uv_head_count = 0


def _uv_head(co):
    if co.y < -0.015:
        px = FACE_CENTER_PX_X + co.x * FACE_PX_PER_M_X
        py = CHIN_PX_Y - (co.z - CHIN_Z) * FACE_PX_PER_M_Y
        return (min(0.999, max(0.001, px / MASTER_W)), min(0.999, max(0.001, 1.0 - py / MASTER_H)))
    return (0.03, 0.03)


def _uv_iris(co, radius, cx0):
    u = 0.5 + (co.x - cx0) / (2.0 * radius)
    v = 0.5 + (co.z - EYE_Z) / (2.0 * radius)
    return (min(0.999, max(0.001, u)), min(0.999, max(0.001, v)))


for pi, poly in enumerate(merged_mesh.polygons):
    pname = all_face_part[pi]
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
        if pname == "head":
            uv = _uv_head(co)
            if uv[0] != 0.03:
                uv_head_count += 1
        elif pname.startswith("iris_") and not pname.startswith("iris_rim_"):
            rad = 0.0140 if pname.startswith("iris_inner_") else 0.0218
            side = 1.0 if pname.endswith("_r") else -1.0
            uv = _uv_iris(co, rad, side * EYE_X)
        else:
            u = 0.02 + 0.96 * ((co[ia] - amin) / sa)
            v = 0.02 + 0.96 * ((co[ib] - bmin2) / sb)
            uv = (min(0.98, max(0.02, u)), min(0.98, max(0.02, v)))
        uv_layer.data[li].uv = uv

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
shutil.rmtree(tmpdir, ignore_errors=True)

# Post-export deterministic JSON patch: dedup texture entries by (source, sampler); set baseColorFactor on the
# 3 baseColorTexture slots (Blender omits the factor when an image drives Base Color); keep head normal scale.
def _rewrite_glb(doc, raw_bytes):
    jbytes = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    pad = (4 - (len(jbytes) % 4)) % 4
    jbytes += b" " * pad
    old_jlen = struct.unpack_from("<I", raw_bytes, 12)[0]
    bin_tail = raw_bytes[20 + old_jlen:]
    total = 12 + 8 + len(jbytes) + len(bin_tail)
    out = struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes + bin_tail
    with open(glb_path, "wb") as f:
        f.write(out)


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
_patched_base = 0
for _m in _doc.get("materials", []):
    _nm = _m.get("name")
    for _pn, _sn, _bk in PRIM_SPECS:
        if _sn == _nm and P3_BASE[_bk][3] is not None:
            _rgba = hex_to_linear_rgba(P3_BASE[_bk][0])
            _pbr = _m.setdefault("pbrMetallicRoughness", {})
            _pbr["baseColorFactor"] = [round(_rgba[0], 8), round(_rgba[1], 8), round(_rgba[2], 8), 1.0]
            _patched_base += 1
if HEAD_NORMAL_STRENGTH != 1.0:
    for _m in _doc.get("materials", []):
        if _m.get("name") == "clay_p3_head" and isinstance(_m.get("normalTexture"), dict):
            _cur = float(_m["normalTexture"].get("scale", 1.0))
            if abs(_cur - HEAD_NORMAL_STRENGTH) > 1e-6:
                _m["normalTexture"]["scale"] = HEAD_NORMAL_STRENGTH
_rewrite_glb(_doc, _raw_export)
print("CLAY_P3_V3_POSTEXPORT texture_dedup=%d->%d baseColorFactor_patched=%d" % (len(_texs), len(_doc["textures"]), _patched_base))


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
    problems.append("extensions present: %s / %s" % (ext_used, ext_req))
checks["no_root_extensions"] = "extensions" not in doc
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
buffer_ok = (len(buffers) == 1 and isinstance(buffers[0], dict) and "uri" not in buffers[0]
             and buffers[0].get("byteLength") == bin_chunk_len)
checks["single_buffer_embedded"] = buffer_ok
if not buffer_ok:
    problems.append("buffer contract failed")

images = doc.get("images", [])
buffer_views = doc.get("bufferViews", [])
EXPECTED_IMG = {"clay_normal": 1024, "fiber_normal": 1024, "freckle": FRECKLE_TEX_SIZE, "iris": IRIS_TEX_SIZE}
img_names = []
img_decoded = []
img_sizes = {}
img_ok = len(images) == EXPECTED_IMAGES
img_bytes_by_name = {}
for i, im in enumerate(images):
    if not isinstance(im, dict) or "uri" in im or im.get("mimeType") != "image/png" or "bufferView" not in im:
        img_ok = False
        problems.append("image %d must be embedded png bufferView without uri" % i)
        img_names.append("")
        img_decoded.append(0)
        continue
    bv = buffer_views[im["bufferView"]]
    off = bv.get("byteOffset", 0)
    ln = bv.get("byteLength", 0)
    data = bin_data[off:off + ln]
    nm = str(im.get("name", "")).replace(".png", "").split("/")[-1].lower()
    img_names.append(nm)
    img_bytes_by_name[nm] = data
    try:
        w, h, ct, ch = png_info(data)
        img_sizes[nm] = [w, h]
        if w > TEXTURE_MAX_SIZE or h > TEXTURE_MAX_SIZE:
            img_ok = False
            problems.append("image %d size %dx%d exceeds %d" % (i, w, h, TEXTURE_MAX_SIZE))
        if EXPECTED_IMG.get(nm) and w != EXPECTED_IMG[nm]:
            img_ok = False
            problems.append("image %s size %dx%d != %d" % (nm, w, h, EXPECTED_IMG[nm]))
        img_decoded.append(w * h * 4)
    except Exception as exc:
        img_ok = False
        problems.append("image %d PNG header failed: %s" % (i, exc))
        img_decoded.append(0)
if set(img_names) != set(EXPECTED_IMG.keys()):
    img_ok = False
    problems.append("embedded image names %s != %s" % (img_names, sorted(EXPECTED_IMG.keys())))
if sum(img_decoded) != 3 * 4 * 1024 * 1024 + 4 * 512 * 512:
    img_ok = False
    problems.append("decoded RGBA image bytes %s unexpected" % img_decoded)
checks["images_four_embedded_png"] = img_ok
textures = doc.get("textures", [])
texs_ok = len(textures) == 4
for t in textures:
    if not isinstance(t, dict) or not (0 <= int(t.get("source", -1)) < len(images)):
        texs_ok = False
if len({int(t.get("source", -1)) for t in textures if isinstance(t, dict)}) != 4:
    texs_ok = False
samplers = doc.get("samplers", [])
if len(samplers) > 4:
    texs_ok = False
checks["textures_four"] = texs_ok
if not texs_ok:
    problems.append("textures contract failed: textures=%d samplers=%d" % (len(textures), len(samplers)))
checks["no_skins_anims"] = len(doc.get("skins", [])) == 0 and len(doc.get("animations", [])) == 0
checks["no_cameras"] = len(doc.get("cameras", [])) == 0


def find_key(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(find_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(find_key(v, key) for v in obj)
    return False


checks["no_external_uris"] = not find_key(doc, "uri")

meshes = doc.get("meshes", [])
nodes = doc.get("nodes", [])
prims = [p for m in meshes for p in m.get("primitives", [])]
triangles = 0
attr_ok = True
mode_ok = True
index_ok = True
uv_attr_ok = True
for i, p in enumerate(prims):
    if p.get("mode", 4) != 4:
        mode_ok = False
    attrs = p.get("attributes", {})
    for need in ("POSITION", "NORMAL", "TEXCOORD_0"):
        if need not in attrs:
            attr_ok = False
    if "TEXCOORD_0" not in attrs:
        uv_attr_ok = False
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
checks["single_mesh_named_p3"] = (
    len(meshes) == 1 and meshes[0].get("name") == MESH_NAME and len(nodes) == 1 and nodes[0].get("name") == MESH_NAME
)
if not checks["single_mesh_named_p3"]:
    problems.append("expected single node/mesh %s, got meshes=%s nodes=%s" % (
        MESH_NAME, [m.get("name") for m in meshes], [n.get("name") for n in nodes]))
verts = sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims) if attr_ok else 0
mat_docs = doc.get("materials", [])
slot_to_prim = {PRIM_SLOT[nm]: nm for nm in PRIM_ORDER}
prim_meta = []
prim_ok = len(prims) == EXPECTED_PRIMS and len(mat_docs) == EXPECTED_PRIMS
for _gi, _p in enumerate(prims):
    _mname = mat_docs[_p.get("material", -1)].get("name") if 0 <= _p.get("material", -1) < len(mat_docs) else None
    _tc = doc["accessors"][_p["indices"]].get("count", 0) // 3 if "indices" in _p else 0
    _pname = slot_to_prim.get(_mname, "?")
    prim_meta.append({"name": _pname, "index": _gi, "material": _mname, "triangles": _tc})
    if _gi >= len(PRIM_ORDER) or _pname != PRIM_ORDER[_gi] or _mname != PRIM_SLOT.get(_pname) \
            or _tc != prim_part_tris[_gi]:
        prim_ok = False
        problems.append("prim mismatch at %d: %s/%s/%d" % (_gi, _pname, _mname, _tc))
if sum(pr["triangles"] for pr in prim_meta) != triangles:
    prim_ok = False
    problems.append("prim triangle sum != total triangles")
checks["prims_contract_ok"] = prim_ok

palette_ok = True
mat_names_out = [m.get("name") for m in mat_docs]
if set(mat_names_out) != set(SLOT_BASE.keys()) or len(mat_names_out) != len(SLOT_BASE):
    palette_ok = False
    problems.append("material names mismatch: %s" % mat_names_out)
for m in mat_docs:
    name = m.get("name")
    if name not in SLOT_BASE:
        continue
    base_name = SLOT_BASE[name]
    pbr = m.get("pbrMetallicRoughness", {})
    exp = hex_to_linear_rgba(P3_BASE[base_name][0])[:3]
    got = pbr.get("baseColorFactor", [1, 1, 1, 1])[:3]
    if any(abs(got[i] - exp[i]) > 0.002 for i in range(3)):
        palette_ok = False
        problems.append("baseColorFactor mismatch for %s" % name)
    rough = pbr.get("roughnessFactor", 1.0)
    if abs(rough - P3_BASE[base_name][1]) > 1e-4:
        palette_ok = False
        problems.append("roughness mismatch for %s: %s" % (name, rough))
    if abs(pbr.get("metallicFactor", 1.0)) > 1e-6:
        palette_ok = False
        problems.append("metallic non-zero for %s" % name)
    if "metallicRoughnessTexture" in pbr or "occlusionTexture" in m or "emissiveTexture" in m:
        palette_ok = False
        problems.append("forbidden texture slot on %s" % name)
    if ("baseColorTexture" in pbr) != (P3_BASE[base_name][3] is not None):
        palette_ok = False
        problems.append("baseColorTexture presence mismatch on %s" % name)


def _srgb8_hex(lin):
    s = 12.92 * lin if lin <= 0.0031308 else 1.055 * (max(lin, 0.0) ** (1.0 / 2.4)) - 0.055
    return max(0, min(255, int(round(s * 255.0))))


_color_mismatch = 0
_color_measured = {}
for m in mat_docs:
    name = m.get("name")
    if name not in SLOT_BASE:
        continue
    base_name = SLOT_BASE[name]
    got = m.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])[:3]
    got_hex = "#%02X%02X%02X" % tuple(_srgb8_hex(g) for g in got)
    _color_measured[name] = got_hex
    exp_hex = P3_BASE[base_name][0].upper()
    if got_hex != exp_hex:
        _color_mismatch += 1
        problems.append("color contract mismatch %s: got %s want %s" % (name, got_hex, exp_hex))
checks["color_contract_ok"] = (palette_ok and _color_mismatch == 0 and len(_color_measured) == EXPECTED_PRIMS)
if not checks["color_contract_ok"]:
    problems.append("color contract failed: mismatches=%d measured=%s" % (_color_mismatch, json.dumps(_color_measured, sort_keys=True)))

normal_ok = len(textures) == 4
used_tex = set()
pbr_prims = 0
for p in prims:
    mi = p.get("material", -1)
    if 0 <= mi < len(mat_docs) and isinstance(mat_docs[mi].get("normalTexture"), dict):
        pbr_prims += 1
for m in mat_docs:
    name = m.get("name")
    base_name = SLOT_BASE.get(name)
    expected = P3_BASE[base_name][2] if base_name else None
    nt = m.get("normalTexture")
    if expected is None:
        if nt is not None:
            normal_ok = False
            problems.append("material %s must have no normalTexture" % name)
    else:
        if not isinstance(nt, dict):
            normal_ok = False
            problems.append("material %s missing normalTexture" % name)
            continue
        ti = int(nt.get("index", -1))
        if not (0 <= ti < len(textures)):
            normal_ok = False
            continue
        used_tex.add(ti)
        src = int(textures[ti].get("source", -1))
        got_name = img_names[src] if 0 <= src < len(img_names) else ""
        if got_name != expected:
            normal_ok = False
            problems.append("material %s normal map %s != %s" % (name, got_name, expected))
if len(used_tex) != 2:
    normal_ok = False
    problems.append("expected both normal textures referenced, used=%s" % sorted(used_tex))
if pbr_prims != EXPECTED_PBR_PRIMS:
    normal_ok = False
    problems.append("expected pbr_prims=%d, got %d" % (EXPECTED_PBR_PRIMS, pbr_prims))
checks["normal_texture_shared_ok"] = normal_ok

# v3 baseColorTexture contract: exactly the 3 expected slots -> freckle (head) / iris (outer + inner iris)
base_tex_ok = True
base_tex_refs = {}
for m in mat_docs:
    name = m.get("name")
    pbr = m.get("pbrMetallicRoughness", {})
    bt = pbr.get("baseColorTexture")
    exp_img = EXPECTED_BASE_TEX_MATS.get(name)
    if exp_img is None:
        if bt is not None:
            base_tex_ok = False
            problems.append("unexpected baseColorTexture on %s" % name)
        continue
    if not isinstance(bt, dict) or not (0 <= int(bt.get("index", -1)) < len(textures)):
        base_tex_ok = False
        problems.append("missing/invalid baseColorTexture on %s" % name)
        continue
    bt_idx = int(bt["index"])
    src = int(textures[bt_idx].get("source", -1))
    got_name = img_names[src] if 0 <= src < len(img_names) else ""
    base_tex_refs[name] = {"texture_index": bt_idx, "image": got_name}
    if got_name != exp_img:
        base_tex_ok = False
        problems.append("baseColorTexture image mismatch %s: %s != %s" % (name, got_name, exp_img))
if set(base_tex_refs.keys()) != set(EXPECTED_BASE_TEX_MATS.keys()):
    base_tex_ok = False
if len(base_tex_refs) == 3 and base_tex_refs["clay_p3_eye_iris"]["texture_index"] != base_tex_refs["clay_p3_eye_iris_inner"]["texture_index"]:
    base_tex_ok = False
    problems.append("iris outer/inner must share one iris texture entry")
checks["basecolor_texture_contract"] = base_tex_ok


def decode_png_rgb(data):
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
            w, h, bd, ct, _c, _f, inter = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat.extend(chunk)
        elif typ == b"IEND":
            break
    if w is None or bd != 8 or inter != 0 or ct not in (2, 6):
        raise RuntimeError("unsupported PNG (%s)" % (ct,))
    ch = 3 if ct == 2 else 4
    rawp = np.frombuffer(zlib.decompress(bytes(idat)), dtype=np.uint8)
    stride = w * ch
    out = np.zeros((h, stride), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.int32)
    p = 0
    for y in range(h):
        ft = int(rawp[p]); p += 1
        line = rawp[p:p + stride].astype(np.int32); p += stride
        if ft == 0:
            cur = line
        elif ft == 1:
            cur = np.cumsum(line.reshape(w, ch), axis=0).reshape(-1) & 255
        elif ft == 2:
            cur = (line + prev) & 255
        elif ft == 3:
            cur = np.zeros(stride, dtype=np.int32)
            for i in range(stride):
                a = cur[i - ch] if i >= ch else 0
                cur[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            cur = np.zeros(stride, dtype=np.int32)
            for i in range(stride):
                a = cur[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                pp = a + b - c
                pa = abs(pp - a); pb = abs(pp - b); pc = abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (line[i] + pr) & 255
        else:
            raise RuntimeError("bad PNG filter %d" % ft)
        out[y] = cur.astype(np.uint8)
        prev = cur
    return w, h, out.reshape(h, w, ch)[:, :, :3]


freckle_glb_stats = {"size": [], "regions_px": {}, "nonwhite_px": 0}
iris_glb_stats = {"size": [], "min": 0, "max": 0, "std": 0.0}
freckle_ok = False
iris_ok = False
try:
    fw, fh, frgb = decode_png_rgb(img_bytes_by_name.get("freckle", b""))
    nonwhite = int((frgb.min(axis=2) < 250).sum())
    reg_counts = {}
    reg_ok = True
    for (rnm, x0, x1, y0, y1, cnt) in FRECKLE_REGIONS:
        tx0 = int(x0 * fw / MASTER_W); tx1 = int(x1 * fw / MASTER_W)
        ty0 = int(y0 * fh / MASTER_H); ty1 = int(y1 * fh / MASTER_H)
        c = int((frgb[ty0:ty1, tx0:tx1].min(axis=2) < 250).sum())
        reg_counts[rnm] = c
        if c < 20:
            reg_ok = False
    freckle_glb_stats = {"size": [fw, fh], "regions_px": reg_counts, "nonwhite_px": nonwhite}
    freckle_ok = (fw == FRECKLE_TEX_SIZE and fh == FRECKLE_TEX_SIZE and reg_ok and 2000 <= nonwhite <= 400000)
except Exception as exc:
    problems.append("freckle decode failed: %s" % (exc,))
try:
    iw, ih, irgb = decode_png_rgb(img_bytes_by_name.get("iris", b""))
    ig = irgb[:, :, 0].astype(np.float64)
    iris_glb_stats = {"size": [iw, ih], "min": int(ig.min()), "max": int(ig.max()), "std": round(float(ig.std()), 2)}
    iris_ok = (iw == IRIS_TEX_SIZE and ih == IRIS_TEX_SIZE and ig.std() > 4.0 and ig.min() < 200 and ig.max() >= 250)
except Exception as exc:
    problems.append("iris decode failed: %s" % (exc,))
freckle_ok = bool(freckle_ok)
iris_ok = bool(iris_ok)
checks["freckle_png_contract"] = freckle_ok
checks["iris_png_contract"] = iris_ok
if not freckle_ok:
    problems.append("freckle PNG contract failed: %s" % json.dumps(freckle_glb_stats, sort_keys=True))
if not iris_ok:
    problems.append("iris PNG contract failed: %s" % json.dumps(iris_glb_stats, sort_keys=True))
checks["uv_head_iris_ok"] = bool(uv_attr_ok and uv_head_count > 200)
if not checks["uv_head_iris_ok"]:
    problems.append("UV contract failed: uv_attr_ok=%s uv_head_count=%d" % (uv_attr_ok, uv_head_count))

clay_st = tex_stats["clay_normal"]
fiber_st = tex_stats["fiber_normal"]
stats_ok = (240.0 <= clay_st["mean_b"] <= 253.0 and 19.0 <= clay_st["max_tilt_deg"] <= 30.0
            and 235.0 <= fiber_st["mean_b"] <= 248.0 and 32.0 <= fiber_st["max_tilt_deg"] <= 38.25)
checks["normal_map_stats_guide"] = stats_ok
if not stats_ok:
    problems.append("normal map stats out of guide")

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
checks["triangle_budget"] = 0 < triangles <= TRIANGLE_BUDGET
if not checks["triangle_budget"]:
    problems.append("triangles %d outside 1..%d" % (triangles, TRIANGLE_BUDGET))
checks["height_range"] = HEIGHT_RANGE[0] <= height <= HEIGHT_RANGE[1]
if not checks["height_range"]:
    problems.append("height %.4f outside %.2f..%.2f" % (height, HEIGHT_RANGE[0], HEIGHT_RANGE[1]))
exp_min = [bmin[0], bmin[2], -bmax[1]]
exp_max = [bmax[0], bmax[2], -bmin[1]]
if bbox_ok:
    for i in range(3):
        if abs(gmin[i] - exp_min[i]) > 1e-3 or abs(gmax[i] - exp_max[i]) > 1e-3:
            bbox_ok = False
            problems.append("bbox mismatch axis %d" % i)
checks["bbox_matches_mesh"] = bbox_ok

part_names = set(p["name"] for p in meta_parts)
part_mat = {p["name"]: p["material"] for p in meta_parts}
need_parts = ["head", "ear_left", "ear_right", "neck", "sclera_r", "sclera_l", "iris_rim_r", "iris_rim_l",
              "iris_r", "iris_l", "iris_inner_r", "iris_inner_l", "pupil_r", "pupil_l", "eye_hi_r", "eye_hi_l",
              "upper_lid_r", "upper_lid_l", "lower_lid_r", "lower_lid_l", "brow_r", "brow_l",
              "lip_upper", "lip_lower", "lip_corner_r", "lip_corner_l", "hair_cap", "hair_under", "stud_r", "stud_l",
              "coat_body", "coat_arm_r", "coat_arm_l", "crew_collar"]
missing = [n for n in need_parts if n not in part_names]
fine_cnt = sum(1 for p in meta_parts if p["material"] == "p3_hair_fine")
forbidden_tokens = ("nose", "glasses", "hair_rib", "hair_curtain_band", "hair_bob", "hair_side_sheet")
bad_parts = [nm for nm in part_names if any(tok in nm.lower() for tok in forbidden_tokens)]
lock_parts = sorted(p["name"] for p in meta_parts if p["prim"] == "hair_lock")
checks["parts_contract_v3"] = (
    len(missing) == 0 and len(bad_parts) == 0 and 6 <= fine_cnt <= 20
    and part_mat.get("head") == "p3_skin_freckled" and part_mat.get("hair_cap") == "p3_hair"
    and part_mat.get("hair_under") == "p3_hair"
)
if missing:
    problems.append("missing v3 parts: %s" % missing)
if bad_parts:
    problems.append("forbidden v3 parts present: %s" % bad_parts)
checks["hair_rule_v3"] = (
    {nm for nm in part_names if part_mat.get(nm) == "p3_hair"} == {"hair_cap", "hair_under"}
    and len(lock_parts) == 20
    and not any("curtain" in nm for nm in part_names)
)
if not checks["hair_rule_v3"]:
    problems.append("hair rule v3 failed: p3_hair parts=%s locks=%d" % (
        sorted(nm for nm in part_names if part_mat.get(nm) == "p3_hair"), len(lock_parts)))
checks["hair_lock_parts_contract"] = (
    len(lock_parts) == 20 and all(nm.startswith("lock_") for nm in lock_parts)
    and len(LOCK_END_FACTORS) == 20 and max(LOCK_END_FACTORS) <= 0.50 and min(LOCK_END_FACTORS) >= 0.30
    and prim_part_tris[prim_index["hair_lock"]] >= 5000
)
if not checks["hair_lock_parts_contract"]:
    problems.append("lock contract failed: parts=%d factors=%s tris=%d" % (
        len(lock_parts), LOCK_END_FACTORS, prim_part_tris[prim_index["hair_lock"]]))

_nh = head_h(NOSE_Z)
_base_front_y = HEAD_C.y - math.sqrt(max(1.0 - _nh * _nh, 1e-6)) * HEAD_RY * head_depth(_nh)
_nose_protrusion = _base_front_y - head_surface_point(0.0, NOSE_Z).y
_prof_zs = [NOSE_BRIDGE_TOP - 0.004 - 0.002 * i for i in range(int((NOSE_BRIDGE_TOP - NOSE_Z + 0.016) / 0.002) + 1)]
_prof_ys = [head_surface_y(0.0, z) for z in _prof_zs]
_steps = [abs(_prof_ys[i + 1] - _prof_ys[i]) for i in range(len(_prof_ys) - 1)]
_max_step = max(_steps)
_tip_idx = min(range(len(_prof_ys)), key=lambda i: _prof_ys[i])
_monotone_before_tip = all(_prof_ys[i + 1] <= _prof_ys[i] + 1e-5 for i in range(_tip_idx))
_continuous = _monotone_before_tip and _max_step <= 0.0045 and 0.014 <= _nose_protrusion <= 0.030
checks["nose_sculpt_continuous_ok"] = _continuous
if not _continuous:
    problems.append("nose sculpt profile check failed: protrusion=%.4f maxStep=%.4f monotone=%s" % (
        _nose_protrusion, _max_step, _monotone_before_tip))

checks["external_file_dependencies_zero"] = (
    checks["no_external_uris"] and checks["images_four_embedded_png"]
    and checks["textures_four"] and checks["single_buffer_embedded"])
checks = {k: bool(v) for k, v in checks.items()}
all_checks_pass = bool(all(bool(v) for v in checks.values()) and not problems)
if problems or not all_checks_pass:
    for msg in problems:
        print("CLAY_P3_V3 PROBLEM:", msg)
    print("CLAY_P3_V3 FAIL problems=%d checks=%s" % (len(problems), json.dumps(checks, sort_keys=True)))
    raise RuntimeError("clay p3 rena v3 GLB contract failed: " + "; ".join(problems) if problems else "internal check failed")

md5 = hashlib.md5(raw).hexdigest()
glb_bytes = len(raw)
lock_meta = {"mode": "lock-centred centre-part hair", "part_axis": "PART_AZ=-90, HAIR_PART_X=+0.0044", "lock_parts": len(lock_parts),
             "lock_names": lock_parts, "lock_end_width_factors": [round(v, 3) for v in LOCK_END_FACTORS],
             "min_end_width_factor": round(min(LOCK_END_FACTORS), 3), "max_end_width_factor": round(max(LOCK_END_FACTORS), 3),
             "under_layer": "hair_under", "cap": "hair_cap", "fine_strands": fine_cnt,
             "envelope": "LOCK_ENVELOPE z->radius 1.075..0.235 m"}
meta = {
    "asset": "rena_master_v3.glb",
    "generator": "stage3/tools/blender/build_clay_p3_rena_master_v3.py",
    "contract_version": CONTRACT_VERSION,
    "p3_round": "master_v3",
    "prim_contract": "v3: single mesh + 17 per-part primitives (tapered lock prim + separate iris-inner slot) + 4 embedded textures (2 shared normal maps + freckle + iris baseColor) + per-part UV remap",
    "stage_status": "R4 시각 결함 보정 빌드(접근 변경) — 프리뷰 R4 렌더·사용자 시각 승인 대기 전 (시각 승인 아님, P0 완료 아님)",
    "build_date": BUILD_DATE,
    "s0_source": {"spec": "docs/design/pilot-12s-v1-remodel-v1.md", "metrics": "stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json", "metrics_md5": "34b7c1ee20f0d055e62ef95d4d632855", "master": "stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png", "master_md5": "2c9eef7de4f6972e66872187c9913be5"},
    "s0_approval": {"status": "S0 가정 승인됨(2026-12-25)", "approved_by": "user (S0 review gate, 2026-12-25)", "items": ["top: master pink crew-neck takes priority over spec V-neck (assumption approved)", "iris outer target #72501E / inner #5E451D measured values take priority", "S0 proposed tolerances accepted"]},
    "v3_contract": {
        "doc": "docs/design/pilot-12s-v1-remodel-v3-r1.md",
        "slots": EXPECTED_PRIMS,
        "materials": mat_names_out,
        "prims": PRIM_ORDER,
        "textures": {
            "images": [{"name": nm, "size": img_sizes.get(nm, [0, 0]), "role": (
                "normal map clay (shared p3_skin/p3_feature slots)" if nm == "clay_normal" else
                "normal map fiber (shared hair/knit/coat slots)" if nm == "fiber_normal" else
                "baseColorTexture freckle map (clay_p3_head only)" if nm == "freckle" else
                "baseColorTexture iris radial fibre map (clay_p3_eye_iris + clay_p3_eye_iris_inner, shared entry)")}
                for nm in ["clay_normal", "fiber_normal", "freckle", "iris"]],
            "glb_images": len(images), "glb_textures": len(textures), "glb_samplers": len(samplers),
            "max_texture_size": TEXTURE_MAX_SIZE,
            "basecolor_refs": base_tex_refs,
            "normal_refs_prims": pbr_prims,
        },
        "locks": lock_meta,
        "uv": {"mode": "per-part remap", "head": "master-pixel front planar (px=566+x*1608.55, py=784-(z-0.647)*1638.86), back uv (0.03,0.03)",
               "iris": "local radial disc (outer r 0.0218 m, inner r 0.0140 m)", "default": "dominant face-normal axis planar [0.02,0.98]",
               "head_uv_loop_count": uv_head_count},
        "triangle_budget": TRIANGLE_BUDGET, "height_range_m": list(HEIGHT_RANGE),
    },
    "freckles": {"implemented": True, "texture": "freckle", "size": FRECKLE_TEX_SIZE,
                 "regions_master_px": {nm: {"box": [x0, x1, y0, y1], "blobs": cnt} for nm, x0, x1, y0, y1, cnt in FRECKLE_REGIONS},
                 "source_texture_stats": base_tex_stats["freckle"], "glb_texture_stats": freckle_glb_stats,
                 "s0_detection": "master_metrics.json freckles: forehead 100 / nose 63 / cheek_left 25 / cheek_right 42 blobs"},
    "iris": {"outer_hex": "#85803F", "outer_hex_s0": "#72501E", "inner_hex": "#B87F36", "inner_hex_s0": "#5E451D", "outer_slot": "clay_p3_eye_iris", "inner_slot": "clay_p3_eye_iris_inner",
             "r4_note": "outer olive green-brown #85803F is a documented R4 albedo correction for the hazel ring (S0 measured #72501E kept in outer_hex_s0); inner amber #B87F36 is the R3 readability correction (S0 #5E451D kept in inner_hex_s0); R4 iris texture is a brightness gradient inner->outer",
             "texture": "iris", "size": IRIS_TEX_SIZE, "source_texture_stats": base_tex_stats["iris"], "glb_texture_stats": iris_glb_stats},
    "hair": lock_meta,
    "albedo_render_match": {
        "correction_round": "R4 (supersedes R3 targets for hair, lips, iris outer; skin/top/iris inner keep R3 targets)",
        "applies_to": {
            "p3_skin_freckled/p3_skin": {"s0_measured": "#E7A882", "r3_target": "#FFB59A", "r4_target": "#FFB59A", "reason": "kept from R3 (skin render 222,169,133 vs master 231,168,130)"},
            "p3_knit/p3_coat": {"s0_measured": "#D9A797", "r3_target": "#FCC2B6", "r4_target": "#FCC2B6", "reason": "kept from R3 (top render 211,166,150 vs target 217,167,151)"},
            "p3_hair/p3_hair_lock/p3_hair_fine": {"s0_measured": "#8B3C1A", "r2_target": "#E6B594", "r3_target": "#DDA988", "r4_target": "#CC8B78", "reason": "R4 iter2 auburn-copper: iter1 #D18F5E rendered too orange vs the master sampled with the same masks (R low, G low, B -15..-24 under-saturated); iter2 raises B (blue) to close the same-mask gap on cap-top and front-lock ROIs"},
            "p3_lips": {"s0_measured": "#BB5945", "r2_target": "#F7A8A0", "r3_target": "#F8A698", "r4_target": "#FFA39A", "reason": "R4 iter2: iter1 #FFA38E rendered (186,90,60/61) with B -11 vs target (189,91,72); iter2 raises B to #FFA39A (lips geometry rebuilt with upper overhang/no skin gap)"},
            "p3_eye_iris (outer)": {"s0_measured": "#72501E", "r4_target": "#85803F", "reason": "R4 olive green-brown outer ring (reviewer: R3 outer read dark brown); S0 measured kept in iris.outer_hex_s0"},
            "p3_eye_iris_inner": {"s0_measured": "#5E451D", "r3_target": "#B87F36", "r4_target": "#B87F36", "reason": "kept from R3 inner amber so inner/outer layers read"},
        },
        "scope": "documented render-match albedo corrections; scene GRADE/LIGHT/clay unchanged; S0 measured hexes preserved in measure S0.hex and meta",
    },
    "r4_corrections": {
        "round": "R4 (approach change after reviewer R3 5 points)",
        "face": "R4 head profile rebuild: eye line 0.558*faceH (EYE_Z 0.111->0.089 RZ), nose tip 0.232*faceH (NOSE_Z -0.302->-0.313 RZ), lips seam LIP_Z -0.520->-0.511 RZ; superellipse round-bottom chin (head_wide p=2.6 below h -0.78) + two-stage jaw/chin cut; head mesh 128x80; separate zygomatic/buccal/cheek-apple layers + hollow groove; nose continuous dorsum bridge (0.0050+0.0110u) + wide round tip (0.0126, dx 0.0150) + alae 0.0112",
        "hair": "20 thick round-section S-wave locks: ring layer1 8 (r 0.034-0.037, end 0.46-0.48), mid layer2 6 (r 0.027-0.028, end 0.50), face-frame 6 = 3 per side (face1 outer r0.032 / face2 inner neck-hug r0.029 / face3 mid r0.030; end 0.50, chunky tips); roots buried + cover lid 3.2 mm; face2 hugs neck from z 0.60 down; iter2 lower face-lock waypoints moved forward (y -0.11..-0.15) so the tips clear the coat front (iter1 showed hair triangles poking through the chest)",
        "neck_shoulder": "neck lathe kept (wider base 0.112@0.418); crew band thicker (major 0.094, minor 0.0175, z 0.4715, top 0.4890 -> visible neck 0.404*faceH, S0 gate floor 0.400 kept; +0.5 mm vs R3); arm shoulder caps raised (z 0.486); iter1 separate trapezius skin lathe removed after preview showed it poking through the crew-band front as a skin lens (no gate/collision change)",
        "lips": "joined two-volume lip iter2: upper roll overhangs the fuller lower roll by 0.8 mm and the rolls overlap in z ~6 mm over the full width (iter1 had a ~2 mm skin strip between the rolls -> fixed); upper overhang casts the boundary shadow line (no dark tube); corners lifted (smile 7.5 mm) closed by recessed junction rolls behind the lip fronts (iter1 corner beads shrunken 0.0060->0.0046 m and moved behind the fronts); no mouth_line part",
        "iris": "outer #85803F olive green-brown; inner #B87F36 amber; R4 gradient texture (bright inner edge -> deeper olive outer + thin limbal ring); iris reduced again (outer 0.0190/0.0034/0.0211, rim 0.0212/0.0217, inner 0.0124/0.0128, pupil 0.0070); sclera taller 0.0206; centers unchanged (IPD gate kept)",
        "freckles": "sigma 0.70..1.40 (kept small), alpha 0.30..0.56, core (186,168,138) sRGB (contrast up)",
    },    "r3_corrections": {
        "round": "R3 (independent reviewer 5 points after R2 preview)",
        "face": "wider lower jaw + rounder chin tip (head_taper jaw 0.036, bottom 0.44 curve), fuller cheek profile (0.027), cheek apple/cheekbone/lower-cheek/chin relief; nose tip 0.0146 dx 0.0142, alae 0.0108, deeper alar crease/nostril; midline protrusion <=0.030 kept",
        "hair": "18 thick round-section S-wave locks (8 ring layer1 r 0.032-0.035 + 6 mid layer2 r 0.025-0.026 + 4 face-frame r 0.025-0.027); stronger waves (radial 0.020-0.028, lateral 0.018-0.022, cycles up to 2.75); roots buried, cap cover lid 2.8 mm, groove 2.4 deg / 2.4 mm; face2 inner locks hug the neck sides; 8 fine strands hug ring locks",
        "neck_shoulder": "neck widened (mid r 0.0537->0.0572, base flare 0.112@0.418); coat shoulder line raised (to z 0.487) and arm caps to z 0.478; crew band torus 0.090/0.014 @ z 0.4745 (top 0.4885, +2.5 mm vs R2 0.4860; S0 neck gate floor 0.400 => max collar top 0.4905); visible neck 0.405*faceH (gate kept, not loosened)",
        "eyes": "iris stack reduced (rim 0.0232/0.0230, outer 0.0208/0.0215, inner 0.0130/0.0134, pupil 0.0072, highlight 0.0020) to sit inside sclera/lids; iris centers unchanged (IPD/faceW inside S0 band); R3 iris texture light-olive outer band + thin dark edge ring; inner amber albedo #B87F36",
        "lips": "single continuous lip volume (one ellipse_lock_mesh roll, rounded joined corners, centre curvature + cupid bow + smile lift 7.2 mm) + short embedded 0.5 mm crease; no upper/lower bands, no corner gap",
        "freckles": "sigma 0.70..1.40 px, alpha 0.28..0.52, core (196,186,160) sRGB (230 blobs, 4 regions kept)",
        "albedo": "hair #DDA988 (between S0 #8B3C1A and R2 #E6B594, iteration 2), lips #F8A698, skin #FFB59A (iteration 2), top #FCC2B6 (iteration 2), iris-inner #B87F36 (see albedo_render_match)",
    },
    "r2_corrections": {
        "round": "R2 (visual-defect correction after R1 preview r1)",
        "locks": "12 round-section wavy tube locks (8 ring + 4 face-frame) replacing flat ribbon slabs; face locks routed outside brows/ears/studs; 2 strands per side fall over shoulder front flanking the neck",
        "part_groove": "narrow 3.2 deg / 3.0 mm groove + 2.2 mm cover lid (no scalp exposure)",
        "fine_strands": "8 thin strands hug ring lock surfaces (same waves, radial offset r+0.0014 m); no flyaway antennae",
        "eyes": "eye group 2.0 mm inward + iris stack local x -3.6 mm (centred gaze); iris texture contrast profile; thinner lids",
        "brows": "stronger single arch (0.0165 m) + bolder ribbon; clear of hair locks",
        "lips": "two overlapping ellipse_lock_mesh rolls (3.7 mm overlap at centre, no gap, no corner serration) + 0.00065 m crease line",
        "neck_top": "trapezius slope flare neck profile; crew band raised 0.5 mm (top z 0.4855->0.4860) and slimmed (minor 0.016->0.014); visible neck 0.161 m = 0.411*faceH (S0 gate 0.435+-0.035 kept, not loosened)",
        "freckles": "sigma 0.85..1.90 px, alpha 0.30..0.52, core (202,202,178) sRGB (small crisp dots, 4 regions kept)",
        "nose_face": "rounder fuller tip (midline protrusion <=0.030 held), fuller alae, deeper nostrils/alar crease; cheek apple/cheekbone/jaw/chin relief rebalanced to cut the flat frontal plane",
        "albedo": "hair family #8B3C1A->#E6B594, lips #BB5945->#F7A8A0 (render-match; see albedo_render_match)",
    },
    "assumptions_in_build": ["p3_eye_light sclera #F5EADF kept from scaffold (S0 did not measure sclera)",
                              "p3_eye_pupil #2B211C kept from scaffold (S0 did not measure pupil; also used as limbal rim ring)",
                              "p3_stud #C7AD94 = midpoint of S0 stud L #BEA38B / R #D0B79E",
                              "p3_feature #883C19 = S0 brow left hex; shared by brow and mouth line",
                              "R4: freckle texture core texel (186,168,138) sRGB, sigma 0.70..1.40 px, alpha 0.30..0.56 (small, higher contrast; not S0-measured; visual QA pending)",
                              "R4: iris texture is a neutral gray multiplier: bright centre (inner amber) -> bright-to-deep olive outer annulus + soft fibres + thin limbal ring; hue from baseColorFactors (outer R4 #85803F, inner R3 #B87F36)",
                              "R4 render-match albedo corrections iter2 (S0 measured hex kept in meta + measure S0.hex): hair #CC8B78, lips #FFA39A, skin #FFB59A, top #FCC2B6, iris-outer #85803F, iris-inner #B87F36",
                              "R4: locks are 20 thick round-section S-wave tubes (8 ring layer1 + 6 mid layer2 + 6 face-frame = 3/side); face2 inner locks hug the neck from z 0.60; eye group +2.0 mm inward + iris stack local x -4.6 mm*side (IPD/faceW ~0.50 inside S0 band)"],
    "purpose": "Rena clay P3 MASTER v3 bust R4 (level-3 rebuild; approach-change correction round 4 after reviewer R3 5 points) — GLB/contract/determinism round only; preview R4 render + user visual approval pending (NOT visually approved):",
    "origin": "procedural analytic geometry + deterministic generated textures; no external data, no downloads",
    "neutral_palette": {k: {"hex": v[0], "roughness": v[1], "normal": v[2], "basecolor_texture": v[3]} for k, v in P3_BASE.items()},
    "palette_kind": "master_v3 (S0 master-measured palette hexes + separate S0 iris-inner slot; user-approved 2026-12-25)",
    "color_contract": {"expected_hex_by_base": {k: v[0] for k, v in P3_BASE.items()}, "material_slots": EXPECTED_PRIMS,
                       "source": "stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json (S0; master md5 2c9eef7de4f6972e66872187c9913be5)"},
    "normal_textures": {"size": [NORMAL_MAP_SIZE, NORMAL_MAP_SIZE], "images": ["clay_normal", "fiber_normal"],
                        "decoded_rgba_bytes_each": 4 * 1024 * 1024, "stats": tex_stats},
    "basecolor_textures": base_tex_stats,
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
        "height_gltf_y": round(height, 5),
    },
    "nose_sculpt": {"protrusion_m": round(_nose_protrusion, 5), "max_step_2mm": round(_max_step, 5),
                    "continuous": bool(_continuous)},
    "glb_md5": md5,
    "glb_bytes": glb_bytes,
    "determinism": {"no_clock_no_random_no_external_data": True,
                    "note": "two runs must yield identical GLB + build_meta md5; comparison recorded in docs/design/pilot-12s-v1-remodel-v3-r1.md"},
    "checks_passed": sum(1 for v in checks.values() if v),
    "checks_total": len(checks),
    "checks_all_pass": all_checks_pass,
    "checks": checks,
    "limits": [
        "R4 = approach-change correction build after reviewer R3 points. Preview R4 render + user visual approval are the next step — this build is NOT visually approved and P0 is NOT passed.",
        "freckles are a procedural baseColorTexture; iris texture is a neutral multiplier; both need R4 preview visual QA",
        "normal maps clay_normal / fiber_normal shared across slots (2 images); freckle/iris are the only baseColorTexture images (4 images total)",
        "scene GRADE/LIGHT/clay unchanged; R4 uses documented render-match albedo corrections (hair, lips, skin, top, iris-outer, iris-inner) — see albedo_render_match",
        "S0 neck ratio gate floor (0.400) limits collar top to 0.4905; R4 collar top 0.4890 (visible neck 0.404*faceH) -> gate-vs-look conflict remains documented; thicker crew band, raised shoulder caps and inner face locks compensate visually (iter1 trapezius part removed)",
        "S0 iris_dia/IPD band (0.270-0.320) limits further iris shrink vertically (R4 diaV 0.0422, ratio ~0.274); horizontal radius reduced instead",
        "lash lines, under-eye crease detail and knit rib geometry are not added",
        "lock under-layer (hair_under) is a backing sheet under 20 round-section locks (8 ring + 6 mid + 6 face-frame); v1 banded curtain is removed",
    ],
}
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=False)
    f.write("\n")

check_lines = "\n".join("- %s: %s" % (k, "true" if v else "false") for k, v in checks.items())
prims_lines = "\n".join("| %d | %s | %s | %d |" % (p["index"], p["name"], p["material"], p["triangles"]) for p in prim_meta)
BT = chr(96)
readme = f"""# rena_master_v3.glb — 레나 P3 MASTER v3 (수준 3 재구축 R4 보정, 계약 v3)

- **상태**: R4 시각 결함 보정 빌드 완료(reviewer R3 5건 접근 변경 보정). **프리뷰 R4 렌더·사용자 시각 승인 대기 전(시각 승인 아님)**. P0 완료 아님.
- **계약 문서**: {BT}docs/design/pilot-12s-v1-remodel-v3-r1.md{BT} (v1 계약 개정: 슬롯 15→17, 텍스처 2→4, 락 부품 허용, iris 내부 슬롯 분리, UV 파츠별 재매핑)
- **출처**: 마스터 {BT}stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png{BT} (md5 {BT}2c9eef7de4f6972e66872187c9913be5{BT}) · S0 계측 {BT}stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json{BT} (md5 {BT}34b7c1ee20f0d055e62ef95d4d632855{BT}).
- **빌더**: {BT}stage3/tools/blender/build_clay_p3_rena_master_v3.py{BT} — v1 빌더 fork. 절차적 생성만(외부 데이터/다운로드 없음, 난수·시계 없음).
- **기존 파일**: rena_master_v1.glb·rena_color1.glb·마스터·계측·씬·런타임 무수정.
- **R4 렌더 일치용 albedo 보정(문서화)**: 머리 #8B3C1A→#CC8B78(구리빛·채도 우선), 입술 #BB5945→#FFA39A, 피부 #E7A882→#FFB59A(R3 유지), 상의 #D9A797→#FCC2B6(R3 유지), 홍채 외곽 #72501E→#85803F(올리브 그린-브라운), 홍채 내부 #5E451D→#B87F36 (S0 실측 hex는 meta·v3 문서에 보존; 씬 GRADE/LIGHT 무수정).

## 계약 v3 요약

- 슬롯/머티리얼 17개(prim 17): {BT}{", ".join(PRIM_ORDER)}{BT}
- 이미지 4장(전부 ≤1024, 임베드 PNG): clay_normal 1024, fiber_normal 1024(공유 노멀맵), freckle 1024(머리 baseColorTexture), iris 512(홍채 외곽+내부 공유 baseColorTexture)
- 홍채 내부 슬롯 분리: clay_p3_eye_iris_inner #B87F36 (R3 보정; S0 #5E451D 기록), 외곽 clay_p3_eye_iris #85803F (R4 올리브; S0 #72501E 기록)
- 머리: 가운데 가르마 캡(hair_cap) + 내부 언더레이어(hair_under) + 두꺼운 둥근 단면 S자 물결 락 20개(lock_*, 별도 prim hair_lock; 링 8 + 중간층 6 + 얼굴 프레임 6=3/측) + 락 표면에 붙은 얇은 스트랜드 {fine_cnt}개
- UV: 파츠별 재매핑(머리=마스터 픽셀 정면 평면, 홍채=로컬 원판, 기타=주축 평면)
- 상한: 삼각형 {TRIANGLE_BUDGET:,} 이하, 높이 0.95–1.24 m, 텍스처 ≤ {TEXTURE_MAX_SIZE}px

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | {md5} |
| GLB bytes | {glb_bytes} |
| vertices / triangles | {verts} / {triangles} |
| primitives / pbr_prims / materials | {len(prims)} / {pbr_prims} / {len(mat_docs)} |
| images / textures | {len(images)} / {len(textures)} |
| bbox (glTF Y-up) | min ({gmin[0]:.4f}, {gmin[1]:.4f}, {gmin[2]:.4f}) / max ({gmax[0]:.4f}, {gmax[1]:.4f}, {gmax[2]:.4f}) |
| 높이(키) | {height:.4f} m (허용 0.95–1.24) |
| 계약 검사 | {sum(1 for v in checks.values() if v)} / {len(checks)} 통과 |
| 빌더 | Blender {bpy.app.version_string} |
| freckle GLB 통계 | {json.dumps(freckle_glb_stats, sort_keys=True)} |
| iris GLB 통계 | {json.dumps(iris_glb_stats, sort_keys=True)} |

## prim 표

| index | name | material | triangles |
| --- | --- | --- | --- |
{prims_lines}

## 계약 검사

{check_lines}
"""
with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme)

print(
    "CLAY_P3_V3_BUILD ok path=%s outdir=%s bytes=%d md5=%s verts=%d tris=%d materials=%d images=%d textures=%d pbr_prims=%d height=%.4f checks=%d_all_pass"
    % (glb_path, out_dir, glb_bytes, md5, verts, triangles, len(mat_docs), len(images), len(textures), pbr_prims, height, len(checks))
)
