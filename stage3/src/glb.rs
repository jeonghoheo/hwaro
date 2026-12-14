// Minimal binary glTF (GLB) reader for stage3 — hand-written container parser, no new crate.
//
// Supported subset (enough to start a scene from a model):
//   * container: 12-byte header + JSON chunk + optional BIN chunk
//   * meshes: POSITION (required), NORMAL (optional -> flat normals), indices u8/u16/u32
//     (absent -> sequential), primitive mode TRIANGLES only
//   * nodes: TRS (translation / rotation quaternion / scale) or a 4x4 'matrix' entry;
//     scene 0 traversal, transforms composed down the tree
//   * material baseColorFactor
// Everything else — textures, images, samplers, skins, animations, morph targets, cameras,
// extensions, sparse accessors, external buffers — is rejected with an explicit error message.
//
// Node transforms are flattened into the engine's draw parameters: node scale is baked into the
// vertices, node rotation becomes Euler angles in the same Ry*Rx*Rz order the engine's m4_model
// rebuilds, and node translation is reported as the draw position. The composition is therefore
// exactly T*R*S even for the 'matrix' form.

use serde_json::Value;
use std::path::{Component, Path, PathBuf};

/// Stage 3 crate root. Asset paths from scene JS are resolved against it, and anything that lands
/// outside it is rejected: the JS side has no ambient filesystem access of its own.
pub const ROOT: &str = env!("CARGO_MANIFEST_DIR");

const MAGIC: u32 = 0x4654_6C67; // "glTF"
const CHUNK_JSON: u32 = 0x4E4F_534A; // "JSON"
const CHUNK_BIN: u32 = 0x004E_4942; // "BIN\0"

const COMP_U8: u64 = 5121;
const COMP_U16: u64 = 5123;
const COMP_U32: u64 = 5125;
const COMP_F32: u64 = 5126;

const MODE_TRIANGLES: u64 = 4;
/// Hard cap so a hostile or broken file cannot exhaust memory before it fails.
const MAX_VERTS: usize = 4_000_000;
const MAX_DEPTH: usize = 32;

/// One drawable primitive: triangle soup in node-local space (node scale already baked in).
#[derive(Clone, Debug)]
pub struct Prim {
    pub name: String,
    pub positions: Vec<f32>,
    pub normals: Vec<f32>,
    pub indices: Vec<u32>,
    pub color: [f32; 4],
}

/// One node instance that draws a primitive.
#[derive(Clone, Debug)]
pub struct Inst {
    pub name: String,
    pub prim: usize,
    pub pos: [f32; 3],
    pub rot: [f32; 3],
    /// The node scale, already multiplied into Prim::positions — reported for bookkeeping only.
    pub scale: [f32; 3],
}

#[derive(Clone, Debug)]
pub struct Scene {
    pub file: String,
    pub bytes: u64,
    pub generator: Option<String>,
    pub prims: Vec<Prim>,
    pub nodes: Vec<Inst>,
}

// ---------------------------------------------------------------------------------------------
// path confinement
// ---------------------------------------------------------------------------------------------
/// Resolve a scene-supplied relative path inside the stage3 root, or refuse.
pub fn resolve(rel: &str) -> Result<PathBuf, String> {
    let rel = rel.trim();
    if rel.is_empty() {
        return Err("glb path is empty (expected something like assets/model.glb)".to_string());
    }
    let p = Path::new(rel);
    for c in p.components() {
        match c {
            Component::ParentDir => {
                return Err(format!("glb path escapes stage3 root: {rel} (.. is not allowed)"))
            }
            Component::RootDir | Component::Prefix(_) => {
                return Err(format!("glb path must be relative to the stage3 root: {rel}"))
            }
            _ => {}
        }
    }
    if p.extension().and_then(|e| e.to_str()).map(|e| e.eq_ignore_ascii_case("glb")) != Some(true) {
        return Err(format!("glb path must name a .glb file: {rel}"));
    }
    let root = Path::new(ROOT);
    let joined = root.join(rel);
    let canon = std::fs::canonicalize(&joined).map_err(|e| format!("cannot open {rel}: {e}"))?;
    let canon_root = std::fs::canonicalize(root).map_err(|e| format!("cannot resolve stage3 root: {e}"))?;
    if !canon.starts_with(&canon_root) {
        return Err(format!("glb path escapes stage3 root: {rel}"));
    }
    Ok(canon)
}

pub fn load(rel: &str) -> Result<Scene, String> {
    let path = resolve(rel)?;
    let bytes = std::fs::read(&path).map_err(|e| format!("cannot read {rel}: {e}"))?;
    let mut scene = parse_container(&bytes)?;
    scene.file = rel.trim().to_string();
    scene.bytes = bytes.len() as u64;
    Ok(scene)
}

// ---------------------------------------------------------------------------------------------
// container
// ---------------------------------------------------------------------------------------------
fn u32_at(b: &[u8], off: usize) -> u32 {
    u32::from_le_bytes([b[off], b[off + 1], b[off + 2], b[off + 3]])
}

pub fn parse_container(bytes: &[u8]) -> Result<Scene, String> {
    if bytes.len() < 12 {
        return Err(format!("not a GLB file: {} bytes is shorter than the 12-byte header", bytes.len()));
    }
    let magic = u32_at(bytes, 0);
    if magic != MAGIC {
        return Err(format!("not a GLB file: magic 0x{magic:08x} (expected 0x46546c67)"));
    }
    let version = u32_at(bytes, 4);
    if version != 2 {
        return Err(format!("glb version {version} is not supported (only 2)"));
    }
    let declared = u32_at(bytes, 8) as usize;
    if declared > bytes.len() {
        return Err(format!("glb header declares {declared} bytes but the file holds {}", bytes.len()));
    }
    let total = declared;

    let mut json: Option<&[u8]> = None;
    let mut bin: &[u8] = &[];
    let mut off = 12usize;
    while off + 8 <= total {
        let len = u32_at(bytes, off) as usize;
        let kind = u32_at(bytes, off + 4);
        let start = off + 8;
        if start + len > total {
            return Err(format!("glb chunk at {off} is truncated ({len} bytes past the end)"));
        }
        let data = &bytes[start..start + len];
        match kind {
            CHUNK_JSON => json = Some(data),
            CHUNK_BIN => bin = data,
            other => return Err(format!("unknown glb chunk type 0x{other:08x} at offset {off}")),
        }
        off = start + len + ((4 - (len % 4)) % 4);
    }
    let json = json.ok_or_else(|| "glb has no JSON chunk".to_string())?;
    let doc: Value = serde_json::from_slice(json).map_err(|e| format!("glb JSON chunk is invalid: {e}"))?;
    build(&doc, bin)
}

// ---------------------------------------------------------------------------------------------
// document
// ---------------------------------------------------------------------------------------------
fn build(doc: &Value, bin: &[u8]) -> Result<Scene, String> {
    // features this loader deliberately refuses, named one by one so the message is actionable
    for (key, what) in [
        ("textures", "textures"),
        ("images", "images"),
        ("samplers", "samplers"),
        ("animations", "animations"),
        ("skins", "skins"),
        ("cameras", "cameras"),
        ("extensionsUsed", "extensions"),
        ("extensionsRequired", "extensions"),
        ("extensions", "extensions"),
    ] {
        let has = match doc.get(key) {
            Some(Value::Array(a)) => !a.is_empty(),
            Some(Value::Null) | None => false,
            Some(_) => true,
        };
        if has {
            return Err(format!(
                "glb uses {what} ({key}), which is not supported (meshes, nodes and baseColorFactor only)"
            ));
        }
    }
    if let Some(buffers) = doc.get("buffers").and_then(|b| b.as_array()) {
        for (i, b) in buffers.iter().enumerate() {
            if b.get("uri").is_some() {
                return Err(format!("glb buffer {i} points at an external uri, which is not supported"));
            }
        }
        if buffers.len() > 1 {
            return Err(format!("glb has {} buffers, only the single embedded one is supported", buffers.len()));
        }
    }
    let generator = doc
        .get("asset")
        .and_then(|a| a.get("generator"))
        .and_then(|g| g.as_str())
        .map(|g| g.to_string());

    let reader = Reader { doc, bin };
    let materials = load_materials(doc)?;
    let meshes = doc.get("meshes").and_then(|m| m.as_array()).cloned().unwrap_or_default();
    if meshes.is_empty() {
        return Err("glb has no meshes".to_string());
    }
    let nodes = doc.get("nodes").and_then(|n| n.as_array()).cloned().unwrap_or_default();
    if nodes.is_empty() {
        return Err("glb has no nodes".to_string());
    }

    // scene 0 traversal; a file without scenes falls back to every root node
    let scene_idx = doc.get("scene").and_then(|s| s.as_u64()).unwrap_or(0) as usize;
    let scene_nodes: Vec<usize> = doc
        .get("scenes")
        .and_then(|s| s.as_array())
        .and_then(|s| s.get(scene_idx))
        .and_then(|s| s.get("nodes"))
        .and_then(|n| n.as_array())
        .map(|a| a.iter().filter_map(|v| v.as_u64()).map(|v| v as usize).collect())
        .unwrap_or_default();
    let roots: Vec<usize> = if scene_nodes.is_empty() { (0..nodes.len()).collect() } else { scene_nodes };

    let mut out = Scene { file: String::new(), bytes: 0, generator, prims: Vec::new(), nodes: Vec::new() };
    let mut cache: Vec<(String, usize)> = Vec::new();
    let mut stack: Vec<usize> = Vec::new();
    for r in roots {
        walk(&nodes, &meshes, &materials, &reader, r, IDENTITY, 0, &mut out, &mut cache, &mut stack)?;
    }
    if out.prims.is_empty() {
        return Err("glb scene 0 draws no mesh primitives".to_string());
    }
    for n in out.nodes.iter() {
        if out.prims[n.prim].indices.len() % 3 != 0 {
            return Err(format!("glb primitive {:?} is not a whole number of triangles", out.prims[n.prim].name));
        }
    }
    Ok(out)
}

const IDENTITY: [f32; 16] = [
    1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0,
];

fn load_materials(doc: &Value) -> Result<Vec<[f32; 4]>, String> {
    let mut out = Vec::new();
    let list = doc.get("materials").and_then(|m| m.as_array()).cloned().unwrap_or_default();
    for (i, m) in list.iter().enumerate() {
        let pbr = m.get("pbrMetallicRoughness");
        for (obj, key) in [(pbr, "baseColorTexture"), (pbr, "metallicRoughnessTexture")] {
            if obj.and_then(|o| o.get(key)).is_some() {
                return Err(format!("glb material {i} uses {key} (textures are not supported)"));
            }
        }
        for key in ["normalTexture", "occlusionTexture", "emissiveTexture"] {
            if m.get(key).is_some() {
                return Err(format!("glb material {i} uses {key} (textures are not supported)"));
            }
        }
        let mut color = [1.0f32, 1.0, 1.0, 1.0];
        if let Some(f) = pbr.and_then(|p| p.get("baseColorFactor")).and_then(|v| v.as_array()) {
            for (k, v) in f.iter().take(4).enumerate() {
                color[k] = v.as_f64().unwrap_or(1.0) as f32;
            }
        }
        out.push(color);
    }
    Ok(out)
}

struct Reader<'a> {
    doc: &'a Value,
    bin: &'a [u8],
}

impl<'a> Reader<'a> {
    fn buffer_view(&self, idx: usize) -> Result<(&'a [u8], usize), String> {
        let bv = self
            .doc
            .get("bufferViews")
            .and_then(|b| b.as_array())
            .and_then(|b| b.get(idx))
            .ok_or_else(|| format!("glb bufferView {idx} is missing"))?;
        let buffer = bv.get("buffer").and_then(|b| b.as_u64()).unwrap_or(0) as usize;
        if buffer != 0 {
            return Err(format!("glb bufferView {idx} reads buffer {buffer}, only the embedded BIN buffer is supported"));
        }
        let off = bv.get("byteOffset").and_then(|b| b.as_u64()).unwrap_or(0) as usize;
        let len = bv.get("byteLength").and_then(|b| b.as_u64()).unwrap_or(0) as usize;
        let stride = bv.get("byteStride").and_then(|b| b.as_u64()).map(|s| s as usize);
        let end = off.checked_add(len).ok_or_else(|| format!("glb bufferView {idx} overflows"))?;
        if end > self.bin.len() {
            return Err(format!("glb bufferView {idx} points past the end of the BIN chunk"));
        }
        Ok((&self.bin[off..end], stride.unwrap_or(0)))
    }

    /// (bufferView index, componentType, count, byteOffset)
    fn accessor(&self, idx: usize, what: &str) -> Result<(usize, u64, usize, usize), String> {
        let a = self
            .doc
            .get("accessors")
            .and_then(|x| x.as_array())
            .and_then(|x| x.get(idx))
            .ok_or_else(|| format!("glb accessor {idx} ({what}) is missing"))?;
        if a.get("sparse").is_some() {
            return Err(format!("glb accessor {idx} ({what}) uses sparse storage, which is not supported"));
        }
        let bv = a.get("bufferView").and_then(|v| v.as_u64());
        let Some(bv) = bv else {
            return Err(format!("glb accessor {idx} ({what}) has no bufferView (implicitly zero data is not supported)"));
        };
        let ct = a.get("componentType").and_then(|v| v.as_u64()).unwrap_or(0);
        let count = a.get("count").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
        let off = a.get("byteOffset").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
        Ok((bv as usize, ct, count, off))
    }

    fn floats(&self, idx: usize, comps: usize, what: &str) -> Result<Vec<f32>, String> {
        let (bv_idx, ct, count, off) = self.accessor(idx, what)?;
        if ct != COMP_F32 {
            return Err(format!("glb accessor {idx} ({what}) has componentType {ct}, expected 5126 (f32)"));
        }
        if count > MAX_VERTS {
            return Err(format!("glb accessor {idx} ({what}) declares {count} elements, above the {MAX_VERTS} limit"));
        }
        let (data, stride) = self.buffer_view(bv_idx)?;
        let elem = comps * 4;
        let step = if stride == 0 { elem } else { stride };
        if step < elem {
            return Err(format!("glb accessor {idx} ({what}) byteStride {step} is smaller than one element ({elem})"));
        }
        let need = if count == 0 { off } else { off + step * (count - 1) + elem };
        if need > data.len() {
            return Err(format!("glb accessor {idx} ({what}) needs {need} bytes but its bufferView holds {}", data.len()));
        }
        let mut out = Vec::with_capacity(count * comps);
        for i in 0..count {
            let base = off + i * step;
            for c in 0..comps {
                let o = base + c * 4;
                out.push(f32::from_le_bytes([data[o], data[o + 1], data[o + 2], data[o + 3]]));
            }
        }
        Ok(out)
    }

    fn indices(&self, idx: usize, what: &str) -> Result<Vec<u32>, String> {
        let (bv_idx, ct, count, off) = self.accessor(idx, what)?;
        if count > MAX_VERTS * 3 {
            return Err(format!("glb accessor {idx} ({what}) declares {count} indices, above the limit"));
        }
        let width = match ct {
            COMP_U8 => 1usize,
            COMP_U16 => 2,
            COMP_U32 => 4,
            other => {
                return Err(format!("glb accessor {idx} ({what}) has componentType {other}, expected 5121/5123/5125"))
            }
        };
        let (data, stride) = self.buffer_view(bv_idx)?;
        let step = if stride == 0 { width } else { stride };
        if step < width {
            return Err(format!("glb accessor {idx} ({what}) byteStride {step} is smaller than one index ({width})"));
        }
        let need = if count == 0 { off } else { off + step * (count - 1) + width };
        if need > data.len() {
            return Err(format!("glb accessor {idx} ({what}) needs {need} bytes but its bufferView holds {}", data.len()));
        }
        let mut out = Vec::with_capacity(count);
        for i in 0..count {
            let o = off + i * step;
            out.push(match width {
                1 => data[o] as u32,
                2 => u16::from_le_bytes([data[o], data[o + 1]]) as u32,
                _ => u32::from_le_bytes([data[o], data[o + 1], data[o + 2], data[o + 3]]),
            });
        }
        Ok(out)
    }
}

#[allow(clippy::too_many_arguments)]
fn walk(
    nodes: &[Value],
    meshes: &[Value],
    materials: &[[f32; 4]],
    reader: &Reader,
    idx: usize,
    parent: [f32; 16],
    depth: usize,
    out: &mut Scene,
    cache: &mut Vec<(String, usize)>,
    stack: &mut Vec<usize>,
) -> Result<(), String> {
    if depth > MAX_DEPTH {
        return Err(format!("glb node tree is deeper than {MAX_DEPTH} levels (possible cycle)"));
    }
    if stack.contains(&idx) {
        return Err(format!("glb node {idx} appears twice in its own ancestor chain"));
    }
    let node = nodes.get(idx).ok_or_else(|| format!("glb node index {idx} is out of range"))?;
    let local = node_matrix(node, idx)?;
    let world = mat_mul(&parent, &local);
    let name = node.get("name").and_then(|n| n.as_str()).map(|n| n.to_string()).unwrap_or_else(|| format!("node{idx}"));

    if let Some(mi) = node.get("mesh").and_then(|m| m.as_u64()) {
        let mesh = meshes
            .get(mi as usize)
            .ok_or_else(|| format!("glb node {idx} points at mesh {mi}, which does not exist"))?;
        let (pos, rot, scale) = decompose(&world)?;
        let prims = mesh
            .get("primitives")
            .and_then(|p| p.as_array())
            .ok_or_else(|| format!("glb mesh {mi} has no primitives"))?;
        let mesh_name = mesh.get("name").and_then(|n| n.as_str()).unwrap_or("mesh").to_string();
        for (pi, prim) in prims.iter().enumerate() {
            let mut key = format!("{mi}:{pi}");
            for f in scale.iter().chain(pos.iter()).chain(rot.iter()) {
                key.push_str(&format!(":{:08x}", f.to_bits()));
            }
            let prim_idx = match cache.iter().find(|(k, _)| *k == key) {
                Some((_, i)) => *i,
                None => {
                    let built = build_prim(&mesh_name, pi, prim, materials, reader, scale)?;
                    out.prims.push(built);
                    let i = out.prims.len() - 1;
                    cache.push((key, i));
                    i
                }
            };
            out.nodes.push(Inst { name: format!("{name}/{pi}"), prim: prim_idx, pos, rot, scale });
        }
    }

    if let Some(children) = node.get("children").and_then(|c| c.as_array()) {
        stack.push(idx);
        for c in children {
            let ci = c.as_u64().ok_or_else(|| format!("glb node {idx} has a non-integer child index"))? as usize;
            walk(nodes, meshes, materials, reader, ci, world, depth + 1, out, cache, stack)?;
        }
        stack.pop();
    }
    Ok(())
}

fn build_prim(
    mesh_name: &str,
    prim_index: usize,
    prim: &Value,
    materials: &[[f32; 4]],
    reader: &Reader,
    scale: [f32; 3],
) -> Result<Prim, String> {
    let mode = prim.get("mode").and_then(|m| m.as_u64()).unwrap_or(MODE_TRIANGLES);
    if mode != MODE_TRIANGLES {
        return Err(format!(
            "glb mesh {mesh_name:?} primitive {prim_index} uses mode {mode}, only TRIANGLES (4) is supported"
        ));
    }
    if prim.get("targets").is_some() {
        return Err(format!("glb mesh {mesh_name:?} primitive {prim_index} has morph targets, which are not supported"));
    }
    let attrs = prim
        .get("attributes")
        .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} has no attributes"))?;
    let pos_idx = attrs
        .get("POSITION")
        .and_then(|v| v.as_u64())
        .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} has no POSITION attribute"))? as usize;
    let mut positions = reader.floats(pos_idx, 3, "POSITION")?;
    let count = positions.len() / 3;
    if count == 0 {
        return Err(format!("glb mesh {mesh_name:?} primitive {prim_index} has no vertices"));
    }
    if count > MAX_VERTS {
        return Err(format!(
            "glb mesh {mesh_name:?} primitive {prim_index} has {count} vertices, above the {MAX_VERTS} limit"
        ));
    }
    // node scale is baked in here: the engine's draw applies rotation and translation only
    for i in 0..count {
        for a in 0..3 {
            positions[i * 3 + a] *= scale[a];
        }
    }

    let mut normals = match attrs.get("NORMAL").and_then(|v| v.as_u64()) {
        Some(n) => reader.floats(n as usize, 3, "NORMAL")?,
        None => Vec::new(),
    };
    let has_normals = normals.len() >= count * 3;
    if has_normals {
        // inverse-transpose of the baked scale, then renormalise
        for i in 0..count {
            let mut n = [0.0f32; 3];
            for a in 0..3 {
                n[a] = normals[i * 3 + a] / scale[a];
            }
            let n = normalize(n);
            for a in 0..3 {
                normals[i * 3 + a] = n[a];
            }
        }
    }

    let mut indices: Vec<u32> = match prim.get("indices").and_then(|v| v.as_u64()) {
        Some(i) => reader.indices(i as usize, "indices")?,
        None => (0..count as u32).collect(),
    };
    for i in indices.iter() {
        if *i as usize >= count {
            return Err(format!(
                "glb mesh {mesh_name:?} primitive {prim_index} indexes vertex {i} but only {count} exist"
            ));
        }
    }
    if indices.len() % 3 != 0 {
        return Err(format!(
            "glb mesh {mesh_name:?} primitive {prim_index} has {} indices, not a whole number of triangles",
            indices.len()
        ));
    }

    if !has_normals {
        // flat normals: three unique vertices per triangle, so the shading is unambiguous
        let mut nrm: Vec<f32> = Vec::with_capacity(indices.len() * 3);
        let mut idx: Vec<u32> = Vec::with_capacity(indices.len());
        let mut vpos: Vec<f32> = Vec::with_capacity(indices.len() * 3);
        for (t, tri) in indices.chunks(3).enumerate() {
            let p = [
                [positions[tri[0] as usize * 3], positions[tri[0] as usize * 3 + 1], positions[tri[0] as usize * 3 + 2]],
                [positions[tri[1] as usize * 3], positions[tri[1] as usize * 3 + 1], positions[tri[1] as usize * 3 + 2]],
                [positions[tri[2] as usize * 3], positions[tri[2] as usize * 3 + 1], positions[tri[2] as usize * 3 + 2]],
            ];
            let n = face_normal(p);
            for k in 0..3 {
                vpos.extend_from_slice(&p[k]);
                nrm.extend_from_slice(&n);
                idx.push((t * 3 + k) as u32);
            }
        }
        positions = vpos;
        normals = nrm;
        indices = idx;
    }

    let color = prim
        .get("material")
        .and_then(|m| m.as_u64())
        .and_then(|m| materials.get(m as usize).copied())
        .unwrap_or([1.0, 1.0, 1.0, 1.0]);
    Ok(Prim { name: format!("{mesh_name}/{prim_index}"), positions, normals, indices, color })
}

// ---------------------------------------------------------------------------------------------
// transforms
// ---------------------------------------------------------------------------------------------
fn mat_mul(a: &[f32; 16], b: &[f32; 16]) -> [f32; 16] {
    let mut out = [0.0f32; 16];
    for c in 0..4 {
        for r in 0..4 {
            let mut s = 0.0f32;
            for k in 0..4 {
                s += a[k * 4 + r] * b[c * 4 + k];
            }
            out[c * 4 + r] = s;
        }
    }
    out
}

fn node_matrix(node: &Value, idx: usize) -> Result<[f32; 16], String> {
    if let Some(m) = node.get("matrix") {
        let arr = m.as_array().ok_or_else(|| format!("glb node {idx} matrix is not an array"))?;
        if arr.len() != 16 {
            return Err(format!("glb node {idx} matrix has {} entries, expected 16", arr.len()));
        }
        let mut out = [0.0f32; 16];
        for (i, v) in arr.iter().enumerate() {
            out[i] = v.as_f64().ok_or_else(|| format!("glb node {idx} matrix entry {i} is not a number"))? as f32;
        }
        return Ok(out);
    }
    let mut t = [0.0f32; 3];
    let mut q = [0.0f32, 0.0, 0.0, 1.0];
    let mut s = [1.0f32; 3];
    if let Some(v) = node.get("translation") {
        read_n(v, &mut t, "translation", idx)?;
    }
    if let Some(v) = node.get("rotation") {
        let mut q4 = [0.0f32; 4];
        read_n(v, &mut q4, "rotation", idx)?;
        q = q4;
    }
    if let Some(v) = node.get("scale") {
        read_n(v, &mut s, "scale", idx)?;
    }
    let r = quat_rows(q);
    let mut m = [0.0f32; 16];
    for c in 0..3 {
        for row in 0..3 {
            m[c * 4 + row] = r[row][c] * s[c];
        }
    }
    m[12] = t[0];
    m[13] = t[1];
    m[14] = t[2];
    m[15] = 1.0;
    Ok(m)
}

fn read_n<const N: usize>(v: &Value, out: &mut [f32; N], what: &str, idx: usize) -> Result<(), String> {
    let a = v.as_array().ok_or_else(|| format!("glb node {idx} {what} is not an array"))?;
    if a.len() != N {
        return Err(format!("glb node {idx} {what} has {} entries, expected {N}", a.len()));
    }
    for i in 0..N {
        out[i] = a[i].as_f64().ok_or_else(|| format!("glb node {idx} {what}[{i}] is not a number"))? as f32;
    }
    Ok(())
}

/// quaternion (x, y, z, w) -> rotation rows, right-handed
fn quat_rows(q: [f32; 4]) -> [[f32; 3]; 3] {
    let len = (q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]).sqrt();
    let (x, y, z, w) = if len > 1e-8 {
        (q[0] / len, q[1] / len, q[2] / len, q[3] / len)
    } else {
        (0.0, 0.0, 0.0, 1.0)
    };
    [
        [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
        [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
        [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)],
    ]
}

/// column-major affine matrix -> (translation, Ry*Rx*Rz Euler angles, per-axis scale)
fn decompose(m: &[f32; 16]) -> Result<([f32; 3], [f32; 3], [f32; 3]), String> {
    let t = [m[12], m[13], m[14]];
    let c = [[m[0], m[1], m[2]], [m[4], m[5], m[6]], [m[8], m[9], m[10]]];
    let mut s = [0.0f32; 3];
    for i in 0..3 {
        s[i] = (c[i][0] * c[i][0] + c[i][1] * c[i][1] + c[i][2] * c[i][2]).sqrt();
        if !(s[i] > 1e-8) {
            return Err(format!("glb node transform is degenerate (scale axis {i} collapses to zero)"));
        }
    }
    let det = (c[0][0] * (c[1][1] * c[2][2] - c[1][2] * c[2][1])
        - c[1][0] * (c[0][1] * c[2][2] - c[0][2] * c[2][1])
        + c[2][0] * (c[0][1] * c[1][2] - c[0][2] * c[1][1]))
        / (s[0] * s[1] * s[2]);
    if det < 0.0 {
        return Err("glb node transform mirrors (negative determinant), which is not supported".to_string());
    }
    let mut r = [[0.0f32; 3]; 3];
    for row in 0..3 {
        for col in 0..3 {
            r[row][col] = c[col][row] / s[col];
        }
    }
    Ok((t, euler_rows(&r), s))
}

/// inverse of the engine's rot_basis (Ry * Rx * Rz), so m4_model(rot) reproduces this rotation
fn euler_rows(r: &[[f32; 3]; 3]) -> [f32; 3] {
    let cx = (r[1][1] * r[1][1] + r[1][0] * r[1][0]).sqrt();
    let x = (-r[1][2]).clamp(-1.0, 1.0).asin();
    if cx > 1e-6 {
        [x, r[0][2].atan2(r[2][2]), r[1][0].atan2(r[1][1])]
    } else {
        // gimbal lock: fold the roll into zero and solve Y from the first column
        [x, (-r[2][0]).atan2(r[0][0]), 0.0]
    }
}

fn normalize(v: [f32; 3]) -> [f32; 3] {
    let len = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt();
    if len > 1e-8 {
        [v[0] / len, v[1] / len, v[2] / len]
    } else {
        [0.0, 1.0, 0.0]
    }
}

fn face_normal(p: [[f32; 3]; 3]) -> [f32; 3] {
    let e1 = [p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]];
    let e2 = [p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]];
    let n = [
        e1[1] * e2[2] - e1[2] * e2[1],
        e1[2] * e2[0] - e1[0] * e2[2],
        e1[0] * e2[1] - e1[1] * e2[0],
    ];
    normalize(n)
}

// ---------------------------------------------------------------------------------------------
// tests — the container and the loader are pure functions of bytes, so they run without a GPU
// ---------------------------------------------------------------------------------------------
#[cfg(test)]
mod tests {
    use super::*;

    /// Hand-built GLB: header + JSON chunk (space padded) + BIN chunk (zero padded).
    fn glb(json: &str, bin: &[u8]) -> Vec<u8> {
        let mut j = json.as_bytes().to_vec();
        while j.len() % 4 != 0 {
            j.push(b' ');
        }
        let mut b = bin.to_vec();
        while b.len() % 4 != 0 {
            b.push(0);
        }
        let total = 12 + 8 + j.len() + if b.is_empty() { 0 } else { 8 + b.len() };
        let mut out = Vec::with_capacity(total);
        out.extend_from_slice(&MAGIC.to_le_bytes());
        out.extend_from_slice(&2u32.to_le_bytes());
        out.extend_from_slice(&(total as u32).to_le_bytes());
        out.extend_from_slice(&(j.len() as u32).to_le_bytes());
        out.extend_from_slice(&CHUNK_JSON.to_le_bytes());
        out.extend_from_slice(&j);
        if !b.is_empty() {
            out.extend_from_slice(&(b.len() as u32).to_le_bytes());
            out.extend_from_slice(&CHUNK_BIN.to_le_bytes());
            out.extend_from_slice(&b);
        }
        out
    }

    /// one triangle, no indices, no normals, one node rotated 90 degrees about +Y
    fn tri_glb() -> Vec<u8> {
        let mut bin = Vec::new();
        for f in [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        let json = r#"{"asset":{"version":"2.0","generator":"hwaro-test"},
          "scene":0,"scenes":[{"nodes":[0]}],
          "nodes":[{"mesh":0,"rotation":[0,0.7071068,0,0.7071068],"translation":[1,2,3]}],
          "meshes":[{"primitives":[{"attributes":{"POSITION":0},"material":0}]}],
          "materials":[{"pbrMetallicRoughness":{"baseColorFactor":[0.2,0.4,0.6,1]}}],
          "accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"}],
          "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36}],
          "buffers":[{"byteLength":36}]}"#;
        glb(json, &bin)
    }

    #[test]
    fn parses_minimal_triangle() {
        let scene = parse_container(&tri_glb()).expect("parse");
        assert_eq!(scene.prims.len(), 1);
        assert_eq!(scene.nodes.len(), 1);
        let p = &scene.prims[0];
        // flat normals expand one triangle into three unique vertices
        assert_eq!(p.indices, vec![0, 1, 2]);
        assert_eq!(p.positions.len(), 9);
        assert_eq!(p.normals.len(), 9);
        assert!((p.normals[2] - 1.0).abs() < 1e-6, "face normal points at +Z: {:?}", p.normals);
        assert_eq!(p.color, [0.2, 0.4, 0.6, 1.0]);
        let n = &scene.nodes[0];
        assert_eq!(n.pos, [1.0, 2.0, 3.0]);
        assert!((n.rot[1] - std::f32::consts::FRAC_PI_2).abs() < 1e-5, "rot={:?}", n.rot);
        // unit scale: decomposition comes back as 1.0 up to float error
        for (i, s) in n.scale.iter().enumerate() {
            assert!((s - 1.0).abs() < 1e-5, "scale[{i}]={s}");
        }
    }

    #[test]
    fn parses_the_checked_in_asset() {
        let scene = load("assets/Box.glb").expect("Box.glb");
        assert_eq!(scene.prims.len(), 1);
        assert_eq!(scene.nodes.len(), 1);
        let p = &scene.prims[0];
        assert_eq!(p.indices.len(), 36);
        assert_eq!(p.positions.len(), 24 * 3);
        assert_eq!(p.color, [0.8, 0.0, 0.0, 1.0]);
        // the file's root node carries a 4x4 matrix (Z-up -> Y-up), which flattens to -90 deg about X
        let n = &scene.nodes[0];
        assert!((n.rot[0] + std::f32::consts::FRAC_PI_2).abs() < 1e-5, "rot={:?}", n.rot);
        assert_eq!(scene.bytes, 1664);
    }

    #[test]
    fn rejects_unsupported_features() {
        let mut bin = Vec::new();
        for f in [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        let base = |extra: &str| {
            format!(
                r#"{{"asset":{{"version":"2.0"}},"scene":0,"scenes":[{{"nodes":[0]}}],
                "nodes":[{{"mesh":0}}],
                "meshes":[{{"primitives":[{{"attributes":{{"POSITION":0}}}}]}}],
                "accessors":[{{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"}}],
                "bufferViews":[{{"buffer":0,"byteOffset":0,"byteLength":36}}],
                "buffers":[{{"byteLength":36}}]{extra}}}"#
            )
        };
        let tex = parse_container(&glb(&base(r#","textures":[{"source":0}]"#), &bin)).expect_err("textures");
        assert!(tex.contains("textures"), "{tex}");
        let skin = parse_container(&glb(&base(r#","skins":[{"joints":[]}]"#), &bin)).expect_err("skins");
        assert!(skin.contains("skins"), "{skin}");
        let anim = parse_container(&glb(&base(r#","animations":[{"channels":[]}]"#), &bin)).expect_err("anims");
        assert!(anim.contains("animations"), "{anim}");
        let version = {
            let mut b = tri_glb();
            b[4] = 1;
            b
        };
        assert!(parse_container(&version).expect_err("version").contains("version 1"));
        let short = parse_container(&[0u8; 8]).expect_err("short");
        assert!(short.contains("shorter"), "{short}");
    }

    #[test]
    fn refuses_paths_outside_the_root() {
        for bad in ["../stage2/x.glb", "/etc/passwd.glb", "assets/../../x.glb"] {
            let e = resolve(bad).expect_err(bad);
            assert!(e.contains("escapes stage3 root") || e.contains("must be relative"), "{bad}: {e}");
        }
        assert!(resolve("assets/x.stl").expect_err("ext").contains(".glb"));
        assert!(resolve("  ").expect_err("empty").contains("empty"));
        assert!(resolve("assets/Box.glb").is_ok());
    }
}