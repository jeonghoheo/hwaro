# Blender headless import/clean/export script for CC0 Poly Haven Lantern_01 (1k glTF).
# Input:  stage3/run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf (external bin + jpg textures, KHR transmission)
# Output: cleaned clay-palette GLB for hwaro (no extensions, 1 embedded buffer, embedded baseColor image,
#         glass simplified to opaque warm clay, metallic 0, high roughness, Specular IOR Level 0.5).
# Run from stage3:
#   /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/import_teaser_free_asset.py -- <in.gltf> <out.glb>
import bpy
import hashlib
import json
import os
import struct
import sys

argv = sys.argv
args = argv[argv.index("--") + 1:] if "--" in argv else []
if len(args) < 2:
    raise RuntimeError("usage: blender -b --factory-startup --python tools/blender/import_teaser_free_asset.py -- <in.gltf> <out.glb>")
in_path = os.path.abspath(args[0])
out_path = os.path.abspath(args[1])
if not os.path.isfile(in_path):
    raise RuntimeError("input glTF not found: " + in_path)
os.makedirs(os.path.dirname(out_path), exist_ok=True)

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras,
             bpy.data.lights, bpy.data.actions):
    for item in list(coll):
        if item.users == 0:
            coll.remove(item)

bpy.ops.import_scene.gltf(filepath=in_path)

# remove cameras / lights (if any were imported)
for obj in list(bpy.data.objects):
    if obj.type in {"CAMERA", "LIGHT"}:
        bpy.data.objects.remove(obj, do_unlink=True)

mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
if not mesh_objs:
    raise RuntimeError("no mesh objects imported from " + in_path)

# apply object transforms deterministically
bpy.ops.object.select_all(action="DESELECT")
for o in mesh_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = mesh_objs[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def find_principled_and_output(mat):
    bsdf = None
    out = None
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            bsdf = n
        elif n.type == "OUTPUT_MATERIAL":
            out = n
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    if out is None:
        out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    return bsdf, out


def base_color_image(mat, bsdf):
    inp = bsdf.inputs.get("Base Color")
    if inp is not None:
        for link in list(inp.links):
            node = link.from_node
            if node.type == "TEX_IMAGE" and node.image is not None:
                return node.image
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image is not None:
            # prefer diffuse-named image
            if "diff" in n.image.name.lower() or "base" in n.image.name.lower():
                return n.image
    return None


def clean_material(mat, idx):
    is_glass = ("glass" in mat.name.lower())
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf_old, _ = find_principled_and_output(mat)
    img = None if is_glass else base_color_image(mat, bsdf_old)
    # rebuild the node tree from scratch so every Principled input starts at its Blender default
    # (imported values like IOR 0 / specular tint black / clearcoat roughness would emit KHR extensions)
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    for link in list(nt.links):
        nt.links.remove(link)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex_node = None
    if img is not None:
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.image = img
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Specular IOR Level"].default_value = 0.5  # default: avoids KHR_materials_specular
    bsdf.inputs["Alpha"].default_value = 1.0
    if is_glass:
        # glass -> opaque warm clay amber (clay palette; no transmission/alpha blend)
        bsdf.inputs["Base Color"].default_value = (1.0, 0.70, 0.36, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.82
        mat.diffuse_color = (1.0, 0.70, 0.36, 1.0)
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        if hasattr(mat, "blend_method"):
            mat.blend_method = "OPAQUE"
        mat.name = "clay_lantern_glow"
    else:
        if tex_node is not None:
            nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
            mat.diffuse_color = (0.85, 0.72, 0.50, 1.0)
        else:
            bsdf.inputs["Base Color"].default_value = (0.72, 0.62, 0.46, 1.0)
            mat.diffuse_color = (0.72, 0.62, 0.46, 1.0)
        mat.name = "clay_lantern_brass"
    if "specular" in mat:
        try:
            del mat["specular"]
        except Exception:
            pass


for i, mat in enumerate(bpy.data.materials):
    if mat.use_nodes:
        clean_material(mat, i)

# remove orphan images (only the single kept base-colour image may remain linked)
for img in list(bpy.data.images):
    if img.users == 0:
        bpy.data.images.remove(img)

# rename objects deterministically for stable output naming
for o in mesh_objs:
    if "glass" in o.name.lower():
        o.data.name = "lantern_glass"
    else:
        o.data.name = "lantern_body"

bpy.ops.object.select_all(action="DESELECT")
for o in mesh_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = mesh_objs[0]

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
    export_image_format="AUTO",
    export_draco_mesh_compression_enable=False,
    export_meshopt_compression_enable=False,
    export_use_gltfpack=False,
)

raw = open(out_path, "rb").read()
magic, version, total_len = struct.unpack_from("<4sII", raw, 0)
if magic != b"glTF" or version != 2 or total_len != len(raw):
    raise RuntimeError("bad GLB header")
jlen, jtype = struct.unpack_from("<II", raw, 12)
if jtype != 0x4E4F534A:
    raise RuntimeError("first chunk is not JSON")
doc = json.loads(raw[20:20 + jlen].decode("utf-8"))

# hwaro determinism note: Blender's default sampler minFilter LINEAR_MIPMAP_LINEAR (9987) on the
# 1024x1024 JPEG baseColor made one frame differ by a few +-1 pixel values between the first and
# second daemon job. Use plain LINEAR (9729, no generated mip chain) and rewrite the JSON chunk.
if any(s.get("minFilter", 0) >= 9984 for s in doc.get("samplers", [])):
    for s in doc.get("samplers", []):
        s["magFilter"] = 9729
        s["minFilter"] = 9729
    jbytes = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    pad = (-len(jbytes)) % 4
    jbytes += b" " * pad
    bin_tail = raw[20 + jlen:]
    total = 20 + len(jbytes) + len(bin_tail)
    out_bytes = struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<II", len(jbytes), 0x4E4F534A) + jbytes + bin_tail
    with open(out_path, "wb") as f:
        f.write(out_bytes)
    raw = out_bytes
    jlen = len(jbytes)

problems = []
if doc.get("extensionsUsed"):
    problems.append("extensionsUsed present")
if doc.get("extensionsRequired"):
    problems.append("extensionsRequired present")
if "extensions" in doc:
    problems.append("root extensions present")
for section in ("nodes", "meshes", "materials", "accessors", "bufferViews", "buffers", "images",
                "textures", "samplers"):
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
    for bad in ("JOINTS_0", "WEIGHTS_0", "JOINTS_1", "WEIGHTS_1", "TEXCOORD_1"):
        if bad in attrs:
            problems.append(f"primitive {i} has unexpected {bad}")
    if "indices" not in p:
        problems.append(f"primitive {i} missing indices")
    else:
        acc = doc["accessors"][p["indices"]]
        if acc.get("count", 0) % 3 != 0:
            problems.append(f"primitive {i} index count not multiple of 3")
        triangles += acc.get("count", 0) // 3
if not prims:
    problems.append("no primitives")

images = doc.get("images", [])
if not images:
    problems.append("no images")
for im in images:
    if "uri" in im:
        problems.append("image has external uri")
    if "bufferView" not in im:
        problems.append("image not embedded via bufferView")
    if im.get("mimeType") not in ("image/png", "image/jpeg"):
        problems.append(f"image mimeType {im.get('mimeType')} not png/jpeg")
for m in doc.get("materials", []):
    if m.get("alphaMode") == "BLEND":
        problems.append(f"material {m.get('name')} still BLEND")
    pbr = m.get("pbrMetallicRoughness", {})
    if pbr.get("metallicFactor", 1.0) != 0.0:
        problems.append(f"material {m.get('name')} metallicFactor != 0")

md5 = hashlib.md5(raw).hexdigest()
verts = sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for p in prims)
print(
    f"BUILD free_lantern path={out_path} bytes={len(raw)} tris={triangles} verts={verts} "
    f"prims={len(prims)} nodes={len(doc.get('nodes', []))} materials={len(doc.get('materials', []))} "
    f"images={len(images)} textures={len(doc.get('textures', []))} "
    f"md5={md5} extensions_used={len(doc.get('extensionsUsed', []))} "
    f"extensions_required={len(doc.get('extensionsRequired', []))} problems={len(problems)}"
)
if problems:
    for msg in problems:
        print("BUILD PROBLEM:", msg)
    raise RuntimeError("GLB violates hwaro constraints: " + "; ".join(problems))
print("BUILD OK free_lantern")
