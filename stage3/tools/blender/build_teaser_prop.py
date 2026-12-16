# Blender headless build script for the teaser clay matryoshka prop.
# Run from stage3:
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_teaser_prop.py -- assets/teaser/clay_matrioshka.glb
# Builds an original clay matryoshka (lathe body + primitives, Bevel + Subdivision modifiers applied,
# Smart UV Project, Principled BSDF high roughness, smooth shading) and exports a constraint-clean GLB
# for hwaro glb.rs: no extensions, single embedded buffer, TRIANGLES, POSITION/NORMAL/TEXCOORD_0/indices.
import bpy
import bmesh
import hashlib
import json
import math
import os
import struct
import sys

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
if len(args) < 1:
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/build_teaser_prop.py -- <out.glb>")
out_path = os.path.abspath(args[0])
os.makedirs(os.path.dirname(out_path), exist_ok=True)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)


def clay_material(name, rgba, roughness=0.88):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        out = mat.node_tree.nodes.get("Material Output") or mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.5  # default: avoids KHR_materials_specular
    mat.diffuse_color = rgba
    return mat


def assign_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def lathe_mesh(name, profile, segments):
    verts = []
    faces = []
    n = len(profile)
    for (r, z) in profile:
        for s in range(segments):
            a = 2.0 * math.pi * s / segments
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(n - 1):
        for s in range(segments):
            a0 = i * segments + s
            a1 = i * segments + (s + 1) % segments
            b0 = (i + 1) * segments + s
            b1 = (i + 1) * segments + (s + 1) % segments
            faces.append((a0, a1, b1, b0))
    bot_c = len(verts)
    verts.append((0.0, 0.0, profile[0][1]))
    top_c = len(verts)
    verts.append((0.0, 0.0, profile[-1][1]))
    for s in range(segments):
        s1 = (s + 1) % segments
        faces.append((bot_c, s1, s))
        faces.append((top_c, (n - 1) * segments + s, (n - 1) * segments + s1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def mesh_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def uv_sphere(name, radius, location, scale=(1.0, 1.0, 1.0), segments=20, rings=12):
    # Deterministic analytic UV sphere (stacks=rings, sectors=segments), baked transform.
    lx, ly, lz = location
    sx, sy, sz = scale
    verts = []
    faces = []
    verts.append((lx, ly, lz + radius * sz))
    for r in range(1, rings):
        phi = math.pi * r / rings
        z = math.cos(phi) * radius
        rr = math.sin(phi) * radius
        for s in range(segments):
            th = 2.0 * math.pi * s / segments
            verts.append((lx + rr * math.cos(th) * sx, ly + rr * math.sin(th) * sy, lz + z * sz))
    verts.append((lx, ly, lz - radius * sz))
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


def torus(name, major, minor, location):
    # Deterministic analytic torus, baked transform.
    seg_maj, seg_min = 28, 10
    lx, ly, lz = location
    verts = []
    faces = []
    for i in range(seg_maj):
        a = 2.0 * math.pi * i / seg_maj
        ca, sa = math.cos(a), math.sin(a)
        for j in range(seg_min):
            b = 2.0 * math.pi * j / seg_min
            rr = major + minor * math.cos(b)
            verts.append((lx + rr * ca, ly + rr * sa, lz + minor * math.sin(b)))
    for i in range(seg_maj):
        i1 = (i + 1) % seg_maj
        for j in range(seg_min):
            j1 = (j + 1) % seg_min
            faces.append((i * seg_min + j, i1 * seg_min + j, i1 * seg_min + j1, i * seg_min + j1))
    return mesh_object(name, verts, faces)


clear_scene()

mat_red = clay_material("clay_red", (0.64, 0.13, 0.10, 1.0), 0.88)
mat_cream = clay_material("clay_cream", (0.83, 0.74, 0.60, 1.0), 0.90)
mat_dark = clay_material("clay_dark", (0.055, 0.045, 0.045, 1.0), 0.80)
mat_gold = clay_material("clay_gold", (0.80, 0.50, 0.14, 1.0), 0.86)

# Body: lathe revolution profile (front is -Y, up is +Z; glTF export maps to Y-up, front +Z).
body_profile = [
    (0.24, 0.00),
    (0.35, 0.05),
    (0.42, 0.17),
    (0.45, 0.35),
    (0.43, 0.53),
    (0.36, 0.68),
    (0.29, 0.79),
    (0.25, 0.85),
]
body = lathe_mesh("body", body_profile, 28)
assign_mat(body, mat_red)

head = uv_sphere("head", 0.285, (0.0, 0.0, 0.99), scale=(1.0, 1.0, 1.04), segments=24, rings=14)
assign_mat(head, mat_red)

face = uv_sphere("face", 0.20, (0.0, -0.245, 1.01), scale=(1.0, 0.34, 1.03), segments=20, rings=12)
assign_mat(face, mat_cream)

eye_l = uv_sphere("eye_l", 0.036, (0.088, -0.300, 1.05), scale=(1.0, 0.5, 1.2), segments=12, rings=8)
eye_r = uv_sphere("eye_r", 0.036, (-0.088, -0.300, 1.05), scale=(1.0, 0.5, 1.2), segments=12, rings=8)
assign_mat(eye_l, mat_dark)
assign_mat(eye_r, mat_dark)

scarf = torus("scarf", 0.265, 0.062, (0.0, 0.0, 0.80))
assign_mat(scarf, mat_cream)

flower = uv_sphere("flower", 0.085, (0.0, -0.415, 0.36), scale=(1.0, 0.32, 1.0), segments=16, rings=10)
assign_mat(flower, mat_gold)

parts = [body, head, face, eye_l, eye_r, scarf, flower]
mats = [mat_red, mat_cream, mat_dark, mat_gold]
mat_index = {
    "body": 0, "head": 0, "face": 1, "eye_l": 2, "eye_r": 2, "scarf": 1, "flower": 3,
}

# Deterministic manual merge (avoids bpy.ops.object.join face-order nondeterminism).
all_verts = []
all_faces = []
all_mat_ids = []
for part in parts:
    part.data.calc_loop_triangles()
    mw = part.matrix_world
    base_i = len(all_verts)
    for v in part.data.vertices:
        p = mw @ v.co
        all_verts.append((p.x, p.y, p.z))
    for poly in part.data.polygons:
        all_faces.append(tuple(base_i + vi for vi in poly.vertices))
        all_mat_ids.append(mat_index[part.name])

prop = body
prop.name = "clay_matrioshka"
prop.data.name = "clay_matrioshka"
prop.location = (0.0, 0.0, 0.0)
prop.rotation_euler = (0.0, 0.0, 0.0)
prop.scale = (1.0, 1.0, 1.0)
merged_mesh = bpy.data.meshes.new("clay_matrioshka")
merged_mesh.from_pydata(all_verts, [], all_faces)
merged_mesh.update()
for m in mats:
    merged_mesh.materials.append(m)
for poly, mi in zip(merged_mesh.polygons, all_mat_ids):
    poly.material_index = mi
prop.data = merged_mesh
for part in parts:
    if part is not prop:
        bpy.data.objects.remove(part, do_unlink=True)
for mesh in list(bpy.data.meshes):
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
bpy.context.view_layer.objects.active = prop
prop.select_set(True)

# Blender feature 1: Bevel + Subdivision Surface modifiers, then applied.
bev = prop.modifiers.new("Bevel", "BEVEL")
bev.width = 0.006
bev.segments = 2
bev.limit_method = "ANGLE"
bev.angle_limit = math.radians(35.0)
bpy.ops.object.modifier_apply(modifier=bev.name)

sub = prop.modifiers.new("Subdivision", "SUBSURF")
sub.levels = 1
sub.render_levels = 1
bpy.ops.object.modifier_apply(modifier=sub.name)

# Smooth shading.
for poly in prop.data.polygons:
    poly.use_smooth = True

# Blender feature 2: UV Unwrap (Smart UV Project).
bpy.ops.object.select_all(action="DESELECT")
prop.select_set(True)
bpy.context.view_layer.objects.active = prop
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")

bpy.ops.object.select_all(action="DESELECT")
prop.select_set(True)
bpy.context.view_layer.objects.active = prop

# pre-export mesh digest (diagnostic for build determinism)
d_co = hashlib.md5()
for v in prop.data.vertices:
    d_co.update(struct.pack("<3f", *v.co))
d_poly = hashlib.md5()
for p in prop.data.polygons:
    d_poly.update(struct.pack("<I", len(p.vertices)))
    for vi in p.vertices:
        d_poly.update(struct.pack("<I", vi))
d_uv = hashlib.md5()
for layer in prop.data.uv_layers:
    for d in layer.data:
        d_uv.update(struct.pack("<2f", d.uv[0], d.uv[1]))
print("PRE_EXPORT co=" + d_co.hexdigest() + " poly=" + d_poly.hexdigest() + " uv=" + d_uv.hexdigest() + " verts=" + str(len(prop.data.vertices)) + " polys=" + str(len(prop.data.polygons)))

bpy.ops.export_scene.gltf(
    filepath=out_path,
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

# ---- inspect and enforce hwaro glb.rs constraints --------------------------------------------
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
for key in ("nodes", "meshes", "materials", "accessors", "bufferViews", "scenes", "scene"):
    pass
for section in ("nodes", "meshes", "materials", "accessors", "bufferViews", "buffers", "images", "textures", "samplers"):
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

prims = [p for m in doc.get("meshes", []) for p in m.get("primitives", [])]
triangles = 0
for i, p in enumerate(prims):
    mode = p.get("mode", 4)
    if mode != 4:
        problems.append(f"primitive {i} mode {mode} != 4")
    attrs = p.get("attributes", {})
    for need in ("POSITION", "NORMAL", "TEXCOORD_0"):
        if need not in attrs:
            problems.append(f"primitive {i} missing {need}")
    if "indices" not in p:
        problems.append(f"primitive {i} missing indices")
    else:
        acc = doc["accessors"][p["indices"]]
        if acc.get("count", 0) % 3 != 0:
            problems.append(f"primitive {i} index count not multiple of 3")
        triangles += acc.get("count", 0) // 3
if not prims:
    problems.append("no primitives")

md5 = hashlib.md5(raw).hexdigest()
verts = sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims)
print(
    f"BUILD clay_matrioshka path={out_path} bytes={len(raw)} tris={triangles} verts={verts} "
    f"prims={len(prims)} nodes={len(doc.get('nodes', []))} materials={len(doc.get('materials', []))} "
    f"md5={md5} extensions_used={len(doc.get('extensionsUsed', []))} "
    f"extensions_required={len(doc.get('extensionsRequired', []))} problems={len(problems)}"
)
if problems:
    for msg in problems:
        print("BUILD PROBLEM:", msg)
    raise RuntimeError("GLB violates hwaro constraints: " + "; ".join(problems))
print("BUILD OK clay_matrioshka")
