# Blender 5.3 headless build script for the teaser clay Rena bust (POC round 3).
# Run from stage3 (default writes stage3/assets/teaser/clay/):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py
# Or with an explicit output folder (never touches the default asset folder):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py -- <outdir>
# Builds an original clay/vinyl-doll bust named Rena from analytic primitives only
# (deformed parametric head / ellipsoid bob hair / swept flattened locks / lathe torso /
# lofted sleeves / torus / ellipsoid), deterministic manual merge into a single mesh
# 'clay_rena' with Principled BSDF high-roughness clay materials, analytic projected UVs,
# two deterministic embedded tangent-space normal maps (clay grain/fingerprints + felt/wool
# fiber) shared across material slots, and exports a constraint-clean GLB for hwaro glb.rs:
#   no extensions, single embedded buffer without uri, 2 embedded PNG images/textures
#   (normalTexture only), no skins/animations/morph targets, TRIANGLES with
#   POSITION/NORMAL/TEXCOORD_0 + indices, 12 material slots.
# Writes rena_clay.glb, build_meta.json, README.md into the output folder.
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
from mathutils import Euler, Vector

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
if len(args) > 1:
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/build_clay_rena.py [-- <outdir>]")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STAGE3_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if args and args[0]:
    out_dir = os.path.abspath(args[0])
else:
    out_dir = os.path.join(STAGE3_DIR, "assets", "teaser", "clay")
os.makedirs(out_dir, exist_ok=True)
glb_path = os.path.join(out_dir, "rena_clay.glb")
meta_path = os.path.join(out_dir, "build_meta.json")
readme_path = os.path.join(out_dir, "README.md")
BUILD_DATE = "2026-12-17"

PALETTE_HEX = {
    "clay_skin": "#F4D2BA",
    "clay_blush": "#F2BFB1",
    "clay_brow_mouth": "#824A36",
    "clay_hair_copper": "#D2764A",
    "clay_coat_mint": "#9CBFAD",
    "clay_knit_cream": "#F1E4CB",
    "clay_pearl": "#FFF7E8",
    "clay_button": "#C9B38F",
    "clay_sclera": "#F8F0E4",
    "clay_iris_rim": "#3F4D33",
    "clay_iris_hazel": "#7FA25C",
    "clay_pupil": "#2B211C",
}
PALETTE_ROUGHNESS = {
    "clay_skin": 0.86,
    "clay_blush": 0.88,
    "clay_brow_mouth": 0.86,
    "clay_hair_copper": 0.88,
    "clay_coat_mint": 0.90,
    "clay_knit_cream": 0.93,
    "clay_pearl": 0.86,
    "clay_button": 0.88,
    "clay_sclera": 0.90,
    "clay_iris_rim": 0.88,
    "clay_iris_hazel": 0.89,
    "clay_pupil": 0.86,
}
# Material -> shared normal-map image name (None = smooth clay / glossy eye layers, no normal map).
MATERIAL_NORMAL = {
    "clay_skin": "clay_normal",
    "clay_blush": "clay_normal",
    "clay_brow_mouth": "clay_normal",
    "clay_button": "clay_normal",
    "clay_hair_copper": "fiber_normal",
    "clay_coat_mint": "fiber_normal",
    "clay_knit_cream": "fiber_normal",
    "clay_pearl": None,
    "clay_sclera": None,
    "clay_iris_rim": None,
    "clay_iris_hazel": None,
    "clay_pupil": None,
}
NORMAL_MAP_SIZE = 1024
MIN_MATERIALS, MAX_MATERIALS = 8, 14
TRIANGLE_BUDGET = 80000
HEIGHT_RANGE = (1.10, 1.36)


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
    h += 0.17 * (grain - 0.5) + 0.10 * (value_noise(xx / 3.1, yy / 3.1, 1311) - 0.5)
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
tmpdir = tempfile.mkdtemp(prefix="hwaro_clay_rena_")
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
    print("CLAY_RENA_TEX %s mean_b=%.2f max_tilt_deg=%.2f p50=%.2f p90=%.2f clamped=%.2f%%" % (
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
               end_width=0.6, end_thick=0.55, center=None):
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
        wr = width_r + (width_r * end_width - width_r) * u
        tr = thick_r + (thick_r * end_thick - thick_r) * u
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


# ---- Rena anatomy constants (round 3: tapered face, smooth bob hair, unified coat shell) ----
HEAD_LIFT = 0.065
HEAD_C = Vector((0.0, 0.0, 0.88 + HEAD_LIFT))
HEAD_RX = 0.252
HEAD_RY = 0.268
HEAD_RZ = 0.305
EYE_Z = 0.905 + HEAD_LIFT
HAIR_C = Vector((0.0, 0.050, 0.920 + HEAD_LIFT))
HAIR_R = (0.305, 0.278, 0.310)


def sstep(e0, e1, x):
    if e0 == e1:
        return 0.0 if x < e0 else 1.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def head_taper(h):
    lower = sstep(0.10, -1.0, h)
    top = sstep(0.55, 1.0, h)
    return (1.0 - 0.20 * lower) * (1.0 - 0.055 * top)


def head_depth(h):
    return 1.0 - 0.05 * sstep(-0.05, -1.0, h)


def head_chin_bump(h):
    return sstep(-0.18, -0.58, h) * (1.0 - sstep(-0.80, -1.0, h))


def head_map_dir(d):
    h = d.z
    taper = head_taper(h)
    x = d.x * HEAD_RX * taper
    z = HEAD_C.z + h * HEAD_RZ
    y = HEAD_C.y + d.y * HEAD_RY * head_depth(h)
    front = max(0.0, -d.y)
    y -= 0.020 * (front ** 1.2) * head_chin_bump(h)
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
    h = max(-0.999, min(0.999, (z - HEAD_C.z) / HEAD_RZ))
    taper = head_taper(h)
    dx = x / (HEAD_RX * taper)
    rem = 1.0 - dx * dx - h * h
    if rem <= 1e-6:
        rem = 1e-6
    dy = -math.sqrt(rem)
    y = HEAD_C.y + dy * HEAD_RY * head_depth(h)
    y -= 0.020 * ((-dy) ** 1.2) * head_chin_bump(h)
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
    # Point on the copper hair shell; az 0=+X, 90=+Y(back), -90=-Y(front); pol from +Z pole.
    a = math.radians(az_deg)
    t = math.radians(pol_deg)
    d = Vector((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    p = HAIR_C + Vector((HAIR_R[0] * d.x, HAIR_R[1] * d.y, HAIR_R[2] * d.z))
    nrm = Vector((d.x / HAIR_R[0], d.y / HAIR_R[1], d.z / HAIR_R[2])).normalized()
    return tuple(p + nrm * off)


COAT_PROFILE = [
    (0.238, 0.000),
    (0.246, 0.040),
    (0.248, 0.080),
    (0.246, 0.125),
    (0.242, 0.175),
    (0.237, 0.230),
    (0.231, 0.285),
    (0.224, 0.340),
    (0.216, 0.390),
    (0.206, 0.435),
    (0.193, 0.470),
    (0.174, 0.500),
    (0.148, 0.525),
    (0.118, 0.548),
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
    (0.248, 0.000, 0.056, 0.475),
    (0.232, 0.000, 0.044, 0.505),
    (0.218, 0.000, 0.031, 0.528),
    (0.210, 0.000, 0.016, 0.545),
    (0.205, 0.000, 0.006, 0.556),
]
NECK_PROFILE = [
    (0.092, 0.545),
    (0.087, 0.600),
    (0.085, 0.650),
    (0.089, 0.700),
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

MATS = {}
for name, hx in PALETTE_HEX.items():
    nimg = normal_images[MATERIAL_NORMAL[name]] if MATERIAL_NORMAL.get(name) else None
    MATS[name] = clay_material(name, hex_to_linear_rgba(hx), PALETTE_ROUGHNESS[name], nimg)

parts = []


def add_part(obj, mat_name, shape_desc):
    if mat_name not in MATS:
        raise RuntimeError("unknown material " + mat_name)
    assign_mat(obj, MATS[mat_name])
    parts.append({"obj": obj, "name": obj.name, "material": mat_name, "shape": shape_desc})


# ---- Body: slim mint coat torso, puffy sleeves curving into shoulders, short neck, chunky cream cowl ---
add_part(lathe("coat_body", COAT_PROFILE, 40, scale=(1.0, COAT_SY, 1.0), location=(0.0, 0.0, 0.0)),
         "clay_coat_mint", "lathe (slim A-line mint coat torso, flat cut hem at z=0)")
add_part(arm_mesh("coat_arm_r", 1.0, ARM_PROFILE), "clay_coat_mint",
         "custom loft (right puffy sleeve bending into shoulder, flat cut hem at z=0)")
add_part(arm_mesh("coat_arm_l", -1.0, ARM_PROFILE), "clay_coat_mint",
         "custom loft (left puffy sleeve bending into shoulder, flat cut hem at z=0)")
add_part(lathe("neck", NECK_PROFILE, 20, scale=(1.0, 0.92, 1.0), location=(0.0, 0.005, 0.0)),
         "clay_skin", "lathe (visible short neck between chin and cowl)")
add_part(torus("cowl_inner_roll", 0.105, 0.022, (0.0, -0.002, 0.590), scale=(1.0, 0.93, 1.0),
                rot=(0.0, 0.0, 0.0), seg_major=32, seg_min=10),
         "clay_knit_cream", "torus (inner cowl roll hugging neck base)")
add_part(torus("scarf_cowl", 0.162, 0.060, (0.0, -0.008, 0.535), scale=(1.05, 0.95, 0.98),
                rot=(math.radians(4.0), 0.0, 0.0), seg_major=32, seg_min=12),
         "clay_knit_cream", "torus (chunky cowl roll)")
add_part(torus("scarf_shoulder", 0.196, 0.045, (0.0, -0.004, 0.492), scale=(1.05, 0.95, 0.9),
                rot=(math.radians(-3.0), 0.0, math.radians(2.0)), seg_major=32, seg_min=10),
         "clay_knit_cream", "torus (lower cowl fold on shoulders)")
# Coat buttons (2 small clay buttons on the front centre line).
for bname, bz in (("button_top", 0.365), ("button_bottom", 0.285)):
    by = -COAT_SY * coat_radius_at(bz) - 0.004
    add_part(ellipsoid(bname, 0.025, (0.0, by, bz), scale=(1.0, 0.45, 1.0), segments=14, rings=8),
             "clay_button", "ellipsoid (front button)")

# ---- Head and clay doll face ----------------------------------------------------------------
add_part(head_mesh("head"), "clay_skin",
         "deformed parametric ellipsoid (tapered human-like jaw/chin, soft oval face)")
add_part(ellipsoid("ear_r", 0.044, (0.258, 0.004, 0.875 + HEAD_LIFT), scale=(0.50, 0.82, 0.95), segments=14, rings=10),
         "clay_skin", "ellipsoid (right ear)")
add_part(ellipsoid("ear_l", 0.044, (-0.258, 0.004, 0.875 + HEAD_LIFT), scale=(0.50, 0.82, 0.95), segments=14, rings=10),
         "clay_skin", "ellipsoid (left ear)")
NOSE_Z = 0.858 + HEAD_LIFT
nose_p = head_surface_point(0.0, NOSE_Z)
add_part(ellipsoid("nose", 0.024, (0.0, nose_p.y - 0.005, NOSE_Z), scale=(1.0, 0.85, 0.78), segments=16, rings=10),
         "clay_skin", "ellipsoid (small round nose)")

# Eyes: layered clay doll eyes aligned to the face normal (local -Y = outward), hazel/green iris.
for side, sname in ((1.0, "r"), (-1.0, "l")):
    ex = 0.105 * side
    py, nrm = head_normal(ex, EYE_Z)
    P = Vector((ex, py, EYE_Z))
    q = nrm.to_track_quat("-Y", "Z")
    rot_e = q.to_euler()
    rot_xyz = (rot_e.x, rot_e.y, rot_e.z)
    rot_m = q.to_matrix()

    def eye_center(lc):
        return tuple(P + rot_m @ Vector(lc))

    def eye_layer(part_name, mat_name, radii, local_center, segments, rings, desc):
        obj = ellipsoid(part_name, 1.0, eye_center(local_center), scale=radii, rot=rot_xyz,
                        segments=segments, rings=rings)
        add_part(obj, mat_name, desc)

    # sclera front at local y = -0.0110
    eye_layer("sclera_" + sname, "clay_sclera", (0.039, 0.011, 0.038), (0.0, 0.0, 0.0), 20, 12,
              "ellipsoid (warm clay sclera, face-normal aligned)")
    # rim front at local y = -0.0122 (0.0012 ahead of sclera)
    eye_layer("iris_rim_" + sname, "clay_iris_rim", (0.0258, 0.0045, 0.0315), (0.0, -0.0077, -0.0010), 18, 10,
              "ellipsoid (dark olive iris rim)")
    # hazel/green iris front at local y = -0.0132 (0.0010 ahead of rim)
    eye_layer("iris_" + sname, "clay_iris_hazel", (0.0208, 0.0040, 0.0266), (0.0, -0.0092, -0.0010), 18, 10,
              "ellipsoid (hazel/green iris)")
    # pupil front at local y = -0.0142 (0.0010 ahead of iris)
    eye_layer("pupil_" + sname, "clay_pupil", (0.0100, 0.0030, 0.0136), (0.0, -0.0112, -0.0010), 14, 8,
              "ellipsoid (warm dark brown pupil)")
    # pearl highlight: front 0.0008 ahead of the iris surface at its local (-x, +z) spot
    hi_x, hi_z = -0.0072, 0.0078
    iris_cy, iris_ry, iris_cz = -0.0092, 0.0040, -0.0010
    iris_rx, iris_rz = 0.0208, 0.0266
    rel_z = hi_z - iris_cz
    under = math.sqrt(max(1.0 - (hi_x / iris_rx) ** 2 - (rel_z / iris_rz) ** 2, 1e-6))
    iris_surf_y = iris_cy - iris_ry * under
    hi_cy = (iris_surf_y - 0.0008) + 0.0018
    eye_layer("eye_hi_" + sname, "clay_pearl", (0.0052, 0.0018, 0.0060), (hi_x, hi_cy, hi_z), 12, 8,
              "ellipsoid (pearl eye highlight, upper-left spot)")

# Arched rounded brows as swept tubes on the forehead surface, clearly separated above the eyes.
for side, sname in ((1.0, "r"), (-1.0, "l")):
    brow_pts = []
    for i in range(5):
        u = i / 4.0
        bx = side * (0.056 + 0.104 * u)
        bz = 0.978 + HEAD_LIFT + 0.016 * math.sin(math.pi * u) + 0.004 * u
        by = head_surface_y(bx, bz) - 0.002
        brow_pts.append((bx, by, bz))
    add_part(swept_tube("brow_" + sname, brow_pts, 0.0112, radial=8, samples_per_seg=4, end_radius=0.0088),
             "clay_brow_mouth", "swept tube (rounded arched brow above eye)")

smile_pts = []
for i in range(9):
    sx = -0.070 + 0.140 * i / 8.0
    u = sx / 0.070
    sz = 0.804 + 0.034 * u * u + HEAD_LIFT
    sy = head_surface_y(sx, sz) - 0.003
    smile_pts.append((sx, sy, sz))
add_part(swept_tube("smile", smile_pts, 0.0100, radial=8, samples_per_seg=4),
         "clay_brow_mouth", "swept tube (gentle upward curved smile line)")

for cname, cx in (("blush_r", 0.158), ("blush_l", -0.158)):
    cz = 0.824 + HEAD_LIFT
    pt = head_surface_point(cx, cz)
    _, nrm = head_normal(cx, cz)
    center = pt - nrm * 0.0026
    rot = nrm.to_track_quat("Y", "Z").to_euler()
    add_part(ellipsoid(cname, 0.033, tuple(center), scale=(1.0, 0.18, 0.82),
                       rot=(rot.x, rot.y, rot.z), segments=16, rings=8),
             "clay_blush", "ellipsoid (flat round soft pink clay cheek blush aligned to cheek)")

add_part(ellipsoid("pearl_r", 0.024, (0.258, -0.072, 0.800 + HEAD_LIFT), segments=14, rings=10),
         "clay_pearl", "sphere (right pearl earring peeking at side hair)")
add_part(ellipsoid("pearl_l", 0.024, (-0.258, -0.072, 0.800 + HEAD_LIFT), segments=14, rings=10),
         "clay_pearl", "sphere (left pearl earring peeking at side hair)")

# ---- Copper clay bob hair: smooth shell + broad side-swept fringe + soft wave ridges ----
add_part(ellipsoid("hair_cap", 1.0, tuple(HAIR_C), scale=HAIR_R, segments=44, rings=26),
         "clay_hair_copper", "ellipsoid (smooth copper shoulder-length bob shell, side-parted)")

# Broad side-swept fringe hugging the upper forehead (kept above brows, ends near right temple).
fringe_pts = [
    head_hair_pt(-0.090, 1.185, 0.014),
    head_hair_pt(-0.045, 1.195, 0.018),
    head_hair_pt(0.020, 1.185, 0.020),
    head_hair_pt(0.090, 1.160, 0.021),
    head_hair_pt(0.155, 1.125, 0.020),
    head_hair_pt(0.205, 1.075, 0.018),
    head_hair_pt(0.238, 1.005, 0.014),
]
add_part(swept_lock("hair_fringe", fringe_pts, 0.056, 0.030, radial=14, samples_per_seg=8,
                    end_width=0.62, end_thick=0.55, center=tuple(HAIR_C)),
         "clay_hair_copper", "swept flattened lock (broad side-swept clay fringe across upper forehead)")

# Soft wave ridges hugging the bob shell at the face sides and back (no protruding rope tubes).
lock_r_pts = [
    hair_pt(-18.0, 46.0, 0.002),
    hair_pt(-28.0, 66.0, 0.005),
    hair_pt(-35.0, 88.0, 0.006),
    hair_pt(-30.0, 108.0, 0.006),
    hair_pt(-37.0, 126.0, 0.005),
    hair_pt(-32.0, 140.0, 0.001),
]
lock_l_pts = [
    hair_pt(-162.0, 46.0, 0.002),
    hair_pt(-152.0, 66.0, 0.005),
    hair_pt(-145.0, 88.0, 0.006),
    hair_pt(-150.0, 108.0, 0.006),
    hair_pt(-143.0, 126.0, 0.005),
    hair_pt(-148.0, 138.0, 0.001),
]
lock_back_pts = [
    hair_pt(82.0, 42.0, 0.002),
    hair_pt(76.0, 64.0, 0.005),
    hair_pt(88.0, 90.0, 0.006),
    hair_pt(78.0, 112.0, 0.006),
    hair_pt(86.0, 132.0, 0.004),
    hair_pt(82.0, 142.0, 0.001),
]
add_part(swept_lock("hair_lock_front_r", lock_r_pts, 0.050, 0.024, radial=14, samples_per_seg=8,
                    end_width=0.66, end_thick=0.58, center=tuple(HAIR_C)),
         "clay_hair_copper", "swept flattened lock (soft side wave ridge hugging right bob shell)")
add_part(swept_lock("hair_lock_front_l", lock_l_pts, 0.048, 0.023, radial=14, samples_per_seg=8,
                    end_width=0.66, end_thick=0.58, center=tuple(HAIR_C)),
         "clay_hair_copper", "swept flattened lock (soft side wave ridge hugging left bob shell)")
add_part(swept_lock("hair_lock_back", lock_back_pts, 0.058, 0.026, radial=14, samples_per_seg=8,
                    end_width=0.66, end_thick=0.58, center=tuple(HAIR_C)),
         "clay_hair_copper", "swept flattened lock (soft wave ridge hugging back bob shell)")

# ---- Deterministic manual merge -------------------------------------------------------------
mats = list(MATS.values())
mat_names = list(PALETTE_HEX.keys())
mat_index = {name: i for i, name in enumerate(mat_names)}
all_verts = []
all_faces = []
all_mat_ids = []
meta_parts = []
for part in parts:
    obj = part["obj"]
    mesh = obj.data
    part_tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    meta_parts.append({
        "name": part["name"],
        "material": part["material"],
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
        all_mat_ids.append(mat_index[part["material"]])

merged_mesh = bpy.data.meshes.new("clay_rena")
merged_mesh.from_pydata(all_verts, [], all_faces)
merged_mesh.update()
for m in mats:
    merged_mesh.materials.append(m)
for poly, mi in zip(merged_mesh.polygons, all_mat_ids):
    poly.material_index = mi
prop = bpy.data.objects.new("clay_rena", merged_mesh)
bpy.context.collection.objects.link(prop)
for part in parts:
    bpy.data.objects.remove(part["obj"], do_unlink=True)
for mesh in list(bpy.data.meshes):
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
prop.name = "clay_rena"
prop.data.name = "clay_rena"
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

checks["single_mesh_named_clay_rena"] = (
    len(meshes) == 1 and meshes[0].get("name") == "clay_rena" and len(nodes) == 1 and nodes[0].get("name") == "clay_rena"
)
if not checks["single_mesh_named_clay_rena"]:
    problems.append("expected single node/mesh clay_rena, got meshes=%s nodes=%s" % (
        [m.get("name") for m in meshes], [n.get("name") for n in nodes]))

verts = sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims) if attr_ok else 0
mat_docs = doc.get("materials", [])
checks["material_slots_8_14"] = MIN_MATERIALS <= len(mat_docs) <= MAX_MATERIALS
if not checks["material_slots_8_14"]:
    problems.append("material count %d outside %d..%d" % (len(mat_docs), MIN_MATERIALS, MAX_MATERIALS))

# Palette / PBR checks: names, linear baseColorFactor, roughness 0.84..0.95, metallic 0.
palette_ok = True
mat_names_out = [m.get("name") for m in mat_docs]
if set(mat_names_out) != set(PALETTE_HEX.keys()) or len(mat_names_out) != len(PALETTE_HEX):
    palette_ok = False
    problems.append("material names mismatch: %s" % mat_names_out)
used_mat_ids = set(p.get("material", -1) for p in prims)
if used_mat_ids != set(range(len(mat_docs))):
    palette_ok = False
    problems.append("some material slots unused: %s" % sorted(used_mat_ids))
for m in mat_docs:
    name = m.get("name")
    if name not in PALETTE_HEX:
        continue
    pbr = m.get("pbrMetallicRoughness", {})
    exp = hex_to_linear_rgba(PALETTE_HEX[name])[:3]
    got = pbr.get("baseColorFactor", [1, 1, 1, 1])[:3]
    if any(abs(got[i] - exp[i]) > 0.002 for i in range(3)):
        palette_ok = False
        problems.append("baseColorFactor mismatch for %s: %s != %s" % (name, got, exp))
    rough = pbr.get("roughnessFactor", 1.0)
    if not (0.84 - 1e-4 <= rough <= 0.95 + 1e-4):
        palette_ok = False
        problems.append("roughness out of 0.84..0.95 for %s: %s" % (name, rough))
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
for m in mat_docs:
    name = m.get("name")
    expected = MATERIAL_NORMAL.get(name)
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
checks["triangle_budget_80k"] = 0 < triangles <= TRIANGLE_BUDGET
if not checks["triangle_budget_80k"]:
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

# Required part coverage (round 3 bust composition; headband removed).
part_names = set(p["name"] for p in meta_parts)
required_part_groups = {
    "head": ["head"],
    "eyes": ["sclera_r", "sclera_l", "iris_rim_r", "iris_rim_l", "iris_r", "iris_l",
             "pupil_r", "pupil_l", "eye_hi_r", "eye_hi_l"],
    "brows": ["brow_r", "brow_l"],
    "nose": ["nose"],
    "smile": ["smile"],
    "blush": ["blush_r", "blush_l"],
    "copper_hair": ["hair_cap", "hair_fringe", "hair_lock_front_r", "hair_lock_front_l", "hair_lock_back"],
    "neck": ["neck"],
    "scarf_cowl": ["scarf_cowl", "scarf_shoulder", "cowl_inner_roll"],
    "mint_coat": ["coat_body", "coat_arm_r", "coat_arm_l"],
    "pearl_earrings": ["pearl_r", "pearl_l"],
    "buttons": ["button_top", "button_bottom"],
}
missing_groups = []
for g, names in required_part_groups.items():
    if not all(nm in part_names for nm in names):
        missing_groups.append(g)
checks["composition_parts_present"] = len(missing_groups) == 0
if missing_groups:
    problems.append("missing composition part groups: %s" % missing_groups)

checks["headband_absent"] = not any("headband" in nm.lower() for nm in part_names)
if not checks["headband_absent"]:
    problems.append("headband part still present")

part_mat = {p["name"]: p["material"] for p in meta_parts}
eye_expected = (
    ("sclera_", "clay_sclera"), ("iris_rim_", "clay_iris_rim"), ("iris_", "clay_iris_hazel"),
    ("pupil_", "clay_pupil"), ("eye_hi_", "clay_pearl"),
)
eye_ok = True
for prefix, mat_name in eye_expected:
    for suffix in ("r", "l"):
        if part_mat.get(prefix + suffix) != mat_name:
            eye_ok = False
checks["eye_layer_materials_ok"] = eye_ok
if not eye_ok:
    problems.append("eye layer part/material mapping mismatch")

# External dependency count: all data embedded, no external URIs.
checks["external_file_dependencies_zero"] = (
    checks["no_external_uris"] and checks["images_two_embedded_png_1024"]
    and checks["textures_two"] and checks["single_buffer_embedded"]
)
all_checks_pass = all(bool(v) for v in checks.values()) and not problems

if problems or not all_checks_pass:
    for msg in problems:
        print("CLAY_RENA_BUILD PROBLEM:", msg)
    print("CLAY_RENA_BUILD FAIL problems=%d checks=%s" % (len(problems), json.dumps(checks, sort_keys=True)))
    raise RuntimeError("clay rena GLB contract failed: " + "; ".join(problems) if problems else "internal check failed")

md5 = hashlib.md5(raw).hexdigest()
glb_bytes = len(raw)

meta = {
    "asset": "rena_clay.glb",
    "generator": "stage3/tools/blender/build_clay_rena.py",
    "build_date": BUILD_DATE,
    "blender_version": bpy.app.version_string,
    "purpose": "Rena clay bust 3rd POC for the teaser: tapered human-like face, smooth bob hair, natural sleeve shoulders (NOT the final Jeongho/Rena character asset)",
    "origin": "procedural analytic geometry + deterministic generated normal maps; external data 0; no external file dependencies",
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
    "vertices": verts,
    "triangles": triangles,
    "primitives": len(prims),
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
    "scale": "1 unit = 1 m convention; bust height ~1.30 units (1.10..1.36 range); origin near bottom center (z=0 hem)",
    "glb_md5": md5,
    "glb_bytes": glb_bytes,
    "checks": checks,
    "limits": [
        "static single mesh bust, no skins/animations/morph targets",
        "12 Principled BSDF clay material slots; 2 shared embedded 1024x1024 normal maps (clay_normal/fiber_normal), no baseColor/roughness/occlusion/emissive textures",
        "TEXCOORD_0 is a deterministic dominant-axis global planar projection, not a per-part UV atlas; normal maps are shared across materials and not localized per finger/part",
        "normal maps are generated deterministically in-script (numpy integer hash, no np.random) and embedded in the GLB; no external data files",
        "Bevel/Subdivision modifiers not used; analytic primitives generated with direct segment density",
        "Head is a deformed parametric ellipsoid (tapered jaw/chin); hair is a smooth ellipsoid bob shell plus flattened swept locks; bust is cut flat at z=0 (no hands/forearms)",
    ],
}
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=False)
    f.write("\n")

check_lines = "\n".join("- `%s`: %s" % (k, "true" if v else "false") for k, v in checks.items())
readme = """# rena_clay.glb — 레나 클레이 흉상 (3차 POC)

- **용도**: 티저용 레나 클레이/비닐 인형 흉상 **3차 POC**(사람형 타원 얼굴·매끄러운 보브·자연스러운 소매 어깨 반영). 정호/최종 레나 캐릭터 자산이 아니다(스타일·구성 확인용 임시 자산).
- **출처**: 전부 `stage3/tools/blender/build_clay_rena.py`의 analytic geometry(변형 파라메트릭 head / ellipsoid / lathe / torus / swept tube / swept lock / lofted sleeve)와 스크립트 내 결정론적 노멀맵 합성으로 계산. 외부 모델·스캔·이미지·텍스처 데이터 0, 외부 파일 의존 0.
- **구성**: 턱·하악이 좁아지고 앞턱이 살짝 앞으로 나온 사람형 타원 얼굴(변형 ellipsoid, +0.065 lift), 구리빛(#D2764A) 매끄러운 보브 셸(머리띠 없음, 크라운~턱선) + 넓고 납작한 사이드 스웁트 프린지 1개 + 양옆·뒤의 부드러운 웨이브 릿지 3개(굵은 튜브 락 제거), 레이어드 헤이즐/그린 눈 2개(흰자 clay_sclera + 짙은 올리브 림 clay_iris_rim + 헤이즐/그린 홍채 clay_iris_hazel + 따뜻한 짙은 갈색 동공 clay_pupil + 진주 하이라이트 clay_pearl), 눈과 분리된 따뜻한 클레이 브라운(#824A36)의 아치 눈썹 2개, 작은 코, 같은 색의 위로 굽은 미소, 납작한 분홍 블러시, 턱과 스카프 사이에 보이는 살색 목, 슬림한 민트 A라인 코트 torso와 어깨로 말려 들어가는 퍼프 소매 2개(단일 연속 loft, 바닥 평면 절단)와 작은 단추 2개, 크림 목도리 카울 3겹(카울·목을 감싸는 내부 롤·어깨 폴드), 옆머리에 살짝 보이는 진주 귀걸이 2개.
- **재질**: Principled BSDF **12슬롯**(clay_skin, clay_blush, clay_brow_mouth, clay_hair_copper, clay_coat_mint, clay_knit_cream, clay_pearl, clay_button, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil). hex 팔레트를 sRGB→linear 변환한 baseColorFactor, roughness 0.84~0.95, metallic 0, Specular IOR Level 0.5.
- **임베드 노멀맵 2장(1024×1024 PNG, normalTexture 전용)**: `clay_normal`(부드러운 클레이 그레인 + 얕은 손자국/툴 프레스 + 지문 소용돌이 패치 5개, 평균 B %.2f, 최대 기울기 %.2f°)과 `fiber_normal`(짧고 구불구불한 펠트/울 섬유 융기 760개 + 부드러운 울 노이즈, 평균 B %.2f, 최대 기울기 %.2f°). 공유 이미지 2장 → 텍스처 2개, 엔진 텍스처 메모리 8 MiB(디코드 RGBA 4 MiB×2; mip 포함 약 10.7 MiB, 실측 texture_bytes는 로그 참조).
  - 매핑: clay_normal → clay_skin, clay_blush, clay_brow_mouth, clay_button. fiber_normal → clay_hair_copper, clay_coat_mint, clay_knit_cream. 노멀맵 없음(매끈) → clay_pearl, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil.

## 빌드

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py
```

출력 폴더를 바꾸려면 인자를 준다(기본 자산 폴더를 덮어쓰지 않음):

```sh
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py -- run/clay_rena_build2
```

생성 파일: `rena_clay.glb`, `build_meta.json`, `README.md`. 노멀맵 PNG는 시스템 임시 디렉터리에 생성해 Blender 이미지로 로드한 뒤 export 후 삭제한다(작업 트리에 남기지 않음).

## 검증

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py && blender -b --factory-startup --python tools/blender/build_clay_rena.py -- run/clay_rena_build2 && md5 -q assets/teaser/clay/rena_clay.glb run/clay_rena_build2/rena_clay.glb
```

스크립트는 GLB를 export한 뒤 내부 계약(extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer uri 없음, 임베드 PNG 2장 1024×1024·디코드 4 MiB×2, textures 2개·normalTexture 전용·재질별 기대 이미지 매핑, skins/animations 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0·indices, material 8~14슬롯과 팔레트/PBR, 노멀맵 통계 가이드, bbox·높이 1.10~1.36, 필수 구성 파트·headband 부재·눈 레이어 재질)을 자체 검사 %d개로 확인해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다. 검사 실패 시 빌드는 실패로 종료되며 출력 GLB는 계약 미검증 파일이므로 사용하면 안 된다.

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `%s` |
| GLB bytes | %d |
| vertices (POSITION accessor 합) | %d |
| triangles | %d |
| primitives / material slots | %d / %d |
| images / textures (임베드 PNG 1024×1024) | %d / %d |
| 이미지 디코드 바이트 (RGBA, 각/합계) | %s / %s |
| 노멀맵 통계 | clay_normal meanB %.2f maxTilt %.2f° · fiber_normal meanB %.2f maxTilt %.2f° |
| Blender bbox min / max | (%.4f, %.4f, %.4f) / (%.4f, %.4f, %.4f) |
| glTF bbox min / max (Y-up) | (%.4f, %.4f, %.4f) / (%.4f, %.4f, %.4f) |
| 흉상 전체 높이 (glTF Y) | %.4f |
| 빌더 | Blender %s |

## 축·스케일

- Blender: Z-up, 정면 -Y. glTF export: Y-up, 정면 +Z (카메라는 +Z에서 정면을 본다).
- 1 unit = 1 m 관례, 흉상 전체 높이 약 %.3f unit(허용 1.10~1.36). 원점은 바닥 중심 근처(코트·팔 절단면 z=0).

## 계약 검사 (script 자체 수행 %d개, 전부 통과 시에만 출력)

%s

## 한계

- 단일 정적 메시 `clay_rena`, 스킨·애니메이션·모프타깃 없음.
- 노멀맵 2종은 전역 dominant-axis 평면 UV 투영을 공유하는 1024×1024 맵이라 지문이 손끝·부위별로 국소 배치된 것은 아니고, 실루엣을 깨는 실제 섬유 메시/보풀은 없다.
- PBR clay 경로(`hw_clay_pbr`)는 baseColor/normal/occlusion/emissive 텍스처만 사용하고 metallic-roughness/roughness는 무시한다. 노멀맵은 normalTexture 슬롯으로만 들어간다.
- TEXCOORD_0는 면 법선 지배축 기반 결정론적 평면 투영이다(부위별 아틀라스 아님). 노멀맵 이음새가 실루엣 근처에서 보일 수 있다.
- Bevel/Subdivision 모디파이어는 쓰지 않았다. analytic 프리미티브를 필요한 segment 수로 직접 생성해 정점 예산과 결정론을 확보했다.
- 클레이/비닐 인형 POC 스타일이며 사실적 해부·섬세한 머리카락·의상 디테일은 의도적으로 없다.
""" % (
    clay_st["mean_b"], clay_st["max_tilt_deg"], fiber_st["mean_b"], fiber_st["max_tilt_deg"],
    len(checks),
    md5, glb_bytes, verts, triangles, len(prims), len(mat_docs),
    len(images), len(textures),
    img_decoded[0] if img_decoded else 0, sum(img_decoded),
    clay_st["mean_b"], clay_st["max_tilt_deg"], fiber_st["mean_b"], fiber_st["max_tilt_deg"],
    bmin[0], bmin[1], bmin[2], bmax[0], bmax[1], bmax[2],
    gmin[0], gmin[1], gmin[2], gmax[0], gmax[1], gmax[2],
    height, bpy.app.version_string,
    height, len(checks), check_lines,
)
with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme)

print(
    "CLAY_RENA_BUILD ok path=%s outdir=%s bytes=%d md5=%s verts=%d tris=%d materials=%d images=%d textures=%d height=%.4f checks=%d_all_pass"
    % (glb_path, out_dir, glb_bytes, md5, verts, triangles, len(mat_docs), len(images), len(textures), height, len(checks))
)
