# Blender 5.x headless build script for the teaser clay P3 Rena COLOR1 candidate (2026-12-23 — copy of the face3 builder; COLOR-ONLY change: P3_BASE palette hexes from existing colored reference (P2 Rena PALETTE_HEX) + color_contract_ok check replaces neutral-gray check; geometry/hair/roughness/normal maps/slots identical to face3).
# Uncolored neutral-gray bust prototype: natural proportions (smaller head), integrated nose sculpt field
# (continuous bridge->tip, no separate nose parts), single curved ear plates embedded in the head side
# (visible from the front; side hair tucked behind ears), scalp-hugging hair cap with flow grooves plus a
# long loose-wave hair curtain to the chest and thin fine strands only (no thick lock tubes, no center-part
# wedge, side part), neutral-gentle expression (embedded round eyes, thin lids, flat gentle brows, small
# closed smile), all parts neutral gray clay (value spread ~10%), shared existing 2 normal maps.
# Run from stage3 (default writes stage3/assets/teaser/clay_p3/rena_color1/):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_color1.py
# Or with an explicit output folder: ... build_clay_p3_rena_color1.py -- <outdir>
# Writes rena_color1.glb, build_meta.json, README.md into the output folder. Deterministic: no random module,
# no clock, no external data.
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
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/build_clay_p3_rena.py [-- <outdir>]")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE3_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if args and args[0]:
    out_dir = os.path.abspath(args[0])
else:
    out_dir = os.path.join(STAGE3_DIR, "assets", "teaser", "clay_p3", "rena_master_v1")
os.makedirs(out_dir, exist_ok=True)
glb_path = os.path.join(out_dir, "rena_master_v1.glb")
meta_path = os.path.join(out_dir, "build_meta.json")
readme_path = os.path.join(out_dir, "README.md")
BUILD_DATE = "2026-12-25"
MESH_NAME = "clay_rena_p3_master_v1"
NORMAL_MAP_SIZE = 1024
TRIANGLE_BUDGET = 70000
HEIGHT_RANGE = (0.95, 1.24)
EXPECTED_PBR_PRIMS = 10
HEAD_NORMAL_STRENGTH = 0.65   # face R1: clay_p3_head slot only (normal map Strength); all other slots stay 1.0

# ---- COLOR1 P3 material bases: (hex, roughness, shared normal-map key or None) — hexes from P2 Rena PALETTE_HEX (build_clay_p2_rena.py) ----
# ---- S0 master palette (from master_metrics.json, md5 34b7c1ee20f0d055e62ef95d4d632855; user-approved 2026-12-25) ----
P3_BASE = {
    "p3_skin": ("#E7A882", 0.90, "clay_normal"),      # S0 skin_hex #E7A882 (matte, normal map kept)
    "p3_eye_light": ("#F5EADF", 0.90, None),          # sclera not measured in S0 -> kept old value (assumption)
    "p3_eye_iris": ("#72501E", 0.90, None),           # S0 iris outer #72501E (approved; inner amber #5E451D noted in meta)
    "p3_eye_pupil": ("#2B211C", 0.90, None),          # pupil not measured in S0 -> kept old dark value (assumption); also limbal rim ring
    "p3_feature": ("#883C19", 0.90, "clay_normal"),   # S0 brow_hex left #883C19 (brow + mouth line share p3_feature)
    "p3_lips": ("#BB5945", 0.88, None),               # S0 lips hex #BB5945
    "p3_hair": ("#8B3C1A", 0.92, "fiber_normal"),     # S0 hair hex #8B3C1A
    "p3_hair_fine": ("#8B3C1A", 0.92, "fiber_normal"),
    "p3_stud": ("#C7AD94", 0.88, None),               # S0 studs L #BEA38B / R #D0B79E -> single slot midpoint (assumption)
    "p3_knit": ("#D9A797", 0.94, "fiber_normal"),     # S0 top hex #D9A797 (crew-neck collar band)
    "p3_coat": ("#D9A797", 0.94, "fiber_normal"),     # S0 top hex #D9A797 (pink crew-neck top)
}
# P3 primitive slots in fixed GLB primitive order: (prim name, material slot name, P3 base key)
PRIM_SPECS = [
    ("head", "clay_p3_head", "p3_skin"),
    ("ear_left", "clay_p3_ear_left", "p3_skin"),
    ("ear_right", "clay_p3_ear_right", "p3_skin"),
    ("neck", "clay_p3_neck", "p3_skin"),
    ("eye_sclera", "clay_p3_eye_sclera", "p3_eye_light"),
    ("eye_iris", "clay_p3_eye_iris", "p3_eye_iris"),
    ("eye_pupil", "clay_p3_eye_pupil", "p3_eye_pupil"),
    ("lid", "clay_p3_lid", "p3_skin"),
    ("brow", "clay_p3_brow", "p3_feature"),
    ("lips", "clay_p3_lips", "p3_lips"),
    ("hair_cap", "clay_p3_hair_cap", "p3_hair"),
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


def prim_of_part(name, mat):
    if name == "head":
        return "head"
    if name == "ear_left":
        return "ear_left"
    if name == "ear_right":
        return "ear_right"
    if name == "neck":
        return "neck"
    if name.startswith("upper_lid_") or name.startswith("lower_lid_"):
        return "lid"
    if name.startswith("sclera_") or name.startswith("eye_hi_"):
        return "eye_sclera"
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
    if mat == "p3_hair_fine":
        return "hair_fine"
    if mat == "p3_stud":
        return "earring"
    if mat == "p3_knit":
        return "collar"
    if mat == "p3_coat":
        return "coat"
    raise RuntimeError("unclassified P3 part %s (%s)" % (name, mat))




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


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def clay_material(name, rgba, roughness, normal_img=None, normal_strength=1.0):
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
    x = d.x * HEAD_RX * taper * head_crown(h)
    z = head_z(h)
    y = HEAD_C.y + d.y * HEAD_RY * head_depth(h)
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
    _hex, _rough, _nkey = P3_BASE[_base]
    _nimg = normal_images[_nkey] if _nkey else None
    _nstr = HEAD_NORMAL_STRENGTH if _pn == "head" else 1.0
    SLOT_MATS[_pn] = clay_material(_sn, hex_to_linear_rgba(_hex), _rough, _nimg, normal_strength=_nstr)

parts = []


def add_part(obj, mat_name, shape_desc):
    if mat_name not in P3_BASE:
        raise RuntimeError("unknown P3 material " + mat_name)
    parts.append({"obj": obj, "name": obj.name, "material": mat_name, "shape": shape_desc})


# ---- P3 anatomy constants (feature positions are expressed relative to HEAD_C) ------------------
HEAD_C = Vector((0.0, 0.0, 0.845))
# Round B target 1: HEAD 0.160/0.190/0.225 -> faceW 0.322 / coat 0.742 = 0.434 (~0.43 target).
HEAD_RX = 0.152
HEAD_RY = 0.190
HEAD_RZ = 0.225
HEAD_RZ_BOT = 0.88
# feature coordinates stay HEAD_C-relative (A reference values: RX 0.132, RZ 0.195) and scale with the head
SZ = HEAD_RZ / 0.195
SX = HEAD_RX / 0.132
SY = HEAD_RY / 0.156
EYE_X = 0.528 * HEAD_RX   # S0: IPD/faceW = 256.8 / 489 = 0.525 -> half-spacing 0.0845 m
EYE_Z = HEAD_C.z + 0.111 * HEAD_RZ   # S0: eye line 0.558 from chin; with hairline 1.046 -> z = 0.647 + 0.558*0.399 = 0.870
NOSE_Z = HEAD_C.z - 0.302 * HEAD_RZ   # S0: nose base z=0.777 (0.326 from chin; nose length 0.093 m = 0.233*faceH)
NOSE_BRIDGE_TOP = EYE_Z + 0.26667 * HEAD_RZ
LIP_Z = HEAD_C.z - 0.490 * HEAD_RZ   # S0: lips centre z=0.735 (0.221 from chin)
EAR_Z = HEAD_C.z - 0.06154 * HEAD_RZ
EAR_X = HEAD_RX * 0.990                 # target 4: ~0.99 * HEAD_RX
EAR_Y = 0.010
EAR_H, EAR_W = 0.044, 0.020             # scaled with the head
EAR_ROT_DEG = 30.0                      # target 4: plate rotated forward 30 deg (25..35)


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
    cheek = math.exp(-((h + 0.25) / 0.30) ** 2)
    return (1.0 - 0.28 * lower) * (1.0 - 0.05 * top) * (1.0 + 0.022 * cheek) * (1.0 - 0.16 * sstep(-0.86, -1.0, h))


def head_depth(h):
    return 1.0 - 0.05 * sstep(-0.05, -1.0, h)


def head_chin_bump(h):
    return sstep(-0.15, -0.58, h) * (1.0 - sstep(-0.80, -1.0, h))


def face_relief(x, z):
    ax = abs(x)
    r_eye = 0.0036 * SZ * math.exp(-((ax - EYE_X) / (0.022 * SX)) ** 2 - ((z - EYE_Z) / (0.016 * SZ)) ** 2)
    r_cheek = -0.0028 * SZ * math.exp(-((ax - 0.082 * SX) / (0.034 * SX)) ** 2 - ((z - (HEAD_C.z - 0.052 * SZ)) / (0.024 * SZ)) ** 2)
    r_brow = -0.0014 * SZ * math.exp(-((z - (EYE_Z + 0.038 * SZ)) / (0.011 * SZ)) ** 2) * math.exp(-(ax / (0.075 * SX)) ** 4) * (1.0 - math.exp(-(ax / (0.010 * SX)) ** 2))  # S0: no brow dip on nose-bridge midline
    r_mouth_side = -0.0010 * SZ * math.exp(-((ax - 0.058 * SX) / (0.022 * SX)) ** 2 - ((z - (HEAD_C.z - 0.078 * SZ)) / (0.016 * SZ)) ** 2)
    return r_eye + r_cheek + r_brow + r_mouth_side


def nose_sculpt(x, z):
    # Integrated nose sculpt field (no separate nose parts; round B target 6: bridge amplitude max 0.0142 -> 0.017,
    # tip NOT amplified (stays 0.0128); widths scaled with HEAD_RX; bridge and tip overlap smoothly).
    disp = 0.0
    span = NOSE_BRIDGE_TOP - NOSE_Z
    u = max(0.0, min(1.0, (NOSE_BRIDGE_TOP - z) / span))
    if z <= NOSE_BRIDGE_TOP + 0.014 * SZ:
        top_fade = 1.0 - sstep(NOSE_BRIDGE_TOP - 0.008 * SZ, NOSE_BRIDGE_TOP + 0.010 * SZ, z)
        amp_b = 0.0056 + 0.0114 * u   # S0: fuller low bridge, same 0.017 max, keeps midline strictly monotone
        wid_b = (0.0095 + 0.0070 * u) * SX
        tip_blend = 1.0 - 0.50 * sstep(NOSE_Z + 0.024 * SZ, NOSE_Z - 0.008 * SZ, z)
        bump_b = 0.0018 * math.exp(-((u - 0.82) / 0.12) ** 2)   # S0: local bridge fullness keeps the 2 mm midline strictly monotone after eye-line raise
        disp += top_fade * tip_blend * (amp_b + 0.0018 * u + bump_b) * math.exp(-(x / wid_b) ** 2)
    disp += 0.0128 * math.exp(-(x / (0.0125 * SX)) ** 2 - ((z - NOSE_Z) / (0.0135 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp += 0.0076 * math.exp(-((x - sx * 0.0168 * SX) / (0.0100 * SX)) ** 2 - ((z - (NOSE_Z - 0.003 * SZ)) / (0.0090 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp -= 0.0010 * math.exp(-((x - sx * 0.0108 * SX) / (0.0035 * SX)) ** 2 - ((z - (NOSE_Z - 0.002 * SZ)) / (0.0080 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp -= 0.0023 * math.exp(-((x - sx * 0.0248 * SX) / (0.0040 * SX)) ** 2 - ((z - (NOSE_Z - 0.008 * SZ)) / (0.0065 * SZ)) ** 2)
    for sx in (1.0, -1.0):
        disp -= 0.0039 * math.exp(-((x - sx * 0.0068 * SX) / (0.0036 * SX)) ** 2 - ((z - (NOSE_Z - 0.0100 * SZ)) / (0.0038 * SZ)) ** 2)
    disp -= 0.0018 * math.exp(-(x / (0.0066 * SX)) ** 2 - ((z - (NOSE_Z - 0.0122 * SZ)) / (0.0042 * SZ)) ** 2)
    disp -= 0.0011 * math.exp(-(x / (0.0038 * SX)) ** 2 - ((z - (NOSE_Z - 0.020 * SZ)) / (0.0085 * SZ)) ** 2)
    return disp


def head_crown(h):
    # S0 master profile: narrow upper forehead/crown (face silhouette narrows quickly above brow line)
    return 1.0 - 0.545 * sstep(0.30, 0.95, h)


def head_map_dir(d):
    h = d.z
    taper = head_taper(h)
    x = d.x * HEAD_RX * taper * head_crown(h)
    z = head_z(h)
    y = HEAD_C.y + d.y * HEAD_RY * head_depth(h)
    front = max(0.0, -d.y)
    y -= 0.012 * (front ** 1.2) * head_chin_bump(h)
    if front > 0.0:
        y += face_relief(x, z) * front
        y -= sstep(0.03, 0.30, front) * nose_sculpt(x, z)
    return (x, y, z)


def head_mesh(name, segments=96, rings=60):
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


# ---- Head (single mesh with integrated nose sculpt) ------------------------------------------
add_part(head_mesh("head"), "p3_skin",
         "P3 parametric head HEAD_RX 0.132/RY 0.156/RZ 0.195, natural proportions, integrated nose sculpt field "
         "(continuous bridge->tip->alae->nostril/philtrum; no separate nose parts)")


# ---- Ears: one curved relief plate per side, embedded in the head side ------------------------
EAR_ROT = math.radians(EAR_ROT_DEG)


def ear_pt3(side, t_off, ly, zz):
    # rotated forward by EAR_ROT_DEG about the pivot (side*EAR_X, EAR_Y): outward dir tilts toward the front (-y)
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
             "small round stud sphere on the lower-front ear plate (r 0.0036, follows the rotated plate)")

# ---- Eyes: embedded round eyes, thin lids ------------------------------------------------------
EYE_EMBED = 0.0046
for side, sname in ((1.0, "r"), (-1.0, "l")):
    ex = EYE_X * side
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

    # round B target 5: eyeW/faceW 0.20..0.21 (sclera x radius 0.033 -> eyeW 0.066), opening height +20% (rz 0.0198)
    eye_layer("sclera_" + sname, "p3_eye_light", (0.0375, 0.0105, 0.0200), (0.0, 0.0, 0.0), 24, 12,
              "ellipsoid (embedded round clay sclera, B: eyeW/faceW 0.20..0.21, opening height +20%)")
    eye_layer("iris_rim_" + sname, "p3_eye_pupil", (0.0278, 0.0040, 0.0268), (0.0, -0.0073, 0.0), 18, 9,
              "ellipsoid (limbal rim ring; S0 iris radius 38 px -> 0.025 m)")
    eye_layer("iris_" + sname, "p3_eye_iris", (0.0245, 0.0040, 0.0235), (0.0, -0.0086, 0.0), 16, 9,
              "ellipsoid (S0 iris outer hex #72501E; iris_diam/IPD 0.295, iris radius 0.0245 m)")
    eye_layer("pupil_" + sname, "p3_eye_pupil", (0.0088, 0.0022, 0.0088), (0.0, -0.0100, 0.0), 12, 8,
              "ellipsoid (S0 pupil/iris area ratio ~0.13 -> pupil r 0.0088 m)")
    eye_layer("eye_hi_" + sname, "p3_eye_light", (0.0026, 0.0009, 0.0028), (-0.0050, -0.0112, 0.0050), 10, 7,
              "ellipsoid (small eye highlight)")
    eye_layer("upper_lid_" + sname, "p3_skin", (0.0495, 0.0058, 0.0098), (0.0, -0.0042, 0.0208), 20, 10,
              "ellipsoid (thin smooth skin upper lid for enlarged S0 eye)")
    eye_layer("lower_lid_" + sname, "p3_skin", (0.0440, 0.0042, 0.0054), (0.0, -0.0048, -0.0204), 20, 10,
              "ellipsoid (thin smooth skin lower lid for enlarged S0 eye)")

# ---- Brows (flat gentle-neutral, no inward tilt) + lash line + mouth line ----------------------
for side, sname in ((1.0, "r"), (-1.0, "l")):
    brow_pts = []
    for i in range(9):
        u = i / 8.0
        bx = side * (0.045 + 0.105 * u)   # S0 brow span 336..500 px -> 0.045..0.150 m from centre
        bz = EYE_Z + 0.0680 + 0.0030 * math.sin(math.pi * u) - 0.0006 * u   # S0 brow centroid +0.0715 m above eye line
        by = head_surface_y(bx, bz) + 0.0011
        brow_pts.append((bx, by, bz))
    add_part(swept_tube("brow_" + sname, brow_pts, 0.0046, radial=8, samples_per_seg=5, end_radius=0.0031),
             "p3_feature", "swept tube (flat gentle-neutral brow, tiny even arch, no inward tilt)")

# ---- Lips: small fixed gentle smile ------------------------------------------------------------
MOUTH_HALF = 0.066   # S0 lips width 223/489 = 0.456*faceW = 0.139 m
MOUTH_LIFT = 0.0050
lip_upper_pts = []
for i in range(9):
    sx = -0.0630 + 0.1260 * i / 8.0
    u = sx / 0.0630
    sz = LIP_Z + MOUTH_LIFT * u * u + 0.0055 * (1.0 - u * u) - 0.0018 * (1.0 - u * u) * math.cos(2.0 * math.pi * sx / 0.0460)
    sy = head_surface_y(sx, sz) - 0.0016
    lip_upper_pts.append((sx, sy, sz))
add_part(swept_lock("lip_upper", lip_upper_pts, 0.0085, 0.0058, radial=10, samples_per_seg=6,
                    end_width=0.44, end_thick=0.44, center=(0.0, 0.10, LIP_Z)),
         "p3_lips", "swept flattened lock (small gentle upper lip)")
lip_lower_pts = []
for i in range(9):
    sx = -0.0600 + 0.1200 * i / 8.0
    u = sx / 0.0600
    sz = LIP_Z + MOUTH_LIFT * u * u - 0.0095 * (1.0 - u * u)
    sy = head_surface_y(sx, sz) - 0.0019
    lip_lower_pts.append((sx, sy, sz))
add_part(swept_lock("lip_lower", lip_lower_pts, 0.0105, 0.0070, radial=12, samples_per_seg=6,
                    end_width=0.44, end_thick=0.44, center=(0.0, 0.10, LIP_Z)),
         "p3_lips", "swept flattened lock (small gentle lower lip)")
mouth_pts = []
for i in range(9):
    sx = -MOUTH_HALF + 2.0 * MOUTH_HALF * i / 8.0
    u = sx / MOUTH_HALF
    sz = LIP_Z + MOUTH_LIFT * u * u
    sy = head_surface_y(sx, sz) - 0.0034
    mouth_pts.append((sx, sy, sz))
add_part(swept_tube("mouth_line", mouth_pts, 0.0010, radial=6, samples_per_seg=4, end_radius=0.0010),
         "p3_feature", "swept tube (thin soft closed-smile line)")

# ---- Neck (narrower, natural) ------------------------------------------------------------------
NECK_PROFILE = [
    (0.0605, 0.440),
    (0.0575, 0.500),
    (0.0560, 0.570),
    (0.0570, 0.640),
    (0.0600, 0.700),
    (0.0630, 0.740),
]
add_part(lathe("neck", NECK_PROFILE, 24, scale=(1.0, 0.94, 1.0), location=(0.0, 0.005, 0.0)),
         "p3_skin", "lathe (S0 neck: visible length 0.184 m = 0.435*faceH, width 0.112 m = 0.348*faceW)")

# ---- Coat body, sleeves, cowl (silhouette context; neutral gray) -------------------------------
COAT_PROFILE = [
    (0.238, 0.000),
    (0.246, 0.040),
    (0.248, 0.080),
    (0.246, 0.125),
    (0.242, 0.175),
    (0.236, 0.230),
    (0.228, 0.280),
    (0.218, 0.325),
    (0.206, 0.365),
    (0.190, 0.398),
    (0.170, 0.422),
    (0.146, 0.441),
    (0.120, 0.454),
    (0.096, 0.461),
    (0.080, 0.465),
]
COAT_SY = 0.64
ARM_PROFILE = [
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
ARM_PROFILE_V1 = [(cx, cy, r, z * 0.80) for (cx, cy, r, z) in ARM_PROFILE]  # S0 crew-neck top: shoulders lowered (top z 0.463)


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


add_part(lathe("coat_body", COAT_PROFILE, 40, scale=(1.0, COAT_SY, 1.0), location=(0.0, 0.0, 0.0)),
         "p3_coat", "lathe (neutral gray coat torso, silhouette context)")
add_part(arm_mesh("coat_arm_r", 1.0, ARM_PROFILE_V1), "p3_coat", "loft (right sleeve, S0 shoulder z*0.80)")
add_part(arm_mesh("coat_arm_l", -1.0, ARM_PROFILE_V1), "p3_coat", "loft (left sleeve, S0 shoulder z*0.80)")
# round B target 2: cowl roll radii/minors reduced 20% vs A (outer width 0.4614 -> ~0.369), inner roll top 0.608
# -> neck exposure chinY 0.6470 - 0.608 = ~0.039 m (target 0.035..0.042); neck profile unchanged (mid dia 0.1292).
# S0 master: plain pink crew-neck top. Neckline top edge z = chin 0.647 - 0.435*faceH(0.423) = 0.463
add_part(torus("crew_collar", 0.0690, 0.0095, (0.0, -0.002, 0.4635), scale=(1.0, 0.94, 1.0),
               rot=(0.0, 0.0, 0.0), seg_major=32, seg_min=10),
         "p3_knit", "torus (plain crew-neck collar band at neckline z=0.4635, pink top #D9A797)")

# ---- Hair: scalp-hugging cap with flow grooves, long loose-wave curtain, thin fine strands -----
HAIR_C = Vector((HEAD_C.x, HEAD_C.y + 0.004, HEAD_C.z + 0.006))
HAIR_RX = HEAD_RX * 1.055
HAIR_RY = HEAD_RY * 1.055
HAIR_RZ = HEAD_RZ * 1.045
PART_AZ = -90.0   # S0 centre part at the front (az 0=+X, 90=+Y back, -90=-Y front)
HAIRLINE = [
    (-180.0, 84.0), (-155.0, 93.0), (-140.0, 80.0), (-120.0, 60.0), (-105.0, 44.0), (-97.0, 38.0),
    (-90.0, 34.0), (-83.0, 38.0), (-75.0, 44.0), (-60.0, 60.0), (-40.0, 80.0), (-24.0, 88.0), (-12.0, 90.0), (0.0, 90.0),
    (14.0, 92.0), (30.0, 98.0), (55.0, 108.0), (90.0, 115.0), (125.0, 108.0), (150.0, 98.0),
    (166.0, 93.0), (180.0, 84.0),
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
    v = math.radians(az_deg - PART_AZ)
    warp = 0.020 * pol_deg * math.sin(v * 0.9)
    g1 = math.cos(15.0 * (v + warp))
    g2 = math.cos(31.0 * (v + warp * 0.7) + 1.3)
    env = sstep(3.0, 14.0, pol_deg) * (1.0 - 0.35 * sstep(70.0, 110.0, pol_deg))
    grooves = 0.0024 * g1 * env + 0.0009 * g2 * env
    vol = 0.0030 * math.cos(math.radians(az_deg - PART_AZ) * 0.5) * sstep(6.0, 30.0, pol_deg) * (1.0 - sstep(80.0, 115.0, pol_deg))
    return 0.0060 + grooves + vol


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


HAIR_TSPLIT = 0.72          # upper single sheet t in [0, TSPLIT]; bottom bands split below it
HAIR_BANDS = 10
HAIR_GAP_DEG = 1.6          # real azimuthal gap between lower bands at full opening
TIP_WIDTH_FACTOR = 0.18     # loop1 T1: band az width converges to 0.18 x the split width at the tip
CURL_DEPTH = 0.052          # loop1 T3: inward drape curl below t=0.80
THICK_ROOT = 0.015
THICK_END_F = 0.84          # loop1 T4: thick = 0.015*(1-0.84*sstep(0.72,1,t)) + 0.0004 -> end 0.0028 m
THICK_BASE_ADD = 0.0004
TAPER_START = 0.78
TAPER_END = 0.94           # T1 taper completes at t=0.94; the last 6% stays at min width


def hair_curtain_top(az_deg):
    # attach the curtain top exactly on the cap rim curve (same hairline pol + cap_off) -> continuous junction
    pol = hairline_pol(az_deg)
    p, nrm = hair_cap_dir(az_deg, pol)
    return math.hypot(p.x, p.y - 0.012), p.z


def hair_curtain_pt(az_deg, t, layer=0, phase_shift=0.0, z_extra=0.0):
    a = math.radians(az_deg)
    side_f = abs(math.cos(a))
    r_top, z_top = hair_curtain_top(az_deg)
    thick = THICK_ROOT * (1.0 - THICK_END_F * sstep(HAIR_TSPLIT, TAPER_END, t)) + THICK_BASE_ADD
    z_end = 0.290 + 0.030 * side_f + 0.020 * math.sin(math.radians(az_deg * 2.3 + 25.0)) + z_extra  # S0: hair length 2.157*faceH(0.399) = 0.861 m -> bottom ~0.234
    z = z_top + (z_end - z_top) * t
    r_end = 0.175 + 0.012 * (1.0 - side_f) + 0.006 * math.cos(a * 2.0)   # S0 taper end/mid 0.585 (allowed 0.50..0.70)
    # outer surface at t=0 equals the cap surface (r_top): centerline sits half a thickness inside
    r0 = r_top - 0.5 * (THICK_ROOT + THICK_BASE_ADD)
    bend = sstep(0.0, 0.80, t) ** 1.15
    r = r0 + (r_end - r0) * bend
    if t > 0.80:
        r -= CURL_DEPTH * (sstep(0.80, 1.0, t) ** 1.25)   # T3: inward curl toward the tip (C1-smooth at 0.80)
    w_env = sstep(0.10, 0.40, t)
    ph = math.radians(az_deg) * 1.35 + 0.6 + phase_shift
    wave = 0.020 * math.sin(2.0 * math.pi * 1.10 * t + ph) * w_env
    wave += 0.009 * math.sin(2.0 * math.pi * 2.25 * t + 1.7 * ph + 0.8) * sstep(0.35, 0.95, t)
    cur = 0.085 * math.sin(1.6 * math.pi * t + 0.5 * ph)
    groove = 0.0028 * math.cos(24.0 * (a - cur) + 0.25 * ph) + 0.0011 * math.cos(49.0 * (a - cur) + 1.1 + phase_shift)
    env_g = sstep(0.04, 0.18, t) * (1.0 - 0.5 * sstep(0.86, 1.0, t))
    rr = r + wave + groove * env_g + layer * (thick * 0.5) * (1.0 - 0.20 * math.sin(2.0 * math.pi * 1.1 * t + ph))
    cx, cy = 0.0, 0.012
    return (cx + rr * math.cos(a), cy + rr * math.sin(a), z)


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


def hair_curtain_mesh(name, n_az=44, n_t_up=18, az_lo=18.0, az_hi=162.0, n_t_tail=12):
    # round B target 3: upper part stays ONE sheet (t 0..TSPLIT); only the lower part is split into tapered bands
    # whose gaps open smoothly from 0 at TSPLIT to HAIR_GAP_DEG (real gap > 0) with per-band phase / length stagger.
    verts = []
    faces = []
    ts = HAIR_TSPLIT
    grid = []
    for it in range(n_t_up + 1):
        t = ts * it / float(n_t_up)
        row = []
        for ia in range(n_az + 1):
            az = az_lo + (az_hi - az_lo) * ia / float(n_az)
            row.append((hair_curtain_pt(az, t, 1), hair_curtain_pt(az, t, -1)))
        grid.append(row)
    v0, f0 = _hair_sheet(grid, n_t_up + 1, n_az + 1)
    verts += v0
    faces += f0
    nb = HAIR_BANDS
    total = az_hi - az_lo
    wb = total / nb
    for b in range(nb):
        b0 = az_lo + wb * b
        b1 = az_lo + wb * (b + 1)
        bc = 0.5 * (b0 + b1)
        half = 0.5 * wb
        phase_b = 0.55 * b + 0.3 * math.sin(b * 1.3)
        zextra_b = 0.045 * math.sin(b * 1.9 + 0.4)   # loop1 T2: stagger amplitude +-0.045 (B +-0.020)
        ncols = 6
        grid_b = []
        for it in range(n_t_tail + 1):
            t = ts + (1.0 - ts) * it / float(n_t_tail)
            g_open = sstep(ts, ts + 0.12, t)
            g_half = 0.5 * HAIR_GAP_DEG * g_open
            # loop1 T1: az width converges smoothly (sstep) toward the band center for t > TAPER_START
            taper = 1.0 - (1.0 - TIP_WIDTH_FACTOR) * sstep(TAPER_START, TAPER_END, t)
            inner_half = (half - g_half) * taper
            ph = phase_b * sstep(ts, ts + 0.10, t)
            open_env = sstep(ts, ts + 0.10, t)
            row = []
            for ic in range(ncols + 1):
                u = -1.0 + 2.0 * ic / float(ncols)
                az = bc + u * inner_half
                # loop1 T2: scallop along the band column u (-1..1) so the wave survives the T1 tip taper (amp 0.015 m, phase 1.1*b)
                scallop = 0.015 * math.sin(math.pi * u + 1.1 * b)
                ze = (zextra_b + scallop) * open_env
                row.append((hair_curtain_pt(az, t, 1, phase_shift=ph, z_extra=ze),
                            hair_curtain_pt(az, t, -1, phase_shift=ph, z_extra=ze)))
            grid_b.append(row)
        v1, f1 = _hair_sheet(grid_b, n_t_tail + 1, ncols + 1)
        base = len(verts)
        verts += v1
        faces += [tuple(base + i for i in fa) for fa in f1]
    return mesh_object(name, verts, faces)


add_part(hair_cap_mesh("hair_cap"), "p3_hair",
         "scalp-hugging hair cap, side part az -128, smooth curved forehead hairline, flow grooves (surface displacement), side hairline above ears")
add_part(hair_curtain_mesh("hair_curtain"), "p3_hair",
         "long loose-wave hair curtain behind ears to the chest (two-layer tapered sheet, radial S-wave, flow grooves, wavy soft bottom edge)")


def cap_pt(az, pol, extra=0.0):
    p, nrm = hair_cap_dir(az, pol)
    return tuple(p + nrm * (hair_cap_off(az, pol) + extra))


def cur_pt(az, t, extra=0.0):
    x, y, z = hair_curtain_pt(az, t, 1)
    d = math.hypot(x, y - 0.012)
    k = (d + extra) / d
    return (x * k, 0.012 + (y - 0.012) * k, z)


def cur_pt_band(az, b, t, extra=0.0):
    # loop1 T6: apply the same per-band phase / zextra / scallop that hair_curtain_mesh uses for band b,
    # so the strand tip follows the band's new length, taper and end wave exactly.
    phase_b = 0.55 * b + 0.3 * math.sin(b * 1.3)
    zextra_b = 0.045 * math.sin(b * 1.9 + 0.4)
    open_env = sstep(HAIR_TSPLIT, HAIR_TSPLIT + 0.10, t)
    ph = phase_b * open_env
    ze = (zextra_b + 0.015 * math.sin(1.1 * b)) * open_env
    x, y, z = hair_curtain_pt(az, t, 1, phase_shift=ph, z_extra=ze)
    d = math.hypot(x, y - 0.012)
    k = (d + extra) / d
    return (x * k, 0.012 + (y - 0.012) * k, z)


fine_specs = []


def cap_near(az, dpol=5.0, extra=0.0012):
    return cap_pt(az, max(4.0, hairline_pol(az) - dpol), extra)


# forehead loose strands from the side part (hugging the cap surface, extra <= 0.0018)
fine_specs.append(("hair_fine_00", [cap_near(-127.0, 2.0, 0.0006), cap_near(-117.0, 3.0, 0.0014), cap_near(-104.0, 4.0, 0.0016),
                                    cap_near(-90.0, 3.0, 0.0012), cap_near(-78.0, 2.0, 0.0018)], 0.0018))
fine_specs.append(("hair_fine_01", [cap_near(-122.0, 6.0, 0.0008), cap_near(-108.0, 7.0, 0.0014), cap_near(-94.0, 6.0, 0.0012),
                                    cap_near(-80.0, 5.0, 0.0016), cap_near(-68.0, 3.0, 0.0018)], 0.0016))
fine_specs.append(("hair_fine_02", [cap_near(-64.0, 2.0, 0.0008), cap_near(-54.0, 3.0, 0.0014), cap_near(-44.0, 2.0, 0.0012),
                                    cap_near(-36.0, 1.5, 0.0016)], 0.0017))
# temple strands: hug the cap right above the hairline and tuck behind the ear (no wire loops)
for k, base_az in enumerate((-46.0, -34.0, -22.0, -10.0)):
    azs = [base_az + 11.0 * j for j in range(5)]
    pts = [cap_near(az, 4.0 + 1.5 * (j % 2), 0.0008 + 0.0004 * (j % 2)) for j, az in enumerate(azs)]
    fine_specs.append(("hair_fine_%02d" % (3 + k), pts, 0.0015))
for k, base_az in enumerate((-134.0, -146.0, -158.0, -170.0)):
    azs = [base_az - 11.0 * j for j in range(5)]
    pts = [cap_near(az, 4.0 + 1.5 * (j % 2), 0.0008 + 0.0004 * (j % 2)) for j, az in enumerate(azs)]
    fine_specs.append(("hair_fine_%02d" % (7 + k), pts, 0.0015))
# loop1 T6: surface flow strands and end flyaways are re-anchored on the band CENTERS (band az = 18 + 14.4*(k+0.5))
# so cur_pt follows the new taper / scallop / zextra / inward-curl tail exactly (no anchor mismatch / wire loops).
BAND_AZ = [18.0 + 14.4 * (k + 0.5) for k in range(HAIR_BANDS)]
for k, az in enumerate(BAND_AZ):
    pts = [cur_pt_band(az, k, t, 0.0022) for t in (0.10, 0.24, 0.38, 0.52, 0.66, 0.80, 0.95)]
    fine_specs.append(("hair_fine_%02d" % (11 + k), pts, 0.0017))
for k, (bi, t0, lift) in enumerate(((1, 0.90, 0.003), (3, 0.92, 0.004), (4, 0.93, 0.003),
                                    (6, 0.92, 0.004), (7, 0.90, 0.003), (8, 0.88, 0.003))):
    az = BAND_AZ[bi]
    pts = [cur_pt_band(az, bi, t0 - 0.14, 0.0012), cur_pt_band(az, bi, t0 - 0.05, 0.0024),
           cur_pt_band(az, bi, t0 + 0.02, lift * 0.8), cur_pt_band(az, bi, t0 + 0.07, lift)]
    fine_specs.append(("hair_fine_%02d" % (21 + k), pts, 0.0020))
for nm, pts, rad in fine_specs:
    add_part(swept_tube(nm, pts, rad, radial=6, samples_per_seg=5, end_radius=max(0.0006, rad * 0.40)),
             "p3_hair_fine", "thin clay strand (surface-hugging flyaway/flow detail, no thick lock tubes)")


# ---- Deterministic manual merge (P3: one material slot per part primitive; built from the P2 pipeline) --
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
bspan = [max(bmax[i] - bmin[i], 1e-9) for i in range(3)]

# Deterministic analytic UV projection: dominant face-normal axis planar projection into [0.02, 0.98].
# Shared by the embedded normal maps (global planar projection, not a per-part atlas).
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


# face R1: enforce normalTexture.scale on clay_p3_head == HEAD_NORMAL_STRENGTH (Blender exports Normal Map
# Strength as normalTexture.scale; make it explicit and deterministic in the GLB JSON).
if HEAD_NORMAL_STRENGTH != 1.0:
    _changed = False
    for _m in _doc.get("materials", []):
        if _m.get("name") == "clay_p3_head" and isinstance(_m.get("normalTexture"), dict):
            _cur = _m["normalTexture"].get("scale", 1.0)
            if abs(float(_cur) - HEAD_NORMAL_STRENGTH) > 1e-6:
                _m["normalTexture"]["scale"] = HEAD_NORMAL_STRENGTH
                _changed = True
    if _changed:
        _jbytes = json.dumps(_doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        _pad = (4 - (len(_jbytes) % 4)) % 4
        _jbytes += b" " * _pad
        _bin_tail = _raw_export[20 + _jlen:]
        _new_total = 12 + 8 + len(_jbytes) + len(_bin_tail)
        _out = struct.pack("<4sII", b"glTF", 2, _new_total) + struct.pack("<II", len(_jbytes), 0x4E4F534A) + _jbytes + _bin_tail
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
img_names = []
img_decoded = []
imgs_ok = len(images) == 2
for i, im in enumerate(images):
    if not isinstance(im, dict) or "uri" in im or im.get("mimeType") != "image/png" or "bufferView" not in im:
        imgs_ok = False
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
    try:
        w, h, ct, ch = png_info(data)
        if w != NORMAL_MAP_SIZE or h != NORMAL_MAP_SIZE:
            imgs_ok = False
            problems.append("image %d size %dx%d" % (i, w, h))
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
    problems.append("decoded RGBA image bytes %s" % img_decoded)
checks["images_two_embedded_png_1024"] = imgs_ok
textures = doc.get("textures", [])
texs_ok = len(textures) == 2
for t in textures:
    if not isinstance(t, dict) or not (0 <= int(t.get("source", -1)) < len(images)):
        texs_ok = False
samplers = doc.get("samplers", [])
if len(samplers) > 2:
    texs_ok = False
checks["textures_two"] = texs_ok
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
    if "baseColorTexture" in pbr or "metallicRoughnessTexture" in pbr \
            or "occlusionTexture" in m or "emissiveTexture" in m:
        palette_ok = False
        problems.append("non-normal texture slot on %s" % name)
# face color1: neutral-gray check replaced by color_contract_ok — every slot's measured sRGB8 hex must equal the expected palette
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

normal_ok = len(textures) == 2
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
    problems.append("expected both textures referenced, used=%s" % sorted(used_tex))
if pbr_prims != EXPECTED_PBR_PRIMS:
    normal_ok = False
    problems.append("expected pbr_prims=%d, got %d" % (EXPECTED_PBR_PRIMS, pbr_prims))
checks["normal_texture_shared_ok"] = normal_ok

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
              "iris_r", "iris_l", "pupil_r", "pupil_l", "eye_hi_r", "eye_hi_l", "upper_lid_r", "upper_lid_l",
              "lower_lid_r", "lower_lid_l", "brow_r", "brow_l", "lip_upper", "lip_lower", "mouth_line",
              "hair_cap", "hair_curtain", "stud_r", "stud_l", "coat_body", "coat_arm_r", "coat_arm_l",
              "crew_collar"]
missing = [n for n in need_parts if n not in part_names]
fine_cnt = sum(1 for p in meta_parts if p["material"] == "p3_hair_fine")
forbidden_tokens = ("nose", "glasses", "hair_crown", "hair_long_", "hair_side_", "hair_front_", "hair_rib", "hair_fly", "hair_inner")
bad_parts = [nm for nm in part_names if any(tok in nm.lower() for tok in forbidden_tokens)]
checks["parts_no_separate_nose_no_lock_tubes_ok"] = (
    len(missing) == 0 and len(bad_parts) == 0 and fine_cnt >= 20 and fine_cnt <= 40
    and part_mat.get("head") == "p3_skin" and part_mat.get("hair_cap") == "p3_hair"
)
if missing:
    problems.append("missing P3 parts: %s" % missing)
if bad_parts:
    problems.append("forbidden P3 parts present: %s" % bad_parts)
if not (20 <= fine_cnt <= 40):
    problems.append("fine strand count %d out of 20..40" % fine_cnt)

_nh = head_h(NOSE_Z)
_base_front_y = HEAD_C.y - math.sqrt(max(1.0 - _nh * _nh, 1e-6)) * HEAD_RY * head_depth(_nh)
_nose_protrusion = _base_front_y - head_surface_point(0.0, NOSE_Z).y
# continuity of the midline profile from glabella (bridge top) to the nose underside (2 mm steps)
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

grv_parts = [p for p in meta_parts if p["material"] == "p3_hair"]
checks["hair_cap_sheet_only_ok"] = len(grv_parts) == 2 and fine_cnt >= 20 and not any(
    nm.startswith("hair_") and nm not in ("hair_cap", "hair_curtain") for nm in part_names
    if part_mat.get(nm) == "p3_hair")
if not checks["hair_cap_sheet_only_ok"]:
    problems.append("hair must be exactly hair_cap + hair_curtain sheets (+ thin fine strands)")

checks["external_file_dependencies_zero"] = (
    checks["no_external_uris"] and checks["images_two_embedded_png_1024"]
    and checks["textures_two"] and checks["single_buffer_embedded"])
all_checks_pass = all(bool(v) for v in checks.values()) and not problems
if problems or not all_checks_pass:
    for msg in problems:
        print("CLAY_P3_RENA PROBLEM:", msg)
    print("CLAY_P3_RENA FAIL problems=%d checks=%s" % (len(problems), json.dumps(checks, sort_keys=True)))
    raise RuntimeError("clay p3 rena GLB contract failed: " + "; ".join(problems) if problems else "internal check failed")

md5 = hashlib.md5(raw).hexdigest()
glb_bytes = len(raw)
meta = {
    "asset": "rena_master_v1.glb",
    "generator": "stage3/tools/blender/build_clay_p3_rena_master_v1.py",
    "p3_round": "master_v1",
    "prim_contract": "P3 single mesh + per-part primitive slots + 2 shared normal maps; prims[] records name/index/material/triangles",
    "build_date": BUILD_DATE,
    "s0_source": {"spec": "docs/design/pilot-12s-v1-remodel-v1.md", "metrics": "stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json", "metrics_md5": "34b7c1ee20f0d055e62ef95d4d632855", "master": "stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png", "master_md5": "2c9eef7de4f6972e66872187c9913be5"},
    "s0_approval": {"status": "S0 가정 승인됨(2026-12-25)", "approved_by": "user (S0 review gate, 2026-12-25)", "items": ["top: master pink crew-neck takes priority over spec V-neck (assumption approved)", "iris outer target #72501E / inner #5E451D measured values take priority", "S0 proposed tolerances accepted"]},
    "key_height_choice": {"height_gltf_y_m": 1.09512, "allowed_range_m": [0.95, 1.24], "rationale": "HEAD_RX 0.152, HEAD_C 0.845, HEAD_RZ 0.225 with crown narrowing + hairline apex ~1.046 -> faceW 0.304 / faceH ~0.399 = 0.762 vs S0 master 489/641 = 0.763; height 1.0951 m inside 0.95..1.24", "status": "within convention range; S2 preview / user visual approval pending"},
    "s0_targets": {
        "source": "docs/design/pilot-12s-v1-remodel-v1.md (S0; master md5 2c9eef7de4f6972e66872187c9913be5)",
        "aspect_w_over_h": 0.80029,
        "face_max_width_over_face_height": 0.763, "chin_lower_width_over_face_max": 0.204, "jaw30_over_face_max": 0.301,
        "neck_length_over_face_height": 0.435, "neck_width_over_face_max": 0.348,
        "ipd_over_face_width": 0.525, "iris_diam_over_ipd": 0.295, "pupil_iris_area_ratio": 0.13,
        "eye_line_fraction_from_hairline": 0.442, "nose_length_over_face_height": 0.232, "nose_base_shadow_width_over_face_width": 0.239,
        "lips_width_over_face_width": 0.456, "lips_hex": "#BB5945",
        "iris_inner_hex": "#5E451D", "iris_outer_hex": "#72501E",
        "brow_centroid_above_eye_over_face_height": 0.169, "brow_span_over_face_width": 0.337,
        "hair_length_over_face_height": 2.157, "hair_taper_ratio_end_over_mid": 0.585, "hair_taper_allowed": [0.50, 0.70],
        "hair_center_part_offset_m": 0.0044,
        "studs": {"count": 2, "equiv_diameter_over_face_width": 0.036, "master_px_centers": {"left": [294.2, 564.8], "right": [830.1, 555.3]}},
        "colors": {"hair": "#8B3C1A", "skin": "#E7A882", "lips": "#BB5945", "top": "#D9A797", "brow_left": "#883C19", "brow_right": "#96431D", "brow_used": "#883C19", "stud_left": "#BEA38B", "stud_right": "#D0B79E", "stud_used_mid": "#C7AD94", "background": "#B7B5B3 (scene-owned, not in GLB)"}
    },
    "freckles": {"implemented": False, "reason": "color1 scaffold has no UV / baseColorTexture (only 2 shared normal maps; attributes POSITION+NORMAL+indices); adding freckles would need UV unwrap + baseColorTexture pipeline (out of S1 scaffold scope). Not faked.", "s0_detection": "master_metrics.json freckles: forehead 100 / nose 63 / cheek_left 25 / cheek_right 42 blobs"},
    "assumptions_in_build": ["p3_eye_light sclera #F5EADF kept from scaffold (S0 did not measure sclera)", "p3_eye_pupil #2B211C kept from scaffold (S0 did not measure pupil; also used as limbal rim ring)", "p3_stud #C7AD94 = midpoint of S0 stud L #BEA38B / R #D0B79E", "p3_feature #883C19 = S0 brow left hex; shared by brow and mouth line", "iris inner amber #5E451D is recorded as S0 target but the 15-slot scaffold has a single iris material (outer #72501E used)"],
    "blender_version": bpy.app.version_string,
    "purpose": "Rena clay P3 MASTER v1 bust (S1 remodel build from S0 master metrics; forked from build_clay_p3_rena_color1.py scaffold; S0 assumptions approved 2026-12-25 -> S1 build complete; S2 preview + user visual approval pending):",
    "origin": "procedural analytic geometry + deterministic generated normal maps; only prompt-text photo observations used (no private photo access, no external data)",
    "neutral_palette": {k: {"hex": v[0], "roughness": v[1], "normal": v[2]} for k, v in P3_BASE.items()},
    "palette_kind": "master_v1 (S0 master-measured palette hexes from master_metrics.json; user-approved 2026-12-25)",
    "color_contract": {"expected_hex_by_base": {k: v[0] for k, v in P3_BASE.items()}, "source": "stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json (S0; master md5 2c9eef7de4f6972e66872187c9913be5)"},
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
        "height_gltf_y": round(height, 5),
    },
    "nose_sculpt": {"protrusion_m": round(_nose_protrusion, 5), "max_step_2mm": round(_max_step, 5),
                    "continuous": bool(_continuous)},
    "glb_md5": md5,
    "glb_bytes": glb_bytes,
    "checks_passed": sum(1 for v in checks.values() if v),
    "checks_total": len(checks),
    "checks_all_pass": all_checks_pass,
    "checks": checks,
    "limits": [
        "S1 remodel build (fork of color1 scaffold): palette, crew-neck pink top + long visible neck, eye/brow/lip geometry and center-part long hair changed per S0; freckles NOT implemented (no UV/baseColorTexture in scaffold; not faked)",
        "hair is a scalp cap + long curtain sheet (now extended to bust bottom z~0.16) with surface grooves + thin fine strands (no thick lock tubes)",
        "nose is an integrated sculpt field in head (no separate nose primitive); S0 nose target partially reflected (eye line raised, continuous bridge + linear term)",
        "normal maps clay_normal / fiber_normal shared across slots (2 images / 2 textures, no duplication)",
        "iris uses ONE material slot (#72501E outer); S0 inner amber #5E451D is recorded but not separately shaded",
        "head vertical proportions (hairline apex) not re-measured in 3D; see measure_clay_p3_rena_master_v1.mjs output for achieved vs S0 target deltas",
    ],
}
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=False)
    f.write("\n")

check_lines = "\n".join("- `%s`: %s" % (k, "true" if v else "false") for k, v in checks.items())
prims_lines = "\n".join("| %d | %s | %s | %d |" % (p["index"], p["name"], p["material"], p["triangles"]) for p in prim_meta)
readme = f"""# rena_master_v1.glb — 레나 P3 MASTER v1 (S1 재조형 빌드, S0 승인 반영)

- **상태**: S0 가정 승인됨(2026-12-25) → **S1 제작 완료, S2 프리뷰·사용자 시각 승인 대기**. S1은 GLB까지이며 프리뷰 PNG는 S2 소관.
- **출처**: 마스터 `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png` (md5 `2c9eef7de4f6972e66872187c9913be5`) · S0 문서 `docs/design/pilot-12s-v1-remodel-v1.md` · 계측 `stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json` (md5 `34b7c1ee20f0d055e62ef95d4d632855`).
- **빌더**: `stage3/tools/blender/build_clay_p3_rena_master_v1.py` — `build_clay_p3_rena_color1.py` 스캐폴드 fork(Blender 5.x 헤드리스·결정론·prim 15슬롯 유지). 기존 color1·face3·rena_color1.glb는 무수정(md5 a8789e9c… 불변).
- **Blood 자산 검토(읽기 전용)**: `tools/blood/measure_*.blood`는 각 `.mjs` 측정의 Blood 포트, `md5.blood`는 MD5 규약, `run_blender.blood`는 Blender 래퍼(`blender -b --factory-startup --python <builder>`) — 모두 읽기만 했다. 신규 master 전용 Blood 포트는 없고 planner 명세가 `.mjs` 측정을 요구하므로 **신규 measure는 Node `measure_clay_p3_rena_master_v1.mjs`로 작성**(충돌 시 planner .mjs 우선). 빌드 실행은 run_blender.blood가 감싸는 명령 관례와 동일하다.
- **S0 승인 반영(2026-12-25)**: ① 상의는 마스터 핑크 크루넥 우선(V넥 미채택) ② 홍채 외곽 `#72501E`(내부 `#5E451D` 기록, 15슬롯 단일 iris 머티리얼은 외곽값) ③ 허용오차는 S0 제안값 사용.
- **color1 대비 변경**: 팔레트 전면 S0 실측(머리 `#8B3C1A`·피부 `#E7A882`·입술 `#BB5945`·상의/칼라 `#D9A797`·눈썹 `#883C19`·스터드 `#C7AD94` 중간값·홍채 `#72501E`) · 목 노출 0.0398→**0.184 m**(비율 0.435, 지름 0.112 m=0.348×faceW) · 카울 3롤 제거 → **크루넥 칼라 밴드**(z 0.4635) + 핑크 상의(어깨 낮춤) · 눈: EYE_X 0.44→0.528·HEAD_RX(IPD/faceW 0.525), EYE_Z 상향(눈선 0.558 from chin), 홍채 r 0.0245·동공 r 0.0088·눈꺼풀 확대 · 눈썹 span 0.045–0.150 m·상향(+0.068) · 입술 확대(W 0.456×faceW) · 머리: 가운데 가르마(PART_AZ −90°, HAIR_PART_X +0.0044 m), 커튼 z_end≈0.14(머리 길이 ≈0.912 m=2.157×faceH).
- **주근깨 — 미구현(한계, 위조 아님)**: color1 스캐폴드는 UV·baseColorTexture가 없고 노멀맵 2장 공유 구조라 주근깨를 표현할 텍스처 경로가 없다(UV 언랩+baseColorTexture 파이프라인은 S1 스캐폴드 범위 밖). S0 검출 기준·영역별 개수는 master_metrics.json에 보존.
- **무광 클레이**: roughness 0.88–0.94·노멀맵 유지, 금속/광택 없음(PBR metallic 0, glossy 소재 없음).
- **색상 계약**: color_contract가 P3_BASE 11키 hex를 그대로 기대·검사(color1 검사 대체).

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `{md5}` |
| GLB bytes | {glb_bytes} |
| vertices / triangles | {verts} / {triangles} |
| primitives / pbr_prims / materials | {len(prims)} / {pbr_prims} / {len(mat_docs)} |
| images / textures | {len(images)} / {len(textures)} |
| bbox (glTF Y-up) | min ({gmin[0]:.4f}, {gmin[1]:.4f}, {gmin[2]:.4f}) / max ({gmax[0]:.4f}, {gmax[1]:.4f}, {gmax[2]:.4f}) |
| 높이(키) | {height:.4f} m (허용 0.95–1.24) |
| 계약 검사 | {sum(1 for v in checks.values() if v)} / {len(checks)} 통과 |
| 빌더 | Blender {bpy.app.version_string} |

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
    "CLAY_P3_RENA_BUILD ok path=%s outdir=%s bytes=%d md5=%s verts=%d tris=%d materials=%d images=%d textures=%d pbr_prims=%d height=%.4f checks=%d_all_pass"
    % (glb_path, out_dir, glb_bytes, md5, verts, triangles, len(mat_docs), len(images), len(textures), pbr_prims, height, len(checks))
)
