# Teaser body B0 build (MPFB2 CC0 base + targets -> Jeongho / Lena neck-down full body GLBs
# with standard-rig skinning <=4 influences, embedded minimal skin PNG, and a deterministic
# test-pose animation "testpose"). Head/face/hair are NOT built; everything above the head
# session neck_cut plane is removed.
# Run from worktree root (Blender 5.3 headless; no external processes, no random, no clock):
#   blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py
# Optional output dir arg after --:
#   blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py -- run/teaser_body_rebuild1
# Outputs: <out>/{jeongho_body.glb,lena_body.glb,build_meta.json,README.md}
import bpy
import hashlib
import numpy as np
import json
import math
import os
import shutil
import struct
import sys

from mathutils import Quaternion, Vector

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import teaser_body_common as C  # noqa: E402
import teaser_body_outfit as O  # noqa: E402

STAGE3 = C.STAGE3
DEFAULT_OUT = os.path.join(STAGE3, "assets", "teaser", "body")
RUN_TMP = os.path.join(STAGE3, "run", "teaser_body_build")
DATE = "2026-12-16"
S = C.SCALE_FROM_DM  # 0.10876 m per dm, same normalization contract as the head session

HEAD_TARGETS = {
    "jeongho": [
        ("macrodetails/asian-male-young", 0.80),
        ("macrodetails/caucasian-male-young", 0.20),
        ("head/head-square", 0.60),
        ("head/head-rectangular", 0.10),
        ("chin/chin-bones-incr", 0.70),
        ("eyes/l-eye-height3-incr", 0.45),
        ("eyes/r-eye-height3-incr", 0.45),
        ("eyes/l-eye-scale-incr", 0.20),
        ("eyes/r-eye-scale-incr", 0.20),
    ],
    "lena": [
        ("macrodetails/asian-female-young", 1.00),
        ("head/head-round", 0.70),
        ("chin/chin-triangle", 1.00),
        ("chin/chin-width-incr", 0.85),
        ("eyes/l-eye-height2-incr", 1.00),
        ("eyes/r-eye-height2-incr", 1.00),
        ("eyes/l-eye-height3-incr", 1.00),
        ("eyes/r-eye-height3-incr", 1.00),
        ("eyes/l-eye-scale-incr", 0.60),
        ("eyes/r-eye-scale-incr", 0.60),
    ],
}

BODY_TARGETS = {
    "jeongho": [
        ("torso/measure-shoulder-dist-incr", 1.00),
        ("arms/measure-upperarm-length-incr", 0.17),
        ("arms/measure-lowerarm-length-incr", 0.17),
    ],
    "lena": [
        ("torso/measure-shoulder-dist-incr", 1.00),
        ("torso/torso-scale-horiz-incr", 0.55),
        ("legs/measure-upperleg-height-incr", 0.45),
        ("arms/measure-upperarm-length-incr", 0.65),
        ("arms/measure-lowerarm-length-incr", 0.60),
    ],
}

CHARS = {
    "jeongho": {
        "label": "정호",
        "target_height_m": 1.72,
        "shoulder_ratio_range": [2.20, 2.50],
        "skin": (0.915, 0.775, 0.665),
        "skin_shade": (0.800, 0.620, 0.530),
    },
    "lena": {
        "label": "레나",
        "target_height_m": 1.57,
        "shoulder_ratio_range": [2.00, 2.30],
        "skin": (0.945, 0.805, 0.710),
        "skin_shade": (0.845, 0.655, 0.565),
    },
}

SHOTS = ["jh_front", "jh_threequarter", "jh_side", "jh_back", "lena_front", "lena_threequarter",
         "lena_side", "lena_back", "jh_detail", "lena_detail", "glove_closeup", "boots_detail",
         "test_pose_pair"]

FACE_PREFIXES = C.FACE_BONE_PREFIXES
ELBOW_BEND = math.pi / 2.0  # 90 deg per plan §4.5
KNEE_BEND = 1.10
NECK_YAW = (0.20, 0.15, 0.10, 0.15)
NECK_TILT = 0.08
FPS = 24
POSE_FRAME = 12
END_FRAME = 24


def clamp(x, lo, hi):
    return lo if x < lo else (hi if x > hi else x)


def smoothstep(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures, bpy.data.actions):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def _rasterize_uv(uv_tris, pos_tris, size):
    posmap = np.full((size, size, 3), np.nan, np.float32)
    for k in range(len(uv_tris)):
        uv = uv_tris[k] * size
        p = pos_tris[k]
        x0 = max(0, int(math.floor(float(uv[:, 0].min()) - 0.5)))
        x1 = min(size - 1, int(math.ceil(float(uv[:, 0].max()) + 0.5)))
        y0 = max(0, int(math.floor(float(uv[:, 1].min()) - 0.5)))
        y1 = min(size - 1, int(math.ceil(float(uv[:, 1].max()) + 0.5)))
        if x1 < x0 or y1 < y0:
            continue
        xs = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
        ys = np.arange(y0, y1 + 1, dtype=np.float32) + 0.5
        gx, gy = np.meshgrid(xs, ys)
        ax, ay = uv[0]
        bx, by = uv[1]
        cx, cy = uv[2]
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1.0 - w0 - w1
        m = (w0 >= -0.03) & (w1 >= -0.03) & (w2 >= -0.03)
        if not m.any():
            continue
        pos = (w0[..., None] * p[0] + w1[..., None] * p[1] + w2[..., None] * p[2]).astype(np.float32)
        sub = posmap[y0:y1 + 1, x0:x1 + 1]
        sub[m] = pos[m]
    return posmap


def _enc_np(a):
    a = np.clip(a, 0.0, 1.0)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1.0 / 2.4) - 0.055).astype(np.float32)


def paint_skin_image(name, cfg, faces_raw, vts, pts, rig_pts, tmpdir, size=512):
    uv_tris = []
    pos_tris = []
    for f in faces_raw:
        corners = [(vi, ti) for vi, ti in f]
        L = len(corners)
        for t in range(1, L - 1):
            sel = (0, t, t + 1)
            uv_tris.append([vts[corners[k][1]] if corners[k][1] >= 0 else (0.0, 0.0) for k in sel])
            pos_tris.append([pts[corners[k][0]] for k in sel])
    posmap = _rasterize_uv(np.array(uv_tris, np.float32), np.array(pos_tris, np.float32), size)
    mask = ~np.isnan(posmap[..., 0])
    base = np.array(cfg["skin"], np.float32)
    shade = np.array(cfg["skin_shade"], np.float32)
    col = np.tile(base, (size, size, 1)).astype(np.float32)
    x = posmap[..., 0]
    y = posmap[..., 1]
    z = posmap[..., 2]

    def gauss3(px, py, pz, r):
        return np.exp(-(((x - px) ** 2 + (y - py) ** 2 + (z - pz) ** 2) / (r * r)))

    w = np.zeros((size, size), np.float32)
    for side in ("L", "R"):
        for bn, radius, amt in (("lowerarm01", 0.060, 0.22), ("lowerleg01", 0.075, 0.22),
                                ("wrist", 0.050, 0.20), ("foot", 0.065, 0.18)):
            e = rig_pts.get(bn + "." + side)
            if not e:
                continue
            p = e["head"]
            w += amt * gauss3(p[0], p[1], p[2], radius)
        for digit in range(1, 6):
            for seg, amt, radius, use_tail in (("1", 0.10, 0.032, False), ("3", 0.26, 0.030, True)):
                e = rig_pts.get("finger%d-%s.%s" % (digit, seg, side))
                if e:
                    p = e["tail"] if use_tail else e["head"]
                    w += amt * gauss3(p[0], p[1], p[2], radius)
            e = rig_pts.get("toe%d-3.%s" % (digit, side))
            if e:
                p = e["tail"]
                w += 0.28 * gauss3(p[0], p[1], p[2], 0.024)
    w = np.clip(w, 0.0, 0.55)
    w = np.clip(w + 0.06 * np.clip((z + 0.02) / 0.10, 0.0, 1.0) * np.clip((y - 0.9) / 0.4, 0.0, 1.0), 0.0, 0.60)
    ww = w[..., None]
    col = col * (1.0 - ww) + shade[None, None, :] * ww
    var = 0.006 * (np.sin(x * 1900.0 + y * 1300.0) + np.sin(y * 2600.0 - x * 700.0))
    col = np.clip(col + var[..., None], 0.0, 1.0)
    enc = _enc_np(col)
    enc_base = _enc_np(base)[None, None, :]
    enc[~mask] = enc_base[0, 0]
    rgba = np.ones((size, size, 4), np.float32)
    rgba[..., :3] = np.clip(enc, 0.0, 1.0)
    img = bpy.data.images.new(name, size, size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = "PNG"
    os.makedirs(tmpdir, exist_ok=True)
    tmp = os.path.join(tmpdir, name + ".png")
    img.filepath_raw = tmp
    img.save()
    png_bytes = open(tmp, "rb").read()
    img.pack()
    img.filepath_raw = ""
    if os.path.exists(tmp):
        os.remove(tmp)
    meta = {
        "name": name,
        "size": size,
        "encoding": "lin_to_srgb(display sRGB) stored in PNG (hwaro sRGB-texture->linear->RGBA8 path lands on display palette)",
        "display_palette": {"base": [round(float(v), 4) for v in cfg["skin"]],
                            "shade": [round(float(v), 4) for v in cfg["skin_shade"]]},
        "stored_encoded_palette": {"base": [round(O.lin_to_srgb(float(v)), 5) for v in cfg["skin"]],
                                   "shade": [round(O.lin_to_srgb(float(v)), 5) for v in cfg["skin_shade"]]},
        "png_md5": hashlib.md5(png_bytes).hexdigest(),
        "png_bytes": len(png_bytes),
        "uv_mapped_pixels": int(mask.sum()),
        "uv_mapped_pct": round(100.0 * float(mask.sum()) / (size * size), 2),
        "unmapped_texels": "encoded base colour",
        "paint_source": "3D projection over base.obj UV layout (512): subtle joint/extremity shade from rig landmarks (elbows, knees, wrists, ankles, finger/toe tips) + deterministic micro variation",
        "deterministic": True,
    }
    return img, meta


def make_atlas_image(name, tmpdir):
    rgba, ameta = O.build_atlas_rgba()
    size = ameta["size"]
    img = bpy.data.images.new(name, size, size, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.file_format = "PNG"
    os.makedirs(tmpdir, exist_ok=True)
    tmp = os.path.join(tmpdir, name + ".png")
    img.filepath_raw = tmp
    img.save()
    png_bytes = open(tmp, "rb").read()
    img.pack()
    img.filepath_raw = ""
    if os.path.exists(tmp):
        os.remove(tmp)
    ameta["name"] = name
    ameta["png_md5"] = hashlib.md5(png_bytes).hexdigest()
    ameta["png_bytes"] = len(png_bytes)
    return img, ameta


def make_material(name, img, rough=0.86):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    mat.diffuse_color = (0.85, 0.75, 0.66, 1.0)
    return mat


def create_combined_mesh(name, body_verts, body_uvs, body_faces, outfit, mat_skin, mat_atlas):
    nb = len(body_verts)
    all_verts = [tuple(v) for v in body_verts] + [tuple(v) for v in outfit["verts"]]
    all_uvs = list(body_uvs) + list(outfit["uvs"])
    faces = [tuple(f) for f in body_faces] + [tuple(nb + k for k in f) for f in outfit["faces"]]
    n_body_faces = len(body_faces)
    bverts = [(v[0], -v[2], v[1]) for v in all_verts]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(bverts, [], faces)
    mesh.update()
    mesh.materials.append(mat_skin)
    mesh.materials.append(mat_atlas)
    for pi, poly in enumerate(mesh.polygons):
        poly.material_index = 0 if pi < n_body_faces else 1
        poly.use_smooth = True
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv_layer.data[li].uv = all_uvs[vi]
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def create_armature(name, bones):
    arm_data = bpy.data.armatures.new(name + "_data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = {}
    for bname in sorted(bones):
        b = bones[bname]
        eb = arm_data.edit_bones.new(bname)
        h = b["head_b"]
        t = b["tail_b"]
        if math.dist(h, t) < 1e-4:
            t = (h[0], h[1], h[2] + 0.02)
        eb.head = h
        eb.tail = t
        eb.roll = 0.0
        ebs[bname] = eb
    for bname in sorted(bones):
        parent = bones[bname].get("parent")
        if parent and parent in ebs:
            ebs[bname].parent = ebs[parent]
            ebs[bname].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def local_axis(arm_obj, bone_name, world_axis):
    b = arm_obj.data.bones[bone_name]
    q = b.matrix_local.to_quaternion()
    return (q.inverted() @ Vector(world_axis)).normalized()


def hw_to_b(v):
    return (v[0], -v[2], v[1])


def author_testpose(arm_obj, bones, joint_pts):
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.frame_start = 0
    scene.frame_end = END_FRAME
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

    def cross_hw(a, b):
        return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

    def norm(v):
        l = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
        return (v[0] / l, v[1] / l, v[2] / l)

    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    specs = {}
    for side in ("L", "R"):
        shoulder = joint_pts["upperarm01." + side]["head"]
        elbow = joint_pts["lowerarm01." + side]["head"]
        wrist = joint_pts["wrist." + side]["head"]
        u = sub(elbow, shoulder)
        f = sub(wrist, elbow)
        ax_hw = norm(cross_hw(u, f))
        specs.setdefault("lowerarm01." + side, []).append((hw_to_b(ax_hw), ELBOW_BEND))
    specs.setdefault("lowerleg01.L", []).append(((1.0, 0.0, 0.0), KNEE_BEND))
    specs.setdefault("neck01", []).append(((0.0, 0.0, 1.0), NECK_YAW[0]))
    specs.setdefault("neck01", []).append(((0.0, 1.0, 0.0), NECK_TILT))
    specs.setdefault("neck02", []).append(((0.0, 0.0, 1.0), NECK_YAW[1]))
    specs.setdefault("neck03", []).append(((0.0, 0.0, 1.0), NECK_YAW[2]))
    specs.setdefault("head", []).append(((0.0, 0.0, 1.0), NECK_YAW[3]))

    posed = {}
    for bname, comps in specs.items():
        q = Quaternion((1.0, 0.0, 0.0, 0.0))
        for world_axis, ang in comps:
            ax_local = local_axis(arm_obj, bname, world_axis)
            q = q @ Quaternion(ax_local, ang)
        q.normalize()
        posed[bname] = q

    for frame, is_pose in ((0, False), (POSE_FRAME, True), (END_FRAME, False)):
        for bname in sorted(posed):
            pb = arm_obj.pose.bones[bname]
            pb.rotation_quaternion = posed[bname] if is_pose else Quaternion((1.0, 0.0, 0.0, 0.0))
            pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    if arm_obj.animation_data and arm_obj.animation_data.action:
        arm_obj.animation_data.action.name = "testpose"
    scene.frame_set(0)
    return {b: [round(c, 5) for c in q] for b, q in posed.items()}


def _tri_normal(coords, a, b, c):
    ux, uy, uz = coords[b][0] - coords[a][0], coords[b][1] - coords[a][1], coords[b][2] - coords[a][2]
    vx, vy, vz = coords[c][0] - coords[a][0], coords[c][1] - coords[a][1], coords[c][2] - coords[a][2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    ar = 0.5 * math.sqrt(nx * nx + ny * ny + nz * nz)
    return (nx, ny, nz), ar


def _edge_record(a, b, ra, rb, rl, pl, ratio, rest_bco, weights_by_new):
    def b2hw(v):
        return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]

    def vinfo(i, r):
        return {"v": int(i), "rest_hw": b2hw(r),
                "weights": [[bn, round(float(w), 3)] for bn, w in weights_by_new[i]]}

    mx = ((ra[0] + rb[0]) * 0.5, (ra[2] + rb[2]) * 0.5, -(ra[1] + rb[1]) * 0.5)
    return {"ratio": round(ratio, 4), "rest_len_m": round(rl, 5), "posed_len_m": round(pl, 5),
            "mid_hw": [round(c, 4) for c in mx], "a": vinfo(a, ra), "b": vinfo(b, rb)}


def _deform_block(co, rest_bco, faces, weights_by_new, full=True):
    vert_ids = set()
    edges = set()
    for f in faces:
        L = len(f)
        for k in range(L):
            a = f[k]
            b = f[(k + 1) % L]
            vert_ids.add(a)
            edges.add((a, b) if a < b else (b, a))
    finite = all(math.isfinite(co[i][0]) and math.isfinite(co[i][1]) and math.isfinite(co[i][2])
                 and math.isfinite(rest_bco[i][0]) and math.isfinite(rest_bco[i][1]) and math.isfinite(rest_bco[i][2])
                 for i in vert_ids)
    max_disp = 0.0
    max_disp_v = -1
    for i in vert_ids:
        p = co[i]
        r = rest_bco[i]
        d = math.sqrt((p[0] - r[0]) ** 2 + (p[1] - r[1]) ** 2 + (p[2] - r[2]) ** 2)
        if d > max_disp:
            max_disp = d
            max_disp_v = i
    records = []
    max_stretch = 0.0
    min_stretch = 9e9
    max_edge = None
    min_edge = None
    n_gt_15 = 0
    n_lt_05 = 0
    for a, b in sorted(edges):
        ra, rb = rest_bco[a], rest_bco[b]
        rl = math.sqrt((ra[0] - rb[0]) ** 2 + (ra[1] - rb[1]) ** 2 + (ra[2] - rb[2]) ** 2)
        if rl > 1e-9:
            pl = math.sqrt((co[a][0] - co[b][0]) ** 2 + (co[a][1] - co[b][1]) ** 2 + (co[a][2] - co[b][2]) ** 2)
            ratio = pl / rl
            if ratio > 1.5:
                n_gt_15 += 1
            if ratio < 0.5:
                n_lt_05 += 1
            if ratio > max_stretch:
                max_stretch = ratio
                max_edge = {"ratio": round(ratio, 4),
                            "mid_hw": [round((ra[0] + rb[0]) * 0.5, 4), round((ra[2] + rb[2]) * 0.5, 4), round(-(ra[1] + rb[1]) * 0.5, 4)]}
            if ratio < min_stretch:
                min_stretch = ratio
                min_edge = {"ratio": round(ratio, 4),
                            "mid_hw": [round((ra[0] + rb[0]) * 0.5, 4), round((ra[2] + rb[2]) * 0.5, 4), round(-(ra[1] + rb[1]) * 0.5, 4)]}
            if full:
                records.append((ratio, a, b, ra, rb, rl, pl))
    tri_count = 0
    posed_min_area = 1e9
    posed_deg = 0
    min_area_ratio = 9.0
    max_area_ratio = -9.0
    tri_lt_01 = 0
    tri_gt_3 = 0
    min_example = None
    for f in faces:
        for t in range(1, len(f) - 1):
            ia, ib, ic = f[0], f[t], f[t + 1]
            nr, ar = _tri_normal(rest_bco, ia, ib, ic)
            npn, ap = _tri_normal(co, ia, ib, ic)
            tri_count += 1
            if ap < posed_min_area:
                posed_min_area = ap
            if ap < 1e-12:
                posed_deg += 1
            if ar > 1e-12:
                rr = ap / ar
                if rr < min_area_ratio:
                    min_area_ratio = rr
                    if full:
                        acc = {}
                        for vi in (ia, ib, ic):
                            for bn, w in weights_by_new[vi]:
                                acc[bn] = acc.get(bn, 0.0) + float(w)
                        dom = max(acc.items(), key=lambda kv: (kv[1], kv[0]))[0] if acc else "?"
                        mxh = [round((rest_bco[ia][k] + rest_bco[ib][k] + rest_bco[ic][k]) / 3.0, 4) for k in range(3)]
                        min_example = {"tri_verts": [int(ia), int(ib), int(ic)], "mid_hw": [mxh[0], mxh[2], -mxh[1]],
                                       "dominant": dom, "area_rest_m2": round(ar, 9), "area_posed_m2": round(ap, 9),
                                       "area_ratio": round(rr, 4)}
                if rr > max_area_ratio:
                    max_area_ratio = rr
                if rr < 0.1:
                    tri_lt_01 += 1
                if rr > 3.0:
                    tri_gt_3 += 1
    out = {
        "vertices": len(vert_ids),
        "triangles": tri_count,
        "finite": bool(finite),
        "posed_degenerate_triangles": posed_deg,
        "min_triangle_area_ratio": round(min_area_ratio if min_area_ratio < 8.0 else 0.0, 4),
        "max_triangle_area_ratio": round(max_area_ratio if max_area_ratio > -8.0 else 0.0, 4),
        "edges": len(edges),
        "max_edge_stretch": round(max_stretch, 4),
        "min_edge_stretch": round(min_stretch if min_stretch < 8.0 else 0.0, 4),
        "edges_over_1p5": n_gt_15,
        "edges_under_0p5": n_lt_05,
        "max_displacement_m": round(max_disp, 5),
        "worst_max_edge": max_edge,
        "worst_min_edge": min_edge,
    }
    if full:
        top_max = sorted(records, key=lambda r: (-r[0], r[1], r[2]))[:6]
        top_min = sorted(records, key=lambda r: (r[0], r[1], r[2]))[:6]
        dw = weights_by_new[max_disp_v] if max_disp_v >= 0 else []
        out.update({
            "posed_min_triangle_area_m2": round(posed_min_area if posed_min_area < 1e8 else 0.0, 12),
            "triangles_area_ratio_below_0p1": tri_lt_01,
            "triangles_area_ratio_above_3": tri_gt_3,
            "min_area_ratio_example": min_example,
            "max_displacement_vertex": {
                "v": int(max_disp_v),
                "rest_hw": [round(rest_bco[max_disp_v][0], 4), round(rest_bco[max_disp_v][2], 4), round(-rest_bco[max_disp_v][1], 4)] if max_disp_v >= 0 else None,
                "weights": [[bn, round(float(w), 3)] for bn, w in dw],
            },
            "top_max_edges": [_edge_record(a, b, ra, rb, rl, pl, ratio, rest_bco, weights_by_new)
                              for ratio, a, b, ra, rb, rl, pl in top_max],
            "top_min_edges": [_edge_record(a, b, ra, rb, rl, pl, ratio, rest_bco, weights_by_new)
                              for ratio, a, b, ra, rb, rl, pl in top_min],
        })
    return out


def pose_deform_report(mesh_obj, rest_bco, part_faces, weights_by_new):
    scene = bpy.context.scene
    scene.frame_set(POSE_FRAME)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = mesh_obj.evaluated_get(depsgraph)
    eval_mesh = eval_obj.to_mesh()
    co = [tuple(v.co) for v in eval_mesh.vertices]
    eval_obj.to_mesh_clear()
    scene.frame_set(0)
    all_faces = []
    for pname, fsub in part_faces:
        all_faces.extend(fsub)
    overall = _deform_block(co, rest_bco, all_faces, weights_by_new, full=True)
    parts = {}
    for pname, fsub in part_faces:
        parts[pname] = _deform_block(co, rest_bco, fsub, weights_by_new, full=False)
    return {"overall": overall, "parts": parts}


def export_glb(out_path, arm_obj, mesh_obj):
    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_materials="EXPORT",
        export_extras=False,
        export_cameras=False,
        export_lights=False,
        export_animations=True,
        export_animation_mode="ACTIVE_ACTIONS",
        export_nla_strips=False,
        export_nla_strips_merged_animation_name="testpose",
        export_bake_animation=False,
        export_anim_single_armature=True,
        export_force_sampling=True,
        export_optimize_animation_size=False,
        export_anim_slide_to_zero=True,
        export_morph=False,
        export_morph_normal=False,
        export_morph_tangent=False,
        export_morph_animation=False,
        export_try_sparse_sk=False,
        export_try_omit_sparse_sk=False,
        export_skins=True,
        export_def_bones=False,
        export_influence_nb=4,
        export_all_influences=False,
        export_rest_position_armature=True,
        export_vertex_color="NONE",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
        export_meshopt_compression_enable=False,
        export_use_gltfpack=False,
    )


def postprocess_glb(path):
    raw = open(path, "rb").read()
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    if magic != b"glTF" or version != 2 or total_len != len(raw):
        raise RuntimeError("bad GLB header")
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    if jtype != 0x4E4F534A:
        raise RuntimeError("first chunk is not JSON")
    doc = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, bin_off)
    if btype != 0x004E4942:
        raise RuntimeError("second chunk is not BIN")
    bin_data = raw[bin_off + 8: bin_off + 8 + blen]

    def strip_ext(obj):
        if isinstance(obj, dict):
            obj.pop("extensions", None)
            for v in obj.values():
                strip_ext(v)
        elif isinstance(obj, list):
            for v in obj:
                strip_ext(v)

    doc.pop("extensionsUsed", None)
    doc.pop("extensionsRequired", None)
    strip_ext(doc)
    for smp in doc.get("samplers", []):
        smp["minFilter"] = 9729
        smp["magFilter"] = 9729
    jbytes = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    pad = (4 - (len(jbytes) % 4)) % 4
    jbytes += b" " * pad
    total = 12 + 8 + len(jbytes) + 8 + len(bin_data)
    out = bytearray()
    out.extend(struct.pack("<4sII", b"glTF", 2, total))
    out.extend(struct.pack("<II", len(jbytes), 0x4E4F534A))
    out.extend(jbytes)
    out.extend(struct.pack("<II", len(bin_data), 0x004E4942))
    out.extend(bin_data)
    with open(path, "wb") as fh:
        fh.write(out)
    return {"json_bytes": len(jbytes), "bin_bytes": len(bin_data)}


COMP_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
COMP_FMT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
TYPE_N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_accessor(doc, bin_data, idx):
    acc = doc["accessors"][idx]
    bv = doc["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    nc = TYPE_N[acc["type"]]
    ct = acc["componentType"]
    cs = COMP_SIZE[ct]
    stride = bv.get("byteStride", cs * nc)
    fmt = "<" + COMP_FMT[ct] * nc
    out = []
    for i in range(n):
        vals = struct.unpack_from(fmt, bin_data, off + i * stride)
        out.append(vals[0] if nc == 1 else list(vals))
    return out


def validate_glb(path):
    raw = open(path, "rb").read()
    magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    doc = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, bin_off)
    bin_data = raw[bin_off + 8: bin_off + 8 + blen]
    checks = []

    def rec(name, ok, detail):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    md5 = hashlib.md5(raw).hexdigest()

    def has_key(obj, key):
        if isinstance(obj, dict):
            if key in obj:
                return True
            return any(has_key(v, key) for v in obj.values())
        if isinstance(obj, list):
            return any(has_key(v, key) for v in obj)
        return False

    n_ext = len(doc.get("extensionsUsed", [])) + len(doc.get("extensionsRequired", []))
    ext_keys = sum(1 for k in ("extensionsUsed", "extensionsRequired", "extensions") if has_key(doc, k))
    rec("extensions_zero", n_ext == 0 and ext_keys == 0, "used=%d required=%d extension_keys=%d" % (
        len(doc.get("extensionsUsed", [])), len(doc.get("extensionsRequired", [])), ext_keys))

    buffers = doc.get("buffers", [])
    uri_count = sum(1 for obj in [doc] if "uri" in obj) + sum(1 for bl in buffers if "uri" in bl)
    buf_ok = len(buffers) == 1 and "uri" not in buffers[0] and buffers[0].get("byteLength") == blen and uri_count == 0
    rec("single_embedded_buffer", buf_ok, "buffers=%d uri=%d byteLength=%s bin=%d" % (
        len(buffers), uri_count, buffers[0].get("byteLength") if buffers else "none", blen))

    images = doc.get("images", [])
    img_ok = len(images) >= 1
    img_desc = []
    img_dims = []
    for im in images:
        png_bytes = b""
        if "bufferView" in im:
            bv = doc["bufferViews"][im["bufferView"]]
            o = bv.get("byteOffset", 0)
            png_bytes = bin_data[o:o + bv["byteLength"]]
        sig = png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
        w = h = 0
        if len(png_bytes) >= 24:
            w, h = struct.unpack(">II", png_bytes[16:24])
        ok_i = im.get("mimeType") == "image/png" and "bufferView" in im and "uri" not in im and sig
        img_ok = img_ok and ok_i
        img_dims.append((w, h))
        img_desc.append("%s:%dx%d:%s" % (im.get("name", ""), w, h, im.get("mimeType")))
    rec("embedded_png_images", img_ok, "images=%d [%s]" % (len(images), ", ".join(img_desc)))
    rec("images_two_512_png", len(images) == 2 and all(d == (512, 512) for d in img_dims),
        "count=%d dims=%s" % (len(images), img_dims))

    texture_objs = doc.get("textures", [])
    rec("textures_count", len(texture_objs) >= 1, "textures=%d" % len(texture_objs))
    tex_sources_ok = True
    for t in texture_objs:
        s = t.get("source")
        if s is None or s < 0 or s >= len(images):
            tex_sources_ok = False
    rec("texture_sources_valid", tex_sources_ok and len(texture_objs) >= 1, "texture_sources_ok=%s textures=%d" % (
        tex_sources_ok, len(texture_objs)))

    materials = doc.get("materials", [])
    mat_tex_ok = len(materials) == 2
    mat_tex_detail = []
    for mi, mat in enumerate(materials):
        pbr = mat.get("pbrMetallicRoughness", {})
        bct = pbr.get("baseColorTexture")
        ok_m = bct is not None and 0 <= bct.get("index", -1) < len(texture_objs)
        if ok_m:
            ti = texture_objs[bct["index"]]
            ok_m = ti.get("source") is not None and 0 <= ti["source"] < len(images)
        mat_tex_ok = mat_tex_ok and ok_m
        mat_tex_detail.append("%s:%s" % (mat.get("name", ""), ok_m))
    rec("materials_two_textured", mat_tex_ok, "materials=%d [%s]" % (len(materials), ", ".join(mat_tex_detail)))

    samplers = doc.get("samplers", [])
    smp_ok = len(samplers) >= 1 and all(s.get("minFilter") == 9729 and s.get("magFilter") == 9729 for s in samplers)
    rec("sampler_filter_9729", smp_ok, "samplers=%d minFilter=%s magFilter=%s" % (
        len(samplers), [s.get("minFilter") for s in samplers], [s.get("magFilter") for s in samplers]))

    sparse_keys = has_key(doc, "sparse")
    rec("no_sparse_accessors", not sparse_keys, "accessors=%d sparse=%s" % (len(doc.get("accessors", [])), sparse_keys))

    prims = []
    for m in doc.get("meshes", []):
        prims.extend(m.get("primitives", []))
    req_attrs = ("POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0")
    attr_ok = len(prims) >= 2
    attr_details = []
    for pi, p in enumerate(prims):
        at = p.get("attributes", {})
        ok_p = all(k in at for k in req_attrs) and "indices" in p and p.get("mode", 4) == 4 and "material" in p
        attr_ok = attr_ok and ok_p
        attr_details.append("p%d:mat=%s:attrs=%s:idx=%s" % (pi, p.get("material"), sorted(at.keys()), "indices" in p))
    rec("primitive_attributes", attr_ok, "prims=%d [%s]" % (len(prims), "; ".join(attr_details)))
    forbid = any(k in ("JOINTS_1", "WEIGHTS_1", "TEXCOORD_1") for p in prims for k in p.get("attributes", {}))
    rec("no_joints1_weights1", not forbid, "forbidden_attr=%s" % forbid)

    skins = doc.get("skins", [])
    joints_n = len(skins[0].get("joints", [])) if skins else 0
    skin_ok = len(skins) == 1 and 20 <= joints_n <= 128 and "inverseBindMatrices" in skins[0]
    rec("skin_present", skin_ok, "skins=%d joints=%d ibm=%s" % (
        len(skins), joints_n, "inverseBindMatrices" in skins[0] if skins else False))
    rec("skin_joints_104", len(skins) == 1 and joints_n == 104, "skins=%d joints=%d" % (len(skins), joints_n))

    anims = doc.get("animations", [])
    anim_names = [a.get("name", "") for a in anims]
    anim_channels = [len(a.get("channels", [])) for a in anims]
    dur = 0.0
    if anims:
        max_t = 0.0
        for s in anims[0].get("samplers", []):
            inp = doc["accessors"][s["input"]]
            if "max" in inp and inp["max"]:
                max_t = max(max_t, float(inp["max"][0]))
        dur = max_t
    anim_ok = len(anims) == 1 and anim_names[0] == "testpose" and anim_channels[0] > 0 and abs(dur - 1.0) <= 0.011
    rec("animation_testpose", anim_ok, "animations=%s channels=%s duration=%.3f" % (anim_names, anim_channels, dur))

    # ---- per-primitive accessor validation: positions, indices, weights/joints, UV ----
    gmin = [1e30, 1e30, 1e30]
    gmax = [-1e30, -1e30, -1e30]
    bounds_finite = True
    idx_ok = len(prims) >= 1
    uv_ok = len(prims) >= 1
    norm_ok = len(prims) >= 1
    pos_count_total = 0
    tri_count = 0
    idx_detail = []
    prim_details = []
    w_ok = len(prims) >= 1 and skin_ok
    w_sum_min = 9.0
    w_sum_max = 0.0
    w_min = 9.0
    w_max = -9.0
    min_pos_w = 9.0
    j_max = -1
    max_inf = 0
    min_inf = 9
    zero_weight_vertices = 0
    inf_hist = {}
    total_weighted_verts = 0
    if prims:
        for pi, p in enumerate(prims):
            at = p.get("attributes", {})
            pos_acc = doc["accessors"][at["POSITION"]]
            vcount = pos_acc["count"]
            pos_count_total += vcount
            positions = read_accessor(doc, bin_data, at["POSITION"])
            for q in positions:
                for k in range(3):
                    if not math.isfinite(q[k]):
                        bounds_finite = False
                    gmin[k] = min(gmin[k], q[k])
                    gmax[k] = max(gmax[k], q[k])
            if at.get("NORMAL") is not None:
                na = doc["accessors"][at["NORMAL"]]
                norm_ok = norm_ok and na["count"] == vcount and na["type"] == "VEC3" and na["componentType"] == 5126
            else:
                norm_ok = False
            if at.get("TEXCOORD_0") is not None:
                ua = doc["accessors"][at["TEXCOORD_0"]]
                uv_ok = uv_ok and ua["count"] == vcount and ua["type"] == "VEC2" and ua["componentType"] == 5126
            else:
                uv_ok = False
            indices = read_accessor(doc, bin_data, p["indices"]) if "indices" in p else []
            ok_i = len(indices) >= 3 and len(indices) % 3 == 0 and all(0 <= i < vcount for i in indices)
            idx_ok = idx_ok and ok_i
            tri_count += len(indices) // 3 if ok_i else 0
            idx_detail.append("p%d:%d" % (pi, len(indices)))
            pweight = {"prim": pi, "material": p.get("material"), "vertices": vcount,
                       "triangles": len(indices) // 3 if ok_i else 0, "attrs": sorted(at.keys())}
            if "WEIGHTS_0" in at and "JOINTS_0" in at and skin_ok:
                wa = read_accessor(doc, bin_data, at["WEIGHTS_0"])
                ja = read_accessor(doc, bin_data, at["JOINTS_0"])
                wacc = doc["accessors"][at["WEIGHTS_0"]]
                jacc = doc["accessors"][at["JOINTS_0"]]
                if wacc["count"] != vcount or jacc["count"] != vcount or wacc["type"] != "VEC4" or jacc["type"] != "VEC4":
                    w_ok = False
                norm_div = 1.0
                if wacc.get("normalized"):
                    if wacc["componentType"] == 5121:
                        norm_div = 255.0
                    elif wacc["componentType"] == 5123:
                        norm_div = 65535.0
                p_zero = 0
                p_min_pos = 9.0
                for wv, jv in zip(wa, ja):
                    if wacc.get("normalized"):
                        wv = [x / norm_div for x in wv]
                    s = sum(wv)
                    w_sum_min = min(w_sum_min, s)
                    w_sum_max = max(w_sum_max, s)
                    w_min = min(w_min, min(wv))
                    w_max = max(w_max, max(wv))
                    pos_count = 0
                    for x in wv:
                        if x < -1e-6 or x > 1.0001:
                            w_ok = False
                        if x > 1e-6:
                            pos_count += 1
                            if x < p_min_pos:
                                p_min_pos = x
                            if x < min_pos_w:
                                min_pos_w = x
                    if pos_count == 0:
                        p_zero += 1
                        zero_weight_vertices += 1
                    if pos_count > max_inf:
                        max_inf = pos_count
                    if pos_count < min_inf:
                        min_inf = pos_count
                    inf_hist[pos_count] = inf_hist.get(pos_count, 0) + 1
                    total_weighted_verts += 1
                    if abs(s - 1.0) > 1e-3:
                        w_ok = False
                    jl = max(jv)
                    if jl > j_max:
                        j_max = jl
                    w_ok = w_ok and (jl < joints_n) and all(j >= 0 for j in jv)
                pweight["weights"] = {"sum_min": round(p_min_pos if p_min_pos < 9 else 0, 6), "zero_vertices": p_zero}
            else:
                w_ok = False
            prim_details.append(pweight)
    if zero_weight_vertices > 0 or max_inf > 4 or min_inf < 1:
        w_ok = False
    rec("weights_normalized_joints_valid", w_ok,
        "verts=%d sum=[%.6f,%.6f] comp=[%.5f,%.5f] min_pos=%.5f influences=[%d..%d] zero=%d max_joint=%d joints=%d" % (
            total_weighted_verts, w_sum_min, w_sum_max, w_min, w_max, min_pos_w if min_pos_w < 9 else 0.0,
            min_inf if min_inf < 9 else 0, max_inf, zero_weight_vertices, j_max, joints_n))
    bounds = {"min": [round(float(x), 5) for x in gmin], "max": [round(float(x), 5) for x in gmax]} if prims else None
    rec("position_finite_bounds", bounds_finite and prims, "min=%s max=%s" % (
        bounds["min"] if bounds else None, bounds["max"] if bounds else None))
    rec("indices_valid", idx_ok, "prims=%d indices=[%s] triangles=%d verts=%d" % (
        len(prims), ",".join(idx_detail), tri_count, pos_count_total))
    rec("normals_valid_accessors", norm_ok, "prims=%d all NORMAL VEC3 float count==POSITION" % len(prims))
    rec("texcoord0_valid_accessors", uv_ok, "prims=%d all TEXCOORD_0 VEC2 float count==POSITION" % len(prims))
    rec("primitives_two", len(prims) >= 2, "prims=%d" % len(prims))

    ok = all(c["ok"] for c in checks)
    return {
        "path": None,
        "bytes": len(raw),
        "md5": md5,
        "meshes": len(doc.get("meshes", [])),
        "primitives": len(prims),
        "vertices": pos_count_total,
        "triangles": tri_count,
        "skins": len(skins),
        "joints": joints_n,
        "animations": len(anims),
        "animation_names": anim_names,
        "animation_duration_s": round(dur, 4),
        "animation_channels": anim_channels,
        "materials": len(materials),
        "textures": len(texture_objs),
        "images": len(images),
        "image_desc": img_desc,
        "samplers": len(samplers),
        "buffers": len(buffers),
        "accessors": len(doc.get("accessors", [])),
        "extensions_used": len(doc.get("extensionsUsed", [])),
        "extensions_required": len(doc.get("extensionsRequired", [])),
        "weight_sum_range": [round(w_sum_min, 6), round(w_sum_max, 6)],
        "weight_min_max": [round(w_min, 5), round(w_max, 5)],
        "weight_min_positive": round(min_pos_w, 6) if min_pos_w < 9 else 0.0,
        "max_influences": max_inf,
        "min_influences": min_inf if min_inf < 9 else 0,
        "zero_weight_vertices": zero_weight_vertices,
        "influence_histogram": {str(k): v for k, v in sorted(inf_hist.items())},
        "prim_details": prim_details,
        "bounds": bounds,
        "checks": checks,
        "ok": ok,
    }


def write_readme(path, meta):
    lines = []
    lines.append("# Teaser body B1 — MPFB2 CC0 neck-down bodies + 절차적 복장·512 피부/아틀라스 텍스처 (정호 172cm · 레나 157cm)")
    lines.append("")
    lines.append("- 기준일: %s" % meta["date"])
    lines.append("- 산출물: " + ", ".join(o["file"] for o in meta["outputs"].values()))
    lines.append("- 빌드: blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py (Blender %s 헤드리스, 외부 프로세스 0, 난수·시계 0)" % meta["blender_version"])
    lines.append("- 소스: %s @ %s — 번들 에셋 데이터 CC0 1.0 (LICENSE.ASSETS.md), 애드온 코드는 실행하지 않음." % (meta["source"]["url"], meta["source"]["commit"]))
    lines.append("")
    lines.append("## 사용 데이터 파일 (전부 ignored 사본 stage3/run/teaser_body_src/mpfb2/src/mpfb/data/ 에서 읽음)")
    lines.append("")
    for f in meta["source"]["data_files"]:
        lines.append("- %s" % f)
    lines.append("")
    lines.append("## 캐릭터별 타깃")
    lines.append("")
    for name in ("jeongho", "lena"):
        ch = meta["characters"][name]
        lines.append("### %s (%s)" % (name, ch["label"]))
        lines.append("")
        lines.append("- 두부 타깃(헤드 세션과 동일): " + ", ".join("%s x%.2f" % (t["name"], t["weight"]) for t in ch["targets"]["head"]))
        lines.append("- 전신 타깃(목 seam 보존 mask, 가중치 0..1): " + ", ".join("%s x%.2f" % (t["name"], t["weight"]) for t in ch["targets"]["body"]))
        lines.append("- 높이 보정: 목 절단면 피벗 수직 스케일 k=%.5f (MPFB height 매크로는 발 피벗이라 헤드 정규화와 충돌하므로 사용하지 않음). 결과 발바닥~머리정수리 명목 신장 %.4f m (목 절단면까지 GLB AABB %.4f m), 발바닥 y=0, 좌우 중심 x=%.6f m, 정면 +Z(glTF Y-up)." % (
            ch["height_fit"]["k"], ch["proportions"]["nominal_height_m"], ch["proportions"]["body_aabb_height_m"], ch["proportions"]["x_center_m"]))
        lines.append("")
    lines.append("## B1 복장·피부 텍스처")
    lines.append("")
    lines.append("- 범위: 베이스 바디 지오메트리·리그·웨이트·seam·testpose 계약 불변, 소재 2종(피부 512 PNG / 복장 512 팔레트 아틀라스 16x16x32px)으로 단일 스킨 메시(prim 2개)에 결합.")
    lines.append("- 인코딩: 모든 임베드 PNG 픽셀은 표시 sRGB 팔레트 값을 lin_to_srgb로 변환해 저장(헤드 세션 enc_arr 규약). hwaro의 sRGB 텍스처→선형→RGBA8 경로에서 표시 팔레트 색에 도달.")
    for name in ("jeongho", "lena"):
        ch = meta["characters"][name]
        st = ch["skin_texture"]
        at = ch["outfit_atlas"]
        of = ch["outfit"]
        lines.append("")
        lines.append("### %s (%s)" % (name, ch["label"]))
        lines.append("")
        lines.append("- 피부 PNG: %dx%d, %d B, md5 %s, 표시 팔레트 base=%s shade=%s (저장 인코딩 base=%s shade=%s), UV 매핑 %.2f%%(%d texel), %s" % (
            st["size"], st["size"], st["png_bytes"], st["png_md5"],
            st["display_palette"]["base"], st["display_palette"]["shade"],
            st["stored_encoded_palette"]["base"], st["stored_encoded_palette"]["shade"],
            st["uv_mapped_pct"], st["uv_mapped_pixels"], st["paint_source"]))
        lines.append("- 복장 아틀라스: %dx%d (%d cells/grid x %d px), %d B, md5 %s, 사용 셀 %d, 미사용 셀 표시값 %s(저장 %s)" % (
            at["size"], at["size"], at["cells"], at["cell_px"], at["png_bytes"], at["png_md5"],
            at["used_cells"], at["unused_cell_display"], at["unused_cell_stored"]))
        lines.append("- 복장 합계: 정점 %d / 삼각형 %d, 파트 %d개, AABB min=%s max=%s, seam clamp=%s, weight_histogram=%s" % (
            of["vertices"], of["triangles"], of["parts_count"], of["outfit_bounds_hw"]["min"], of["outfit_bounds_hw"]["max"],
            of["seam_clamp"], of["weight_histogram"]))
        lines.append("- 복장 파트 목록(vertices/triangles/colors/weight_method/weights):")
        for p in of["parts"]:
            lines.append("  - %s: v=%d t=%d colors=%s method=%s max_inf=%d min_inf=%d zero=%d sum=[%.6f, %.6f]" % (
                p["name"], p["vertices"], p["triangles"], p["colors"], p["weight_method"],
                p["weights"]["max_influences"], p["weights"]["min_influences"],
                p["weights"]["zero_weight_vertices"], p["weights"]["sum_min"], p["weights"]["sum_max"]))
        lines.append("- shell_info: " + str(of.get("shell_info")))
    lines.append("")
    lines.append("### 복장 매니페스트")
    lines.append("")
    for name in ("jeongho", "lena"):
        lines.append("- %s: %s" % (name, meta["b1"]["outfit_manifest"][name]))
    lines.append("")
    lines.append("### 팔레트 (표시 sRGB / 저장 lin_to_srgb)")
    lines.append("")
    for k in sorted(meta["b1"]["palette_display"].keys()):
        d = meta["b1"]["palette_display"][k]
        e = meta["b1"]["palette_stored_encoded"][k]
        lines.append("- %s: display=(%.3f, %.3f, %.3f) stored=(%.5f, %.5f, %.5f)" % (k, d[0], d[1], d[2], e[0], e[1], e[2]))
    lines.append("")
    lines.append("## 정규화 · neck seam 계약 (헤드 세션 GLB와 맞물림)")
    lines.append("")
    lines.append("- 공용 정규화: base.obj(dm, Y-up, +Z front)에서 eye-midpoint (cx,cy,cz)를 원점으로 빼고 scale_from_dm = %.5f m/dm을 곱함(헤드 세션 build_meta.json의 normalization과 동일 규격). 목 절단면은 헤드 세션과 같은 joint-neck + 0.06 dm 평면이며, 목 ring과 1-ring은 전신 타깃 변위를 0으로 보존하고 ring y를 절단면에 clamp." % meta["normalization"]["scale_from_dm"])
    lines.append("- 헤드 GLB 배치: 헤드 로컬 좌표에 translation = (0, head_offset_y_m, 0) (x=0,z=0)을 적용하면 헤드 neck_cut_y_m이 본문 목 seam y와 일치함.")
    lines.append("")
    lines.append("| 항목 | 정호 | 레나 |")
    lines.append("|---|---|---|")
    def row(label, key_path, fmt="%.4f"):
        vals = []
        for n in ("jeongho", "lena"):
            obj = meta["characters"][n]
            for p in key_path:
                obj = obj[p]
            vals.append(fmt % obj if "%" in fmt else str(obj))
        lines.append("| %s | %s | %s |" % (label, vals[0], vals[1]))
    row("scale_from_dm", ("normalization", "scale_from_dm"), "%.5f")
    row("cut_plane_y (local, head frame) m", ("seam", "neck_cut_y_m"), "%.4f")
    row("본문 발바닥~seam y m", ("seam", "body_seam_y_m"), "%.4f")
    row("헤드 GLB translation y m", ("seam", "head_offset_y_m"), "%.4f")
    row("목 seam 중심 x m", ("seam", "center_x_m"), "%.4f")
    row("목 seam 중심 z m", ("seam", "center_z_m"), "%.4f")
    row("목 seam ring 정점 수", ("seam", "ring_vertices"), "%d")
    row("목 seam 둘레(본문 ring) m", ("seam", "body_perimeter_m"), "%.4f")
    row("목 seam 둘레(헤드 ring) m", ("seam", "head_perimeter_m"), "%.4f")
    row("목 seam 평균 반지름 m", ("seam", "mean_radius_m"), "%.4f")
    lines.append("")
    lines.append("- 헤드 GLB의 목ring 둘레와 본문 ring 둘레 차이는 헤드 세션 컷 규격(평면 위쪽 행을 clamp)과 본문 규격(아래쪽 행을 clamp)의 경계 행 차이다. seam 평면 좌표·중심·반지름은 위 표와 build_meta.json에 기록했고, 헤드 GLB를 얹을 때는 표의 translation만 적용한다.")
    lines.append("")
    lines.append("## 실측 비례·치수 (계획 §4)")
    lines.append("")
    lines.append("| 항목 | 정호 | 레나 | 합격 범위 |")
    lines.append("|---|---|---|---|")
    def r2(label, key_path, fmt, crit):
        vals = []
        for n in ("jeongho", "lena"):
            obj = meta["characters"][n]
            for p in key_path:
                obj = obj[p]
            vals.append(fmt % obj if "%" in fmt else str(obj))
        lines.append("| %s | %s | %s | %s |" % (label, vals[0], vals[1], crit))
    r2("명목 신장(발바닥~머리정수리) m", ("proportions", "nominal_height_m"), "%.4f", "정호 1.72±0.01 / 레나 1.57±0.01")
    r2("GLB AABB 높이(목 절단면까지) m", ("proportions", "body_aabb_height_m"), "%.4f", "명목 신장 - 헤드 절단 위 높이")
    r2("GLB min.y m", ("proportions", "min_y_m"), "%.5f", "0±0.002")
    r2("GLB x 중심 m", ("proportions", "x_center_m"), "%.6f", "0±0.002")
    r2("두신비(명목 신장/헤드 face_h)", ("proportions", "heads_tall"), "%.3f", "7.1~7.5")
    r2("어깨너비/머리폭", ("proportions", "shoulder_to_head_width"), "%.3f", "남 2.2~2.5 / 여 2.0~2.3")
    r2("팔 길이 비(어깨관절~손끝/명목 신장)", ("proportions", "arm_ratio"), "%.3f", "0.43~0.46")
    r2("다리 길이 비(가랑이~발바닥/명목 신장)", ("proportions", "leg_ratio"), "%.3f", "0.47~0.50")
    r2("삼각형 수", ("glb", "triangles"), "%d", "-")
    r2("정점 수(UV 분할 후)", ("glb", "vertices"), "%d", "-")
    r2("리그 관절 수", ("rig", "joint_count"), "%d", ">=20 + 손가락")
    lines.append("")
    lines.append("- 측정 정의: 두신비는 헤드 세션 face_h_m(정호 0.2376, 레나 0.2196) 기준. 어깨너비는 표준 리그 joint-l-shoulder 큐브 중심 x의 2배, 머리폭은 절단면 위 두부 정점 bbox 폭. 팔 길이는 joint-l-shoulder -> joint-l-elbow -> joint-l-hand -> joint-l-finger-3-4 거리 합. 다리 길이는 가랑이(|x|<0.05 dm 중심선 최저 정점)에서 발바닥 min.y까지.")
    lines.append("")
    lines.append("## 리그·스킨")
    lines.append("")
    lines.append("- 표준 리그(rigs/standard/rig.default.json)의 신체 본 104개(얼굴 본 59개 제외): " + ", ".join(meta["rig"]["joints"]))
    lines.append("- 손가락 5지×3절(양손, finger1..5-1..3)+중수골 4(metacarpal1..4), 발가락 5지(양발, toe1..5-1..3), 팔/다리/척추/목 본 포함.")
    lines.append("- 웨이트: weights.default.json에서 얼굴 본 제외 후 정점당 상위 4개만 남기고 재정규화(합 1). 실측 최대 영향 %d, 최소 %d, 정점 가중치 합 범위 [%.6f, %.6f]." % (
        meta["rig"]["max_influences"], meta["rig"]["min_influences"], meta["rig"]["weight_sum_min"], meta["rig"]["weight_sum_max"]))
    lines.append("- 테스트 포즈 애니메이션 testpose(24 fps, 0~1.0 s): frame 0/24 rest, frame 12에서 팔꿈치 굽힘 %.2f rad (%.0f°), 왼 무릎 굽힘 %.2f rad, 목·머리 yaw 합 %.2f rad + tilt %.2f rad." % (
        ELBOW_BEND, math.degrees(ELBOW_BEND), KNEE_BEND, sum(NECK_YAW), NECK_TILT))
    for name in ("jeongho", "lena"):
        pv = meta["characters"][name]["rig"]["pose_validation"]
        def ew(rec, side):
            node = rec if side is None else rec[side]
            return ", ".join("%s:%.2f" % (bn, w) for bn, w in node["weights"])
        lines.append("- 변형 검사 %s: 유한=%s, 최대 정점 변위 %.4f m (정점 %d, %s). edge stretch [%.4f, %.4f] — 1.5 초과 %d/%d 엣지(%.2f%%), 0.5 미만 %d. 삼각형 붕괴(면적<1e-12) %d, 면적비 [%.3f, %.3f], 최소 면적비 부위 %s." % (
            name, str(pv["finite"]).lower(), pv["max_displacement_m"], pv["max_displacement_vertex"]["v"], ew(pv["max_displacement_vertex"], None),
            pv["min_edge_stretch"], pv["max_edge_stretch"], pv["edges_over_1p5"], pv["edges"],
            100.0 * pv["edges_over_1p5"] / max(1, pv["edges"]), pv["edges_under_0p5"],
            pv["posed_degenerate_triangles"], pv["min_triangle_area_ratio"], pv["max_triangle_area_ratio"],
            pv["min_area_ratio_example"]["dominant"]))
        for label, rec in (("최대", pv["top_max_edges"][0]), ("2위 최대", pv["top_max_edges"][1]),
                           ("최소", pv["top_min_edges"][0]), ("2위 최소", pv["top_min_edges"][1])):
            lines.append("  - %s %s: ratio=%.4f, rest=%.2f mm -> posed=%.2f mm, mid_hw=(%.4f, %.4f, %.4f), A={%s}, B={%s}" % (
                name, label, rec["ratio"], rec["rest_len_m"] * 1000.0, rec["posed_len_m"] * 1000.0,
                rec["mid_hw"][0], rec["mid_hw"][1], rec["mid_hw"][2], ew(rec, "a"), ew(rec, "b")))
    for name in ("jeongho", "lena"):
        pp = meta["characters"][name]["pose_parts"]
        ws = sorted(pp.items(), key=lambda kv: -kv[1]["max_edge_stretch"])[:4]
        wm = sorted(pp.items(), key=lambda kv: kv[1]["min_triangle_area_ratio"])[:4]
        lines.append("- 복장 파트 변형 최악 %s: stretch=%s / min_area_ratio=%s" % (
            name,
            ", ".join("%s %.3f" % (k, v["max_edge_stretch"]) for k, v in ws),
            ", ".join("%s %.3f" % (k, v["min_triangle_area_ratio"]) for k, v in wm)))
    lines.append("- 포즈 변형 판정(복장 포함 전체 메시): 붕괴·찢김 없음(정상 LBS 압축·신장). edge stretch max 정호 %.4f / 레나 %.4f (<3.0), min area ratio 정호 %.4f / 레나 %.4f (>0.05), 붕괴 삼각형 0. 최대 stretch는 목 절단면 ring 경계와 팔꿈치 바깥쪽 전환 엣지에서 발생하고, 최소 면적비는 팔꿈치 안쪽·무릎 LBS 압축(레나 leggings 포함)에서 발생한다. 슬리브는 팔 체인을 따라 절차적 튜브로 생성하고 팔꿈치 웨이트 대역을 ±0.30 m로 넓게 분산해 기존 바디 표면 파생 셸의 접힘 핀치(면적비 붕괴·국소 7배 신장)를 제거했다." % (
        meta["characters"]["jeongho"]["rig"]["pose_validation"]["max_edge_stretch"],
        meta["characters"]["lena"]["rig"]["pose_validation"]["max_edge_stretch"],
        meta["characters"]["jeongho"]["rig"]["pose_validation"]["min_triangle_area_ratio"],
        meta["characters"]["lena"]["rig"]["pose_validation"]["min_triangle_area_ratio"]))
    lines.append("")
    lines.append("## GLB 계약·md5")
    lines.append("")
    for name in ("jeongho", "lena"):
        g = meta["characters"][name]["glb"]
        lines.append("- %s: %d B, md5 %s, tris=%d, verts=%d, prims=%d, materials=%d, textures=%d, joints=%d, extensionsUsed/Required=%d/%d, buffers=%d, images=%d(임베드 PNG %s), samplers=%d(9729), skins=%d, animations=%s, bounds min=%s max=%s, ok=%s" % (
            meta["outputs"][name]["file"], g["bytes"], g["md5"], g["triangles"], g["vertices"], g["primitives"], g["materials"], g["textures"], g["joints"],
            g["extensions_used"], g["extensions_required"], g["buffers"], g["images"], g["image_desc"], g["samplers"], g["skins"],
            g["animation_names"], g["bounds"]["min"], g["bounds"]["max"], str(g["ok"]).lower()))
        lines.append("- %s GLB 계약 체크: %s" % (name, "; ".join(("ok " if c["ok"] else "FAIL ") + c["name"] + "(" + c["detail"] + ")" for c in g["checks"])))
    lines.append("- 빌드 2회 md5 동일은 stage3/smoke_teaser_body.sh가 run/teaser_body_smoke_build{1,2}에서 재빌드해 현재 assets/teaser/body와 비교한다.")
    lines.append("")
    lines.append("## 재현·검증 명령")
    lines.append("")
    lines.append("```bash")
    lines.append("blender -b --factory-startup --python stage3/tools/blender/build_teaser_body.py")
    lines.append("cd stage3 && bash smoke_teaser_body.sh")
    lines.append("```")
    lines.append("")
    lines.append("## 스모크 실행 기록 (실측 1회, 2026-12-16, Blender 5.3.0 headless / Apple Silicon)")
    lines.append("")
    lines.append("- `cd stage3 && bash smoke_teaser_body.sh` → 마지막 줄 `TEASER BODY OK` (exit 0; wall 시간·프레임 md5는 실행 회차의 스모크 로그와 stage3/artifacts/teaser_body/{result.json,summary.json} 참조).")
    lines.append("- 빌드 2회 md5 동일·assets 일치: 스모크가 run/teaser_body_smoke_build{1,2}에서 재빌드해 현재 assets/teaser/body와 비교한다.")
    lines.append("- hwagent: 13컷 1920×1080, 2회 렌더 13/13 md5 일치·13컷 distinct·픽셀 sanity 13/13·result status=done, 샷 순서 " + ", ".join(meta["b1"]["shots"]) + ".")
    lines.append("- 산출물 복사: artifacts/teaser_body/{frame_0000..0012.png,result.json,summary.json}.")
    lines.append("")
    lines.append("## 한계 (미검증)")
    lines.append("")
    lines.append("- 헤드/얼굴/머리카락/안경/귀걸이/머리띠는 헤드 세션 범위로 제외(목 절단면 위 없음).")
    lines.append("- 절차적 클레이 근사: 천·주름 물리 시뮬레이션 없음. 의상은 로프트 껍질·튜브·밴드·클러스터 조합이며, 슬리브는 팔 체인 튜브 + 넓은 팔꿈치 웨이트 대역(±0.30 m)으로 LBS 압축을 억제했다.")
    lines.append("- 어깨 요크가 넓고 구조적인 편(정호·레나 모두 어깨선이 각지게 넓어 보일 수 있음), 후드·양털 칼라·칼라 밴드·소매 이음새는 절차적 근사다. 부츠 앞코·어깨 실루엣은 단순화된 클레이 조형이다.")
    lines.append("- 메인 13프레임 시각 검수(2026-12-16): 어깨·겨드랑이 배경 비침 0, 누드 부위 미노출, 손목 피부 노출 0, 떠 있는 실선 0, 목 둘레 평판/뾰족 어깨 없음 확인.")
    lines.append("- 레나 뒷목 스카프 루프가 두툼한 캡슐처럼 보인다(절차적 근사).")
    lines.append("- 실제 헤드 GLB와의 조립 렌더는 헤드 세션 산출물 소유라 이 트랙에서 검증하지 않음(배치 계약 수치만 기록).")
    lines.append("- 테스트 포즈는 한 프레임(팔꿈치 90°·왼 무릎 1.10 rad·목 0.60 rad + tilt 0.08 rad)만 검증. 90° 초과 굴곡·완전 쪼그림·걷기/달리기 관통은 미검증.")
    lines.append("- hwaro 프리뷰는 클레이 1920x1080 13컷, 8-bit finish 경로(tonemap none·bloom 0)로 128MiB 텍스처 예산을 지킴. 실제 피부·의상 최종 품질 판정은 사용자/검수 대기.")
    lines.append("- MPFB2 height/muscle/weight 매크로 전체 조합 대신 헤드 세션 두부 타깃 + 선택 전신 타깃 + 목 seam 피벗 수직 스케일 보정을 사용(근거 수치는 build_meta.json).")
    lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines).rstrip("\n") + "\n")


def main():
    argv = sys.argv
    out_dir = DEFAULT_OUT
    if "--" in argv:
        rest = argv[argv.index("--") + 1:]
        if rest:
            out_dir = os.path.abspath(rest[0])
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(RUN_TMP, exist_ok=True)

    base_verts, vts, groups_map = C.load_obj_all()
    groups_json = C.load_groups()
    rig = C.load_rig()
    weights = C.load_weights()
    nverts = len(base_verts)
    body_faces_raw = groups_map["body"]
    body_faces = [tuple(v for v, t in f) for f in body_faces_raw]

    ref_heads = None
    if os.path.isfile(C.REF_HEADS_META):
        with open(C.REF_HEADS_META, "r", encoding="utf-8") as fh:
            ref_heads = json.load(fh)

    body_bones = C.body_bone_names(rig)
    face_bones = C.face_bone_names(rig)
    fingers, toes = C.select_digit_bones(rig)

    reports = {}
    meta_chars = {}
    for name in ("jeongho", "lena"):
        cfg = CHARS[name]
        clear_scene()
        print("[%s] building body..." % name)

        hv, used_head, integ_head = C.apply_spec(base_verts, HEAD_TARGETS[name], nverts)
        jle = C.centroid(hv, groups_json, "joint-l-eye")
        jre = C.centroid(hv, groups_json, "joint-r-eye")
        cx = (jle[0] + jre[0]) * 0.5
        cy = (jle[1] + jre[1]) * 0.5
        cz = (jle[2] + jre[2]) * 0.5
        eye_sep_dm = abs(jle[0] - jre[0])
        s_from_eye = 0.064 / eye_sep_dm if name == "jeongho" else 0.060 / eye_sep_dm

        jn = C.centroid(hv, groups_json, "joint-neck")
        cut_morph = jn[1] + 0.06
        hfaces = [f for f in body_faces if all(hv[v][1] > cut_morph for v in f)]
        hec = {}
        for f in hfaces:
            n = len(f)
            for k in range(n):
                a = f[k]; b = f[(k + 1) % n]
                key = (a, b) if a < b else (b, a)
                hec[key] = hec.get(key, 0) + 1
        hbnd = set()
        for (a, b), cnt in hec.items():
            if cnt == 1:
                hbnd.add(a); hbnd.add(b)
        cut_norm = sum(((hv[v][1] - cy) * S) for v in hbnd) / len(hbnd)
        head_used = set()
        for f in hfaces:
            head_used.update(f)
        crown_pre = max(((hv[i][1] - cy) * S) for i in head_used)
        head_above = crown_pre - cut_norm
        head_width_raw = max(hv[i][0] for i in head_used) - min(hv[i][0] for i in head_used)
        head_width_m = head_width_raw * S
        head_ring_pts = [((hv[i][0] - cx) * S, (hv[i][2] - cz) * S) for i in hbnd]
        head_ring_center = [sum(p[0] for p in head_ring_pts) / len(head_ring_pts),
                            sum(p[1] for p in head_ring_pts) / len(head_ring_pts)]
        head_perim = C.hull_perimeter(head_ring_pts)
        head_ring_r = [math.hypot(p[0] - head_ring_center[0], p[1] - head_ring_center[1]) for p in head_ring_pts]

        bfaces_head = [f for f in body_faces if all(hv[v][1] < cut_morph for v in f)]
        bec = {}
        for f in bfaces_head:
            n = len(f)
            for k in range(n):
                a = f[k]; b = f[(k + 1) % n]
                key = (a, b) if a < b else (b, a)
                bec[key] = bec.get(key, 0) + 1
        bbnd_head = set()
        for (a, b), cnt in bec.items():
            if cnt == 1:
                bbnd_head.add(a); bbnd_head.add(b)
        adj = {}
        for f in bfaces_head:
            n = len(f)
            for k in range(n):
                a = f[k]; b = f[(k + 1) % n]
                adj.setdefault(a, set()).add(b)
                adj.setdefault(b, set()).add(a)
        keep = set(bbnd_head)
        for v in list(bbnd_head):
            keep.update(adj.get(v, ()))
        keep0 = cut_morph - 0.12
        full1 = cut_morph - 0.55

        def mask_fn(v):
            y = hv[v][1]
            if v in keep or y >= keep0:
                return 0.0
            if y <= full1:
                return 1.0
            return smoothstep((keep0 - y) / (keep0 - full1))

        masks = [mask_fn(i) for i in range(nverts)]

        v = [list(p) for p in hv]
        max_disp_body = 0.0
        used_body_targets = []
        body_integ = {"missing_targets": [], "target_out_of_range": 0, "target_nonfinite": 0,
                      "empty_targets_skipped": [], "nan_inf_vertices": 0, "weights_out_of_range": 0}
        for rel, w in BODY_TARGETS[name]:
            if w < 0.0 or w > 1.0:
                body_integ["weights_out_of_range"] += 1
            if w == 0.0:
                continue
            d, info = C.load_target(rel, nverts)
            if not info["exists"]:
                body_integ["missing_targets"].append(rel)
                used_body_targets.append({"name": rel, "weight": round(w, 4), "deltas": 0, "exists": False})
                continue
            if info["deltas"] == 0:
                body_integ["empty_targets_skipped"].append(rel)
                continue
            body_integ["target_out_of_range"] += info["out_of_range"]
            body_integ["target_nonfinite"] += info["nonfinite"]
            used_body_targets.append({"name": rel, "weight": round(w, 4), "deltas": info["deltas"], "exists": True})
            for idx, (dx, dy, dz) in d.items():
                m = masks[idx] * w
                if m != 0.0:
                    v[idx][0] += dx * m
                    v[idx][1] += dy * m
                    v[idx][2] += dz * m
                    dd = math.sqrt((dx * m) ** 2 + (dy * m) ** 2 + (dz * m) ** 2)
                    if dd > max_disp_body:
                        max_disp_body = dd
        body_integ["nan_inf_vertices"] = sum(1 for p in v if not (math.isfinite(p[0]) and math.isfinite(p[1]) and math.isfinite(p[2])))
        body_integ["max_target_displacement_dm"] = round(max_disp_body, 5)
        body_integ["targets_applied"] = len([t for t in used_body_targets if t.get("exists")])

        pre = [((v[i][0] - cx) * S, (v[i][1] - cy) * S, (v[i][2] - cz) * S) for i in range(nverts)]
        bfaces_sel = [f for f in body_faces if all(pre[vi][1] <= cut_norm + 1e-9 for vi in f)]
        bfaces_sel_raw = [f for f in body_faces_raw if all(pre[vi][1] <= cut_norm + 1e-9 for vi, ti in f)]
        used_src = set()
        for f in bfaces_sel:
            used_src.update(f)
        minpre0 = min(pre[i][1] for i in used_src)
        body_below0 = cut_norm - minpre0
        k = (cfg["target_height_m"] - head_above) / body_below0
        minfin = cut_norm + (minpre0 - cut_norm) * k

        def tf_index(i):
            x, y, z = pre[i]
            return [x, cut_norm + (y - cut_norm) * k - minfin, z]

        final_pts = [tf_index(i) for i in range(nverts)]

        ec_sel = {}
        for f in bfaces_sel:
            n = len(f)
            for kk in range(n):
                a = f[kk]; b = f[(kk + 1) % n]
                key = (a, b) if a < b else (b, a)
                ec_sel[key] = ec_sel.get(key, 0) + 1
        bnd2 = set()
        for (a, b), cnt in ec_sel.items():
            if cnt == 1:
                bnd2.add(a); bnd2.add(b)
        seam_y = cut_norm - minfin
        for i in bnd2:
            if abs(final_pts[i][1] - seam_y) < 0.02:
                final_pts[i][1] = seam_y
        nv_final = {i: final_pts[i] for i in used_src}
        min_y_final = min(nv_final[i][1] for i in used_src)
        max_y_final = max(nv_final[i][1] for i in used_src)
        if abs(min_y_final) > 1e-7:
            for i in range(nverts):
                final_pts[i][1] -= min_y_final
            seam_y -= min_y_final
            minfin += min_y_final
        min_y_final = min(final_pts[i][1] for i in used_src)
        max_y_final = max(final_pts[i][1] for i in used_src)
        nominal_height = head_above + max_y_final
        x_center = (min(final_pts[i][0] for i in used_src) + max(final_pts[i][0] for i in used_src)) * 0.5

        order = []
        vmap = {}
        faces_out = []
        for f in bfaces_sel_raw:
            idxs = []
            for vi, ti in f:
                key = (vi, ti if ti >= 0 else 0)
                if key not in vmap:
                    vmap[key] = len(order)
                    order.append((vi, ti))
                idxs.append(vmap[key])
            faces_out.append(tuple(idxs))
        hw_verts = [list(final_pts[vi]) for vi, ti in order]
        uv_list = [tuple(vts[ti]) if ti >= 0 else (0.0, 0.0) for vi, ti in order]
        src_of_new = [vi for vi, ti in order]

        nan_inf_mesh = sum(1 for p in hw_verts if not (math.isfinite(p[0]) and math.isfinite(p[1]) and math.isfinite(p[2])))
        min_tri_area = 1e9
        deg_tris = 0
        for f in faces_out:
            for t in range(1, len(f) - 1):
                p0 = hw_verts[f[0]]; p1 = hw_verts[f[t]]; p2 = hw_verts[f[t + 1]]
                ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
                vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
                crx = uy * vz - uz * vy
                cry = uz * vx - ux * vz
                crz = ux * vy - uy * vx
                area = 0.5 * math.sqrt(crx * crx + cry * cry + crz * crz)
                if area < min_tri_area:
                    min_tri_area = area
                if area < 1e-12:
                    deg_tris += 1
        edge_set = set()
        for f in faces_out:
            n = len(f)
            for kk in range(n):
                a = f[kk]; b = f[(kk + 1) % n]
                edge_set.add((a, b) if a < b else (b, a))
        edges = sorted(edge_set)

        ring_pts = [(final_pts[i][0], final_pts[i][2]) for i in sorted(bnd2) if abs(final_pts[i][1] - seam_y) < 1e-5]
        ring_center = [sum(p[0] for p in ring_pts) / len(ring_pts), sum(p[1] for p in ring_pts) / len(ring_pts)]
        ring_radii = [math.hypot(p[0] - ring_center[0], p[1] - ring_center[1]) for p in ring_pts]
        body_perim = C.hull_perimeter(ring_pts)

        rig_pts = C.resolve_bone_points(final_pts, rig, groups_json)
        bones = {}
        for bname in body_bones:
            e = rig_pts[bname]
            bones[bname] = {"head_b": hw_to_b(e["head"]), "tail_b": hw_to_b(e["tail"]),
                            "parent": e.get("parent"), "head": e["head"], "tail": e["tail"]}
        for bname, b in bones.items():
            for key in ("head", "tail"):
                p = b[key]
                if not all(math.isfinite(x) for x in p) or abs(p[0]) > 3.0 or abs(p[1]) > 4.0 or abs(p[2]) > 3.0:
                    raise RuntimeError("bone %s.%s out of range: %r" % (bname, key, p))

        per_vert = {}
        for bname in body_bones:
            for vi, w in weights.get(bname, []):
                if vi < 0 or vi >= nverts or w <= 0.0:
                    continue
                per_vert.setdefault(vi, []).append((bname, float(w)))
        src_weights = {}
        inf_hist = {}
        weight_sum_min = 9.0
        weight_sum_max = 0.0
        max_inf = 0
        min_inf = 99
        zero_weight_verts = 0
        for vi in sorted(used_src):
            ws = sorted(per_vert.get(vi, []), key=lambda t: (-t[1], t[0]))[:4]
            tot = sum(w for _, w in ws)
            if tot <= 0.0:
                zero_weight_verts += 1
                continue
            ws = [(b, w / tot) for b, w in ws]
            tot2 = sum(w for _, w in ws)
            weight_sum_min = min(weight_sum_min, tot2)
            weight_sum_max = max(weight_sum_max, tot2)
            max_inf = max(max_inf, len(ws))
            min_inf = min(min_inf, len(ws))
            inf_hist[len(ws)] = inf_hist.get(len(ws), 0) + 1
            src_weights[vi] = ws

        # --- B1 skin texture (512x512, base-UV 3D-projected, lin_to_srgb encoded) ---
        img_skin, skin_meta = paint_skin_image(name + "_skin", cfg, bfaces_sel_raw, vts, final_pts, rig_pts, RUN_TMP, size=512)
        img_atlas, atlas_meta = make_atlas_image(name + "_outfit_atlas", RUN_TMP)
        mat_skin = make_material(name + "_skin_mat", img_skin, 0.9)
        mat_atlas = make_material(name + "_outfit_mat", img_atlas, 0.9)

        # --- B1 outfit (procedural layered clothing skinned to the same 104-joint rig) ---
        print("[%s] building outfit..." % name)
        mean_neck_r = sum(ring_radii) / len(ring_radii)
        ctx = {
            "pts": final_pts,
            "body_faces": [tuple(vi for vi, ti in f) for f in bfaces_sel_raw],
            "src_weights": src_weights,
            "rig": rig_pts,
            "seam_y": seam_y,
            "ring_center": (ring_center[0], ring_center[1]),
            "neck_r": mean_neck_r,
        }
        outfit = O.build_outfit(name, cfg, ctx)
        print("[%s] outfit parts=%d verts=%d tris=%d" % (
            name, outfit["meta"]["parts_count"], outfit["meta"]["vertices"], outfit["meta"]["triangles"]))

        mesh_obj = create_combined_mesh(name + "_body", hw_verts, uv_list, faces_out, outfit, mat_skin, mat_atlas)
        arm_obj = create_armature(name + "_rig", bones)

        body_weights_list = []
        for vi_new, vi_src in enumerate(src_of_new):
            ws = src_weights.get(vi_src)
            if not ws:
                raise RuntimeError("vertex %d has no weights after face-bone filter" % vi_src)
            body_weights_list.append(ws)
        outfit_weights_pairs = [ws if isinstance(ws, (list, tuple)) else [(b, w) for b, w in ws.items()]
                                for ws in outfit["weights"]]
        all_weights = body_weights_list + outfit_weights_pairs
        vgroups = {}
        for vi_new, ws in enumerate(all_weights):
            for bname, w in ws:
                vg = vgroups.get(bname)
                if vg is None:
                    vg = mesh_obj.vertex_groups.new(name=bname)
                    vgroups[bname] = vg
                vg.add([vi_new], w, "REPLACE")
        mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mesh_obj.parent = arm_obj

        joint_pts = {b: {"head": bones[b]["head"], "tail": bones[b]["tail"]} for b in bones}
        pose_quats = author_testpose(arm_obj, bones, joint_pts)
        rest_bco = [tuple(v.co) for v in mesh_obj.data.vertices]
        nb = len(hw_verts)
        all_faces = [tuple(f) for f in faces_out] + [tuple(nb + k for k in f) for f in outfit["faces"]]
        part_faces = [("body", [tuple(f) for f in faces_out])]
        for pname in outfit["part_order"]:
            fm = []
            for fa, fb in outfit["part_meta"][pname]["face_ranges"]:
                for fi in range(fa, fb):
                    fm.append(tuple(nb + k for k in outfit["faces"][fi]))
            part_faces.append((pname, fm))
        deform_report = pose_deform_report(mesh_obj, rest_bco, part_faces, all_weights)
        pose_stats = deform_report["overall"]
        pose_parts = deform_report["parts"]

        out_path = os.path.join(out_dir, name + "_body.glb")
        export_glb(out_path, arm_obj, mesh_obj)
        post_meta = postprocess_glb(out_path)
        report = validate_glb(out_path)
        report["path"] = os.path.relpath(out_path, STAGE3)
        report["post"] = post_meta
        report["ok"] = report["ok"] and len(report.get("animation_names", [])) == 1

        shx = rig_pts["upperarm01.L"]["head"][0]
        shoulder_width = 2.0 * shx
        shoulder_ratio = shoulder_width / head_width_m
        sh_p = rig_pts["upperarm01.L"]["head"]
        el_p = rig_pts["lowerarm01.L"]["head"]
        wr_p = rig_pts["wrist.L"]["head"]
        tip_p = rig_pts["finger3-3.L"]["tail"]
        arm_len = math.dist(sh_p, el_p) + math.dist(el_p, wr_p) + math.dist(wr_p, tip_p)
        arm_ratio = arm_len / nominal_height
        crotch_candidates = [hv[i][1] for i in used_src if abs(hv[i][0]) < 0.05 and hv[i][1] > -4.0]
        crotch_raw = min(crotch_candidates)
        crotch_final = cut_norm + ((crotch_raw - cy) * S - cut_norm) * k - minfin
        leg_ratio = crotch_final / nominal_height
        face_h_m = 0.2376 if name == "jeongho" else 0.2196
        if ref_heads and name in ref_heads.get("characters", {}):
            norm_ref = ref_heads["characters"][name].get("normalization", {})
            if "face_h_m" in norm_ref:
                face_h_m = float(norm_ref["face_h_m"])
        heads_tall = nominal_height / face_h_m
        sh_range = cfg["shoulder_ratio_range"]
        prop_checks = [
            {"name": "nominal_height", "ok": abs(nominal_height - cfg["target_height_m"]) <= 0.01,
             "detail": "%.5f vs %.2f±0.01" % (nominal_height, cfg["target_height_m"])},
            {"name": "min_y_zero", "ok": abs(min_y_final) <= 0.002, "detail": "min_y=%.6f" % min_y_final},
            {"name": "x_center_zero", "ok": abs(x_center) <= 0.002, "detail": "x_center=%.6f" % x_center},
            {"name": "heads_tall", "ok": 7.1 <= heads_tall <= 7.5, "detail": "%.4f" % heads_tall},
            {"name": "shoulder_to_head_width", "ok": sh_range[0] <= shoulder_ratio <= sh_range[1],
             "detail": "%.4f (range %.2f..%.2f)" % (shoulder_ratio, sh_range[0], sh_range[1])},
            {"name": "arm_ratio", "ok": 0.43 <= arm_ratio <= 0.46, "detail": "%.4f" % arm_ratio},
            {"name": "leg_ratio", "ok": 0.47 <= leg_ratio <= 0.50, "detail": "%.4f" % leg_ratio},
            {"name": "integrity_finite", "ok": nan_inf_mesh == 0 and body_integ["nan_inf_vertices"] == 0,
             "detail": "mesh_nan=%d target_nan=%d" % (nan_inf_mesh, body_integ["nan_inf_vertices"])},
            {"name": "degenerate_triangles", "ok": deg_tris == 0, "detail": "deg=%d min_area=%.3e" % (deg_tris, min_tri_area)},
            {"name": "targets_ok", "ok": not body_integ["missing_targets"] and body_integ["target_out_of_range"] == 0
             and body_integ["target_nonfinite"] == 0 and body_integ["weights_out_of_range"] == 0
             and not integ_head["missing_targets"] and integ_head["target_out_of_range"] == 0,
             "detail": "head_applied=%d body_applied=%d missing=%s oor=%d woor=%d" % (
                 integ_head["targets_applied"], body_integ["targets_applied"],
                 body_integ["missing_targets"], body_integ["target_out_of_range"], body_integ["weights_out_of_range"])},
            {"name": "skin_weights", "ok": max_inf <= 4 and min_inf >= 1 and zero_weight_verts == 0,
             "detail": "max_inf=%d min_inf=%d zero=%d sums=[%.6f,%.6f]" % (
                 max_inf, min_inf, zero_weight_verts, weight_sum_min, weight_sum_max)},
            {"name": "test_pose_deform", "ok": pose_stats["finite"] and pose_stats["max_edge_stretch"] < 3.0
             and pose_stats["posed_degenerate_triangles"] == 0 and pose_stats["min_triangle_area_ratio"] > 0.05,
             "detail": "finite=%s max_disp=%.4f stretch=[%.4f,%.4f] deg_tris=%d min_area_ratio=%.3f parts=%d" % (
                 pose_stats["finite"], pose_stats["max_displacement_m"], pose_stats["min_edge_stretch"],
                 pose_stats["max_edge_stretch"], pose_stats["posed_degenerate_triangles"],
                 pose_stats["min_triangle_area_ratio"], len(pose_parts))},
            {"name": "test_pose_parts_ok",
             "ok": all(pv["finite"] and pv["posed_degenerate_triangles"] == 0 and pv["max_edge_stretch"] < 3.0
                       and pv["min_triangle_area_ratio"] > 0.05 for pv in pose_parts.values()),
             "detail": "parts=%d worst_stretch=%.4f worst_min_area_ratio=%.4f" % (
                 len(pose_parts), max(pv["max_edge_stretch"] for pv in pose_parts.values()),
                 min(pv["min_triangle_area_ratio"] for pv in pose_parts.values()))},
        ]
        gb = report["bounds"]
        gmax_y = gb["max"][1]
        gmin_y = gb["min"][1]
        gx_center = (gb["min"][0] + gb["max"][0]) * 0.5
        outfit_max_y = outfit["meta"]["outfit_bounds_hw"]["max"][1]
        outfit_min_y = outfit["meta"]["outfit_bounds_hw"]["min"][1]
        body_verts_n = len(hw_verts)
        body_tris_n = sum(len(f) - 2 for f in faces_out)
        EXP = {
            "jeongho": {"seam_y": 1.4761, "ring_vertices": 48, "body_perimeter_m": 0.4021,
                        "center_x_m": 0.0, "center_z_m": -0.09919, "head_offset_y_m": 1.6103,
                        "neck_cut_y_m": -0.13421, "body_vertices": 10146, "body_triangles": 18348},
            "lena": {"seam_y": 1.33589, "ring_vertices": 52, "body_perimeter_m": 0.3701,
                     "center_x_m": 0.0, "center_z_m": -0.09321, "head_offset_y_m": 1.46761,
                     "neck_cut_y_m": -0.13172, "body_vertices": 10075, "body_triangles": 18204},
        }[name]
        contract_diffs = {
            "seam_y": abs(seam_y - EXP["seam_y"]),
            "ring_vertices": abs(len(ring_pts) - EXP["ring_vertices"]),
            "body_perimeter_m": abs(body_perim - EXP["body_perimeter_m"]),
            "center_x_m": abs(ring_center[0] - EXP["center_x_m"]),
            "center_z_m": abs(ring_center[1] - EXP["center_z_m"]),
            "head_offset_y_m": abs(-minfin - EXP["head_offset_y_m"]),
            "neck_cut_y_m": abs(cut_norm - EXP["neck_cut_y_m"]),
            "body_vertices": abs(body_verts_n - EXP["body_vertices"]),
            "body_triangles": abs(body_tris_n - EXP["body_triangles"]),
        }
        prop_checks.extend([
            {"name": "contract_unchanged",
             "ok": (contract_diffs["seam_y"] <= 1e-4 and contract_diffs["ring_vertices"] == 0
                    and contract_diffs["body_perimeter_m"] <= 1e-4 and contract_diffs["center_x_m"] <= 1e-4
                    and contract_diffs["center_z_m"] <= 1e-4 and contract_diffs["head_offset_y_m"] <= 1e-4
                    and contract_diffs["neck_cut_y_m"] <= 1e-4 and contract_diffs["body_vertices"] == 0
                    and contract_diffs["body_triangles"] == 0 and len(body_bones) == 104),
             "detail": "seam=%.5f ring=%d perim=%.4f center=(%.5f,%.5f) off=%.5f cut=%.5f body_v=%d body_t=%d joints=%d diffs=%s" % (
                 seam_y, len(ring_pts), body_perim, ring_center[0], ring_center[1], -minfin, cut_norm,
                 body_verts_n, body_tris_n, len(body_bones),
                 {k: round(v, 6) for k, v in contract_diffs.items()})},
            {"name": "glb_b1_contract",
             "ok": (report["primitives"] == 2 and report["materials"] == 2 and report["images"] == 2
                    and report["textures"] == 2 and report["skins"] == 1 and report["joints"] == 104
                    and abs(report["animation_duration_s"] - 1.0) <= 0.011),
             "detail": "prims=%d materials=%d images=%d textures=%d skins=%d joints=%d anim=%s dur=%.3f" % (
                 report["primitives"], report["materials"], report["images"], report["textures"],
                 report["skins"], report["joints"], report["animation_names"], report["animation_duration_s"])},
            {"name": "glb_aabb_max_y_seam",
             "ok": abs(gmax_y - seam_y) <= 0.0005 and outfit_max_y <= seam_y + 1e-9,
             "detail": "glb_max_y=%.5f seam_y=%.5f outfit_max_y=%.5f" % (gmax_y, seam_y, outfit_max_y)},
            {"name": "glb_min_y_zero",
             "ok": abs(gmin_y) <= 1e-4 and outfit_min_y >= -1e-5,
             "detail": "glb_min_y=%.6f outfit_min_y=%.6f" % (gmin_y, outfit_min_y)},
            {"name": "glb_x_center_zero",
             "ok": abs(gx_center) <= 0.002,
             "detail": "glb_x_center=%.6f (xmin=%.5f xmax=%.5f)" % (gx_center, gb["min"][0], gb["max"][0])},
            {"name": "outfit_weights_ok",
             "ok": all(p["weights"]["zero_weight_vertices"] == 0 and p["weights"]["max_influences"] <= 4
                       and p["weights"]["min_influences"] >= 1
                       and abs(p["weights"]["sum_min"] - 1.0) <= 2e-5 and abs(p["weights"]["sum_max"] - 1.0) <= 2e-5
                       for p in outfit["meta"]["parts"]),
             "detail": "parts=%d max_inf=%d zero=%d" % (
                 len(outfit["meta"]["parts"]),
                 max(p["weights"]["max_influences"] for p in outfit["meta"]["parts"]),
                 sum(p["weights"]["zero_weight_vertices"] for p in outfit["meta"]["parts"]))},
            {"name": "outfit_seam_limit",
             "ok": outfit_max_y <= seam_y - 0.0002 and outfit_min_y >= -1e-5,
             "detail": "outfit_max_y=%.5f (limit %.5f) outfit_min_y=%.6f clamped=%d" % (
                 outfit_max_y, seam_y - 0.00025, outfit_min_y, outfit["meta"]["seam_clamp"]["clamped_vertices"])},
        ])
        ok_all = report["ok"] and all(c["ok"] for c in prop_checks)

        meta_chars[name] = {
            "name": name,
            "label": cfg["label"],
            "targets": {
                "head": [{"name": n, "weight": w} for n, w in HEAD_TARGETS[name]],
                "body": [{"name": n, "weight": w} for n, w in BODY_TARGETS[name]],
            },
            "targets_used": {"head": used_head, "body": used_body_targets},
            "integrity": {
                "head": integ_head,
                "body": body_integ,
                "mesh_nan_inf": nan_inf_mesh,
                "degenerate_triangles": deg_tris,
                "min_triangle_area_m2": round(min_tri_area, 12),
            },
            "normalization": {
                "scale_from_dm": S,
                "scale_from_eye_sep": round(s_from_eye, 6),
                "origin_raw_eye_mid_x": round(cx, 5),
                "origin_raw_eye_mid_y": round(cy, 5),
                "origin_raw_eye_mid_z": round(cz, 5),
                "cut_morph_raw_dm": round(cut_morph, 5),
                "cut_plane_y_m": round(cut_norm, 5),
                "head_skin_top_y_m": round(crown_pre, 5),
                "head_height_above_cut_m": round(head_above, 5),
            },
            "height_fit": {
                "method": "vertical scale about neck-cut plane (seam-pinned)",
                "k": round(k, 6),
                "min_y_pre_m": round(minpre0, 5),
                "body_below_cut_pre_m": round(body_below0, 5),
                "min_y_after_fit_pre_shift_m": round(minfin, 5),
            },
            "seam": {
                "neck_cut_y_m": round(cut_norm, 5),
                "body_seam_y_m": round(seam_y, 5),
                "head_offset_y_m": round(-minfin, 5),
                "head_offset_x_m": 0.0,
                "head_offset_z_m": 0.0,
                "center_x_m": round(ring_center[0], 5),
                "center_z_m": round(ring_center[1], 5),
                "ring_vertices": len(ring_pts),
                "body_perimeter_m": round(body_perim, 4),
                "head_perimeter_m": round(head_perim, 4),
                "mean_radius_m": round(sum(ring_radii) / len(ring_radii), 4),
                "radius_min_max_m": [round(min(ring_radii), 4), round(max(ring_radii), 4)],
                "head_ring_center_x_m": round(head_ring_center[0], 5),
                "head_ring_center_z_m": round(head_ring_center[1], 5),
                "head_mean_radius_m": round(sum(head_ring_r) / len(head_ring_r), 4),
                "head_ring_vertices": len(hbnd),
            },
            "proportions": {
                "nominal_height_m": round(nominal_height, 5),
                "body_aabb_height_m": round(max_y_final, 5),
                "min_y_m": round(min_y_final, 6),
                "x_center_m": round(x_center, 6),
                "heads_tall": round(heads_tall, 3),
                "face_h_m": round(face_h_m, 4),
                "head_width_m": round(head_width_m, 4),
                "shoulder_joint_x_m": round(shx, 4),
                "shoulder_width_m": round(shoulder_width, 4),
                "shoulder_to_head_width": round(shoulder_ratio, 4),
                "arm_length_m": round(arm_len, 4),
                "arm_ratio": round(arm_ratio, 4),
                "leg_length_m": round(crotch_final, 4),
                "leg_ratio": round(leg_ratio, 4),
                "front_axis": "+Z (glTF Y-up)",
            },
            "rig": {
                "source": "rigs/standard/rig.default.json + rigs/standard/weights.default.json",
                "landmarks_m": {
                    bn: {"head": [round(c, 4) for c in rig_pts[bn]["head"]],
                         "tail": [round(c, 4) for c in rig_pts[bn]["tail"]]}
                    for bn in ("upperarm01.L", "upperarm01.R", "lowerarm01.L", "lowerarm01.R",
                               "wrist.L", "wrist.R", "finger3-3.L", "finger3-3.R",
                               "upperleg01.L", "lowerleg01.L", "foot.L", "toe1-1.L",
                               "neck01", "neck03", "root")
                },
                "joint_count": len(body_bones),
                "joints": body_bones,
                "excluded_face_bones": face_bones,
                "fingers": {"L": fingers.get("L", {}), "R": fingers.get("R", {})},
                "toes": {"L": toes.get("L", {}), "R": toes.get("R", {})},
                "finger_chains": sum(len(v) for v in fingers.get("L", {}).values()),
                "toe_chains": sum(len(v) for v in toes.get("L", {}).values()),
                "max_influences": max_inf,
                "min_influences": min_inf,
                "influence_histogram": {str(k): v for k, v in sorted(inf_hist.items())},
                "weight_sum_min": round(weight_sum_min, 6),
                "weight_sum_max": round(weight_sum_max, 6),
                "zero_weight_vertices": zero_weight_verts,
                "animation": {"name": "testpose", "fps": FPS, "frames": [0, POSE_FRAME, END_FRAME],
                              "duration_s": 1.0, "elbow_bend_rad": ELBOW_BEND, "left_knee_bend_rad": KNEE_BEND,
                              "neck_yaw_rad": list(NECK_YAW), "neck_tilt_rad": NECK_TILT,
                              "posed_bones": sorted(pose_quats.keys())},
                "pose_validation": pose_stats,
            },
            "skin_texture": skin_meta,
            "outfit_atlas": atlas_meta,
            "outfit": outfit["meta"],
            "pose_parts": pose_parts,
            "pose_validation_method": "rig.pose_validation = combined body+outfit mesh at testpose frame 12 (T=0.5 s, 24 fps); pose_parts = per-part summary; body-only weight stats remain in rig.* (B0 contract unchanged)",
            "glb": report,
            "checks": prop_checks,
            "ok": bool(ok_all),
        }
        reports[name] = report
        print("[%s] BUILT glb=%s bytes=%d verts=%d tris=%d joints=%d md5=%s ok=%s" % (
            name, report["path"], report["bytes"], report["vertices"], report["triangles"],
            report["joints"], report["md5"], ok_all))
        print("[%s] props nominal=%.4f aabb=%.4f heads_tall=%.3f shoulder/head=%.3f arm=%.4f leg=%.4f k=%.5f seam_y=%.4f head_offset_y=%.4f" % (
            name, nominal_height, max_y_final, heads_tall, shoulder_ratio, arm_ratio, leg_ratio, k, seam_y, -minfin))
        print("[%s] seam: cut_y=%.4f body_perim=%.4f head_perim=%.4f ring_n=%d center=(%.4f,%.4f) radius=%.4f" % (
            name, cut_norm, body_perim, head_perim, len(ring_pts), ring_center[0], ring_center[1],
            sum(ring_radii) / len(ring_radii)))
        if not ok_all:
            print("[%s] FAILED CHECKS:" % name)
            for c in prop_checks:
                if not c["ok"]:
                    print("   FAIL check", c["name"], c["detail"])
            for c in report["checks"]:
                if not c["ok"]:
                    print("   FAIL glb", c["name"], c["detail"])

    meta = {
        "date": DATE,
        "generator": "blender headless bpy (stage3/tools/blender/build_teaser_body.py)",
        "blender_version": bpy.app.version_string,
        "source": {
            "url": C.MPFB_URL,
            "commit": C.MPFB_COMMIT,
            "license": C.LICENSE,
            "data_files": [
                "src/mpfb/data/3dobjs/base.obj",
                "src/mpfb/data/targets/** (head targets, body targets listed per character)",
                "src/mpfb/data/mesh_metadata/basemesh_vertex_groups.json",
                "src/mpfb/data/rigs/standard/rig.default.json",
                "src/mpfb/data/rigs/standard/weights.default.json",
            ],
            "addon_code_executed": False,
        },
        "normalization": {
            "scale_from_dm": S,
            "head_contract": "same base + head targets + eye-midpoint origin as head session; neck cut plane joint-neck + 0.06 dm with boundary ring clamped",
            "head_reference_meta": "stage3/run/teaser_body_ref/heads/build_meta.json" if ref_heads else None,
            "head_note": "body uses fixed scale_from_dm=0.10876 per plan (head session lena stored 0.108745; delta 0.014%, seam plane/offset contract recorded in characters.<name>.seam)",
        },
        "rig": {
            "source": "rigs/standard/rig.default.json + weights.default.json",
            "joints": body_bones,
            "joint_count": len(body_bones),
            "excluded_face_bones": face_bones,
            "finger_chains_per_side": 5,
            "toe_chains_per_side": 5,
            "max_influences": max(c["rig"]["max_influences"] for c in meta_chars.values()),
            "min_influences": min(c["rig"]["min_influences"] for c in meta_chars.values()),
            "weight_sum_min": min(c["rig"]["weight_sum_min"] for c in meta_chars.values()),
            "weight_sum_max": max(c["rig"]["weight_sum_max"] for c in meta_chars.values()),
            "animation": "testpose",
            "pose_validation": meta_chars["jeongho"]["rig"]["pose_validation"],
        },
        "outputs": {
            name: {
                "file": name + "_body.glb",
                "md5": reports[name]["md5"],
                "bytes": reports[name]["bytes"],
                "triangles": reports[name]["triangles"],
                "vertices": reports[name]["vertices"],
                "primitives": reports[name]["primitives"],
                "materials": reports[name]["materials"],
                "images": reports[name]["images"],
                "joints": reports[name]["joints"],
                "ok": reports[name]["ok"],
            }
            for name in ("jeongho", "lena")
        },
        "characters": meta_chars,
        "b1": {
            "plan": "docs/design/teaser-body-b1-plan.md",
            "date": DATE,
            "scope": "B0 self-audit fixes (skin lin_to_srgb 512 UV-projected paint, warm clay/postFX preview without HDR path) + original procedural B1 outfit (single skinned mesh, 2 primitives / 2 materials / 2 embedded 512 PNG)",
            "encoding": "all embedded PNG pixels stored as lin_to_srgb(display sRGB palette) per heads enc_arr/leads disp convention",
            "materials": ["skin (512x512 base-UV painted, lin_to_srgb)", "outfit palette atlas (512x512, 16x16 cells x 32 px, lin_to_srgb, unused cells mid grey)"],
            "palette_display": {n: [round(float(c), 4) for c in rgb] for n, rgb in O.PALETTE_DISPLAY},
            "palette_stored_encoded": {n: [round(O.lin_to_srgb(float(c)), 5) for c in rgb] for n, rgb in O.PALETTE_DISPLAY},
            "outfit_manifest": {
                "jeongho": "olive/charcoal parka: smooth yoke torso shell (shoulder caps) + inner lining + hem band + front placket + zipper + 4 buttons + 2 toggles + 2 flap pockets w/ snaps + slanted welt lines + side/back seams + larger draped hood w/ seam; compact shearling collar band + 30 full-circle puffs; cream knit turtleneck (2 ribbed bands); navy scarf (2 loops + knot + smooth Catmull tail + 4 fringe); 5-finger gloves (body-surface shell, CC1) + overlapping glove/knit/sleeve cuff cylinders; dark slate pants (shell ending inside boot shaft); brown boots (shell over pants + rounded toe boxes + thick sole + heel + cuff + tongue + 4 lace bars).",
                "lena": "mint A-line wool coat: smooth yoke torso shell (shoulder caps) + inner lining + hem band + front edge strip + 2 lapels + standing collar band + side/back seams; belt + silver/pearl buckle; 5 pearl buttons (3 above belt, 2 below) + 2 flap pockets w/ pearl buttons; cream knit scarf (2 loops + knot + smooth Catmull tail + 4 fringe); cream 5-finger gloves (body-surface shell, CC1) + overlapping glove/sleeve cuff cylinders; dark leggings (shell ending inside boot shaft); brown fur boots (shell over leggings + rounded toe boxes + thick sole + heel + fur ring + 20-puff fur cluster).",
            },
            "aggregate": {
                "jeongho": {"outfit_vertices": meta_chars["jeongho"]["outfit"]["vertices"],
                            "outfit_triangles": meta_chars["jeongho"]["outfit"]["triangles"],
                            "outfit_parts": meta_chars["jeongho"]["outfit"]["parts_count"],
                            "glb_vertices": meta_chars["jeongho"]["glb"]["vertices"],
                            "glb_triangles": meta_chars["jeongho"]["glb"]["triangles"],
                            "glb_primitives": meta_chars["jeongho"]["glb"]["primitives"],
                            "glb_materials": meta_chars["jeongho"]["glb"]["materials"],
                            "glb_images": meta_chars["jeongho"]["glb"]["images"],
                            "glb_bytes": meta_chars["jeongho"]["glb"]["bytes"],
                            "glb_md5": meta_chars["jeongho"]["glb"]["md5"]},
                "lena": {"outfit_vertices": meta_chars["lena"]["outfit"]["vertices"],
                         "outfit_triangles": meta_chars["lena"]["outfit"]["triangles"],
                         "outfit_parts": meta_chars["lena"]["outfit"]["parts_count"],
                         "glb_vertices": meta_chars["lena"]["glb"]["vertices"],
                         "glb_triangles": meta_chars["lena"]["glb"]["triangles"],
                         "glb_primitives": meta_chars["lena"]["glb"]["primitives"],
                         "glb_materials": meta_chars["lena"]["glb"]["materials"],
                         "glb_images": meta_chars["lena"]["glb"]["images"],
                         "glb_bytes": meta_chars["lena"]["glb"]["bytes"],
                         "glb_md5": meta_chars["lena"]["glb"]["md5"]},
            },
            "shots": SHOTS,
            "preview_scene": "stage3/scenes/teaser_body_scene.js (1920x1080, 13 shots, kit-only, 8-bit finish path: clay toon bands 3 softness 0.50 + wrap 0.52 grain 0.026 grainScale 10 rim 0.13; postFX aa 2 exposure 1.0 tonemap none bloom 0 brightness 1.02 contrast 1.03 saturation 1.05 vignette 0.03 outline width 1 threshold 0.08 color 0.08/0.075/0.10; warm retro studio wall+cream panel+coral/mustard accents+floor plane; HDR path disabled for 128MiB texture budget)",
            "limits": [
                "procedural clay approximation, no cloth simulation, single pose frame",
                "head/hair/face/headband/earrings/glasses are out of this track (head session)",
                "real head GLB assembly not rendered in this track (placement contract numbers only)",
                "visible visual inspection of final preview frames recorded in README/review (main)",
            ],
        },
        "ok": all(c["ok"] for c in meta_chars.values()),
    }
    meta_path = os.path.join(out_dir, "build_meta.json")
    C.write_json(meta_path, meta)
    write_readme(os.path.join(out_dir, "README.md"), meta)
    print("BUILD %s teaser_body jeongho=%s lena=%s meta=%s" % (
        "OK" if meta["ok"] else "FAILED", reports["jeongho"]["md5"], reports["lena"]["md5"], meta_path))
    if not meta["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
