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
//   * skins: JOINTS_0/WEIGHTS_0 (4 influences, u8/u16 joints, f32 or normalized u8/u16 weights),
//     inverseBindMatrices, CPU skinning in world space
//   * morph targets: POSITION/NORMAL deltas (TANGENT accepted and ignored), mesh/node weights,
//     weights animation (LINEAR/STEP/CUBICSPLINE), CPU morph before skin
// Everything else — external images, JOINTS_1/WEIGHTS_1, extensions, sparse accessors,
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
const MAX_SKIN_JOINTS: usize = 128;
const MAX_MORPH_TARGETS: usize = 32;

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

/// One skin: joints (glTF node indices), per-joint inverse bind matrices (column-major MAT4) and
/// an optional skeleton root node index.
#[derive(Clone, Debug)]
pub struct Skin {
    pub joints: Vec<usize>,
    pub inverse_bind: Vec<[f32; 16]>,
    pub skeleton: Option<usize>,
}

/// One morph target: POSITION (always stored as zero-filled deltas when absent) and optional
/// NORMAL deltas, both laid out vertex-major like Prim::positions/Prim::normals.
#[derive(Clone, Debug)]
pub struct MorphTarget {
    pub positions: Vec<f32>,
    pub normals: Option<Vec<f32>>,
}

/// Fully evaluated CPU deform result for one primitive instance at the current pose. Positions
/// and normals match Prim::positions/Prim::normals in length and are already in the space the
/// node instance draws in (world space for skinned nodes, local space for morph-only nodes).
#[derive(Clone, Debug)]
pub struct Deform {
    pub positions: Vec<f32>,
    pub normals: Vec<f32>,
}

/// One drawable primitive: triangle soup in node-local space (node scale already baked in).
#[derive(Clone, Debug)]
pub struct Prim {
    pub name: String,
    pub positions: Vec<f32>,
    pub normals: Vec<f32>,
    pub indices: Vec<u32>,
    /// JOINTS_0 per (expanded) vertex; None when the primitive has no skin attributes.
    pub joints: Option<Vec<[u16; 4]>>,
    /// Normalized WEIGHTS_0 per (expanded) vertex, summing to 1; None without JOINTS_0.
    pub weights: Option<Vec<[f32; 4]>>,
    /// Morph targets in file order; deltas are already duplicated for flat-normal expansion.
    pub morph_targets: Vec<MorphTarget>,
    /// True when the file carried no NORMAL attribute and normals were generated per face.
    pub flat_normals: bool,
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
    /// Some when this instance's geometry is morphed/skinned by CPU deform.
    pub deform: Option<Deform>,
}

/// Which node TRS component an animation channel drives.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum AnimPath {
    Translation,
    Rotation,
    Scale,
    Weights,
}

impl AnimPath {
    pub fn comps(self) -> usize {
        match self {
            AnimPath::Translation | AnimPath::Scale => 3,
            AnimPath::Rotation => 4,
            AnimPath::Weights => 0,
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
    /// skin index on this node, if any
    pub skin: Option<usize>,
    /// default morph weights for this node (node > mesh > 0)
    pub weights: Vec<f32>,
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
    pub skins: Vec<Skin>,
}

/// One clip sample in a multi-clip pose blend (S10-B).
#[derive(Clone, Copy, Debug)]
pub struct ClipRef {
    pub anim: usize,
    pub time: f32,
    pub weight: f32,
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
    pub skins: Vec<Skin>,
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
            Some(data) => data.pose(anim_idx, time, &self.prims),
        }
    }

    /// S10-B: blend 1..=8 clips into one pose. A single clip delegates to `pose` (bit identical).
    /// Translation/scale/morph weights are weighted linear averages, rotations are weighted nlerp
    /// after shortest-path sign alignment against the first non-zero-weight clip, normalized.
    pub fn pose_blend(&self, clips: &[ClipRef]) -> Result<Vec<Inst>, String> {
        let data = match &self.anim {
            None => {
                return Err("pose_blend: glb is static (no animations); static files cannot poseBlend"
                    .to_string())
            }
            Some(data) => data,
        };
        let sum = data.validate_clips(clips)?;
        if clips.len() == 1 {
            return self.pose(clips[0].anim, clips[0].time);
        }
        data.pose_blend(clips, sum, &self.prims)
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
                "glb uses {what} ({key}), which is not supported (supported: meshes, nodes, glTF 2.0 materials with PBR texture slots, embedded PNG/JPEG images, node TRS animations, skins and morph targets)"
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

    let mesh_targets = mesh_target_counts(&meshes)?;
    let skins = load_skins(doc, &reader, nodes.len())?;
    let node_targets: Vec<usize> = nodes
        .iter()
        .map(|n| {
            n.get("mesh")
                .and_then(|m| m.as_u64())
                .and_then(|mi| mesh_targets.get(mi as usize).copied())
                .unwrap_or(0)
        })
        .collect();
    let animations = load_animations(doc, &reader, &nodes, &node_targets)?;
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
        skins: skins.clone(),
        anim: None,
    };
    let mut cache: Vec<(String, usize)> = Vec::new();
    let mut stack: Vec<usize> = Vec::new();
    if !is_animated {
        // static path: node scale baked into the vertices; skin joints need world matrices even
        // though the skinned node's own world transform is ignored for drawing.
        let rest = if skins.is_empty() {
            None
        } else {
            let worlds = rest_worlds(&nodes, &roots)?;
            for (si, skin) in skins.iter().enumerate() {
                for &j in skin.joints.iter() {
                    if worlds.get(j).and_then(|w| *w).is_none() {
                        return Err(format!("glb skin {si} joint node {j} is not reachable from scene 0"));
                    }
                }
            }
            Some(worlds)
        };
        for r in roots {
            walk(
                &nodes,
                &meshes,
                &materials,
                &reader,
                r,
                IDENTITY,
                0,
                &mut out,
                &mut cache,
                &mut stack,
                &mesh_targets,
                &skins,
                rest.as_deref(),
            )?;
        }
        check_deform_instances(&out.nodes)?;
    } else {
        // dynamic pose mode: keep the node hierarchy and upload local (unbaked) geometry once
        let mut data = AnimData {
            nodes: Vec::new(),
            by_gltf: vec![None; nodes.len()],
            animations: out.animations.clone(),
            duration,
            skins: skins.clone(),
        };
        for r in roots {
            walk_animated(
                &nodes,
                &meshes,
                &materials,
                &reader,
                r,
                None,
                0,
                &mut out,
                &mut cache,
                &mut stack,
                &mut data,
                &mesh_targets,
                &skins,
            )?;
        }
        for (si, skin) in skins.iter().enumerate() {
            for &j in skin.joints.iter() {
                if data.by_gltf.get(j).copied().flatten().is_none() {
                    return Err(format!("glb skin {si} joint node {j} is not reachable from scene 0"));
                }
            }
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

    /// JOINTS_0: VEC4 unnormalized UNSIGNED_BYTE / UNSIGNED_SHORT joint indices.
    fn joints4(&self, idx: usize, what: &str) -> Result<Vec<[u16; 4]>, String> {
        let a = self
            .doc
            .get("accessors")
            .and_then(|x| x.as_array())
            .and_then(|x| x.get(idx))
            .ok_or_else(|| format!("glb accessor {idx} ({what}) is missing"))?;
        let ty = a.get("type").and_then(|v| v.as_str()).unwrap_or("");
        if ty != "VEC4" {
            return Err(format!("glb accessor {idx} ({what}) has type {ty:?}, expected VEC4"));
        }
        if a.get("normalized").and_then(|v| v.as_bool()).unwrap_or(false) {
            return Err(format!("glb accessor {idx} ({what}) must not be normalized"));
        }
        let (bv_idx, ct, count, off) = self.accessor(idx, what)?;
        if count > MAX_VERTS {
            return Err(format!("glb accessor {idx} ({what}) declares {count} elements, above the {MAX_VERTS} limit"));
        }
        let width = match ct {
            COMP_U8 => 1usize,
            COMP_U16 => 2usize,
            other => {
                return Err(format!(
                    "glb accessor {idx} ({what}) has componentType {other}, expected 5121 (u8) or 5123 (u16)"
                ))
            }
        };
        let (data, stride) = self.buffer_view(bv_idx)?;
        let elem = width * 4;
        let step = if stride == 0 { elem } else { stride };
        if step < elem {
            return Err(format!("glb accessor {idx} ({what}) byteStride {step} is smaller than one element ({elem})"));
        }
        let need = accessor_need(off, step, count, elem, &format!("accessor {idx} ({what})"))?;
        if need > data.len() {
            return Err(format!("glb accessor {idx} ({what}) needs {need} bytes but its bufferView holds {}", data.len()));
        }
        let mut out = Vec::with_capacity(count);
        for i in 0..count {
            let base = off + i * step;
            let mut row = [0u16; 4];
            for c in 0..4 {
                let o = base + c * width;
                row[c] = if width == 1 {
                    data[o] as u16
                } else {
                    u16::from_le_bytes([data[o], data[o + 1]])
                };
            }
            out.push(row);
        }
        Ok(out)
    }

    /// WEIGHTS_0: VEC4 f32, or normalized UNSIGNED_BYTE / UNSIGNED_SHORT decoded to f32.
    fn weights4(&self, idx: usize, what: &str) -> Result<Vec<[f32; 4]>, String> {
        let a = self
            .doc
            .get("accessors")
            .and_then(|x| x.as_array())
            .and_then(|x| x.get(idx))
            .ok_or_else(|| format!("glb accessor {idx} ({what}) is missing"))?;
        let ty = a.get("type").and_then(|v| v.as_str()).unwrap_or("");
        if ty != "VEC4" {
            return Err(format!("glb accessor {idx} ({what}) has type {ty:?}, expected VEC4"));
        }
        let (bv_idx, ct, count, off) = self.accessor(idx, what)?;
        if count > MAX_VERTS {
            return Err(format!("glb accessor {idx} ({what}) declares {count} elements, above the {MAX_VERTS} limit"));
        }
        if ct == COMP_F32 {
            let flat = self.floats(idx, 4, what)?;
            let mut out = Vec::with_capacity(flat.len() / 4);
            for chunk in flat.chunks_exact(4) {
                out.push([chunk[0], chunk[1], chunk[2], chunk[3]]);
            }
            return Ok(out);
        }
        let width = match ct {
            COMP_U8 => 1usize,
            COMP_U16 => 2usize,
            other => {
                return Err(format!(
                    "glb accessor {idx} ({what}) has componentType {other}, expected 5126 (f32), 5121 (normalized u8) or 5123 (normalized u16)"
                ))
            }
        };
        let normalized = a.get("normalized").and_then(|v| v.as_bool()).unwrap_or(false);
        if !normalized {
            return Err(format!(
                "glb accessor {idx} ({what}) uses integer componentType {ct} without normalized:true"
            ));
        }
        let (data, stride) = self.buffer_view(bv_idx)?;
        let elem = width * 4;
        let step = if stride == 0 { elem } else { stride };
        if step < elem {
            return Err(format!("glb accessor {idx} ({what}) byteStride {step} is smaller than one element ({elem})"));
        }
        let need = accessor_need(off, step, count, elem, &format!("accessor {idx} ({what})"))?;
        if need > data.len() {
            return Err(format!("glb accessor {idx} ({what}) needs {need} bytes but its bufferView holds {}", data.len()));
        }
        let mut out = Vec::with_capacity(count);
        for i in 0..count {
            let base = off + i * step;
            let mut row = [0.0f32; 4];
            for c in 0..4 {
                let o = base + c * width;
                row[c] = if width == 1 {
                    data[o] as f32 / 255.0
                } else {
                    u16::from_le_bytes([data[o], data[o + 1]]) as f32 / 65535.0
                };
            }
            out.push(row);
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
// ---------------------------------------------------------------------------------------------
// skins and morph targets (Stage 8): parse, weights, pose deform
// ---------------------------------------------------------------------------------------------
fn parse_weights_array(v: &Value, what: &str, targets: usize) -> Result<Vec<f32>, String> {
    let arr = v.as_array().ok_or_else(|| format!("{what} must be an array"))?;
    if arr.len() != targets {
        return Err(format!(
            "{what} has {} value(s), expected {targets} (one per morph target)",
            arr.len()
        ));
    }
    let mut out = Vec::with_capacity(arr.len());
    for (k, item) in arr.iter().enumerate() {
        let n = item
            .as_f64()
            .ok_or_else(|| format!("{what}[{k}] must be a number"))?;
        if !n.is_finite() {
            return Err(format!("{what}[{k}] is not finite"));
        }
        if n < 0.0 {
            return Err(format!("{what}[{k}] is negative ({n})"));
        }
        out.push(n as f32);
    }
    Ok(out)
}

fn mesh_target_counts(meshes: &[Value]) -> Result<Vec<usize>, String> {
    let mut out = Vec::with_capacity(meshes.len());
    for (mi, mesh) in meshes.iter().enumerate() {
        let Some(prims) = mesh.get("primitives").and_then(|p| p.as_array()) else {
            out.push(0);
            continue;
        };
        let mut count: Option<usize> = None;
        for (pi, prim) in prims.iter().enumerate() {
            let t = match prim.get("targets") {
                None | Some(Value::Null) => 0usize,
                Some(Value::Array(a)) => a.len(),
                Some(_) => return Err(format!("glb mesh {mi} primitive {pi} targets must be an array")),
            };
            if t > MAX_MORPH_TARGETS {
                return Err(format!(
                    "glb mesh {mi} primitive {pi} has {t} morph targets, above the {MAX_MORPH_TARGETS} limit"
                ));
            }
            match count {
                None => count = Some(t),
                Some(c) if c != t => {
                    return Err(format!(
                        "glb mesh {mi} morph target count mismatch across primitives (primitive {pi} has {t} target(s), expected {c})"
                    ))
                }
                _ => {}
            }
        }
        let t = count.unwrap_or(0);
        if let Some(w) = mesh.get("weights") {
            if !w.is_null() {
                parse_weights_array(w, &format!("glb mesh {mi} weights"), t)?;
            }
        }
        out.push(t);
    }
    Ok(out)
}

fn resolve_node_weights(
    node: &Value,
    idx: usize,
    mesh: &Value,
    mi: usize,
    targets: usize,
) -> Result<Vec<f32>, String> {
    let mesh_w = match mesh.get("weights") {
        None | Some(Value::Null) => None,
        Some(v) => Some(parse_weights_array(v, &format!("glb mesh {mi} weights"), targets)?),
    };
    if let Some(v) = node.get("weights") {
        if !v.is_null() {
            return parse_weights_array(v, &format!("glb node {idx} weights"), targets);
        }
    }
    Ok(mesh_w.unwrap_or_else(|| vec![0.0; targets]))
}

fn load_skins(doc: &Value, reader: &Reader, node_count: usize) -> Result<Vec<Skin>, String> {
    let mut out = Vec::new();
    for (si, s) in array_field(doc, "skins")?.iter().enumerate() {
        if !s.is_object() {
            return Err(format!("glb skin {si} must be an object"));
        }
        reject_extensions(s, &format!("glb skin {si}"))?;
        let joints_v = s
            .get("joints")
            .ok_or_else(|| format!("glb skin {si} has no joints"))?
            .as_array()
            .ok_or_else(|| format!("glb skin {si} joints must be an array"))?;
        if joints_v.is_empty() {
            return Err(format!("glb skin {si} joints must not be empty"));
        }
        if joints_v.len() > MAX_SKIN_JOINTS {
            return Err(format!(
                "glb skin {si} has {} joints, above the {MAX_SKIN_JOINTS} limit",
                joints_v.len()
            ));
        }
        let mut joints: Vec<usize> = Vec::with_capacity(joints_v.len());
        for (ji, v) in joints_v.iter().enumerate() {
            let n = v
                .as_u64()
                .ok_or_else(|| format!("glb skin {si} joint {ji} must be a non-negative integer"))?
                as usize;
            if n >= node_count {
                return Err(format!(
                    "glb skin {si} joint {ji} node {n} is out of range ({node_count} node(s))"
                ));
            }
            if joints.contains(&n) {
                return Err(format!("glb skin {si} lists joint node {n} more than once"));
            }
            joints.push(n);
        }
        let mut inverse_bind = vec![IDENTITY; joints.len()];
        if let Some(ibm) = s.get("inverseBindMatrices") {
            if !ibm.is_null() {
                let idx = ibm
                    .as_u64()
                    .ok_or_else(|| format!("glb skin {si} inverseBindMatrices must be an accessor index"))?
                    as usize;
                let ty = reader.accessor_type(idx, &format!("skin {si} inverseBindMatrices"))?;
                if ty != "MAT4" {
                    return Err(format!(
                        "glb skin {si} inverseBindMatrices accessor {idx} has type {ty:?}, expected MAT4"
                    ));
                }
                let vals = reader.floats(idx, 16, &format!("skin {si} inverseBindMatrices"))?;
                let cnt = vals.len() / 16;
                if cnt != joints.len() {
                    return Err(format!(
                        "glb skin {si} inverseBindMatrices has count {cnt}, expected {} (one per joint)",
                        joints.len()
                    ));
                }
                for (k, val) in vals.iter().enumerate() {
                    if !val.is_finite() {
                        return Err(format!("glb skin {si} inverseBindMatrices entry {k} is not finite"));
                    }
                }
                for (j, slot) in inverse_bind.iter_mut().enumerate() {
                    slot.copy_from_slice(&vals[j * 16..j * 16 + 16]);
                }
            }
        }
        let skeleton = match s.get("skeleton") {
            None | Some(Value::Null) => None,
            Some(v) => {
                let n = v
                    .as_u64()
                    .ok_or_else(|| format!("glb skin {si} skeleton must be a node index"))?
                    as usize;
                if n >= node_count {
                    return Err(format!(
                        "glb skin {si} skeleton node {n} is out of range ({node_count} node(s))"
                    ));
                }
                Some(n)
            }
        };
        out.push(Skin { joints, inverse_bind, skeleton });
    }
    Ok(out)
}

fn validate_and_normalize_weights(w: &mut [[f32; 4]], what: &str) -> Result<(), String> {
    for (i, row) in w.iter_mut().enumerate() {
        let mut sum = 0.0f32;
        for c in 0..4 {
            let v = row[c];
            if !v.is_finite() {
                return Err(format!("{what} vertex {i} weight {c} is not finite"));
            }
            if v < 0.0 {
                return Err(format!("{what} vertex {i} weight {c} is negative ({v})"));
            }
            sum += v;
        }
        if !sum.is_finite() || !(sum > 0.0) {
            return Err(format!("{what} vertex {i} weights sum to {sum} (expected > 0)"));
        }
        for c in 0..4 {
            row[c] /= sum;
        }
    }
    Ok(())
}

fn validate_joint_indices(prim: &Prim, skin: &Skin, what: &str) -> Result<(), String> {
    let Some(joints) = prim.joints.as_ref() else {
        return Ok(());
    };
    for (vi, row) in joints.iter().enumerate() {
        for c in 0..4 {
            let j = row[c] as usize;
            if j >= skin.joints.len() {
                return Err(format!(
                    "{what}: JOINTS_0 vertex {vi} joint {j} is out of range (skin has {} joint(s))",
                    skin.joints.len()
                ));
            }
        }
    }
    Ok(())
}

fn rest_worlds(nodes: &[Value], roots: &[usize]) -> Result<Vec<Option<[f32; 16]>>, String> {
    fn rec(
        nodes: &[Value],
        idx: usize,
        parent: [f32; 16],
        depth: usize,
        stack: &mut Vec<usize>,
        out: &mut Vec<Option<[f32; 16]>>,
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
        out[idx] = Some(world);
        if let Some(children) = node.get("children").and_then(|c| c.as_array()) {
            stack.push(idx);
            for c in children {
                let ci = c
                    .as_u64()
                    .ok_or_else(|| format!("glb node {idx} has a non-integer child index"))?
                    as usize;
                rec(nodes, ci, world, depth + 1, stack, out)?;
            }
            stack.pop();
        }
        Ok(())
    }
    let mut out = vec![None; nodes.len()];
    let mut stack = Vec::new();
    for &r in roots {
        rec(nodes, r, IDENTITY, 0, &mut stack, &mut out)?;
    }
    Ok(out)
}

fn m4_point(m: &[f32; 16], p: [f32; 3]) -> [f32; 3] {
    [
        m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
        m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
        m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
    ]
}

/// Inverse-transpose of a column-major affine matrix's upper 3x3; falls back to that upper 3x3
/// when the linear part is singular.
fn normal_matrix(m: &[f32; 16]) -> [[f32; 3]; 3] {
    let l = [[m[0], m[4], m[8]], [m[1], m[5], m[9]], [m[2], m[6], m[10]]];
    let c00 = l[1][1] * l[2][2] - l[1][2] * l[2][1];
    let c01 = -(l[1][0] * l[2][2] - l[1][2] * l[2][0]);
    let c02 = l[1][0] * l[2][1] - l[1][1] * l[2][0];
    let det = l[0][0] * c00 + l[0][1] * c01 + l[0][2] * c02;
    if det.abs() < 1e-12 {
        return l;
    }
    let cof = [
        [c00, c01, c02],
        [
            -(l[0][1] * l[2][2] - l[0][2] * l[2][1]),
            l[0][0] * l[2][2] - l[0][2] * l[2][0],
            -(l[0][0] * l[2][1] - l[0][1] * l[2][0]),
        ],
        [
            l[0][1] * l[1][2] - l[0][2] * l[1][1],
            -(l[0][0] * l[1][2] - l[0][2] * l[1][0]),
            l[0][0] * l[1][1] - l[0][1] * l[1][0],
        ],
    ];
    let inv = 1.0 / det;
    let mut n = [[0.0f32; 3]; 3];
    for i in 0..3 {
        for j in 0..3 {
            n[i][j] = cof[i][j] * inv;
        }
    }
    n
}

fn apply_normal(nm: &[[f32; 3]; 3], n: [f32; 3]) -> [f32; 3] {
    [
        nm[0][0] * n[0] + nm[0][1] * n[1] + nm[0][2] * n[2],
        nm[1][0] * n[0] + nm[1][1] * n[1] + nm[1][2] * n[2],
        nm[2][0] * n[0] + nm[2][1] * n[1] + nm[2][2] * n[2],
    ]
}

/// Evaluate local morph (base + sum weight_i * delta_i) and then optional joint skinning
/// (jointMatrix_i = world(joint_i) * IBM_i). Flat-normal primitives recompute face normals from
/// the deformed positions.
fn compute_deform(prim: &Prim, weights: &[f32], skin_mats: Option<&[[f32; 16]]>) -> Result<Deform, String> {
    if !prim.morph_targets.is_empty() && weights.len() != prim.morph_targets.len() {
        return Err(format!(
            "glb primitive {:?} has {} morph target(s) but {} weight(s)",
            prim.name,
            prim.morph_targets.len(),
            weights.len()
        ));
    }
    let count = prim.positions.len() / 3;
    let mut positions = vec![0.0f32; count * 3];
    let mut normals = vec![0.0f32; count * 3];
    for i in 0..count {
        let mut p = [prim.positions[i * 3], prim.positions[i * 3 + 1], prim.positions[i * 3 + 2]];
        let mut n = [prim.normals[i * 3], prim.normals[i * 3 + 1], prim.normals[i * 3 + 2]];
        for (ti, mt) in prim.morph_targets.iter().enumerate() {
            let w = weights[ti];
            if w == 0.0 {
                continue;
            }
            p[0] += w * mt.positions[i * 3];
            p[1] += w * mt.positions[i * 3 + 1];
            p[2] += w * mt.positions[i * 3 + 2];
            if let Some(mn) = mt.normals.as_ref() {
                n[0] += w * mn[i * 3];
                n[1] += w * mn[i * 3 + 1];
                n[2] += w * mn[i * 3 + 2];
            }
        }
        positions[i * 3] = p[0];
        positions[i * 3 + 1] = p[1];
        positions[i * 3 + 2] = p[2];
        normals[i * 3] = n[0];
        normals[i * 3 + 1] = n[1];
        normals[i * 3 + 2] = n[2];
    }
    if let Some(mats) = skin_mats {
        let joints = prim
            .joints
            .as_ref()
            .ok_or_else(|| format!("glb primitive {:?} is skinned but has no JOINTS_0/WEIGHTS_0", prim.name))?;
        let vweights = prim
            .weights
            .as_ref()
            .ok_or_else(|| format!("glb primitive {:?} is skinned but has no JOINTS_0/WEIGHTS_0", prim.name))?;
        if joints.len() != count || vweights.len() != count {
            return Err(format!("glb primitive {:?} skin attribute count mismatch", prim.name));
        }
        let nms: Vec<[[f32; 3]; 3]> = mats.iter().map(|m| normal_matrix(m)).collect();
        for i in 0..count {
            let p = [positions[i * 3], positions[i * 3 + 1], positions[i * 3 + 2]];
            let n = [normals[i * 3], normals[i * 3 + 1], normals[i * 3 + 2]];
            let mut sp = [0.0f32; 3];
            let mut sn = [0.0f32; 3];
            for c in 0..4 {
                let w = vweights[i][c];
                if w == 0.0 {
                    continue;
                }
                let ji = joints[i][c] as usize;
                let m = mats.get(ji).ok_or_else(|| {
                    format!("glb primitive {:?} vertex {i} joint {ji} is out of range", prim.name)
                })?;
                let tp = m4_point(m, p);
                let tn = apply_normal(&nms[ji], n);
                for k in 0..3 {
                    sp[k] += w * tp[k];
                    sn[k] += w * tn[k];
                }
            }
            positions[i * 3] = sp[0];
            positions[i * 3 + 1] = sp[1];
            positions[i * 3 + 2] = sp[2];
            normals[i * 3] = sn[0];
            normals[i * 3 + 1] = sn[1];
            normals[i * 3 + 2] = sn[2];
        }
    }
    if prim.flat_normals {
        for tri in prim.indices.chunks_exact(3) {
            let i0 = tri[0] as usize;
            let i1 = tri[1] as usize;
            let i2 = tri[2] as usize;
            if i0 >= count || i1 >= count || i2 >= count {
                continue;
            }
            let p = [
                [positions[i0 * 3], positions[i0 * 3 + 1], positions[i0 * 3 + 2]],
                [positions[i1 * 3], positions[i1 * 3 + 1], positions[i1 * 3 + 2]],
                [positions[i2 * 3], positions[i2 * 3 + 1], positions[i2 * 3 + 2]],
            ];
            let fnm = face_normal(p);
            for &vi in &[i0, i1, i2] {
                normals[vi * 3] = fnm[0];
                normals[vi * 3 + 1] = fnm[1];
                normals[vi * 3 + 2] = fnm[2];
            }
        }
    } else {
        for i in 0..count {
            let n = normalize([normals[i * 3], normals[i * 3 + 1], normals[i * 3 + 2]]);
            normals[i * 3] = n[0];
            normals[i * 3 + 1] = n[1];
            normals[i * 3 + 2] = n[2];
        }
    }
    Ok(Deform { positions, normals })
}

fn check_deform_instances(insts: &[Inst]) -> Result<(), String> {
    for (i, inst) in insts.iter().enumerate() {
        if inst.deform.is_none() {
            continue;
        }
        for (j, other) in insts.iter().enumerate() {
            if i != j && other.prim == inst.prim {
                return Err(format!(
                    "glb primitive {:?} has deform data and is drawn by more than one node instance (shared vertex buffer conflict)",
                    inst.name
                ));
            }
        }
    }
    Ok(())
}

/// Evaluate a weights channel at time t. Output layout is keys*T (LINEAR/STEP) or
/// keys*[in_tangent(T), value(T), out_tangent(T)] (CUBICSPLINE); no normalization.
fn eval_weights(t: f32, times: &[f32], out: &[f32], interp: Interp, targets: usize) -> Vec<f32> {
    let n = times.len();
    let mut v = vec![0.0f32; targets];
    if n == 0 || targets == 0 {
        return v;
    }
    let key = |k: usize| -> Vec<f32> {
        let base = match interp {
            Interp::CubicSpline => k * 3 * targets + targets,
            Interp::Linear | Interp::Step => k * targets,
        };
        (0..targets).map(|c| out.get(base + c).copied().unwrap_or(0.0)).collect()
    };
    if t < times[0] {
        return key(0);
    }
    if t >= times[n - 1] {
        return key(n - 1);
    }
    let mut i = 0usize;
    while i + 1 < n && times[i + 1] <= t {
        i += 1;
    }
    if i >= n - 1 {
        return key(n - 1);
    }
    let dt = times[i + 1] - times[i];
    let u = if dt > 0.0 { (t - times[i]) / dt } else { 0.0 };
    match interp {
        Interp::Step => return key(i),
        Interp::Linear => {
            let a = key(i);
            let b = key(i + 1);
            for c in 0..targets {
                v[c] = a[c] + (b[c] - a[c]) * u;
            }
        }
        Interp::CubicSpline => {
            let u2 = u * u;
            let u3 = u2 * u;
            let h00 = 2.0 * u3 - 3.0 * u2 + 1.0;
            let h10 = u3 - 2.0 * u2 + u;
            let h01 = -2.0 * u3 + 3.0 * u2;
            let h11 = u3 - u2;
            let b0 = i * 3 * targets;
            let b1 = (i + 1) * 3 * targets;
            for c in 0..targets {
                let v0 = out.get(b0 + targets + c).copied().unwrap_or(0.0);
                let out_t0 = out.get(b0 + 2 * targets + c).copied().unwrap_or(0.0);
                let v1 = out.get(b1 + targets + c).copied().unwrap_or(0.0);
                let in_t1 = out.get(b1 + c).copied().unwrap_or(0.0);
                v[c] = h00 * v0 + h10 * dt * out_t0 + h01 * v1 + h11 * dt * in_t1;
            }
        }
    }
    v
}

fn load_animations(
    doc: &Value,
    reader: &Reader,
    nodes: &[Value],
    node_targets: &[usize],
) -> Result<Vec<Animation>, String> {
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
                "SCALAR" => 0usize,
                other => {
                    return Err(format!(
                        "glb {what} output accessor {out_idx} has type {other:?}, expected VEC3, VEC4 or SCALAR (weights)"
                    ))
                }
            };
            let output = reader.floats(out_idx, comps.max(1), &format!("{what} output"))?;
            if comps != 0 {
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
                    "weights" => AnimPath::Weights,
                    other => {
                        return Err(format!(
                            "glb animation {ai} channel {ci} target path {other:?} is not supported (use translation, rotation, scale or weights)"
                        ))
                    }
                },
                Some(_) => return Err(format!("glb animation {ai} channel {ci} target path must be a string")),
                None => return Err(format!("glb animation {ai} channel {ci} target path is required")),
            };
            if path != AnimPath::Weights && nodes[node].get("matrix").is_some() {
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
            if path == AnimPath::Weights {
                let targets = node_targets.get(node).copied().unwrap_or(0);
                if targets == 0 {
                    return Err(format!(
                        "glb animation {ai} channel {ci} target path \"weights\" refers to node {node}, which has no morph targets (weights channel rejected)"
                    ));
                }
                if comps != 0 {
                    return Err(format!(
                        "glb animation {ai} channel {ci} target path \"weights\" needs a SCALAR output but sampler {si} is VEC{comps}"
                    ));
                }
                let keys = samplers[si].times.len();
                let want_elems = match samplers[si].interpolation {
                    Interp::CubicSpline => 3 * keys * targets,
                    Interp::Linear | Interp::Step => keys * targets,
                };
                let have = samplers[si].output.len();
                if have != want_elems {
                    return Err(format!(
                        "glb animation {ai} channel {ci} weights output has count {have}, expected {want_elems} for {keys} key(s) and {targets} target(s) ({:?})",
                        samplers[si].interpolation
                    ));
                }
                for (k, v) in samplers[si].output.iter().enumerate() {
                    if !v.is_finite() {
                        return Err(format!("glb animation {ai} channel {ci} weights output[{k}] is not finite"));
                    }
                }
            } else if comps != path.comps() {
                let got = match comps {
                    0 => "SCALAR".to_string(),
                    3 => "VEC3".to_string(),
                    4 => "VEC4".to_string(),
                    other => format!("VEC{other}"),
                };
                return Err(format!(
                    "glb animation {ai} channel {ci} path {:?} needs VEC{} output but sampler {si} is {got} (expected VEC3 or VEC4)",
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

fn quat_dot(a: [f32; 4], b: [f32; 4]) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
}

fn quat_normalized(q: [f32; 4]) -> [f32; 4] {
    let len2 = quat_dot(q, q);
    if !len2.is_finite() || len2 <= 1e-24 {
        return [0.0, 0.0, 0.0, 1.0];
    }
    let inv = 1.0 / len2.sqrt();
    [q[0] * inv, q[1] * inv, q[2] * inv, q[3] * inv]
}

impl AnimData {
    fn sample_channels(
        &self,
        anim_idx: usize,
        time: f32,
    ) -> (Vec<[f32; 3]>, Vec<[f32; 4]>, Vec<[f32; 3]>, Vec<Vec<f32>>) {
        let anim = &self.animations[anim_idx];
        let mut ts: Vec<[f32; 3]> = self.nodes.iter().map(|n| n.translation).collect();
        let mut rs: Vec<[f32; 4]> = self.nodes.iter().map(|n| n.rotation).collect();
        let mut ss: Vec<[f32; 3]> = self.nodes.iter().map(|n| n.scale).collect();
        let mut weights: Vec<Vec<f32>> = self.nodes.iter().map(|n| n.weights.clone()).collect();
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
                AnimPath::Weights => {
                    let targets = weights.get(ni).map(|w| w.len()).unwrap_or(0);
                    weights[ni] = eval_weights(time, &smp.times, &smp.output, smp.interpolation, targets);
                }
            }
        }
        (ts, rs, ss, weights)
    }

    /// Validate a ClipRef list and return the raw positive finite weight sum.
    pub fn validate_clips(&self, clips: &[ClipRef]) -> Result<f32, String> {
        if clips.is_empty() || clips.len() > 8 {
            return Err(format!("pose_blend needs 1..=8 clips (got {})", clips.len()));
        }
        let mut sum = 0.0f32;
        for (i, c) in clips.iter().enumerate() {
            if c.anim >= self.animations.len() {
                return Err(format!(
                    "pose_blend animation index {} is out of range ({} animation(s))",
                    c.anim,
                    self.animations.len()
                ));
            }
            if !c.time.is_finite() {
                return Err(format!("pose_blend clip {i} time must be a finite number (seconds)"));
            }
            if !c.weight.is_finite() || c.weight < 0.0 {
                return Err(format!("pose_blend clip {i} weight must be a finite number >= 0"));
            }
            sum += c.weight;
        }
        if !sum.is_finite() || sum <= 0.0 {
            return Err(format!("pose_blend clips need a positive finite weight sum (got {sum})"));
        }
        Ok(sum)
    }

    pub fn pose(&self, anim_idx: usize, time: f32, prims: &[Prim]) -> Result<Vec<Inst>, String> {
        if anim_idx >= self.animations.len() {
            return Err(format!(
                "glb animation index {anim_idx} is out of range ({} animation(s))",
                self.animations.len()
            ));
        }
        let (ts, rs, ss, weights) = self.sample_channels(anim_idx, time);
        self.assemble(&ts, &rs, &ss, &weights, prims)
    }

    fn pose_blend(&self, clips: &[ClipRef], sum: f32, prims: &[Prim]) -> Result<Vec<Inst>, String> {
        let n = self.nodes.len();
        let mut samples = Vec::with_capacity(clips.len());
        for clip in clips.iter() {
            samples.push(self.sample_channels(clip.anim, clip.time));
        }
        let wnorm: Vec<f32> = clips.iter().map(|c| c.weight / sum).collect();
        let ref_ci = clips.iter().position(|c| c.weight > 0.0).unwrap_or(0);
        let mut ts: Vec<[f32; 3]> = vec![[0.0; 3]; n];
        let mut rs: Vec<[f32; 4]> = vec![[0.0, 0.0, 0.0, 1.0]; n];
        let mut ss: Vec<[f32; 3]> = vec![[0.0; 3]; n];
        let mut weights: Vec<Vec<f32>> = vec![Vec::new(); n];
        for ni in 0..n {
            let mut t = [0.0f32; 3];
            let mut s = [0.0f32; 3];
            for (ci, sample) in samples.iter().enumerate() {
                let w = wnorm[ci];
                let (sts, _, sss, _) = sample;
                for c in 0..3 {
                    t[c] += sts[ni][c] * w;
                    s[c] += sss[ni][c] * w;
                }
            }
            ts[ni] = t;
            ss[ni] = s;

            let (_, ref_rs, _, _) = &samples[ref_ci];
            let q_ref = quat_normalized(ref_rs[ni]);
            let mut acc = [0.0f32; 4];
            for (ci, sample) in samples.iter().enumerate() {
                let w = wnorm[ci];
                if w == 0.0 {
                    continue;
                }
                let (_, srs, _, _) = sample;
                let mut q = quat_normalized(srs[ni]);
                if quat_dot(q, q_ref) < 0.0 {
                    for c in 0..4 {
                        q[c] = -q[c];
                    }
                }
                for c in 0..4 {
                    acc[c] += q[c] * w;
                }
            }
            rs[ni] = if quat_dot(acc, acc) > 1e-12 { quat_normalized(acc) } else { q_ref };

            let base_len = samples[0].3[ni].len();
            for (ci, sample) in samples.iter().enumerate().skip(1) {
                let got = sample.3[ni].len();
                if got != base_len {
                    return Err(format!(
                        "pose_blend: morph weights length mismatch on node {:?} (clip {} has {}, clip 0 has {})",
                        self.nodes[ni].name, ci, got, base_len
                    ));
                }
            }
            let mut wv = vec![0.0f32; base_len];
            for (ci, sample) in samples.iter().enumerate() {
                let w = wnorm[ci];
                let (_, _, _, sws) = sample;
                for k in 0..base_len {
                    wv[k] += sws[ni][k] * w;
                }
            }
            weights[ni] = wv;
        }
        self.assemble(&ts, &rs, &ss, &weights, prims)
    }

    fn assemble(
        &self,
        ts: &[[f32; 3]],
        rs: &[[f32; 4]],
        ss: &[[f32; 3]],
        weights: &[Vec<f32>],
        prims: &[Prim],
    ) -> Result<Vec<Inst>, String> {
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
            if let Some(si) = node.skin {
                let skin = self.skins.get(si).ok_or_else(|| format!("glb node {:?} skin {si} is out of range", node.name))?;
                let mut mats: Vec<[f32; 16]> = Vec::with_capacity(skin.joints.len());
                for (ji, &jn) in skin.joints.iter().enumerate() {
                    let wi = self
                        .by_gltf
                        .get(jn)
                        .copied()
                        .flatten()
                        .ok_or_else(|| format!("glb skin {si} joint node {jn} is not reachable from scene 0"))?;
                    mats.push(mat_mul(&worlds[wi], &skin.inverse_bind[ji]));
                }
                for (pi, prim_idx) in node.prims.iter() {
                    let prim = prims
                        .get(*prim_idx)
                        .ok_or_else(|| format!("glb primitive index {prim_idx} is out of range"))?;
                    let deform = compute_deform(prim, &weights[ni], Some(&mats))?;
                    out.push(Inst {
                        name: format!("{}/{}", node.name, pi),
                        prim: *prim_idx,
                        pos: [0.0, 0.0, 0.0],
                        rot: [0.0, 0.0, 0.0],
                        scale: [1.0, 1.0, 1.0],
                        deform: Some(deform),
                    });
                }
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
                let prim = prims
                    .get(*prim_idx)
                    .ok_or_else(|| format!("glb primitive index {prim_idx} is out of range"))?;
                let deform = if prim.morph_targets.is_empty() {
                    None
                } else {
                    Some(compute_deform(prim, &weights[ni], None)?)
                };
                out.push(Inst {
                    name: format!("{}/{}", node.name, pi),
                    prim: *prim_idx,
                    pos,
                    rot,
                    scale: s,
                    deform,
                });
            }
        }
        check_deform_instances(&out)?;
        Ok(out)
    }
}

fn node_skin_index(node: &Value, idx: usize, skins: &[Skin]) -> Result<Option<usize>, String> {
    match node.get("skin") {
        None | Some(Value::Null) => Ok(None),
        Some(v) => {
            let si = v
                .as_u64()
                .ok_or_else(|| format!("glb node {idx} skin must be a non-negative integer"))?
                as usize;
            if si >= skins.len() {
                return Err(format!(
                    "glb node {idx} points at skin {si}, but the file has only {} skin(s)",
                    skins.len()
                ));
            }
            Ok(Some(si))
        }
    }
}

fn check_prim_skin_attrs(
    prim: &Prim,
    node_idx: usize,
    skin_idx: Option<usize>,
    skins: &[Skin],
    mesh_idx: u64,
    prim_idx: usize,
) -> Result<(), String> {
    match skin_idx {
        Some(si) => {
            if prim.joints.is_none() || prim.weights.is_none() {
                return Err(format!(
                    "glb node {node_idx} uses skin {si} but mesh {mesh_idx} primitive {prim_idx} has no JOINTS_0/WEIGHTS_0"
                ));
            }
            let skin = skins.get(si).ok_or_else(|| format!("glb skin {si} is missing"))?;
            validate_joint_indices(
                prim,
                skin,
                &format!("glb mesh {mesh_idx} primitive {prim_idx}"),
            )?;
        }
        None => {
            if prim.joints.is_some() || prim.weights.is_some() {
                return Err(format!(
                    "glb mesh {mesh_idx} primitive {prim_idx} has JOINTS_0/WEIGHTS_0 but node {node_idx} has no skin"
                ));
            }
        }
    }
    Ok(())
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
    mesh_targets: &[usize],
    skins: &[Skin],
) -> Result<(), String> {
    if depth > MAX_DEPTH {
        return Err(format!("glb node tree is deeper than {MAX_DEPTH} levels (possible cycle)"));
    }
    if stack.contains(&idx) {
        return Err(format!("glb node {idx} appears twice in its own ancestor chain"));
    }
    let node = nodes.get(idx).ok_or_else(|| format!("glb node index {idx} is out of range"))?;
    let (matrix, translation, rotation, scale) = node_local(node, idx)?;
    let skin_idx = node_skin_index(node, idx, skins)?;
    let name = node
        .get("name")
        .and_then(|n| n.as_str())
        .map(|n| n.to_string())
        .unwrap_or_else(|| format!("node{idx}"));
    let mut node_prims: Vec<(usize, usize)> = Vec::new();
    let mut node_weights: Vec<f32> = Vec::new();
    if let Some(mi) = node.get("mesh").and_then(|m| m.as_u64()) {
        let mesh = meshes
            .get(mi as usize)
            .ok_or_else(|| format!("glb node {idx} points at mesh {mi}, which does not exist"))?;
        let prims = mesh
            .get("primitives")
            .and_then(|p| p.as_array())
            .ok_or_else(|| format!("glb mesh {mi} has no primitives"))?;
        let mesh_name = mesh.get("name").and_then(|n| n.as_str()).unwrap_or("mesh").to_string();
        let targets = mesh_targets.get(mi as usize).copied().unwrap_or(0);
        node_weights = resolve_node_weights(node, idx, mesh, mi as usize, targets)?;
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
            check_prim_skin_attrs(&out.prims[prim_idx], idx, skin_idx, skins, mi, pi)?;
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
        skin: skin_idx,
        weights: node_weights,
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
                mesh_targets,
                skins,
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
    mesh_targets: &[usize],
    skins: &[Skin],
    worlds: Option<&[Option<[f32; 16]>]>,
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
    let skin_idx = node_skin_index(node, idx, skins)?;
    let name = node.get("name").and_then(|n| n.as_str()).map(|n| n.to_string()).unwrap_or_else(|| format!("node{idx}"));

    if let Some(mi) = node.get("mesh").and_then(|m| m.as_u64()) {
        let mesh = meshes
            .get(mi as usize)
            .ok_or_else(|| format!("glb node {idx} points at mesh {mi}, which does not exist"))?;
        let (pos, rot, scale) = if skin_idx.is_some() {
            ([0.0f32; 3], [0.0f32; 3], [1.0f32; 3])
        } else {
            decompose(&world)?
        };
        let prims = mesh
            .get("primitives")
            .and_then(|p| p.as_array())
            .ok_or_else(|| format!("glb mesh {mi} has no primitives"))?;
        let mesh_name = mesh.get("name").and_then(|n| n.as_str()).unwrap_or("mesh").to_string();
        let targets = mesh_targets.get(mi as usize).copied().unwrap_or(0);
        let weights = resolve_node_weights(node, idx, mesh, mi as usize, targets)?;
        let build_scale = if skin_idx.is_some() { [1.0, 1.0, 1.0] } else { scale };
        let skin_mats: Option<Vec<[f32; 16]>> = match skin_idx {
            Some(si) => {
                let skin = skins.get(si).ok_or_else(|| format!("glb skin {si} is missing"))?;
                let mut mats = Vec::with_capacity(skin.joints.len());
                for (ji, &jn) in skin.joints.iter().enumerate() {
                    let w = worlds
                        .and_then(|ws| ws.get(jn).copied().flatten())
                        .ok_or_else(|| format!("glb skin {si} joint node {jn} is not reachable from scene 0"))?;
                    mats.push(mat_mul(&w, &skin.inverse_bind[ji]));
                }
                Some(mats)
            }
            None => None,
        };
        for (pi, prim) in prims.iter().enumerate() {
            let mut key = format!("{mi}:{pi}");
            for f in build_scale.iter().chain(pos.iter()).chain(rot.iter()) {
                key.push_str(&format!(":{:08x}", f.to_bits()));
            }
            let prim_idx = match cache.iter().find(|(k, _)| *k == key) {
                Some((_, i)) => *i,
                None => {
                    let built = build_prim(&mesh_name, pi, prim, materials, reader, build_scale)?;
                    out.prims.push(built);
                    let i = out.prims.len() - 1;
                    cache.push((key, i));
                    i
                }
            };
            check_prim_skin_attrs(&out.prims[prim_idx], idx, skin_idx, skins, mi, pi)?;
            let p = &out.prims[prim_idx];
            let deform = if let Some(ref mats) = skin_mats {
                Some(compute_deform(p, &weights, Some(mats))?)
            } else if !p.morph_targets.is_empty() {
                Some(compute_deform(p, &weights, None)?)
            } else {
                None
            };
            out.nodes.push(Inst { name: format!("{name}/{pi}"), prim: prim_idx, pos, rot, scale, deform });
        }
    }

    if let Some(children) = node.get("children").and_then(|c| c.as_array()) {
        stack.push(idx);
        for c in children {
            let ci = c.as_u64().ok_or_else(|| format!("glb node {idx} has a non-integer child index"))? as usize;
            walk(
                nodes,
                meshes,
                materials,
                reader,
                ci,
                world,
                depth + 1,
                out,
                cache,
                stack,
                mesh_targets,
                skins,
                worlds,
            )?;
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
    let attrs = prim
        .get("attributes")
        .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} has no attributes"))?;
    if let Some(attrs_obj) = attrs.as_object() {
        for k in attrs_obj.keys() {
            if (k.starts_with("JOINTS_") && k != "JOINTS_0") || (k.starts_with("WEIGHTS_") && k != "WEIGHTS_0") {
                return Err(format!(
                    "glb mesh {mesh_name:?} primitive {prim_index} uses {k}; JOINTS_1/WEIGHTS_1 (more than 4 influences per vertex) is not supported"
                ));
            }
        }
    }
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
    let has_j = attrs.get("JOINTS_0").is_some();
    let has_w = attrs.get("WEIGHTS_0").is_some();
    if has_j != has_w {
        return Err(format!(
            "glb mesh {mesh_name:?} primitive {prim_index} must carry JOINTS_0 and WEIGHTS_0 together"
        ));
    }
    let mut joints_v: Option<Vec<[u16; 4]>> = None;
    let mut weights_v: Option<Vec<[f32; 4]>> = None;
    if has_j {
        let ji = attrs
            .get("JOINTS_0")
            .and_then(|v| v.as_u64())
            .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} JOINTS_0 is not an integer accessor"))?
            as usize;
        let j = reader.joints4(ji, "JOINTS_0")?;
        if j.len() != count {
            return Err(format!(
                "glb mesh {mesh_name:?} primitive {prim_index} JOINTS_0 has count {}, expected {count} (one per vertex)",
                j.len()
            ));
        }
        let wi = attrs
            .get("WEIGHTS_0")
            .and_then(|v| v.as_u64())
            .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} WEIGHTS_0 is not an integer accessor"))?
            as usize;
        let mut w = reader.weights4(wi, "WEIGHTS_0")?;
        if w.len() != count {
            return Err(format!(
                "glb mesh {mesh_name:?} primitive {prim_index} WEIGHTS_0 has count {}, expected {count} (one per vertex)",
                w.len()
            ));
        }
        validate_and_normalize_weights(
            &mut w,
            &format!("glb mesh {mesh_name:?} primitive {prim_index} WEIGHTS_0"),
        )?;
        joints_v = Some(j);
        weights_v = Some(w);
    }
    let mut morph_targets: Vec<MorphTarget> = Vec::new();
    if let Some(t) = prim.get("targets") {
        if !t.is_null() {
            let arr = t
                .as_array()
                .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} targets must be an array"))?;
            if arr.len() > MAX_MORPH_TARGETS {
                return Err(format!(
                    "glb mesh {mesh_name:?} primitive {prim_index} has {} morph targets, above the {MAX_MORPH_TARGETS} limit",
                    arr.len()
                ));
            }
            for (ti, tgt) in arr.iter().enumerate() {
                if !tgt.is_object() {
                    return Err(format!(
                        "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} must be an object"
                    ));
                }
                reject_extensions(tgt, &format!("glb mesh {mesh_name:?} primitive {prim_index} morph target {ti}"))?;
                if let Some(obj) = tgt.as_object() {
                    for key in obj.keys() {
                        if key != "POSITION" && key != "NORMAL" && key != "TANGENT" {
                            return Err(format!(
                                "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} uses unsupported attribute {key:?} (only POSITION/NORMAL deltas, TANGENT ignored)"
                            ));
                        }
                    }
                }
                let read_delta = |field: &str| -> Result<Vec<f32>, String> {
                    let aidx = tgt
                        .get(field)
                        .ok_or_else(|| format!("morph target {ti} {field} is missing"))?
                        .as_u64()
                        .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} {field} is not an integer accessor"))?
                        as usize;
                    let ty = reader.accessor_type(aidx, &format!("morph target {ti} {field}"))?;
                    if ty != "VEC3" {
                        return Err(format!(
                            "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} {field} accessor {aidx} has type {ty:?}, expected VEC3"
                        ));
                    }
                    let vals = reader.floats(aidx, 3, &format!("morph target {ti} {field}"))?;
                    if vals.len() != count * 3 {
                        return Err(format!(
                            "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} {field} has count {}, expected {count} (one per vertex)",
                            vals.len() / 3
                        ));
                    }
                    for (k, v) in vals.iter().enumerate() {
                        if !v.is_finite() {
                            return Err(format!(
                                "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} {field}[{k}] is not finite"
                            ));
                        }
                    }
                    Ok(vals)
                };
                let target_positions = if tgt.get("POSITION").is_some() {
                    read_delta("POSITION")?
                } else {
                    vec![0.0f32; count * 3]
                };
                let target_normals = if tgt.get("NORMAL").is_some() {
                    Some(read_delta("NORMAL")?)
                } else {
                    None
                };
                if let Some(tan) = tgt.get("TANGENT") {
                    if !tan.is_null() {
                        let aidx = tan
                            .as_u64()
                            .ok_or_else(|| format!("glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} TANGENT is not an integer accessor"))?
                            as usize;
                        let ty = reader.accessor_type(aidx, &format!("morph target {ti} TANGENT"))?;
                        if ty != "VEC3" {
                            return Err(format!(
                                "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} TANGENT accessor {aidx} has type {ty:?}, expected VEC3"
                            ));
                        }
                        let vals = reader.floats(aidx, 3, &format!("morph target {ti} TANGENT"))?;
                        if vals.len() != count * 3 {
                            return Err(format!(
                                "glb mesh {mesh_name:?} primitive {prim_index} morph target {ti} TANGENT has count {}, expected {count} (one per vertex)",
                                vals.len() / 3
                            ));
                        }
                    }
                }
                morph_targets.push(MorphTarget { positions: target_positions, normals: target_normals });
            }
        }
    }
    // node scale is baked in here: the engine's draw applies rotation and translation only
    for i in 0..count {
        for a in 0..3 {
            positions[i * 3 + a] *= scale[a];
        }
    }
    for mt in morph_targets.iter_mut() {
        for i in 0..count {
            for a in 0..3 {
                mt.positions[i * 3 + a] *= scale[a];
            }
        }
        if let Some(mn) = mt.normals.as_mut() {
            for i in 0..count {
                for a in 0..3 {
                    mn[i * 3 + a] /= scale[a];
                }
            }
        }
    }

    let mut normals = match attrs.get("NORMAL").and_then(|v| v.as_u64()) {
        Some(n) => reader.floats(n as usize, 3, "NORMAL")?,
        None => Vec::new(),
    };
    let has_normals = normals.len() >= count * 3;
    if has_normals {
        // inverse-transpose of the baked scale. When morph NORMAL deltas exist, base and delta
        // must share the same scale correction before compute_deform adds and normalises them;
        // pre-normalising the base would skew scaled morph normals.
        let morph_normals = morph_targets.iter().any(|mt| mt.normals.is_some());
        for i in 0..count {
            let mut n = [0.0f32; 3];
            for a in 0..3 {
                n[a] = normals[i * 3 + a] / scale[a];
            }
            if !morph_normals {
                n = normalize(n);
            }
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

    let flat_normals = !has_normals;
    if !has_normals {
        // flat normals: three unique vertices per triangle, so the shading is unambiguous.
        // JOINTS/WEIGHTS and morph deltas follow the same original vertex index as POSITION.
        let mut nrm: Vec<f32> = Vec::with_capacity(indices.len() * 3);
        let mut idx: Vec<u32> = Vec::with_capacity(indices.len());
        let mut vpos: Vec<f32> = Vec::with_capacity(indices.len() * 3);
        let mut vuv: Option<Vec<f32>> =
            uv.as_ref().map(|_| Vec::with_capacity(indices.len() * 2));
        let mut vjoints: Option<Vec<[u16; 4]>> =
            joints_v.as_ref().map(|_| Vec::with_capacity(indices.len()));
        let mut vweights: Option<Vec<[f32; 4]>> =
            weights_v.as_ref().map(|_| Vec::with_capacity(indices.len()));
        let mut vmorph_pos: Vec<Vec<f32>> = morph_targets
            .iter()
            .map(|_| Vec::with_capacity(indices.len() * 3))
            .collect();
        let mut vmorph_nrm: Vec<Option<Vec<f32>>> = morph_targets
            .iter()
            .map(|mt| mt.normals.as_ref().map(|_| Vec::with_capacity(indices.len() * 3)))
            .collect();
        for (t, tri) in indices.chunks(3).enumerate() {
            let p = [
                [positions[tri[0] as usize * 3], positions[tri[0] as usize * 3 + 1], positions[tri[0] as usize * 3 + 2]],
                [positions[tri[1] as usize * 3], positions[tri[1] as usize * 3 + 1], positions[tri[1] as usize * 3 + 2]],
                [positions[tri[2] as usize * 3], positions[tri[2] as usize * 3 + 1], positions[tri[2] as usize * 3 + 2]],
            ];
            let n = face_normal(p);
            for k in 0..3 {
                let vi = tri[k] as usize;
                vpos.extend_from_slice(&p[k]);
                nrm.extend_from_slice(&n);
                if let (Some(src), Some(dst)) = (uv.as_ref(), vuv.as_mut()) {
                    dst.push(src[vi * 2]);
                    dst.push(src[vi * 2 + 1]);
                }
                if let (Some(src), Some(dst)) = (joints_v.as_ref(), vjoints.as_mut()) {
                    dst.push(src[vi]);
                }
                if let (Some(src), Some(dst)) = (weights_v.as_ref(), vweights.as_mut()) {
                    dst.push(src[vi]);
                }
                for (ti, mt) in morph_targets.iter().enumerate() {
                    vmorph_pos[ti].extend_from_slice(&mt.positions[vi * 3..vi * 3 + 3]);
                    if let (Some(sn), Some(dn)) = (mt.normals.as_ref(), vmorph_nrm[ti].as_mut()) {
                        dn.extend_from_slice(&sn[vi * 3..vi * 3 + 3]);
                    }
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
        joints_v = vjoints;
        weights_v = vweights;
        morph_targets = vmorph_pos
            .into_iter()
            .zip(vmorph_nrm.into_iter())
            .map(|(positions, normals)| MorphTarget { positions, normals })
            .collect();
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
        joints: joints_v,
        weights: weights_v,
        morph_targets,
        flat_normals,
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
    fn pose_blend_single_clip_matches_pose_bit_exact() {
        let scene = load("assets/gltf_anim.glb").expect("anim");
        for (anim, time, weight) in [(0usize, 0.37f32, 1.0f32), (0, 0.62, 3.5), (1, 0.5, 0.5), (2, 0.25, 2.0)] {
            let a = scene.pose(anim, time).expect("pose");
            let b = scene
                .pose_blend(&[ClipRef { anim, time, weight }])
                .expect("blend single");
            assert_eq!(a.len(), b.len());
            for (x, y) in a.iter().zip(b.iter()) {
                assert_eq!(x.name, y.name);
                assert_eq!(x.prim, y.prim);
                assert_eq!(x.pos, y.pos);
                assert_eq!(x.rot, y.rot);
                assert_eq!(x.scale, y.scale);
                match (&x.deform, &y.deform) {
                    (None, None) => {}
                    (Some(dx), Some(dy)) => {
                        assert_eq!(dx.positions, dy.positions);
                        assert_eq!(dx.normals, dy.normals);
                    }
                    _ => panic!("deform mismatch"),
                }
            }
        }
        // static files expose pose() nodes but refuse pose_blend
        let stat = load("assets/Box.glb").expect("static");
        let err = stat
            .pose_blend(&[ClipRef { anim: 0, time: 0.0, weight: 1.0 }])
            .expect_err("static blend");
        assert!(err.contains("static"), "{err}");
        assert_eq!(stat.pose(0, 0.0).expect("static pose").len(), stat.nodes.len());
    }

    #[test]
    fn pose_blend_weighted_average_trs_and_morph() {
        let anim = load("assets/gltf_anim.glb").expect("anim");
        // Move 0/1 + Spin 0/1 + Pulse 0/1 all weight 1 => each pair averages 50/50 after normalization.
        let clips = [
            ClipRef { anim: 0, time: 0.0, weight: 1.0 },
            ClipRef { anim: 0, time: 1.0, weight: 1.0 },
            ClipRef { anim: 1, time: 0.0, weight: 1.0 },
            ClipRef { anim: 1, time: 1.0, weight: 1.0 },
            ClipRef { anim: 2, time: 0.0, weight: 1.0 },
            ClipRef { anim: 2, time: 1.0, weight: 1.0 },
        ];
        let m = anim.pose_blend(&clips).expect("blend trs");
        assert_eq!(m.len(), 1);
        assert!(m[0].pos[0].abs() < 1e-5, "pos={:?}", m[0].pos);
        // every clip contributes its whole pose: 5 identity rotations + 1 90deg rotation at weight 1/6,
        // normalized nlerp angle = 0.246542 rad; Pulse scale = (1+1.5+4*1)/6 = 1.083333
        assert!((m[0].rot[2] - 0.2465422).abs() < 1e-4, "rot={:?}", m[0].rot);
        assert!((m[0].scale[0] - 6.5 / 6.0).abs() < 1e-5, "scale={:?}", m[0].scale);

        let spin = anim
            .pose_blend(&[
                ClipRef { anim: 1, time: 0.0, weight: 1.0 },
                ClipRef { anim: 1, time: 1.0, weight: 1.0 },
            ])
            .expect("spin pair");
        assert!((spin[0].rot[2] - std::f32::consts::FRAC_PI_4).abs() < 1e-4, "spin rot={:?}", spin[0].rot);
        let pulse = anim
            .pose_blend(&[
                ClipRef { anim: 2, time: 0.0, weight: 1.0 },
                ClipRef { anim: 2, time: 1.0, weight: 1.0 },
            ])
            .expect("pulse pair");
        assert!((pulse[0].scale[0] - 1.25).abs() < 1e-4, "pulse scale={:?}", pulse[0].scale);

        // weights are normalized: (2,2) and (1,3) must average differently
        let skewed = anim
            .pose_blend(&[
                ClipRef { anim: 0, time: 0.0, weight: 1.0 },
                ClipRef { anim: 0, time: 1.0, weight: 3.0 },
            ])
            .expect("skewed");
        assert!((skewed[0].pos[0] - 0.5).abs() < 1e-5, "x=-1*1/4 + 1*3/4 = 0.5, got {:?}", skewed[0].pos);

        let morph = load("assets/gltf_morph.glb").expect("morph");
        let mb = morph
            .pose_blend(&[
                ClipRef { anim: 0, time: 0.0, weight: 1.0 },
                ClipRef { anim: 0, time: 1.0, weight: 1.0 },
            ])
            .expect("morph blend");
        let d = mb[0].deform.as_ref().expect("morph deform");
        let (lo, hi) = bounds_of(d);
        assert!((lo[0] + 0.4).abs() < 1e-5 && (hi[0] - 0.8).abs() < 1e-5, "x {lo:?} {hi:?}");
        assert!((lo[1] + 0.4).abs() < 1e-5 && (hi[1] - 0.8).abs() < 1e-5, "y {lo:?} {hi:?}");
        // normalized weights (1,2) -> morph weights [2/3,2/3] -> shift 0.4*2/3
        let ms = morph
            .pose_blend(&[
                ClipRef { anim: 0, time: 0.0, weight: 1.0 },
                ClipRef { anim: 0, time: 1.0, weight: 2.0 },
            ])
            .expect("morph skew");
        let (lo, hi) = bounds_of(ms[0].deform.as_ref().unwrap());
        let shift = 0.4f32 * 2.0 / 3.0;
        assert!((lo[0] - (-0.6 + shift)).abs() < 1e-5 && (hi[0] - (0.6 + shift)).abs() < 1e-5, "skew x {lo:?} {hi:?}");
    }

    #[test]
    fn pose_blend_opposite_sign_quaternion_nlerp_takes_shortest_path() {
        let spin_idx = {
            let (doc, _) = asset_parts("gltf_anim.glb");
            doc["animations"]
                .as_array()
                .unwrap()
                .iter()
                .position(|a| a.get("name").and_then(|v| v.as_str()) == Some("Spin"))
                .unwrap()
        };
        let scene = mutate_asset("gltf_anim.glb", |doc, bin| {
            let spin = &doc["animations"][spin_idx];
            let out_acc = spin["samplers"][0]["output"].as_u64().unwrap() as usize;
            let acc = &doc["accessors"][out_acc];
            let bv = acc["bufferView"].as_u64().unwrap() as usize;
            let view = &doc["bufferViews"][bv];
            let off = view["byteOffset"].as_u64().unwrap_or(0) as usize
                + acc["byteOffset"].as_u64().unwrap_or(0) as usize;
            // second key is [0,0,s,s]; negate z and w -> same rotation, opposite hemisphere
            for byte_off in [off + 16 + 8, off + 16 + 12] {
                let old = f32::from_le_bytes([
                    bin[byte_off],
                    bin[byte_off + 1],
                    bin[byte_off + 2],
                    bin[byte_off + 3],
                ]);
                bin[byte_off..byte_off + 4].copy_from_slice(&(-old).to_le_bytes());
            }
        })
        .expect("mutated scene");
        let m = scene
            .pose_blend(&[
                ClipRef { anim: spin_idx, time: 0.0, weight: 1.0 },
                ClipRef { anim: spin_idx, time: 1.0, weight: 1.0 },
            ])
            .expect("opposite sign blend");
        assert!(
            (m[0].rot[2] - std::f32::consts::FRAC_PI_4).abs() < 1e-4,
            "shortest-path nlerp should be +45deg about Z, got {:?}",
            m[0].rot
        );
    }

    #[test]
    fn pose_blend_validation_and_normalization_errors() {
        let scene = load("assets/gltf_anim.glb").expect("anim");
        let ok = ClipRef { anim: 0, time: 0.0, weight: 1.0 };
        let cases: Vec<(Vec<ClipRef>, &str)> = vec![
            (vec![], "needs 1..=8"),
            (vec![ok; 9], "needs 1..=8"),
            (vec![ClipRef { anim: 9, ..ok }], "out of range"),
            (vec![ClipRef { time: f32::NAN, ..ok }], "time must be a finite"),
            (vec![ClipRef { time: f32::INFINITY, ..ok }], "time must be a finite"),
            (vec![ClipRef { weight: -0.1, ..ok }], "weight must be a finite"),
            (vec![ClipRef { weight: f32::NAN, ..ok }], "weight must be a finite"),
            (vec![ClipRef { weight: 0.0, ..ok }, ClipRef { anim: 1, weight: 0.0, ..ok }], "weight sum"),
        ];
        for (clips, needle) in cases {
            let err = scene.pose_blend(&clips).expect_err("must reject");
            assert!(err.contains(needle), "want {needle:?} in {err:?}");
        }
        // zero-weight clip does not disturb a single positive clip
        let m = scene
            .pose_blend(&[ClipRef { anim: 0, time: 0.5, weight: 1.0 }, ClipRef { anim: 1, time: 0.0, weight: 0.0 }])
            .expect("zero weight clip");
        let refm = scene.pose(0, 0.5).expect("pose");
        assert_eq!(m[0].pos, refm[0].pos);
        assert_eq!(m[0].rot, refm[0].rot);
    }

    #[test]
    fn pose_blend_skin_and_morph_deform_and_matrix_node() {
        let skin = load("assets/gltf_skin.glb").expect("skin");
        let sb = skin
            .pose_blend(&[
                ClipRef { anim: 0, time: 0.0, weight: 0.5 },
                ClipRef { anim: 0, time: 1.0, weight: 0.5 },
            ])
            .expect("skin blend");
        let d = sb[0].deform.as_ref().expect("skin deform");
        let (lo, hi) = bounds_of(d);
        // left rect x[-0.9,0.1]; right rect rotated 45deg about pivot x=0.5 ->
        // x [0.5-0.4*.707-0.2*.707, 0.5+0.4*.707+0.2*.707] = [0.0757, 0.9243]
        // y +-0.4*.707 +-0.2*.707 = +-0.4243
        assert!((lo[0] + 0.9).abs() < 1e-4 && (hi[0] - 0.924264).abs() < 1e-4, "x {lo:?} {hi:?}");
        assert!((lo[1] + 0.424264).abs() < 1e-4 && (hi[1] - 0.424264).abs() < 1e-4, "y {lo:?} {hi:?}");
        for n in d.normals.chunks_exact(3) {
            assert!((n[2] - 1.0).abs() < 1e-5, "normal {n:?}");
        }

        let morph = load("assets/gltf_morph.glb").expect("morph");
        let mb = morph
            .pose_blend(&[
                ClipRef { anim: 0, time: 0.0, weight: 0.5 },
                ClipRef { anim: 0, time: 1.0, weight: 0.5 },
            ])
            .expect("morph blend");
        let (lo, hi) = bounds_of(mb[0].deform.as_ref().unwrap());
        assert!((lo[0] + 0.4).abs() < 1e-5 && (hi[0] - 0.8).abs() < 1e-5);
        assert!((lo[1] + 0.4).abs() < 1e-5 && (hi[1] - 0.8).abs() < 1e-5);

        // matrix parent (not targeted by a channel) with a TRS child spin animation
        let nodes = r#"[{"name":"parent","children":[1],"matrix":[2,0,0,0,0,2,0,0,0,0,2,0,0,0,0,1]},{"name":"child","mesh":0}]"#;
        let anim = r#"[{"name":"Spin","channels":[{"sampler":0,"target":{"node":1,"path":"rotation"}}],"samplers":[{"input":1,"output":3,"interpolation":"LINEAR"}]}]"#;
        let sc = parse_container(&anim_glb(nodes, anim)).expect("matrix scene");
        let b = sc
            .pose_blend(&[
                ClipRef { anim: 0, time: 0.0, weight: 1.0 },
                ClipRef { anim: 0, time: 1.0, weight: 1.0 },
            ])
            .expect("matrix blend");
        assert_eq!(b.len(), 1);
        assert!((b[0].rot[2] - std::f32::consts::FRAC_PI_4).abs() < 1e-4, "rot={:?}", b[0].rot);
        assert!((b[0].scale[0] - 2.0).abs() < 1e-5, "scale={:?}", b[0].scale);
        let p = sc.pose(0, 0.5).expect("matrix pose");
        assert_eq!(p[0].rot, sc.pose(0, 0.5).unwrap()[0].rot);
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

    fn asset_parts(name: &str) -> (Value, Vec<u8>) {
        let path = Path::new(ROOT).join("assets").join(name);
        let bytes = std::fs::read(&path).expect("read asset");
        let mut off = 12usize;
        let mut json: &[u8] = &[];
        let mut bin: &[u8] = &[];
        while off + 8 <= bytes.len() {
            let len = u32_at(&bytes, off) as usize;
            let kind = u32_at(&bytes, off + 4);
            let start = off + 8;
            let data = &bytes[start..start + len];
            if kind == CHUNK_JSON {
                json = data;
            } else if kind == CHUNK_BIN {
                bin = data;
            }
            off = start + len + ((4 - (len % 4)) % 4);
        }
        let doc: Value = serde_json::from_slice(json).expect("json chunk");
        (doc, bin.to_vec())
    }

    fn mutate_asset(name: &str, f: impl FnOnce(&mut Value, &mut Vec<u8>)) -> Result<Scene, String> {
        let (mut doc, mut bin) = asset_parts(name);
        f(&mut doc, &mut bin);
        let json = serde_json::to_string(&doc).unwrap();
        parse_container(&glb(&json, &bin))
    }

    fn bounds_of(d: &Deform) -> ([f32; 3], [f32; 3]) {
        let mut lo = [f32::INFINITY; 3];
        let mut hi = [f32::NEG_INFINITY; 3];
        for p in d.positions.chunks_exact(3) {
            for k in 0..3 {
                lo[k] = lo[k].min(p[k]);
                hi[k] = hi[k].max(p[k]);
            }
        }
        (lo, hi)
    }

    #[test]
    fn loads_skin_assets_and_applies_rest_and_rotation() {
        let skin = load("assets/gltf_skin.glb").expect("skin");
        assert_eq!(skin.skins.len(), 1);
        assert_eq!(skin.skins[0].joints, vec![2, 3]);
        assert_eq!(skin.skins[0].inverse_bind.len(), 2);
        assert_eq!(skin.skins[0].skeleton, Some(0));
        let p = &skin.prims[0];
        assert_eq!(p.joints.as_ref().unwrap().len(), 8);
        assert_eq!(p.weights.as_ref().unwrap().len(), 8);
        assert!(p.morph_targets.is_empty());
        assert!(!p.flat_normals);
        let insts0 = skin.pose(0, 0.0).expect("pose 0");
        assert_eq!(insts0.len(), 1);
        assert_eq!(insts0[0].pos, [0.0, 0.0, 0.0]);
        assert_eq!(insts0[0].rot, [0.0, 0.0, 0.0]);
        assert_eq!(insts0[0].scale, [1.0, 1.0, 1.0]);
        let d0 = insts0[0].deform.as_ref().expect("deform 0");
        let (lo, hi) = bounds_of(d0);
        assert!((lo[0] + 0.9).abs() < 1e-5 && (hi[0] - 0.9).abs() < 1e-5, "t0 x {lo:?} {hi:?}");
        assert!((lo[1] + 0.2).abs() < 1e-5 && (hi[1] - 0.2).abs() < 1e-5, "t0 y {lo:?} {hi:?}");
        let insts1 = skin.pose(0, 1.0).expect("pose 1");
        let d1 = insts1[0].deform.as_ref().expect("deform 1");
        let (lo, hi) = bounds_of(d1);
        assert!((lo[0] + 0.9).abs() < 1e-5 && (hi[0] - 0.7).abs() < 1e-5, "t1 x {lo:?} {hi:?}");
        assert!((lo[1] + 0.4).abs() < 1e-5 && (hi[1] - 0.4).abs() < 1e-5, "t1 y {lo:?} {hi:?}");
        for n in d1.normals.chunks_exact(3) {
            assert!((n[2] - 1.0).abs() < 1e-5, "rotated +Z normal stays +Z: {n:?}");
        }

        let flat = load("assets/gltf_skin_flat.glb").expect("skin flat");
        assert_eq!(flat.skins.len(), 1);
        let fp = &flat.prims[0];
        assert!(fp.flat_normals);
        assert_eq!(fp.positions.len() / 3, 12);
        assert_eq!(fp.joints.as_ref().unwrap().len(), 12);
        let fw = fp.weights.as_ref().unwrap();
        assert!((fw[6][0] - 0.0).abs() < 1e-6 && (fw[6][1] - 1.0).abs() < 1e-6, "u8 weights normalized: {:?}", fw[6]);
        let f0 = flat.pose(0, 0.0).expect("flat pose 0");
        let f1 = flat.pose(0, 1.0).expect("flat pose 1");
        let (flo0, fhi0) = bounds_of(f0[0].deform.as_ref().unwrap());
        let (flo1, fhi1) = bounds_of(f1[0].deform.as_ref().unwrap());
        assert!((flo0[0] + 0.9).abs() < 1e-5 && (fhi0[0] - 0.9).abs() < 1e-5);
        assert!((flo1[0] + 0.9).abs() < 1e-5 && (fhi1[0] - 0.7).abs() < 1e-5);
        assert!((flo1[1] + 0.4).abs() < 1e-5 && (fhi1[1] - 0.4).abs() < 1e-5);
    }

    #[test]
    fn loads_morph_assets_linear_cubic_and_morph_then_skin() {
        let morph = load("assets/gltf_morph.glb").expect("morph");
        let p = &morph.prims[0];
        assert_eq!(p.morph_targets.len(), 2);
        assert!(p.morph_targets[0].normals.is_some());
        let m0 = morph.pose(0, 0.0).expect("morph t0");
        let (lo, hi) = bounds_of(m0[0].deform.as_ref().unwrap());
        assert!((lo[0] + 0.6).abs() < 1e-5 && (hi[0] - 0.6).abs() < 1e-5);
        assert!((lo[1] + 0.6).abs() < 1e-5 && (hi[1] - 0.6).abs() < 1e-5);
        let m1 = morph.pose(0, 1.0).expect("morph t1");
        let d1 = m1[0].deform.as_ref().unwrap();
        let (lo, hi) = bounds_of(d1);
        assert!((lo[0] + 0.2).abs() < 1e-5 && (hi[0] - 1.0).abs() < 1e-5, "morph t1 x {lo:?} {hi:?}");
        assert!((lo[1] + 0.2).abs() < 1e-5 && (hi[1] - 1.0).abs() < 1e-5, "morph t1 y {lo:?} {hi:?}");
        let mh = morph.pose(0, 0.5).expect("morph mid");
        let dh = mh[0].deform.as_ref().unwrap();
        let (lo, hi) = bounds_of(dh);
        assert!((lo[0] + 0.4).abs() < 1e-5 && (hi[0] - 0.8).abs() < 1e-5, "morph mid x {lo:?} {hi:?}");
        for n in dh.normals.chunks_exact(3) {
            let len = (n[0] * n[0] + n[1] * n[1] + n[2] * n[2]).sqrt();
            assert!((len - 1.0).abs() < 1e-5, "morph normals normalized: {n:?} len={len}");
        }

        let cubic = load("assets/gltf_morph_cubic.glb").expect("morph cubic");
        assert_eq!(cubic.animations[0].samplers[0].interpolation, Interp::CubicSpline);
        let c0 = cubic.pose(0, 0.0).expect("cubic t0");
        let (lo, hi) = bounds_of(c0[0].deform.as_ref().unwrap());
        assert!((lo[0] + 0.6).abs() < 1e-5 && (hi[0] - 0.6).abs() < 1e-5, "cubic t0");
        let cm = cubic.pose(0, 0.5).expect("cubic mid");
        let (lo, hi) = bounds_of(cm[0].deform.as_ref().unwrap());
        assert!((lo[0] - 0.65).abs() < 1e-5 && (hi[0] - 1.85).abs() < 1e-5, "cubic mid x {lo:?} {hi:?}");
        assert!((lo[1] + 0.6).abs() < 1e-5 && (hi[1] - 0.6).abs() < 1e-5);
        let c1 = cubic.pose(0, 1.0).expect("cubic t1");
        let (lo, hi) = bounds_of(c1[0].deform.as_ref().unwrap());
        assert!((lo[0] - 1.4).abs() < 1e-5 && (hi[0] - 2.6).abs() < 1e-5, "cubic t1 x {lo:?} {hi:?}");

        let combo = load("assets/gltf_morph_skin.glb").expect("morph skin");
        assert!(!combo.is_animated());
        assert_eq!(combo.nodes.len(), 1);
        assert_eq!(combo.nodes[0].pos, [0.0, 0.0, 0.0]);
        assert_eq!(combo.nodes[0].rot, [0.0, 0.0, 0.0]);
        assert_eq!(combo.nodes[0].scale, [1.0, 1.0, 1.0]);
        let cd = combo.nodes[0].deform.as_ref().expect("combo deform");
        let (lo, hi) = bounds_of(cd);
        assert!((lo[0] + 0.6).abs() < 1e-5 && (hi[0] - 0.6).abs() < 1e-5, "combo x {lo:?} {hi:?}");
        assert!((lo[1] + 0.2).abs() < 1e-5 && (hi[1] - 1.0).abs() < 1e-5, "combo y {lo:?} {hi:?}");
    }

    #[test]
    fn deform_normals_inverse_transpose_morph_flat_and_scaled() {
        // 90deg X rotation: +Z normal -> (0, -1, 0)
        let skin = load("assets/gltf_skin.glb").expect("skin");
        let p = skin.prims[0].clone();
        let mut rx = IDENTITY;
        rx[5] = 0.0;
        rx[6] = 1.0;
        rx[9] = -1.0;
        rx[10] = 0.0;
        let d = compute_deform(&p, &[], Some(&[rx, rx])).expect("rx deform");
        for n in d.normals.chunks_exact(3) {
            assert!(
                n[0].abs() < 1e-5 && (n[1] + 1.0).abs() < 1e-5 && n[2].abs() < 1e-5,
                "90deg X skinned +Z normal = {n:?}"
            );
        }

        // non-uniform joint scale diag(2,4,1): inverse-transpose diag(0.5,0.25,1)
        // applied to (1,1,0) -> (0.5,0.25,0) normalised = (0.894427, 0.447214, 0)
        let mut scaled_prim = p.clone();
        for n in scaled_prim.normals.chunks_exact_mut(3) {
            n[0] = 1.0;
            n[1] = 1.0;
            n[2] = 0.0;
        }
        let mut sc = IDENTITY;
        sc[0] = 2.0;
        sc[5] = 4.0;
        sc[10] = 1.0;
        let ds = compute_deform(&scaled_prim, &[], Some(&[sc, sc])).expect("scale deform");
        let ex = (0.5f32.powi(2) + 0.25f32.powi(2)).sqrt();
        let want = [0.5 / ex, 0.25 / ex, 0.0];
        for n in ds.normals.chunks_exact(3) {
            assert!(
                (n[0] - want[0]).abs() < 1e-5
                    && (n[1] - want[1]).abs() < 1e-5
                    && n[2].abs() < 1e-5,
                "non-uniform joint inverse-transpose normal = {n:?} want {want:?}"
            );
        }

        // morph NORMAL deltas: base +Z + [1,0,0] + [0,1,0] -> (1,1,1)/sqrt(3)
        let morph = load("assets/gltf_morph.glb").expect("morph");
        let dm = compute_deform(&morph.prims[0], &[1.0, 1.0], None).expect("morph deform");
        let e = 1.0f32 / 3.0f32.sqrt();
        for n in dm.normals.chunks_exact(3) {
            assert!(
                (n[0] - e).abs() < 1e-5 && (n[1] - e).abs() < 1e-5 && (n[2] - e).abs() < 1e-5,
                "morph NORMAL delta direction = {n:?} want ({e},{e},{e})"
            );
        }

        // flat-normal recompute from deformed positions: lift first tri vertex 2 by z=0.4
        let flat = load("assets/gltf_skin_flat.glb").expect("flat");
        let mut fp = flat.prims[0].clone();
        let mut delta = vec![0.0f32; fp.positions.len()];
        delta[2 * 3 + 2] = 0.4;
        fp.morph_targets.push(MorphTarget { positions: delta, normals: None });
        let df = compute_deform(&fp, &[1.0], None).expect("flat deform");
        let inv2 = 1.0f32 / 2.0f32.sqrt();
        for vi in 0..3 {
            let n = &df.normals[vi * 3..vi * 3 + 3];
            assert!(
                n[0].abs() < 1e-5 && (n[1] + inv2).abs() < 1e-5 && (n[2] - inv2).abs() < 1e-5,
                "flat recomputed normal vertex {vi} = {n:?}"
            );
        }

        // scale=2 static morph: base and deltas share the baked scale correction
        let scaled = mutate_asset("gltf_morph.glb", |doc, _| {
            doc.as_object_mut().unwrap().remove("animations");
            let node = doc["nodes"][0].as_object_mut().unwrap();
            node.insert("weights".into(), serde_json::json!([1.0, 1.0]));
            node.insert("scale".into(), serde_json::json!([2.0, 2.0, 2.0]));
        })
        .expect("scaled static morph");
        assert!(!scaled.is_animated());
        let inst = &scaled.nodes[0];
        let ds = inst.deform.as_ref().expect("scaled morph deform");
        let (lo, hi) = bounds_of(ds);
        assert!(
            (lo[0] + 0.4).abs() < 1e-5 && (hi[0] - 2.0).abs() < 1e-5,
            "scaled morph x {lo:?} {hi:?}"
        );
        assert!(
            (lo[1] + 0.4).abs() < 1e-5 && (hi[1] - 2.0).abs() < 1e-5,
            "scaled morph y {lo:?} {hi:?}"
        );
        for n in ds.normals.chunks_exact(3) {
            assert!(
                (n[0] - e).abs() < 1e-5 && (n[1] - e).abs() < 1e-5 && (n[2] - e).abs() < 1e-5,
                "scaled morph normal = {n:?} want ({e},{e},{e})"
            );
        }
    }

    #[test]
    fn eval_weights_linear_step_cubic_and_normal_matrix() {
        let times = [0.0f32, 1.0];
        let lin = [0.0f32, 0.0, 1.0, 1.0];
        assert_eq!(eval_weights(0.25, &times, &lin, Interp::Linear, 2), vec![0.25, 0.25]);
        assert_eq!(eval_weights(-1.0, &times, &lin, Interp::Linear, 2), vec![0.0, 0.0]);
        assert_eq!(eval_weights(5.0, &times, &lin, Interp::Linear, 2), vec![1.0, 1.0]);
        let step = [0.0f32, 0.0, 1.0, 1.0];
        assert_eq!(eval_weights(0.99, &times, &step, Interp::Step, 2), vec![0.0, 0.0]);
        assert_eq!(eval_weights(1.0, &times, &step, Interp::Step, 2), vec![1.0, 1.0]);
        // key0 [in=0, value=0, out=1], key1 [in=0, value=1, out=0] -> u=0.5 weight 0.625
        let cub = [0.0f32, 0.0, 1.0, 0.0, 1.0, 0.0];
        let v = eval_weights(0.5, &times, &cub, Interp::CubicSpline, 1);
        assert!((v[0] - 0.625).abs() < 1e-6, "cubic mid {v:?}");
        assert_eq!(eval_weights(0.0, &times, &cub, Interp::CubicSpline, 1), vec![0.0]);
        assert_eq!(eval_weights(1.0, &times, &cub, Interp::CubicSpline, 1), vec![1.0]);
        // two-target cubic layout is key-major [in_t(2), value(2), out_t(2)]
        let cub2 = [0.0f32, 0.0, 0.0, 0.0, 1.0, 2.0, 0.0, 0.0, 1.0, 2.0, 0.0, 0.0];
        let v2 = eval_weights(0.5, &times, &cub2, Interp::CubicSpline, 2);
        assert!((v2[0] - 0.625).abs() < 1e-6 && (v2[1] - 1.25).abs() < 1e-6, "cubic2 {v2:?}");

        // inverse-transpose normal matrix: diagonal scale [2,3,4] -> [0.5, 1/3, 0.25]
        let mut m = IDENTITY;
        m[0] = 2.0;
        m[5] = 3.0;
        m[10] = 4.0;
        let nm = normal_matrix(&m);
        let n = apply_normal(&nm, [1.0, 1.0, 1.0]);
        assert!((n[0] - 0.5).abs() < 1e-6 && (n[1] - 1.0 / 3.0).abs() < 1e-6 && (n[2] - 0.25).abs() < 1e-6, "{n:?}");
        // 90deg Z rotation: normals rotate like vectors
        let mut r = IDENTITY;
        r[0] = 0.0;
        r[1] = 1.0;
        r[4] = -1.0;
        r[5] = 0.0;
        let rn = apply_normal(&normal_matrix(&r), [1.0, 0.0, 0.0]);
        assert!(rn[0].abs() < 1e-6 && (rn[1] - 1.0).abs() < 1e-6, "{rn:?}");
    }

    #[test]
    fn rejects_bad_skin_and_morph_inputs() {
        let e = mutate_asset("gltf_skin.glb", |doc, _| {
            let attrs = doc["meshes"][0]["primitives"][0]["attributes"].as_object_mut().unwrap();
            attrs.insert("JOINTS_1".into(), Value::from(2));
            attrs.insert("WEIGHTS_1".into(), Value::from(3));
        })
        .expect_err("joints1");
        assert!(e.contains("JOINTS_1"), "{e}");

        let e = mutate_asset("gltf_skin.glb", |doc, _| doc["accessors"][5]["count"] = Value::from(1))
            .expect_err("ibm count");
        assert!(e.contains("inverseBindMatrices"), "{e}");

        let e = mutate_asset("gltf_skin.glb", |doc, _| {
            doc["skins"][0]["joints"] = serde_json::json!([2]);
            doc["accessors"][5]["count"] = Value::from(1);
        })
        .expect_err("joint oob");
        assert!(e.contains("out of range"), "{e}");

        let e = mutate_asset("gltf_skin.glb", |doc, bin| {
            let bv = doc["accessors"][3]["bufferView"].as_u64().unwrap() as usize;
            let off = doc["bufferViews"][bv]["byteOffset"].as_u64().unwrap() as usize;
            bin[off..off + 4].copy_from_slice(&(-0.5f32).to_le_bytes());
        })
        .expect_err("negative weight");
        assert!(e.contains("negative"), "{e}");

        let e = mutate_asset("gltf_skin.glb", |doc, _| doc["accessors"][3]["count"] = Value::from(7))
            .expect_err("weights count");
        assert!(e.contains("WEIGHTS_0"), "{e}");

        let e = mutate_asset("gltf_skin.glb", |doc, _| {
            doc["nodes"][0]["children"] = serde_json::json!([1, 2, 3, 4]);
            doc["nodes"].as_array_mut().unwrap().push(serde_json::json!({"name":"skinned2","mesh":0,"skin":0}));
        })
        .expect_err("multi instance");
        assert!(e.contains("more than one node instance"), "{e}");

        let e = mutate_asset("gltf_morph.glb", |doc, _| {
            doc["nodes"][0]["weights"] = serde_json::json!([0.0]);
        })
        .expect_err("node weights len");
        assert!(e.contains("node 0 weights"), "{e}");

        let e = mutate_asset("gltf_morph.glb", |doc, _| {
            doc["accessors"][8]["count"] = Value::from(3);
        })
        .expect_err("weights scalar count");
        assert!(e.contains("weights output"), "{e}");

        let e = mutate_asset("gltf_morph.glb", |doc, _| {
            doc["animations"][0]["samplers"][0]["interpolation"] = Value::from("CUBICSPLINE");
        })
        .expect_err("weights cubic count");
        assert!(e.contains("weights output") && e.contains("expected 12"), "{e}");

        let e = mutate_asset("gltf_morph.glb", |doc, _| {
            let prims = doc["meshes"][0]["primitives"].as_array_mut().unwrap();
            let extra = serde_json::json!({
                "attributes": {"POSITION": 0, "NORMAL": 1},
                "indices": 2,
                "material": 0,
                "targets": [{"POSITION": 3, "NORMAL": 4}]
            });
            prims.push(extra);
        })
        .expect_err("target count mismatch");
        assert!(e.contains("target count mismatch"), "{e}");

        // a weights channel on a node with no morph targets is still rejected
        let e = mutate_asset("gltf_skin.glb", |doc, _| {
            doc["animations"][0]["channels"][0]["target"]["path"] = Value::from("weights");
        })
        .expect_err("no targets");
        assert!(e.contains("weights"), "{e}");
    }
}