# Blender 5.3 headless build script for the teaser clay Rena bust (v9 rebuild).
# Run from stage3 (default writes stage3/assets/teaser/clay/):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py
# Or with an explicit output folder (never touches the default asset folder):
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py -- <outdir>
# Builds an original clay/vinyl-doll bust named Rena from analytic primitives only
# (narrower taller adult oval deformed parametric head with smooth front-face relief / warm copper-brown deep under-scalp cap with thin center-part groove / 17 overlapped 3-lobe crown clumps (incl. 5 bridging) parted at x=0 / slimmer 3-lobe long wave locks with radial S-waves (groove 0.65x) / 2-lobe mid layer locks / symmetric face-side layer locks ending behind the shoulder / 8 slimmer chest-front wavy locks (4 layers per side, tips buried -0.05, ends 0.7x) / 16 surface strand ribs + 8 fine strand ribs / no flyaways / 7-part anatomical ears / single-loft nose from glabella to under the tip / buried-bead concentric grey-hazel eyes with partial-sphere eyelid caps / pressed clay-strip brows / small rose no-teeth smile with faint lip line / widely scattered merged freckles / lathe torso / lofted sleeves / torus / ellipsoid), deterministic manual merge into a single mesh
# 'clay_rena' with Principled BSDF high-roughness clay materials, analytic projected UVs,
# two deterministic embedded tangent-space normal maps (clay grain/fingerprints + felt/wool
# fiber) shared across material slots, and exports a constraint-clean GLB for hwaro glb.rs:
#   no extensions, single embedded buffer without uri, 2 embedded PNG images/textures
#   (normalTexture only), no skins/animations/morph targets, TRIANGLES with
#   POSITION/NORMAL/TEXCOORD_0 + indices, 15 material slots.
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
from mathutils import Euler, Matrix, Vector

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
BUILD_DATE = "2026-12-21"

PALETTE_HEX = {
    "clay_skin": "#F5D9C8",
    "clay_blush": "#EBC3BB",
    "clay_brow_mouth": "#8A5138",
    "clay_lips": "#D99A84",
    "clay_hair_copper": "#D98A5F",
    "clay_hair_deep": "#9E5C3B",
    "clay_coat_mint": "#9CBFAD",
    "clay_knit_cream": "#F1E4CB",
    "clay_pearl": "#FFF7E8",
    "clay_button": "#9A7148",
    "clay_sclera": "#FFF9EE",
    "clay_iris_rim": "#5C5742",
    "clay_iris_hazel": "#8F8A68",
    "clay_pupil": "#1D1712",
    "clay_freckle": "#E3B49C",
}
PALETTE_ROUGHNESS = {
    "clay_skin": 0.86,
    "clay_blush": 0.88,
    "clay_brow_mouth": 0.86,
    "clay_lips": 0.86,
    "clay_hair_copper": 0.88,
    "clay_hair_deep": 0.88,
    "clay_coat_mint": 0.90,
    "clay_knit_cream": 0.93,
    "clay_pearl": 0.86,
    "clay_button": 0.88,
    "clay_sclera": 0.90,
    "clay_iris_rim": 0.88,
    "clay_iris_hazel": 0.89,
    "clay_pupil": 0.86,
    "clay_freckle": 0.88,
}
# Material -> shared normal-map image name (None = smooth clay / glossy eye layers, no normal map).
MATERIAL_NORMAL = {
    "clay_skin": "clay_normal",
    "clay_blush": "clay_normal",
    "clay_brow_mouth": "clay_normal",
    "clay_lips": None,
    "clay_button": "clay_normal",
    "clay_hair_copper": "fiber_normal",
    "clay_hair_deep": "fiber_normal",
    "clay_coat_mint": "fiber_normal",
    "clay_knit_cream": "fiber_normal",
    "clay_pearl": None,
    "clay_sclera": None,
    "clay_iris_rim": None,
    "clay_iris_hazel": None,
    "clay_pupil": None,
}
NORMAL_MAP_SIZE = 1024
MIN_MATERIALS, MAX_MATERIALS = 8, 15
TRIANGLE_BUDGET = 78000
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


def sphere_cap_mesh(name, radius, location, rot, polar_end, pole_sign=1.0, segments=20, rings=8):
    # Deterministic partial UV sphere cap around the +Z pole (pole_sign=+1) or -Z pole (pole_sign=-1):
    # polar angle 0..polar_end, latitude bands = rings, open rim (no closing disc). Baked transform.
    place = make_placer((1.0, 1.0, 1.0), rot, location)
    verts = [place(0.0, 0.0, pole_sign * radius)]
    for r in range(1, rings + 1):
        phi = polar_end * r / rings
        z = math.cos(phi) * radius * pole_sign
        rr = math.sin(phi) * radius
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append(place(rr * math.cos(th), rr * math.sin(th), z))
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
    if pole_sign < 0.0:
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


# ---- Rena anatomy constants (v9 rebuild: narrow tall adult oval face 0.39 wide x 0.53 tall with smoother fuller cheeks and softer jaw, buried-bead concentric grey-hazel eyes with partial-sphere eyelid caps, pressed clay-strip brows, single-loft nose, small rose closed smile, subtle widely scattered freckles, calmer copper wavy hair with 17 crown clumps + 8 chest-front locks, no flyaways) ----
HEAD_C = Vector((0.0, 0.0, 0.868))
HEAD_RX = 0.195
HEAD_RY = 0.270
HEAD_RZ = 0.300
HEAD_RZ_BOT = 0.78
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
    return (1.0 - 0.08 * lower) * (1.0 - 0.05 * top) * (1.0 + 0.020 * cheek)


def head_depth(h):
    return 1.0 - 0.045 * sstep(-0.05, -1.0, h)


def head_chin_bump(h):
    return sstep(-0.18, -0.58, h) * (1.0 - sstep(-0.80, -1.0, h))


def face_relief(x, z):
    # V8 reshape smooth deterministic front-face relief, shared identically by head_mesh (head_map_dir) and
    # head_surface_point: returns a Y offset (positive = recessed inward, negative = pushed forward).
    # (1) broad soft eye-socket recess around each eye (depth +0.0065), (2) gentle cheekbone fullness
    # (-0.0038) below/outside the eye, (3) subtle brow ridge (-0.0020) above the brows; mouth/chin natural.
    ax = abs(x)
    r_eye = 0.0065 * math.exp(-((ax - 0.082) / 0.030) ** 2 - ((z - EYE_Z) / 0.019) ** 2)
    r_cheek = -0.0042 * math.exp(-((ax - 0.112) / 0.046) ** 2 - ((z - 0.800) / 0.030) ** 2)
    r_brow = -0.0020 * math.exp(-((z - (EYE_Z + 0.052)) / 0.015) ** 2) * math.exp(-(ax / 0.105) ** 4)
    r_mouth_side = -0.0016 * math.exp(-((ax - 0.062) / 0.026) ** 2 - ((z - 0.772) / 0.022) ** 2)
    return r_eye + r_cheek + r_brow + r_mouth_side


def head_map_dir(d):
    h = d.z
    taper = head_taper(h)
    x = d.x * HEAD_RX * taper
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
    dx = x / (HEAD_RX * taper)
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


# ---- Copper scalp cap + smooth wave locks (v9 rebuild) -------------------------------------
# Hairline pol_max by angular distance from the front (-90 az): front 55.5 .. temple 83 .. side 89 .. back 131.
# Smoother monotone PCHIP keys keep the hairline curve C1-smooth with no jagged wave or pointed notch.
HAIRLINE_KEYS = ((0.0, 55.5), (28.0, 61.0), (48.0, 72.0), (64.0, 83.0), (90.0, 89.0),
                 (110.0, 101.5), (130.0, 115.5), (150.0, 125.5), (166.0, 129.5), (180.0, 131.0))
HAIR_PART_X = 0.0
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
    # V8 reshape: the warm copper-brown deep under-cap carries a thin soft center-part groove (depth -0.0030,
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
            # v9 rebuild: lock groove depth softened globally to 0.65x (less tentacle-like ridges).
            lm = 1.0 + (groove * 0.65 * math.cos(lobes * th + lobe_phase) if lobes else 0.0)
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
        fw, ft = hair_wave_factors(t, end_w=0.64, end_t=0.56, root=root)
        wr_list.append(width_r * fw)
        tr_list.append(thick_r * ft)
    return ellipse_lock_mesh(name, centers, wr_list, tr_list, radial=radial, axis_xy=(0.0, HAIR_BODY_CY))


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
NECK_PROFILE = [  # v9 rebuild: radii 0.1123/0.1062/0.1037/0.1086 (+22% over the base profile, fuller neck), z extent unchanged
    (0.1123, 0.545),
    (0.1062, 0.600),
    (0.1037, 0.655),
    (0.1086, 0.708),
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
         "deformed asymmetric parametric ellipsoid (narrow tall adult oval HEAD_RX 0.195/HEAD_RY 0.270/HEAD_RZ 0.300/HEAD_RZ_BOT 0.78, softer rounded jaw/chin, lower 8% taper, cheek +0.020, smooth front relief: eye-socket recess +0.0065, cheekbone fullness -0.0042, mouth-side fullness -0.0016, brow ridge -0.0020)")

# 7-part anatomical clay ears per side (v9 rebuild): base plate + slim helix rim + inner antihelix curve +
# single recessed concha hollow (clay_blush) + smaller tragus + lobe tucked up to meet the helix end + small stud.
# Head side at ear height (z 0.845) is x ~ 0.193 (HEAD_RX 0.195); ear assembly shifted inward -0.034 to
# match the narrower head, base plate at x=0.195; helix x +0.006..0.012 in front. EAR_Z 0.845; pearl is a small
# stud (r 0.0048) flush on the front-bottom of the lobe.
EAR_BASE_SCALE = (0.008, 0.026, 0.040)
EAR_ROT_Y = math.radians(5.0)
EAR_ROT_Z = math.radians(8.0)
for side, sname in ((1.0, "r"), (-1.0, "l")):
    erot = (0.0, side * EAR_ROT_Y, -side * EAR_ROT_Z)
    add_part(ellipsoid("ear_base_" + sname, 1.0, (side * 0.195, 0.004, EAR_Z + 0.000),
                       scale=EAR_BASE_SCALE, rot=erot, segments=16, rings=10),
             "clay_skin", "ellipsoid (ear base plate, scale 0.008x0.026x0.040, center +-0.195/0.004/EAR_Z=0.845, rot Y +-5 deg top flare, Z -+8 deg back flare)")
    helix_pts = [(side * x, y, z) for (y, z, x) in (
        (-0.018, 0.867, 0.201), (-0.006, 0.881, 0.204), (0.010, 0.883, 0.206), (0.025, 0.873, 0.207),
        (0.032, 0.853, 0.206), (0.026, 0.831, 0.204), (0.012, 0.815, 0.202), (-0.002, 0.809, 0.200))]
    add_part(swept_tube("ear_helix_" + sname, helix_pts, 0.0054, radial=10, samples_per_seg=5, end_radius=0.0040),
             "clay_skin", "swept tube (slim C-shaped helix rim, radius 0.0054->0.0040, radial 10, samples 5, x +-0.200..0.207 in front of the base plate, lower tip meets the lobe)")
    anti_pts = [(side * x, y, z) for (y, z, x) in (
        (0.020, 0.863, 0.2025), (0.011, 0.853, 0.2020), (0.008, 0.841, 0.2015), (0.012, 0.827, 0.2010))]
    add_part(swept_tube("ear_antihelix_" + sname, anti_pts, 0.0036, radial=10, samples_per_seg=5, end_radius=0.0030),
             "clay_skin", "swept tube (slim antihelix inner ridge, radius 0.0036->0.0030, radial 10, samples 5, curved path (y,z) +0.020/0.863 -> 0.011/0.853 -> 0.008/0.841 -> 0.012/0.827, x +-0.2010..0.2025, 0.003~0.004 behind the helix and above the concha)")
    add_part(ellipsoid("ear_concha_" + sname, 1.0, (side * 0.1980, 0.003, 0.837),
                       scale=(0.0028, 0.0105, 0.0135), rot=erot, segments=12, rings=8),
             "clay_blush", "ellipsoid (single shallow oval concha hollow, clay_blush #EBC3BB, scale 0.0028x0.0105x0.0135, center +-0.1980/0.003/0.837, recessed behind the ridge plane)")
    add_part(ellipsoid("ear_tragus_" + sname, 0.0052, (side * 0.203, -0.011, 0.841),
                       scale=(0.72, 0.80, 1.00), segments=10, rings=8),
             "clay_skin", "ellipsoid (tragus, r 0.0052, scale 0.72x0.80x1.00, center +-0.203/-0.011/0.841)")
    add_part(ellipsoid("ear_lobe_" + sname, 0.0105, (side * 0.198, -0.002, 0.811),
                       scale=(0.80, 0.90, 1.00), segments=12, rings=8),
             "clay_skin", "ellipsoid (earlobe droplet, r 0.0105, scale 0.80x0.90x1.00, center +-0.198/-0.002/0.811, top overlaps the helix lower tip)")
for side, sname in ((1.0, "r"), (-1.0, "l")):
    add_part(ellipsoid("pearl_" + sname, 0.0048, (side * 0.1985, -0.012, 0.800), segments=12, rings=8),
             "clay_pearl", "sphere (small pearl stud earring, r 0.0048, flush on the front-bottom of the earlobe at +-0.1985/-0.012/0.800)")

# Nose (v9 rebuild): one continuous single loft from the glabella (EYE_Z+0.020=0.898) down past the tip to
# just below NOSE_Z-0.018=0.798; no separate tip/wing/columella blobs. NOSE_Z 0.816.
NOSE_BRIDGE_TOP = EYE_Z + 0.020   # 0.898
NOSE_BRIDGE_LOW = NOSE_Z - 0.018  # 0.798
# Keyframes (z, value): half-width 0.027(under)->0.034(tip)->0.020(bridge)->0.008(glabella);
# forward protrusion 0.010(under)->0.030(tip)->0.003(glabella).
NOSE_W_KEYS = ((0.798, 0.027), (NOSE_Z, 0.034), (NOSE_Z + 0.032, 0.020), (0.898, 0.008))
NOSE_P_KEYS = ((0.798, 0.010), (NOSE_Z, 0.030), (0.898, 0.003))


def _lerp_keys(keys, z):
    if z <= keys[0][0]:
        return keys[0][1]
    if z >= keys[-1][0]:
        return keys[-1][1]
    for i in range(len(keys) - 1):
        z0, v0 = keys[i]
        z1, v1 = keys[i + 1]
        if z0 <= z <= z1:
            u = (z - z0) / (z1 - z0)
            u = u * u * (3.0 - 2.0 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def _nose_bridge_ring(t):
    # t = 0 at the low/under-tip end (NOSE_Z-0.018), t = 1 at the top/glabella end (EYE_Z+0.020).
    z = NOSE_BRIDGE_LOW + (NOSE_BRIDGE_TOP - NOSE_BRIDGE_LOW) * t
    face_y = head_surface_y(0.0, z)
    w = _lerp_keys(NOSE_W_KEYS, z)
    p = _lerp_keys(NOSE_P_KEYS, z)
    d = 0.0050 + 0.45 * (w - 0.0080)   # half-thickness proportional to half-width
    # close the under-tip end: reduce the forward protrusion over the last 14% of the loft (t 0..0.14)
    p *= 0.18 + 0.82 * sstep(0.0, 0.14, t)
    # sink the top of the bridge 0.006 back into the glabella so it melts smoothly between the brows
    blend = 0.0060 * sstep(0.45, 1.0, t)
    return z, face_y + d - p + blend, w, d


def nose_bridge_mesh(name, rings=18, segments=16):
    verts = []
    for i in range(rings):
        t = i / float(rings - 1)
        z, cy, w, d = _nose_bridge_ring(t)
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append((w * math.cos(th), cy + d * math.sin(th), z))
    faces = []
    for i in range(rings - 1):
        for s in range(segments):
            s1 = (s + 1) % segments
            a0 = i * segments + s
            a1 = i * segments + s1
            b0 = (i + 1) * segments + s
            b1 = (i + 1) * segments + s1
            faces.append((a0, a1, b1, b0))
    z0, cy0, _w0, _d0 = _nose_bridge_ring(0.0)
    z1, cy1, _w1, _d1 = _nose_bridge_ring(1.0)
    i0 = len(verts)
    verts.append((0.0, cy0, z0))
    i1 = len(verts)
    verts.append((0.0, cy1, z1))
    last = (rings - 1) * segments
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((i0, s1, s))
        faces.append((i1, last + s, last + s1))
    return mesh_object(name, verts, faces)


add_part(nose_bridge_mesh("nose_bridge"), "clay_skin",
         "single loft (v9 nose: one continuous clay piece from the glabella to under the tip, 18 z rings z NOSE_Z-0.018..EYE_Z+0.020=0.798..0.898, half-width keys 0.027(under)->0.034(tip NOSE_Z)->0.020(bridge)->0.008(glabella), forward protrusion keys 0.010(under)->0.030(tip)->0.003(glabella), half-thickness proportional 0.0050+0.45*(w-0.008), under-tip protrusion tapered closed over t 0..0.14, top sunk 0.006 into the glabella, 16-seg ellipse, back buried in face, end caps)")

# Eyes (v9 rebuild): buried-bead concentric spheres (front = local -Y) with partial-sphere eyelid caps.
# Local eye origin P = face surface - normal*0.0012; front face offsets are measured from P:
#   sclera   r (0.048, 0.048, 0.048)  center y +0.026  -> front y = +0.026 - 0.048 = -0.0220 (protrudes 0.022)
#   iris_rim r (0.021, 0.018, 0.021)  front y = -0.0220 - 0.0015 = -0.0235 -> center y = -0.0235 + 0.018 = -0.0055
#   iris     r (0.0175, 0.016, 0.0175) front y = -0.0235 - 0.0015 = -0.0250 -> center y = -0.0250 + 0.016 = -0.0090
#   pupil    r (0.0145, 0.011, 0.0145) front y = -0.0250 - 0.0015 = -0.0265 -> center y = -0.0265 + 0.011 = -0.0155
# Eyelid caps: concentric partial-sphere shell radius 0.0505 around the sclera center (0, +0.026, 0):
# upper +Z polar cap 0..1.32 rad, lower -Z polar cap 0..0.49 rad, clay_skin. No lash tube.
EYE_CENTER_X = 0.082
EYE_EMBED = 0.0012
for side, sname in ((1.0, "r"), (-1.0, "l")):
    ex = EYE_CENTER_X * side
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

    eye_layer("sclera_" + sname, "clay_sclera", (0.048, 0.048, 0.048), (0.0, 0.026, 0.0), 20, 12,
              "sphere (buried bead clay sclera r 0.048, local center (0,+0.026,0) -> front y -0.022 (protrudes 0.022), face-normal aligned, eye origin embedded 0.0012 into the face)")
    eye_layer("iris_rim_" + sname, "clay_iris_rim", (0.021, 0.018, 0.021), (0.0, -0.0055, 0.0), 16, 10,
              "ellipsoid (muted olive-grey iris rim #5C5742, radii 0.021x0.018x0.021, local center (0,-0.0055,0) -> front y -0.0235, 0.0015 ahead of sclera front)")
    eye_layer("iris_" + sname, "clay_iris_hazel", (0.0175, 0.016, 0.0175), (0.0, -0.0090, 0.0), 16, 10,
              "ellipsoid (grey-hazel iris #8F8A68, radii 0.0175x0.016x0.0175, local center (0,-0.0090,0) -> front y -0.0250, 0.0015 ahead of rim front)")
    eye_layer("pupil_" + sname, "clay_pupil", (0.0145, 0.011, 0.0145), (0.0, -0.0155, 0.0), 16, 10,
              "ellipsoid (warm dark brown pupil, radii 0.0145x0.011x0.0145, local center (0,-0.0155,0) -> front y -0.0265, 0.0015 ahead of iris front)")
    hi_x, hi_z = -0.0052, 0.0052
    iris_cy, iris_ry, iris_rx, iris_rz = -0.0090, 0.016, 0.0175, 0.0175
    under = math.sqrt(max(1.0 - (hi_x / iris_rx) ** 2 - (hi_z / iris_rz) ** 2, 1e-6))
    iris_surf_y = iris_cy - iris_ry * under
    hi_cy = (iris_surf_y - 0.0005) + 0.0010
    eye_layer("eye_hi_" + sname, "clay_pearl", (0.0034, 0.0012, 0.0038), (hi_x, hi_cy, hi_z), 10, 7,
              "ellipsoid (single lively pearl eye highlight on the iris sphere front, upper-left spot (-0.0052,+0.0052), y %.5f = iris surface %.5f + 0.0005, 0.0034x0.0012x0.0038)" % (hi_cy, iris_surf_y))
    # eyelid caps: partial-sphere patches radius 0.0505 concentric with the sclera center (0,+0.026,0)
    lid_center = (0.0, 0.026, 0.0)
    add_part(sphere_cap_mesh("upper_lid_" + sname, 0.0505, eye_center(lid_center), rot_xyz, 1.32, 1.0, 20, 8),
             "clay_skin",
             "partial sphere cap (clay_skin upper eyelid patch, radius 0.0505 around sclera center (0,+0.026,0), +Z polar cap 0..1.32 rad, 20x8, front margin z +0.0125)")
    add_part(sphere_cap_mesh("lower_lid_" + sname, 0.0505, eye_center(lid_center), rot_xyz, 0.49, -1.0, 20, 8),
             "clay_skin",
             "partial sphere cap (clay_skin lower eyelid patch, radius 0.0505 around sclera center (0,+0.026,0), -Z polar cap 0..0.49 rad, 20x8, front margin z -0.0446)")

def merged_ellipsoid_mesh(name, items):
    # Deterministic merged ellipsoid spots: items = [(location, radii, rot_xyz, segments, rings), ...]
    verts = []
    faces = []
    for (loc, radii, rot, segments, rings) in items:
        place = make_placer(radii, rot, loc)
        base = len(verts)
        verts.append(place(0.0, 0.0, 1.0))
        for r in range(1, rings):
            phi = math.pi * r / rings
            z = math.cos(phi)
            rr = math.sin(phi)
            for s in range(segments):
                th = 2.0 * math.pi * s / segments
                verts.append(place(rr * math.cos(th), rr * math.sin(th), z))
        verts.append(place(0.0, 0.0, -1.0))
        top = base
        bot = len(verts) - 1
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((top, base + 1 + s, base + 1 + s1))
        for r in range(rings - 2):
            row = base + 1 + r * segments
            nxt = row + segments
            for s in range(segments):
                s1 = (s + 1) % segments
                faces.append((row + s, nxt + s, nxt + s1, row + s1))
        last = base + 1 + (rings - 2) * segments
        for s in range(segments):
            s1 = (s + 1) % segments
            faces.append((bot, last + s1, last + s))
    return mesh_object(name, verts, faces)


# Pressed clay-strip brows (v9 rebuild fix): 17 overlapping flat ellipsoid spots along the arch path (same
# path/arch as before: bx +-(0.034+0.104u), bz EYE_Z+0.052+0.0130 sin(pi u)^1.1 +0.0025u), oriented by the
# head surface normal (thin axis, radius 0.0020) and tangent (long axis, radius 0.0130->0.0105 so the
# 17 spots overlap into one continuous strip); spot centers buried 0.0012 inside the face along the
# normal so the edges sink in. clay_brow_mouth #8A5138.
for side, sname in ((1.0, "r"), (-1.0, "l")):
    arch = []
    for i in range(17):
        u = i / 16.0
        bx = side * (0.034 + 0.104 * u)
        bz = EYE_Z + 0.052 + 0.0130 * (math.sin(math.pi * u) ** 1.1) + 0.0025 * u
        arch.append((bx, bz, u))
    brow_items = []
    for i, (bx, bz, u) in enumerate(arch):
        sp = head_surface_point(bx, bz)
        _, n = head_normal(bx, bz)
        n = n.normalized()
        p0 = head_surface_point(arch[max(i - 1, 0)][0], arch[max(i - 1, 0)][1])
        p1 = head_surface_point(arch[min(i + 1, 16)][0], arch[min(i + 1, 16)][1])
        t = (p1 - p0).normalized()
        b = t.cross(n)
        if b.length < 1e-6:
            b = Vector((0.0, 0.0, 1.0))
        b.normalize()
        t = n.cross(b).normalized()
        rm = Matrix((t, n, b)).transposed()
        re = rm.to_euler()
        rt = 0.0130 - 0.0025 * u
        rw = 0.0078 - 0.0030 * u
        rn = 0.0020
        loc = sp - n * 0.0012
        brow_items.append(((loc.x, loc.y, loc.z), (rt, rn, rw), (re.x, re.y, re.z), 10, 6))
    add_part(merged_ellipsoid_mesh("brow_" + sname, brow_items), "clay_brow_mouth",
             "merged flat ellipsoid brow strip (pressed clay band, 17 overlapping spots along bx +-(0.034+0.104u), bz EYE_Z+0.052+0.0130 sin(pi u)^1.1 +0.0025u, tangent radius 0.0130->0.0105, face-normal thickness radius 0.0020, width radius 0.0078->0.0048, centers buried 0.0012 along the normal, head normal/tangent oriented, 10x6, clay_brow_mouth #8A5138)")

# Mouth (v9 rebuild): closed natural no-teeth smile — smaller softer rose lips (LIP_HALF 0.0440, LIP_LOWER_HALF 0.0420, MOUTH_HALF 0.0380, thickness x0.85, clay_lips #D99A84),
# corners lifted +0.0100 (slightly warmer smile), thinner upper lip / fuller lower lip, natural cupid's-bow,
# very thin soft clay_brow_mouth mouth_line radius 0.0004 between the lips; no teeth and no mouth interior part.
LIP_HALF = 0.0440
LIP_LOWER_HALF = 0.0420
MOUTH_HALF = 0.0380
SMILE_LIFT = 0.0100
LIP_UPPER_W = 0.00595
LIP_UPPER_T = 0.00799
LIP_LOWER_W = 0.00884
LIP_LOWER_T = 0.01012


def mouth_line_z(x):
    um = max(-1.0, min(1.0, x / MOUTH_HALF))
    return LIP_Z + SMILE_LIFT * (um * um)


def smile_lip_mesh(name, half, width_r, thick_r, is_upper, radial=14):
    # Symmetric flattened closed-lip ribbon swept along x; width_r = vertical half-height, thick_r = depth
    # half-thickness toward the face normal (-Y). Both corners taper to a thin rounded tip.
    n = 17
    centers = []
    wr_list = []
    tr_list = []
    out_dirs = []
    for i in range(n):
        t = i / float(n - 1)
        x = -half + 2.0 * half * t
        u = x / half
        au = abs(u)
        wf = 0.28 + 0.72 * (1.0 - au ** 1.9)
        tf = 0.42 + 0.58 * (1.0 - au ** 1.9)
        line_z = mouth_line_z(x)
        if is_upper:
            bow = 0.0014 * (1.0 - u * u) * math.cos(2.0 * math.pi * x / 0.044)
            cz = line_z + width_r * wf + 0.0001 - bow
            cy = head_surface_y(x, cz) - 0.0048
        else:
            cz = line_z - 0.0001 - width_r * wf
            cy = head_surface_y(x, cz) - 0.0056
        centers.append(Vector((x, cy, cz)))
        wr_list.append(width_r * wf)
        tr_list.append(thick_r * tf)
        out_dirs.append(Vector((0.0, -1.0, 0.0)))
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
        nrm = out_dirs[i] - tv * out_dirs[i].dot(tv)
        if nrm.length < 1e-6:
            nrm = Vector((0.0, 0.0, 1.0)) - tv * tv.z
        nrm.normalize()
        w = tv.cross(nrm)
        w.normalize()
        wr = wr_list[i]
        tr = tr_list[i]
        for j in range(radial):
            th = 2.0 * math.pi * j / radial
            q = p + w * (math.cos(th) * wr) + nrm * (math.sin(th) * tr)
            verts.append((q.x, q.y, q.z))
    faces = []
    for i in range(n - 1):
        for j in range(radial):
            j1 = (j + 1) % radial
            faces.append((i * radial + j, i * radial + j1, (i + 1) * radial + j1, (i + 1) * radial + j))
    c0 = centers[0] - tangents[0] * (tr_list[0] * 0.55)
    c1 = centers[-1] + tangents[-1] * (tr_list[-1] * 0.55)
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


add_part(smile_lip_mesh("lip_upper", LIP_HALF, LIP_UPPER_W, LIP_UPPER_T, True, radial=14),
         "clay_lips", "symmetric flattened lock (closed soft cupid's-bow upper lip, clay_lips #D99A84, half-width +-0.0440, width_r 0.00595, thick_r 0.00799, corners taper 0.28/0.42, bow 0.0014, center seam lifted +0.0100 at corners)")
add_part(smile_lip_mesh("lip_lower", LIP_LOWER_HALF, LIP_LOWER_W, LIP_LOWER_T, False, radial=14),
         "clay_lips", "symmetric flattened lock (closed fuller lower lip, clay_lips #D99A84, half-width +-0.0420, width_r 0.00884, thick_r 0.01012, corners taper 0.28/0.42, meets the upper lip at the mouth line, corners lifted +0.0100)")
mouth_line_pts = []
for i in range(11):
    u = -1.0 + 2.0 * i / 10.0
    sx = MOUTH_HALF * u
    sz = mouth_line_z(sx)
    off = 0.0052 + 0.0056 * (1.0 - abs(u) ** 2.2)
    sy = head_surface_y(sx, sz) - off
    mouth_line_pts.append((sx, sy, sz))
add_part(swept_tube("mouth_line", mouth_line_pts, 0.0004, radial=6, samples_per_seg=4, end_radius=0.0004),
         "clay_brow_mouth", "swept tube (very thin soft clay_brow_mouth #8A5138 closed-smile line between the lips, half-width +-0.0380, corners lifted +0.0100, radius 0.0004, 11 points)")

# ---- Freckles (v9 rebuild): one merged part of 60 subtle small flat ellipsoid spots widely scattered on the face
# Deterministic fixed coordinate list (no random module): x, z, half-width x, half-height z, roll deg. The fixed base
# scatter is remapped deterministically onto the narrower/longer v3 face (x * 0.85, z relative to eye * 1.10) and
# the spot sizes trimmed (x 0.0010..0.0024, z 0.0009..0.0020). Sparse spots across nose bridge/upper sides, both
# cheeks/zygomatic area, forehead, temples and a few on the chin; no under-eye clusters, no freckle clusters.
FRECKLE_SPOTS = [
    # nose bridge / upper bridge (8, sparse asymmetric)
    (0.006, 0.872, 0.0016, 0.0013, 0.2), (-0.009, 0.856, 0.0014, 0.0012, -0.3),
    (0.012, 0.842, 0.0018, 0.0014, 0.1), (-0.014, 0.834, 0.0016, 0.0013, -0.2),
    (0.018, 0.862, 0.0015, 0.0012, 0.4), (-0.020, 0.873, 0.0014, 0.0011, -0.1),
    (0.007, 0.888, 0.0013, 0.0011, 0.0), (-0.005, 0.904, 0.0015, 0.0012, 0.2),
    # nose sides / bridge-to-cheek transition (6)
    (0.022, 0.824, 0.0018, 0.0014, 0.3), (-0.018, 0.818, 0.0016, 0.0013, -0.2),
    (0.034, 0.836, 0.0020, 0.0015, 0.1), (-0.031, 0.832, 0.0019, 0.0014, -0.4),
    (0.041, 0.846, 0.0017, 0.0013, 0.2), (-0.038, 0.820, 0.0015, 0.0012, -0.1),
    # right cheek / zygomatic, wide irregular scatter (12)
    (0.050, 0.838, 0.0020, 0.0015, 0.2), (0.058, 0.824, 0.0024, 0.0018, -0.2),
    (0.066, 0.842, 0.0016, 0.0013, 0.3), (0.075, 0.816, 0.0021, 0.0016, 0.1),
    (0.083, 0.834, 0.0026, 0.0019, -0.3), (0.090, 0.808, 0.0018, 0.0014, 0.4),
    (0.098, 0.841, 0.0015, 0.0012, 0.0), (0.106, 0.821, 0.0023, 0.0017, -0.1),
    (0.114, 0.837, 0.0019, 0.0015, 0.2), (0.121, 0.812, 0.0027, 0.0020, -0.4),
    (0.129, 0.829, 0.0017, 0.0013, 0.1), (0.138, 0.803, 0.0020, 0.0015, 0.3),
    # left cheek / zygomatic, wide irregular scatter (12)
    (-0.047, 0.825, 0.0019, 0.0015, -0.2), (-0.055, 0.840, 0.0023, 0.0017, 0.3),
    (-0.063, 0.811, 0.0016, 0.0013, -0.1), (-0.072, 0.833, 0.0025, 0.0018, 0.2),
    (-0.079, 0.818, 0.0020, 0.0015, -0.3), (-0.087, 0.842, 0.0015, 0.0012, 0.1),
    (-0.094, 0.807, 0.0022, 0.0017, 0.4), (-0.103, 0.828, 0.0018, 0.0014, -0.2),
    (-0.111, 0.813, 0.0026, 0.0020, 0.0), (-0.119, 0.836, 0.0016, 0.0013, -0.3),
    (-0.128, 0.800, 0.0021, 0.0016, 0.2), (-0.136, 0.822, 0.0017, 0.0014, -0.1),
    # forehead, uneven scatter (10)
    (0.028, 0.922, 0.0017, 0.0013, 0.2), (-0.042, 0.934, 0.0015, 0.0012, -0.2),
    (0.054, 0.914, 0.0020, 0.0015, 0.3), (-0.068, 0.925, 0.0018, 0.0014, -0.1),
    (0.076, 0.941, 0.0014, 0.0011, 0.4), (-0.031, 0.954, 0.0016, 0.0013, -0.3),
    (0.018, 0.946, 0.0013, 0.0011, 0.0), (-0.090, 0.910, 0.0019, 0.0015, 0.1),
    (0.097, 0.921, 0.0015, 0.0012, -0.2), (-0.008, 0.968, 0.0012, 0.0010, 0.2),
    # temples (6)
    (0.112, 0.898, 0.0018, 0.0014, 0.2), (0.132, 0.882, 0.0015, 0.0012, -0.1),
    (-0.118, 0.892, 0.0017, 0.0013, -0.2), (-0.140, 0.876, 0.0014, 0.0011, 0.3),
    (0.146, 0.905, 0.0013, 0.0011, 0.1), (-0.104, 0.909, 0.0016, 0.0013, 0.0),
    # a few on the chin / jaw (6)
    (0.016, 0.712, 0.0018, 0.0014, 0.2), (-0.024, 0.720, 0.0016, 0.0013, -0.2),
    (0.005, 0.696, 0.0020, 0.0015, 0.1), (-0.044, 0.708, 0.0015, 0.0012, -0.1),
    (0.038, 0.724, 0.0014, 0.0011, 0.3), (-0.008, 0.734, 0.0013, 0.0010, 0.0),
]
freckle_items = []
for fi, (fx, fz, frx, frz, froll) in enumerate(FRECKLE_SPOTS):
    nfx = fx * 0.85
    nfz = EYE_Z + (fz - 0.882) * 1.10
    nfrx = min(0.0024, max(0.0010, frx * 0.88))
    nfrz = min(0.0020, max(0.0009, frz * 0.90))
    fp = head_surface_point(nfx, nfz)
    _, fn = head_normal(nfx, nfz)
    qf = fn.to_track_quat("-Y", "Z")
    rm = qf.to_matrix() @ Matrix.Rotation(math.radians(froll), 3, "Y")
    re = rm.to_euler()
    floc = fp + fn * 0.00012
    fth = 0.00046 + 0.00012 * (((fi * 5) % 3) / 2.0)
    freckle_items.append(((floc.x, floc.y, floc.z), (nfrx, fth, nfrz), (re.x, re.y, re.z), 7, 3))
add_part(merged_ellipsoid_mesh("freckles", freckle_items), "clay_freckle",
         "merged flat ellipsoid freckle spots (%d spots, clay_freckle #E3B49C, fixed v4 scatter x*0.85 / relative z*1.10, half-width 0.0010..0.0024, half-height 0.0009..0.0018, half-thickness 0.00046..0.00058, face-flush center +0.00012 normal, segments 7 rings 3, scattered on nose bridge/sides + both cheeks/zygomatic + forehead + temples + chin, no under-eye clusters)" % len(FRECKLE_SPOTS))

# ---- Clay hair (v9 rebuild, 83 parts) -------------------------------------------------------
# Center-part wavy calmer copper hair over a warm copper-brown deep under-cap (clay_hair_deep #9E5C3B):
#   base cap 1 + crown clumps 17 + outer 3-lobe long locks 16 + mid 2-lobe layer locks 8 +
#   inner deep locks 5 + face-side layer locks 4 + chest-front wavy locks 8 + surface strand ribs 16 +
#   fine strand ribs 8 = 83 parts (copper #D98A5F except cap + inner deep locks; 17 crown clumps; flyaways removed).
add_part(hair_cap_mesh("hair_cap"), "clay_hair_deep",
         "warm copper-brown deep under-scalp cap (clay_hair_deep #9E5C3B, 1.050x deformed scalp, 120 az segments x 36 rings, thin center-part groove depth -0.0030 width 0.010 from forehead hairline over crown, smooth hairline front 55.5/temple 83/side 89/back 131 deg, boundary tucked -0.004 inside head)")


def _mirror_lock(d):
    # Exact bilateral mirror across x=0: phi -> 180-phi, tangential phase -> phase+pi, swirl -> -swirl,
    # radial wave (radial_amp/cycles2/phase2) and layer offset mirror unchanged.
    m = dict(d)
    m["phi"] = 180.0 - d["phi"]
    m["phase"] = (d["phase"] + math.pi) % (2.0 * math.pi)
    m["swirl"] = -d["swirl"]
    return m


def snap_cap_point(p, offset=0.0):
    d = (Vector(p) - HEAD_C).normalized()
    az = math.degrees(math.atan2(d.y, d.x))
    pol = math.degrees(math.acos(max(-1.0, min(1.0, d.z))))
    return hair_scalp_point(az, pol, offset), d


def path_lobe_lock_mesh(name, centers, wr_list, tr_list, out_dirs, radial=16, lobes=3, groove=0.22,
                        lobe_phase=math.pi / 2.0, head_scale=0.75, tail_scale=0.75):
    # Swept multi-lobe lock along explicit centers with per-sample outward normals (radial from the head
    # or body axis); section radius scales by 1 + groove*cos(lobes*theta + lobe_phase) so lobes=3 gives a
    # ridge facing out (theta=90 deg) and grooves on both shoulders.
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
        nrm = out_dirs[i] - tv * out_dirs[i].dot(tv)
        if nrm.length < 1e-6:
            ax = Vector((0.0, 0.0, 1.0)) if abs(tv.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            nrm = ax - tv * ax.dot(tv)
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


def lock_taper_factors(t, root=0.55, end_w=0.42, end_t=0.40, shrink0=0.58):
    grow = root + (1.0 - root) * sstep(0.0, 0.20, t)
    shrink = sstep(shrink0, 1.0, t)
    return grow * (1.0 + (end_w - 1.0) * shrink), grow * (1.0 + (end_t - 1.0) * shrink)


# --- 2. Crown clumps (17, copper): 3-lobe locks snapped along the cap surface, rewritten around the
# center part x = 0 (v9 rebuild): pairs r01..r04 / l01..l04 start on the part meridian from the front
# hairline (root buried inside the hairline) over the crown to the back and sweep out to the front-side, side
# and side-back; pairs b01..b04 start on the back part meridian and cover the upper back; bridging pair
# r05/l05 covers the upper side-back gap. Reshape additions: single centered front bridge c01 runs down the front
# center meridian (az -90, pol 4..52) from the front crown pole over the exposed cap so the top-front center
# valley and forehead-top V gap are covered by one broad smooth copper clump (tapering to a soft point at the
# hairline, leaving only the thin part crease elsewhere), and bridging pair r06/l06 fills the front-side
# wedge gap between r02/r03/r04 and the long locks (az ~ -20, pol 59..68). r02/l02 sweeps slightly more across
# the front-side. Left clumps mirror the right ones across x = 0 (c01 is a single centered clump). Wider late
# taper (end 0.46/0.42 from t=0.60) keeps neighboring clumps overlapped. Hairline roots tuck 0.008 under the
# cap (factor 0.42..0.46) while crown-pole roots (start pol <= 20 deg) keep their +0.0012 root lift; near the
# pole the center-part clearance switches to -0.050 (overlap across x = 0) so the clump width is never pinched
# and the crown top is one smooth dome with no center groove, notch, cap gap or V/M peak. Tapered tips embed
# beneath the cap before the hairline; radial 14, n=22.
def scalp_dir(az_deg, pol_deg, scale=0.31):
    a = math.radians(az_deg)
    th = math.radians(pol_deg)
    d = Vector((math.sin(th) * math.cos(a), math.sin(th) * math.sin(a), math.cos(th)))
    return HEAD_C + d * scale


def resample_path(ctrl, n):
    smp = catmull_rom(ctrl, 6)
    out = []
    m = len(smp)
    for i in range(n):
        f = i * (m - 1) / float(n - 1)
        k = int(math.floor(f))
        k2 = min(k + 1, m - 1)
        u = f - k
        out.append(smp[k].lerp(smp[k2], u))
    return out


def _mirror_azpol(pts):
    return [(180.0 - az, pol) for (az, pol) in pts]


_CROWN_R01 = [(-86.0, 43.0), (-79.0, 40.5), (-64.0, 39.0), (-51.5, 44.5), (-46.8, 56.5), (-45.0, 62.0)]
_CROWN_R02 = [(-87.0, 30.0), (-75.0, 29.5), (-61.0, 37.0), (-47.0, 47.0), (-36.0, 58.0), (-25.0, 70.0), (-13.0, 82.0)]
_CROWN_R03 = [(-86.0, 11.0), (-69.0, 14.5), (-47.0, 26.0), (-26.0, 41.5), (-6.0, 60.0), (4.0, 80.0)]
_CROWN_R04 = [(-86.0, 1.2), (-60.0, 8.5), (-33.0, 21.0), (-8.0, 37.0), (16.0, 56.0), (34.0, 78.0)]
_CROWN_B01 = [(88.0, 1.2), (66.0, 16.0), (45.0, 34.0), (26.0, 53.0), (12.0, 73.0), (4.0, 88.0)]
_CROWN_B03 = [(89.0, 2.0), (80.0, 19.0), (73.0, 40.0), (68.0, 60.0), (66.0, 78.0), (66.0, 92.0)]
_CROWN_R05 = [(-16.0, 2.0), (6.0, 10.0), (28.0, 23.0), (48.0, 37.0), (62.0, 52.0), (68.0, 70.0)]
_CROWN_C01 = [(-90.0, 4.0), (-90.0, 12.0), (-90.0, 22.0), (-90.0, 32.0), (-90.0, 43.0), (-90.0, 52.0)]
_CROWN_R06 = [(-48.0, 43.0), (-39.0, 48.0), (-29.0, 54.0), (-20.0, 62.0), (-9.0, 71.0), (4.0, 82.0)]
CROWN_CLUMPS = [
    ("r01", _CROWN_R01, 0.060, 0.015, 0.0012, 0.0042, 0.44),
    ("r02", _CROWN_R02, 0.062, 0.016, 0.0012, 0.0046, 0.44),
    ("r03", _CROWN_R03, 0.064, 0.017, 0.0012, 0.0048, 0.42),
    ("r04", _CROWN_R04, 0.062, 0.017, 0.0012, 0.0045, 0.42),
    ("r05", _CROWN_R05, 0.064, 0.018, 0.0012, 0.0036, 0.46),
    ("l01", _mirror_azpol(_CROWN_R01), 0.060, 0.015, 0.0012, 0.0042, 0.44),
    ("l02", _mirror_azpol(_CROWN_R02), 0.062, 0.016, 0.0012, 0.0046, 0.44),
    ("l03", _mirror_azpol(_CROWN_R03), 0.064, 0.017, 0.0012, 0.0048, 0.42),
    ("l04", _mirror_azpol(_CROWN_R04), 0.062, 0.017, 0.0012, 0.0045, 0.42),
    ("l05", _mirror_azpol(_CROWN_R05), 0.064, 0.018, 0.0012, 0.0036, 0.46),
    ("c01", _CROWN_C01, 0.076, 0.016, 0.0012, 0.0040, 0.46),
    ("r06", _CROWN_R06, 0.058, 0.015, 0.0012, 0.0030, 0.44),
    ("l06", _mirror_azpol(_CROWN_R06), 0.058, 0.015, 0.0012, 0.0030, 0.44),
    ("b01", _CROWN_B01, 0.062, 0.016, 0.0012, 0.0046, 0.44),
    ("b02", _mirror_azpol(_CROWN_B01), 0.062, 0.016, 0.0012, 0.0046, 0.44),
    ("b03", _CROWN_B03, 0.064, 0.017, 0.0012, 0.0048, 0.44),
    ("b04", _mirror_azpol(_CROWN_B03), 0.064, 0.017, 0.0012, 0.0048, 0.44),
]
CROWN_LOBES = 3
CROWN_GROOVE = 0.18
CROWN_PHASE = math.pi / 2.0
CROWN_SAMPLES = 22
CROWN_RADIAL = 14
CROWN_END_W = 0.46
CROWN_END_T = 0.42
CROWN_END_LIFT = 0.0012
CROWN_TAPER_START = 0.60
CROWN_TAPER_END = 0.90
CROWN_EMBED_START = 0.90
CROWN_EMBED_DEPTH = 0.008
CROWN_ROOT_EMBED = 0.008
CROWN_PART_CLEAR = 0.0020   # half-width of the fine continuous center-part groove exposed between L/R roots
CROWN_STORE = []
for cname, ctrl_azpol, cw, ct, off_base, off_peak, croot in CROWN_CLUMPS:
    ctrl = [scalp_dir(az, pol) for (az, pol) in ctrl_azpol]
    smp = resample_path(ctrl, CROWN_SAMPLES)
    if len(smp) != CROWN_SAMPLES:
        raise RuntimeError("crown sample count mismatch %s %d" % (cname, len(smp)))
    centers = []
    out_dirs = []
    wr_list = []
    tr_list = []
    root_embed = CROWN_ROOT_EMBED if ctrl_azpol[0][1] > 20.0 else 0.0
    for i, cp in enumerate(smp):
        t = i / float(CROWN_SAMPLES - 1)
        # Lift rises gently off the part root, peaks mid-clump, tapers to a narrow tip, then embeds below the cap
        # over the last 18% so the tapered tip disappears into the cap/hairline instead of leaving an angular
        # cut end or dark hole. The root is only tucked 0.004 under the cap so the wide roots overlap.
        sink = sstep(CROWN_TAPER_END, 1.0, t)
        lift = (off_base + off_peak * (math.sin(math.pi * t) ** 0.8)) * (1.0 - sink) + CROWN_END_LIFT * sink
        lift -= CROWN_EMBED_DEPTH * sstep(CROWN_EMBED_START, 1.0, t)
        lift -= root_embed * (1.0 - sstep(0.0, 0.10, t))
        q, d = snap_cap_point(cp, lift)
        grow = croot + (1.0 - croot) * sstep(0.0, 0.16, t)
        taper = sstep(CROWN_TAPER_START, CROWN_TAPER_END, t)
        wr = cw * grow * (1.0 - (1.0 - CROWN_END_W) * taper)
        tr = ct * grow * (1.0 - (1.0 - CROWN_END_T) * taper)
        if cname == "c01":
            # c01 is a broad centered front shield over the top/front V region; taper its lower end to a
            # soft pointed lock so it melts into the forehead hairline without a blunt tab.
            tipcut = sstep(0.55, 0.97, t)
            wr *= 1.0 - 0.88 * tipcut
            tr *= 1.0 - 0.55 * tipcut
        centers.append(q)
        out_dirs.append(d)
        wr_list.append(wr)
        tr_list.append(tr)
    # Center part (v9 rebuild): the front root clumps (y <= -0.10, forehead hairline/upper forehead) are
    # allowed to overlap across x = 0 so the cap/forehead skin never opens as a spike or wedge at the part;
    # the clearance then blends smoothly over y -0.10..-0.03 to the fine CROWN_PART_CLEAR 0.0020 groove
    # (~0.004 wide) over the crown, which reads as one thin continuous part crease instead of a deep gap.
    for i in range(CROWN_SAMPLES):
        q = centers[i]
        if q.y >= 0.12:
            continue
        tv_a = centers[min(i + 1, CROWN_SAMPLES - 1)] - centers[max(i - 1, 0)]
        if tv_a.length < 1e-9:
            continue
        tv = tv_a.normalized()
        nrm = out_dirs[i] - tv * out_dirs[i].dot(tv)
        if nrm.length < 1e-6:
            nrm = Vector((0.0, 0.0, 1.0)) - tv * tv.z
        nrm.normalize()
        wv = tv.cross(nrm)
        wv.normalize()
        sgn = 1.0 if q.x >= 0.0 else -1.0
        tr_eff = tr_list[i] * (1.0 + CROWN_GROOVE)
        wr_eff = wr_list[i] * (1.0 + CROWN_GROOVE)
        radial_x = abs(nrm.x) * tr_eff
        tangential_x = abs(wv.x) * wr_eff
        if q.y <= -0.10:
            clear_i = -0.050
        elif q.y >= -0.03:
            clear_i = CROWN_PART_CLEAR
        else:
            uf = (q.y + 0.10) / 0.07
            clear_i = -0.050 + (CROWN_PART_CLEAR + 0.050) * uf * uf * (3.0 - 2.0 * uf)
        # Near the crown pole (radial z -> 1) switch the clearance to -0.050 (allow up to 5 cm overlap across
        # x = 0) so the clumps keep full width over the pole and the top silhouette/top surface is one smooth
        # dome with no pinched center groove or notch; the fine center-part groove stays below the crest.
        pole_allow = sstep(0.82, 0.94, out_dirs[i].z)
        if pole_allow > 0.0:
            clear_i = clear_i * (1.0 - pole_allow) - 0.050 * pole_allow
        if cname == "c01":
            # single centered bridge is allowed to span freely across x = 0 (keeps its full width)
            clear_i = -0.200
        if abs(q.x) - clear_i - radial_x < tangential_x:
            allowed_wr = (abs(q.x) - clear_i - radial_x) / max(abs(wv.x) * (1.0 + CROWN_GROOVE), 1e-6)
            if allowed_wr >= 0.0015:
                if allowed_wr < wr_list[i]:
                    wr_list[i] = allowed_wr
            else:
                wr_list[i] = 0.0015
                needed = clear_i + radial_x + abs(wv.x) * wr_list[i] * (1.0 + CROWN_GROOVE) + 0.0004
                if abs(q.x) < needed:
                    q.x += sgn * (needed - abs(q.x))
    CROWN_STORE.append((centers, out_dirs, wr_list, tr_list))
    add_part(path_lobe_lock_mesh("hair_crown_" + cname, centers, wr_list, tr_list, out_dirs, radial=CROWN_RADIAL,
                                 lobes=CROWN_LOBES, groove=CROWN_GROOVE, lobe_phase=CROWN_PHASE),
             "clay_hair_copper",
             "3-lobe crown clump (copper #D98A5F, cap-snapped Catmull path %d samples, center part root buried inside hairline, width_r %.3f, thick_r %.3f, lobes 3 groove %.2f, root lift %.4f, peak %.4f, end lift %.4f, root factor %.2f, root tuck-embed %.3f (hairline roots only, pole roots lifted), taper t=%.2f..%.2f to width %.2f / thick %.2f, tip embed %.3f from t=%.2f, center-part clearance %.4f, radial %d)"
             % (CROWN_SAMPLES, cw, ct, CROWN_GROOVE, off_base, off_peak, CROWN_END_LIFT, croot, root_embed,
                CROWN_TAPER_START, CROWN_TAPER_END, CROWN_END_W, CROWN_END_T, CROWN_EMBED_DEPTH,
                CROWN_EMBED_START, CROWN_PART_CLEAR, CROWN_RADIAL))

# --- 3. Outer long locks (16, copper, 3-lobe section): symmetric phis 14..86 / 94..166 deg, 3-lobe
# cross-section (grooves on both shoulders), slimmer for the narrower head: width_r 0.036..0.044,
# thick_r 0.024..0.028, groove 0.24..0.30, tangential amp 0.028..0.036 + radial S-wave 0.012..0.018,
# swirl +-8..14 deg, z_end 0.44..0.53, alternating +-0.006 layer offsets (base-side parity mirrored so
# left/right stay exact mirrors), n=28, radial=12.
HAIR_LONG_BASE = [
    dict(phi=14.0, z_top=1.08, z_end=0.44, width=0.040, thick=0.025, amp=0.030, cycles=1.8, phase=0.4, swirl=10.0, radial_amp=0.014, cycles2=1.5, phase2=0.6, layer=0.006, groove=0.28),
    dict(phi=24.0, z_top=1.06, z_end=0.47, width=0.044, thick=0.028, amp=0.034, cycles=2.1, phase=2.1, swirl=-12.0, radial_amp=0.016, cycles2=1.2, phase2=2.8, layer=-0.006, groove=0.26),
    dict(phi=34.0, z_top=1.09, z_end=0.50, width=0.037, thick=0.024, amp=0.028, cycles=1.6, phase=4.0, swirl=14.0, radial_amp=0.012, cycles2=1.8, phase2=4.4, layer=0.006, groove=0.30),
    dict(phi=44.0, z_top=1.05, z_end=0.53, width=0.043, thick=0.027, amp=0.036, cycles=2.0, phase=1.1, swirl=-10.0, radial_amp=0.018, cycles2=1.4, phase2=1.7, layer=-0.006, groove=0.24),
    dict(phi=54.0, z_top=1.10, z_end=0.48, width=0.039, thick=0.025, amp=0.030, cycles=2.2, phase=5.2, swirl=12.0, radial_amp=0.014, cycles2=1.6, phase2=5.5, layer=0.006, groove=0.28),
    dict(phi=64.0, z_top=1.07, z_end=0.46, width=0.042, thick=0.026, amp=0.034, cycles=1.7, phase=3.0, swirl=-13.0, radial_amp=0.012, cycles2=1.3, phase2=3.3, layer=-0.006, groove=0.26),
    dict(phi=74.0, z_top=1.06, z_end=0.44, width=0.040, thick=0.025, amp=0.032, cycles=1.9, phase=0.9, swirl=9.0, radial_amp=0.016, cycles2=1.7, phase2=0.2, layer=0.006, groove=0.28),
    dict(phi=86.0, z_top=1.08, z_end=0.45, width=0.036, thick=0.024, amp=0.028, cycles=1.8, phase=2.6, swirl=-8.0, radial_amp=0.014, cycles2=1.4, phase2=2.0, layer=-0.006, groove=0.30),
]
HAIR_LONG = list(HAIR_LONG_BASE) + [_mirror_lock(d) for d in reversed(HAIR_LONG_BASE)]
HAIR_LONG_LOBES = 3
HAIR_LONG_PHASE = math.pi / 2.0
HAIR_LONG_STORE = []
for i, d in enumerate(HAIR_LONG):
    lname = "hair_long_%02d" % i
    n = 28
    centers = hair_wave_points(d["phi"], d["z_top"], d["z_end"], d["amp"], d["cycles"], d["phase"], d["swirl"],
                               n=n, radius_off=d["layer"], root_tuck=0.012,
                               radial_amp=d["radial_amp"], cycles2=d["cycles2"], phase2=d["phase2"])
    wr_list = []
    tr_list = []
    for k in range(n):
        t = k / float(n - 1)
        fw, ft = hair_wave_factors(t, end_w=0.56, end_t=0.46)
        wr_list.append(d["width"] * fw)
        tr_list.append(d["thick"] * ft)
    HAIR_LONG_STORE.append((centers, wr_list, tr_list))
    add_part(ellipse_lock_mesh(lname, centers, wr_list, tr_list, radial=12, lobes=HAIR_LONG_LOBES,
                               groove=d["groove"], lobe_phase=HAIR_LONG_PHASE),
             "clay_hair_copper",
             "3-lobe long wave lock (outer layer, copper #D98A5F, phi %.1f deg, z_top %.2f, z_end %.2f, layer %+.3f, width_r %.3f, thick_r %.3f, lobes 3 groove %.2f, tangent amp %.3f cycles %.1f, radial S-wave %.3f cycles2 %.1f, swirl %+.0f deg, n=28, radial=12)"
             % (d["phi"], d["z_top"], d["z_end"], d["layer"], d["width"], d["thick"], d["groove"],
                d["amp"], d["cycles"], d["radial_amp"], d["cycles2"], d["swirl"]))

# --- 4. Mid layer locks (8, copper, 2-lobe section groove 0.21): half-step phis between outer locks,
# rooted near the temple/temporal hairline inside the cap, radial profile +0.012..0.016 over the outer
# locks, short layered ends with a small end curl; n=20, radial=10 (kept).
HAIR_MID_BASE = [
    dict(phi=19.0, z_top=1.02, z_end=0.54, width=0.028, thick=0.020, amp=0.020, cycles=1.6, phase=0.8, swirl=10.0, radial_amp=0.012, cycles2=1.4, phase2=0.9, radial_off=0.015, end_curl=0.012),
    dict(phi=39.0, z_top=1.06, z_end=0.62, width=0.030, thick=0.022, amp=0.024, cycles=1.8, phase=2.4, swirl=-11.0, radial_amp=0.014, cycles2=1.2, phase2=2.6, radial_off=0.016, end_curl=0.010),
    dict(phi=59.0, z_top=1.00, z_end=0.56, width=0.026, thick=0.018, amp=0.018, cycles=1.5, phase=4.1, swirl=12.0, radial_amp=0.010, cycles2=1.6, phase2=4.3, radial_off=0.012, end_curl=0.014),
    dict(phi=80.0, z_top=0.98, z_end=0.52, width=0.032, thick=0.024, amp=0.022, cycles=1.7, phase=5.0, swirl=-9.0, radial_amp=0.013, cycles2=1.3, phase2=5.1, radial_off=0.014, end_curl=0.011),
]
HAIR_MID = list(HAIR_MID_BASE) + [_mirror_lock(d) for d in reversed(HAIR_MID_BASE)]
for i, d in enumerate(HAIR_MID):
    mname = "hair_mid_%02d" % i
    add_part(hair_wave_lock(mname, d["phi"], d["z_top"], d["z_end"], d["width"], d["thick"], d["amp"],
                            d["cycles"], d["phase"], d["swirl"], n=20, radial=10,
                            radius_off=d["radial_off"], end_w=0.50, end_t=0.42,
                            radial_amp=d["radial_amp"], cycles2=d["cycles2"], phase2=d["phase2"],
                            root_tuck=0.028, lobes=2, groove=0.21, lobe_phase=math.pi, end_curl=d["end_curl"]),
             "clay_hair_copper",
             "2-lobe mid layer lock (copper #D98A5F, phi %.1f deg, z_top %.2f, z_end %.2f, radial_off %+.3f, width_r %.3f, thick_r %.3f, lobes 2 groove 0.21, amp %.3f cycles %.1f, radial %.3f, swirl %+.0f deg, end_curl %.3f, n=20, radial=10)"
             % (d["phi"], d["z_top"], d["z_end"], d["radial_off"], d["width"], d["thick"],
                d["amp"], d["cycles"], d["radial_amp"], d["swirl"], d["end_curl"]))

# --- 5. Inner layer (5, clay_hair_deep): deep locks filling side/back gaps behind the outer layer; radial=10.
HAIR_INNER_BASE = [
    dict(phi=36.0, z_end=0.44, amp=0.014, cycles=1.5, phase=1.2, swirl=8.0, radial_amp=0.010, cycles2=1.5, phase2=0.5),
    dict(phi=63.0, z_end=0.47, amp=0.014, cycles=1.5, phase=3.4, swirl=-9.0, radial_amp=0.010, cycles2=1.5, phase2=2.2),
    dict(phi=90.0, z_end=0.45, amp=0.0, cycles=1.5, phase=0.0, swirl=0.0, radial_amp=0.010, cycles2=1.5, phase2=4.1),
]
HAIR_INNER = [HAIR_INNER_BASE[0], HAIR_INNER_BASE[1], HAIR_INNER_BASE[2],
              _mirror_lock(HAIR_INNER_BASE[1]), _mirror_lock(HAIR_INNER_BASE[0])]
for i, d in enumerate(HAIR_INNER):
    iname = "hair_inner_%02d" % (i + 1)
    add_part(hair_wave_lock(iname, d["phi"], 1.04, d["z_end"], 0.050, 0.029, d["amp"], d["cycles"],
                            d["phase"], d["swirl"], radius_off=-0.03, radial=10,
                            radial_amp=d["radial_amp"], cycles2=d["cycles2"], phase2=d["phase2"]),
             "clay_hair_deep",
             "deep inner wave lock (clay_hair_deep #9E5C3B, phi %.0f deg, radius -0.03, z_top 1.04, z_end %.2f, width_r 0.050, thick_r 0.029, amp %.3f, cycles 1.5, radial %.3f, swirl %+.0f deg, n=28, radial=10)"
             % (d["phi"], d["z_end"], d["amp"], d["radial_amp"], d["swirl"]))

# --- 6. Face-side layer locks (4, copper): hair_side_r01/l01 (inner/longer) and hair_side_r02/l02
# (outer/shorter), shifted inward with the narrower head; routed over/behind the ear at ear height
# (z 0.80..0.90, y >= +0.05) so the hair hugs the ear, the lobe and the small pearl stud stay visible,
# then falling to the front of the shoulder.
HAIR_SIDE_WAY_01 = [
    (0.155, -0.020, 1.032), (0.178, -0.026, 1.008), (0.197, -0.022, 0.974),
    (0.213, 0.000, 0.934), (0.227, 0.036, 0.888), (0.232, 0.054, 0.840), (0.231, 0.054, 0.786),
    (0.222, 0.040, 0.720), (0.208, 0.040, 0.630), (0.196, 0.070, 0.540), (0.180, 0.110, 0.440),
]
HAIR_SIDE_WAY_02 = [
    (0.148, -0.024, 1.046), (0.172, -0.030, 1.024), (0.194, -0.024, 0.992),
    (0.215, -0.002, 0.952), (0.234, 0.030, 0.902), (0.243, 0.050, 0.850), (0.243, 0.052, 0.790),
    (0.238, 0.035, 0.720), (0.227, 0.035, 0.650), (0.206, 0.060, 0.560), (0.181, 0.105, 0.440),
]
for side, sname in ((1.0, "r"), (-1.0, "l")):
    add_part(hair_side_lock("hair_side_%s01" % sname, side, HAIR_SIDE_WAY_01, 0.044, 0.026,
                            0.013, 1.25, 0.6),
             "clay_hair_copper",
             "symmetric face-side layer lock 01 (copper #D98A5F inner/longer layer, x scaled to the narrower head 0.155..0.232, forward-shifted upper temple path y -0.020..-0.026 -> behind ear, root inside cap z 1.032 -> z_end 0.440 buried behind the shoulder (+Y tail through cowl y +0.070 at z 0.540), width_r 0.044, thick_r 0.026, +-0.013 1.25-cycle horizontal wave, covering the temple down to the narrower head and wrapping above/behind the ear at x 0.227..0.232 y +0.036..+0.054 so the lobe/stud stay visible, Catmull-Rom)")
    add_part(hair_side_lock("hair_side_%s02" % sname, side, HAIR_SIDE_WAY_02, 0.048, 0.028,
                            0.011, 1.05, 2.2),
             "clay_hair_copper",
             "symmetric face-side layer lock 02 (copper #D98A5F outer/shorter layer, x 0.148..0.243, forward-shifted upper temple path y -0.024..-0.030 -> behind ear, root inside cap z 1.046 -> z_end 0.440 buried behind the shoulder (+Y tail through cowl y +0.060 at z 0.560), width_r 0.048, thick_r 0.028, +-0.011 1.05-cycle horizontal wave, covering the temple down to the narrower head and wrapping above/behind the ear at x 0.234..0.243 y +0.030..+0.052 so the lobe/stud stay visible, Catmull-Rom)")

# --- 6b. Chest-front wavy locks (8, copper): hair_front_00..07 — v9 rebuild: four overlapping slimmer
# strands per side in 4 layers: 00/04 inner short face-frame from the temple hairline down beside the face
# to z 0.540, 01/05 neck-side strand filling beside the neck to z 0.540, 02/06 long chest strand beside the
# neck over cowl/coat front to z 0.540, 03/07 outer shoulder strand to z 0.540 (v9 fix: all four ends raised
# into the cowl torus z 0.535+-0.06 r 0.162 and moved toward the neck (+Y, y -0.040..-0.060) so the tips
# bury behind the coat front and vanish from view). Roots are buried inside the hair cap, falling beside the
# face in front of the ear, draped close to the cowl/shoulder/coat surface without penetration. 3-lobe cross-section,
# groove 0.26..0.30, width 0.026..0.036, thick 0.018..0.023, n 24..28, radial 10..12, distinct loose S-wave
# (x 0.022..0.028 + y 0.012..0.016), long flat-pointed ends scaled 0.7x (end_w 0.189..0.217, end_t 0.161..0.189).
# Coat/cowl/sleeve geometry itself is unchanged.
FRONT_STORE = {}


def hair_front_lock(name, side, way_xyz, width_r, thick_r, wave_x, wave_y, cycles, phase, phase2,
                    n=26, radial=12, groove=0.26, end_w=0.29, end_t=0.25):
    ctrl = [Vector((side * x, y, z)) for (x, y, z) in way_xyz]
    smp = resample_path(ctrl, n)
    centers = []
    out_dirs = []
    for i in range(n):
        t = i / float(n - 1)
        p = smp[i]
        fade = sstep(0.16, 0.52, t)
        wx = wave_x * fade * math.sin(2.0 * math.pi * cycles * t + phase)
        wy = wave_y * fade * math.sin(2.0 * math.pi * cycles * t + phase2)
        q = Vector((p.x + side * wx, p.y + wy, p.z))
        hd = (q - HEAD_C).normalized()
        bd = Vector((q.x, q.y - HAIR_BODY_CY, 0.0))
        bd = bd.normalized() if bd.length > 1e-6 else Vector((side, 0.0, 0.0))
        blend = sstep(0.90, 1.00, q.z)
        od = (bd * (1.0 - blend) + hd * blend).normalized()
        centers.append(q)
        out_dirs.append(od)
    wr_list = []
    tr_list = []
    for i in range(n):
        t = i / float(n - 1)
        grow = 0.55 + 0.45 * sstep(0.0, 0.10, t)
        shrink_w = sstep(0.66, 1.0, t)
        shrink_t = sstep(0.66, 1.0, t)
        wr_list.append(width_r * grow * (1.0 + (end_w - 1.0) * shrink_w))
        tr_list.append(thick_r * grow * (1.0 + (end_t - 1.0) * shrink_t))
    FRONT_STORE[name] = (centers, out_dirs, wr_list, tr_list, groove)
    return path_lobe_lock_mesh(name, centers, wr_list, tr_list, out_dirs, radial=radial, lobes=3,
                               groove=groove, lobe_phase=math.pi / 2.0, head_scale=0.75, tail_scale=1.1)


HAIR_FRONT_INNER = [
    (0.112, -0.106, 1.052), (0.150, -0.150, 0.995), (0.176, -0.162, 0.940),
    (0.185, -0.166, 0.885), (0.188, -0.164, 0.825), (0.187, -0.162, 0.765),
    (0.185, -0.162, 0.705), (0.180, -0.170, 0.650), (0.171, -0.168, 0.610), (0.160, -0.145, 0.580), (0.150, -0.095, 0.556), (0.150, -0.060, 0.540),
]
HAIR_FRONT_NECK = [
    (0.110, -0.110, 1.055), (0.148, -0.152, 0.996), (0.176, -0.164, 0.938),
    (0.187, -0.168, 0.880), (0.189, -0.168, 0.818), (0.190, -0.172, 0.755),
    (0.187, -0.180, 0.695), (0.178, -0.190, 0.635), (0.168, -0.180, 0.595), (0.160, -0.150, 0.570), (0.154, -0.100, 0.552), (0.148, -0.055, 0.540),
]
HAIR_FRONT_MIDDLE = [
    (0.108, -0.112, 1.056), (0.146, -0.154, 0.996), (0.172, -0.165, 0.945),
    (0.188, -0.168, 0.890), (0.196, -0.166, 0.828), (0.198, -0.164, 0.768),
    (0.197, -0.172, 0.708), (0.193, -0.188, 0.650), (0.186, -0.195, 0.600), (0.179, -0.180, 0.580), (0.168, -0.140, 0.566),
    (0.156, -0.105, 0.558), (0.145, -0.080, 0.550), (0.136, -0.065, 0.545), (0.128, -0.060, 0.540),
]
HAIR_FRONT_OUTER = [
    (0.118, -0.112, 1.050), (0.160, -0.144, 0.985), (0.200, -0.112, 0.938),
    (0.226, -0.038, 0.900), (0.239, 0.040, 0.862), (0.241, 0.056, 0.820),
    (0.236, 0.018, 0.770), (0.232, -0.042, 0.720), (0.230, -0.088, 0.670),
    (0.228, -0.112, 0.620), (0.224, -0.085, 0.590), (0.218, -0.065, 0.565),
    (0.214, -0.050, 0.550), (0.208, -0.040, 0.540),
]
for side, sname in ((1.0, "r"), (-1.0, "l")):
    b0 = 0 if side > 0 else 4
    add_part(hair_front_lock("hair_front_%02d" % b0, side, HAIR_FRONT_INNER,
                             0.026, 0.018, 0.024, 0.012, 1.8, 0.5, 1.4, n=26, radial=10, groove=0.28,
                             end_w=0.196, end_t=0.168),
             "clay_hair_copper",
             "3-lobe chest-front wavy lock (layer 1 inner short face-frame strand from buried temple-hairline root -> beside the face x 0.185 y -0.166 -> thin end z_end 0.540 buried inside the cowl torus (y -0.060, behind the coat front), width_r 0.026, thick_r 0.018, lobes 3 groove 0.28, S-wave 0.024 x 1.8 cycles + y 0.012, long flat-pointed ends 0.196/0.168 (0.7x), n=26, radial 10)")
    add_part(hair_front_lock("hair_front_%02d" % (b0 + 1), side, HAIR_FRONT_NECK,
                             0.028, 0.019, 0.026, 0.014, 1.6, 2.1, 0.8, n=24, radial=10, groove=0.27,
                             end_w=0.189, end_t=0.161),
             "clay_hair_copper",
             "3-lobe chest-front wavy lock (layer 2 neck-side strand from buried temple root -> fills beside the neck x 0.16..0.19 -> thin end z_end 0.540 buried inside the cowl torus (y -0.055, behind the coat front), width_r 0.028, thick_r 0.019, lobes 3 groove 0.27, S-wave 0.026 x 1.6 cycles + y 0.014, long flat-pointed ends 0.189/0.161 (0.7x), n=24, radial 10)")
    add_part(hair_front_lock("hair_front_%02d" % (b0 + 2), side, HAIR_FRONT_MIDDLE,
                             0.032, 0.021, 0.028, 0.015, 1.6, 0.4, 2.4, n=28, radial=11, groove=0.26,
                             end_w=0.210, end_t=0.182),
             "clay_hair_copper",
             "3-lobe chest-front wavy lock (layer 3 long chest strand from buried forehead/temple root -> beside neck/face -> over cowl/coat front, end z_end 0.540 buried inside the cowl torus (y -0.060, behind the coat front), width_r 0.032, thick_r 0.021, lobes 3 groove 0.26, S-wave 0.028 x 1.6 cycles + y 0.015, close to the cowl/coat surface without penetration, long flat-pointed ends 0.210/0.182 (0.7x), n=28, radial 11)")
    add_part(hair_front_lock("hair_front_%02d" % (b0 + 3), side, HAIR_FRONT_OUTER,
                             0.036, 0.023, 0.022, 0.016, 1.5, 0.9, 2.0, n=26, radial=12, groove=0.30,
                             end_w=0.217, end_t=0.189),
             "clay_hair_copper",
             "3-lobe chest-front wavy lock (layer 4 outer shoulder strand from buried temple cap root -> wraps behind the ear at x 0.239 y +0.040..0.056 so the ear stays visible -> over the outer shoulder/cowl edge, end z_end 0.540 buried inside the cowl torus (y -0.040, behind the coat front), width_r 0.036, thick_r 0.023, lobes 3 groove 0.30, S-wave 0.022 x 1.5 cycles + y 0.016, close to the shoulder surface without penetration, long flat-pointed ends 0.217/0.189 (0.7x), n=26, radial 12)")

# --- 7. Surface strand ribs (16, copper, kept): thin tapered tubes riding on the ridges (~72% exposed),
# n=16, radius 0.0045..0.0052. 12 crown ribs follow the 12 main crown clump ridges; 4 outer lock ribs follow
# the ridge of long locks 00/04 (right) and mirrors 15/11 (left).
HAIR_RIB_RADIUS = 0.0052
for i, (centers, out_dirs, wr_list, tr_list) in enumerate(CROWN_STORE[:12]):
    rname = "hair_rib_%02d" % i
    samples = []
    idx0, idx1 = 3, 18
    for j, k in enumerate(range(idx0, idx1 + 1)):
        u = j / float(idx1 - idx0)
        nrm = out_dirs[k]
        surf = centers[k] + nrm * (tr_list[k] * (1.0 + CROWN_GROOVE))
        rr = HAIR_RIB_RADIUS * (0.40 + 0.60 * (math.sin(math.pi * u) ** 0.6))
        samples.append((surf + nrm * (rr * 0.25), rr))
    add_part(cap_strand_mesh(rname, samples, radial=6), "clay_hair_copper",
             "tapered crown clump ridge rib (copper #D98A5F, follows hair_crown_%s ridge, radius 0.0052 tapered ends, radial 6, n=%d, center +0.25r above clump surface, ~72%% exposed)"
             % (CROWN_CLUMPS[i][0], len(samples)))

HAIR_RIB_LOCK_INDICES = [0, 4, 11, 15]
for j, li in enumerate(HAIR_RIB_LOCK_INDICES):
    rname = "hair_rib_%02d" % (12 + j)
    d = HAIR_LONG[li]
    centers, wr_list, tr_list = HAIR_LONG_STORE[li]
    samples = []
    idx0, idx1 = 4, 19
    for kk, k in enumerate(range(idx0, idx1 + 1)):
        u = kk / float(idx1 - idx0)
        p = centers[k]
        tv = (centers[min(k + 1, len(centers) - 1)] - centers[max(k - 1, 0)]).normalized()
        rad = Vector((p.x, p.y - HAIR_BODY_CY, 0.0))
        nrm = rad - tv * rad.dot(tv)
        if nrm.length < 1e-6:
            nrm = Vector((0.0, -1.0, 0.0))
        nrm.normalize()
        surf = p + nrm * (tr_list[k] * (1.0 + d["groove"]))
        base_r = 0.0050 if j % 2 == 0 else 0.0045
        rr = base_r * (0.40 + 0.60 * (math.sin(math.pi * u) ** 0.6))
        samples.append((surf + nrm * (rr * 0.25), rr))
    add_part(cap_strand_mesh(rname, samples, radial=6), "clay_hair_copper",
             "tapered outer lock ridge rib (copper #D98A5F, follows hair_long_%02d ridge, radius 0.0045..0.0050 tapered ends, radial 6, n=%d, center +0.25r above lock surface, ~72%% exposed)"
             % (li, len(samples)))

# --- 7b. Fine strand ribs (8, copper): thin tapered tubes on the front strands + outer long lock ridges
# (radius 0.0030..0.0038, radial 5, n 14..18, both ends tapered, ~70% exposed).
HAIR_FINE_FRONT = ["hair_front_00", "hair_front_01", "hair_front_04", "hair_front_05"]
for j, fname in enumerate(HAIR_FINE_FRONT):
    fcenters, fout_dirs, fwr_list, ftr_list, fgroove = FRONT_STORE[fname]
    fn = len(fcenters)
    f_r = 0.0032 if j % 2 == 0 else 0.0036
    samples = []
    idx0, idx1 = 3, fn - 3
    for kk, k in enumerate(range(idx0, idx1 + 1)):
        u = kk / float(idx1 - idx0)
        nrm = fout_dirs[k]
        surf = fcenters[k] + nrm * (ftr_list[k] * (1.0 + fgroove))
        rr = f_r * (0.35 + 0.65 * (math.sin(math.pi * u) ** 0.6))
        samples.append((surf + nrm * (rr * 0.30), rr))
    add_part(cap_strand_mesh("hair_rib_fine_%02d" % j, samples, radial=5), "clay_hair_copper",
             "tapered fine front-strand rib (copper #D98A5F, follows %s ridge, radius %.4f tapered ends, radial 5, n=%d, center +0.30r above strand surface, ~70%% exposed)"
             % (fname, f_r, len(samples)))
HAIR_FINE_LONG = [2, 6, 9, 13]
for j, li in enumerate(HAIR_FINE_LONG):
    d = HAIR_LONG[li]
    centers, wr_list, tr_list = HAIR_LONG_STORE[li]
    samples = []
    idx0, idx1 = 5, 20
    for kk, k in enumerate(range(idx0, idx1 + 1)):
        u = kk / float(idx1 - idx0)
        p = centers[k]
        tv = (centers[min(k + 1, len(centers) - 1)] - centers[max(k - 1, 0)]).normalized()
        rad = Vector((p.x, p.y - HAIR_BODY_CY, 0.0))
        nrm = rad - tv * rad.dot(tv)
        if nrm.length < 1e-6:
            nrm = Vector((0.0, -1.0, 0.0))
        nrm.normalize()
        surf = p + nrm * (tr_list[k] * (1.0 + d["groove"]))
        base_r = 0.0030 if j % 2 == 0 else 0.0038
        rr = base_r * (0.35 + 0.65 * (math.sin(math.pi * u) ** 0.6))
        samples.append((surf + nrm * (rr * 0.30), rr))
    add_part(cap_strand_mesh("hair_rib_fine_%02d" % (4 + j), samples, radial=5), "clay_hair_copper",
             "tapered fine outer lock rib (copper #D98A5F, follows hair_long_%02d ridge, radius %.4f tapered ends, radial 5, n=%d, center +0.30r above lock surface, ~70%% exposed)"
             % (li, base_r, len(samples)))

# --- 8. Flyaways removed (v9 rebuild): the 4 protruding flyaway wisps were dropped so no hair spike
# sticks out of the silhouette (hair parts 87 -> 83).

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
checks["material_slots_8_15"] = MIN_MATERIALS <= len(mat_docs) <= MAX_MATERIALS
if not checks["material_slots_8_15"]:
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
checks["triangle_budget_78k"] = 0 < triangles <= TRIANGLE_BUDGET
if not checks["triangle_budget_78k"]:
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

# Required part coverage (v9 rebuild bust composition; 128 parts total, hair 83 parts, ears 7 parts/side,
# nose 1 single loft, buried-bead concentric eyes with partial-sphere eyelid caps, pressed brow strips,
# closed no-teeth smile, single merged freckles part).
part_names = set(p["name"] for p in meta_parts)
part_mat = {p["name"]: p["material"] for p in meta_parts}
required_part_groups = {
    "head": ["head"],
    "eyes": ["sclera_r", "sclera_l", "iris_rim_r", "iris_rim_l", "iris_r", "iris_l",
             "pupil_r", "pupil_l", "eye_hi_r", "eye_hi_l",
             "upper_lid_r", "upper_lid_l",
             "lower_lid_r", "lower_lid_l"],
    "brows": ["brow_r", "brow_l"],
    "nose": ["nose_bridge"],
    "lips": ["lip_upper", "lip_lower", "mouth_line"],
    "freckles": ["freckles"],
    "ears": ["ear_base_r", "ear_base_l", "ear_helix_r", "ear_helix_l",
             "ear_antihelix_r", "ear_antihelix_l", "ear_concha_r", "ear_concha_l",
             "ear_tragus_r", "ear_tragus_l", "ear_lobe_r", "ear_lobe_l"],
    "copper_hair": ["hair_cap",
                    "hair_crown_r01", "hair_crown_r02", "hair_crown_r03", "hair_crown_r04", "hair_crown_r05",
                    "hair_crown_r06", "hair_crown_l01", "hair_crown_l02", "hair_crown_l03", "hair_crown_l04",
                    "hair_crown_l05", "hair_crown_l06", "hair_crown_c01",
                    "hair_crown_b01", "hair_crown_b02", "hair_crown_b03", "hair_crown_b04",
                    "hair_long_00", "hair_long_15", "hair_mid_00", "hair_mid_07",
                    "hair_inner_01", "hair_side_r01", "hair_side_l02",
                    "hair_front_00", "hair_front_01", "hair_front_02", "hair_front_03",
                    "hair_front_04", "hair_front_05", "hair_front_06", "hair_front_07",
                    "hair_rib_00", "hair_rib_15", "hair_rib_fine_00", "hair_rib_fine_07"],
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
# clay_hair_deep (dark under-layer) must exist and actually be used by the cap + inner deep locks.
deep_hair_parts = ["hair_cap", "hair_inner_01", "hair_inner_02", "hair_inner_03",
                   "hair_inner_04", "hair_inner_05"]
deep_bad = [nm for nm in deep_hair_parts if part_mat.get(nm) != "clay_hair_deep"]
hair_parts_all = [nm for nm in part_names if nm.startswith("hair_")]
checks["composition_parts_present"] = (
    len(missing_groups) == 0 and len(deep_bad) == 0 and len(hair_parts_all) == 83
    and part_mat.get("freckles") == "clay_freckle"
)
if len(hair_parts_all) != 83:
    problems.append("expected 83 hair parts, got %d" % len(hair_parts_all))
if missing_groups:
    problems.append("missing composition part groups: %s" % missing_groups)
if deep_bad:
    problems.append("clay_hair_deep parts missing or wrong material: %s" % deep_bad)
if part_mat.get("freckles") != "clay_freckle":
    problems.append("freckles part missing or wrong material")

OLD_HAIR_NAMES = ("headband", "hair_frame", "hair_part", "hair_temple",
                  "hair_fringe", "fringe", "bob", "hair_strand", "ear_inner")
stale_hair = [nm for nm in part_names if any(old in nm.lower() for old in OLD_HAIR_NAMES)]
stale_ear = [nm for nm in part_names if nm in ("ear_r", "ear_l")]
checks["headband_absent"] = len(stale_hair) == 0 and len(stale_ear) == 0
if not checks["headband_absent"]:
    problems.append("headband or stale old hair/ear parts still present: %s %s" % (stale_hair, stale_ear))

eye_expected = (
    ("sclera_", "clay_sclera"), ("iris_rim_", "clay_iris_rim"), ("iris_", "clay_iris_hazel"),
    ("pupil_", "clay_pupil"), ("eye_hi_", "clay_pearl"), ("upper_lid_", "clay_skin"),
    ("lower_lid_", "clay_skin"),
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
    "purpose": "Rena clay bust v9 rebuild for the teaser: 15 material slots (clay_freckle #E3B49C no normal map -> pbr_prims 8; 2 shared embedded normal maps), palette clay_skin #F5D9C8, clay_blush #EBC3BB, clay_brow_mouth #8A5138, clay_lips #D99A84, clay_hair_copper #D98A5F, clay_hair_deep #9E5C3B, clay_iris_rim #5C5742, clay_iris_hazel #8F8A68, clay_pupil #1D1712, clay_sclera #FFF9EE, remaining clay_coat_mint #9CBFAD, clay_knit_cream #F1E4CB, clay_pearl #FFF7E8, clay_button #9A7148 unchanged; 128 parts total (hair 83 + body/face/ears/nose/etc 45); head (deformed asymmetric parametric ellipsoid, HEAD_RX 0.195 HEAD_RY 0.270 HEAD_RZ 0.300 HEAD_RZ_BOT 0.78, softer chin z~0.634, lower taper 8%, cheek +0.020, chin bump 0.016, face width ~0.39, smooth deterministic front relief: eye-socket recess +0.0065, cheekbone fullness -0.0042, mouth-side fullness -0.0016, brow ridge -0.0020 shared by mesh and surface functions); buried-bead concentric grey-hazel eyes at x +-0.082, EYE_Z 0.878 (sclera sphere r 0.048 local center (0,+0.026,0) front y -0.022 protruding 0.022; iris_rim ellipsoid 0.021x0.018x0.021 local center (0,-0.0055,0) front y -0.0235 = sclera front -0.0015; iris 0.0175x0.016x0.0175 local center (0,-0.0090,0) front y -0.0250 = rim front -0.0015; pupil 0.0145x0.011x0.0145 local center (0,-0.0155,0) front y -0.0265 = iris front -0.0015; eye_hi 0.0034x0.0012x0.0038 single pearl highlight on the iris sphere front at (-0.0052,+0.0052), y -0.02302; eye origin embedded 0.0012 into the face, 0 deg tilt; partial-sphere eyelid patches radius 0.0505 concentric with the sclera center (0,+0.026,0): upper_lid_r/l +Z polar cap 0..1.32 rad (20x8, front margin z +0.0125), lower_lid_r/l -Z polar cap 0..0.49 rad (20x8, front margin z -0.0446), clay_skin, no lash tube); pressed clay-strip brows brow_r/l: 17 overlapping flat ellipsoid spots per side along bx +-(0.034+0.104u), bz EYE_Z+0.052+0.0130 sin(pi u)^1.1 arc+0.0025u, tangent radius 0.0130->0.0105, face-normal thickness radius 0.0020, width radius 0.0078->0.0048, centers buried 0.0012 along the head normal, head normal/tangent oriented, 10x6, clay_brow_mouth #8A5138; single-loft nose 1 part (nose_bridge loft 18 rings z NOSE_Z-0.018=0.798..EYE_Z+0.020=0.898, half-width keys 0.027(under)->0.034(tip NOSE_Z)->0.020(bridge)->0.008(glabella), forward protrusion keys 0.010->0.030(tip)->0.003(glabella), half-thickness proportional 0.0050+0.45*(w-0.008), under-tip protrusion tapered closed over t 0..0.14, top sunk 0.006 into the glabella, 16 seg; no separate tip/wing/columella parts); closed no-teeth smile (LIP_HALF +-0.0440, LIP_LOWER_HALF +-0.0420, MOUTH_HALF +-0.0380, smile corners lifted +0.0100, lip_upper width_r 0.00595 thick_r 0.00799 cupid's bow 0.0014, lip_lower width_r 0.00884 thick_r 0.01012 fuller, clay_lips #D99A84, symmetric tapered corners 0.28/0.42; mouth_line clay_brow_mouth #8A5138 very thin tube radius 0.0004; no teeth/mouth interior parts); freckles single merged part (clay_freckle #E3B49C, 60 flat ellipsoid spots, fixed deterministic scatter remapped x*0.85 and relative z*1.10, half-width 0.0010..0.0024, half-height 0.0009..0.0018, half-thickness 0.00046..0.00058, face-flush +0.00012 normal, segments 7 rings 3, widely scattered nose bridge/sides + both cheeks/zygomatic + forehead + temples + chin, no under-eye clusters); ears 7 parts/side shifted inward -0.034 to match the narrower head (base at +-0.195, helix +-0.200..0.207, antihelix +-0.2010..0.2025, concha +-0.1980, tragus +-0.203, lobe +-0.198; EAR_Z 0.845) + small pearl studs pearl_r/l r 0.0048 at +-0.1985/-0.012/0.800; neck radii 0.1123/0.1062/0.1037/0.1086 (+22% over the base profile, z unchanged 0.545..0.708); hair 83 parts, center part x=0 over warm copper-brown cap #9E5C3B (1.050x deformed scalp, 120 az segments x 36 rings, thin center-part groove -0.0030 width 0.010 faded at the forehead hairline boundary, smooth hairline front 55.5/temple 83/side 89/back 131 deg, boundary tucked -0.004) + 17 calmer copper #D98A5F 3-lobe crown clumps hair_crown_r01..r06/l01..l06/b01..b04 + single centered front bridge c01 around the center part (width_r 0.058..0.076, thick_r 0.015..0.018, groove 0.18, root lift 0.0012, peak 0.0030..0.0048, end lift 0.0012, root factor 0.42..0.46, root tuck-embed 0.008 at hairline roots only (crown-pole roots keep +0.0012 lift), taper t=0.60..0.90 to width 0.46/thick 0.42, tip embed 0.008 from t=0.90, center-part clearance 0.0020 switching to -0.050 overlap near the pole (radial z 0.82..0.94) so the top dome closes smoothly; c01 is a broad full-width centered shield running down the front center meridian (az -90, pol 4..52) from the front crown pole to a soft pointed hairline tip, covering the top-front center valley and forehead-top V gap, r06/l06 bridge the front-side wedge gap (az ~ -20, pol 59..68), radial 14, n=22) + 16 copper 3-lobe long wave locks (phis 14..86/94..166, groove 0.24..0.30 scaled 0.65x, width_r 0.036..0.044, thick_r 0.024..0.028, z_top 1.05..1.10, z_end 0.44..0.53, layer +-0.006, amp 0.028..0.036, radial S-wave 0.012..0.018, swirl +-8..14 deg, n=28, radial 12) + 8 copper 2-lobe mid locks (phis 19/39/59/80/100/121/141/161, radial_off +0.012..+0.016, groove 0.21 scaled 0.65x, n=20, radial 10) + 5 deep inner locks (#9E5C3B, radius -0.03, width_r 0.050, thick_r 0.029, radial 10) + 4 copper face-side locks (x 0.148..0.243, forward-shifted upper temple paths, width_r 0.044/0.048, thick_r 0.026/0.028, horizontal waves +-0.013/+-0.011, wrap above/behind the ear at y >= +0.030 so the lobe/stud stay visible, z_end 0.440 buried behind the shoulder (+Y tail through the cowl)) + 8 copper chest-front wavy locks hair_front_00..07, 4 per side in 4 layers: inner face-frame to z 0.540 width 0.026 thick 0.018 n=26 radial 10 groove 0.28, neck-side to z 0.540 width 0.028 thick 0.019 n=24 radial 10 groove 0.27, long chest over cowl/coat to z 0.540 width 0.032 thick 0.021 n=28 radial 11 groove 0.26, outer shoulder to z 0.540 width 0.036 thick 0.023 n=26 radial 12 groove 0.30, all four ends raised into the cowl torus (z 0.535+-0.06 r 0.162) with y -0.040..-0.060 toward the neck so the tips bury behind the coat front, S-wave 0.022..0.028 + y 0.012..0.016, long flat-pointed tapered ends 0.7x end_w 0.189..0.217 / end_t 0.161..0.189 + 16 copper strand ribs (n=16, radius 0.0045..0.0052, radial 6; 12 crown ribs + 4 outer lock ribs) + 8 copper fine strand ribs hair_rib_fine_00..07 (radius 0.0030..0.0038, radial 5, n=16, both ends tapered, ~70% exposed; 4 front strands + 4 outer lock ridges) = 83 (flyaways removed); lock groove depth softened globally to 0.65x in ellipse_lock_mesh; coat/cowl/sleeves/buttons unchanged; natural sleeve shoulders (NOT the final Jeongho/Rena character asset)",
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
    "scale": "1 unit = 1 m convention; bust height %.3f units (1.10..1.36 range); origin near bottom center (z=0 hem)" % height,
    "glb_md5": md5,
    "glb_bytes": glb_bytes,
    "checks": checks,
    "limits": [
        "15 Principled BSDF clay material slots (clay_freckle #E3B49C roughness 0.88, no normal map; clay_lips/clay_pearl/eye layers without normal map; 2 shared embedded 1024x1024 normal maps clay_normal/fiber_normal; exactly 8 materials with normal maps), no baseColor/roughness/occlusion/emissive textures",
        "TEXCOORD_0 is a deterministic dominant-axis global planar projection, not a per-part UV atlas; normal maps are shared across materials and not localized per part",
        "normal maps are generated deterministically in-script (numpy integer hash, no np.random) and embedded in the GLB; no external data files",
        "Bevel/Subdivision modifiers not used; analytic primitives generated with direct segment density",
        "Face is an asymmetric deformed parametric ellipsoid (narrow tall adult oval: HEAD_RX 0.195, HEAD_RY 0.270, HEAD_RZ 0.300, HEAD_RZ_BOT 0.78, chin z~0.634, lower 8% taper, cheek +0.020, chin bump 0.016, face width ~0.39; smooth deterministic front relief eye-socket recess +0.0065, cheekbone fullness -0.0042, mouth-side fullness -0.0016, brow ridge -0.0020 shared identically by the head mesh and surface functions); buried-bead concentric eyes 0.048 sphere sclera (local center (0,+0.026,0), front y -0.022, protrudes 0.022) embedded 0.0012 at x +-0.082, 0 deg tilt, grey-hazel iris #8F8A68 (0.0175x0.016x0.0175, local center (0,-0.0090,0), front -0.0250) and rim #5C5742 (0.021x0.018x0.021, local center (0,-0.0055,0), front -0.0235), pupil 0.0145x0.011x0.0145 (local center (0,-0.0155,0), front -0.0265), eye_hi 0.0034x0.0012x0.0038 on the iris sphere front (y -0.02302), clay_skin partial-sphere eyelid patches radius 0.0505 around the sclera center: upper_lid +Z polar cap 0..1.32 rad (20x8, front margin z +0.0125), lower_lid -Z polar cap 0..0.49 rad (20x8, front margin z -0.0446), no lash tube; pressed clay-strip brows (17 overlapping flat ellipsoid spots per side, tangent radius 0.0130->0.0105, face-normal thickness radius 0.0020, width radius 0.0078->0.0048, buried 0.0012 along the normal, 10x6) clay_brow_mouth #8A5138 at EYE_Z+0.052+0.0130 sin(pi u)^1.1 arc; single-loft nose 1 part (bridge 18 rings, z 0.798..0.898, half-width keys 0.027->0.034->0.020->0.008, protrusion keys 0.010->0.030->0.003, half-thickness proportional 0.0050+0.45*(w-0.008), under-tip protrusion tapered closed over t 0..0.14, top sunk 0.006 into the glabella; no tip/wing/columella parts); closed no-teeth smile with symmetric soft cupid's-bow upper lip (width 0.00595, thickness 0.00799), fuller lower lip (0.00884/0.01012), corners lifted +0.0100, half-widths 0.0440/0.0420/0.0380 and very thin mouth_line radius 0.0004 (clay_brow_mouth #8A5138), clay_lips #D99A84; 60-spot merged freckles part (clay_freckle #E3B49C, half-width 0.0010..0.0024, half-height 0.0009..0.0018, widely scattered, no under-eye clusters); ears 7 parts/side shifted inward to +-0.195 base (EAR_Z 0.845) + small pearl studs r 0.0048 at +-0.1985/-0.012/0.800; neck radii 0.1123/0.1062/0.1037/0.1086 (+22% over the base profile, z unchanged); hair is 83 analytic clay parts: 1 warm copper-brown cap hair_cap (#9E5C3B, 1.050x, 120x36, thin center-part groove depth -0.0030 width 0.010 faded at the forehead hairline boundary, smooth hairline front 55.5/temple 83/side 89/back 131 deg, tucked -0.004), 17 calmer copper 3-lobe crown clumps hair_crown_r01..r06/l01..l06/b01..b04 + single centered front bridge c01 parted at x=0 (copper #D98A5F, width_r 0.058..0.076, thick_r 0.015..0.018, groove 0.18, root lift 0.0012, peak 0.0030..0.0048, end lift 0.0012, root factor 0.42..0.46, root tuck-embed 0.008 at hairline roots only, crown-pole roots keep +0.0012 lift, taper t=0.60..0.90 to width 0.46/thick 0.42, tip embed 0.008 from t=0.90, center-part clearance 0.0020 switching to -0.050 overlap near the pole (radial z 0.82..0.94) so the top dome closes smoothly; c01 is a broad full-width centered shield running down the front center meridian (az -90, pol 4..52) from the front crown pole to a soft pointed hairline tip, covering the top-front center valley and forehead-top V gap, r06/l06 bridge the front-side wedge gap (az ~ -20, pol 59..68), radial 14, n=22), 16 copper 3-lobe outer long wave locks hair_long_00..15 (phis 14..86/94..166 deg, groove 0.24..0.30 scaled 0.65x, width_r 0.036..0.044, thick_r 0.024..0.028, z_top 1.05..1.10, z_end 0.44..0.53, layer +-0.006, amp 0.028..0.036, radial S-wave 0.012..0.018, swirl +-8..14 deg, n=28, radial 12), 8 copper 2-lobe mid locks hair_mid_00..07 (phis 19/39/59/80/100/121/141/161, radial_off +0.012..+0.016, groove 0.21, n=20, radial 10), 5 deep inner locks hair_inner_01..05 (#9E5C3B, radius -0.03, width_r 0.050, thick_r 0.029, radial 10), 4 copper face-side locks hair_side_r01/l01/r02/l02 (x 0.148..0.243, forward-shifted upper temple paths, width_r 0.044/0.048, thick_r 0.026/0.028, wrap above/behind the ear at y >= +0.030, lobe/stud visible, z_end 0.440 buried behind the shoulder (+Y)), 8 copper chest-front wavy locks hair_front_00..07 (4 per side: all four ends z_end 0.540 buried inside the cowl torus with y -0.040..-0.060 toward the neck (behind the coat front); 3-lobe groove 0.28/0.27/0.26/0.30, width_r 0.026/0.028/0.032/0.036, thick_r 0.018/0.019/0.021/0.023, S-waves 0.022..0.028 + y 0.012..0.016, n 26/24/28/26, radial 10/10/11/12, long flat-pointed tapered ends 0.7x end_w 0.189..0.217 / end_t 0.161..0.189, draped close to cowl/shoulder/coat without penetration), 16 copper strand ribs hair_rib_00..15 (n=16, radius 0.0045..0.0052, radial 6: 12 crown + 4 outer lock ridges), 8 copper fine strand ribs hair_rib_fine_00..07 (radius 0.0030..0.0038, radial 5, n=16, both ends tapered, ~70% exposed: 4 front strands + 4 outer lock ridges); lock groove depth scaled 0.65x in ellipse_lock_mesh; flyaways removed; bust is cut flat at z=0 (no hands/forearms)",
    ],
}
with open(meta_path, "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2, sort_keys=False)
    f.write("\n")

check_lines = "\n".join("- `%s`: %s" % (k, "true" if v else "false") for k, v in checks.items())
readme = f"""# rena_clay.glb — 레나 클레이 흉상 (v9 리빌드)

- **용도**: 티저용 레나 클레이/비닐 인형 흉상 **v9 리빌드** — 묻힌 구슬 동심 구 눈(흰자 r 0.048 구, 림·홍채·동공이 각각 앞면 0.0015씩 앞, 부분 구면 눈꺼풀 패치 +Z 0~1.32rad / -Z 0~0.49rad), 눌러 붙인 납작 띠 눈썹(스팟 17개 겹침), 미간부터 코끝 아래까지 단일 loft 코, 작아진 로즈 다문 미소(치아·입안 없음), 아주 얇은 입술 선, 피부에 가까운 주근깨, 구리 웨이브 머리(정수리 클럼프 17개·가슴 앞 가닥 8개·가는 결 리브 8개·잔머리 없음)를 갖춘 성인 여성 비율의 클레이 인형 흉상. 15재질 슬롯(clay_freckle #E3B49C 노멀맵 없음), 총 **{len(meta_parts)}파트**(머리 83 + 몸·얼굴·귀·코·주근깨 45). 목(반지름 +22%)·코트·카울·소매·단추 지오메트리와 clay/LIGHT/SHOT/카메라/AA/outline 렌더 설정은 그대로다. 헤어밴드·앞머리·연지곤지·코 분홍점·치아 없음. 정호/최종 레나 캐릭터 자산이 아니다(스타일·구성 확인용 임시 자산).
- **출처**: 전부 `stage3/tools/blender/build_clay_rena.py`의 analytic geometry(비대칭 변형 파라메트릭 head + 공유 정면 relief / 얇은 중앙 가르마 홈이 있는 따뜻한 구리갈색 속 두피 캡 / 캡 표면 스냅·가르마 뿌리 3로브 정수리 클럼프 17개 / 슬림 3로브 바깥 웨이브 락 16개 / 2로브 중간 레이어 락 8개 / 좌우 대칭 앞옆 레이어 락 4개 / 가슴 앞 3로브 웨이브 락 8개 / 표면 스트랜드 리브 16개 + 가는 스트랜드 리브 8개 / 해부 구조 귀 / 미간~코끝 아래 단일 loft 코 / 묻힌 구슬 동심 구 눈·부분 구면 눈꺼풀 패치·눌러 붙인 납작 띠 눈썹·다문 입술·아주 얇은 입술 선·고르게 흩어진 주근깨 / lathe / torus / lofted sleeve / ellipsoid)와 스크립트 내 결정론적 노멀맵 합성으로 계산. 결정론적 고정 좌표 목록 사용(난수 모듈 없음; 주근깨 60개 포함). 외부 모델·스캔·이미지·텍스처 데이터 0, 외부 파일 의존 0.
- **구성**: 상수 HEAD_C=(0,0,0.868)·HEAD_RX **0.195**·HEAD_RY **0.270**·HEAD_RZ **0.300**·HEAD_RZ_BOT **0.78**(턱 z≈**0.634**, 아래 **8%** taper·볼 **+0.020**·chin bump 0.016, 얼굴 폭 ~0.39; 부드러운 정면 relief: 눈구멍 recess **+0.0065**·광대 볼록 **−0.0042**·입 옆 볼록 **−0.0016**·눈썹 위 ridge **−0.0020**, 메시와 표면 함수가 동일하게 공유), 파생 z: 눈 **0.878**(HEAD_C.z+0.010)·코 **0.816**(HEAD_C.z−0.052)·입 **0.754**(HEAD_C.z−0.114)·귀 **0.845**(HEAD_C.z−0.023).
  - **눈·눈썹**: 눈 중심 x ±**0.082**, EYE_Z 0.878, 얼굴 법선 정렬 + **0°** 틸트, 눈 원점을 얼굴에 **0.0012**만 매립(전방 = 로컬 −Y, 앞면 수치는 눈 원점 기준). **흰자 sclera_r/l**: clay_sclera **#FFF9EE**, 반경 **0.048** 구, 로컬 중심 (0,**+0.026**,0) → 앞면 y = +0.026−0.048 = **−0.0220**(약 0.022 돌출, 얼굴에 묻힌 구슬). **림 iris_rim_r/l**: clay_iris_rim **#5C5742**, 반경 **0.021×0.018×0.021**, 앞면이 흰자 앞면보다 0.0015 앞(−0.0235) → 중심 y = −0.0235+0.018 = **−0.0055**. **홍채 iris_r/l**: clay_iris_hazel **#8F8A68**, 반경 **0.0175×0.016×0.0175**, 앞면이 림보다 0.0015 앞(−0.0250) → 중심 y = −0.0250+0.016 = **−0.0090**. **동공 pupil_r/l**: clay_pupil **#1D1712**, 반경 **0.0145×0.011×0.0145**, 앞면이 홍채보다 0.0015 앞(−0.0265) → 중심 y = −0.0265+0.011 = **−0.0155**. **하이라이트 eye_hi_r/l**: clay_pearl **0.0034×0.0012×0.0038**, 홍채 구 앞면 기준 (−0.0052,+0.0052) 지점 y = **−0.02302**(홍채 곡면 y −0.02352 + 0.0005) 1개. **위 눈꺼풀 upper_lid_r/l**: clay_skin 부분 구면 패치, 흰자 중심 (0,+0.026,0) 기준 반경 **0.0505**, +Z 극축 캡 극각 **0~1.32rad**(20×8, 앞면 가장자리 z≈**+0.0125**). **아래 눈꺼풀 lower_lid_r/l**: 같은 중심·반경 0.0505, −Z 극축 캡 극각 **0~0.49rad**(20×8, 앞면 가장자리 z≈**−0.0446**). 타원체 눈꺼풀 알갱이·속눈썹 튜브 없음. **눈썹 brow_r/l**: 눌러 붙인 납작 띠 — 기존 merged_ellipsoid_mesh로 아치 경로(17점, x ±(0.034+**0.104u**), z EYE_Z+**0.052**+**0.0130**·sin(πu)^1.1+0.0025u) 위에 납작 타원 스팟 17개를 촘촘히 겹쳐 붙여 연속된 띠로 만듦(접선 반경 **0.0130→0.0105**, 얼굴 법선 두께 반경 **0.0020**, 폭 반경 **0.0078→0.0048**, 중심을 표면에서 법선 안쪽으로 **0.0012** 매몰, head 표면 법선·접선으로 회전, 10×6, clay_brow_mouth **#8A5138**).
  - **코(1파트, 단일 로프트)**: nose_bridge 하나만 사용(코끝 타원체·콧방울 튜브·밑면 타원체 제거). 키프레임 z **NOSE_Z−0.018=0.798** → EYE_Z+0.020=**0.898**을 t로 매핑, 반폭 w **0.027(아래)→0.034(코끝 NOSE_Z)→0.020(브리지)→0.008(미간)**, 전방 돌출 p **0.010(아래)→0.030(코끝)→0.003(미간)**(z 키 0.798/0.816/0.848/0.898에서 smoothstep 보간), 반두께 d = **0.0050+0.45·(w−0.008)** 비례. t 0~0.14 구간에서 돌출을 0.18배까지 줄여 아래 끝을 둥글게 닫고, 꼭대기는 미간 안쪽 **0.006** 매몰해 이마에 선이 솟지 않게 함. 링 중심 y = face_y+d−p+blend, **18 z링**·타원 16분할·양 끝 캡. 분홍점 없음.
  - **입·미소(다문)**: 치아·입안 파트 없음. 입 폭 **±0.0440**(LIP_HALF), 아랫입술 **±0.0420**(LIP_LOWER_HALF), 입술 선 **±0.0380**(MOUTH_HALF), 입꼬리 상승 **+0.0100**, 모두 **clay_lips #D99A84**. ① lip_upper 대칭 납작 lock: width_r **0.00595**, thick_r **0.00799**(두께 상수 4종 이전 대비 15% 감소), 큐피드 보우 **0.0014**, 아랫입술과 만나는 입술 선 기점 +0.0004, 모서리 taper 0.28/0.42 ② lip_lower 대칭 납작 lock: width_r **0.00884**, thick_r **0.01012**(풍성, 15% 감소), 입술 선 −0.0004, 같은 모서리 taper ③ **mouth_line**(clay_brow_mouth **#8A5138**, 아주 얇은 부드러운 곡선) swept_tube 반지름 **0.0004**, 11점, 반폭 ±0.0380, 입꼬리로 올라가는 곡선.
  - **주근깨(단일 병합 파트 freckles)**: clay_freckle **#E3B49C**, 고정 좌표 **60개** 납작 타원(반폭 **0.0010~0.0024**, 반높이 **0.0009~0.0018**, 반두께 **0.00046~0.00058**, 표면 +0.00012 법선, segments 7 rings 3, 얼굴 표면 flush). 고정 목록을 결정론적으로 x×0.85·눈 기준 상대 z×1.10 재매핑해 눈 아래 두 덩어리·클러스터 없이 코허리/콧대 주변 14·양 볼 광대 24·이마 10·관자 6·턱 6에 고르게 흩어짐.
  - **귀·귀걸이**: 해부 구조 7파트/쪽 유지, 좁아진 머리(HEAD_RX 0.195)에 맞춰 안쪽으로 **−0.034** 이동(base ±**0.195**, helix ±**0.200..0.207**, antihelix ±**0.2010..0.2025**, concha ±**0.1980** clay_blush #EBC3BB, tragus ±**0.203**, lobe ±**0.198**; EAR_Z **0.845**, helix z 0.809..0.883). 진주 귀걸이 pearl_r/l는 작은 스터드 r **0.0048**, center ±**0.1985**/−0.012/**0.800**.
  - **목**: NECK_PROFILE 반지름 **0.1123/0.1062/0.1037/0.1086**(기본 대비 +22%), z 범위 0.545~0.708 그대로.
  - **머리(83파트, 중앙 가르마·차분한 구리 웨이브)**: ① 속 두피 캡 hair_cap 1개(clay_hair_deep **#9E5C3B**, 변형 두피 **1.050배**, 120 az×36 링, 중앙 x=0 얇은 가르마 홈 깊이 **−0.0030**·폭 **0.010**이 이마 헤어라인 경계에서 0으로 페이드되어 정수리까지 이어짐, 매끈한 헤어라인 앞 **55.5°**/관자 **83°**/옆 **89°**/뒤 **131°**, 경계 −0.004) ② **정수리 클럼프 17개**(구리 **#D98A5F**, 3로브 groove 0.18, radial **14**, n=**22**, width_r **0.058~0.076**, thick_r **0.015~0.018**, 뿌리 lift **0.0012**·peak **0.0030~0.0048**·끝 lift **0.0012**, 뿌리 폭 계수 **0.42~0.46**, 뿌리 tuck-embed **0.008**(헤어라인 뿌리만; 정수리 극점 뿌리는 +0.0012 lift 유지), t=0.60~0.90 taper(끝 width **0.46**/thick **0.42**), t=0.90부터 팁 **0.008** 매몰, 중앙 가르마 클리어런스 **0.0020**이 정수리 극점 근처(radial z **0.82~0.94**)에서 **−0.050** 겹침으로 전환되어 폭이 조여지지 않고 극점 겹침으로 단일 완만 돔 실루엣·꼭대기 홈/노치 없음, 이마 헤어라인 앞뿌리(y≤−0.10)는 가르마를 겹쳐 덮음): **hair_crown_r01..r06 / l01..l06 / b01..b04 + 단일 중앙 브리지 c01**. r01/l01(가르마 앞 헤어라인 안쪽→관자 위), r02/l02(가르마 앞 정수리→앞측면), r03/l03(정수리 위→옆면), r04/l04(정수리 극점→옆뒤), r05/l05(브리징: 위 옆뒤 틈 덮음), **c01(단일 정면 중앙 브리지: az −90 정면 중심선을 정수리 앞 극점(pol 4)부터 헤어라인 위(pol 52)까지 폭 0.076으로 내려오며 끝을 뾰족하게 taper해 정면 꼭대기 중앙 골과 이마 위 V 홈을 매끄러운 구리 클럼프 하나로 덮음)**, **r06/l06(브리징: 앞옆 r02/r03/r04와 long 락 사이 쐐기 틈(az 약 −20, pol 59~68)을 덮음)**, b01/b02(뒤 정수리→뒤옆), b03/b04(뒤 정수리→뒤통수 안쪽). 뿌리 매몰·겹침·넓은 후반부 taper로 정수리 실루엣이 단일 완만 곡선이고 겹침 아티팩트·어두운 쐐기 틈·뾰족한 V 없음. ③ 바깥 긴 락 **16개**(구리, 3로브 groove **0.24~0.30**×0.65(전역 완화), radial **12**, n=28): hair_long_00..15, phi 14/24/34/44/54/64/74/86°와 거울 94..166°, z_top 1.05~1.10, z_end **0.44~0.53**, width_r **0.036~0.044**, thick_r **0.024~0.028**, ±0.006 레이어, 접선 amp 0.028~0.036 + radial S-웨이브 0.012~0.018, swirl ±8~14° ④ 중간 레이어 락 **8개**(구리, 2로브 groove 0.21, radial **10**, n=**20**) ⑤ 안쪽 속락 **5개**(clay_hair_deep **#9E5C3B**, radius −0.03, width_r 0.050, thick_r 0.029, radial **10**) ⑥ 앞옆 레이어 락 **4개**(구리, x 0.148~0.243, 상단 관자 경로 y −0.020..−0.030, width_r 0.044/0.048, thick_r 0.026/0.028, 수평 웨이브 ±0.013/±0.011, 귀 뒤 y≥+0.030에서 감싸며 귓불·스터드 노출, 끝 z 0.440을 어깨 뒤(+Y)로 묻음) ⑦ **가슴 앞 가닥 8개 hair_front_00..07**(구리, 좌우 4개씩 4층, 모두 3로브·뿌리 캡 안쪽 매몰·S-wave 0.022~0.028 + y 0.012~0.016·끝 납작·뾰족 taper **0.7배 end_w 0.189~0.217 / end_t 0.161~0.189**, 끝 z 0.540(카울 토러스 안) 및 y −0.040~−0.060(목 쪽, 코트 앞면 뒤), 얼굴 중앙·눈·볼·입은 가리지 않음): **00/04** 안쪽 프레임 가닥(관자 헤어라인→볼 옆 x≈0.185→목·카울 옆 z_end **0.540**, width_r **0.026**, thick_r **0.018**, groove 0.28, n=26, radial 10); **01/05** 목 옆 채우는 가닥(x 0.16~0.19, z_end **0.540**, width_r **0.028**, thick_r **0.019**, groove 0.27, n=24, radial 10); **02/06** 카울·코트 앞 가슴 가닥(z_end **0.540**, width_r **0.032**, thick_r **0.021**, groove 0.26, n=28, radial 11); **03/07** 어깨 바깥 물결 가닥(귀 뒤 감싸며 z_end **0.540**, width_r **0.036**, thick_r **0.023**, groove 0.30, n=26, radial 12). ⑧ 표면 스트랜드 리브 **16개**(구리, radial 6, n=**16**, radius **0.0045~0.0052**, ~72% 노출: crown 12 + long ridge 4) + **가는 스트랜드 리브 8개 hair_rib_fine_00..07**(구리, radius **0.0030~0.0038**, radial **5**, n=**16**, 양 끝 taper, 표면 위 ~70% 노출, 앞가닥 4 + 바깥 락 능선 4) ⑨ 잔머리 파트 없음(v9 리빌드에서 튀어나온 flyaway 4개 제거, 락 홈 진폭은 ellipse_lock_mesh에서 전역 0.65배로 완화해 촉수 인상 감소). 옛 헤어·귀·치아/입안 부품 이름 잔재도 없음.
- **재질**: Principled BSDF **15슬롯**(clay_skin, clay_blush, clay_brow_mouth, clay_lips, clay_hair_copper, clay_hair_deep, clay_coat_mint, clay_knit_cream, clay_pearl, clay_button, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil, clay_freckle). hex 팔레트 **15색**(**#F5D9C8**·**#EBC3BB**·**#8A5138**·**#D99A84**·**#D98A5F**·**#9E5C3B**·**#9CBFAD**·**#F1E4CB**·**#FFF7E8**·**#9A7148**·**#FFF9EE**·**#5C5742**·**#8F8A68**·**#1D1712**·**#E3B49C**)를 sRGB→linear 변환한 baseColorFactor, roughness 0.86~0.93(clay_freckle 0.88), metallic 0, Specular IOR Level 0.5.
- **임베드 노멀맵 2장(1024×1024 PNG, normalTexture 전용)**: `clay_normal`(평균 B {clay_st['mean_b']:.2f}, 최대 기울기 {clay_st['max_tilt_deg']:.2f}°)과 `fiber_normal`(평균 B {fiber_st['mean_b']:.2f}, 최대 기울기 {fiber_st['max_tilt_deg']:.2f}°). 공유 이미지 2장 → 텍스처 2개, 엔진 텍스처 메모리 8 MiB(디코드 RGBA 4 MiB×2; mip 포함 약 10.7 MiB, 실측 texture_bytes는 로그 참조).
  - 매핑(노멀맵 있는 재질 **8개**): clay_normal → clay_skin, clay_blush, clay_brow_mouth, clay_button. fiber_normal → clay_hair_copper, clay_hair_deep, clay_coat_mint, clay_knit_cream. 노멀맵 없음(매끈, 7개) → clay_lips, clay_pearl, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil, **clay_freckle**.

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

스크립트는 GLB를 export한 뒤 내부 계약(extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer uri 없음, 임베드 PNG 2장 1024×1024·디코드 4 MiB×2, textures 2개·normalTexture 전용·재질별 기대 이미지 매핑, skins/animations 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0·indices, material 8~15슬롯과 팔레트/PBR, 노멀맵 통계 가이드, bbox·높이 1.10~1.36, 필수 구성 파트(머리 83·crown 17·가슴 앞 hair_front_00..07·눈꺼풀 2종·다문 입 lips/mouth_line·주근깨 freckles·귀 7파트/쪽·코 1파트 nose_bridge·clay_hair_deep 파트)·headband·옛 헤어/귀/치아/입안 부품 부재·눈 레이어 재질, 삼각형 예산 ≤78,000)을 자체 검사 {len(checks)}개로 확인해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다. 검사 실패 시 빌드는 실패로 종료되며 출력 GLB는 계약 미검증 파일이므로 사용하면 안 된다.

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `{md5}` |
| GLB bytes | {glb_bytes} |
| vertices (POSITION accessor 합) | {verts} |
| triangles | {triangles} |
| primitives / material slots | {len(prims)} / {len(mat_docs)} |
| images / textures (임베드 PNG 1024×1024) | {len(images)} / {len(textures)} |
| 이미지 디코드 바이트 (RGBA, 각/합계) | {img_decoded[0] if img_decoded else 0} / {sum(img_decoded)} |
| 노멀맵 통계 | clay_normal meanB {clay_st['mean_b']:.2f} maxTilt {clay_st['max_tilt_deg']:.2f}° · fiber_normal meanB {fiber_st['mean_b']:.2f} maxTilt {fiber_st['max_tilt_deg']:.2f}° |
| Blender bbox min / max | ({bmin[0]:.4f}, {bmin[1]:.4f}, {bmin[2]:.4f}) / ({bmax[0]:.4f}, {bmax[1]:.4f}, {bmax[2]:.4f}) |
| glTF bbox min / max (Y-up) | ({gmin[0]:.4f}, {gmin[1]:.4f}, {gmin[2]:.4f}) / ({gmax[0]:.4f}, {gmax[1]:.4f}, {gmax[2]:.4f}) |
| 흉상 전체 높이 (glTF Y) | {height:.4f} |
| 빌더 | Blender {bpy.app.version_string} |

## 축·스케일

- Blender: Z-up, 정면 -Y. glTF export: Y-up, 정면 +Z (카메라는 +Z에서 정면을 본다).
- 1 unit = 1 m 관례, 흉상 전체 높이 약 {height:.3f} unit(허용 1.10~1.36). 원점은 바닥 중심 근처(코트·팔 절단면 z=0).

## 계약 검사 (script 자체 수행 {len(checks)}개, 전부 통과 시에만 출력)

{check_lines}

## 한계

- 단일 정적 메시 `clay_rena`, 스킨·애니메이션·모프타깃 없음.
- 노멀맵 2종은 전역 dominant-axis 평면 UV 투영을 공유하는 1024×1024 맵이라 지문이 부위별로 국소 배치된 것은 아니고, 실루엣을 깨는 실제 섬유 메시/보풀은 없다.
- PBR clay 경로(`hw_clay_pbr`)는 baseColor/normal/occlusion/emissive 텍스처만 사용하고 metallic-roughness/roughness는 무시한다. 노멀맵은 normalTexture 슬롯으로만 들어간다.
- TEXCOORD_0는 면 법선 지배축 기반 결정론적 평면 투영이다(부위별 아틀라스 아님). 노멀맵 이음새가 실루엣 근처에서 보일 수 있다.
- Bevel/Subdivision 모디파이어는 쓰지 않았다. analytic 프리미티브를 필요한 segment 수로 직접 생성해 정점 예산과 결정론을 확보했다.
- 클레이/비닐 인형 POC 스타일이며 사실적 해부·의상 디테일은 의도적으로 없고, 머리는 개별 두발 시뮬레이션 없이 83개 analytic 파트(속 캡 1 + 정수리 클럼프 17 + 바깥 3로브 락 16 + 중간 2로브 락 8 + 안쪽 속락 5 + 앞옆 레이어 락 4 + 가슴 앞 가닥 8 + 표면 리브 16 + 가는 리브 8)로 근사했다. 주근깨는 60개 납작 타원을 하나의 병합 파트로 만들었다.
- 귀는 helix/antihelix를 swept tube로, concha를 clay_blush ellipsoid로 근사한 해부 구조 7파트/쪽이며 실제 귓구멍·연골 홈을 파내지 않았다. 코는 별도 파트 5개(loft 콧대·코끝·콧방울·밑면)를 겹쳐 하나의 코로 읽히게 했고 콧구멍은 따로 뚫지 않았다. 입은 치아·입안 없이 다문 입술 두 개와 아주 얇은 입술 선으로 표현했다.
"""
with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme)

with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme)

print(
    "CLAY_RENA_BUILD ok path=%s outdir=%s bytes=%d md5=%s verts=%d tris=%d materials=%d images=%d textures=%d height=%.4f checks=%d_all_pass"
    % (glb_path, out_dir, glb_bytes, md5, verts, triangles, len(mat_docs), len(images), len(textures), height, len(checks))
)
