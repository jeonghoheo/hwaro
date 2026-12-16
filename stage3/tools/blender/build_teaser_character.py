# Blender headless build script for an ORIGINAL clay test character (pipeline compatibility PoC).
# Not a final Jeongho/Lena model: simple analytic body+head+arms, 5-bone armature skin,
# "wave" pose+shape-key animation, 2 shape keys (smile, blink), 1 procedural embedded PNG texture.
# Run from stage3:
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_teaser_character.py -- assets/teaser/clay_test_character.glb
import bpy
import hashlib
import json
import math
import os
import struct
import sys

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
if len(args) < 1:
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/build_teaser_character.py -- <out.glb>")
out_path = os.path.abspath(args[0])
os.makedirs(os.path.dirname(out_path), exist_ok=True)


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials,
                 bpy.data.images, bpy.data.actions, bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def make_texture():
    # 128x128 deterministic procedural clay texture: cream base, teal clothing stripes,
    # coral dots, and a simple face (dark eyes + rose smile) in the upper-middle area.
    S = 128
    px = [0.0] * (S * S * 4)
    for y in range(S):
        for x in range(S):
            r, g, b = 0.86, 0.78, 0.64
            # clothing band: horizontal teal / cream stripes
            if y < 46:
                if (y // 8) % 2 == 0:
                    r, g, b = 0.13, 0.42, 0.44
                else:
                    r, g, b = 0.80, 0.72, 0.55
                if (x % 32) < 4:
                    r, g, b = 0.55, 0.18, 0.13
            # head region: cream clay with subtle clay speckle
            else:
                if ((x * 7 + y * 13) % 97) == 0:
                    r, g, b = 0.78, 0.70, 0.56
                # face markers around (u=0.5, v=0.55) -> image y ~ 70..110
                dxl = x - 44
                dyl = y - 86
                dxr = x - 84
                dyr = y - 86
                if dxl * dxl + dyl * dyl <= 36 or dxr * dxr + dyr * dyr <= 36:
                    r, g, b = 0.07, 0.055, 0.05   # eyes
                # smile arc: y around 64 + curve
                sx = x - 64
                if abs(sx) <= 24:
                    sy = 68 + (sx * sx) / 28.0
                    if abs(y - sy) < 2.6:
                        r, g, b = 0.62, 0.18, 0.17  # rose smile
                # cheek blush dots
                if ((x - 35) * (x - 35) + (y - 74) * (y - 74) <= 16) or \
                   ((x - 93) * (x - 93) + (y - 74) * (y - 74) <= 16):
                    r, g, b = 0.88, 0.48, 0.42
            i = (y * S + x) * 4
            px[i] = r
            px[i + 1] = g
            px[i + 2] = b
            px[i + 3] = 1.0
    img = bpy.data.images.new("clay_character_tex", S, S, alpha=False)
    img.pixels = px
    img.file_format = "PNG"
    tmp = out_path + ".tex_tmp.png"
    img.filepath_raw = tmp
    img.save()
    img.pack()
    img.filepath_raw = ""
    if os.path.exists(tmp):
        os.remove(tmp)
    return img


def make_material(img):
    mat = bpy.data.materials.new("clay_character_matte")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.get("Material Output") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.5  # default: avoids KHR_materials_specular
    mat.diffuse_color = (0.86, 0.78, 0.64, 1.0)
    return mat


def sphere_part(name, center, radius, scale, segments=20, rings=12, uv_mode="head"):
    cx, cy, cz = center
    sx, sy, sz = scale
    verts = []
    faces = []
    uvs = []
    verts.append((cx, cy, cz + radius * sz))
    for r in range(1, rings):
        phi = math.pi * r / rings
        z = math.cos(phi) * radius
        rr = math.sin(phi) * radius
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append((cx + rr * math.cos(th) * sx, cy + rr * math.sin(th) * sy, cz + z * sz))
    verts.append((cx, cy, cz - radius * sz))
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
    # deterministic UV mapping per vertex
    for (x, y, z) in verts:
        if uv_mode == "head":
            u = 0.5 + (x - cx) / (2.0 * radius * sx * 0.95)
            v = 0.62 + (z - cz) / (2.0 * radius * sz * 1.15)
        elif uv_mode == "body":
            u = 0.5 + (x - cx) / (2.0 * radius * sx)
            v = 0.12 + 0.20 * ((z - (cz - radius * sz)) / (2.0 * radius * sz))
        else:
            u = 0.5 + (x - cx) / (2.0 * radius * sx)
            v = 0.12 + 0.20 * ((z - (cz - radius * sz)) / (2.0 * radius * sz))
        uvs.append((u, v, 0.0))
    return verts, faces, uvs


clear_scene()
img = make_texture()
mat = make_material(img)

# ---- analytic original clay test character: body + head + two horizontal arms ----
part_defs = [
    ("body", (0.0, 0.0, 0.56), 1.0, (0.27, 0.22, 0.44), "body", "spine"),
    ("head", (0.0, 0.0, 1.32), 1.0, (0.26, 0.25, 0.27), "head", "head"),
    ("arm_l", (-0.46, 0.0, 0.86), 1.0, (0.21, 0.085, 0.085), "arm", "arm_l"),
    ("arm_r", (0.46, 0.0, 0.86), 1.0, (0.21, 0.085, 0.085), "arm", "arm_r"),
]

all_verts = []
all_faces = []
all_uvs = []
vert_group = []  # per-vertex bone group name
head_range = None
for (pname, center, radius, scale, uv_mode, bone) in part_defs:
    v, f, uv = sphere_part(pname, center, radius, scale, segments=20 if pname != "body" else 22,
                           rings=12 if pname != "body" else 14, uv_mode=uv_mode)
    base = len(all_verts)
    if pname == "head":
        head_range = (base, base + len(v))
    for k in range(len(v)):
        all_verts.append(v[k])
        all_uvs.append(uv[k])
        vert_group.append(bone)
    for face in f:
        all_faces.append(tuple(base + vi for vi in face))

mesh = bpy.data.meshes.new("clay_test_character")
mesh.from_pydata(all_verts, [], all_faces)
mesh.update()
mesh.materials.append(mat)
for poly in mesh.polygons:
    poly.use_smooth = True
mesh.update()
uv_layer = mesh.uv_layers.new(name="UVMap")
for loop in mesh.loops:
    uv = all_uvs[loop.vertex_index]
    uv_layer.data[loop.index].uv = (uv[0], uv[1])

obj = bpy.data.objects.new("clay_test_character", mesh)
bpy.context.collection.objects.link(obj)

# vertex groups (1 influence per vertex, <=4 required by hwaro glb.rs)
for bone in ("root", "spine", "head", "arm_l", "arm_r"):
    obj.vertex_groups.new(name=bone)
for vi, bone in enumerate(vert_group):
    obj.vertex_groups[bone].add([vi], 1.0, "REPLACE")

# ---- shape keys: basis + smile + blink ----
obj.shape_key_add(name="Basis", from_mix=False)
sk_smile = obj.shape_key_add(name="smile", from_mix=False)
sk_blink = obj.shape_key_add(name="blink", from_mix=False)
h0, h1 = head_range
for vi in range(h0, h1):
    x, y, z = all_verts[vi]
    # smile: widen cheeks (lower half of head) outward and lift slightly
    if z < 1.34:
        sk_smile.data[vi].co = (x * 1.16, y - 0.015, z + 0.02)
    else:
        sk_smile.data[vi].co = (x * 1.04, y, z)
    # blink: compress/push the front face band (visible silhouette + texture change)
    if y < 0.02 and 1.22 < z < 1.44:
        sk_blink.data[vi].co = (x, y + 0.09, 1.32 + (z - 1.32) * 0.72)
    else:
        sk_blink.data[vi].co = (x, y, z)
sk_smile.value = 0.0
sk_blink.value = 0.0

# ---- armature: 5 bones ----
arm_data = bpy.data.armatures.new("clay_test_rig")
arm_obj = bpy.data.objects.new("clay_test_rig", arm_data)
bpy.context.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active = arm_obj
arm_obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bone_specs = [
    ("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.25), None),
    ("spine", (0.0, 0.0, 0.25), (0.0, 0.0, 0.95), "root"),
    ("head", (0.0, 0.0, 0.95), (0.0, 0.0, 1.60), "spine"),
    ("arm_l", (-0.27, 0.0, 0.86), (-0.67, 0.0, 0.86), "spine"),
    ("arm_r", (0.27, 0.0, 0.86), (0.67, 0.0, 0.86), "spine"),
]
edit_bones = {}
for name, head, tail, parent in bone_specs:
    eb = arm_data.edit_bones.new(name)
    eb.head = head
    eb.tail = tail
    eb.roll = 0.0
    if parent:
        eb.parent = edit_bones[parent]
    edit_bones[name] = eb
bpy.ops.object.mode_set(mode="OBJECT")

mod = obj.modifiers.new("Armature", "ARMATURE")
mod.object = arm_obj
obj.parent = arm_obj

# ---- action "wave": 36 frames @ 24fps = 1.5 s ----
scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start = 0
scene.frame_end = 36

from mathutils import Vector, Quaternion


def local_axis(arm, bone_name, world_axis):
    b = arm.data.bones[bone_name]
    q = b.matrix_local.to_quaternion()
    return (q.inverted() @ Vector(world_axis)).normalized()


for pb in arm_obj.pose.bones:
    pb.rotation_mode = "QUATERNION"

arm_axis_y = local_axis(arm_obj, "arm_r", (0.0, 1.0, 0.0))
arm_l_axis_y = local_axis(arm_obj, "arm_l", (0.0, 1.0, 0.0))
spine_axis_y = local_axis(arm_obj, "spine", (0.0, 1.0, 0.0))

# frames: 0 rest-ish, 9 raise 65deg, 18 down -35deg, 27 raise 65deg, 36 rest
arm_keys = [(0, 0.10), (9, 1.15), (18, -0.55), (27, 1.15), (36, 0.10)]
spine_keys = [(0, 0.0), (9, 0.10), (18, -0.10), (27, 0.10), (36, 0.0)]
arml_keys = [(0, -0.10), (9, -0.35), (18, 0.20), (27, -0.35), (36, -0.10)]
for f, ang in arm_keys:
    arm_obj.pose.bones["arm_r"].rotation_quaternion = Quaternion(arm_axis_y, ang)
    arm_obj.pose.bones["arm_r"].keyframe_insert(data_path="rotation_quaternion", frame=f)
for f, ang in arml_keys:
    arm_obj.pose.bones["arm_l"].rotation_quaternion = Quaternion(arm_l_axis_y, ang)
    arm_obj.pose.bones["arm_l"].keyframe_insert(data_path="rotation_quaternion", frame=f)
for f, ang in spine_keys:
    arm_obj.pose.bones["spine"].rotation_quaternion = Quaternion(spine_axis_y, ang)
    arm_obj.pose.bones["spine"].keyframe_insert(data_path="rotation_quaternion", frame=f)

# shape key weights animation in the same timing (smile up/down, blink at 12..15 and 29..31)
key_keys_smile = [(0, 0.0), (9, 0.9), (18, 0.2), (27, 0.9), (36, 0.0)]
key_keys_blink = [(0, 0.6), (9, 1.0), (15, 0.0), (27, 0.0), (36, 0.6)]
for f, val in key_keys_smile:
    sk_smile.value = val
    sk_smile.keyframe_insert(data_path="value", frame=f)
for f, val in key_keys_blink:
    sk_blink.value = val
    sk_blink.keyframe_insert(data_path="value", frame=f)

if arm_obj.animation_data and arm_obj.animation_data.action:
    arm_obj.animation_data.action.name = "wave"
key_anim = mesh.shape_keys.animation_data.action if mesh.shape_keys.animation_data else None
if key_anim:
    key_anim.name = "wave"
    # action names are unique; Blender may suffix .001. glTF exporter merges by action slot/name;
    # we rely on ACTIVE_ACTIONS/ACTIONS export and verify the GLB weights channel below.

# reset to frame 0 values for a deterministic rest export
scene.frame_set(0)
sk_smile.value = 0.0
sk_blink.value = 0.6

bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True)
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
    export_nla_strips_merged_animation_name="wave",
    export_bake_animation=False,
    export_anim_single_armature=True,
    export_force_sampling=True,
    export_optimize_animation_size=False,
    export_anim_slide_to_zero=True,
    export_morph=True,
    export_morph_normal=True,
    export_morph_tangent=False,
    export_morph_animation=True,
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

# ---- inspect and enforce hwaro glb.rs constraints ----
raw = open(out_path, "rb").read()
magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
if magic != b"glTF" or version != 2 or total_len != len(raw):
    raise RuntimeError("bad GLB header")
jlen, jtype = struct.unpack_from("<II", raw, 12)
if jtype != 0x4E4F534A:
    raise RuntimeError("first chunk is not JSON")
doc = json.loads(raw[20:20 + jlen].decode("utf-8"))

problems = []
if doc.get("extensionsUsed"):
    problems.append("extensionsUsed present")
if doc.get("extensionsRequired"):
    problems.append("extensionsRequired present")
if "extensions" in doc:
    problems.append("root extensions present")
for section in ("nodes", "meshes", "materials", "accessors", "bufferViews", "buffers", "images",
                "textures", "samplers", "skins", "animations"):
    for i, item in enumerate(doc.get(section, [])):
        if isinstance(item, dict) and item.get("extensions"):
            problems.append(f"{section}[{i}] has extensions")
buffers = doc.get("buffers", [])
if len(buffers) != 1:
    problems.append(f"buffer count {len(buffers)} != 1")
else:
    if "uri" in buffers[0]:
        problems.append("buffer has uri")
    if buffers[0].get("byteLength") != len(raw) - 20 - jlen - 8:
        problems.append("buffer byteLength mismatch")

skins = doc.get("skins", [])
if not skins:
    problems.append("no skins")
total_joints = 0
for si, sk in enumerate(skins):
    joints = sk.get("joints", [])
    total_joints += len(joints)
    if not joints or len(joints) > 128:
        problems.append(f"skin {si} joint count {len(joints)} invalid")

anims = doc.get("animations", [])
if not anims:
    problems.append("no animations")
weights_channels = 0
for ai, a in enumerate(anims):
    for ch in a.get("channels", []):
        if ch.get("target", {}).get("path") == "weights":
            weights_channels += 1
if weights_channels == 0:
    problems.append("no animation weights channel")

prims = [p for m in doc.get("meshes", []) for p in m.get("primitives", [])]
triangles = 0
morph_targets = 0
for i, p in enumerate(prims):
    mode = p.get("mode", 4)
    if mode != 4:
        problems.append(f"primitive {i} mode {mode} != 4")
    attrs = p.get("attributes", {})
    for need in ("POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0"):
        if need not in attrs:
            problems.append(f"primitive {i} missing {need}")
    for bad in ("JOINTS_1", "WEIGHTS_1", "TEXCOORD_1"):
        if bad in attrs:
            problems.append(f"primitive {i} has forbidden {bad}")
    if "indices" not in p:
        problems.append(f"primitive {i} missing indices")
    else:
        acc = doc["accessors"][p["indices"]]
        if acc.get("count", 0) % 3 != 0:
            problems.append(f"primitive {i} index count not multiple of 3")
        triangles += acc.get("count", 0) // 3
    targets = p.get("targets", [])
    morph_targets = max(morph_targets, len(targets))
    if not targets:
        problems.append(f"primitive {i} has no morph targets")
if not prims:
    problems.append("no primitives")

images = doc.get("images", [])
if not images:
    problems.append("no images")
for acc_i, acc in enumerate(doc.get("accessors", [])):
    if "sparse" in acc:
        problems.append(f"accessor {acc_i} uses sparse storage")
for im in images:
    if "uri" in im:
        problems.append("image has external uri")
    if "bufferView" not in im:
        problems.append("image not embedded via bufferView")
    if im.get("mimeType") != "image/png":
        problems.append(f"image mimeType {im.get('mimeType')} != image/png")

md5 = hashlib.md5(raw).hexdigest()
verts = sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims)
print(
    f"BUILD clay_test_character path={out_path} bytes={len(raw)} tris={triangles} verts={verts} "
    f"prims={len(prims)} nodes={len(doc.get('nodes', []))} materials={len(doc.get('materials', []))} "
    f"skins={len(skins)} joints={total_joints} animations={len(anims)} "
    f"anim_names={','.join(a.get('name','?') for a in anims)} channels={sum(len(a.get('channels', [])) for a in anims)} "
    f"weights_channels={weights_channels} morph_targets={morph_targets} images={len(images)} "
    f"md5={md5} extensions_used={len(doc.get('extensionsUsed', []))} "
    f"extensions_required={len(doc.get('extensionsRequired', []))} problems={len(problems)}"
)
if problems:
    for msg in problems:
        print("BUILD PROBLEM:", msg)
    raise RuntimeError("GLB violates hwaro constraints: " + "; ".join(problems))
print("BUILD OK clay_test_character")
