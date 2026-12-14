// Minimal binary glTF (GLB) reader for stage3 — hand-written container parser, no new crate.
//
// Supported subset (enough to start a scene from a model):
//   * container: 12-byte header + JSON chunk + optional BIN chunk
//   * meshes: POSITION (required), NORMAL (optional -> flat normals), indices u8/u16/u32
//     (absent -> sequential), primitive mode TRIANGLES only
//   * nodes: TRS (translation / rotation quaternion / scale) or a 4x4 'matrix' entry;
//     scene 0 traversal, transforms composed down the tree
//   * material baseColorFactor + baseColorTexture, plus the glTF 2.0 PBR slots
//     (metallicRoughness/normal/occlusion/emissive textures), metallic/roughness/emissive factors,
//     alphaMode/alphaCutoff and doubleSided (embedded PNG/JPEG, TEXCOORD_0, samplers)
// Everything else — external images, skins, morph targets, extensions, sparse accessors,
// external buffers — is rejected with an explicit error. glTF cameras are accepted and ignored.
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

/// Texture wrap mode (glTF sampler enums).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Wrap {
    ClampToEdge,
    MirroredRepeat,
    Repeat,
}

/// 2D filter mode (glTF magFilter / the non-mip base of minFilter).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Filter {
    Nearest,
    Linear,
}

/// glTF minFilter enum, including the mipmap variants that turn on the mip chain.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum MinFilter {
    Nearest,
    Linear,
    NearestMipmapNearest,
    LinearMipmapNearest,
    NearestMipmapLinear,
    LinearMipmapLinear,
}

impl MinFilter {
    pub fn filter(self) -> Filter {
        match self {
            MinFilter::Nearest | MinFilter::NearestMipmapNearest | MinFilter::NearestMipmapLinear => Filter::Nearest,
            MinFilter::Linear | MinFilter::LinearMipmapNearest | MinFilter::LinearMipmapLinear => Filter::Linear,
        }
    }
    /// None when the enum does not sample a mip chain.
    pub fn mipmap_filter(self) -> Option<Filter> {
        match self {
            MinFilter::Nearest | MinFilter::Linear => None,
            MinFilter::NearestMipmapNearest | MinFilter::LinearMipmapNearest => Some(Filter::Nearest),
            MinFilter::NearestMipmapLinear | MinFilter::LinearMipmapLinear => Some(Filter::Linear),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct SamplerSpec {
    pub wrap_u: Wrap,
    pub wrap_v: Wrap,
    pub mag: Filter,
    pub min: MinFilter,
}

impl Default for SamplerSpec {
    fn default() -> Self {
        SamplerSpec { wrap_u: Wrap::Repeat, wrap_v: Wrap::Repeat, mag: Filter::Linear, min: MinFilter::Linear }
    }
}

/// A material's reference to one texture: which embedded image and the sampler to read it with.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TexUse {
    pub image: usize,
    pub sampler: SamplerSpec,
}

/// glTF material alpha mode.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AlphaMode {
    Opaque,
    Mask,
    Blend,
}

#[derive(Clone, Debug)]
pub struct Material {
    pub color: [f32; 4],
    pub base_color: Option<TexUse>,
    pub emissive: [f32; 3],
    pub metallic: f32,
    pub roughness: f32,
    pub metallic_roughness: Option<TexUse>,
    pub normal: Option<TexUse>,
    pub normal_scale: f32,
    pub occlusion: Option<TexUse>,
    pub occlusion_strength: f32,
    pub emissive_tex: Option<TexUse>,
    pub alpha_mode: AlphaMode,
    pub alpha_cutoff: f32,
    pub double_sided: bool,
}

/// One embedded image: its raw bytes are passed on for the engine's PNG decoder.
#[derive(Clone, Debug)]
pub struct Image {
    pub name: String,
    pub mime: String,
    pub bytes: Vec<u8>,
}

/// One drawable primitive: triangle soup in node-local space (node scale already baked in).
#[derive(Clone, Debug)]
pub struct Prim {
    pub name: String,
    pub positions: Vec<f32>,
    pub normals: Vec<f32>,
    pub indices: Vec<u32>,
    pub color: [f32; 4],
    pub uv: Option<Vec<f32>>,
    pub texture: Option<TexUse>,
    pub emissive: [f32; 3],
    pub metallic: f32,
    pub roughness: f32,
    pub metallic_roughness: Option<TexUse>,
    pub normal: Option<TexUse>,
    pub normal_scale: f32,
    pub occlusion: Option<TexUse>,
    pub occlusion_strength: f32,
    pub emissive_tex: Option<TexUse>,
    pub alpha_mode: AlphaMode,
    pub alpha_cutoff: f32,
    pub double_sided: bool,
    /// True when the primitive needs the Stage 7 PBR pipeline. Base-color-only materials keep
    /// the original flat/textured path (doubleSided alone and factor-only metallic/roughness stay
    /// on the old path because the engine already renders double-sided and ignores those factors).
    pub needs_pbr: bool,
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

/// Which node TRS component an animation channel drives.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AnimPath {
    Translation,
    Rotation,
    Scale,
}

impl AnimPath {
    pub fn comps(self) -> usize {
        match self {
            AnimPath::Translation | AnimPath::Scale => 3,
            AnimPath::Rotation => 4,
        }
    }
}

/// glTF sampler interpolation.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Interp {
    Linear,
    Step,
    CubicSpline,
}

#[derive(Clone, Debug)]
pub struct Channel {
    pub node: usize,
    pub path: AnimPath,
    pub sampler: usize,
}

/// One animation sampler: key times (seconds), flattened output values (LINEAR/STEP: one element per
/// key; CUBICSPLINE: in-tangent, value, out-tangent per key) and their vector width.
#[derive(Clone, Debug)]
pub struct Sampler {
    pub times: Vec<f32>,
    pub output: Vec<f32>,
    pub interpolation: Interp,
    pub comps: usize,
}

#[derive(Clone, Debug)]
pub struct Animation {
    pub name: String,
    pub channels: Vec<Channel>,
    pub samplers: Vec<Sampler>,
    pub duration: f32,
}

/// One reachable node in an animated scene: its base local TRS (or matrix) and drawable primitives.
#[derive(Clone, Debug)]
pub struct AnimNode {
    pub gltf: usize,
    pub name: String,
    pub parent: Option<usize>,
    pub translation: [f32; 3],
    pub rotation: [f32; 4],
    pub scale: [f32; 3],
    pub matrix: Option<[f32; 16]>,
    /// (primitive index within the mesh, global Prim index) in glTF order.
    pub prims: Vec<(usize, usize)>,
}

/// Dynamic pose data kept only for files that carry at least one animation.
#[derive(Clone, Debug)]
pub struct AnimData {
    pub nodes: Vec<AnimNode>,
    /// glTF node index -> AnimData.nodes index (None when the node is unreachable from scene 0)
    pub by_gltf: Vec<Option<usize>>,
    pub animations: Vec<Animation>,
    pub duration: f32,
}

#[derive(Clone, Debug)]
pub struct Scene {
    pub file: String,
    pub bytes: u64,
    pub generator: Option<String>,
    pub prims: Vec<Prim>,
    pub nodes: Vec<Inst>,
    pub materials: Vec<Material>,
    pub images: Vec<Image>,
    /// number of entries in the glTF "textures" array (for the model summary log)
    pub texture_count: usize,
    pub animations: Vec<Animation>,
    pub duration: f32,
    /// Some(..) only when the file has animations (dynamic pose mode)
    pub anim: Option<AnimData>,
}

impl Scene {
    pub fn is_animated(&self) -> bool {
        self.anim.is_some()
    }

    /// Sample animation `anim_idx` at `time` seconds (clamped to the first/last key) and return one
    /// Inst per drawable node primitive. Static scenes ignore time and animation and return nodes.
    pub fn pose(&self, anim_idx: usize, time: f32) -> Result<Vec<Inst>, String> {
        match &self.anim {
            None => Ok(self.nodes.clone()),
            Some(data) => data.pose(anim_idx, time),
        }
    }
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
    // glTF cameras are accepted and ignored: scene cameras come from hw.kit.camera.
    for (key, what) in [
        ("skins", "skins"),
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
                "glb uses {what} ({key}), which is not supported (supported: meshes, nodes, glTF 2.0 materials with PBR texture slots, embedded PNG/JPEG images and node TRS animations)"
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
    let samplers = load_samplers(doc)?;
    let images = load_images(doc, &reader)?;
    let textures = load_textures(doc, samplers.len(), images.len())?;
    let materials = load_materials(doc, &textures, &samplers)?;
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

    let animations = load_animations(doc, &reader, &nodes)?;
    let duration = animations.iter().map(|a| a.duration).fold(0.0f32, f32::max);
    let is_animated = !animations.is_empty();

    let mut out = Scene {
        file: String::new(),
        bytes: 0,
        generator,
        prims: Vec::new(),
        nodes: Vec::new(),
        materials: materials.clone(),
        images,
        texture_count: textures.len(),
        animations,
        duration,
        anim: None,
    };
    let mut cache: Vec<(String, usize)> = Vec::new();
    let mut stack: Vec<usize> = Vec::new();
    if !is_animated {
        // static path: unchanged flattening, node scale baked into the vertices
        for r in roots {
            walk(&nodes, &meshes, &materials, &reader, r, IDENTITY, 0, &mut out, &mut cache, &mut stack)?;
        }
    } else {
        // dynamic pose mode: keep the node hierarchy and upload local (unbaked) geometry once
        let mut data = AnimData {
            nodes: Vec::new(),
            by_gltf: vec![None; nodes.len()],
            animations: out.animations.clone(),
            duration,
        };
        for r in roots {
            walk_animated(
                &nodes, &meshes, &materials, &reader, r, None, 0, &mut out, &mut cache, &mut stack, &mut data,
            )?;
        }
        out.anim = Some(data);
        if out.prims.is_empty() {
            return Err("glb scene 0 draws no mesh primitives".to_string());
        }
        for p in out.prims.iter() {
            if p.indices.len() % 3 != 0 {
                return Err(format!("glb primitive {:?} is not a whole number of triangles", p.name));
            }
        }
        // initial node list is animation 0 at t=0; this also rejects non-uniform world scale up front
        out.nodes = out.pose(0, 0.0)?;
        return Ok(out);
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

fn array_field<'a>(doc: &'a Value, key: &str) -> Result<Vec<&'a Value>, String> {
    match doc.get(key) {
        None | Some(Value::Null) => Ok(Vec::new()),
        Some(Value::Array(a)) => Ok(a.iter().collect()),
        Some(_) => Err(format!("glb {key} must be an array")),
    }
}

fn require_u64(v: Option<&Value>, what: &str) -> Result<u64, String> {
    match v {
        Some(Value::Number(n)) => n
            .as_u64()
            .ok_or_else(|| format!("{what} must be a non-negative integer")),
        Some(_) => Err(format!("{what} must be an integer")),
        None => Err(format!("{what} is required")),
    }
}

fn reject_extensions(obj: &Value, what: &str) -> Result<(), String> {
    if obj.get("extensions").is_some() {
        return Err(format!("{what} uses extensions, which are not supported"));
    }
    Ok(())
}

fn parse_wrap(v: Option<&Value>, what: &str) -> Result<Wrap, String> {
    let Some(v) = v else { return Ok(Wrap::Repeat) };
    let n = require_u64(Some(v), what)?;
    match n {
        33071 => Ok(Wrap::ClampToEdge),
        33648 => Ok(Wrap::MirroredRepeat),
        10497 => Ok(Wrap::Repeat),
        other => Err(format!("{what} value {other} is not supported (expected 33071, 33648 or 10497)")),
    }
}

fn parse_mag_filter(v: Option<&Value>, what: &str) -> Result<Filter, String> {
    let Some(v) = v else { return Ok(Filter::Linear) };
    let n = require_u64(Some(v), what)?;
    match n {
        9728 => Ok(Filter::Nearest),
        9729 => Ok(Filter::Linear),
        other => Err(format!("{what} value {other} is not supported (expected 9728 or 9729)")),
    }
}

fn parse_min_filter(v: Option<&Value>, what: &str) -> Result<MinFilter, String> {
    let Some(v) = v else { return Ok(MinFilter::Linear) };
    let n = require_u64(Some(v), what)?;
    match n {
        9728 => Ok(MinFilter::Nearest),
        9729 => Ok(MinFilter::Linear),
        9984 => Ok(MinFilter::NearestMipmapNearest),
        9985 => Ok(MinFilter::LinearMipmapNearest),
        9986 => Ok(MinFilter::NearestMipmapLinear),
        9987 => Ok(MinFilter::LinearMipmapLinear),
        other => Err(format!(
            "{what} value {other} is not supported (expected 9728, 9729, 9984, 9985, 9986 or 9987)"
        )),
    }
}

fn load_samplers(doc: &Value) -> Result<Vec<SamplerSpec>, String> {
    let mut out = Vec::new();
    for (i, s) in array_field(doc, "samplers")?.iter().enumerate() {
        if !s.is_object() {
            return Err(format!("glb sampler {i} must be an object"));
        }
        reject_extensions(s, &format!("glb sampler {i}"))?;
        let wrap_u = parse_wrap(s.get("wrapS"), &format!("glb sampler {i} wrapS"))?;
        let wrap_v = parse_wrap(s.get("wrapT"), &format!("glb sampler {i} wrapT"))?;
        let mag = parse_mag_filter(s.get("magFilter"), &format!("glb sampler {i} magFilter"))?;
        let min = parse_min_filter(s.get("minFilter"), &format!("glb sampler {i} minFilter"))?;
        out.push(SamplerSpec { wrap_u, wrap_v, mag, min });
    }
    Ok(out)
}

fn load_images(doc: &Value, reader: &Reader) -> Result<Vec<Image>, String> {
    let mut out = Vec::new();
    for (i, im) in array_field(doc, "images")?.iter().enumerate() {
        if !im.is_object() {
            return Err(format!("glb image {i} must be an object"));
        }
        reject_extensions(im, &format!("glb image {i}"))?;
        if im.get("uri").is_some() {
            return Err(format!(
                "glb image {i} uses uri, which is not supported (embedded bufferView PNG/JPEG only)"
            ));
        }
        let mime = match im.get("mimeType") {
            Some(Value::String(s)) => s.clone(),
            Some(_) => return Err(format!("glb image {i} mimeType must be a string")),
            None => return Err(format!("glb image {i} has no mimeType (expected image/png or image/jpeg)")),
        };
        if mime != "image/png" && mime != "image/jpeg" {
            return Err(format!(
                "glb image {i} uses mimeType {mime:?}, only embedded PNG (image/png) and JPEG (image/jpeg) are supported"
            ));
        }
        let bv = require_u64(im.get("bufferView"), &format!("glb image {i} bufferView"))? as usize;
        let (data, _stride) = reader.buffer_view(bv).map_err(|e| format!("glb image {i}: {e}"))?;
        let name = im
            .get("name")
            .and_then(|n| n.as_str())
            .map(|n| n.to_string())
            .unwrap_or_else(|| format!("image{i}"));
        out.push(Image { name, mime, bytes: data.to_vec() });
    }
    Ok(out)
}

struct TextureDef {
    source: usize,
    sampler: Option<usize>,
}

fn load_textures(doc: &Value, sampler_count: usize, image_count: usize) -> Result<Vec<TextureDef>, String> {
    let mut out = Vec::new();
    for (i, t) in array_field(doc, "textures")?.iter().enumerate() {
        if !t.is_object() {
            return Err(format!("glb texture {i} must be an object"));
        }
        reject_extensions(t, &format!("glb texture {i}"))?;
        let source = require_u64(t.get("source"), &format!("glb texture {i} source"))? as usize;
        if source >= image_count {
            return Err(format!(
                "glb texture {i} points at image {source}, but the file has only {image_count} image(s)"
            ));
        }
        let sampler = match t.get("sampler") {
            None => None,
            Some(v) => {
                let s = require_u64(Some(v), &format!("glb texture {i} sampler"))? as usize;
                if s >= sampler_count {
                    return Err(format!(
                        "glb texture {i} points at sampler {s}, but the file has only {sampler_count} sampler(s)"
                    ));
                }
                Some(s)
            }
        };
        out.push(TextureDef { source, sampler });
    }
    Ok(out)
}

/// Parse one glTF textureInfo object: index range, sampler validity, texCoord 0 only, no extensions.
fn parse_tex_info(
    v: &Value,
    what: &str,
    textures: &[TextureDef],
    samplers: &[SamplerSpec],
) -> Result<TexUse, String> {
    if !v.is_object() {
        return Err(format!("glb {what} must be an object"));
    }
    reject_extensions(v, &format!("glb {what}"))?;
    if let Some(tc) = v.get("texCoord") {
        let n = require_u64(Some(tc), &format!("glb {what} texCoord"))?;
        if n != 0 {
            return Err(format!(
                "glb {what} texCoord {n} is not supported (only TEXCOORD_0)"
            ));
        }
    }
    let ti = require_u64(v.get("index"), &format!("glb {what} index"))? as usize;
    let tex = textures.get(ti).ok_or_else(|| {
        format!("glb {what} index {ti} is out of range ({} texture(s))", textures.len())
    })?;
    let sampler = match tex.sampler {
        Some(si) => *samplers
            .get(si)
            .ok_or_else(|| format!("glb texture {ti} sampler {si} is out of range"))?,
        None => SamplerSpec::default(),
    };
    Ok(TexUse { image: tex.source, sampler })
}

fn read_unit_number(v: &Value, what: &str) -> Result<f32, String> {
    let n = v
        .as_f64()
        .ok_or_else(|| format!("glb {what} must be a number"))?;
    if !n.is_finite() || !(0.0..=1.0).contains(&n) {
        return Err(format!("glb {what} value {n} is out of range (expected 0..1)"));
    }
    Ok(n as f32)
}

fn load_materials(doc: &Value, textures: &[TextureDef], samplers: &[SamplerSpec]) -> Result<Vec<Material>, String> {
    let mut out = Vec::new();
    for (i, m) in array_field(doc, "materials")?.iter().enumerate() {
        if !m.is_object() {
            return Err(format!("glb material {i} must be an object"));
        }
        reject_extensions(m, &format!("glb material {i}"))?;
        let pbr = m.get("pbrMetallicRoughness");
        if let Some(p) = pbr {
            if !p.is_object() {
                return Err(format!("glb material {i} pbrMetallicRoughness must be an object"));
            }
            reject_extensions(p, &format!("glb material {i} pbrMetallicRoughness"))?;
        }
        let mut emissive = [0.0f32; 3];
        if let Some(ef) = m.get("emissiveFactor") {
            let arr = ef
                .as_array()
                .ok_or_else(|| format!("glb material {i} emissiveFactor must be an array of 3 numbers"))?;
            if arr.len() != 3 {
                return Err(format!("glb material {i} emissiveFactor has {} values, expected 3", arr.len()));
            }
            for (k, v) in arr.iter().enumerate() {
                let n = v.as_f64().ok_or_else(|| {
                    format!("glb material {i} emissiveFactor[{k}] is not a number")
                })?;
                if !n.is_finite() || !(0.0..=1.0).contains(&n) {
                    return Err(format!(
                        "glb material {i} emissiveFactor[{k}] value {n} is out of range (expected 0..1)"
                    ));
                }
                emissive[k] = n as f32;
            }
        }
        let alpha_mode = match m.get("alphaMode") {
            None | Some(Value::Null) => AlphaMode::Opaque,
            Some(am) => match am.as_str() {
                Some("OPAQUE") => AlphaMode::Opaque,
                Some("MASK") => AlphaMode::Mask,
                Some("BLEND") => AlphaMode::Blend,
                Some(other) => {
                    return Err(format!(
                        "glb material {i} uses alphaMode {other:?}, expected OPAQUE, MASK or BLEND"
                    ))
                }
                None => return Err(format!("glb material {i} alphaMode must be a string")),
            },
        };
        let alpha_cutoff = match m.get("alphaCutoff") {
            None | Some(Value::Null) => 0.5,
            Some(v) => {
                let n = v
                    .as_f64()
                    .ok_or_else(|| format!("glb material {i} alphaCutoff must be a number"))?;
                if !n.is_finite() || n < 0.0 {
                    return Err(format!(
                        "glb material {i} alphaCutoff value {n} is out of range (expected a finite number >= 0)"
                    ));
                }
                n as f32
            }
        };
        let double_sided = match m.get("doubleSided") {
            None | Some(Value::Null) => false,
            Some(v) => v
                .as_bool()
                .ok_or_else(|| format!("glb material {i} doubleSided must be a boolean"))?,
        };
        let mut color = [1.0f32, 1.0, 1.0, 1.0];
        if let Some(bf) = pbr.and_then(|p| p.get("baseColorFactor")) {
            let arr = bf
                .as_array()
                .ok_or_else(|| format!("glb material {i} baseColorFactor must be an array of 4 numbers"))?;
            if arr.len() != 4 {
                return Err(format!("glb material {i} baseColorFactor has {} values, expected 4", arr.len()));
            }
            for (k, v) in arr.iter().enumerate() {
                color[k] = v
                    .as_f64()
                    .ok_or_else(|| format!("glb material {i} baseColorFactor[{k}] is not a number"))?
                    as f32;
            }
        }
        let metallic = match pbr.and_then(|p| p.get("metallicFactor")) {
            None | Some(Value::Null) => 1.0,
            Some(v) => read_unit_number(v, &format!("material {i} metallicFactor"))?,
        };
        let roughness = match pbr.and_then(|p| p.get("roughnessFactor")) {
            None | Some(Value::Null) => 1.0,
            Some(v) => read_unit_number(v, &format!("material {i} roughnessFactor"))?,
        };
        let mut base_color = None;
        if let Some(bt) = pbr.and_then(|p| p.get("baseColorTexture")) {
            let tu = parse_tex_info(bt, &format!("material {i} baseColorTexture"), textures, samplers)?;
            base_color = Some(tu);
        }
        let metallic_roughness = match pbr.and_then(|p| p.get("metallicRoughnessTexture")) {
            None | Some(Value::Null) => None,
            Some(t) => Some(parse_tex_info(
                t,
                &format!("material {i} metallicRoughnessTexture"),
                textures,
                samplers,
            )?),
        };
        let mut normal = None;
        let mut normal_scale = 1.0f32;
        if let Some(nt) = m.get("normalTexture") {
            if nt.is_null() {
                // glTF null optional texture => absent
            } else {
                normal = Some(parse_tex_info(nt, &format!("material {i} normalTexture"), textures, samplers)?);
                if let Some(sc) = nt.get("scale") {
                    let n = sc
                        .as_f64()
                        .ok_or_else(|| format!("glb material {i} normalTexture.scale must be a number"))?;
                    if !n.is_finite() {
                        return Err(format!(
                            "glb material {i} normalTexture.scale must be a finite number (got {n})"
                        ));
                    }
                    normal_scale = n as f32;
                }
            }
        }
        let mut occlusion = None;
        let mut occlusion_strength = 1.0f32;
        if let Some(ot) = m.get("occlusionTexture") {
            if !ot.is_null() {
                occlusion = Some(parse_tex_info(ot, &format!("material {i} occlusionTexture"), textures, samplers)?);
                if let Some(st) = ot.get("strength") {
                    let n = st
                        .as_f64()
                        .ok_or_else(|| format!("glb material {i} occlusionTexture.strength must be a number"))?;
                    if !n.is_finite() || !(0.0..=1.0).contains(&n) {
                        return Err(format!(
                            "glb material {i} occlusionTexture.strength value {n} is out of range (expected 0..1)"
                        ));
                    }
                    occlusion_strength = n as f32;
                }
            }
        }
        let emissive_tex = match m.get("emissiveTexture") {
            None | Some(Value::Null) => None,
            Some(t) => Some(parse_tex_info(t, &format!("material {i} emissiveTexture"), textures, samplers)?),
        };
        out.push(Material {
            color,
            base_color,
            emissive,
            metallic,
            roughness,
            metallic_roughness,
            normal,
            normal_scale,
            occlusion,
            occlusion_strength,
            emissive_tex,
            alpha_mode,
            alpha_cutoff,
            double_sided,
        });
    }
    Ok(out)
}

/// End offset of an accessor's strided elements, using checked arithmetic so a hostile
/// byteStride/count can never wrap in release mode and pass the bounds check.
fn accessor_need(off: usize, step: usize, count: usize, elem: usize, what: &str) -> Result<usize, String> {
    if count == 0 {
        return Ok(off);
    }
    step.checked_mul(count - 1)
        .and_then(|v| v.checked_add(off))
        .and_then(|v| v.checked_add(elem))
        .ok_or_else(|| format!("glb {what} byte range overflows"))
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
        let stride = match bv.get("byteStride").and_then(|b| b.as_u64()) {
            Some(s) => Some(
                usize::try_from(s)
                    .map_err(|_| format!("glb bufferView {idx} byteStride {s} is too large for this host"))?,
            ),
            None => None,
        };
        let end = off.checked_add(len).ok_or_else(|| format!("glb bufferView {idx} overflows"))?;
        if end > self.bin.len() {
            return Err(format!("glb bufferView {idx} points past the end of the BIN chunk"));
        }
        Ok((&self.bin[off..end], stride.unwrap_or(0)))
    }

    /// glTF accessor "type" string (SCALAR/VEC2/VEC3/VEC4).
    fn accessor_type(&self, idx: usize, what: &str) -> Result<String, String> {
        let a = self
            .doc
            .get("accessors")
            .and_then(|x| x.as_array())
            .and_then(|x| x.get(idx))
            .ok_or_else(|| format!("glb accessor {idx} ({what}) is missing"))?;
        match a.get("type").and_then(|v| v.as_str()) {
            Some(t) => Ok(t.to_string()),
            None => {
                let (_, ct, count, _) = self.accessor(idx, what)?;
                let _ = (ct, count);
                Err(format!("glb accessor {idx} ({what}) has no type"))
            }
        }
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
        let need = accessor_need(off, step, count, elem, &format!("accessor {idx} ({what})"))?;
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

    /// TEXCOORD_0: VEC2, FLOAT or normalized UNSIGNED_BYTE / UNSIGNED_SHORT, decoded to [u, v] f32.
    fn uvs(&self, idx: usize, what: &str) -> Result<Vec<f32>, String> {
        let a = self
            .doc
            .get("accessors")
            .and_then(|x| x.as_array())
            .and_then(|x| x.get(idx))
            .ok_or_else(|| format!("glb accessor {idx} ({what}) is missing"))?;
        let ty = a.get("type").and_then(|v| v.as_str()).unwrap_or("");
        if ty != "VEC2" {
            return Err(format!("glb accessor {idx} ({what}) has type {ty:?}, expected VEC2"));
        }
        let (bv_idx, ct, count, off) = self.accessor(idx, what)?;
        if count > MAX_VERTS {
            return Err(format!("glb accessor {idx} ({what}) declares {count} elements, above the {MAX_VERTS} limit"));
        }
        match ct {
            COMP_F32 => self.floats(idx, 2, what),
            COMP_U8 | COMP_U16 => {
                let normalized = a.get("normalized").and_then(|v| v.as_bool()).unwrap_or(false);
                if !normalized {
                    return Err(format!(
                        "glb accessor {idx} ({what}) uses integer componentType {ct} without normalized:true"
                    ));
                }
                let width = if ct == COMP_U8 { 1usize } else { 2usize };
                let (data, stride) = self.buffer_view(bv_idx)?;
                let elem = width * 2;
                let step = if stride == 0 { elem } else { stride };
                if step < elem {
                    return Err(format!(
                        "glb accessor {idx} ({what}) byteStride {step} is smaller than one element ({elem})"
                    ));
                }
                let need = accessor_need(off, step, count, elem, &format!("accessor {idx} ({what})"))?;
                if need > data.len() {
                    return Err(format!(
                        "glb accessor {idx} ({what}) needs {need} bytes but its bufferView holds {}",
                        data.len()
                    ));
                }
                let mut out = Vec::with_capacity(count * 2);
                for i in 0..count {
                    let base = off + i * step;
                    for c in 0..2 {
                        let o = base + c * width;
                        let v = if width == 1 {
                            data[o] as f32 / 255.0
                        } else {
                            u16::from_le_bytes([data[o], data[o + 1]]) as f32 / 65535.0
                        };
                        out.push(v);
                    }
                }
                Ok(out)
            }
            other => Err(format!(
                "glb accessor {idx} ({what}) has componentType {other}, expected 5126/5121/5123"
            )),
        }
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
        let need = accessor_need(off, step, count, width, &format!("accessor {idx} ({what})"))?;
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

// ---------------------------------------------------------------------------------------------
// animations (Stage 6 S6-B): parse, sample, compose hierarchy
// ---------------------------------------------------------------------------------------------
fn load_animations(doc: &Value, reader: &Reader, nodes: &[Value]) -> Result<Vec<Animation>, String> {
    let anims = array_field(doc, "animations")?;
    let mut out = Vec::new();
    for (ai, a) in anims.iter().enumerate() {
        if !a.is_object() {
            return Err(format!("glb animation {ai} must be an object"));
        }
        reject_extensions(a, &format!("glb animation {ai}"))?;
        let name = match a.get("name") {
            None | Some(Value::Null) => String::new(),
            Some(Value::String(s)) => s.clone(),
            Some(_) => return Err(format!("glb animation {ai} name must be a string")),
        };
        let mut samplers: Vec<Sampler> = Vec::new();
        for (si, smp) in array_field(a, "samplers")?.iter().enumerate() {
            if !smp.is_object() {
                return Err(format!("glb animation {ai} sampler {si} must be an object"));
            }
            let what = format!("animation {ai} sampler {si}");
            let in_idx = require_u64(smp.get("input"), &format!("glb {what} input"))? as usize;
            let out_idx = require_u64(smp.get("output"), &format!("glb {what} output"))? as usize;
            let in_ty = reader.accessor_type(in_idx, &format!("{what} input"))?;
            if in_ty != "SCALAR" {
                return Err(format!("glb {what} input accessor {in_idx} has type {in_ty:?}, expected SCALAR"));
            }
            let times = reader.floats(in_idx, 1, &format!("{what} input"))?;
            if times.is_empty() {
                return Err(format!("glb {what} input has count 0, expected at least 1 key"));
            }
            for k in 0..times.len() {
                if !times[k].is_finite() {
                    return Err(format!("glb {what} input key {k} is not a finite time"));
                }
                if k > 0 && times[k] < times[k - 1] {
                    return Err(format!(
                        "glb {what} input times must be non-decreasing (key {k}: {} < {})",
                        times[k],
                        times[k - 1]
                    ));
                }
            }
            let interpolation = match smp.get("interpolation") {
                None | Some(Value::Null) => Interp::Linear,
                Some(Value::String(s)) => match s.as_str() {
                    "LINEAR" => Interp::Linear,
                    "STEP" => Interp::Step,
                    "CUBICSPLINE" => Interp::CubicSpline,
                    other => {
                        return Err(format!(
                            "glb {what} uses unknown interpolation {other:?} (expected LINEAR, STEP or CUBICSPLINE)"
                        ))
                    }
                },
                Some(_) => return Err(format!("glb {what} interpolation must be a string")),
            };
            let out_ty = reader.accessor_type(out_idx, &format!("{what} output"))?;
            let comps = match out_ty.as_str() {
                "VEC3" => 3usize,
                "VEC4" => 4usize,
                other => {
                    return Err(format!(
                        "glb {what} output accessor {out_idx} has type {other:?}, expected VEC3 or VEC4"
                    ))
                }
            };
            let output = reader.floats(out_idx, comps, &format!("{what} output"))?;
            let keys = times.len();
            let want_elems = match interpolation {
                Interp::CubicSpline => 3 * keys,
                Interp::Linear | Interp::Step => keys,
            };
            if output.len() != want_elems * comps {
                return Err(format!(
                    "glb {what} output has count {}, expected {} for {} key(s) ({:?})",
                    output.len() / comps.max(1),
                    want_elems,
                    keys,
                    interpolation
                ));
            }
            samplers.push(Sampler { times, output, interpolation, comps });
        }
        let mut channels: Vec<Channel> = Vec::new();
        let mut seen: Vec<(usize, AnimPath)> = Vec::new();
        for (ci, ch) in array_field(a, "channels")?.iter().enumerate() {
            if !ch.is_object() {
                return Err(format!("glb animation {ai} channel {ci} must be an object"));
            }
            reject_extensions(ch, &format!("glb animation {ai} channel {ci}"))?;
            let si = require_u64(ch.get("sampler"), &format!("glb animation {ai} channel {ci} sampler"))? as usize;
            let target = ch
                .get("target")
                .ok_or_else(|| format!("glb animation {ai} channel {ci} has no target"))?;
            if !target.is_object() {
                return Err(format!("glb animation {ai} channel {ci} target must be an object"));
            }
            reject_extensions(target, &format!("glb animation {ai} channel {ci} target"))?;
            let node = require_u64(target.get("node"), &format!("glb animation {ai} channel {ci} target node"))?
                as usize;
            if node >= nodes.len() {
                return Err(format!(
                    "glb animation {ai} channel {ci} target node {node} is out of range ({} node(s))",
                    nodes.len()
                ));
            }
            let path = match target.get("path") {
                Some(Value::String(p)) => match p.as_str() {
                    "translation" => AnimPath::Translation,
                    "rotation" => AnimPath::Rotation,
                    "scale" => AnimPath::Scale,
                    other => {
                        return Err(format!(
                            "glb animation {ai} channel {ci} target path {other:?} is not supported (weights/morph targets are rejected; use translation, rotation or scale)"
                        ))
                    }
                },
                Some(_) => return Err(format!("glb animation {ai} channel {ci} target path must be a string")),
                None => return Err(format!("glb animation {ai} channel {ci} target path is required")),
            };
            if nodes[node].get("matrix").is_some() {
                return Err(format!(
                    "glb animation {ai} channel {ci} targets node {node}, which uses matrix; animated nodes require TRS"
                ));
            }
            if seen.contains(&(node, path)) {
                return Err(format!(
                    "glb animation {ai} has duplicate channel for node {node} path {:?}",
                    path
                ));
            }
            if si >= samplers.len() {
                return Err(format!(
                    "glb animation {ai} channel {ci} sampler {si} is out of range ({} sampler(s))",
                    samplers.len()
                ));
            }
            let comps = samplers[si].comps;
            if comps != path.comps() {
                return Err(format!(
                    "glb animation {ai} channel {ci} path {:?} needs VEC{} output but sampler {si} is VEC{comps}",
                    path,
                    path.comps()
                ));
            }
            seen.push((node, path));
            channels.push(Channel { node, path, sampler: si });
        }
        let duration = samplers
            .iter()
            .filter_map(|s| s.times.last().copied())
            .fold(0.0f32, f32::max);
        out.push(Animation { name, channels, samplers, duration });
    }
    Ok(out)
}

fn normalize_generic<const C: usize>(mut v: [f32; C]) -> [f32; C] {
    let mut s = 0.0f32;
    for c in 0..C {
        s += v[c] * v[c];
    }
    let len = s.sqrt();
    if len > 1e-8 {
        for c in 0..C {
            v[c] /= len;
        }
    } else {
        for c in 0..C {
            v[c] = 0.0;
        }
        if C == 4 {
            v[C - 1] = 1.0;
        }
    }
    v
}

fn lerp_generic<const C: usize>(a: [f32; C], b: [f32; C], u: f32) -> [f32; C] {
    let mut o = [0.0f32; C];
    for c in 0..C {
        o[c] = a[c] + (b[c] - a[c]) * u;
    }
    o
}

fn slerp_generic<const C: usize>(a: [f32; C], b: [f32; C], u: f32) -> [f32; C] {
    let a = normalize_generic(a);
    let mut b = normalize_generic(b);
    let mut dot = 0.0f32;
    for c in 0..C {
        dot += a[c] * b[c];
    }
    if dot < 0.0 {
        for c in 0..C {
            b[c] = -b[c];
        }
        dot = -dot;
    }
    if dot > 0.9995 {
        return normalize_generic(lerp_generic(a, b, u));
    }
    let theta = dot.clamp(-1.0, 1.0).acos();
    let sin_t = theta.sin();
    if sin_t.abs() < 1e-8 {
        return a;
    }
    let wa = ((1.0 - u) * theta).sin() / sin_t;
    let wb = (u * theta).sin() / sin_t;
    let mut o = [0.0f32; C];
    for c in 0..C {
        o[c] = a[c] * wa + b[c] * wb;
    }
    normalize_generic(o)
}

fn sample_key<const C: usize>(out: &[f32], interp: Interp, k: usize) -> [f32; C] {
    let base = match interp {
        Interp::CubicSpline => k * 3 * C + C,
        Interp::Linear | Interp::Step => k * C,
    };
    let mut v = [0.0f32; C];
    for c in 0..C {
        v[c] = out.get(base + c).copied().unwrap_or(0.0);
    }
    v
}

fn finish_sample<const C: usize>(v: [f32; C], rotation: bool) -> [f32; C] {
    if rotation {
        normalize_generic(v)
    } else {
        v
    }
}

fn eval_generic<const C: usize>(
    t: f32,
    times: &[f32],
    out: &[f32],
    interp: Interp,
    rotation: bool,
) -> [f32; C] {
    let n = times.len();
    if n == 0 {
        let mut v = [0.0f32; C];
        if rotation && C == 4 {
            v[C - 1] = 1.0;
        }
        return v;
    }
    if t < times[0] {
        return finish_sample(sample_key::<C>(out, interp, 0), rotation);
    }
    if t >= times[n - 1] {
        return finish_sample(sample_key::<C>(out, interp, n - 1), rotation);
    }
    // largest i with times[i] <= t < times[i+1]
    let mut i = 0usize;
    while i + 1 < n && times[i + 1] <= t {
        i += 1;
    }
    if i >= n - 1 {
        return finish_sample(sample_key::<C>(out, interp, n - 1), rotation);
    }
    let dt = times[i + 1] - times[i];
    let u = if dt > 0.0 { (t - times[i]) / dt } else { 0.0 };
    match interp {
        Interp::Step => finish_sample(sample_key::<C>(out, interp, i), rotation),
        Interp::Linear => {
            let a = sample_key::<C>(out, interp, i);
            let b = sample_key::<C>(out, interp, i + 1);
            let v = if rotation {
                slerp_generic(a, b, u)
            } else {
                lerp_generic(a, b, u)
            };
            finish_sample(v, rotation)
        }
        Interp::CubicSpline => {
            let u2 = u * u;
            let u3 = u2 * u;
            let h00 = 2.0 * u3 - 3.0 * u2 + 1.0;
            let h10 = u3 - 2.0 * u2 + u;
            let h01 = -2.0 * u3 + 3.0 * u2;
            let h11 = u3 - u2;
            let b0 = i * 3 * C;
            let b1 = (i + 1) * 3 * C;
            let mut v = [0.0f32; C];
            for c in 0..C {
                // layout per key: in-tangent, value, out-tangent
                let v0 = out.get(b0 + C + c).copied().unwrap_or(0.0);
                let out_t0 = out.get(b0 + 2 * C + c).copied().unwrap_or(0.0);
                let v1 = out.get(b1 + C + c).copied().unwrap_or(0.0);
                let in_t1 = out.get(b1 + c).copied().unwrap_or(0.0);
                v[c] = h00 * v0 + h10 * dt * out_t0 + h01 * v1 + h11 * dt * in_t1;
            }
            finish_sample(v, rotation)
        }
    }
}

/// Linear interpolation of two vec3 values.
pub fn lerp3(a: [f32; 3], b: [f32; 3], u: f32) -> [f32; 3] {
    lerp_generic(a, b, u)
}

/// Shortest-path slerp of two quaternions (x, y, z, w): flips the sign when dot < 0 and normalises.
pub fn slerp(a: [f32; 4], b: [f32; 4], u: f32) -> [f32; 4] {
    slerp_generic(a, b, u)
}

/// Evaluate a VEC3 channel (translation/scale) at time t. Times before the first key clamp to the
/// first value, times at/after the last key clamp to the last value.
pub fn eval_vec3(t: f32, times: &[f32], out: &[f32], interp: Interp) -> [f32; 3] {
    eval_generic::<3>(t, times, out, interp, false)
}

/// Evaluate a VEC4 rotation channel at time t (LINEAR/STEP/CUBICSPLINE, normalised).
pub fn eval_quat(t: f32, times: &[f32], out: &[f32], interp: Interp) -> [f32; 4] {
    eval_generic::<4>(t, times, out, interp, true)
}

fn trs_matrix(t: [f32; 3], q: [f32; 4], s: [f32; 3]) -> [f32; 16] {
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
    m
}

fn node_local(node: &Value, idx: usize) -> Result<(Option<[f32; 16]>, [f32; 3], [f32; 4], [f32; 3]), String> {
    if let Some(m) = node.get("matrix") {
        let arr = m.as_array().ok_or_else(|| format!("glb node {idx} matrix is not an array"))?;
        if arr.len() != 16 {
            return Err(format!("glb node {idx} matrix has {} entries, expected 16", arr.len()));
        }
        let mut out = [0.0f32; 16];
        for (i, v) in arr.iter().enumerate() {
            out[i] = v.as_f64().ok_or_else(|| format!("glb node {idx} matrix entry {i} is not a number"))? as f32;
        }
        return Ok((Some(out), [0.0; 3], [0.0, 0.0, 0.0, 1.0], [1.0; 3]));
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
    Ok((None, t, q, s))
}

impl AnimData {
    pub fn pose(&self, anim_idx: usize, time: f32) -> Result<Vec<Inst>, String> {
        if anim_idx >= self.animations.len() {
            return Err(format!(
                "glb animation index {anim_idx} is out of range ({} animation(s))",
                self.animations.len()
            ));
        }
        let anim = &self.animations[anim_idx];
        let mut ts: Vec<[f32; 3]> = self.nodes.iter().map(|n| n.translation).collect();
        let mut rs: Vec<[f32; 4]> = self.nodes.iter().map(|n| n.rotation).collect();
        let mut ss: Vec<[f32; 3]> = self.nodes.iter().map(|n| n.scale).collect();
        for ch in anim.channels.iter() {
            let Some(ni) = self.by_gltf.get(ch.node).copied().flatten() else {
                continue;
            };
            let smp = &anim.samplers[ch.sampler];
            match ch.path {
                AnimPath::Translation => {
                    ts[ni] = eval_vec3(time, &smp.times, &smp.output, smp.interpolation)
                }
                AnimPath::Rotation => {
                    rs[ni] = eval_quat(time, &smp.times, &smp.output, smp.interpolation)
                }
                AnimPath::Scale => ss[ni] = eval_vec3(time, &smp.times, &smp.output, smp.interpolation),
            }
        }
        let mut worlds: Vec<[f32; 16]> = Vec::with_capacity(self.nodes.len());
        for (ni, node) in self.nodes.iter().enumerate() {
            let local = match node.matrix {
                Some(m) => m,
                None => trs_matrix(ts[ni], rs[ni], ss[ni]),
            };
            let world = match node.parent {
                Some(p) => mat_mul(&worlds[p], &local),
                None => local,
            };
            worlds.push(world);
        }
        let mut out = Vec::new();
        for (ni, node) in self.nodes.iter().enumerate() {
            if node.prims.is_empty() {
                continue;
            }
            let (pos, rot, s) = decompose(&worlds[ni]).map_err(|e| {
                format!("glb node {:?} world scale is invalid: uniform world scale required ({e})", node.name)
            })?;
            let s0 = s[0];
            let tol = 1e-4 * s0.max(1.0);
            let ok_uniform = s.iter().all(|v| v.is_finite() && *v > 0.0 && (*v - s0).abs() <= tol);
            if !ok_uniform {
                return Err(format!(
                    "glb node {:?} world scale ({}, {}, {}) is not a uniform world scale (non-uniform, zero or mirrored scale is not supported)",
                    node.name, s[0], s[1], s[2]
                ));
            }
            for (pi, prim_idx) in node.prims.iter() {
                out.push(Inst {
                    name: format!("{}/{}", node.name, pi),
                    prim: *prim_idx,
                    pos,
                    rot,
                    scale: s,
                });
            }
        }
        Ok(out)
    }
}

#[allow(clippy::too_many_arguments)]
fn walk_animated(
    nodes: &[Value],
    meshes: &[Value],
    materials: &[Material],
    reader: &Reader,
    idx: usize,
    parent: Option<usize>,
    depth: usize,
    out: &mut Scene,
    cache: &mut Vec<(String, usize)>,
    stack: &mut Vec<usize>,
    data: &mut AnimData,
) -> Result<(), String> {
    if depth > MAX_DEPTH {
        return Err(format!("glb node tree is deeper than {MAX_DEPTH} levels (possible cycle)"));
    }
    if stack.contains(&idx) {
        return Err(format!("glb node {idx} appears twice in its own ancestor chain"));
    }
    let node = nodes.get(idx).ok_or_else(|| format!("glb node index {idx} is out of range"))?;
    let (matrix, translation, rotation, scale) = node_local(node, idx)?;
    let name = node
        .get("name")
        .and_then(|n| n.as_str())
        .map(|n| n.to_string())
        .unwrap_or_else(|| format!("node{idx}"));
    let mut node_prims: Vec<(usize, usize)> = Vec::new();
    if let Some(mi) = node.get("mesh").and_then(|m| m.as_u64()) {
        let mesh = meshes
            .get(mi as usize)
            .ok_or_else(|| format!("glb node {idx} points at mesh {mi}, which does not exist"))?;
        let prims = mesh
            .get("primitives")
            .and_then(|p| p.as_array())
            .ok_or_else(|| format!("glb mesh {mi} has no primitives"))?;
        let mesh_name = mesh.get("name").and_then(|n| n.as_str()).unwrap_or("mesh").to_string();
        for (pi, prim) in prims.iter().enumerate() {
            let key = format!("{mi}:{pi}");
            let prim_idx = match cache.iter().find(|(k, _)| *k == key) {
                Some((_, i)) => *i,
                None => {
                    // local geometry: node scale is NOT baked in animated mode
                    let built = build_prim(&mesh_name, pi, prim, materials, reader, [1.0, 1.0, 1.0])?;
                    out.prims.push(built);
                    let i = out.prims.len() - 1;
                    cache.push((key, i));
                    i
                }
            };
            node_prims.push((pi, prim_idx));
        }
    }
    let ni = data.nodes.len();
    data.nodes.push(AnimNode {
        gltf: idx,
        name: name.clone(),
        parent,
        translation,
        rotation,
        scale,
        matrix,
        prims: node_prims,
    });
    if idx < data.by_gltf.len() {
        data.by_gltf[idx] = Some(ni);
    }
    if let Some(children) = node.get("children").and_then(|c| c.as_array()) {
        stack.push(idx);
        for c in children {
            let ci = c.as_u64().ok_or_else(|| format!("glb node {idx} has a non-integer child index"))? as usize;
            walk_animated(
                nodes,
                meshes,
                materials,
                reader,
                ci,
                Some(ni),
                depth + 1,
                out,
                cache,
                stack,
                data,
            )?;
        }
        stack.pop();
    }
    Ok(())
}

#[allow(clippy::too_many_arguments)]
fn walk(
    nodes: &[Value],
    meshes: &[Value],
    materials: &[Material],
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
    materials: &[Material],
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
    let mut uv: Option<Vec<f32>> = match attrs.get("TEXCOORD_0") {
        Some(v) => {
            let ui = v
                .as_u64()
                .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} TEXCOORD_0 is not an integer accessor"))?
                as usize;
            let u = reader.uvs(ui, "TEXCOORD_0")?;
            if u.len() != count * 2 {
                return Err(format!(
                    "glb mesh {mesh_name:?} primitive {prim_index} TEXCOORD_0 has {} coordinates, expected {} (one per vertex)",
                    u.len(),
                    count * 2
                ));
            }
            Some(u)
        }
        None => None,
    };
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
        let mut vuv: Option<Vec<f32>> =
            uv.as_ref().map(|_| Vec::with_capacity(indices.len() * 2));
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
                if let (Some(src), Some(dst)) = (uv.as_ref(), vuv.as_mut()) {
                    let vi = tri[k] as usize;
                    dst.push(src[vi * 2]);
                    dst.push(src[vi * 2 + 1]);
                }
                idx.push((t * 3 + k) as u32);
            }
        }
        positions = vpos;
        normals = nrm;
        indices = idx;
        if let Some(v) = vuv {
            uv = Some(v);
        }
    }

    let mat = prim
        .get("material")
        .and_then(|m| m.as_u64())
        .and_then(|m| materials.get(m as usize));
    let color = mat.map(|m| m.color).unwrap_or([1.0, 1.0, 1.0, 1.0]);
    let texture = mat.and_then(|m| m.base_color.clone());
    let emissive = mat.map(|m| m.emissive).unwrap_or([0.0; 3]);
    let metallic = mat.map(|m| m.metallic).unwrap_or(1.0);
    let roughness = mat.map(|m| m.roughness).unwrap_or(1.0);
    let metallic_roughness = mat.and_then(|m| m.metallic_roughness.clone());
    let normal = mat.and_then(|m| m.normal.clone());
    let normal_scale = mat.map(|m| m.normal_scale).unwrap_or(1.0);
    let occlusion = mat.and_then(|m| m.occlusion.clone());
    let occlusion_strength = mat.map(|m| m.occlusion_strength).unwrap_or(1.0);
    let emissive_tex = mat.and_then(|m| m.emissive_tex.clone());
    let alpha_mode = mat.map(|m| m.alpha_mode).unwrap_or(AlphaMode::Opaque);
    let alpha_cutoff = mat.map(|m| m.alpha_cutoff).unwrap_or(0.5);
    let double_sided = mat.map(|m| m.double_sided).unwrap_or(false);
    let slots: [(&str, bool); 5] = [
        ("baseColorTexture", texture.is_some()),
        ("metallicRoughnessTexture", metallic_roughness.is_some()),
        ("normalTexture", normal.is_some()),
        ("occlusionTexture", occlusion.is_some()),
        ("emissiveTexture", emissive_tex.is_some()),
    ];
    if uv.is_none() {
        for (slot, used) in slots {
            if used {
                return Err(format!(
                    "glb mesh {mesh_name:?} primitive {prim_index} uses {slot} but has no TEXCOORD_0"
                ));
            }
        }
    }
    let needs_pbr = metallic_roughness.is_some()
        || normal.is_some()
        || occlusion.is_some()
        || emissive_tex.is_some()
        || emissive != [0.0, 0.0, 0.0]
        || alpha_mode != AlphaMode::Opaque;
    if needs_pbr && uv.is_none() {
        // PBR path always binds a UV buffer; when the material only carries factors or alphaMode
        // (no texture slot), fill zero UVs for the final expanded vertex count.
        let vcount = positions.len() / 3;
        uv = Some(vec![0.0f32; vcount * 2]);
    }
    Ok(Prim {
        name: format!("{mesh_name}/{prim_index}"),
        positions,
        normals,
        indices,
        color,
        uv,
        texture,
        emissive,
        metallic,
        roughness,
        metallic_roughness,
        normal,
        normal_scale,
        occlusion,
        occlusion_strength,
        emissive_tex,
        alpha_mode,
        alpha_cutoff,
        double_sided,
        needs_pbr,
    })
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

    /// Minimal textured triangle: POSITION f32, TEXCOORD_0 f32, embedded "PNGDATA" image.
    fn tex_glb_full(material: &str, attrs: &str, texture: &str, image: &str, sampler: &str) -> Vec<u8> {
        let mut bin = Vec::new();
        for f in [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        for f in [0.0f32, 0.0, 1.0, 0.0, 0.5, 1.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        bin.extend_from_slice(b"PNGDATA!");
        let json = format!(
            r#"{{"asset":{{"version":"2.0"}},"scene":0,"scenes":[{{"nodes":[0]}}],
            "nodes":[{{"mesh":0}}],
            "meshes":[{{"primitives":[{{"attributes":{attrs},"material":0}}]}}],
            "materials":[{material}],
            "textures":[{texture}],
            "images":[{image}],
            "samplers":[{sampler}],
            "accessors":[{{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"}},
                         {{"bufferView":1,"componentType":5126,"count":3,"type":"VEC2"}}],
            "bufferViews":[{{"buffer":0,"byteOffset":0,"byteLength":36}},
                           {{"buffer":0,"byteOffset":36,"byteLength":24}},
                           {{"buffer":0,"byteOffset":60,"byteLength":8}}],
            "buffers":[{{"byteLength":68}}]}}"#
        );
        glb(&json, &bin)
    }

    fn tex_glb_with(material_pbr: &str, attrs: &str, tex_extra: &str, image: &str, sampler: &str) -> Vec<u8> {
        let mat = format!(r#"{{"pbrMetallicRoughness":{material_pbr}}}"#);
        let tex = format!(r#"{{"source":0{tex_extra}}}"#);
        tex_glb_full(&mat, attrs, &tex, image, sampler)
    }

    fn tex_glb() -> Vec<u8> {
        tex_glb_with(
            r#"{"baseColorTexture":{"index":0},"baseColorFactor":[0.5,1,0.5,1]}"#,
            r#"{"POSITION":0,"TEXCOORD_0":1}"#,
            r#","sampler":0"#,
            r#"{"bufferView":2,"mimeType":"image/png","name":"q"}"#,
            r#"{"wrapS":33071,"wrapT":33648,"magFilter":9728,"minFilter":9987}"#,
        )
    }

    #[test]
    fn parses_embedded_png_texture_and_sampler() {
        let scene = parse_container(&tex_glb()).expect("parse textured");
        assert_eq!(scene.images.len(), 1);
        assert_eq!(scene.texture_count, 1);
        assert_eq!(scene.images[0].mime, "image/png");
        assert_eq!(scene.images[0].bytes, b"PNGDATA!");
        assert_eq!(scene.images[0].name, "q");
        let p = &scene.prims[0];
        assert_eq!(p.color, [0.5, 1.0, 0.5, 1.0]);
        assert_eq!(p.uv, Some(vec![0.0, 0.0, 1.0, 0.0, 0.5, 1.0]));
        assert_eq!(
            p.texture,
            Some(TexUse {
                image: 0,
                sampler: SamplerSpec {
                    wrap_u: Wrap::ClampToEdge,
                    wrap_v: Wrap::MirroredRepeat,
                    mag: Filter::Nearest,
                    min: MinFilter::LinearMipmapLinear,
                },
            })
        );
        assert!(MinFilter::LinearMipmapLinear.mipmap_filter() == Some(Filter::Linear));
        assert!(MinFilter::NearestMipmapLinear.mipmap_filter() == Some(Filter::Linear));
        assert!(MinFilter::LinearMipmapNearest.mipmap_filter() == Some(Filter::Nearest));
        assert!(MinFilter::Nearest.mipmap_filter().is_none());
        assert!(MinFilter::Nearest.filter() == Filter::Nearest);
    }

    #[test]
    fn default_sampler_and_mip_enum_mapping() {
        let b = tex_glb_with(
            r#"{"baseColorTexture":{"index":0}}"#,
            r#"{"POSITION":0,"TEXCOORD_0":1}"#,
            "",
            r#"{"bufferView":2,"mimeType":"image/png"}"#,
            "",
        );
        let scene = parse_container(&b).expect("parse default sampler");
        let s = scene.prims[0].texture.as_ref().unwrap().sampler;
        assert_eq!(s, SamplerSpec::default());
        assert_eq!(s.wrap_u, Wrap::Repeat);
        assert_eq!(s.mag, Filter::Linear);
        assert_eq!(s.min, MinFilter::Linear);
        let mut cases = [
            (9728u64, Filter::Nearest, None),
            (9729, Filter::Linear, None),
            (9984, Filter::Nearest, Some(Filter::Nearest)),
            (9985, Filter::Linear, Some(Filter::Nearest)),
            (9986, Filter::Nearest, Some(Filter::Linear)),
            (9987, Filter::Linear, Some(Filter::Linear)),
        ];
        for (code, filt, mip) in cases.iter_mut() {
            let b = tex_glb_with(
                r#"{"baseColorTexture":{"index":0}}"#,
                r#"{"POSITION":0,"TEXCOORD_0":1}"#,
                r#","sampler":0"#,
                r#"{"bufferView":2,"mimeType":"image/png"}"#,
                &format!(r#"{{"minFilter":{code}}}"#),
            );
            let scene = parse_container(&b).expect("parse minFilter");
            let s = scene.prims[0].texture.as_ref().unwrap().sampler;
            assert_eq!(s.min.filter(), *filt, "minFilter {code}");
            assert_eq!(s.min.mipmap_filter(), *mip, "minFilter {code}");
        }
        // wrapS/wrapT independent, mirrored repeat and repeat
        let b = tex_glb_with(
            r#"{"baseColorTexture":{"index":0}}"#,
            r#"{"POSITION":0,"TEXCOORD_0":1}"#,
            r#","sampler":0"#,
            r#"{"bufferView":2,"mimeType":"image/png"}"#,
            r#"{"wrapS":10497,"wrapT":33648,"magFilter":9728,"minFilter":9729}"#,
        );
        let scene = parse_container(&b).expect("parse wrap");
        let s = scene.prims[0].texture.as_ref().unwrap().sampler;
        assert_eq!(s.wrap_u, Wrap::Repeat);
        assert_eq!(s.wrap_v, Wrap::MirroredRepeat);
    }

    #[test]
    fn decodes_normalized_u8_and_u16_uv() {
        // 3 vertices, VEC2, u8 and u16 normalized, packed in BIN after positions.
        for (ct, vals, denom) in [
            (5121u32, vec![0u32, 255, 128, 64, 255, 128], 255.0f32),
            (5123u32, vec![0u32, 65535, 32768, 16384, 65535, 32768], 65535.0f32),
        ] {
            let mut bin = Vec::new();
            for f in [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0] {
                bin.extend_from_slice(&f.to_le_bytes());
            }
            let width = if ct == 5121 { 1usize } else { 2 };
            let uv_off = bin.len();
            for v in vals.iter() {
                if width == 1 {
                    bin.push(*v as u8);
                } else {
                    bin.extend_from_slice(&(*v as u16).to_le_bytes());
                }
            }
            let uv_len = vals.len() * width;
            let img_off = bin.len();
            bin.extend_from_slice(b"PNGDATA!");
            let json = format!(
                r#"{{"asset":{{"version":"2.0"}},"scene":0,"scenes":[{{"nodes":[0]}}],
                "nodes":[{{"mesh":0}}],
                "meshes":[{{"primitives":[{{"attributes":{{"POSITION":0,"TEXCOORD_0":1}},"material":0}}]}}],
                "materials":[{{"pbrMetallicRoughness":{{"baseColorTexture":{{"index":0}}}}}}],
                "textures":[{{"source":0}}],
                "images":[{{"bufferView":2,"mimeType":"image/png"}}],
                "accessors":[{{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"}},
                             {{"bufferView":1,"componentType":{ct},"normalized":true,"count":3,"type":"VEC2"}}],
                "bufferViews":[{{"buffer":0,"byteOffset":0,"byteLength":36}},
                               {{"buffer":0,"byteOffset":{uv_off},"byteLength":{uv_len}}},
                               {{"buffer":0,"byteOffset":{img_off},"byteLength":8}}],
                "buffers":[{{"byteLength":{}}}]}}"#,
                bin.len()
            );
            let scene = parse_container(&glb(&json, &bin)).expect("parse normalized uv");
            let uv = scene.prims[0].uv.as_ref().expect("uv");
            assert_eq!(uv.len(), vals.len());
            for (k, v) in vals.iter().enumerate() {
                let want = *v as f32 / denom;
                assert!((uv[k] - want).abs() < 1e-5, "ct {ct} uv[{k}]={} want {want}", uv[k]);
            }
        }
        // unnormalized integer uv is rejected
        let mut bin = Vec::new();
        for f in [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        bin.extend_from_slice(&[0u8; 6]);
        bin.extend_from_slice(&[0u8; 4]);
        let json = r#"{"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],
            "nodes":[{"mesh":0}],
            "meshes":[{"primitives":[{"attributes":{"POSITION":0,"TEXCOORD_0":1}}]}],
            "accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"},
                         {"bufferView":1,"componentType":5121,"count":3,"type":"VEC2"}],
            "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36},
                           {"buffer":0,"byteOffset":36,"byteLength":6}],
            "buffers":[{"byteLength":42}]}"#;
        let err = parse_container(&glb(json, &bin)).expect_err("unnormalized");
        assert!(err.contains("normalized"), "{err}");
    }

    #[test]
    fn rejects_unsupported_features() {
        let mut bin = Vec::new();
        for f in [0.0f32, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0] {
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
        let skin = parse_container(&glb(&base(r#","skins":[{"joints":[]}]"#), &bin)).expect_err("skins");
        assert!(skin.contains("skins"), "{skin}");
        let anim = parse_container(&glb(
            &base(r#","animations":[{"channels":[{"sampler":0,"target":{"node":0,"path":"weights"}}],"samplers":[]}]"#),
            &bin,
        ))
        .expect_err("anims");
        assert!(anim.contains("weights"), "{anim}");
        // cameras are accepted and ignored (scene camera comes from hw.kit.camera)
        let cam = parse_container(&glb(&base(r#","cameras":[{"type":"perspective","perspective":{"yfov":0.5,"znear":0.1,"zfar":100}}]"#), &bin))
            .expect("cameras accepted");
        assert_eq!(cam.prims.len(), 1);
        let cam_empty = parse_container(&glb(&base(r#","cameras":[]"#), &bin)).expect("empty cameras accepted");
        assert_eq!(cam_empty.prims.len(), 1);
        let ext = parse_container(&glb(&base(r#","extensionsUsed":["KHR_draco"]"#), &bin)).expect_err("ext");
        assert!(ext.contains("extensions"), "{ext}");
        let img_uri = parse_container(&glb(&base(r#","images":[{"uri":"x.png"}]"#), &bin)).expect_err("uri");
        assert!(img_uri.contains("uri"), "{img_uri}");
        let bad_sampler =
            parse_container(&glb(&base(r#","samplers":[{"wrapS":999}]"#), &bin)).expect_err("sampler");
        assert!(bad_sampler.contains("wrapS"), "{bad_sampler}");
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
    fn rejects_bad_texture_inputs() {
        let attrs = r#"{"POSITION":0,"TEXCOORD_0":1}"#;
        let pbr = r#"{"baseColorTexture":{"index":0}}"#;
        let img = r#"{"bufferView":2,"mimeType":"image/png"}"#;
        let cases: Vec<(Vec<u8>, &str)> = vec![
            (
                tex_glb_with(pbr, attrs, "", r#"{"bufferView":2,"mimeType":"image/webp"}"#, ""),
                "image/webp",
            ),
            (
                tex_glb_with(pbr, attrs, "", r#"{"uri":"q.png","mimeType":"image/png"}"#, ""),
                "uri",
            ),
            (tex_glb_with(pbr, attrs, "", img, r#"{"wrapT":1234}"#), "wrapT"),
            (
                tex_glb_with(pbr, attrs, "", img, r#"{"magFilter":9984}"#),
                "magFilter",
            ),
            (
                tex_glb_with(pbr, attrs, "", img, r#"{"minFilter":1234}"#),
                "minFilter",
            ),
            (
                tex_glb_with(r#"{"baseColorTexture":{"index":5}}"#, attrs, "", img, ""),
                "out of range",
            ),
            (
                tex_glb_full(r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}}}"#, attrs, r#"{"source":3}"#, img, ""),
                "image 3",
            ),
            (
                tex_glb_with(pbr, attrs, r#","sampler":4"#, img, ""),
                "sampler 4",
            ),
            (tex_glb_with(r#"{"baseColorTexture":{"index":0}}"#, r#"{"POSITION":0}"#, "", img, ""), "TEXCOORD_0"),
            (
                tex_glb_with(r#"{"baseColorTexture":{"index":0,"texCoord":1}}"#, attrs, "", img, ""),
                "texCoord",
            ),
            (
                tex_glb_with(r#"{"metallicRoughnessTexture":{"index":0,"texCoord":1}}"#, attrs, "", img, ""),
                "texCoord",
            ),
            (
                tex_glb_with(
                    r#"{"baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":5}}"#,
                    attrs,
                    "",
                    img,
                    "",
                ),
                "out of range",
            ),
            (
                tex_glb_full(
                    r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"normalTexture":{"index":0,"texCoord":1}}"#,
                    attrs,
                    r#"{"source":0}"#,
                    img,
                    "",
                ),
                "texCoord",
            ),
        ];
        // source out of range is reported as missing "source" because texture has no source field
        for (b, needle) in cases {
            let err = parse_container(&b).expect_err(needle);
            assert!(err.contains(needle), "want {needle:?} in {err:?}");
        }
        // material-level rejections on a valid textured base
        for (extra, needle) in [
            (r#""alphaMode":"ADD""#, "alphaMode"),
            (r#""alphaMode":1"#, "alphaMode"),
            (r#""emissiveFactor":[2,0,0]"#, "emissiveFactor"),
            (r#""emissiveFactor":[-0.1,0,0]"#, "emissiveFactor"),
            (r#""doubleSided":"yes""#, "doubleSided"),
            (r#""normalTexture":{"index":0,"scale":"big"}"#, "scale"),
            (r#""occlusionTexture":{"index":0,"strength":1.5}"#, "strength"),
            (r#""alphaCutoff":-0.1"#, "alphaCutoff"),
            (r#""alphaCutoff":"x""#, "alphaCutoff"),
        ] {
            let mat = format!(
                r#"{{"pbrMetallicRoughness":{{"baseColorTexture":{{"index":0}}}},{extra}}}"#
            );
            let b = tex_glb_full(&mat, attrs, r#"{"source":0}"#, img, "");
            let err = parse_container(&b).expect_err(needle);
            assert!(err.contains(needle), "want {needle:?} in {err:?}");
        }
        // metallicFactor / roughnessFactor out of range are rejected
        for (extra, needle) in [
            (r#""metallicFactor":1.5"#, "metallicFactor"),
            (r#""metallicFactor":-0.2"#, "metallicFactor"),
            (r#""roughnessFactor":2"#, "roughnessFactor"),
        ] {
            let mat = format!(
                r#"{{"pbrMetallicRoughness":{{"baseColorTexture":{{"index":0}},{extra}}}}}"#
            );
            let b = tex_glb_full(&mat, attrs, r#"{"source":0}"#, img, "");
            let err = parse_container(&b).expect_err(needle);
            assert!(err.contains(needle), "want {needle:?} in {err:?}");
        }
        // textureInfo must be an object and reject extensions
        let mat = r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"normalTexture":5}"#;
        let err = parse_container(&tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "")).expect_err("object");
        assert!(err.contains("normalTexture") && err.contains("object"), "{err}");
        let mat = r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"emissiveTexture":{"index":0,"extensions":{"X":{}}}}"#;
        let err = parse_container(&tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "")).expect_err("ext");
        assert!(err.contains("extensions"), "{err}");
        // alphaMode OPAQUE, zero emissiveFactor and metallic/roughness factors are accepted
        let mat = r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicFactor":0.3,"roughnessFactor":0.7},"alphaMode":"OPAQUE","emissiveFactor":[0,0,0]}"#;
        let ok = tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "");
        parse_container(&ok).expect("OPAQUE accepted");
    }

    #[test]
    fn accepts_pbr_material_fields_and_needs_pbr() {
        let attrs = r#"{"POSITION":0,"TEXCOORD_0":1}"#;
        let img = r#"{"bufferView":2,"mimeType":"image/png"}"#;
        let mat = r#"{
            "pbrMetallicRoughness":{
                "baseColorFactor":[0.2,0.4,0.6,0.8],
                "baseColorTexture":{"index":0},
                "metallicFactor":0.3,
                "roughnessFactor":0.7,
                "metallicRoughnessTexture":{"index":0}
            },
            "normalTexture":{"index":0,"scale":0.5},
            "occlusionTexture":{"index":0,"strength":0.25},
            "emissiveTexture":{"index":0},
            "emissiveFactor":[0.1,0.2,0.3],
            "alphaMode":"MASK",
            "alphaCutoff":0.25,
            "doubleSided":true
        }"#;
        let scene = parse_container(&tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "")).expect("PBR material");
        assert_eq!(scene.materials.len(), 1);
        let m = &scene.materials[0];
        assert_eq!(m.color, [0.2, 0.4, 0.6, 0.8]);
        let want_tex = TexUse { image: 0, sampler: SamplerSpec::default() };
        assert_eq!(m.base_color, Some(want_tex.clone()));
        assert_eq!(m.metallic_roughness, Some(want_tex.clone()));
        assert_eq!(m.normal, Some(want_tex.clone()));
        assert_eq!(m.occlusion, Some(want_tex.clone()));
        assert_eq!(m.emissive_tex, Some(want_tex));
        assert_eq!(m.emissive, [0.1, 0.2, 0.3]);
        assert_eq!(m.metallic, 0.3);
        assert_eq!(m.roughness, 0.7);
        assert_eq!(m.normal_scale, 0.5);
        assert_eq!(m.occlusion_strength, 0.25);
        assert_eq!(m.alpha_mode, AlphaMode::Mask);
        assert_eq!(m.alpha_cutoff, 0.25);
        assert!(m.double_sided);
        let p = &scene.prims[0];
        assert_eq!(p.color, [0.2, 0.4, 0.6, 0.8]);
        assert_eq!(p.emissive, [0.1, 0.2, 0.3]);
        assert_eq!(p.metallic, 0.3);
        assert_eq!(p.roughness, 0.7);
        assert!(p.metallic_roughness.is_some());
        assert!(p.normal.is_some());
        assert_eq!(p.normal_scale, 0.5);
        assert!(p.occlusion.is_some());
        assert_eq!(p.occlusion_strength, 0.25);
        assert!(p.emissive_tex.is_some());
        assert_eq!(p.alpha_mode, AlphaMode::Mask);
        assert_eq!(p.alpha_cutoff, 0.25);
        assert!(p.double_sided);
        assert!(p.needs_pbr);
    }

    #[test]
    fn accepts_jpeg_mime_and_ignores_cameras() {
        let attrs = r#"{"POSITION":0,"TEXCOORD_0":1}"#;
        let b = tex_glb_with(
            r#"{"baseColorTexture":{"index":0}}"#,
            attrs,
            "",
            r#"{"bufferView":2,"mimeType":"image/jpeg","name":"j"}"#,
            "",
        );
        let scene = parse_container(&b).expect("jpeg accepted");
        assert_eq!(scene.images.len(), 1);
        assert_eq!(scene.images[0].mime, "image/jpeg");
        assert_eq!(scene.images[0].name, "j");
        assert_eq!(scene.images[0].bytes, b"PNGDATA!");
        assert_eq!(scene.prims[0].texture.as_ref().map(|t| t.image), Some(0));
    }

    #[test]
    fn computes_needs_pbr_and_defaults() {
        let attrs = r#"{"POSITION":0,"TEXCOORD_0":1}"#;
        let img = r#"{"bufferView":2,"mimeType":"image/png"}"#;
        // baseColor only: defaults, old path
        let mat = r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}}}"#;
        let scene = parse_container(&tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "")).expect("base");
        let m = &scene.materials[0];
        assert_eq!(m.emissive, [0.0, 0.0, 0.0]);
        assert_eq!(m.metallic, 1.0);
        assert_eq!(m.roughness, 1.0);
        assert_eq!(m.metallic_roughness, None);
        assert_eq!(m.normal, None);
        assert_eq!(m.normal_scale, 1.0);
        assert_eq!(m.occlusion, None);
        assert_eq!(m.occlusion_strength, 1.0);
        assert_eq!(m.emissive_tex, None);
        assert_eq!(m.alpha_mode, AlphaMode::Opaque);
        assert_eq!(m.alpha_cutoff, 0.5);
        assert!(!m.double_sided);
        assert!(!scene.prims[0].needs_pbr);
        // doubleSided alone and metallic/roughness factors alone stay on the old path
        for extra in [
            r#","doubleSided":true"#,
            r#","pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicFactor":0.2,"roughnessFactor":0.8}"#,
        ] {
            let mat = if extra.starts_with(r#","pbrMetallicRoughness"#) {
                format!(r#"{{"doubleSided":true{extra}}}"#)
            } else {
                format!(r#"{{"pbrMetallicRoughness":{{"baseColorTexture":{{"index":0}}}}{extra}}}"#)
            };
            let scene = parse_container(&tex_glb_full(&mat, attrs, r#"{"source":0}"#, img, "")).expect("old path");
            assert!(!scene.prims[0].needs_pbr, "mat={mat}");
        }
        // anything that selects the PBR pipeline flips needs_pbr
        for mat in [
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":0}}}"#,
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"normalTexture":{"index":0}}"#,
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"occlusionTexture":{"index":0}}"#,
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"emissiveTexture":{"index":0}}"#,
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"emissiveFactor":[0.1,0,0]}"#,
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"alphaMode":"MASK"}"#,
            r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"alphaMode":"BLEND"}"#,
        ] {
            let scene = parse_container(&tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "")).expect("pbr path");
            assert!(scene.prims[0].needs_pbr, "mat={mat}");
        }
        // alphaCutoff alone does not select PBR (alphaMode stays OPAQUE)
        let mat = r#"{"pbrMetallicRoughness":{"baseColorTexture":{"index":0}},"alphaCutoff":0.3,"emissiveFactor":[0,0,0]}"#;
        let scene = parse_container(&tex_glb_full(mat, attrs, r#"{"source":0}"#, img, "")).expect("opaque");
        assert!(!scene.prims[0].needs_pbr);
        assert_eq!(scene.prims[0].alpha_cutoff, 0.3);
    }

    #[test]
    fn pbr_without_uv_gets_zero_uvs_and_slots_require_uv() {
        // emissiveFactor only, no NORMAL -> flat expansion 3 -> 9 verts, 6 zero uv floats
        let mat = r#"{"emissiveFactor":[1,0,0]}"#;
        let b = tex_glb_full(mat, r#"{"POSITION":0}"#, r#"{"source":0}"#, r#"{"bufferView":2,"mimeType":"image/png"}"#, "");
        let scene = parse_container(&b).expect("emissive factor only");
        let p = &scene.prims[0];
        assert!(p.needs_pbr);
        assert_eq!(p.positions.len(), 9);
        assert_eq!(p.normals.len(), 9);
        assert_eq!(p.uv, Some(vec![0.0; 6]));
        // alphaMode alone also gets zero UVs
        let mat = r#"{"alphaMode":"BLEND","pbrMetallicRoughness":{"baseColorFactor":[1,1,1,0.5]}}"#;
        let b = tex_glb_full(mat, r#"{"POSITION":0}"#, r#"{"source":0}"#, r#"{"bufferView":2,"mimeType":"image/png"}"#, "");
        let scene = parse_container(&b).expect("alpha mode only");
        let p = &scene.prims[0];
        assert!(p.needs_pbr);
        assert_eq!(p.alpha_mode, AlphaMode::Blend);
        assert_eq!(p.positions.len(), 9);
        assert_eq!(p.uv, Some(vec![0.0; 6]));
        // a texture slot without TEXCOORD_0 fails naming the slot
        for (mat, slot) in [
            (
                r#"{"pbrMetallicRoughness":{"metallicRoughnessTexture":{"index":0}}}"#,
                "metallicRoughnessTexture",
            ),
            (r#"{"normalTexture":{"index":0}}"#, "normalTexture"),
            (r#"{"occlusionTexture":{"index":0}}"#, "occlusionTexture"),
            (r#"{"emissiveTexture":{"index":0}}"#, "emissiveTexture"),
        ] {
            let b = tex_glb_full(mat, r#"{"POSITION":0}"#, r#"{"source":0}"#, r#"{"bufferView":2,"mimeType":"image/png"}"#, "");
            let err = parse_container(&b).expect_err(slot);
            assert!(err.contains(slot) && err.contains("TEXCOORD_0"), "slot {slot}: {err}");
        }
    }

    #[test]
    fn animated_pbr_material_stays_pose_compatible() {
        let mut bin = Vec::new();
        // 0: POSITION (3 verts) 0..36
        for f in [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        // 1: TEXCOORD_0 36..60
        for f in [0.0f32, 0.0, 1.0, 0.0, 0.5, 1.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        // 2: times [0,1] 60..68
        for f in [0.0f32, 1.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        // 3: translation [0,0,0, 2,0,0] 68..92
        for f in [0.0f32, 0.0, 0.0, 2.0, 0.0, 0.0] {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        // image bytes 92..100
        bin.extend_from_slice(b"PNGDATA!");
        let json = r#"{"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],
            "nodes":[{"name":"n","mesh":0}],
            "meshes":[{"primitives":[{"attributes":{"POSITION":0,"TEXCOORD_0":1},"material":0}]}],
            "materials":[{"pbrMetallicRoughness":{"baseColorFactor":[1,0.5,0.5,1]},
                          "normalTexture":{"index":0,"scale":0.5},
                          "alphaMode":"MASK","alphaCutoff":0.25}],
            "textures":[{"source":0}],
            "images":[{"bufferView":4,"mimeType":"image/png"}],
            "animations":[{"name":"A","channels":[{"sampler":0,"target":{"node":0,"path":"translation"}}],
                           "samplers":[{"input":2,"output":3}]}],
            "accessors":[
              {"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"},
              {"bufferView":1,"componentType":5126,"count":3,"type":"VEC2"},
              {"bufferView":2,"componentType":5126,"count":2,"type":"SCALAR"},
              {"bufferView":3,"componentType":5126,"count":2,"type":"VEC3"}
            ],
            "bufferViews":[
              {"buffer":0,"byteOffset":0,"byteLength":36},
              {"buffer":0,"byteOffset":36,"byteLength":24},
              {"buffer":0,"byteOffset":60,"byteLength":8},
              {"buffer":0,"byteOffset":68,"byteLength":24},
              {"buffer":0,"byteOffset":92,"byteLength":8}
            ],
            "buffers":[{"byteLength":100}]}"#;
        let scene = parse_container(&glb(json, &bin)).expect("animated pbr");
        assert!(scene.is_animated());
        let p = &scene.prims[0];
        assert!(p.needs_pbr);
        assert_eq!(p.uv, Some(vec![0.0, 0.0, 1.0, 0.0, 0.5, 1.0]));
        assert!(p.normal.is_some());
        assert_eq!(p.normal_scale, 0.5);
        assert_eq!(p.alpha_mode, AlphaMode::Mask);
        assert_eq!(p.alpha_cutoff, 0.25);
        assert_eq!(p.color, [1.0, 0.5, 0.5, 1.0]);
        let mid = scene.pose(0, 0.5).expect("pose");
        assert_eq!(mid.len(), 1);
        assert_eq!(mid[0].prim, 0);
        assert!((mid[0].pos[0] - 1.0).abs() < 1e-5, "pos={:?}", mid[0].pos);
    }

    /// Animated test GLB: triangle mesh + time keys [0,1] + translation/rotation/scale outputs.
    /// Accessors: 0 POSITION, 1 times(2), 2 trans VEC3(2), 3 rot VEC4(2), 4 scale VEC3(2),
    ///            5 trans VEC3 count1 (short), 6 reversed times(2), 7 nonuniform scale VEC3(2).
    fn anim_glb(nodes: &str, animations: &str) -> Vec<u8> {
        let mut vals: Vec<f32> = Vec::new();
        // 0..9 positions (3 verts) -> bytes 0..36
        vals.extend_from_slice(&[0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0]);
        // times [0,1] -> 36..44
        vals.extend_from_slice(&[0.0, 1.0]);
        // trans [0,0,0, 2,0,0] -> 44..68
        vals.extend_from_slice(&[0.0, 0.0, 0.0, 2.0, 0.0, 0.0]);
        // rot identity -> 90deg about Z -> 68..100
        vals.extend_from_slice(&[0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.7071068, 0.7071068]);
        // uniform scale 1 -> 1.5 -> 100..124
        vals.extend_from_slice(&[1.0, 1.0, 1.0, 1.5, 1.5, 1.5]);
        // reversed times [1,0] -> 124..132
        vals.extend_from_slice(&[1.0, 0.0]);
        // nonuniform scale 1 -> [1,2,1] -> 132..156
        vals.extend_from_slice(&[1.0, 1.0, 1.0, 1.0, 2.0, 1.0]);
        let mut bin = Vec::new();
        for f in vals.iter() {
            bin.extend_from_slice(&f.to_le_bytes());
        }
        let json = format!(
            r#"{{"asset":{{"version":"2.0"}},"scene":0,"scenes":[{{"nodes":[0]}}],
            "nodes":{nodes},
            "meshes":[{{"primitives":[{{"attributes":{{"POSITION":0}}}}]}}],
            "animations":{animations},
            "accessors":[
              {{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"}},
              {{"bufferView":1,"componentType":5126,"count":2,"type":"SCALAR"}},
              {{"bufferView":2,"componentType":5126,"count":2,"type":"VEC3"}},
              {{"bufferView":3,"componentType":5126,"count":2,"type":"VEC4"}},
              {{"bufferView":4,"componentType":5126,"count":2,"type":"VEC3"}},
              {{"bufferView":2,"componentType":5126,"count":1,"type":"VEC3"}},
              {{"bufferView":5,"componentType":5126,"count":2,"type":"SCALAR"}},
              {{"bufferView":6,"componentType":5126,"count":2,"type":"VEC3"}}
            ],
            "bufferViews":[
              {{"buffer":0,"byteOffset":0,"byteLength":36}},
              {{"buffer":0,"byteOffset":36,"byteLength":8}},
              {{"buffer":0,"byteOffset":44,"byteLength":24}},
              {{"buffer":0,"byteOffset":68,"byteLength":32}},
              {{"buffer":0,"byteOffset":100,"byteLength":24}},
              {{"buffer":0,"byteOffset":124,"byteLength":8}},
              {{"buffer":0,"byteOffset":132,"byteLength":24}}
            ],
            "buffers":[{{"byteLength":156}}]}}"#
        );
        glb(&json, &bin)
    }

    const ANIM_HIER: &str = r#"[{"name":"parent","children":[1]},{"name":"child","mesh":0}]"#;
    const ANIM_COMBO: &str = r#"[
      {"name":"Combo",
       "channels":[
         {"sampler":0,"target":{"node":0,"path":"translation"}},
         {"sampler":1,"target":{"node":1,"path":"rotation"}}
       ],
       "samplers":[
         {"input":1,"output":2,"interpolation":"LINEAR"},
         {"input":1,"output":3}
       ]}]"#;

    #[test]
    fn samples_step_linear_quaternion_and_clamps() {
        let times = [0.0f32, 1.0];
        // LINEAR vec3 + clamp before/after
        let lin = [0.0f32, 0.0, 0.0, 10.0, 0.0, 0.0];
        assert_eq!(eval_vec3(-1.0, &times, &lin, Interp::Linear), [0.0, 0.0, 0.0]);
        assert_eq!(eval_vec3(0.25, &times, &lin, Interp::Linear), [2.5, 0.0, 0.0]);
        assert_eq!(eval_vec3(1.0, &times, &lin, Interp::Linear), [10.0, 0.0, 0.0]);
        assert_eq!(eval_vec3(3.0, &times, &lin, Interp::Linear), [10.0, 0.0, 0.0]);
        // STEP holds the previous key until the next key
        let step = [1.0f32, 2.0, 3.0, 4.0, 5.0, 6.0];
        assert_eq!(eval_vec3(0.0, &times, &step, Interp::Step), [1.0, 2.0, 3.0]);
        assert_eq!(eval_vec3(0.99, &times, &step, Interp::Step), [1.0, 2.0, 3.0]);
        assert_eq!(eval_vec3(1.0, &times, &step, Interp::Step), [4.0, 5.0, 6.0]);
        // single key returns that key for any time
        assert_eq!(eval_vec3(5.0, &[2.0], &step[..3], Interp::Linear), [1.0, 2.0, 3.0]);
        // quaternion LINEAR slerp: 0 -> 90deg about Z, midpoint is 45deg
        let q0 = [0.0f32, 0.0, 0.0, 1.0];
        let s = std::f32::consts::FRAC_1_SQRT_2;
        let q = [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, s, s];
        let mid = eval_quat(0.5, &times, &q, Interp::Linear);
        let e = std::f32::consts::FRAC_PI_8;
        assert!((mid[2] - e.sin()).abs() < 1e-5 && (mid[3] - e.cos()).abs() < 1e-5, "mid={mid:?}");
        assert!((mid[2] * mid[2] + mid[3] * mid[3] - 1.0).abs() < 1e-5);
        // STEP rotation returns the previous key unrotated
        assert_eq!(eval_quat(0.5, &times, &q, Interp::Step), q0);
        assert_eq!(lerp3([0.0; 3], [2.0, 4.0, 6.0], 0.25), [0.5, 1.0, 1.5]);
    }

    #[test]
    fn slerp_takes_the_shortest_path() {
        let e = std::f32::consts::FRAC_PI_8;
        let q0 = [0.0f32, 0.0, 0.0, 1.0];
        let s = std::f32::consts::FRAC_1_SQRT_2;
        // -q90 is the same rotation as q90 but has dot < 0 against identity
        let neg = [0.0f32, 0.0, -s, -s];
        let mid = slerp(q0, neg, 0.5);
        assert!((mid[2] - e.sin()).abs() < 1e-5 && (mid[3] - e.cos()).abs() < 1e-5, "mid={mid:?}");
        // direct eval_quat with the negated key also takes the short path
        let out = [0.0f32, 0.0, 0.0, 1.0, 0.0, 0.0, -s, -s];
        let m = eval_quat(0.5, &[0.0, 1.0], &out, Interp::Linear);
        assert!((m[2] - e.sin()).abs() < 1e-5 && (m[3] - e.cos()).abs() < 1e-5, "eval={m:?}");
        // endpoints are normalised even when the input quaternion is not unit length
        let q = eval_quat(0.5, &[0.0, 1.0], &[0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 0.0, 2.0], Interp::Linear);
        assert!((q[3] - 1.0).abs() < 1e-5);
    }

    #[test]
    fn cubic_spline_hermite_formula_and_rotation_normalize() {
        let times = [0.0f32, 1.0];
        // key0: in=[9,9,9], value=[0,0,0], out=[4,0,0]
        // key1: in=[-2,0,0], value=[1,0,0], out=[5,5,5]
        let out = [
            9.0f32, 9.0, 9.0, 0.0, 0.0, 0.0, 4.0, 0.0, 0.0, -2.0, 0.0, 0.0, 1.0, 0.0, 0.0, 5.0, 5.0, 5.0,
        ];
        // u=0.5, dt=1: h00=0.5 h10=0.125 h01=0.5 h11=-0.125 -> 0.125*4 + 0.5 + (-0.125)*(-2) = 1.25
        let v = eval_vec3(0.5, &times, &out, Interp::CubicSpline);
        assert!((v[0] - 1.25).abs() < 1e-6, "v={v:?}");
        assert_eq!(v[1], 0.0);
        assert_eq!(v[2], 0.0);
        // clamps use the key value (middle entry), not the tangents
        assert_eq!(eval_vec3(-3.0, &times, &out, Interp::CubicSpline), [0.0, 0.0, 0.0]);
        assert_eq!(eval_vec3(1.0, &times, &out, Interp::CubicSpline), [1.0, 0.0, 0.0]);
        assert_eq!(eval_vec3(9.0, &times, &out, Interp::CubicSpline), [1.0, 0.0, 0.0]);
        // CUBICSPLINE rotation: zero tangents between identity and 90deg Z, normalised result
        let s = std::f32::consts::FRAC_1_SQRT_2;
        let qout = [
            0.0f32, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, s,
            s, 0.0, 0.0, 0.0, 0.0,
        ];
        let q = eval_quat(0.5, &times, &qout, Interp::CubicSpline);
        let len = (q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]).sqrt();
        assert!((len - 1.0).abs() < 1e-5, "q={q:?} len={len}");
        // unnormalised Hermite midpoint of identity and (s,s) is (s/2, 1/2+s/2), normalise to 22.5deg
        let e2 = std::f32::consts::FRAC_PI_8;
        assert!((q[2] - e2.sin()).abs() < 1e-5 && (q[3] - e2.cos()).abs() < 1e-5, "q={q:?}");
    }

    #[test]
    fn composes_parent_translation_with_child_rotation() {
        let scene = parse_container(&anim_glb(ANIM_HIER, ANIM_COMBO)).expect("animated glb");
        assert!(scene.is_animated());
        assert_eq!(scene.animations.len(), 1);
        assert_eq!(scene.animations[0].name, "Combo");
        assert!((scene.animations[0].duration - 1.0).abs() < 1e-6);
        assert!((scene.duration - 1.0).abs() < 1e-6);
        assert_eq!(scene.nodes.len(), 1);
        assert_eq!(scene.nodes[0].name, "child/0");
        // t=0.5: parent translated x=1, child rotated 45deg about Z
        let mid = scene.pose(0, 0.5).expect("pose mid");
        assert_eq!(mid.len(), 1);
        assert!((mid[0].pos[0] - 1.0).abs() < 1e-5 && mid[0].pos[1].abs() < 1e-5, "pos={:?}", mid[0].pos);
        assert!((mid[0].rot[2] - std::f32::consts::FRAC_PI_4).abs() < 1e-5, "rot={:?}", mid[0].rot);
        assert!((mid[0].scale[0] - 1.0).abs() < 1e-5);
        // t=1: x=2, rot z=90deg
        let end = scene.pose(0, 1.0).expect("pose end");
        assert!((end[0].pos[0] - 2.0).abs() < 1e-5);
        assert!((end[0].rot[2] - std::f32::consts::FRAC_PI_2).abs() < 1e-5, "rot={:?}", end[0].rot);
        // clamping: beyond end == end; negative time == t=0
        let past = scene.pose(0, 7.5).expect("pose past");
        assert!((past[0].pos[0] - 2.0).abs() < 1e-5);
        let neg = scene.pose(0, -4.0).expect("pose neg");
        assert!(neg[0].pos[0].abs() < 1e-5 && neg[0].rot[2].abs() < 1e-5, "neg={:?}", neg[0]);
        // name-less animation defaults to an empty name and zero duration
        let unnamed = parse_container(&anim_glb(ANIM_HIER, r#"[{"channels":[],"samplers":[]}]"#)).expect("unnamed");
        assert_eq!(unnamed.animations[0].name, "");
        assert_eq!(unnamed.animations[0].duration, 0.0);
        // scale channel (CUBICSPLINE zero tangents): 1 -> 1.5 midpoint 1.25
        let cscale = r#"[{"name":"Pulse","channels":[{"sampler":0,"target":{"node":1,"path":"scale"}}],
          "samplers":[{"input":1,"output":4,"interpolation":"LINEAR"}]}]"#;
        let sc = parse_container(&anim_glb(ANIM_HIER, cscale)).expect("scale");
        let m = sc.pose(0, 0.5).expect("scale mid");
        assert!((m[0].scale[0] - 1.25).abs() < 1e-5, "scale={:?}", m[0].scale);
    }

    #[test]
    fn rejects_bad_animations_and_nonuniform_scale() {
        let cases: Vec<(String, String, &str)> = vec![
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"weights"}}],"samplers":[{"input":1,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "weights",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}],"samplers":[{"input":1,"output":2,"interpolation":"BEZIER"}]}]"#.into(),
                ANIM_HIER.into(),
                "interpolation",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":0,"path":"translation"}},{"sampler":0,"target":{"node":0,"path":"translation"}}],"samplers":[{"input":1,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "duplicate",
            ),
            (
                r#"[{"channels":[{"sampler":4,"target":{"node":0,"path":"translation"}}],"samplers":[{"input":1,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "out of range",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"path":"translation"}}],"samplers":[{"input":1,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "node",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":9,"path":"translation"}}],"samplers":[{"input":1,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "out of range",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}],"samplers":[{"input":1,"output":5}]}]"#.into(),
                ANIM_HIER.into(),
                "expected 2",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}],"samplers":[{"input":6,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "non-decreasing",
            ),
            (
                r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"rotation"}}],"samplers":[{"input":1,"output":2}]}]"#.into(),
                ANIM_HIER.into(),
                "VEC4",
            ),
            (
                ANIM_COMBO.into(),
                r#"[{"name":"parent","children":[1],"matrix":[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]},{"name":"child","mesh":0}]"#.into(),
                "matrix",
            ),
            (
                r#"[{"name":"Pulse","channels":[{"sampler":0,"target":{"node":1,"path":"scale"}}],"samplers":[{"input":1,"output":7}]}]"#.into(),
                ANIM_HIER.into(),
                "uniform world scale",
            ),
            (
                r#"[{"channels":[],"samplers":[]}]"#.into(),
                r#"[{"name":"parent","children":[1]},{"name":"child","mesh":0,"scale":[1,2,1]}]"#.into(),
                "uniform world scale",
            ),
            (
                r#"[{"channels":[],"samplers":[]}]"#.into(),
                r#"[{"name":"parent","children":[1]},{"name":"child","mesh":0,"scale":[-1,1,1]}]"#.into(),
                "uniform world scale",
            ),
        ];
        for (i, (anim, nodes, needle)) in cases.iter().enumerate() {
            let b = anim_glb(nodes, anim);
            let res = parse_container(&b);
            let err = match res {
                Err(e) => e,
                Ok(sc) => match sc.pose(0, 0.5) {
                    Err(e) => e,
                    Ok(_) => format!("case {i} unexpectedly succeeded"),
                },
            };
            assert!(err.contains(needle), "case {i}: want {needle:?} in {err:?}");
        }
    }

    #[test]
    fn rejects_bad_animation_accessors() {
        // input accessor is VEC3 instead of SCALAR; output is SCALAR instead of VEC3
        let bad_input = r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}],"samplers":[{"input":0,"output":2}]}]"#;
        let err = parse_container(&anim_glb(ANIM_HIER, bad_input)).expect_err("input type");
        assert!(err.contains("SCALAR"), "{err}");
        let bad_output = r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}],"samplers":[{"input":1,"output":1}]}]"#;
        let err = parse_container(&anim_glb(ANIM_HIER, bad_output)).expect_err("output type");
        assert!(err.contains("VEC3 or VEC4"), "{err}");
        // CUBICSPLINE needs 3*keys output values, LINEAR needs keys
        let bad_cubic = r#"[{"channels":[{"sampler":0,"target":{"node":1,"path":"translation"}}],"samplers":[{"input":1,"output":2,"interpolation":"CUBICSPLINE"}]}]"#;
        let err = parse_container(&anim_glb(ANIM_HIER, bad_cubic)).expect_err("cubic count");
        assert!(err.contains("expected 6"), "{err}");
    }

    #[test]
    fn rejects_overflowing_byte_stride_without_panicking() {
        let bin = [0u8; 36];
        // three float32 vertices, but byteStride is bogus: step*(count-1) overflows usize on 64-bit
        let json = r#"{"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],
          "nodes":[{"mesh":0}],
          "meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],
          "accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3"}],
          "bufferViews":[{"buffer":0,"byteOffset":0,"byteLength":36,"byteStride":18446744073709551615}],
          "buffers":[{"byteLength":36}]}"#;
        let e = parse_container(&glb(json, &bin)).expect_err("overflowing stride must fail");
        assert!(e.contains("overflows"), "{e}");
        // and a stride that fits but points past the bufferView still fails the bounds check
        let ok_json = json.replace("18446744073709551615", "4096");
        let e2 = parse_container(&glb(&ok_json, &bin)).expect_err("huge stride must fail bounds");
        assert!(e2.contains("bufferView holds"), "{e2}");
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