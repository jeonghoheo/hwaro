// Stage 3 renderer: stage2 engine (persistent device, 2D path, readback, ffmpeg encode) plus the
// minimum 3D surface the kit layer needs: a depth buffer, MVP + model uniforms, one directional
// light with lambert shading, and the kit host ops (camera / mesh / material / draw).
// Tweening is pure JS: it lives in PRELUDE below and never touches a host op.
//
// Host globals are prefixed (__hw, seed, params, jobId) so the prelude can build the scene-facing
// `hw` object itself: hw.kit.* is a plain JS object the prelude owns, which is the only way a
// pure-JS tween can sit next to host-function ops on the same path.
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc;
use std::sync::{Arc, Mutex};

use psychoscript::{
    Args, Clock, CompileOptions, Diagnostic, Extension, HostCtx, HostFunction, HostValue, Limits,
    ProgramOptions, Run, Runtime, Val,
};

use crate::store::{Params, TEXTURE_CAP_BYTES};

pub type Progress = Arc<dyn Fn(u32) + Send + Sync>;

const WGSL: &str = r#"
// ---- 2D path (stage2, unchanged behaviour) ----
struct VOut {
    @builtin(position) clip: vec4<f32>,
    @location(0) color: vec4<f32>,
};

struct FIn {
    @location(0) color: vec4<f32>,
};

@vertex
fn vs(@location(0) pos: vec2<f32>, @location(1) color: vec4<f32>) -> VOut {
    var out: VOut;
    out.clip = vec4<f32>(pos, 0.0, 1.0);
    out.color = color;
    return out;
}

@fragment
fn fs(in: FIn) -> @location(0) vec4<f32> {
    return in.color;
}

// ---- 3D kit path: MVP + model + directional light (lambert) ----
struct U {
    mvp: mat4x4<f32>,
    model: mat4x4<f32>,
    light: vec4<f32>,   // xyz = direction toward the light, w = ambient
    lcol: vec4<f32>,    // rgb = light colour, w = intensity; (1,1,1,1) until hw.kit.light runs
    color: vec4<f32>,   // rgb = base colour, a = emissive
    eye: vec4<f32>,     // xyz = camera eye in world space (Blinn-Phong V)
    spec: vec4<f32>,    // x = specular strength (0 = opt-out), y = shininess, zw unused
    lightVP: mat4x4<f32>, // S5-C: world -> light clip (orthographic, WebGPU depth 0..1)
    shadow: vec4<f32>,  // x = shadow enabled (0/1), y = strength, z = bias, w unused
    pbr0: vec4<f32>,    // S7-C: x metallic, y roughness, z occlusion_strength, w alpha_cutoff
    pbr1: vec4<f32>,    // S7-C: rgb emissiveFactor, w normal_scale
    pbr2: vec4<f32>,    // S7-C: x alpha_mode_code (0/1/2), y base alpha factor, zw unused
    // S9-A2 tail: 9 vec4 (144B). Legacy/off draws write zeros here.
    pbr3: vec4<f32>,    // S9: x mode(0 legacy/1 ggx), y ibl_intensity, z total_light_count(1+extras), w 0
    ibl_sky: vec4<f32>, // S9: rgb sky radiance, a 0
    ibl_ground: vec4<f32>, // S9: rgb ground radiance, a 0
    ext_light0_dir: vec4<f32>, // S9: xyz dir, w 0
    ext_light0_col: vec4<f32>, // S9: rgb colour, w intensity
    ext_light1_dir: vec4<f32>,
    ext_light1_col: vec4<f32>,
    ext_light2_dir: vec4<f32>,
    ext_light2_col: vec4<f32>,
};

@group(0) @binding(0) var<uniform> u: U;

// ---- S11: opt-in clay/toon style uniform (group 0 binding 1, 32 bytes) ----
struct ClayU {
    c0: vec4<f32>,   // x style_on, y toon_on, z bands, w softness
    c1: vec4<f32>,   // x wrap, y grain, z grainScale, w rim
};
@group(0) @binding(1) var<uniform> clay: ClayU;

fn clay_hash(i: vec3<i32>) -> u32 {
    var h = bitcast<u32>(i.x) * 374761393u;
    h = (h + bitcast<u32>(i.y) * 668265263u) ^ (h >> 13u);
    h = (h * 1274126177u) ^ (h >> 16u);
    h = h + bitcast<u32>(i.z) * 2147483647u;
    h = (h ^ (h >> 15u)) * 2246822519u;
    h = h ^ (h >> 13u);
    return h;
}

fn clay_hashf(i: vec3<i32>) -> f32 {
    return f32(clay_hash(i) >> 8u) / 16777215.0;
}

fn clay_noise(p: vec3<f32>) -> f32 {
    let fl = floor(p);
    let f = p - fl;
    let i = vec3<i32>(i32(fl.x), i32(fl.y), i32(fl.z));
    let uu = f * f * (3.0 - 2.0 * f);
    let c000 = clay_hashf(i + vec3<i32>(0, 0, 0));
    let c100 = clay_hashf(i + vec3<i32>(1, 0, 0));
    let c010 = clay_hashf(i + vec3<i32>(0, 1, 0));
    let c110 = clay_hashf(i + vec3<i32>(1, 1, 0));
    let c001 = clay_hashf(i + vec3<i32>(0, 0, 1));
    let c101 = clay_hashf(i + vec3<i32>(1, 0, 1));
    let c011 = clay_hashf(i + vec3<i32>(0, 1, 1));
    let c111 = clay_hashf(i + vec3<i32>(1, 1, 1));
    let x00 = mix(c000, c100, uu.x);
    let x10 = mix(c010, c110, uu.x);
    let x01 = mix(c001, c101, uu.x);
    let x11 = mix(c011, c111, uu.x);
    let y0 = mix(x00, x10, uu.y);
    let y1 = mix(x01, x11, uu.y);
    return mix(y0, y1, uu.z);
}

fn clay_albedo(base: vec3<f32>, wp: vec3<f32>) -> vec3<f32> {
    return base * (1.0 + (clay_noise(wp * clay.c1.z) - 0.5) * clay.c1.y);
}

fn clay_toon(x: f32) -> f32 {
    let s = max(clay.c0.w, 0.0001);
    let q = clamp(x, 0.0, 1.0);
    let t = q * clay.c0.z;
    let f = floor(t);
    let fr = t - f;
    return (f + smoothstep(0.5 - s, 0.5 + s, fr)) / clay.c0.z;
}

fn clay_light(albedo: vec3<f32>, n: vec3<f32>, wp: vec3<f32>, vis: f32) -> vec3<f32> {
    let L = normalize(u.light.xyz);
    let V = normalize(u.eye.xyz - wp);
    let d = max((dot(n, L) + clay.c1.x) / (1.0 + clay.c1.x), 0.0);
    var diff = d * vis;
    if (clay.c0.y > 0.5) {
        diff = clay_toon(diff);
    }
    let k = u.light.w + (1.0 - u.light.w) * diff * u.lcol.w;
    let rgb0 = albedo * u.lcol.rgb * k;
    let rim = clay.c1.w * pow(1.0 - max(dot(n, V), 0.0), 3.0) * 0.5;
    return rgb0 + albedo * u.lcol.rgb * rim;
}

// Blinn-Phong highlight, added on top of the lambert term only when u.spec.x > 0: with specular 0
// the fragment entries keep exactly the arithmetic they had, so lightless/spec-less scenes do not
// move a single bit. vis is the shadow factor the shadow path fills in; 1.0 today (a *1.0 is exact).
fn hw_spec(n: vec3<f32>, p: vec3<f32>) -> vec3<f32> {
    let L = normalize(u.light.xyz);
    let V = normalize(u.eye.xyz - p);
    let vis = 1.0;
    return u.lcol.rgb
        * ((1.0 - u.light.w) * u.spec.x * pow(max(dot(n, normalize(L + V)), 0.0), u.spec.y) * u.lcol.w * vis);
}

struct VOut3 {
    @builtin(position) clip: vec4<f32>,
    @location(0) nrm: vec3<f32>,
    @location(1) wpos: vec3<f32>,
};

@vertex
fn vs3(@location(0) pos: vec3<f32>, @location(1) nrm: vec3<f32>) -> VOut3 {
    var out: VOut3;
    out.clip = u.mvp * vec4<f32>(pos, 1.0);
    out.nrm = nrm;
    out.wpos = (u.model * vec4<f32>(pos, 1.0)).xyz;
    return out;
}

@fragment
fn fs3(in: VOut3) -> @location(0) vec4<f32> {
    let L = normalize(u.light.xyz);
    let n = normalize((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    let d = max(dot(n, L), 0.0);
    let base = u.color.rgb;
    var rgb: vec3<f32>;
    if (clay.c0.x > 0.5) {
        let b = clay_albedo(base, in.wpos);
        rgb = clay_light(b, n, in.wpos, 1.0) + b * u.color.a;
    } else {
        let k = u.light.w + (1.0 - u.light.w) * d * u.lcol.w;
        rgb = base * u.lcol.rgb * k + base * u.color.a;
    }
    if (u.spec.x > 0.0) {
        rgb = rgb + hw_spec(n, in.wpos);
    }
    return vec4<f32>(rgb, 1.0);
}

// ---- textured path: identical lambert term, base colour multiplied by a sampled PNG. A separate
// pipeline keeps the plain path (no sampler, no uv attribute) byte-for-byte as it was. ----
@group(1) @binding(0) var tex_sampler: sampler;
@group(1) @binding(1) var tex_img: texture_2d<f32>;

struct VOutT {
    @builtin(position) clip: vec4<f32>,
    @location(0) nrm: vec3<f32>,
    @location(1) uv: vec2<f32>,
    @location(2) wpos: vec3<f32>,
};

@vertex
fn vs3t(
    @location(0) pos: vec3<f32>,
    @location(1) nrm: vec3<f32>,
    @location(2) uv: vec2<f32>,
) -> VOutT {
    var out: VOutT;
    out.clip = u.mvp * vec4<f32>(pos, 1.0);
    out.nrm = nrm;
    out.uv = uv;
    out.wpos = (u.model * vec4<f32>(pos, 1.0)).xyz;
    return out;
}

@fragment
fn fs3t(in: VOutT) -> @location(0) vec4<f32> {
    let L = normalize(u.light.xyz);
    let n = normalize((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    let d = max(dot(n, L), 0.0);
    let base = u.color.rgb * textureSample(tex_img, tex_sampler, in.uv).rgb;
    var rgb: vec3<f32>;
    if (clay.c0.x > 0.5) {
        let b = clay_albedo(base, in.wpos);
        rgb = clay_light(b, n, in.wpos, 1.0) + b * u.color.a;
    } else {
        let k = u.light.w + (1.0 - u.light.w) * d * u.lcol.w;
        rgb = base * u.lcol.rgb * k + base * u.color.a;
    }
    if (u.spec.x > 0.0) {
        rgb = rgb + hw_spec(n, in.wpos);
    }
    return vec4<f32>(rgb, 1.0);
}

// ---- textured + detail: the same lambert path, with a second texture sampled at uv*2 (repeat)
// multiplied into the base colour. One extra pipeline variant keeps the plain textured path as is. ----
@group(1) @binding(2) var det_sampler: sampler;
@group(1) @binding(3) var det_img: texture_2d<f32>;

@fragment
fn fs3td(in: VOutT) -> @location(0) vec4<f32> {
    let L = normalize(u.light.xyz);
    let n = normalize((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    let d = max(dot(n, L), 0.0);
    let base = u.color.rgb * textureSample(tex_img, tex_sampler, in.uv).rgb
        * textureSample(det_img, det_sampler, in.uv * 2.0).rgb;
    var rgb: vec3<f32>;
    if (clay.c0.x > 0.5) {
        let b = clay_albedo(base, in.wpos);
        rgb = clay_light(b, n, in.wpos, 1.0) + b * u.color.a;
    } else {
        let k = u.light.w + (1.0 - u.light.w) * d * u.lcol.w;
        rgb = base * u.lcol.rgb * k + base * u.color.a;
    }
    if (u.spec.x > 0.0) {
        rgb = rgb + hw_spec(n, in.wpos);
    }
    return vec4<f32>(rgb, 1.0);
}

// ---- S5-C shadows: a 1024x1024 Depth32Float map rendered from the light before the colour pass,
// sampled here with a comparison sampler. The plain variant binds it in group 1 (the plain
// pipeline has no texture group); the textured/detail variants bind the same bind group at group 2.
// No shadow-less entry point reads either address, so those pipelines and entries are untouched.
@group(1) @binding(0) var shadow_samp_plain: sampler_comparison;
@group(1) @binding(1) var shadow_map_plain: texture_depth_2d;
@group(2) @binding(0) var shadow_samp_tex: sampler_comparison;
@group(2) @binding(1) var shadow_map_tex: texture_depth_2d;

// P = world position of the fragment. clip -> ndc -> [0,1] uv/depth (WebGPU framebuffer origin is
// top-left, so y flips), 3x3 PCF of the reference depth at ±1 texel. Outside the light frustum, or
// with shadow off, the fragment is fully lit; a *1.0 leaves the shadow-less arithmetic alone.
fn hw_shadow(map: texture_depth_2d, samp: sampler_comparison, p: vec3<f32>) -> f32 {
    if (u.shadow.x < 0.5) {
        return 1.0;
    }
    let clip = u.lightVP * vec4<f32>(p, 1.0);
    let ndc = clip.xyz;
    let uv = vec2<f32>(ndc.x * 0.5 + 0.5, 0.5 - ndc.y * 0.5);
    let depth = ndc.z;
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0 || depth < 0.0 || depth > 1.0) {
        return 1.0;
    }
    // `ref` is a WGSL reserved word, so the reference depth is named ref_z
    let ref_z = depth - u.shadow.z;
    let texel = 1.0 / 1024.0;
    var acc = 0.0;
    for (var j: i32 = -1; j <= 1; j = j + 1) {
        for (var i: i32 = -1; i <= 1; i = i + 1) {
            acc = acc + textureSampleCompareLevel(map, samp, uv + vec2<f32>(f32(i), f32(j)) * texel, ref_z);
        }
    }
    let pcf = acc / 9.0;
    return 1.0 - u.shadow.y * (1.0 - pcf);
}

// the Blinn-Phong term again, with the shadow visibility multiplied in at the same tail position
// hw_spec has it at (a *1.0 is exact, so vis = 1 reproduces the shadow-less value bit for bit)
fn hw_spec_vis(n: vec3<f32>, p: vec3<f32>, vis: f32) -> vec3<f32> {
    let L = normalize(u.light.xyz);
    let V = normalize(u.eye.xyz - p);
    return u.lcol.rgb
        * ((1.0 - u.light.w) * u.spec.x * pow(max(dot(n, normalize(L + V)), 0.0), u.spec.y) * u.lcol.w * vis);
}

// shadow variants: the same shading as fs3/fs3t/fs3td with vis appended to the diffuse product and
// passed to the specular term. The shadow-less entries above are never modified.
@fragment
fn fs3_shadow(in: VOut3) -> @location(0) vec4<f32> {
    let L = normalize(u.light.xyz);
    let n = normalize((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    let d = max(dot(n, L), 0.0);
    let vis = hw_shadow(shadow_map_plain, shadow_samp_plain, in.wpos);
    let base = u.color.rgb;
    var rgb: vec3<f32>;
    if (clay.c0.x > 0.5) {
        let b = clay_albedo(base, in.wpos);
        rgb = clay_light(b, n, in.wpos, vis) + b * u.color.a;
    } else {
        let k = u.light.w + (1.0 - u.light.w) * d * u.lcol.w * vis;
        rgb = base * u.lcol.rgb * k + base * u.color.a;
    }
    if (u.spec.x > 0.0) {
        rgb = rgb + hw_spec_vis(n, in.wpos, vis);
    }
    return vec4<f32>(rgb, 1.0);
}

@fragment
fn fs3t_shadow(in: VOutT) -> @location(0) vec4<f32> {
    let L = normalize(u.light.xyz);
    let n = normalize((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    let d = max(dot(n, L), 0.0);
    let vis = hw_shadow(shadow_map_tex, shadow_samp_tex, in.wpos);
    let base = u.color.rgb * textureSample(tex_img, tex_sampler, in.uv).rgb;
    var rgb: vec3<f32>;
    if (clay.c0.x > 0.5) {
        let b = clay_albedo(base, in.wpos);
        rgb = clay_light(b, n, in.wpos, vis) + b * u.color.a;
    } else {
        let k = u.light.w + (1.0 - u.light.w) * d * u.lcol.w * vis;
        rgb = base * u.lcol.rgb * k + base * u.color.a;
    }
    if (u.spec.x > 0.0) {
        rgb = rgb + hw_spec_vis(n, in.wpos, vis);
    }
    return vec4<f32>(rgb, 1.0);
}

@fragment
fn fs3td_shadow(in: VOutT) -> @location(0) vec4<f32> {
    let L = normalize(u.light.xyz);
    let n = normalize((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    let d = max(dot(n, L), 0.0);
    let vis = hw_shadow(shadow_map_tex, shadow_samp_tex, in.wpos);
    let base = u.color.rgb * textureSample(tex_img, tex_sampler, in.uv).rgb
        * textureSample(det_img, det_sampler, in.uv * 2.0).rgb;
    var rgb: vec3<f32>;
    if (clay.c0.x > 0.5) {
        let b = clay_albedo(base, in.wpos);
        rgb = clay_light(b, n, in.wpos, vis) + b * u.color.a;
    } else {
        let k = u.light.w + (1.0 - u.light.w) * d * u.lcol.w * vis;
        rgb = base * u.lcol.rgb * k + base * u.color.a;
    }
    if (u.spec.x > 0.0) {
        rgb = rgb + hw_spec_vis(n, in.wpos, vis);
    }
    return vec4<f32>(rgb, 1.0);
}

// ---- S7-C PBR path: base colour + metallicRoughness + normal + occlusion + emissive.
// group 1 bindings 0..9 = [base sampler/tex, mr sampler/tex, normal sampler/tex, occlusion
// sampler/tex, emissive sampler/tex]; the shadow variant reads the shared group 2 shadow map.
// None of the legacy entries above sample these addresses, so their arithmetic is untouched. ----
@group(1) @binding(0) var pbr_base_sampler: sampler;
@group(1) @binding(1) var pbr_base_img: texture_2d<f32>;
@group(1) @binding(2) var pbr_mr_sampler: sampler;
@group(1) @binding(3) var pbr_mr_img: texture_2d<f32>;
@group(1) @binding(4) var pbr_nrm_sampler: sampler;
@group(1) @binding(5) var pbr_nrm_img: texture_2d<f32>;
@group(1) @binding(6) var pbr_occ_sampler: sampler;
@group(1) @binding(7) var pbr_occ_img: texture_2d<f32>;
@group(1) @binding(8) var pbr_em_sampler: sampler;
@group(1) @binding(9) var pbr_em_img: texture_2d<f32>;

@vertex
fn vs3p(
    @location(0) pos: vec3<f32>,
    @location(1) nrm: vec3<f32>,
    @location(2) uv: vec2<f32>,
) -> VOutT {
    var out: VOutT;
    out.clip = u.mvp * vec4<f32>(pos, 1.0);
    out.nrm = nrm;
    out.uv = uv;
    out.wpos = (u.model * vec4<f32>(pos, 1.0)).xyz;
    return out;
}

fn hw_pbr_norm(v: vec3<f32>) -> vec3<f32> {
    let l2 = dot(v, v);
    if (l2 > 1e-12) {
        return v * (1.0 / sqrt(l2));
    }
    return vec3<f32>(0.0, 0.0, 1.0);
}

// All texture samples and screen-space derivatives stay at the top level of this helper (uniform
// control flow); every branch below only does arithmetic and never samples or differentiates.
// Returns vec4(rgb, raw alpha); the fragment entries handle MASK discard and OPAQUE alpha = 1.
fn hw_pbr_shade(in: VOutT, vis: f32) -> vec4<f32> {
    let base_s = textureSample(pbr_base_img, pbr_base_sampler, in.uv);
    let mr_s = textureSample(pbr_mr_img, pbr_mr_sampler, in.uv);
    let nrm_s = textureSample(pbr_nrm_img, pbr_nrm_sampler, in.uv);
    let occ_s = textureSample(pbr_occ_img, pbr_occ_sampler, in.uv).r;
    let em_s = textureSample(pbr_em_img, pbr_em_sampler, in.uv).rgb;

    let base = u.color.rgb * base_s.rgb;
    let alpha = u.pbr2.y * base_s.a;
    let roughness = clamp(u.pbr0.y * mr_s.g, 0.0, 1.0);
    let metallic = clamp(u.pbr0.x * mr_s.b, 0.0, 1.0);

    let n0 = hw_pbr_norm((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    var n = n0;
    let dp1 = dpdx(in.wpos);
    let dp2 = dpdy(in.wpos);
    let du1 = dpdx(in.uv);
    let du2 = dpdy(in.uv);
    let det = du1.x * du2.y - du1.y * du2.x;
    if (abs(det) >= 1e-12) {
        let inv = 1.0 / det;
        let T = (dp1 * du2.y - dp2 * du1.y) * inv;
        let B = (dp2 * du1.x - dp1 * du2.x) * inv;
        let t2 = dot(T, T);
        let b2 = dot(B, B);
        if (t2 > 1e-12 && b2 > 1e-12) {
            let Tn = T * (1.0 / sqrt(t2));
            let Bn = B * (1.0 / sqrt(b2));
            let nm = vec3<f32>(nrm_s.x * 2.0 - 1.0, nrm_s.y * 2.0 - 1.0, nrm_s.z * 2.0 - 1.0);
            let nms = vec3<f32>(nm.x * u.pbr1.w, nm.y * u.pbr1.w, nm.z);
            let nl = dot(nms, nms);
            if (nl > 1e-12) {
                let nmn = nms * (1.0 / sqrt(nl));
                let pert = Tn * nmn.x + Bn * nmn.y + n0 * nmn.z;
                let pl2 = dot(pert, pert);
                if (pl2 > 1e-12) {
                    n = pert * (1.0 / sqrt(pl2));
                }
            }
        }
    }

    let occ = mix(1.0, occ_s, u.pbr0.z);
    let em = u.pbr1.xyz * em_s;
    let L = hw_pbr_norm(u.light.xyz);
    let d = max(dot(n, L), 0.0);
    let k = u.light.w * occ + (1.0 - u.light.w) * d * u.lcol.w * vis;
    let diffuse = base * (1.0 - metallic) * u.lcol.rgb * k;
    let V = hw_pbr_norm(u.eye.xyz - in.wpos);
    let hv = L + V;
    var H = L;
    let hv2 = dot(hv, hv);
    if (hv2 > 1e-12) {
        H = hv * (1.0 / sqrt(hv2));
    }
    let shin = 128.0 + (4.0 - 128.0) * roughness;
    let spec_amt =
        (1.0 - u.light.w) * pow(max(dot(n, H), 0.0), shin) * (1.0 - roughness) * u.lcol.w * vis;
    let F0 = mix(vec3<f32>(0.04), base, vec3<f32>(metallic));
    let spec = u.lcol.rgb * F0 * spec_amt;
    return vec4<f32>(diffuse + spec + em, alpha);
}

// S9-A3: Cook-Torrance GGX direct lighting for one directional light. Pure arithmetic; no
// sampling or derivatives here (those stay in hw_pbr_shade_ggx's top-level uniform flow).
fn hw_pbr_ggx_one(
    n: vec3<f32>,
    V: vec3<f32>,
    base: vec3<f32>,
    f0: vec3<f32>,
    metallic: f32,
    r: f32,
    a2: f32,
    ndotv: f32,
    dir: vec3<f32>,
    light_color: vec3<f32>,
    vis: f32,
) -> vec3<f32> {
    let L = hw_pbr_norm(dir);
    let ndotl = max(dot(n, L), 0.0);
    if (ndotl <= 0.0 || ndotv <= 0.0) {
        return vec3<f32>(0.0);
    }
    let H = hw_pbr_norm(L + V);
    let ndoth = max(dot(n, H), 0.0);
    let vdoth = max(dot(V, H), 0.0);
    let dd = max(ndoth * ndoth * (a2 - 1.0) + 1.0, 1e-6);
    let D = a2 / (3.14159265 * dd * dd);
    let k = (r + 1.0) * (r + 1.0) / 8.0;
    let g1l = ndotl / (ndotl * (1.0 - k) + k);
    let g1v = ndotv / (ndotv * (1.0 - k) + k);
    let G = g1l * g1v;
    let F = f0 + (vec3<f32>(1.0) - f0) * pow(1.0 - vdoth, 5.0);
    let diffuse_brdf = (vec3<f32>(1.0) - F) * (1.0 - metallic) * base / 3.14159265;
    let spec_brdf = D * G * F / max(4.0 * ndotl * ndotv, 1e-6);
    return (diffuse_brdf + spec_brdf) * light_color * ndotl * vis;
}

// S9-A3: GGX PBR path. Sampling/TBN/normal-map/alpha order mirrors hw_pbr_shade (whose body is
// never modified); only the lighting arithmetic differs. Returns vec4(rgb, raw alpha).
fn hw_pbr_shade_ggx(in: VOutT, vis: f32) -> vec4<f32> {
    let base_s = textureSample(pbr_base_img, pbr_base_sampler, in.uv);
    let mr_s = textureSample(pbr_mr_img, pbr_mr_sampler, in.uv);
    let nrm_s = textureSample(pbr_nrm_img, pbr_nrm_sampler, in.uv);
    let occ_s = textureSample(pbr_occ_img, pbr_occ_sampler, in.uv).r;
    let em_s = textureSample(pbr_em_img, pbr_em_sampler, in.uv).rgb;

    let base = u.color.rgb * base_s.rgb;
    let alpha = u.pbr2.y * base_s.a;
    let rough = clamp(u.pbr0.y * mr_s.g, 0.0, 1.0);
    let r = clamp(rough, 0.04, 1.0);
    let a = r * r;
    let a2 = a * a;
    let metallic = clamp(u.pbr0.x * mr_s.b, 0.0, 1.0);

    let n0 = hw_pbr_norm((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    var n = n0;
    let dp1 = dpdx(in.wpos);
    let dp2 = dpdy(in.wpos);
    let du1 = dpdx(in.uv);
    let du2 = dpdy(in.uv);
    let det = du1.x * du2.y - du1.y * du2.x;
    if (abs(det) >= 1e-12) {
        let inv = 1.0 / det;
        let T = (dp1 * du2.y - dp2 * du1.y) * inv;
        let B = (dp2 * du1.x - dp1 * du2.x) * inv;
        let t2 = dot(T, T);
        let b2 = dot(B, B);
        if (t2 > 1e-12 && b2 > 1e-12) {
            let Tn = T * (1.0 / sqrt(t2));
            let Bn = B * (1.0 / sqrt(b2));
            let nm = vec3<f32>(nrm_s.x * 2.0 - 1.0, nrm_s.y * 2.0 - 1.0, nrm_s.z * 2.0 - 1.0);
            let nms = vec3<f32>(nm.x * u.pbr1.w, nm.y * u.pbr1.w, nm.z);
            let nl = dot(nms, nms);
            if (nl > 1e-12) {
                let nmn = nms * (1.0 / sqrt(nl));
                let pert = Tn * nmn.x + Bn * nmn.y + n0 * nmn.z;
                let pl2 = dot(pert, pert);
                if (pl2 > 1e-12) {
                    n = pert * (1.0 / sqrt(pl2));
                }
            }
        }
    }

    let occ = mix(1.0, occ_s, u.pbr0.z);
    let em = u.pbr1.xyz * em_s;
    let f0 = mix(vec3<f32>(0.04), base, vec3<f32>(metallic));
    let V = hw_pbr_norm(u.eye.xyz - in.wpos);
    let ndotv = max(dot(n, V), 0.0);

    var direct = hw_pbr_ggx_one(
        n, V, base, f0, metallic, r, a2, ndotv,
        u.light.xyz, u.lcol.rgb * u.lcol.w, vis
    );
    if (u.pbr3.z > 1.5) {
        direct = direct + hw_pbr_ggx_one(
            n, V, base, f0, metallic, r, a2, ndotv,
            u.ext_light0_dir.xyz, u.ext_light0_col.rgb * u.ext_light0_col.w, 1.0
        );
    }
    if (u.pbr3.z > 2.5) {
        direct = direct + hw_pbr_ggx_one(
            n, V, base, f0, metallic, r, a2, ndotv,
            u.ext_light1_dir.xyz, u.ext_light1_col.rgb * u.ext_light1_col.w, 1.0
        );
    }
    if (u.pbr3.z > 3.5) {
        direct = direct + hw_pbr_ggx_one(
            n, V, base, f0, metallic, r, a2, ndotv,
            u.ext_light2_dir.xyz, u.ext_light2_col.rgb * u.ext_light2_col.w, 1.0
        );
    }

    let diff_amb = base * (1.0 - metallic) * u.lcol.rgb * u.light.w * occ;
    let ibl_scale = u.pbr3.y * occ;
    let sky = u.ibl_sky.rgb;
    let ground = u.ibl_ground.rgb;
    let hemi_n = mix(ground, sky, clamp(0.5 + 0.5 * n.y, 0.0, 1.0)) * ibl_scale;
    let ibl_diff = base * (1.0 - metallic) * hemi_n;
    let R = reflect(-V, n);
    let hemi_r = mix(ground, sky, clamp(0.5 + 0.5 * R.y, 0.0, 1.0)) * ibl_scale;
    let c0 = vec4<f32>(-1.0, -0.0275, -0.572, 0.022);
    let c1 = vec4<f32>(1.0, 0.0425, 1.04, -0.04);
    let rr = r * c0 + c1;
    let a004 = min(rr.x * rr.x, exp2(-9.28 * clamp(ndotv, 0.0, 1.0))) * rr.x + rr.y;
    let AB = vec2<f32>(-1.04, 1.04) * a004 + rr.zw;
    let env_brdf = f0 * AB.x + vec3<f32>(AB.y);
    let ibl_spec = env_brdf * hemi_r;

    let rgb = direct + diff_amb + ibl_diff + ibl_spec + em;
    return vec4<f32>(rgb, alpha);
}

// S11: clay PBR path. Sampling order mirrors hw_pbr_shade (base/normal/occlusion/emissive;
// metallic-roughness is unused under clay). Called only from the uniform clay.c0.x branch.
fn hw_clay_pbr(in: VOutT, vis: f32) -> vec4<f32> {
    let base_s = textureSample(pbr_base_img, pbr_base_sampler, in.uv);
    let nrm_s = textureSample(pbr_nrm_img, pbr_nrm_sampler, in.uv);
    let occ_s = textureSample(pbr_occ_img, pbr_occ_sampler, in.uv).r;
    let em_s = textureSample(pbr_em_img, pbr_em_sampler, in.uv).rgb;

    let base_rgb = u.color.rgb * base_s.rgb;
    let alpha = u.pbr2.y * base_s.a;

    let n0 = hw_pbr_norm((u.model * vec4<f32>(in.nrm, 0.0)).xyz);
    var n = n0;
    let dp1 = dpdx(in.wpos);
    let dp2 = dpdy(in.wpos);
    let du1 = dpdx(in.uv);
    let du2 = dpdy(in.uv);
    let det = du1.x * du2.y - du1.y * du2.x;
    if (abs(det) >= 1e-12) {
        let inv = 1.0 / det;
        let T = (dp1 * du2.y - dp2 * du1.y) * inv;
        let B = (dp2 * du1.x - dp1 * du2.x) * inv;
        let t2 = dot(T, T);
        let b2 = dot(B, B);
        if (t2 > 1e-12 && b2 > 1e-12) {
            let Tn = T * (1.0 / sqrt(t2));
            let Bn = B * (1.0 / sqrt(b2));
            let nm = vec3<f32>(nrm_s.x * 2.0 - 1.0, nrm_s.y * 2.0 - 1.0, nrm_s.z * 2.0 - 1.0);
            let nms = vec3<f32>(nm.x * u.pbr1.w, nm.y * u.pbr1.w, nm.z);
            let nl = dot(nms, nms);
            if (nl > 1e-12) {
                let nmn = nms * (1.0 / sqrt(nl));
                let pert = Tn * nmn.x + Bn * nmn.y + n0 * nmn.z;
                let pl2 = dot(pert, pert);
                if (pl2 > 1e-12) {
                    n = pert * (1.0 / sqrt(pl2));
                }
            }
        }
    }

    let occ = mix(1.0, occ_s, u.pbr0.z);
    let em = u.pbr1.xyz * em_s;
    let b = clay_albedo(base_rgb, in.wpos);
    let rgb = clay_light(b, n, in.wpos, vis) * occ + em;
    return vec4<f32>(rgb, alpha);
}

@fragment
fn fs3p(in: VOutT) -> @location(0) vec4<f32> {
    var c: vec4<f32>;
    if (clay.c0.x > 0.5) {
        c = hw_clay_pbr(in, 1.0);
    } else if (u.pbr3.x > 0.5) {
        c = hw_pbr_shade_ggx(in, 1.0);
    } else {
        c = hw_pbr_shade(in, 1.0);
    }
    if (abs(u.pbr2.x - 1.0) < 0.5 && c.a < u.pbr0.w) {
        discard;
    }
    if (u.pbr2.x > 1.5) {
        return c;
    }
    return vec4<f32>(c.rgb, 1.0);
}

@fragment
fn fs3p_shadow(in: VOutT) -> @location(0) vec4<f32> {
    let vis = hw_shadow(shadow_map_tex, shadow_samp_tex, in.wpos);
    var c: vec4<f32>;
    if (clay.c0.x > 0.5) {
        c = hw_clay_pbr(in, vis);
    } else if (u.pbr3.x > 0.5) {
        c = hw_pbr_shade_ggx(in, vis);
    } else {
        c = hw_pbr_shade(in, vis);
    }
    if (abs(u.pbr2.x - 1.0) < 0.5 && c.a < u.pbr0.w) {
        discard;
    }
    if (u.pbr2.x > 1.5) {
        return c;
    }
    return vec4<f32>(c.rgb, 1.0);
}

// S9-A4: depth-only MASK shadow caster. Same vertex as fs3p, alpha-cutout discard in the
// fragment stage, no colour targets. Uses group 0 (kit uniform) and group 1 (pbr textures).
@fragment
fn fs_shadow_mask(in: VOutT) {
    let base_s = textureSample(pbr_base_img, pbr_base_sampler, in.uv);
    let base_alpha = u.pbr2.y * base_s.a;
    if base_alpha < u.pbr0.w {
        discard;
    }
}

// depth-only light pass: position in, light clip out (the per-draw uniform's mvp is lightVP*model)
@vertex
fn vs_shadow(@location(0) pos: vec3<f32>) -> @builtin(position) vec4<f32> {
    return u.mvp * vec4<f32>(pos, 1.0);
}

// ---- mip chain: one oversized triangle samples the previous level into the next one. wgpu has no
// mip generator, so the host records one of these passes per level. Bindings 4/5 keep the kit
// uniform (group 0 binding 0) untouched: the two layouts are never used by the same entry point. ----
@group(0) @binding(4) var blit_sampler: sampler;
@group(0) @binding(5) var blit_tex: texture_2d<f32>;

struct BOut {
    @builtin(position) clip: vec4<f32>,
    @location(0) uv: vec2<f32>,
};

@vertex
fn vsblit(@builtin(vertex_index) vi: u32) -> BOut {
    var tri: array<vec2<f32>, 3>;
    tri[0] = vec2<f32>(-1.0, -3.0);
    tri[1] = vec2<f32>(-1.0, 1.0);
    tri[2] = vec2<f32>(3.0, 1.0);
    let c = tri[vi];
    var out: BOut;
    out.clip = vec4<f32>(c, 0.0, 1.0);
    out.uv = vec2<f32>((c.x + 1.0) * 0.5, (1.0 - c.y) * 0.5);
    return out;
}

@fragment
fn fsblit(in: BOut) -> @location(0) vec4<f32> {
    return textureSample(blit_tex, blit_sampler, in.uv);
}

// ---- postFX: second pass. One oversized triangle samples the scene texture and grades it. ----
struct PU {
    // x = vignette (0 = none), y = brightness, z = contrast, w = saturation (0 = greyscale)
    fx: vec4<f32>,
};

@group(0) @binding(0) var post_sampler: sampler;
@group(0) @binding(1) var post_tex: texture_2d<f32>;
@group(0) @binding(2) var<uniform> pu: PU;

struct POut {
    @builtin(position) clip: vec4<f32>,
    @location(0) uv: vec2<f32>,
};

@vertex
fn vspost(@builtin(vertex_index) vi: u32) -> POut {
    var tri: array<vec2<f32>, 3>;
    tri[0] = vec2<f32>(-1.0, -3.0);
    tri[1] = vec2<f32>(-1.0, 1.0);
    tri[2] = vec2<f32>(3.0, 1.0);
    let c = tri[vi];
    var out: POut;
    out.clip = vec4<f32>(c, 0.0, 1.0);
    out.uv = vec2<f32>((c.x + 1.0) * 0.5, (1.0 - c.y) * 0.5);
    return out;
}

@fragment
fn fspost(in: POut) -> @location(0) vec4<f32> {
    let src = textureSample(post_tex, post_sampler, in.uv);
    var rgb = src.rgb * pu.fx.y;
    rgb = (rgb - vec3<f32>(0.5)) * pu.fx.z + vec3<f32>(0.5);
    let lum = dot(rgb, vec3<f32>(0.2126, 0.7152, 0.0722));
    rgb = mix(vec3<f32>(lum), rgb, pu.fx.w);
    let d = length(in.uv - vec2<f32>(0.5)) * 1.41421356;
    rgb = rgb * (1.0 - pu.fx.x * d * d);
    return vec4<f32>(clamp(rgb, vec3<f32>(0.0), vec3<f32>(1.0)), src.a);
}

// ---- postFX v2 (S5-B): the scene lands in an Rgba16Float target, so a fragment may carry a value
// above 1.0; this second pass is where bloom, exposure and tonemapping compress it back into 8 bits.
// The stage order is fixed: bloom -> *exposure -> tonemap -> brightness -> contrast -> saturation ->
// vignette -> clamp, with the scene alpha carried through untouched.
struct HU {
    // x = exposure, y = bloom strength, z = bloom threshold, w = tonemap code (0 none, 1 reinhard, 2 aces)
    hdr: vec4<f32>,
    // x = vignette, y = brightness, z = contrast, w = saturation (the legacy grade, now applied here)
    fx: vec4<f32>,
    // xy = one bloom-buffer texel step in uv (1/bw, 1/bh), zw unused
    dims: vec4<f32>,
};

@group(0) @binding(0) var hdr_sampler: sampler;
@group(0) @binding(1) var hdr_tex: texture_2d<f32>;
@group(0) @binding(2) var bloom_tex: texture_2d<f32>;
@group(0) @binding(3) var<uniform> hu: HU;

fn hw_bright(c: vec3<f32>, t: f32) -> vec3<f32> {
    return max(c - vec3<f32>(t), vec3<f32>(0.0));
}

fn hw_tonemap(c: vec3<f32>, mode: f32) -> vec3<f32> {
    let x = max(c, vec3<f32>(0.0));
    if (mode < 0.5) {
        return x;
    }
    if (mode < 1.5) {
        return x / (vec3<f32>(1.0) + x);
    }
    // ACES (Narkowicz fit), clamped to the displayable range
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), vec3<f32>(0.0), vec3<f32>(1.0));
}

// pass 1: bright-threshold then a horizontal-only 7-tap gaussian into the half-resolution buffer.
// Weights are fixed and normalised; the sampler is clamp-to-edge, so the edges use the border texel.
@fragment
fn fsbloom(in: POut) -> @location(0) vec4<f32> {
    let t = vec2<f32>(hu.dims.x, 0.0);
    var acc = hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv).rgb, hu.hdr.z) * 0.215208;
    acc = acc + hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv + t).rgb, hu.hdr.z) * 0.190724;
    acc = acc + hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv - t).rgb, hu.hdr.z) * 0.190724;
    acc = acc + hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv + 2.0 * t).rgb, hu.hdr.z) * 0.131402;
    acc = acc + hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv - 2.0 * t).rgb, hu.hdr.z) * 0.131402;
    acc = acc + hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv + 3.0 * t).rgb, hu.hdr.z) * 0.070270;
    acc = acc + hw_bright(textureSample(hdr_tex, hdr_sampler, in.uv - 3.0 * t).rgb, hu.hdr.z) * 0.070270;
    return vec4<f32>(acc, 1.0);
}

// pass 2 (inside the final composite): the same 7 taps applied vertically to the half-resolution
// buffer, so the two passes together are one separable 2D gaussian of fixed weights.
@fragment
fn fspost_hdr(in: POut) -> @location(0) vec4<f32> {
    let src = textureSample(hdr_tex, hdr_sampler, in.uv);
    var c = src.rgb;
    if (hu.hdr.y > 0.0) {
        let t = vec2<f32>(0.0, hu.dims.y);
        var b = textureSample(bloom_tex, hdr_sampler, in.uv).rgb * 0.215208;
        b = b + textureSample(bloom_tex, hdr_sampler, in.uv + t).rgb * 0.190724;
        b = b + textureSample(bloom_tex, hdr_sampler, in.uv - t).rgb * 0.190724;
        b = b + textureSample(bloom_tex, hdr_sampler, in.uv + 2.0 * t).rgb * 0.131402;
        b = b + textureSample(bloom_tex, hdr_sampler, in.uv - 2.0 * t).rgb * 0.131402;
        b = b + textureSample(bloom_tex, hdr_sampler, in.uv + 3.0 * t).rgb * 0.070270;
        b = b + textureSample(bloom_tex, hdr_sampler, in.uv - 3.0 * t).rgb * 0.070270;
        c = c + b * hu.hdr.y;
    }
    c = c * hu.hdr.x;
    c = hw_tonemap(c, hu.hdr.w);
    c = c * hu.fx.y;
    c = (c - vec3<f32>(0.5)) * hu.fx.z + vec3<f32>(0.5);
    let lum = dot(c, vec3<f32>(0.2126, 0.7152, 0.0722));
    c = mix(vec3<f32>(lum), c, hu.fx.w);
    let d = length(in.uv - vec2<f32>(0.5)) * 1.41421356;
    c = c * (1.0 - hu.fx.x * d * d);
    return vec4<f32>(clamp(c, vec3<f32>(0.0), vec3<f32>(1.0)), src.a);
}

// ---- S11: SSAA box resolve, depth min-resolve, depth-based outline ----
struct RU {
    p: vec4<f32>, // x = sample scale (1..=4)
};
@group(0) @binding(0) var resolve_src: texture_2d<f32>;
@group(0) @binding(1) var<uniform> resolve_u: RU;

@fragment
fn fsresolve(in: POut) -> @location(0) vec4<f32> {
    let dst = vec2<i32>(floor(in.clip.xy));
    let s = i32(resolve_u.p.x);
    var acc = vec4<f32>(0.0);
    for (var j: i32 = 0; j < 4; j = j + 1) {
        for (var i: i32 = 0; i < 4; i = i + 1) {
            if (i < s && j < s) {
                acc = acc + textureLoad(resolve_src, dst * s + vec2<i32>(i, j), 0);
            }
        }
    }
    return acc / f32(s * s);
}

@group(0) @binding(0) var resolve_depth_src: texture_depth_2d;
@group(0) @binding(1) var<uniform> resolve_depth_u: RU;

@fragment
fn fsresolve_depth(in: POut) -> @location(0) vec4<f32> {
    let dst = vec2<i32>(floor(in.clip.xy));
    let s = i32(resolve_depth_u.p.x);
    var m = 1.0;
    for (var j: i32 = 0; j < 4; j = j + 1) {
        for (var i: i32 = 0; i < 4; i = i + 1) {
            if (i < s && j < s) {
                let d = textureLoad(resolve_depth_src, dst * s + vec2<i32>(i, j), 0);
                m = min(m, d);
            }
        }
    }
    return vec4<f32>(m, 0.0, 0.0, 1.0);
}

struct OU {
    p0: vec4<f32>, // x width, y threshold, z near, w far
    p1: vec4<f32>, // rgb outline colour, w 0
};
@group(0) @binding(0) var outline_color: texture_2d<f32>;
@group(0) @binding(1) var outline_depth: texture_2d<f32>;
@group(0) @binding(2) var<uniform> outline_u: OU;

fn hw_lin_depth(z: f32, near: f32, far: f32) -> f32 {
    return near * far / max(far - z * (far - near), 1e-4);
}

@fragment
fn fsoutline(in: POut) -> @location(0) vec4<f32> {
    let dims = vec2<i32>(textureDimensions(outline_depth, 0));
    let pixel = vec2<i32>(floor(in.clip.xy));
    let pc = clamp(pixel, vec2<i32>(0), dims - vec2<i32>(1));
    let src = textureLoad(outline_color, pc, 0);
    let near = outline_u.p0.z;
    let far = outline_u.p0.w;
    let d0 = hw_lin_depth(textureLoad(outline_depth, pc, 0).x, near, far);
    let w = max(i32(outline_u.p0.x + 0.5), 1);
    let maxc = dims - vec2<i32>(1);
    let px = clamp(pc + vec2<i32>(w, 0), vec2<i32>(0), maxc);
    let nx = clamp(pc - vec2<i32>(w, 0), vec2<i32>(0), maxc);
    let py = clamp(pc + vec2<i32>(0, w), vec2<i32>(0), maxc);
    let ny = clamp(pc - vec2<i32>(0, w), vec2<i32>(0), maxc);
    let dp = hw_lin_depth(textureLoad(outline_depth, px, 0).x, near, far);
    let dn = hw_lin_depth(textureLoad(outline_depth, nx, 0).x, near, far);
    let dq = hw_lin_depth(textureLoad(outline_depth, py, 0).x, near, far);
    let dr = hw_lin_depth(textureLoad(outline_depth, ny, 0).x, near, far);
    let r0 = abs(dp - d0) / max(min(dp, d0), 1e-4);
    let r1 = abs(dn - d0) / max(min(dn, d0), 1e-4);
    let r2 = abs(dq - d0) / max(min(dq, d0), 1e-4);
    let r3 = abs(dr - d0) / max(min(dr, d0), 1e-4);
    let maxrel = max(max(r0, r1), max(r2, r3));
    if (maxrel > outline_u.p0.y) {
        return vec4<f32>(outline_u.p1.rgb, 1.0);
    }
    return src;
}
"#;

/// Direction the light comes from, and the ambient floor. One light, scene-wide: these stay the
/// defaults until a scene calls hw.kit.light, which is what keeps lightless scenes unchanged.
const LIGHT: [f32; 3] = [-0.35, 0.80, 0.50];
const AMBIENT: f32 = 0.25;
/// mvp(64) + model(64) + light(16) + lcol(16) + color(16) + eye(16) + spec(16) + lightVP(64) +
/// shadow(16) + pbr0/1/2(48) = 336, plus S9 pbr3/ibl/ext lights (144) = 480. The S5-C,
/// S7-C and S9 tails are appended, so every offset the older entries read is stable; existing
/// draws write zeros into the PBR/S9 tail.
const UNIFORM_BYTES: u64 = 480;
/// S5-C: one 1024x1024 Depth32Float shadow map per job, charged to the texture budget once.
const SHADOW_SIZE: u32 = 1024;
const SHADOW_BYTES: u64 = (SHADOW_SIZE as u64) * (SHADOW_SIZE as u64) * 4;
const DEPTH_FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Depth32Float;
/// postFX uniform: vignette, brightness, contrast, saturation
const FX_BYTES: u64 = 16;
/// The no-op grading. A canvas still holding exactly this renders the single-pass path, so scenes
/// that never call hw.kit.postFX produce byte-identical output to before this feature existed.
const FX_IDENTITY: [f32; 4] = [0.0, 1.0, 1.0, 1.0];
/// The HDR scene target format. Scene colour is written here unclamped, so >1 survives to the
/// composite pass; the canvas itself stays Rgba8Unorm, which is what every baseline frame reads.
const HDR_FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba16Float;
/// postFX v2 uniform: exposure/bloom/threshold/tonemap + the legacy grade + bloom texel step
const HDR_UNIFORM_BYTES: u64 = 48;
/// S11 clay/toon uniform: c0 + c1 (group 0 binding 1, non-dynamic, FRAGMENT).
const CLAY_BYTES: u64 = 32;
/// S11 SSAA resolve uniform: p = [ss, 0, 0, 0]
const RESOLVE_UNIFORM_BYTES: u64 = 16;
/// S11 outline uniform: p0 = [width, threshold, near, far], p1 = [r, g, b, 0]
const OUTLINE_UNIFORM_BYTES: u64 = 32;
/// S11 SSAA range: integer scale 1..=4 and an 8192-pixel internal dimension cap.
const AA_MAX: u32 = 4;
const AA_MAX_DIM: u64 = 8192;

/// S11-A toon shading settings (opt-in; defaults off with bands 3 / softness 0.12).
#[derive(Clone, Copy, Debug, PartialEq)]
struct ToonCfg {
    on: bool,
    bands: f32,
    softness: f32,
}

impl Default for ToonCfg {
    fn default() -> Self {
        ToonCfg { on: false, bands: 3.0, softness: 0.12 }
    }
}

/// S11-A matte clay material settings (opt-in; defaults off with grain 0.25 / scale 9 / wrap 0.35 /
/// rim 0.15 so "true" resets to these).
#[derive(Clone, Copy, Debug, PartialEq)]
struct MatCfg {
    on: bool,
    grain: f32,
    grain_scale: f32,
    wrap: f32,
    rim: f32,
}

impl Default for MatCfg {
    fn default() -> Self {
        MatCfg { on: false, grain: 0.25, grain_scale: 9.0, wrap: 0.35, rim: 0.15 }
    }
}

/// S11-A global clay/toon config. Sticky; default is fully OFF.
#[derive(Clone, Copy, Debug, PartialEq)]
struct ClayCfg {
    toon: ToonCfg,
    clay: MatCfg,
}

impl Default for ClayCfg {
    fn default() -> Self {
        ClayCfg { toon: ToonCfg::default(), clay: MatCfg::default() }
    }
}

impl ClayCfg {
    fn style_on(&self) -> bool {
        self.toon.on || self.clay.on
    }
    /// c0 = [style_on, toon_on, bands, softness], c1 = [wrap_eff, grain_eff, scale_eff, rim_eff]
    fn uniform(&self) -> [f32; 8] {
        let style = if self.style_on() { 1.0 } else { 0.0 };
        let toon = if self.toon.on { 1.0 } else { 0.0 };
        let (wrap, grain, scale, rim) = if self.clay.on {
            (self.clay.wrap, self.clay.grain, self.clay.grain_scale, self.clay.rim)
        } else {
            (0.0, 0.0, 9.0, 0.0)
        };
        [style, toon, self.toon.bands, self.toon.softness, wrap, grain, scale, rim]
    }
}

/// S11-B outline settings (depth-based, applied after the post/HDR composite).
#[derive(Clone, Copy, Debug, PartialEq)]
struct OutlineCfg {
    width: u32,
    color: [f32; 3],
    threshold: f32,
}

impl Default for OutlineCfg {
    fn default() -> Self {
        OutlineCfg { width: 2, color: [0.08, 0.07, 0.10], threshold: 0.08 }
    }
}

/// S11-C per-canvas finish config: aa scale and optional outline. default = legacy (off).
#[derive(Clone, Copy, Debug, PartialEq)]
struct FinishCfg {
    aa: u32,
    outline: Option<OutlineCfg>,
}

impl Default for FinishCfg {
    fn default() -> Self {
        FinishCfg { aa: 1, outline: None }
    }
}

impl FinishCfg {
    fn on(&self) -> bool {
        self.aa > 1 || self.outline.is_some()
    }
}

/// Tonemapping operator for the HDR composite. Only the three spellings below are accepted; the
/// value is part of the legacy gate, so "none" is required for the original 8-bit path.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Tonemap {
    None,
    Reinhard,
    Aces,
}

impl Tonemap {
    fn parse(s: &str) -> Option<Tonemap> {
        match s {
            "none" => Some(Tonemap::None),
            "reinhard" => Some(Tonemap::Reinhard),
            "aces" => Some(Tonemap::Aces),
            _ => None,
        }
    }
    fn name(self) -> &'static str {
        match self {
            Tonemap::None => "none",
            Tonemap::Reinhard => "reinhard",
            Tonemap::Aces => "aces",
        }
    }
    /// Shader code carried in HU.hdr.w (0 none, 1 reinhard, 2 aces).
    fn code(self) -> f32 {
        match self {
            Tonemap::None => 0.0,
            Tonemap::Reinhard => 1.0,
            Tonemap::Aces => 2.0,
        }
    }
}

/// S5-B postFX state. LEGACY (exposure 1, tonemap none, bloom 0) is the gate back to the original
/// single/zero-pass 8-bit path, so a scene that never opts in renders exactly what it used to.
#[derive(Clone, Copy, Debug, PartialEq)]
struct HdrCfg {
    exposure: f32,
    tonemap: Tonemap,
    bloom: f32,
    threshold: f32,
}

impl HdrCfg {
    const LEGACY: HdrCfg =
        HdrCfg { exposure: 1.0, tonemap: Tonemap::None, bloom: 0.0, threshold: 1.0 };
    /// true when the canvas must take the HDR composite instead of the legacy 8-bit path
    fn hdr(&self) -> bool {
        self.exposure != 1.0 || self.tonemap != Tonemap::None || self.bloom != 0.0
    }
}

#[derive(Clone, Debug)]
struct Tri {
    verts: [f64; 6],
    color: [f32; 4],
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Shape {
    Cube,
    Plane,
    /// Arbitrary glb geometry: the triangles live in Mesh::tris, so the analytic self-check traces
    /// them instead of an implicit shape.
    Gltf,
}

impl Shape {
    fn parse(name: &str) -> Result<Shape, String> {
        match name {
            "cube" => Ok(Shape::Cube),
            "plane" => Ok(Shape::Plane),
            other => Err(format!("hw: unknown mesh shape {other:?} (expected cube|plane)")),
        }
    }
    /// Local bounds of the unit shape: cube is +-0.5 on every axis, plane is +-0.5 on x/z at y=0.
    fn half(self) -> [f32; 3] {
        match self {
            Shape::Cube => [0.5, 0.5, 0.5],
            Shape::Plane => [0.5, 0.0, 0.5],
            Shape::Gltf => [0.0, 0.0, 0.0],
        }
    }
}

#[derive(Clone, Copy, Debug)]
struct Mat {
    color: [f32; 4],
    emissive: f32,
    /// Blinn-Phong highlight strength: 0 (the default) keeps the old fragment path bit for bit.
    specular: f32,
    /// Blinn-Phong exponent (1..=256, default 32); only read when specular > 0.
    shininess: f32,
}

/// One triangle of a glb mesh in mesh-local space (the node scale is already baked in) together
/// with the per-vertex normals the shader interpolates. The analytic pixel self-check traces these,
/// so glb scenes get the same verification the cube/plane path has.
#[derive(Clone, Copy, Debug)]
struct Tri3 {
    p: [[f32; 3]; 3],
    n: [[f32; 3]; 3],
}

/// S7-C PBR material state attached to a glb mesh. The shader reads the factors through the
/// uniform tail (pbr0/pbr1/pbr2) and the five texture pairs through the group 1 bind group.
struct PbrState {
    bind: wgpu::BindGroup,
    metallic: f32,
    roughness: f32,
    normal_scale: f32,
    occlusion_strength: f32,
    emissive: [f32; 3],
    /// 0 = OPAQUE, 1 = MASK, 2 = BLEND (the code carried in u.pbr2.x)
    alpha_mode: f32,
    /// baseColorFactor.a (carried in u.pbr2.y)
    base_alpha: f32,
    alpha_cutoff: f32,
}

struct Mesh {
    shape: Shape,
    size: f32,
    material: Option<Mat>,
    vbuf: wgpu::Buffer,
    ibuf: wgpu::Buffer,
    index_count: u32,
    index_format: wgpu::IndexFormat,
    /// empty for the implicit shapes (cube/plane), filled for shape == Shape::Gltf
    tris: Vec<Tri3>,
    /// one vec2 per vertex; None means the mesh cannot be textured (glb primitives carry no uv)
    uvbuf: Option<wgpu::Buffer>,
    /// texture id from hw.kit.texture, set by hw.kit.material (or the glb baseColor slot)
    tex: Option<u32>,
    /// detail texture id (hw.kit.material's detail field). The bind group below is the base +
    /// detail pair a detail pipeline draw binds at group 1; None keeps the plain textured path.
    detail: Option<u32>,
    detail_bind: Option<wgpu::BindGroup>,
    /// S7-C: Some only for glb primitives whose material takes the PBR pipeline
    pbr: Option<PbrState>,
}

/// One uploaded PNG (or the built-in checker) and the bind group every draw of it reuses.
struct TexEntry {
    _tex: wgpu::Texture,
    sampler: wgpu::Sampler,
    view: wgpu::TextureView,
    bind: wgpu::BindGroup,
    w: u32,
    h: u32,
    label: String,
}

/// S5-C shadow settings, part of the light state. OFF by default (strength 1.0, bias 0.002 are the
/// values a later opt-in starts from), so a scene that never mentions a shadow keeps the old path.
#[derive(Clone, Copy, Debug, PartialEq)]
struct ShadowCfg {
    on: bool,
    strength: f32,
    bias: f32,
}

impl Default for ShadowCfg {
    fn default() -> Self {
        ShadowCfg { on: false, strength: 1.0, bias: 0.002 }
    }
}

/// S9-A1: one additional directional light (up to 3 beyond hw.kit.light's primary).
#[derive(Clone, Copy, Debug, PartialEq)]
struct ExtLight {
    dir: [f32; 3],
    color: [f32; 3],
    intensity: f32,
}

/// S9-A1: opt-in GGX PBR / procedural IBL / extra-light configuration. Default is fully OFF and
/// matches legacy rendering bit for bit.
#[derive(Clone, Debug, PartialEq)]
struct PbrCfg {
    /// false = legacy (pbr3.x 0), true = GGX (pbr3.x 1)
    ggx: bool,
    ibl_intensity: f32,
    ibl_sky: [f32; 3],
    ibl_ground: [f32; 3],
    lights: Vec<ExtLight>,
    sort_blend: bool,
    mask_shadow: bool,
}

impl Default for PbrCfg {
    fn default() -> Self {
        PbrCfg {
            ggx: false,
            ibl_intensity: 0.0,
            ibl_sky: [1.0, 1.0, 1.0],
            ibl_ground: [0.25, 0.25, 0.25],
            lights: Vec::new(),
            sort_blend: false,
            mask_shadow: false,
        }
    }
}

/// One depth-only shadow map plus the comparison sampler and bind group that read it.
struct ShadowMap {
    _tex: wgpu::Texture,
    view: wgpu::TextureView,
    sampler: wgpu::Sampler,
    bind: wgpu::BindGroup,
}

/// The scene-wide light. The default reproduces the old fixed LIGHT/AMBIENT constants exactly, so a
/// scene that never calls hw.kit.light produces identical pixels.
#[derive(Clone, Copy, Debug)]
struct Light {
    /// direction toward the light; the shader normalises it
    dir: [f32; 3],
    /// per-channel colour; it tints both the diffuse term and the ambient floor
    rgb: [f32; 3],
    /// scales the diffuse term only, so intensity 0 leaves the ambient floor visible
    intensity: f32,
    ambient: f32,
    /// S5-C shadow settings (off unless a scene opts in)
    shadow: ShadowCfg,
}

impl Default for Light {
    fn default() -> Self {
        Light { dir: LIGHT, rgb: [1.0, 1.0, 1.0], intensity: 1.0, ambient: AMBIENT, shadow: ShadowCfg::default() }
    }
}

#[derive(Clone, Copy, Debug)]
struct Camera {
    vp: M4,
    eye: V3,
    fwd: V3,
    right: V3,
    up: V3,
    tan_half_fov: f32,
    aspect: f32,
    /// S11-B: depth linearisation range for the outline pass
    near: f32,
    far: f32,
}

#[derive(Clone, Copy, Debug)]
struct Draw3 {
    mesh: u32,
    camera: u32,
    pos: V3,
    rot: V3,
    scale: f32,
    color: Option<[f32; 4]>,
}

struct Canvas {
    w: u32,
    h: u32,
    clear: [f32; 4],
    tris: Vec<Tri>,
    draws: Vec<Draw3>,
    texture: wgpu::Texture,
    view: wgpu::TextureView,
    depth: wgpu::Texture,
    depth_view: wgpu::TextureView,
    readback: wgpu::Buffer,
    vbuf: Option<wgpu::Buffer>,
    vbuf_size: u64,
    ubuf: Option<wgpu::Buffer>,
    ubuf_slots: u32,
    ubind: Option<wgpu::BindGroup>,
    /// S5-C: per-draw light-space MVP buffer (same U layout, only mvp read by vs_shadow)
    shadow_ubuf: Option<wgpu::Buffer>,
    shadow_slots: u32,
    shadow_ubind: Option<wgpu::BindGroup>,
    /// postFX state per canvas: [vignette, brightness, contrast, saturation]
    fx: [f32; 4],
    fx_tex: Option<wgpu::Texture>,
    fx_view: Option<wgpu::TextureView>,
    fx_ubuf: Option<wgpu::Buffer>,
    fx_bind: Option<wgpu::BindGroup>,
    /// S5-B: exposure/tonemap/bloom. LEGACY unless a scene opts in.
    hdr: HdrCfg,
    /// Rgba16Float scene target the composite pass samples (allocated on first HDR frame only)
    hdr_tex: Option<wgpu::Texture>,
    hdr_view: Option<wgpu::TextureView>,
    hdr_samp: Option<wgpu::Sampler>,
    hdr_ubuf: Option<wgpu::Buffer>,
    /// composite bind group (scene + bloom + uniform); binding 2 falls back to the scene view when
    /// no bloom buffer exists, and the shader skips the tap because bloom strength is 0
    hdr_bind: Option<wgpu::BindGroup>,
    /// half-resolution bloom buffer (pass 1 target), allocated only once bloom > 0
    bloom_tex: Option<wgpu::Texture>,
    bloom_view: Option<wgpu::TextureView>,
    bloom_bind: Option<wgpu::BindGroup>,
    /// last settings announced on the host log, so POSTFX_HDR is one line per change, not per frame
    hdr_logged: Option<HdrCfg>,
    /// set once the first bloom frame waives the analytic self-check (recorded in the host log)
    hdr_waived: bool,
    padded: usize,
    bytes: u64,
    /// S7-C: PBR_ALPHA_WAIVER is logged once per canvas, not per frame
    pbr_alpha_waived: bool,
    /// S11: finish config (aa/outline); default off = legacy path
    finish: FinishCfg,
    /// S11: last FINISH11 settings announced; None when finish is off
    finish_logged: Option<FinishCfg>,
    /// S11: CLAY11_WAIVER / FINISH11_WAIVER logged once per canvas
    clay_waived: bool,
    finish_waived: bool,
}

/// S7-C global 1x1 fallback textures + default linear sampler for missing PBR slots. Kept on Gpu so
/// they live for the device lifetime; 16 bytes total (not charged to the job texture budget).
struct PbrFallback {
    _white_srgb_tex: wgpu::Texture,
    white_srgb_view: wgpu::TextureView,
    _white_lin_tex: wgpu::Texture,
    white_lin_view: wgpu::TextureView,
    _normal_lin_tex: wgpu::Texture,
    normal_lin_view: wgpu::TextureView,
    sampler: wgpu::Sampler,
}

pub struct Gpu {
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub pipeline2d: wgpu::RenderPipeline,
    pub pipeline3d: wgpu::RenderPipeline,
    pub pipeline3d_tex: wgpu::RenderPipeline,
    /// textured + detail: group 1 = sampler/tex (0/1) + detail sampler/tex (2/3)
    pub pipeline3d_detail: wgpu::RenderPipeline,
    pub pipeline_post: wgpu::RenderPipeline,
    /// S5-B: the same scene pipelines retargeted at Rgba16Float (legacy ones stay untouched)
    pub pipeline2d_hdr: wgpu::RenderPipeline,
    pub pipeline3d_hdr: wgpu::RenderPipeline,
    pub pipeline3d_tex_hdr: wgpu::RenderPipeline,
    pub pipeline3d_detail_hdr: wgpu::RenderPipeline,
    /// bloom pass 1 (horizontal) and the final HDR composite (pass 2 + exposure/tonemap/grade)
    pub pipeline_bloom: wgpu::RenderPipeline,
    pub pipeline_post_hdr: wgpu::RenderPipeline,
    /// S5-C: the depth-only light pass and the six shadow colour variants (3 shapes x 2 targets)
    pub pipeline_shadow: wgpu::RenderPipeline,
    /// S9-A4: depth-only MASK shadow caster (vs3p + fs_shadow_mask, layout [bgl3, bgl_pbr])
    pub pipeline_shadow_pbr_mask: wgpu::RenderPipeline,
    pub pipeline3d_shadow: wgpu::RenderPipeline,
    pub pipeline3d_tex_shadow: wgpu::RenderPipeline,
    pub pipeline3d_detail_shadow: wgpu::RenderPipeline,
    pub pipeline3d_shadow_hdr: wgpu::RenderPipeline,
    pub pipeline3d_tex_shadow_hdr: wgpu::RenderPipeline,
    pub pipeline3d_detail_shadow_hdr: wgpu::RenderPipeline,
    /// S7-C: PBR variants = (Rgba8Unorm / Rgba16Float) x (no shadow / shadow) x (opaque+mask / blend)
    pub pipeline3d_pbr: wgpu::RenderPipeline,
    pub pipeline3d_pbr_shadow: wgpu::RenderPipeline,
    pub pipeline3d_pbr_hdr: wgpu::RenderPipeline,
    pub pipeline3d_pbr_shadow_hdr: wgpu::RenderPipeline,
    pub pipeline3d_pbr_blend: wgpu::RenderPipeline,
    pub pipeline3d_pbr_shadow_blend: wgpu::RenderPipeline,
    pub pipeline3d_pbr_hdr_blend: wgpu::RenderPipeline,
    pub pipeline3d_pbr_shadow_hdr_blend: wgpu::RenderPipeline,
    /// mip-chain blit, one pipeline per texture format so the target format always matches
    pub pipeline_blit_unorm: wgpu::RenderPipeline,
    pub pipeline_blit_srgb: wgpu::RenderPipeline,
    /// S11 finish passes: SSAA box resolve (unorm / hdr), depth min-resolve and outline
    pub pipeline_resolve_unorm: wgpu::RenderPipeline,
    pub pipeline_resolve_hdr: wgpu::RenderPipeline,
    pub pipeline_resolve_depth: wgpu::RenderPipeline,
    pub pipeline_outline: wgpu::RenderPipeline,
    pub bgl3: wgpu::BindGroupLayout,
    pub bgl_tex: wgpu::BindGroupLayout,
    pub bgl_tex_detail: wgpu::BindGroupLayout,
    pub bgl_blit: wgpu::BindGroupLayout,
    pub bgl_post: wgpu::BindGroupLayout,
    pub bgl_hdr: wgpu::BindGroupLayout,
    /// S11 finish bind group layouts: color resolve, depth resolve, outline
    pub bgl_resolve: wgpu::BindGroupLayout,
    pub bgl_dresolve: wgpu::BindGroupLayout,
    pub bgl_outline: wgpu::BindGroupLayout,
    /// S11: Nearest sampler for the finish FX bind group (bgl_post binding 0)
    finish_sampler: wgpu::Sampler,
    /// S5-C: comparison sampler (0) + depth texture (1), bound at group 1 or 2 by the shadow entries
    pub bgl_shadow: wgpu::BindGroupLayout,
    /// S7-C: group 1 PBR texture pairs, bindings 0..9 = base, mr, normal, occlusion, emissive
    pub bgl_pbr: wgpu::BindGroupLayout,
    /// min_uniform_buffer_offset_alignment: per-draw uniform slot stride
    pub slot_align: u32,
    /// S9: raw device min_uniform_buffer_offset_alignment (for the PBR9_UNIFORM log)
    pub uniform_align: u32,
    /// S7-C: 1x1 white/flat-normal fallbacks + default linear sampler for missing PBR slots
    pbr_fallback: PbrFallback,
    pub adapter: String,
    pub backend: String,
}

/// One scene pipeline for a given colour target format. The legacy Rgba8Unorm pipelines are built
/// inline above (they predate this helper and must not change); the S5-B HDR copies go through here
/// with the same entries and a depth state that matches the 2D (never writes, Always) or 3D
/// (writes, LessEqual) path.
#[allow(clippy::too_many_arguments)]
fn scene_pipeline(
    device: &wgpu::Device,
    shader: &wgpu::ShaderModule,
    label: &str,
    layout: Option<&wgpu::PipelineLayout>,
    buffers: &[Option<wgpu::VertexBufferLayout<'_>>],
    ventry: &str,
    fentry: &str,
    format: wgpu::TextureFormat,
    flat_2d: bool,
    blend: Option<wgpu::BlendState>,
) -> wgpu::RenderPipeline {
    let (depth_write, depth_compare) = if flat_2d {
        (false, wgpu::CompareFunction::Always)
    } else {
        (true, wgpu::CompareFunction::LessEqual)
    };
    device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some(label),
        layout,
        vertex: wgpu::VertexState {
            module: shader,
            entry_point: Some(ventry),
            compilation_options: Default::default(),
            buffers,
        },
        primitive: wgpu::PrimitiveState {
            topology: wgpu::PrimitiveTopology::TriangleList,
            front_face: wgpu::FrontFace::Ccw,
            cull_mode: None,
            ..Default::default()
        },
        depth_stencil: Some(wgpu::DepthStencilState {
            format: DEPTH_FORMAT,
            depth_write_enabled: Some(depth_write),
            depth_compare: Some(depth_compare),
            stencil: wgpu::StencilState::default(),
            bias: wgpu::DepthBiasState::default(),
        }),
        multisample: wgpu::MultisampleState::default(),
        fragment: Some(wgpu::FragmentState {
            module: shader,
            entry_point: Some(fentry),
            compilation_options: Default::default(),
            targets: &[Some(wgpu::ColorTargetState { format, blend, write_mask: wgpu::ColorWrites::ALL })],
        }),
        multiview_mask: None,
        cache: None,
    })
}

impl Gpu {
    /// Created exactly once for the daemon's lifetime (Stage 1 init path).
    pub fn new() -> Result<Gpu, String> {
        let mut instance_desc = wgpu::InstanceDescriptor::new_without_display_handle();
        instance_desc.backends = wgpu::Backends::METAL;
        let instance = wgpu::Instance::new(instance_desc);
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..Default::default()
        }))
        .map_err(|e| format!("no Metal adapter: {e}"))?;
        let info = adapter.get_info();
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("hwarod"),
            required_features: wgpu::Features::empty(),
            required_limits: adapter.limits(),
            default_queue: wgpu::QueueDescriptor { label: Some("hwarod") },
            experimental_features: wgpu::ExperimentalFeatures::disabled(),
            memory_hints: wgpu::MemoryHints::default(),
            trace: wgpu::Trace::Off,
        }))
        .map_err(|e| format!("no device: {e}"))?;

        let format = wgpu::TextureFormat::Rgba8Unorm;
        let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("scene"),
            source: wgpu::ShaderSource::Wgsl(WGSL.into()),
        });

        let pipeline2d = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("tri2d"),
            layout: None,
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vs"),
                compilation_options: Default::default(),
                buffers: &[Some(wgpu::VertexBufferLayout {
                    array_stride: 24,
                    step_mode: wgpu::VertexStepMode::Vertex,
                    attributes: &[
                        wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x2, offset: 0, shader_location: 0 },
                        wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x4, offset: 8, shader_location: 1 },
                    ],
                })],
            },
            primitive: wgpu::PrimitiveState::default(),
            depth_stencil: Some(wgpu::DepthStencilState {
                format: DEPTH_FORMAT,
                depth_write_enabled: Some(false),
                depth_compare: Some(wgpu::CompareFunction::Always),
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: Some("fs"),
                compilation_options: Default::default(),
                targets: &[Some(wgpu::ColorTargetState {
                    format,
                    blend: Some(wgpu::BlendState::ALPHA_BLENDING),
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            multiview_mask: None,
            cache: None,
        });

        let bgl3 = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("kit uniform"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::VERTEX_FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: true,
                        min_binding_size: wgpu::BufferSize::new(UNIFORM_BYTES),
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: wgpu::BufferSize::new(CLAY_BYTES),
                    },
                    count: None,
                },
            ],
        });

        let bgl_tex = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("kit texture"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
            ],
        });

        let pipeline3d = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("kit3d"),
            layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("kit3d"),
                bind_group_layouts: &[Some(&bgl3)],
                immediate_size: 0,
            })),
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vs3"),
                compilation_options: Default::default(),
                buffers: &[Some(wgpu::VertexBufferLayout {
                    array_stride: 24,
                    step_mode: wgpu::VertexStepMode::Vertex,
                    attributes: &[
                        wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                        wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
                    ],
                })],
            },
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState {
                format: DEPTH_FORMAT,
                depth_write_enabled: Some(true),
                depth_compare: Some(wgpu::CompareFunction::LessEqual),
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: Some("fs3"),
                compilation_options: Default::default(),
                targets: &[Some(wgpu::ColorTargetState { format, blend: None, write_mask: wgpu::ColorWrites::ALL })],
            }),
            multiview_mask: None,
            cache: None,
        });

        // textured kit draws: the same uniform group plus sampler(0)+texture(1) in group 1, and a
        // second vertex buffer carrying uv. Only draws whose material names a texture use this.
        let pipeline3d_tex = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("kit3d textured"),
            layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("kit3d textured"),
                bind_group_layouts: &[Some(&bgl3), Some(&bgl_tex)],
                immediate_size: 0,
            })),
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vs3t"),
                compilation_options: Default::default(),
                buffers: &[
                    Some(wgpu::VertexBufferLayout {
                        array_stride: 24,
                        step_mode: wgpu::VertexStepMode::Vertex,
                        attributes: &[
                            wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                            wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
                        ],
                    }),
                    Some(wgpu::VertexBufferLayout {
                        array_stride: 8,
                        step_mode: wgpu::VertexStepMode::Vertex,
                        attributes: &[wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x2, offset: 0, shader_location: 2 }],
                    }),
                ],
            },
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState {
                format: DEPTH_FORMAT,
                depth_write_enabled: Some(true),
                depth_compare: Some(wgpu::CompareFunction::LessEqual),
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: Some("fs3t"),
                compilation_options: Default::default(),
                targets: &[Some(wgpu::ColorTargetState { format, blend: None, write_mask: wgpu::ColorWrites::ALL })],
            }),
            multiview_mask: None,
            cache: None,
        });

        // detail variant: the textured layout plus a second sampler/texture pair at 2/3
        let bgl_tex_detail = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("kit texture detail"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 2,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 3,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
            ],
        });

        let pipeline3d_detail = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("kit3d textured detail"),
            layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("kit3d textured detail"),
                bind_group_layouts: &[Some(&bgl3), Some(&bgl_tex_detail)],
                immediate_size: 0,
            })),
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vs3t"),
                compilation_options: Default::default(),
                buffers: &[
                    Some(wgpu::VertexBufferLayout {
                        array_stride: 24,
                        step_mode: wgpu::VertexStepMode::Vertex,
                        attributes: &[
                            wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                            wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
                        ],
                    }),
                    Some(wgpu::VertexBufferLayout {
                        array_stride: 8,
                        step_mode: wgpu::VertexStepMode::Vertex,
                        attributes: &[wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x2, offset: 0, shader_location: 2 }],
                    }),
                ],
            },
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState {
                format: DEPTH_FORMAT,
                depth_write_enabled: Some(true),
                depth_compare: Some(wgpu::CompareFunction::LessEqual),
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: Some("fs3td"),
                compilation_options: Default::default(),
                targets: &[Some(wgpu::ColorTargetState { format, blend: None, write_mask: wgpu::ColorWrites::ALL })],
            }),
            multiview_mask: None,
            cache: None,
        });

        // ---- S5-C shadow map: a 1024x1024 Depth32Float target written by a depth-only pass and
        // read by the shadow colour variants. The depth texture can only be sampled through a
        // comparison sampler, which is what bgl_shadow declares. ----
        let bgl_shadow = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("shadow map"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Comparison),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Depth,
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
            ],
        });
        // plain shadow: [uniform, shadow] / textured + detail: [uniform, texture(s), shadow]
        let layout3_shadow = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d shadow"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_shadow)],
            immediate_size: 0,
        });
        let layout_tex_shadow = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d textured shadow"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_tex), Some(&bgl_shadow)],
            immediate_size: 0,
        });
        let layout_detail_shadow = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d textured detail shadow"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_tex_detail), Some(&bgl_shadow)],
            immediate_size: 0,
        });
        let sh_vb3: [Option<wgpu::VertexBufferLayout>; 1] = [Some(wgpu::VertexBufferLayout {
            array_stride: 24,
            step_mode: wgpu::VertexStepMode::Vertex,
            attributes: &[
                wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
            ],
        })];
        let sh_vbt: [Option<wgpu::VertexBufferLayout>; 2] = [
            Some(wgpu::VertexBufferLayout {
                array_stride: 24,
                step_mode: wgpu::VertexStepMode::Vertex,
                attributes: &[
                    wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                    wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
                ],
            }),
            Some(wgpu::VertexBufferLayout {
                array_stride: 8,
                step_mode: wgpu::VertexStepMode::Vertex,
                attributes: &[wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x2, offset: 0, shader_location: 2 }],
            }),
        ];
        // the light pass: position only (stride 24, loc 0), no fragment stage, depth written
        let shadow_vb: [Option<wgpu::VertexBufferLayout>; 1] = [Some(wgpu::VertexBufferLayout {
            array_stride: 24,
            step_mode: wgpu::VertexStepMode::Vertex,
            attributes: &[wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 }],
        })];
        let pipeline_shadow = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("shadow depth"),
            layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("shadow depth"),
                bind_group_layouts: &[Some(&bgl3)],
                immediate_size: 0,
            })),
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vs_shadow"),
                compilation_options: Default::default(),
                buffers: &shadow_vb,
            },
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState {
                format: DEPTH_FORMAT,
                depth_write_enabled: Some(true),
                depth_compare: Some(wgpu::CompareFunction::LessEqual),
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            fragment: None,
            multiview_mask: None,
            cache: None,
        });
        let shadow_pipeline = |label: &str, layout: &wgpu::PipelineLayout, buffers: &[Option<wgpu::VertexBufferLayout>], ventry: &str, fentry: &str, fmt: wgpu::TextureFormat| {
            scene_pipeline(&device, &shader, label, Some(layout), buffers, ventry, fentry, fmt, false, None)
        };
        let pipeline3d_shadow =
            shadow_pipeline("kit3d shadow", &layout3_shadow, &sh_vb3, "vs3", "fs3_shadow", wgpu::TextureFormat::Rgba8Unorm);
        let pipeline3d_tex_shadow =
            shadow_pipeline("kit3d textured shadow", &layout_tex_shadow, &sh_vbt, "vs3t", "fs3t_shadow", wgpu::TextureFormat::Rgba8Unorm);
        let pipeline3d_detail_shadow = shadow_pipeline(
            "kit3d textured detail shadow",
            &layout_detail_shadow,
            &sh_vbt,
            "vs3t",
            "fs3td_shadow",
            wgpu::TextureFormat::Rgba8Unorm,
        );
        // the same three entries again for the S5-B Rgba16Float target
        let pipeline3d_shadow_hdr =
            shadow_pipeline("kit3d shadow hdr", &layout3_shadow, &sh_vb3, "vs3", "fs3_shadow", HDR_FORMAT);
        let pipeline3d_tex_shadow_hdr =
            shadow_pipeline("kit3d textured shadow hdr", &layout_tex_shadow, &sh_vbt, "vs3t", "fs3t_shadow", HDR_FORMAT);
        let pipeline3d_detail_shadow_hdr = shadow_pipeline(
            "kit3d textured detail shadow hdr",
            &layout_detail_shadow,
            &sh_vbt,
            "vs3t",
            "fs3td_shadow",
            HDR_FORMAT,
        );
        // ---- S7-C PBR: group 1 bindings 0..9 are five sampler/texture pairs (base, mr, normal,
        // occlusion, emissive); all fragment-visible and filterable. Shadow variants append
        // bgl_shadow at group 2. Eight variants from one helper factory. ----
        let mut pbr_bgl_entries: Vec<wgpu::BindGroupLayoutEntry> = Vec::with_capacity(10);
        for pair in 0..5u32 {
            pbr_bgl_entries.push(wgpu::BindGroupLayoutEntry {
                binding: pair * 2,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                count: None,
            });
            pbr_bgl_entries.push(wgpu::BindGroupLayoutEntry {
                binding: pair * 2 + 1,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Float { filterable: true },
                    view_dimension: wgpu::TextureViewDimension::D2,
                    multisampled: false,
                },
                count: None,
            });
        }
        let bgl_pbr = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("kit pbr texture"),
            entries: &pbr_bgl_entries,
        });
        let layout_pbr = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d pbr"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_pbr)],
            immediate_size: 0,
        });
        let layout_pbr_shadow = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d pbr shadow"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_pbr), Some(&bgl_shadow)],
            immediate_size: 0,
        });
        let pbr_pipeline = |label: &str,
                            layout: &wgpu::PipelineLayout,
                            fmt: wgpu::TextureFormat,
                            blend: bool,
                            shadow: bool| {
            let fentry = if shadow { "fs3p_shadow" } else { "fs3p" };
            device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some(label),
                layout: Some(layout),
                vertex: wgpu::VertexState {
                    module: &shader,
                    entry_point: Some("vs3p"),
                    compilation_options: Default::default(),
                    buffers: &sh_vbt,
                },
                primitive: wgpu::PrimitiveState {
                    topology: wgpu::PrimitiveTopology::TriangleList,
                    front_face: wgpu::FrontFace::Ccw,
                    cull_mode: None,
                    ..Default::default()
                },
                depth_stencil: Some(wgpu::DepthStencilState {
                    format: DEPTH_FORMAT,
                    depth_write_enabled: Some(!blend),
                    depth_compare: Some(wgpu::CompareFunction::LessEqual),
                    stencil: wgpu::StencilState::default(),
                    bias: wgpu::DepthBiasState::default(),
                }),
                multisample: wgpu::MultisampleState::default(),
                fragment: Some(wgpu::FragmentState {
                    module: &shader,
                    entry_point: Some(fentry),
                    compilation_options: Default::default(),
                    targets: &[Some(wgpu::ColorTargetState {
                        format: fmt,
                        blend: if blend { Some(wgpu::BlendState::ALPHA_BLENDING) } else { None },
                        write_mask: wgpu::ColorWrites::ALL,
                    })],
                }),
                multiview_mask: None,
                cache: None,
            })
        };
        let pipeline3d_pbr =
            pbr_pipeline("kit3d pbr", &layout_pbr, wgpu::TextureFormat::Rgba8Unorm, false, false);
        let pipeline3d_pbr_shadow =
            pbr_pipeline("kit3d pbr shadow", &layout_pbr_shadow, wgpu::TextureFormat::Rgba8Unorm, false, true);
        let pipeline3d_pbr_hdr = pbr_pipeline("kit3d pbr hdr", &layout_pbr, HDR_FORMAT, false, false);
        let pipeline3d_pbr_shadow_hdr =
            pbr_pipeline("kit3d pbr shadow hdr", &layout_pbr_shadow, HDR_FORMAT, false, true);
        let pipeline3d_pbr_blend =
            pbr_pipeline("kit3d pbr blend", &layout_pbr, wgpu::TextureFormat::Rgba8Unorm, true, false);
        let pipeline3d_pbr_shadow_blend =
            pbr_pipeline("kit3d pbr shadow blend", &layout_pbr_shadow, wgpu::TextureFormat::Rgba8Unorm, true, true);
        let pipeline3d_pbr_hdr_blend = pbr_pipeline("kit3d pbr hdr blend", &layout_pbr, HDR_FORMAT, true, false);
        let pipeline3d_pbr_shadow_hdr_blend =
            pbr_pipeline("kit3d pbr shadow hdr blend", &layout_pbr_shadow, HDR_FORMAT, true, true);
        // S9-A4: opt-in MASK shadow caster (depth-only, no colour targets, alpha cutoff in fragment)
        let pipeline_shadow_pbr_mask = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("shadow depth pbr mask"),
            layout: Some(&layout_pbr),
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vs3p"),
                compilation_options: Default::default(),
                buffers: &sh_vbt,
            },
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                ..Default::default()
            },
            depth_stencil: Some(wgpu::DepthStencilState {
                format: DEPTH_FORMAT,
                depth_write_enabled: Some(true),
                depth_compare: Some(wgpu::CompareFunction::LessEqual),
                stencil: wgpu::StencilState::default(),
                bias: wgpu::DepthBiasState::default(),
            }),
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: Some("fs_shadow_mask"),
                compilation_options: Default::default(),
                targets: &[],
            }),
            multiview_mask: None,
            cache: None,
        });

        // global 1x1 replacements for missing PBR slots: white sRGB (base/emissive), white linear
        // (mr/occlusion), flat normal (128,128,255) linear; 16 bytes each, not charged to the budget.
        let (white_srgb_tex, white_srgb_view) =
            tiny_texture(&device, &queue, "pbr white srgb", [255, 255, 255, 255], true);
        let (white_lin_tex, white_lin_view) =
            tiny_texture(&device, &queue, "pbr white linear", [255, 255, 255, 255], false);
        let (normal_lin_tex, normal_lin_view) =
            tiny_texture(&device, &queue, "pbr flat normal", [128, 128, 255, 255], false);
        let pbr_sampler = device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("pbr fallback sampler"),
            address_mode_u: wgpu::AddressMode::Repeat,
            address_mode_v: wgpu::AddressMode::Repeat,
            address_mode_w: wgpu::AddressMode::Repeat,
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            mipmap_filter: wgpu::MipmapFilterMode::Nearest,
            ..Default::default()
        });
        let pbr_fallback = PbrFallback {
            _white_srgb_tex: white_srgb_tex,
            white_srgb_view,
            _white_lin_tex: white_lin_tex,
            white_lin_view,
            _normal_lin_tex: normal_lin_tex,
            normal_lin_view,
            sampler: pbr_sampler,
        };

        // mip blit: one sampler + one texture at group 0, no vertex buffer, no depth
        let bgl_blit = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("mip blit"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 4,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 5,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
            ],
        });
        let blit_pipeline = |label: &str, fmt: wgpu::TextureFormat| {
            device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some(label),
                layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                    label: Some(label),
                    bind_group_layouts: &[Some(&bgl_blit)],
                    immediate_size: 0,
                })),
                vertex: wgpu::VertexState {
                    module: &shader,
                    entry_point: Some("vsblit"),
                    compilation_options: Default::default(),
                    buffers: &[],
                },
                primitive: wgpu::PrimitiveState {
                    topology: wgpu::PrimitiveTopology::TriangleList,
                    front_face: wgpu::FrontFace::Ccw,
                    cull_mode: None,
                    ..Default::default()
                },
                depth_stencil: None,
                multisample: wgpu::MultisampleState::default(),
                fragment: Some(wgpu::FragmentState {
                    module: &shader,
                    entry_point: Some("fsblit"),
                    compilation_options: Default::default(),
                    targets: &[Some(wgpu::ColorTargetState { format: fmt, blend: None, write_mask: wgpu::ColorWrites::ALL })],
                }),
                multiview_mask: None,
                cache: None,
            })
        };
        let pipeline_blit_unorm = blit_pipeline("mip blit unorm", wgpu::TextureFormat::Rgba8Unorm);
        let pipeline_blit_srgb = blit_pipeline("mip blit srgb", wgpu::TextureFormat::Rgba8UnormSrgb);

        // postFX: sampler(0) + scene texture(1) + fx uniform(2); no depth, no vertex buffer
        let bgl_post = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("postfx"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 2,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: wgpu::BufferSize::new(FX_BYTES),
                    },
                    count: None,
                },
            ],
        });

        let pipeline_post = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("postfx"),
            layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                label: Some("postfx"),
                bind_group_layouts: &[Some(&bgl_post)],
                immediate_size: 0,
            })),
            vertex: wgpu::VertexState {
                module: &shader,
                entry_point: Some("vspost"),
                compilation_options: Default::default(),
                buffers: &[],
            },
            primitive: wgpu::PrimitiveState {
                topology: wgpu::PrimitiveTopology::TriangleList,
                front_face: wgpu::FrontFace::Ccw,
                cull_mode: None,
                ..Default::default()
            },
            depth_stencil: None,
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &shader,
                entry_point: Some("fspost"),
                compilation_options: Default::default(),
                targets: &[Some(wgpu::ColorTargetState { format, blend: None, write_mask: wgpu::ColorWrites::ALL })],
            }),
            multiview_mask: None,
            cache: None,
        });

        // ---- S5-B HDR: the scene pipelines again with only the colour target format changed
        // (Rgba16Float, so a fragment may write >1). Vertex/fragment entries are the same ones, so
        // both paths shade identically; the legacy pipelines above are never modified. ----
        let hdr_vb3: [Option<wgpu::VertexBufferLayout>; 1] = [Some(wgpu::VertexBufferLayout {
            array_stride: 24,
            step_mode: wgpu::VertexStepMode::Vertex,
            attributes: &[
                wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
            ],
        })];
        let hdr_vbt: [Option<wgpu::VertexBufferLayout>; 2] = [
            Some(wgpu::VertexBufferLayout {
                array_stride: 24,
                step_mode: wgpu::VertexStepMode::Vertex,
                attributes: &[
                    wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 0, shader_location: 0 },
                    wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x3, offset: 12, shader_location: 1 },
                ],
            }),
            Some(wgpu::VertexBufferLayout {
                array_stride: 8,
                step_mode: wgpu::VertexStepMode::Vertex,
                attributes: &[
                    wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x2, offset: 0, shader_location: 2 },
                ],
            }),
        ];
        let layout3_hdr = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d hdr"),
            bind_group_layouts: &[Some(&bgl3)],
            immediate_size: 0,
        });
        let layout_tex_hdr = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d textured hdr"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_tex)],
            immediate_size: 0,
        });
        let layout_detail_hdr = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("kit3d textured detail hdr"),
            bind_group_layouts: &[Some(&bgl3), Some(&bgl_tex_detail)],
            immediate_size: 0,
        });
        let hdr_vb2: [Option<wgpu::VertexBufferLayout>; 1] = [Some(wgpu::VertexBufferLayout {
            array_stride: 24,
            step_mode: wgpu::VertexStepMode::Vertex,
            attributes: &[
                wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x2, offset: 0, shader_location: 0 },
                wgpu::VertexAttribute { format: wgpu::VertexFormat::Float32x4, offset: 8, shader_location: 1 },
            ],
        })];
        let pipeline2d_hdr = scene_pipeline(
            &device,
            &shader,
            "tri2d hdr",
            None,
            &hdr_vb2,
            "vs",
            "fs",
            wgpu::TextureFormat::Rgba16Float,
            true,
            Some(wgpu::BlendState::ALPHA_BLENDING),
        );
        let pipeline3d_hdr = scene_pipeline(
            &device,
            &shader,
            "kit3d hdr",
            Some(&layout3_hdr),
            &hdr_vb3,
            "vs3",
            "fs3",
            wgpu::TextureFormat::Rgba16Float,
            false,
            None,
        );
        let pipeline3d_tex_hdr = scene_pipeline(
            &device,
            &shader,
            "kit3d textured hdr",
            Some(&layout_tex_hdr),
            &hdr_vbt,
            "vs3t",
            "fs3t",
            wgpu::TextureFormat::Rgba16Float,
            false,
            None,
        );
        let pipeline3d_detail_hdr = scene_pipeline(
            &device,
            &shader,
            "kit3d textured detail hdr",
            Some(&layout_detail_hdr),
            &hdr_vbt,
            "vs3t",
            "fs3td",
            wgpu::TextureFormat::Rgba16Float,
            false,
            None,
        );

        // HDR post group: sampler(0) + scene(1) + bloom(2) + 48-byte uniform(3). The bloom pass and
        // the composite share it, so one layout (and one pipeline layout) covers both passes.
        let bgl_hdr = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("postfx hdr"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 2,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 3,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: wgpu::BufferSize::new(HDR_UNIFORM_BYTES),
                    },
                    count: None,
                },
            ],
        });
        let hdr_pipeline_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("postfx hdr"),
            bind_group_layouts: &[Some(&bgl_hdr)],
            immediate_size: 0,
        });
        let post_hdr_pipeline = |label: &str, entry: &str, fmt: wgpu::TextureFormat| {
            device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some(label),
                layout: Some(&hdr_pipeline_layout),
                vertex: wgpu::VertexState {
                    module: &shader,
                    entry_point: Some("vspost"),
                    compilation_options: Default::default(),
                    buffers: &[],
                },
                primitive: wgpu::PrimitiveState {
                    topology: wgpu::PrimitiveTopology::TriangleList,
                    front_face: wgpu::FrontFace::Ccw,
                    cull_mode: None,
                    ..Default::default()
                },
                depth_stencil: None,
                multisample: wgpu::MultisampleState::default(),
                fragment: Some(wgpu::FragmentState {
                    module: &shader,
                    entry_point: Some(entry),
                    compilation_options: Default::default(),
                    targets: &[Some(wgpu::ColorTargetState { format: fmt, blend: None, write_mask: wgpu::ColorWrites::ALL })],
                }),
                multiview_mask: None,
                cache: None,
            })
        };
        let pipeline_bloom = post_hdr_pipeline("postfx bloom h", "fsbloom", wgpu::TextureFormat::Rgba16Float);
        let pipeline_post_hdr = post_hdr_pipeline("postfx hdr", "fspost_hdr", wgpu::TextureFormat::Rgba8Unorm);

        // ---- S11 finish passes ----
        let bgl_resolve = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("resolve"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: wgpu::BufferSize::new(RESOLVE_UNIFORM_BYTES),
                    },
                    count: None,
                },
            ],
        });
        let bgl_dresolve = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("depth resolve"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Depth,
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: wgpu::BufferSize::new(RESOLVE_UNIFORM_BYTES),
                    },
                    count: None,
                },
            ],
        });
        let bgl_outline = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("outline"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: false },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 2,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Buffer {
                        ty: wgpu::BufferBindingType::Uniform,
                        has_dynamic_offset: false,
                        min_binding_size: wgpu::BufferSize::new(OUTLINE_UNIFORM_BYTES),
                    },
                    count: None,
                },
            ],
        });
        let finish_pipeline = |label: &str, layout: &wgpu::BindGroupLayout, entry: &str, fmt: wgpu::TextureFormat| {
            device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
                label: Some(label),
                layout: Some(&device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
                    label: Some(label),
                    bind_group_layouts: &[Some(layout)],
                    immediate_size: 0,
                })),
                vertex: wgpu::VertexState {
                    module: &shader,
                    entry_point: Some("vspost"),
                    compilation_options: Default::default(),
                    buffers: &[],
                },
                primitive: wgpu::PrimitiveState {
                    topology: wgpu::PrimitiveTopology::TriangleList,
                    front_face: wgpu::FrontFace::Ccw,
                    cull_mode: None,
                    ..Default::default()
                },
                depth_stencil: None,
                multisample: wgpu::MultisampleState::default(),
                fragment: Some(wgpu::FragmentState {
                    module: &shader,
                    entry_point: Some(entry),
                    compilation_options: Default::default(),
                    targets: &[Some(wgpu::ColorTargetState { format: fmt, blend: None, write_mask: wgpu::ColorWrites::ALL })],
                }),
                multiview_mask: None,
                cache: None,
            })
        };
        let pipeline_resolve_unorm =
            finish_pipeline("resolve unorm", &bgl_resolve, "fsresolve", wgpu::TextureFormat::Rgba8Unorm);
        let pipeline_resolve_hdr =
            finish_pipeline("resolve hdr", &bgl_resolve, "fsresolve", wgpu::TextureFormat::Rgba16Float);
        let pipeline_resolve_depth =
            finish_pipeline("resolve depth", &bgl_dresolve, "fsresolve_depth", wgpu::TextureFormat::R32Float);
        let pipeline_outline =
            finish_pipeline("outline", &bgl_outline, "fsoutline", wgpu::TextureFormat::Rgba8Unorm);
        let finish_sampler = device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("finish fx"),
            mag_filter: wgpu::FilterMode::Nearest,
            min_filter: wgpu::FilterMode::Nearest,
            ..Default::default()
        });

        // dynamic offsets must be a multiple of min_uniform_buffer_offset_alignment, and a slot must
        // hold the whole uniform, so round the uniform size up to the device alignment.
        let ualign = device.limits().min_uniform_buffer_offset_alignment.max(1) as u64;
        let slot_align = (UNIFORM_BYTES.div_ceil(ualign) * ualign) as u32;
        Ok(Gpu {
            device,
            queue,
            pipeline2d,
            pipeline3d,
            pipeline3d_tex,
            pipeline3d_detail,
            pipeline_post,
            pipeline2d_hdr,
            pipeline3d_hdr,
            pipeline3d_tex_hdr,
            pipeline3d_detail_hdr,
            pipeline_bloom,
            pipeline_post_hdr,
            pipeline_shadow,
            pipeline_shadow_pbr_mask,
            pipeline3d_shadow,
            pipeline3d_tex_shadow,
            pipeline3d_detail_shadow,
            pipeline3d_shadow_hdr,
            pipeline3d_tex_shadow_hdr,
            pipeline3d_detail_shadow_hdr,
            pipeline3d_pbr,
            pipeline3d_pbr_shadow,
            pipeline3d_pbr_hdr,
            pipeline3d_pbr_shadow_hdr,
            pipeline3d_pbr_blend,
            pipeline3d_pbr_shadow_blend,
            pipeline3d_pbr_hdr_blend,
            pipeline3d_pbr_shadow_hdr_blend,
            pipeline_blit_unorm,
            pipeline_blit_srgb,
            pipeline_resolve_unorm,
            pipeline_resolve_hdr,
            pipeline_resolve_depth,
            pipeline_outline,
            bgl3,
            bgl_tex,
            bgl_tex_detail,
            bgl_blit,
            bgl_post,
            bgl_hdr,
            bgl_resolve,
            bgl_dresolve,
            bgl_outline,
            finish_sampler,
            bgl_shadow,
            bgl_pbr,
            slot_align,
            uniform_align: ualign as u32,
            pbr_fallback,
            adapter: info.name,
            backend: format!("{:?}", info.backend),
        })
    }
}

/// An animated glb registered by load_glb_op: sampled node poses map prims back to uploaded meshes
/// and textures (the scene keeps the parsed animations and node hierarchy).
struct GltfAsset {
    scene: crate::glb::Scene,
    mesh_ids: Vec<u32>,
    tex_ids: Vec<u32>,
}

#[derive(Default)]
struct State {
    canvases: BTreeMap<u32, Canvas>,
    cameras: BTreeMap<u32, Camera>,
    meshes: BTreeMap<u32, Mesh>,
    textures: BTreeMap<u32, TexEntry>,
    gltf_assets: BTreeMap<u32, GltfAsset>,
    next_id: u32,
    next_camera: u32,
    next_mesh: u32,
    next_texture: u32,
    next_gltf: u32,
    light: Light,
    frame_no: u32,
    fails: Vec<u32>,
    tex_bytes: u64,
    /// S5-C: one shadow map per job, allocated on the first frame that turns shadows on
    shadow: Option<ShadowMap>,
    /// last (strength, bias) announced on the host log, so SHADOW is one line per change
    shadow_logged: Option<(f32, f32)>,
    /// set once the first shadow frame relaxes the analytic centre check to coverage
    shadow_waived: bool,
    /// S9-A1: opt-in GGX PBR / 4 lights / procedural IBL config (default OFF)
    pbr_cfg: PbrCfg,
    /// S9-A1: PBR9_UNIFORM is logged once per job on the first successful hw.kit.pbr
    pbr_uniform_logged: bool,
    /// S11-A: opt-in clay/toon config (default OFF)
    clay_cfg: ClayCfg,
    /// S11-A: CLAY11_UNIFORM is logged once per job on the first successful hw.kit.clay
    clay_uniform_logged: bool,
}

pub struct Engine {
    gpu: Arc<Gpu>,
    pub out_dir: PathBuf,
    pub frames: u32,
    pub seed: u64,
    pub params: Params,
    pub job_id: String,
    state: Mutex<State>,
    /// host-side notes (texture mip levels/format/budget) appended to the job's js_log once the
    /// script finishes, so a scene never has to guess what the host actually allocated
    op_log: Mutex<Vec<String>>,
    progress: Progress,
    /// Set by the daemon's `cancel` op; only ever read between frames (frame boundary).
    cancel: Arc<AtomicBool>,
    /// S11-A: job-lifetime 32-byte clay uniform bound at group 0 binding 1
    clay_ubuf: wgpu::Buffer,
}

impl Engine {
    pub fn new(
        gpu: Arc<Gpu>,
        out_dir: PathBuf,
        params: Params,
        seed: u64,
        job_id: String,
        progress: Progress,
        cancel: Arc<AtomicBool>,
    ) -> Engine {
        let clay_ubuf = gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("clay uniform"),
            size: CLAY_BYTES,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        Engine {
            gpu,
            out_dir,
            frames: params.frames,
            seed,
            params,
            job_id,
            state: Mutex::new(State::default()),
            op_log: Mutex::new(Vec::new()),
            progress,
            cancel,
            clay_ubuf,
        }
    }

    /// Frame boundary: the only place a running job is allowed to stop.
    pub fn canceled(&self) -> bool {
        self.cancel.load(Ordering::SeqCst)
    }

    pub fn texture_bytes(&self) -> u64 {
        self.state.lock().unwrap().tex_bytes
    }
}

// ---------------------------------------------------------------------------------------------
// JS prelude: builds the scene-facing `hw` object. hw.kit.* is owned here, so the tween layer is
// pure JS (no host op) while camera/mesh/material/draw stay host calls.
// ---------------------------------------------------------------------------------------------
const PRELUDE: &str = r#"
// hwaro kit prelude (stage3): pure JS on top of the __hw host ops.
const __EASE = {
  linear: function (p) { return p; },
  quadIn: function (p) { return p * p; },
  quadOut: function (p) { return 1 - (1 - p) * (1 - p); },
  quadInOut: function (p) { return p < 0.5 ? 2 * p * p : 1 - 2 * (1 - p) * (1 - p); },
  cubicIn: function (p) { return p * p * p; },
  cubicOut: function (p) { const q = 1 - p; return 1 - q * q * q; },
  cubicInOut: function (p) { return p < 0.5 ? 4 * p * p * p : 1 - 4 * (1 - p) * (1 - p) * (1 - p); },
  inOutSine: function (p) { return 0.5 - 0.5 * Math.cos(Math.PI * p); },
  inSine: function (p) { return 1 - Math.cos((Math.PI * p) / 2); },
  outSine: function (p) { return Math.sin((Math.PI * p) / 2); },
  inOutBack: function (p) {
    const c = 1.70158 * 1.525;
    const q = p - 1;
    return p < 0.5 ? (4 * p * p * ((c + 1) * 2 * p - c)) / 2 : (2 * (q * q * ((c + 1) * q + c)) + 2) / 2;
  },
  outBack: function (p) {
    const c = 1.70158;
    const q = p - 1;
    return 1 + (c + 1) * q * q * q + c * q * q;
  }
};

const __tweens = [];

function __ease(name) {
  return __EASE[name] || __EASE.linear;
}

// tween(target, {from, to, dur, ease, loop}) — pure JS interpolation, advanced by hw.kit.tick(t).
// loop: false | true | "pingpong". dur is in frames.
function __tween(target, spec) {
  const s = spec || {};
  const from = s.from || {};
  const to = s.to || {};
  const keys = [];
  for (const k in from) { keys.push(k); }
  const tw = {
    target: target,
    from: from,
    to: to,
    keys: keys,
    dur: typeof s.dur === "number" && s.dur > 0 ? s.dur : 1,
    ease: __ease(s.ease),
    loop: s.loop === undefined ? false : s.loop
  };
  __tweens.push(tw);
  __apply(tw, 0);
  return tw;
}

function __apply(tw, u) {
  const e = tw.ease(u);
  for (let i = 0; i < tw.keys.length; i++) {
    const k = tw.keys[i];
    const a = typeof tw.from[k] === "number" ? tw.from[k] : tw.target[k];
    const b = typeof tw.to[k] === "number" ? tw.to[k] : a;
    tw.target[k] = a + (b - a) * e;
  }
}

function __tick(t) {
  for (let i = 0; i < __tweens.length; i++) {
    const tw = __tweens[i];
    const p = t / tw.dur;
    let u;
    if (tw.loop === "pingpong") {
      const q = p % 2;
      u = q <= 1 ? q : 2 - q;
    } else if (tw.loop) {
      u = p - Math.floor(p);
    } else {
      u = p > 1 ? 1 : p;
    }
    __apply(tw, u);
  }
  return t;
}

function __num(v, d) {
  return typeof v === "number" && isFinite(v) ? v : d;
}

// ---- primitives: the triangle arrays are generated here, in JS, and only uploaded through the
// mesh path (hw.kit.mesh({ geom })). No Rust knows what a box or a sphere is, the segment defaults
// are fixed numbers, and nothing calls Math.random: same call -> same arrays -> same pixels.
function __geom(kind, pos, nrm, idx, uv) {
  return { kind: kind, pos: pos, nrm: nrm, idx: idx, uv: uv || [], verts: pos.length / 3, tris: idx.length / 3 };
}

// one scene-wide light as plain JS state: hw.kit.light() reads it, so a tween can drive the
// numbers and the scene pushes the current values every frame.
const __light = {
  dir: [-0.35, 0.80, 0.50],
  color: [1, 1, 1],
  intensity: 1,
  ambient: 0.25,
  // S5-C: shadow state travels with the light, so hw.kit.light(L) can reproduce it exactly
  shadow: { on: false, strength: 1, bias: 0.002 }
};

function __primBox(w, h, d) {
  const hx = __num(w, 1) / 2, hy = __num(h, 1) / 2, hz = __num(d, 1) / 2;
  // one entry per face: [centre, half-u, half-v, outward normal]
  const faces = [
    [[ hx, 0, 0], [0, 0,  hz], [0, hy, 0], [ 1, 0, 0]],
    [[-hx, 0, 0], [0, 0, -hz], [0, hy, 0], [-1, 0, 0]],
    [[0,  hy, 0], [hx, 0, 0], [0, 0,  hz], [0,  1, 0]],
    [[0, -hy, 0], [hx, 0, 0], [0, 0, -hz], [0, -1, 0]],
    [[0, 0,  hz], [-hx, 0, 0], [0, hy, 0], [0, 0,  1]],
    [[0, 0, -hz], [ hx, 0, 0], [0, hy, 0], [0, 0, -1]]
  ];
  const su = [-1, -1, 1, 1], sv = [-1, 1, 1, -1];
  const pos = [], nrm = [], uv = [], idx = [];
  for (let f = 0; f < faces.length; f++) {
    const c = faces[f][0], u = faces[f][1], v = faces[f][2], n = faces[f][3];
    const base = pos.length / 3;
    for (let k = 0; k < 4; k++) {
      pos.push(c[0] + u[0] * su[k] + v[0] * sv[k],
               c[1] + u[1] * su[k] + v[1] * sv[k],
               c[2] + u[2] * su[k] + v[2] * sv[k]);
      nrm.push(n[0], n[1], n[2]);
      uv.push((su[k] + 1) * 0.5, (1 - sv[k]) * 0.5);
    }
    idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
  return __geom("box", pos, nrm, idx, uv);
}

function __primSphere(r, seg) {
  const radius = __num(r, 1);
  const rings = Math.max(3, Math.round(__num(seg, 16)));
  const cols = rings * 2;
  const pos = [], nrm = [], uv = [], idx = [];
  for (let i = 0; i <= rings; i++) {
    const theta = Math.PI * (i / rings);
    const cy = Math.cos(theta), sr = Math.sin(theta);
    for (let j = 0; j <= cols; j++) {
      const phi = (Math.PI * 2) * (j / cols);
      const nx = sr * Math.cos(phi), nz = sr * Math.sin(phi);
      pos.push(nx * radius, cy * radius, nz * radius);
      nrm.push(nx, cy, nz);
      uv.push(j / cols, 1 - i / rings);
    }
  }
  const stride = cols + 1;
  for (let i = 0; i < rings; i++) {
    for (let j = 0; j < cols; j++) {
      const a = i * stride + j, b = a + 1, c = a + stride, e = c + 1;
      idx.push(a, c, b, b, c, e);
    }
  }
  return __geom("sphere", pos, nrm, idx, uv);
}

function __primPlane(w, h) {
  const hx = __num(w, 1) / 2, hz = __num(h, 1) / 2;
  const pos = [-hx, 0, -hz, hx, 0, -hz, hx, 0, hz, -hx, 0, hz];
  const nrm = [0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0];
  const uv = [0, 1, 1, 1, 1, 0, 0, 0];
  return __geom("plane", pos, nrm, [0, 1, 2, 0, 2, 3], uv);
}

const hw = {
  canvas: __hw.canvas,
  reset: __hw.reset,
  tri: __hw.tri,
  frames: __hw.frames,
  renderFramePng: __hw.renderFramePng,
  loadGlb: __hw.loadGlb,
  kit: {
    camera: function (opts) {
      const o = opts || {};
      const c = {
        fov: __num(o.fov, 50),
        near: __num(o.near, 0.1),
        far: __num(o.far, 200),
        pos: o.pos || [0, 0, 5],
        lookAt: o.lookAt || [0, 0, 0]
      };
      if (o.up !== undefined) { c.up = o.up; }
      return __hw.camera(c);
    },
    // primitives are plain data: pass one in as { geom } and the mesh path uploads its triangles
    primitives: { box: __primBox, sphere: __primSphere, plane: __primPlane },
    mesh: function (opts) {
      const o = opts || {};
      if (o.geom) {
        const g = o.geom;
        return __hw.geometry({ pos: g.pos, nrm: g.nrm, idx: g.idx, uv: g.uv });
      }
      return __hw.mesh({ shape: o.shape || "cube", size: __num(o.size, 1) });
    },
    // postFX(canvas, cfg): per-canvas grading, read every frame, so a tween can push into it.
    // Neutral (vignette 0, brightness 1, contrast 1, saturation 1) keeps the single-pass path.
    // S5-B fields (exposure/tonemap/bloom/bloomThreshold) are forwarded as-is when present, so the
    // host can refuse a wrong type or an out-of-range value instead of silently using a default.
    postFX: function (canvas, cfg) {
      const c = cfg || {};
      const o = {
        vignette: __num(c.vignette, 0),
        brightness: __num(c.brightness, 1),
        contrast: __num(c.contrast, 1),
        saturation: __num(c.saturation, 1)
      };
      if (c.exposure !== undefined) o.exposure = c.exposure;
      if (c.tonemap !== undefined) o.tonemap = c.tonemap;
      if (c.bloom !== undefined) o.bloom = c.bloom;
      if (c.bloomThreshold !== undefined) o.bloomThreshold = c.bloomThreshold;
      if (c.aa !== undefined) o.aa = c.aa;
      if (c.outline !== undefined) o.outline = c.outline;
      return __hw.postFX(canvas, o);
    },
    // texture(path | {path}, opts): decode one PNG relative to the stage3 root (same containment
    // rule as hw.kit.gltf) and return an id for hw.kit.material({ texture: id }). No path (or "")
    // gives the built-in checker, so a scene can show a texture without shipping a file.
    // opts = { mip: true } builds a full mip chain and samples it trilinearly, { srgb: true }
    // uploads as Rgba8UnormSrgb. Both default off, so an unchanged call keeps the old texture.
    texture: function (spec, opts) {
      const o = (typeof spec === "string") ? Object.assign({ path: spec }, opts || {}) : (spec || {});
      return __hw.texture({ path: o.path || "", mip: !!o.mip, srgb: !!o.srgb });
    },
    // pbr(opts): S9-A1 opt-in GGX PBR / extra lights / procedural IBL. Host state is sticky;
    // validation happens on the host so a bad value fails the job instead of being coerced.
    pbr: function (opts) {
      return __hw.pbr(opts || {});
    },
    // clay(opts): S11 opt-in clay/toon style (sticky; host validates and logs).
    clay: function (opts) {
      return __hw.clay(opts || {});
    },
    // light(opts): the one scene-wide directional light + ambient floor. Values live in the plain
    // JS object hw.kit.light returns, so hw.kit.tween can drive intensity/ambient and calling
    // hw.kit.light() with no arguments re-pushes the current values for the next frame.
    light: function (opts) {
      const o = opts || {};
      if (o.dir !== undefined) {
        __light.dir = [__num(o.dir[0], __light.dir[0]), __num(o.dir[1], __light.dir[1]), __num(o.dir[2], __light.dir[2])];
      }
      if (o.color !== undefined) {
        __light.color = [__num(o.color[0], 1), __num(o.color[1], 1), __num(o.color[2], 1)];
      }
      if (o.intensity !== undefined) __light.intensity = __num(o.intensity, 1);
      if (o.ambient !== undefined) __light.ambient = __num(o.ambient, 0.25);
      // shadow is opt-in and sticky: undefined keeps the current state (that is what makes
      // hw.kit.light(L) a round trip), true starts from the defaults, an object overrides field by
      // field and false only clears on. Anything else is forwarded unchanged so the host rejects it
      // instead of this layer quietly coercing a bad value into "off".
      if (o.shadow !== undefined) {
        const s = o.shadow;
        if (s === true) {
          __light.shadow = { on: true, strength: 1, bias: 0.002 };
        } else if (s === false) {
          __light.shadow = { on: false, strength: __light.shadow.strength, bias: __light.shadow.bias };
        } else if (s !== null && typeof s === "object" && !Array.isArray(s)) {
          __light.shadow = {
            on: s.on === undefined ? true : s.on,
            strength: s.strength === undefined ? __light.shadow.strength : s.strength,
            bias: s.bias === undefined ? __light.shadow.bias : s.bias
          };
        } else {
          __light.shadow = { on: s, strength: __light.shadow.strength, bias: __light.shadow.bias };
        }
      }
      __hw.light({
        dir: __light.dir,
        color: __light.color,
        intensity: __light.intensity,
        ambient: __light.ambient,
        shadow: __light.shadow
      });
      return __light;
    },
    // material({ mesh, color, emissive, texture, detail, specular, shininess }) — specular is a
    // Blinn-Phong highlight strength (default 0 = off, the exact old shader path) and shininess its
    // exponent (default 32). Both are forwarded only when the scene wrote them, so an omitted field
    // really stays omitted (no coercion that would hide a bad value from the host validation).
    material: function (opts) {
      const o = opts || {};
      const m = {
        mesh: o.mesh,
        color: o.color || [1, 1, 1],
        emissive: __num(o.emissive, 0),
        texture: o.texture,
        detail: o.detail
      };
      if (o.specular !== undefined) m.specular = o.specular;
      if (o.shininess !== undefined) m.shininess = o.shininess;
      return __hw.material(m);
    },
    // gltf(path): read one .glb relative to the stage3 root, register its primitives as meshes and
    // return one entry per drawable node. Static files keep the old baked-scale flattening and
    // pose(t) returns the same nodes array with no host call. Files with animations preserve the
    // node hierarchy and pose(t, animation?) samples animation TRS channels via __hw.gltfPose.
    // Material comes from the file's material (baseColorFactor + baseColorTexture + Stage 7 PBR
    // state): loadGlb sets the mesh's material/tex/pbr directly, so no material op is called here.
    gltf: function (path) {
      const o = typeof path === "string" ? { path: path } : (path || {});
      const model = __hw.loadGlb(o.path || "");
      const nodes = [];
      for (let i = 0; i < model.nodes.length; i++) {
        const n = model.nodes[i];
        nodes.push({
          name: n.name,
          mesh: n.mesh,
          pos: n.pos,
          rot: n.rot,
          scale: typeof n.scale === "number" ? n.scale : 1,
          color: n.color,
          texture: n.texture || 0
        });
      }
      const rawAnims = model.animations || [];
      const anims = [];
      for (let i = 0; i < rawAnims.length; i++) {
        anims.push({ name: rawAnims[i].name, duration: rawAnims[i].duration });
      }
      const animated = rawAnims.length > 0;
      const handle = animated ? model.handle : 0;
      const animInfo = function (animation) {
        if (animation === undefined || animation === null) {
          if (anims.length === 0) { throw new Error("hw: gltf has no animations"); }
          return anims[0];
        }
        if (typeof animation === "number") {
          if (!isFinite(animation) || animation < 0 || Math.floor(animation) !== animation || animation >= anims.length) {
            throw new Error("hw: gltf animation index " + animation + " is out of range (" + anims.length + " animation(s))");
          }
          return anims[animation];
        }
        if (typeof animation === "string") {
          for (let i = 0; i < anims.length; i++) {
            if (anims[i].name === animation) { return anims[i]; }
          }
          throw new Error("hw: gltf unknown animation name \"" + animation + "\"");
        }
        throw new Error("hw: gltf animation must be an index, a name string, or omitted");
      };
      const wrapTime = function (animation, time, opts) {
        if (typeof time !== "number" || !isFinite(time)) {
          throw new Error("hw: gltf pose time must be a finite number (seconds)");
        }
        const info = animInfo(animation);
        const o = opts || {};
        const loop = o.loop === undefined ? "clamp" : o.loop;
        if (loop !== "clamp" && loop !== "repeat" && loop !== "pingpong") {
          throw new Error("hw: gltf pose loop must be clamp, repeat or pingpong (got " + loop + ")");
        }
        const start = o.start === undefined ? 0 : o.start;
        const end = o.end === undefined ? info.duration : o.end;
        if (typeof start !== "number" || !isFinite(start) || typeof end !== "number" || !isFinite(end)) {
          throw new Error("hw: gltf pose start/end must be finite numbers");
        }
        if (!(start >= 0 && start < end && end <= info.duration)) {
          throw new Error("hw: gltf pose range must satisfy 0 <= start < end <= duration (start=" + start + ", end=" + end + ", duration=" + info.duration + ")");
        }
        if (loop === "clamp") {
          return time < start ? start : (time > end ? end : time);
        }
        const len = end - start;
        if (loop === "repeat") {
          let u = time - start;
          u = u - Math.floor(u / len) * len;
          return start + u;
        }
        let u = time - start;
        const period = 2 * len;
        const p = u - Math.floor(u / period) * period;
        return p <= len ? start + p : start + (period - p);
      };
      const pose = function (time, animation, opts) {
        if (!animated) { return nodes; }
        if (opts === undefined) {
          return __hw.gltfPose(handle, time, animation);
        }
        const wrapped = wrapTime(animation, time, opts);
        return __hw.gltfPose(handle, wrapped, animation);
      };
      const poseBlend = function (clips) {
        if (!animated) {
          throw new Error("hw: gltf poseBlend requires an animated glb (static files have no animations)");
        }
        return __hw.gltfPoseBlend(handle, clips);
      };
      return {
        path: model.path,
        bytes: model.bytes,
        generator: model.generator,
        prims: model.prims,
        nodes: nodes,
        animations: anims,
        duration: model.duration || 0,
        pose: pose,
        wrapTime: wrapTime,
        poseBlend: poseBlend
      };
    },
    draw: function (canvas, opts) {
      const o = opts || {};
      return __hw.draw(canvas, {
        mesh: o.mesh,
        camera: o.camera,
        pos: o.pos || [0, 0, 0],
        rot: o.rot || [0, 0, 0],
        scale: __num(o.scale, 1),
        color: o.color
      });
    },
    tween: __tween,
    tick: __tick,
    eases: function () {
      const out = [];
      for (const k in __EASE) { out.push(k); }
      return out;
    }
  }
};
"#;

struct Hw {
    engine: Arc<Engine>,
}

impl Extension for Hw {
    fn globals(&self, _run: &Run) -> Vec<(String, HostValue)> {
        let c1 = self.engine.clone();
        let c2 = self.engine.clone();
        let c3 = self.engine.clone();
        let c4 = self.engine.clone();
        let c5 = self.engine.clone();
        let k1 = self.engine.clone();
        let k2 = self.engine.clone();
        let k3 = self.engine.clone();
        let k4 = self.engine.clone();
        let g1 = self.engine.clone();
        let gpose = self.engine.clone();
        let gblend = self.engine.clone();
        let geo = self.engine.clone();
        let fxop = self.engine.clone();
        let texop = self.engine.clone();
        let lightcap = self.engine.clone();
        let pbrcap = self.engine.clone();
        let claycap = self.engine.clone();
        let p = &self.engine.params;
        vec![
            (
                "__hw".to_string(),
                HostValue::Object(vec![
                    ("canvas".into(), HostFunction::direct(move |cx, args| canvas(cx, args, &c1)).into()),
                    ("reset".into(), HostFunction::direct(move |cx, args| reset(cx, args, &c2)).into()),
                    ("tri".into(), HostFunction::direct(move |cx, args| tri(cx, args, &c3)).into()),
                    ("frames".into(), HostFunction::direct(move |cx, args| frames(cx, args, &c4)).into()),
                    ("renderFramePng".into(), HostFunction::direct(move |cx, args| render_frame_png(cx, args, &c5)).into()),
                    ("camera".into(), HostFunction::direct(move |cx, args| camera_op(cx, args, &k1)).into()),
                    ("mesh".into(), HostFunction::direct(move |cx, args| mesh_op(cx, args, &k2)).into()),
                    ("material".into(), HostFunction::direct(move |cx, args| material_op(cx, args, &k3)).into()),
                    ("draw".into(), HostFunction::direct(move |cx, args| draw_op(cx, args, &k4)).into()),
                    ("loadGlb".into(), HostFunction::direct(move |cx, args| load_glb_op(cx, args, &g1)).into()),
                    ("gltfPose".into(), HostFunction::direct(move |cx, args| gltf_pose_op(cx, args, &gpose)).into()),
                    ("gltfPoseBlend".into(), HostFunction::direct(move |cx, args| gltf_pose_blend_op(cx, args, &gblend)).into()),
                    ("geometry".into(), HostFunction::direct(move |cx, args| geometry_op(cx, args, &geo)).into()),
                    ("postFX".into(), HostFunction::direct(move |cx, args| post_fx_op(cx, args, &fxop)).into()),
                    ("texture".into(), HostFunction::direct(move |cx, args| texture_op(cx, args, &texop)).into()),
                    ("light".into(), HostFunction::direct(move |cx, args| light_op(cx, args, &lightcap)).into()),
                    ("pbr".into(), HostFunction::direct(move |cx, args| pbr_op(cx, args, &pbrcap)).into()),
                    ("clay".into(), HostFunction::direct(move |cx, args| clay_op(cx, args, &claycap)).into()),
                ]),
            ),
            // session snapshot input: seed + params (design §4)
            ("seed".to_string(), HostValue::Number(self.engine.seed as f64)),
            (
                "params".to_string(),
                HostValue::Object(vec![
                    ("width".into(), HostValue::Number(p.width as f64)),
                    ("height".into(), HostValue::Number(p.height as f64)),
                    ("frames".into(), HostValue::Number(p.frames as f64)),
                    ("fps".into(), HostValue::Number(p.fps as f64)),
                ]),
            ),
            ("jobId".to_string(), HostValue::String(self.engine.job_id.clone().into())),
        ]
    }
}

// ---------------------------------------------------------------------------------------------
// small math surface: own column-major mat4 + vec3 (no math crate on purpose)
// ---------------------------------------------------------------------------------------------
type V3 = [f32; 3];
type M4 = [f32; 16];

fn v3(x: f32, y: f32, z: f32) -> V3 {
    [x, y, z]
}

fn v_sub(a: V3, b: V3) -> V3 {
    v3(a[0] - b[0], a[1] - b[1], a[2] - b[2])
}

fn v_add(a: V3, b: V3) -> V3 {
    v3(a[0] + b[0], a[1] + b[1], a[2] + b[2])
}

fn v_scale(a: V3, s: f32) -> V3 {
    v3(a[0] * s, a[1] * s, a[2] * s)
}

fn v_dot(a: V3, b: V3) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn v_cross(a: V3, b: V3) -> V3 {
    v3(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
}

fn v_norm(a: V3) -> V3 {
    let len = v_dot(a, a).sqrt();
    if len <= 1e-6 {
        v3(0.0, 0.0, 0.0)
    } else {
        v_scale(a, 1.0 / len)
    }
}

/// Ry * Rx * Rz, rows of the rotation matrix (row-major here; m4_model transposes it)
fn rot_basis(rot: V3) -> [[f32; 3]; 3] {
    let (sx, cx) = rot[0].sin_cos();
    let (sy, cy) = rot[1].sin_cos();
    let (sz, cz) = rot[2].sin_cos();
    [
        [cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx],
        [cx * sz, cx * cz, -sx],
        [-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx],
    ]
}

fn rot_apply(r: &[[f32; 3]; 3], v: V3) -> V3 {
    v3(
        r[0][0] * v[0] + r[0][1] * v[1] + r[0][2] * v[2],
        r[1][0] * v[0] + r[1][1] * v[1] + r[1][2] * v[2],
        r[2][0] * v[0] + r[2][1] * v[1] + r[2][2] * v[2],
    )
}

fn rot_apply_t(r: &[[f32; 3]; 3], v: V3) -> V3 {
    v3(
        r[0][0] * v[0] + r[1][0] * v[1] + r[2][0] * v[2],
        r[0][1] * v[0] + r[1][1] * v[1] + r[2][1] * v[2],
        r[0][2] * v[0] + r[1][2] * v[1] + r[2][2] * v[2],
    )
}

fn m4_mul(a: &M4, b: &M4) -> M4 {
    let mut o = [0.0f32; 16];
    for c in 0..4 {
        for r in 0..4 {
            let mut s = 0.0f32;
            for k in 0..4 {
                s += a[k * 4 + r] * b[c * 4 + k];
            }
            o[c * 4 + r] = s;
        }
    }
    o
}

/// right-handed perspective, clip z in [0, 1] (WebGPU), y flipped for screen space
fn m4_perspective(fovy_deg: f32, aspect: f32, near: f32, far: f32) -> M4 {
    let f = 1.0 / (fovy_deg.to_radians() * 0.5).tan();
    let mut m = [0.0f32; 16];
    m[0] = f / aspect;
    m[5] = f;
    m[10] = far / (near - far);
    m[11] = -1.0;
    m[14] = far * near / (near - far);
    m
}

fn m4_look_at(eye: V3, look_at: V3, up: V3) -> M4 {
    let f = v_norm(v_sub(look_at, eye));
    let s = v_norm(v_cross(f, up));
    let u = v_cross(s, f);
    let mut m = [0.0f32; 16];
    m[0] = s[0];
    m[4] = s[1];
    m[8] = s[2];
    m[1] = u[0];
    m[5] = u[1];
    m[9] = u[2];
    m[2] = -f[0];
    m[6] = -f[1];
    m[10] = -f[2];
    m[12] = -v_dot(s, eye);
    m[13] = -v_dot(u, eye);
    m[14] = v_dot(f, eye);
    m[15] = 1.0;
    m
}

/// T(pos) * R(rot) * S(scale)
fn m4_model(pos: V3, rot: V3, scale: f32) -> M4 {
    let r = rot_basis(rot);
    let mut m = [0.0f32; 16];
    for c in 0..3 {
        for row in 0..3 {
            m[c * 4 + row] = r[row][c] * scale;
        }
    }
    m[12] = pos[0];
    m[13] = pos[1];
    m[14] = pos[2];
    m[15] = 1.0;
    m
}

fn m4_cols(m: &M4) -> [f32; 16] {
    *m
}

/// m * (x, y, z, 1) for a column-major matrix
fn m4_apply(m: &M4, p: V3) -> V3 {
    v3(
        m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
        m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
        m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
    )
}

/// right-handed orthographic projection, clip z in [0, 1] (WebGPU): view z in [-far, -near] maps to
/// 0..1, exactly the convention m4_perspective already uses.
fn m4_ortho(l: f32, r: f32, b: f32, t: f32, near: f32, far: f32) -> M4 {
    let mut m = [0.0f32; 16];
    m[0] = 2.0 / (r - l);
    m[5] = 2.0 / (t - b);
    m[10] = 1.0 / (near - far);
    m[12] = -(r + l) / (r - l);
    m[13] = -(t + b) / (t - b);
    m[14] = near / (near - far);
    m[15] = 1.0;
    m
}

/// Local bounds of a mesh's unit shape, in the same space the vertex buffer and the analytic trace
/// use: cube +-0.5 on every axis, plane y = 0 with x/z in +-0.5 (plane_geometry), glb the triangle
/// extents (the node scale is already baked into tris).
fn local_bounds(mesh: &Mesh) -> (V3, V3) {
    match mesh.shape {
        Shape::Cube => (v3(-0.5, -0.5, -0.5), v3(0.5, 0.5, 0.5)),
        Shape::Plane => (v3(-0.5, 0.0, -0.5), v3(0.5, 0.0, 0.5)),
        Shape::Gltf => {
            let mut lo = v3(f32::INFINITY, f32::INFINITY, f32::INFINITY);
            let mut hi = v3(f32::NEG_INFINITY, f32::NEG_INFINITY, f32::NEG_INFINITY);
            for tr in &mesh.tris {
                for p in tr.p.iter() {
                    for k in 0..3 {
                        lo[k] = lo[k].min(p[k]);
                        hi[k] = hi[k].max(p[k]);
                    }
                }
            }
            (lo, hi)
        }
    }
}

/// S9-A4: back-to-front order for PBR BLEND draws. Entries are (draw index, view-space depth);
/// larger depth (farther) first, ties broken by ascending draw index. Deterministic via total_cmp.
fn blend_sort_order(entries: &[(usize, f32)]) -> Vec<usize> {
    let mut v: Vec<(usize, f32)> = entries.to_vec();
    v.sort_by(|a, b| b.1.total_cmp(&a.1).then(a.0.cmp(&b.0)));
    v.into_iter().map(|(idx, _)| idx).collect()
}

/// World AABB of every kit draw, as (centre, radius). Radius is the largest distance from the
/// centre to one of the eight box corners, which is what the light's orthographic extent is sized
/// from (a sphere around the AABB never clips the geometry at any light angle).
fn world_bounds(draws: &[Draw3], meshes: &BTreeMap<u32, Mesh>) -> Option<(V3, f32)> {
    let mut lo = v3(f32::INFINITY, f32::INFINITY, f32::INFINITY);
    let mut hi = v3(f32::NEG_INFINITY, f32::NEG_INFINITY, f32::NEG_INFINITY);
    let mut any = false;
    for d in draws {
        let Some(mesh) = meshes.get(&d.mesh) else { continue };
        let s = d.scale * mesh.size;
        if s <= 0.0 {
            continue;
        }
        let model = m4_model(d.pos, d.rot, s);
        let (l, h) = local_bounds(mesh);
        for i in 0..8 {
            let p = v3(
                if i & 1 == 0 { l[0] } else { h[0] },
                if i & 2 == 0 { l[1] } else { h[1] },
                if i & 4 == 0 { l[2] } else { h[2] },
            );
            let w = m4_apply(&model, p);
            for k in 0..3 {
                lo[k] = lo[k].min(w[k]);
                hi[k] = hi[k].max(w[k]);
            }
            any = true;
        }
    }
    if !any {
        return None;
    }
    let c = v3((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5);
    let mut r = 0.0f32;
    for i in 0..8 {
        let p = v3(
            if i & 1 == 0 { lo[0] } else { hi[0] },
            if i & 2 == 0 { lo[1] } else { hi[1] },
            if i & 4 == 0 { lo[2] } else { hi[2] },
        );
        let dv = v_sub(p, c);
        r = r.max(v_dot(dv, dv).sqrt());
    }
    Some((c, r))
}

/// lightVP for one frame: the light looks at the scene bounds from the light side, with an
/// orthographic box padded to the AABB sphere (R = max(0.5, r*1.05 + 0.01)).
fn light_view_proj(dir: V3, c: V3, r: f32) -> M4 {
    let big = 0.5f32.max(r * 1.05 + 0.01);
    let l = v_norm(dir);
    let up = if l[1].abs() > 0.95 { v3(0.0, 0.0, 1.0) } else { v3(0.0, 1.0, 0.0) };
    let eye = v_add(c, v_scale(l, big + 1.0));
    let view = m4_look_at(eye, c, up);
    let proj = m4_ortho(-big, big, -big, big, 0.01, 2.0 * big + 2.0);
    m4_mul(&proj, &view)
}

// ---------------------------------------------------------------------------------------------
// host value helpers
// ---------------------------------------------------------------------------------------------
fn num_at<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, what: &str) -> Result<f64, Val<'a>> {
    match v.as_f64() {
        Some(n) if n.is_finite() => Ok(n),
        _ => Err(cx.error(&format!("hw: {what} must be a finite number"))),
    }
}

fn nums_at<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, n: usize, what: &str) -> Result<Vec<f64>, Val<'a>> {
    if let Some(len) = cx.array_len(v) {
        if len < n {
            return Err(cx.error(&format!("hw: {what} needs {n} numbers, got {len}")));
        }
    }
    let mut out = Vec::with_capacity(n);
    for i in 0..n {
        let item = match cx.get_index(v, i as u32) {
            Ok(item) => item,
            Err(_) => return Err(cx.error(&format!("hw: {what}[{i}] is not readable"))),
        };
        out.push(num_at(cx, item, what)?);
    }
    Ok(out)
}

fn opt_vec3<'a>(cx: &mut HostCtx<'a>, obj: Val<'a>, name: &str) -> Result<Option<V3>, Val<'a>> {
    let v = match cx.get(obj, name) {
        Ok(v) => v,
        Err(_) => return Ok(None),
    };
    if cx.array_len(v).is_none() {
        return Ok(None);
    }
    let n = nums_at(cx, v, 3, name)?;
    Ok(Some(v3(n[0] as f32, n[1] as f32, n[2] as f32)))
}

fn opt_f32<'a>(cx: &mut HostCtx<'a>, obj: Val<'a>, name: &str, default: f32) -> Result<f32, Val<'a>> {
    match cx.get(obj, name) {
        Ok(v) => match v.as_f64() {
            Some(n) if n.is_finite() => Ok(n as f32),
            _ => Ok(default),
        },
        Err(_) => Ok(default),
    }
}

/// An optional number field whose presence is meaningful: absent (or undefined) means `default`,
/// a present value must be a finite number inside lo..=hi, otherwise the material op fails. This is
/// stricter than opt_f32 on purpose — hw.kit.material specular/shininess must not swallow a typo.
fn opt_range_f32<'a>(
    cx: &mut HostCtx<'a>,
    obj: Val<'a>,
    name: &str,
    default: f32,
    lo: f32,
    hi: f32,
) -> Result<f32, Val<'a>> {
    let v = match cx.get(obj, name) {
        Ok(v) => v,
        Err(_) => return Ok(default),
    };
    if cx.type_of(v) == "undefined" {
        return Ok(default);
    }
    let n = match v.as_f64() {
        Some(n) if n.is_finite() => n as f32,
        _ => {
            return Err(cx.error(&format!("hw: kit.material {name} must be a finite number")));
        }
    };
    if !(lo..=hi).contains(&n) {
        return Err(cx.error(&format!("hw: kit.material {name} must be within {lo}..{hi}")));
    }
    Ok(n)
}

fn color_at<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, what: &str) -> Result<[f32; 4], Val<'a>> {
    let len = cx.array_len(v).unwrap_or(0);
    let n = nums_at(cx, v, 3, what)?;
    let a = if len >= 4 {
        match cx.get_index(v, 3) {
            Ok(item) => num_at(cx, item, what)? as f32,
            Err(_) => 1.0,
        }
    } else {
        1.0
    };
    Ok([n[0] as f32, n[1] as f32, n[2] as f32, a])
}

// ---------------------------------------------------------------------------------------------
// stage2 ops (canvas / reset / tri / frames / renderFramePng)
// ---------------------------------------------------------------------------------------------
fn canvas<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let w = num_at(cx, args.get(0), "canvas width")?;
    let h = num_at(cx, args.get(1), "canvas height")?;
    if w < 1.0 || h < 1.0 || w > 4096.0 || h > 4096.0 {
        return Err(cx.error("hw: canvas size must be within 1..=4096"));
    }
    let clear_val = args.get(2);
    let clear = if cx.type_of(clear_val) == "undefined" {
        [0.0, 0.0, 0.0, 1.0]
    } else {
        let c = nums_at(cx, clear_val, 4, "canvas clear color")?;
        [c[0] as f32, c[1] as f32, c[2] as f32, c[3] as f32]
    };
    let (w, h) = (w as u32, h as u32);

    // per-canvas texture budget, same 128MB cap the submit-time admission check uses
    let unpadded = (w * 4) as usize;
    let padded = (unpadded + 255) & !255;
    let bytes = (w as u64 * h as u64 * 4) + (padded as u64 * h as u64);
    {
        let st = engine.state.lock().unwrap();
        if st.tex_bytes + bytes > TEXTURE_CAP_BYTES {
            return Err(cx.error(&format!(
                "hw: texture_budget_exceeded: canvas {w}x{h} needs {bytes} bytes, job already holds {} bytes, cap is {} bytes",
                st.tex_bytes, TEXTURE_CAP_BYTES
            )));
        }
    }

    let format = wgpu::TextureFormat::Rgba8Unorm;
    let texture = engine.gpu.device.create_texture(&wgpu::TextureDescriptor {
        label: Some("frame"),
        size: wgpu::Extent3d { width: w, height: h, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
    // kit path needs a depth buffer; the 2D pipeline never writes it (compare Always)
    let depth = engine.gpu.device.create_texture(&wgpu::TextureDescriptor {
        label: Some("depth"),
        size: wgpu::Extent3d { width: w, height: h, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: DEPTH_FORMAT,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let depth_view = depth.create_view(&wgpu::TextureViewDescriptor::default());
    let readback = engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("readback"),
        size: (padded * h as usize) as u64,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });

    let mut st = engine.state.lock().unwrap();
    st.next_id += 1;
    let id = st.next_id;
    st.tex_bytes += bytes;
    st.canvases.insert(
        id,
        Canvas {
            w,
            h,
            clear,
            tris: Vec::new(),
            draws: Vec::new(),
            texture,
            view,
            depth,
            depth_view,
            readback,
            fx: FX_IDENTITY,
            fx_tex: None,
            fx_view: None,
            fx_ubuf: None,
            fx_bind: None,
            hdr: HdrCfg::LEGACY,
            hdr_tex: None,
            hdr_view: None,
            hdr_samp: None,
            hdr_ubuf: None,
            hdr_bind: None,
            bloom_tex: None,
            bloom_view: None,
            bloom_bind: None,
            hdr_logged: None,
            hdr_waived: false,
            pbr_alpha_waived: false,
            finish: FinishCfg::default(),
            finish_logged: None,
            clay_waived: false,
            finish_waived: false,
            vbuf: None,
            vbuf_size: 0,
            ubuf: None,
            ubuf_slots: 0,
            ubind: None,
            shadow_ubuf: None,
            shadow_slots: 0,
            shadow_ubind: None,
            padded,
            bytes,
        },
    );
    Ok(Val::num(id as f64))
}

fn reset<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let id = num_at(cx, args.get(0), "reset canvas id")? as u32;
    let mut st = engine.state.lock().unwrap();
    let Some(cv) = st.canvases.get_mut(&id) else {
        return Err(cx.error(&format!("hw: reset on unknown canvas {id}")));
    };
    cv.tris.clear();
    cv.draws.clear();
    Ok(Val::undefined())
}

fn tri<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let id = num_at(cx, args.get(0), "tri canvas id")? as u32;
    let verts = nums_at(cx, args.get(1), 6, "tri vertices")?;
    let color = nums_at(cx, args.get(2), 4, "tri color")?;
    let mut v = [0.0f64; 6];
    v.copy_from_slice(&verts);
    let mut st = engine.state.lock().unwrap();
    let Some(cv) = st.canvases.get_mut(&id) else {
        return Err(cx.error(&format!("hw: tri on unknown canvas {id}")));
    };
    cv.tris.push(Tri { verts: v, color: [color[0] as f32, color[1] as f32, color[2] as f32, color[3] as f32] });
    Ok(Val::undefined())
}

fn frames<'a>(cx: &mut HostCtx<'a>, _args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let _ = cx;
    Ok(Val::num(engine.frames as f64))
}

fn render_frame_png<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    // cancel check sits exactly on the frame boundary, before any pixel of the next frame is written
    if engine.canceled() {
        return Err(cx.error("hw: canceled by daemon before frame boundary"));
    }
    let id = num_at(cx, args.get(0), "renderFramePng canvas id")? as u32;
    let pattern = match cx.text(args.get(1)) {
        Some(text) => text.into_owned(),
        None => return Err(cx.error("hw: renderFramePng pattern must be a string")),
    };
    let report = match do_render(engine, id, &pattern) {
        Ok(report) => report,
        Err(message) => return Err(cx.error(&format!("hw: {message}"))),
    };
    // progress is reported outside the engine lock so the daemon's job journal can be updated
    (engine.progress)(report.t + 1);
    let out = cx.object();
    let _ = cx.set(out, "ok", Val::bool(report.ok));
    let _ = cx.set(out, "t", Val::num(report.t as f64));
    let _ = cx.set(out, "bytes", Val::num(report.bytes as f64));
    let path_val = cx.string(&report.path);
    let _ = cx.set(out, "path", path_val);
    let center = [Val::num(report.center[0] as f64), Val::num(report.center[1] as f64), Val::num(report.center[2] as f64)];
    let expected = [Val::num(report.expected[0] as f64), Val::num(report.expected[1] as f64), Val::num(report.expected[2] as f64)];
    let corner = [Val::num(report.corner[0] as f64), Val::num(report.corner[1] as f64), Val::num(report.corner[2] as f64)];
    let corner_val = cx.array(&corner);
    let _ = cx.set(out, "corner", corner_val);
    let center_val = cx.array(&center);
    let _ = cx.set(out, "center", center_val);
    let expected_val = cx.array(&expected);
    let _ = cx.set(out, "expected", expected_val);
    Ok(out)
}

// ---------------------------------------------------------------------------------------------
// kit ops: camera / mesh / material / draw
// ---------------------------------------------------------------------------------------------
fn camera_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: kit.camera expects an options object"));
    }
    let fov = opt_f32(cx, opts, "fov", 50.0)?;
    let near = opt_f32(cx, opts, "near", 0.1)?;
    let far = opt_f32(cx, opts, "far", 200.0)?;
    let pos = opt_vec3(cx, opts, "pos")?.unwrap_or(v3(0.0, 0.0, 5.0));
    let look_at = opt_vec3(cx, opts, "lookAt")?.unwrap_or(v3(0.0, 0.0, 0.0));
    if !(fov > 1.0 && fov < 179.0) {
        return Err(cx.error("hw: kit.camera fov must be within 1..179 degrees"));
    }
    if !(near > 0.0 && far > near) {
        return Err(cx.error("hw: kit.camera needs 0 < near < far"));
    }
    if v_dot(v_sub(look_at, pos), v_sub(look_at, pos)) < 1e-8 {
        return Err(cx.error("hw: kit.camera pos and lookAt must differ"));
    }
    let fwd = v_norm(v_sub(look_at, pos));
    let up_w = opt_vec3(cx, opts, "up")?.unwrap_or(v3(0.0, 1.0, 0.0));
    if !up_w.iter().all(|v| v.is_finite()) || v_dot(up_w, up_w) < 1e-12 {
        return Err(cx.error("hw: kit.camera up must be a finite non-zero vector"));
    }
    let right_raw = v_cross(fwd, up_w);
    if v_dot(right_raw, right_raw) < 1e-8 {
        return Err(cx.error("hw: kit.camera up must not be parallel to the view direction"));
    }
    let aspect = engine.params.width as f32 / engine.params.height.max(1) as f32;
    let proj = m4_perspective(fov, aspect, near, far);
    let view = m4_look_at(pos, look_at, up_w);
    let vp = m4_mul(&proj, &view);
    let right = v_norm(right_raw);
    let up = v_cross(right, fwd);
    let tan_half_fov = (fov.to_radians() * 0.5).tan();
    let cam = Camera { vp, eye: pos, fwd, right, up, tan_half_fov, aspect, near, far };
    let mut st = engine.state.lock().unwrap();
    st.next_camera += 1;
    let id = st.next_camera;
    st.cameras.insert(id, cam);
    Ok(Val::num(id as f64))
}

fn cube_geometry() -> (Vec<f32>, Vec<u16>) {
    // per face: center, u (half axis), v (half axis); normal = normalize(cross(v, u))
    let faces: [([f32; 3], [f32; 3], [f32; 3]); 6] = [
        ([0.5, 0.0, 0.0], [0.0, 0.0, 0.5], [0.0, 0.5, 0.0]),
        ([-0.5, 0.0, 0.0], [0.0, 0.0, -0.5], [0.0, 0.5, 0.0]),
        ([0.0, 0.5, 0.0], [0.5, 0.0, 0.0], [0.0, 0.0, 0.5]),
        ([0.0, -0.5, 0.0], [0.5, 0.0, 0.0], [0.0, 0.0, -0.5]),
        ([0.0, 0.0, 0.5], [-0.5, 0.0, 0.0], [0.0, 0.5, 0.0]),
        ([0.0, 0.0, -0.5], [0.5, 0.0, 0.0], [0.0, 0.5, 0.0]),
    ];
    let mut verts: Vec<f32> = Vec::with_capacity(24 * 6);
    let mut idx: Vec<u16> = Vec::with_capacity(36);
    for (f, (c, u, v)) in faces.iter().enumerate() {
        let n = v_norm(v_cross(*v, *u));
        let corners = [
            v_sub(v_sub(*c, *u), *v),
            v_add(v_sub(*c, *u), *v),
            v_add(v_add(*c, *u), *v),
            v_sub(v_add(*c, *u), *v),
        ];
        for p in corners.iter() {
            verts.extend_from_slice(&[p[0], p[1], p[2], n[0], n[1], n[2]]);
        }
        let b = (f * 4) as u16;
        idx.extend_from_slice(&[b, b + 1, b + 2, b, b + 2, b + 3]);
    }
    (verts, idx)
}

fn plane_geometry() -> (Vec<f32>, Vec<u16>) {
    // y = 0, x/z in +-0.5, normal +Y
    let n = [0.0f32, 1.0, 0.0];
    let pts = [[-0.5f32, 0.0, -0.5], [0.5, 0.0, -0.5], [0.5, 0.0, 0.5], [-0.5, 0.0, 0.5]];
    let mut verts: Vec<f32> = Vec::with_capacity(24);
    for p in pts.iter() {
        verts.extend_from_slice(&[p[0], p[1], p[2], n[0], n[1], n[2]]);
    }
    (verts, vec![0, 1, 2, 0, 2, 3])
}

/// Texture coordinates for the implicit cube, one vec2 per vertex in cube_geometry's order.
fn cube_uv() -> Vec<f32> {
    let mut uv = Vec::with_capacity(24 * 2);
    for _ in 0..6 {
        for (su, sv) in [(-1.0f32, -1.0f32), (-1.0, 1.0), (1.0, 1.0), (1.0, -1.0)] {
            uv.push((su + 1.0) * 0.5);
            uv.push((1.0 - sv) * 0.5);
        }
    }
    uv
}

/// Texture coordinates for the implicit plane, in plane_geometry's vertex order.
fn plane_uv() -> Vec<f32> {
    vec![0.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]
}

/// Upload one vec2-per-vertex texture coordinate stream, or nothing when the mesh has none.
fn upload_uv(gpu: &Gpu, uv: &[f32]) -> Option<wgpu::Buffer> {
    if uv.is_empty() {
        return None;
    }
    let bytes: Vec<u8> = uv.iter().flat_map(|f| f.to_le_bytes()).collect();
    let b = gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("mesh uv"),
        size: bytes.len() as u64,
        usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    gpu.queue.write_buffer(&b, 0, &bytes);
    Some(b)
}

fn mesh_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: kit.mesh expects an options object"));
    }
    let shape_name = match cx.get(opts, "shape") {
        Ok(v) => cx.text(v).map(|t| t.into_owned()).unwrap_or_else(|| "cube".to_string()),
        Err(_) => "cube".to_string(),
    };
    let shape = match Shape::parse(&shape_name) {
        Ok(s) => s,
        Err(m) => return Err(cx.error(&m)),
    };
    let size = opt_f32(cx, opts, "size", 1.0)?;
    if !(size > 0.0 && size <= 1000.0) {
        return Err(cx.error("hw: kit.mesh size must be within 0..1000"));
    }
    let (verts, idx) = match shape {
        Shape::Cube => cube_geometry(),
        Shape::Plane => plane_geometry(),
        Shape::Gltf => return Err(cx.error("hw: kit.mesh cannot build glb geometry; use hw.kit.gltf")),
    };
    let uv = match shape {
        Shape::Cube => cube_uv(),
        Shape::Plane => plane_uv(),
        Shape::Gltf => Vec::new(),
    };
    let uvbuf = upload_uv(&engine.gpu, &uv);
    let vb_bytes = verts.len() as u64 * 4;
    let ib_bytes = idx.len() as u64 * 2;
    let vbuf = engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("mesh vertices"),
        size: vb_bytes,
        usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    engine.gpu.queue.write_buffer(&vbuf, 0, &verts.iter().flat_map(|f| f.to_le_bytes()).collect::<Vec<u8>>());
    let ibuf = engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("mesh indices"),
        size: ib_bytes,
        usage: wgpu::BufferUsages::INDEX | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let raw_idx: Vec<u8> = idx.iter().flat_map(|i| i.to_le_bytes()).collect();
    engine.gpu.queue.write_buffer(&ibuf, 0, &raw_idx);
    let index_count = idx.len() as u32;

    let mut st = engine.state.lock().unwrap();
    st.next_mesh += 1;
    let id = st.next_mesh;
    st.meshes.insert(
        id,
        Mesh {
            shape,
            size,
            material: None,
            vbuf,
            ibuf,
            index_count,
            index_format: wgpu::IndexFormat::Uint16,
            tris: Vec::new(),
            uvbuf,
            tex: None,
            detail: None,
            detail_bind: None,
            pbr: None,
        },
    );
    Ok(Val::num(id as f64))
}

fn material_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: kit.material expects an options object"));
    }
    let mesh_val = cx.get(opts, "mesh").unwrap_or(Val::undefined());
    let mesh_id = num_at(cx, mesh_val, "kit.material mesh id")?;
    if mesh_id < 1.0 {
        return Err(cx.error("hw: kit.material needs a mesh id from hw.kit.mesh"));
    }
    let color_v = cx.get(opts, "color").unwrap_or(Val::undefined());
    let color = if cx.array_len(color_v).is_none() {
        [1.0f32, 1.0, 1.0, 1.0]
    } else {
        match color_at(cx, color_v, "kit.material color") {
            Ok(c) => c,
            Err(e) => return Err(e),
        }
    };
    let emissive = opt_f32(cx, opts, "emissive", 0.0)?;
    if emissive < 0.0 || emissive > 1.0 {
        return Err(cx.error("hw: kit.material emissive must be within 0..1"));
    }
    // texture: a texture id from hw.kit.texture. Absent means "keep the flat colour path".
    let tex_v = cx.get(opts, "texture").unwrap_or(Val::undefined());
    let tex = if cx.type_of(tex_v) == "number" {
        let t = match num_at(cx, tex_v, "kit.material texture id") {
            Ok(v) => v,
            Err(e) => return Err(e),
        };
        if t < 1.0 {
            return Err(cx.error("hw: kit.material texture must be an id from hw.kit.texture"));
        }
        Some(t as u32)
    } else {
        None
    };
    // detail: a second texture id, sampled at uv*2 with repeat addressing and multiplied into the
    // base colour. Absent (the default) keeps the plain textured pipeline.
    let detail_v = cx.get(opts, "detail").unwrap_or(Val::undefined());
    let detail = if cx.type_of(detail_v) == "number" {
        let d = match num_at(cx, detail_v, "kit.material detail id") {
            Ok(v) => v,
            Err(e) => return Err(e),
        };
        if d < 1.0 {
            return Err(cx.error("hw: kit.material detail must be an id from hw.kit.texture"));
        }
        Some(d as u32)
    } else {
        None
    };
    if detail.is_some() && tex.is_none() {
        return Err(cx.error("hw: kit.material detail needs a base texture too"));
    }
    // specular/shininess are opt-in: absent means specular 0 (no highlight, the old path exactly).
    // A present value is validated strictly, so a typo is a job error instead of a silent default.
    let specular = opt_range_f32(cx, opts, "specular", 0.0, 0.0, 4.0)?;
    let shininess = opt_range_f32(cx, opts, "shininess", 32.0, 1.0, 256.0)?;
    let mat = Mat { color, emissive, specular, shininess };
    let mut st = engine.state.lock().unwrap();
    if let Some(t) = tex {
        if !st.textures.contains_key(&t) {
            return Err(cx.error(&format!("hw: kit.material uses unknown texture {t}")));
        }
        if st.meshes.get(&(mesh_id as u32)).map(|m| m.uvbuf.is_none()).unwrap_or(false) {
            return Err(cx.error("hw: kit.material texture needs vertex uv; glb primitives carry none"));
        }
    }
    if let Some(d) = detail {
        if !st.textures.contains_key(&d) {
            return Err(cx.error(&format!("hw: kit.material uses unknown detail texture {d}")));
        }
    }
    // one bind group per material: group 1 carries base sampler/texture and detail sampler/texture
    let detail_bind = match (tex, detail) {
        (Some(base_id), Some(det_id)) => {
            let base = st.textures.get(&base_id).expect("base texture checked above");
            let det = st.textures.get(&det_id).expect("detail texture checked above");
            Some(engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
                label: Some("kit texture detail"),
                layout: &engine.gpu.bgl_tex_detail,
                entries: &[
                    wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(&base.sampler) },
                    wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(&base.view) },
                    wgpu::BindGroupEntry { binding: 2, resource: wgpu::BindingResource::Sampler(&det.sampler) },
                    wgpu::BindGroupEntry { binding: 3, resource: wgpu::BindingResource::TextureView(&det.view) },
                ],
            }))
        }
        _ => None,
    };
    let Some(mesh) = st.meshes.get_mut(&(mesh_id as u32)) else {
        return Err(cx.error(&format!("hw: kit.material on unknown mesh {mesh_id}")));
    };
    mesh.material = Some(mat);
    mesh.tex = tex;
    mesh.detail = detail;
    mesh.detail_bind = detail_bind;
    // S7-C: a direct hw.kit.material call drops any glb PBR state and returns to the legacy path
    mesh.pbr = None;
    let out = cx.object();
    let _ = cx.set(out, "mesh", Val::num(mesh_id));
    let _ = cx.set(out, "material", Val::num(mat.color[0] as f64));
    let _ = cx.set(out, "texture", Val::num(tex.map(|t| t as f64).unwrap_or(0.0)));
    let _ = cx.set(out, "detail", Val::num(detail.map(|t| t as f64).unwrap_or(0.0)));
    Ok(out)
}

fn draw_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let canvas_id = num_at(cx, args.get(0), "kit.draw canvas id")? as u32;
    let opts = args.get(1);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: kit.draw expects (canvas, options)"));
    }
    let mesh_val = cx.get(opts, "mesh").unwrap_or(Val::undefined());
    let mesh_id = num_at(cx, mesh_val, "kit.draw mesh id")? as u32;
    if mesh_id == 0 {
        return Err(cx.error("hw: kit.draw needs a mesh id from hw.kit.mesh"));
    }
    let pos = opt_vec3(cx, opts, "pos")?.unwrap_or(v3(0.0, 0.0, 0.0));
    let rot = opt_vec3(cx, opts, "rot")?.unwrap_or(v3(0.0, 0.0, 0.0));
    let scale = opt_f32(cx, opts, "scale", 1.0)?;
    if !(scale > 0.0 && scale <= 1000.0) {
        return Err(cx.error("hw: kit.draw scale must be within 0..1000"));
    }
    let color_v = cx.get(opts, "color").unwrap_or(Val::undefined());
    let color = if cx.array_len(color_v).is_none() {
        None
    } else {
        match color_at(cx, color_v, "kit.draw color") {
            Ok(c) => Some(c),
            Err(e) => return Err(e),
        }
    };
    let camera_v = cx.get(opts, "camera").unwrap_or(Val::undefined());
    let camera_id = match camera_v.as_f64() {
        Some(n) if n >= 1.0 => n as u32,
        _ => 0,
    };

    let mut st = engine.state.lock().unwrap();
    if !st.meshes.contains_key(&mesh_id) {
        return Err(cx.error(&format!("hw: kit.draw on unknown mesh {mesh_id}")));
    }
    let cam = if camera_id != 0 {
        if !st.cameras.contains_key(&camera_id) {
            return Err(cx.error(&format!("hw: kit.draw on unknown camera {camera_id}")));
        }
        camera_id
    } else {
        match st.cameras.keys().next_back() {
            Some(id) => *id,
            None => return Err(cx.error("hw: kit.draw needs a camera (call hw.kit.camera first)")),
        }
    };
    let Some(cv) = st.canvases.get_mut(&canvas_id) else {
        return Err(cx.error(&format!("hw: kit.draw on unknown canvas {canvas_id}")));
    };
    cv.draws.push(Draw3 { mesh: mesh_id, camera: cam, pos, rot, scale, color });
    Ok(Val::undefined())
}

// ---------------------------------------------------------------------------------------------
// primitives: the shape math is JS (hw.kit.primitives in the prelude); this op only uploads the
// triangles a scene hands it, so adding a shape costs zero Rust. Geometry goes through the same
// mesh/material/draw path glb meshes use, which also means the analytic pixel self-check traces
// these triangles exactly like it traces a glb primitive.
// ---------------------------------------------------------------------------------------------
fn all_nums<'a>(cx: &mut HostCtx<'a>, obj: Val<'a>, name: &str) -> Result<Vec<f64>, Val<'a>> {
    let v = match cx.get(obj, name) {
        Ok(v) => v,
        Err(_) => return Err(cx.error(&format!("hw: geometry needs a \"{name}\" array"))),
    };
    let len = match cx.array_len(v) {
        Some(len) => len,
        None => return Err(cx.error(&format!("hw: geometry \"{name}\" must be an array of numbers"))),
    };
    let mut out = Vec::with_capacity(len);
    for i in 0..len {
        let item = match cx.get_index(v, i as u32) {
            Ok(item) => item,
            Err(_) => return Err(cx.error(&format!("hw: geometry {name}[{i}] is not readable"))),
        };
        out.push(num_at(cx, item, name)?);
    }
    Ok(out)
}

fn geometry_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: geometry expects { pos, nrm, idx }"));
    }
    let pos = all_nums(cx, opts, "pos")?;
    let nrm = all_nums(cx, opts, "nrm")?;
    let idx = all_nums(cx, opts, "idx")?;
    if pos.is_empty() || pos.len() % 3 != 0 {
        return Err(cx.error(&format!(
            "hw: geometry pos needs 3 numbers per vertex, got {}",
            pos.len()
        )));
    }
    let nverts = pos.len() / 3;
    if nverts > 65535 {
        return Err(cx.error(&format!("hw: geometry supports at most 65535 vertices, got {nverts}")));
    }
    if nrm.len() != pos.len() {
        return Err(cx.error(&format!(
            "hw: geometry nrm needs one normal per vertex ({} numbers), got {}",
            pos.len(),
            nrm.len()
        )));
    }
    let uv_v = cx.get(opts, "uv").unwrap_or(Val::undefined());
    let uv: Vec<f32> = if cx.type_of(uv_v) == "undefined" {
        Vec::new()
    } else {
        let raw = all_nums(cx, opts, "uv")?;
        if raw.len() != nverts * 2 {
            return Err(cx.error(&format!(
                "hw: geometry uv needs 2 numbers per vertex ({} numbers), got {}",
                nverts * 2,
                raw.len()
            )));
        }
        raw.iter().map(|f| *f as f32).collect()
    };
    let uvbuf = upload_uv(&engine.gpu, &uv);
    let indices: Vec<u32> = if idx.is_empty() {
        (0..nverts as u32).collect()
    } else {
        if idx.len() % 3 != 0 {
            return Err(cx.error(&format!("hw: geometry idx must be a multiple of 3, got {}", idx.len())));
        }
        idx.iter().map(|f| *f as u32).collect()
    };
    if let Some(bad) = indices.iter().find(|i| **i as usize >= nverts) {
        return Err(cx.error(&format!("hw: geometry idx refers to vertex {bad}, geometry has {nverts}")));
    }

    let mut vdata: Vec<u8> = Vec::with_capacity(nverts * 24);
    for v in 0..nverts {
        for k in 0..3 {
            vdata.extend_from_slice(&(pos[v * 3 + k] as f32).to_le_bytes());
        }
        for k in 0..3 {
            vdata.extend_from_slice(&(nrm[v * 3 + k] as f32).to_le_bytes());
        }
    }
    let mut idata: Vec<u8> = Vec::with_capacity(indices.len() * 2);
    for i in &indices {
        idata.extend_from_slice(&(*i as u16).to_le_bytes());
    }
    // wgpu requires queue.write_buffer copies to be a multiple of COPY_BUFFER_ALIGNMENT (4):
    // an odd triangle count is 6 bytes, so zero-pad the buffer (index_count is unchanged).
    while idata.len() % 4 != 0 {
        idata.push(0);
    }
    let tris: Vec<Tri3> = indices
        .chunks_exact(3)
        .map(|c| {
            let mut p = [[0.0f32; 3]; 3];
            let mut n = [[0.0f32; 3]; 3];
            for (slot, vi) in c.iter().enumerate() {
                for k in 0..3 {
                    p[slot][k] = pos[*vi as usize * 3 + k] as f32;
                    n[slot][k] = nrm[*vi as usize * 3 + k] as f32;
                }
            }
            Tri3 { p, n }
        })
        .collect();

    let gpu = &engine.gpu;
    let vbuf = gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("geometry"),
        size: vdata.len() as u64,
        usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    gpu.queue.write_buffer(&vbuf, 0, &vdata);
    let ibuf = gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("geometry index"),
        size: idata.len() as u64,
        usage: wgpu::BufferUsages::INDEX | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    gpu.queue.write_buffer(&ibuf, 0, &idata);

    let mut st = engine.state.lock().unwrap();
    st.next_mesh += 1;
    let id = st.next_mesh;
    st.meshes.insert(
        id,
        Mesh {
            shape: Shape::Gltf,
            size: 1.0,
            material: None,
            vbuf,
            ibuf,
            index_count: indices.len() as u32,
            index_format: wgpu::IndexFormat::Uint16,
            tris,
            uvbuf,
            tex: None,
            detail: None,
            detail_bind: None,
            pbr: None,
        },
    );
    Ok(Val::num(id as f64))
}

// ---------------------------------------------------------------------------------------------
// kit.texture: one PNG (or the built-in checker) resolved inside the stage3 root. The containment
// rule is the glTF loader's: relative, no . or .. components, must stay under the stage3 root.
// ---------------------------------------------------------------------------------------------
const TEX_MAX_PX: u32 = 4096;

fn resolve_png(rel: &str) -> Result<std::path::PathBuf, String> {
    let rel = rel.trim();
    if rel.is_empty() {
        return Err("texture path is empty (expected something like assets/tex.png)".to_string());
    }
    let p = std::path::Path::new(rel);
    for c in p.components() {
        match c {
            std::path::Component::Normal(_) => {}
            std::path::Component::CurDir => {
                return Err(format!("texture path {rel} must not contain . components"));
            }
            std::path::Component::ParentDir => {
                return Err(format!("texture path {rel} escapes the stage3 root"));
            }
            _ => return Err(format!("texture path {rel} must be relative to the stage3 root")),
        }
    }
    if p.extension().and_then(|e| e.to_str()).map(|e| e.eq_ignore_ascii_case("png")) != Some(true) {
        return Err(format!("texture path {rel} must end in .png"));
    }
    let root = std::path::Path::new(crate::glb::ROOT);
    let canon = root.join(p).canonicalize().map_err(|e| format!("cannot read texture {rel}: {e}"))?;
    let canon_root = root.canonicalize().map_err(|e| format!("stage3 root: {e}"))?;
    if !canon.starts_with(&canon_root) {
        return Err(format!("texture path {rel} escapes the stage3 root"));
    }
    Ok(canon)
}

/// The built-in checker: 64x64, 8px cells, two greys. Keeps kit.texture usable with no file.
fn checker_rgba() -> (u32, u32, Vec<u8>) {
    let (size, cell) = (64u32, 8u32);
    let mut data = Vec::with_capacity((size * size * 4) as usize);
    for y in 0..size {
        for x in 0..size {
            let v: u8 = if ((x / cell) + (y / cell)) % 2 == 0 { 235 } else { 58 };
            data.extend_from_slice(&[v, v, v, 255]);
        }
    }
    (size, size, data)
}

pub(crate) fn decode_png(bytes: &[u8], name: &str) -> Result<(u32, u32, Vec<u8>), String> {
    let mut dec = png::Decoder::new(std::io::Cursor::new(bytes));
    dec.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = dec.read_info().map_err(|e| format!("texture {name}: {e}"))?;
    let need = reader.output_buffer_size().ok_or_else(|| format!("texture {name}: no output buffer"))?;
    let mut buf = vec![0u8; need];
    let info = reader.next_frame(&mut buf).map_err(|e| format!("texture {name}: {e}"))?;
    if info.bit_depth != png::BitDepth::Eight {
        return Err(format!("texture {name}: only 8-bit PNGs are supported"));
    }
    let (w, h) = (info.width, info.height);
    if w == 0 || h == 0 {
        return Err(format!("texture {name}: empty image"));
    }
    if w > TEX_MAX_PX || h > TEX_MAX_PX {
        return Err(format!("texture {name}: {w}x{h} is larger than the {TEX_MAX_PX}px limit"));
    }
    let px = &buf[..info.line_size * h as usize];
    let rgba: Vec<u8> = match info.color_type {
        png::ColorType::Rgba => px.to_vec(),
        png::ColorType::Rgb => px.chunks_exact(3).flat_map(|p| [p[0], p[1], p[2], 255]).collect(),
        png::ColorType::Grayscale => px.iter().flat_map(|v| [*v, *v, *v, 255]).collect(),
        png::ColorType::GrayscaleAlpha => px.chunks_exact(2).flat_map(|p| [p[0], p[0], p[0], p[1]]).collect(),
        png::ColorType::Indexed => return Err(format!("texture {name}: palette PNGs are not supported")),
    };
    Ok((w, h, rgba))
}

/// S7-A: decode one embedded JPEG (jpeg-decoder 0.3) into RGBA8. Only the crate's 8-bit RGB
/// (RGB24) and luminance (L8) formats are supported; anything else is an explicit error.
fn decode_jpeg(bytes: &[u8], name: &str) -> Result<(u32, u32, Vec<u8>), String> {
    let mut dec = jpeg_decoder::Decoder::new(std::io::Cursor::new(bytes));
    let pixels = dec.decode().map_err(|e| format!("texture {name}: {e}"))?;
    let info = dec.info().ok_or_else(|| format!("texture {name}: no image info"))?;
    let (w, h) = (info.width as u32, info.height as u32);
    if w == 0 || h == 0 {
        return Err(format!("texture {name}: empty image"));
    }
    if w > TEX_MAX_PX || h > TEX_MAX_PX {
        return Err(format!("texture {name}: {w}x{h} is larger than the {TEX_MAX_PX}px limit"));
    }
    let rgba: Vec<u8> = match info.pixel_format {
        jpeg_decoder::PixelFormat::RGB24 => {
            let need = (w as usize) * (h as usize) * 3;
            if pixels.len() < need {
                return Err(format!(
                    "texture {name}: decoded {} bytes, expected {need} for {w}x{h} RGB24",
                    pixels.len()
                ));
            }
            pixels[..need].chunks_exact(3).flat_map(|p| [p[0], p[1], p[2], 255]).collect()
        }
        jpeg_decoder::PixelFormat::L8 => {
            let need = (w as usize) * (h as usize);
            if pixels.len() < need {
                return Err(format!(
                    "texture {name}: decoded {} bytes, expected {need} for {w}x{h} L8",
                    pixels.len()
                ));
            }
            pixels[..need].iter().flat_map(|v| [*v, *v, *v, 255]).collect()
        }
        other => {
            return Err(format!(
                "texture {name}: unsupported JPEG pixel format {other:?} (only RGB24 and L8 are supported)"
            ))
        }
    };
    Ok((w, h, rgba))
}

/// S7-A: dispatch an embedded image by its glTF mime type.
fn decode_image(mime: &str, bytes: &[u8], name: &str) -> Result<(u32, u32, Vec<u8>), String> {
    match mime {
        "image/png" => decode_png(bytes, name),
        "image/jpeg" => decode_jpeg(bytes, name),
        other => Err(format!(
            "texture {name}: unsupported image mime type {other:?} (expected image/png or image/jpeg)"
        )),
    }
}

/// Full mip chain length for a w x h texture: 512x512 -> 10 levels (512 .. 1).
fn mip_levels_for(w: u32, h: u32) -> u32 {
    let mut level = 1u32;
    let mut longest = w.max(h).max(1);
    while longest > 1 {
        longest /= 2;
        level += 1;
    }
    level
}

/// Bytes the whole chain occupies (level 0 plus every reduced level). This is what the 128MiB
/// texture budget charges for a mipmapped texture, not just level 0.
fn mip_chain_bytes(w: u32, h: u32, levels: u32) -> u64 {
    let (mut cw, mut ch) = (w as u64, h as u64);
    let mut total = 0u64;
    for _ in 0..levels {
        total += cw * ch * 4;
        cw = (cw / 2).max(1);
        ch = (ch / 2).max(1);
    }
    total
}

/// Record one fullscreen blit per level, each sampling the level above with a linear sampler: for an
/// exact halving the bilinear taps land on the 2x2 block centres, which averages the block.
fn generate_mips(gpu: &Gpu, tex: &wgpu::Texture, levels: u32, srgb: bool) {
    let pipeline = if srgb { &gpu.pipeline_blit_srgb } else { &gpu.pipeline_blit_unorm };
    let sampler = gpu.device.create_sampler(&wgpu::SamplerDescriptor {
        label: Some("mip blit"),
        address_mode_u: wgpu::AddressMode::ClampToEdge,
        address_mode_v: wgpu::AddressMode::ClampToEdge,
        address_mode_w: wgpu::AddressMode::ClampToEdge,
        mag_filter: wgpu::FilterMode::Linear,
        min_filter: wgpu::FilterMode::Linear,
        mipmap_filter: wgpu::MipmapFilterMode::Nearest,
        ..Default::default()
    });
    let mut encoder = gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("mip chain") });
    for level in 1..levels {
        let src = tex.create_view(&wgpu::TextureViewDescriptor {
            label: Some("mip src"),
            base_mip_level: level - 1,
            mip_level_count: Some(1),
            ..Default::default()
        });
        let dst = tex.create_view(&wgpu::TextureViewDescriptor {
            label: Some("mip dst"),
            base_mip_level: level,
            mip_level_count: Some(1),
            ..Default::default()
        });
        let bind = gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("mip blit"),
            layout: &gpu.bgl_blit,
            entries: &[
                wgpu::BindGroupEntry { binding: 4, resource: wgpu::BindingResource::Sampler(&sampler) },
                wgpu::BindGroupEntry { binding: 5, resource: wgpu::BindingResource::TextureView(&src) },
            ],
        });
        {
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("mip blit"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &dst,
                    depth_slice: None,
                    resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(pipeline);
            pass.set_bind_group(0, &bind, &[]);
            pass.draw(0..3, 0..1);
        }
    }
    gpu.queue.submit(Some(encoder.finish()));
}

/// S7-C: create a 1x1 RGBA8 texture (used for the global PBR fallback slots). The single row is
/// padded to the 256-byte copy alignment like upload_texture does.
fn tiny_texture(
    device: &wgpu::Device,
    queue: &wgpu::Queue,
    label: &str,
    px: [u8; 4],
    srgb: bool,
) -> (wgpu::Texture, wgpu::TextureView) {
    let format = if srgb { wgpu::TextureFormat::Rgba8UnormSrgb } else { wgpu::TextureFormat::Rgba8Unorm };
    let tex = device.create_texture(&wgpu::TextureDescriptor {
        label: Some(label),
        size: wgpu::Extent3d { width: 1, height: 1, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let mut row = vec![0u8; 256];
    row[..4].copy_from_slice(&px);
    queue.write_texture(
        wgpu::TexelCopyTextureInfo {
            texture: &tex,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        &row,
        wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(256), rows_per_image: Some(1) },
        wgpu::Extent3d { width: 1, height: 1, depth_or_array_layers: 1 },
    );
    let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
    (tex, view)
}

/// Upload one RGBA8 image. Defaults are the historic ones (one level, Rgba8Unorm, no render usage),
/// so a texture loaded without {mip} / {srgb} produces exactly the texture it always did.
fn upload_texture(
    gpu: &Gpu,
    w: u32,
    h: u32,
    data: &[u8],
    label: &str,
    mip: bool,
    srgb: bool,
) -> (wgpu::Texture, wgpu::TextureView) {
    let levels = if mip { mip_levels_for(w, h) } else { 1 };
    let format = if srgb { wgpu::TextureFormat::Rgba8UnormSrgb } else { wgpu::TextureFormat::Rgba8Unorm };
    let mut usage = wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST;
    if levels > 1 {
        usage |= wgpu::TextureUsages::RENDER_ATTACHMENT;
    }
    let tex = gpu.device.create_texture(&wgpu::TextureDescriptor {
        label: Some(label),
        size: wgpu::Extent3d { width: w, height: h, depth_or_array_layers: 1 },
        mip_level_count: levels,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let row = w * 4;
    let padded = row.div_ceil(256) * 256;
    let mut rows: Vec<u8> = Vec::with_capacity((padded * h) as usize);
    for y in 0..h {
        let s = (y * row) as usize;
        rows.extend_from_slice(&data[s..s + row as usize]);
        rows.resize((y as usize + 1) * padded as usize, 0);
    }
    gpu.queue.write_texture(
        wgpu::TexelCopyTextureInfo {
            texture: &tex,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        &rows,
        wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(padded), rows_per_image: Some(h) },
        wgpu::Extent3d { width: w, height: h, depth_or_array_layers: 1 },
    );
    if levels > 1 {
        generate_mips(gpu, &tex, levels, srgb);
    }
    let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
    (tex, view)
}

/// Read an opt-in boolean option: absent/false keeps the historic behaviour.
fn opt_flag<'a>(cx: &mut HostCtx<'a>, obj: Val<'a>, name: &str) -> bool {
    match cx.get(obj, name) {
        Ok(v) => v.as_bool().or_else(|| v.as_f64().map(|n| n != 0.0)).unwrap_or(false),
        Err(_) => false,
    }
}

fn texture_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let spec = args.get(0);
    let mut path = String::new();
    let mut mip = false;
    let mut srgb = false;
    match cx.type_of(spec) {
        "string" => path = cx.text(spec).map(|t| t.into_owned()).unwrap_or_default().trim().to_string(),
        "object" => {
            if let Ok(v) = cx.get(spec, "path") {
                path = cx.text(v).map(|t| t.into_owned()).unwrap_or_default().trim().to_string();
            }
            mip = opt_flag(cx, spec, "mip");
            srgb = opt_flag(cx, spec, "srgb");
        }
        _ => {}
    }
    let (w, h, rgba, label) = if path.is_empty() {
        let (w, h, d) = checker_rgba();
        (w, h, d, "checker".to_string())
    } else {
        let full = match resolve_png(&path) {
            Ok(p) => p,
            Err(m) => return Err(cx.error(&format!("hw: {m}"))),
        };
        let bytes = match std::fs::read(&full) {
            Ok(b) => b,
            Err(e) => return Err(cx.error(&format!("hw: cannot read texture {path}: {e}"))),
        };
        let (w, h, d) = match decode_png(&bytes, &path) {
            Ok(t) => t,
            Err(m) => return Err(cx.error(&format!("hw: {m}"))),
        };
        (w, h, d, path.clone())
    };
    let levels = if mip { mip_levels_for(w, h) } else { 1 };
    // the budget charges the whole chain: a mipmapped texture costs ~4/3 of level 0
    let needs = mip_chain_bytes(w, h, levels);
    {
        let st = engine.state.lock().unwrap();
        if st.tex_bytes + needs > TEXTURE_CAP_BYTES {
            return Err(cx.error(&format!(
                "hw: texture_budget_exceeded: texture {label} needs {needs} bytes ({levels} mip level(s)), job already holds {} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
                st.tex_bytes
            )));
        }
    }
    let (tex, view) = upload_texture(&engine.gpu, w, h, &rgba, &format!("kit texture {label}"), mip, srgb);
    let sampler = engine.gpu.device.create_sampler(&wgpu::SamplerDescriptor {
        label: Some("kit sampler"),
        address_mode_u: wgpu::AddressMode::Repeat,
        address_mode_v: wgpu::AddressMode::Repeat,
        address_mode_w: wgpu::AddressMode::Repeat,
        mag_filter: wgpu::FilterMode::Linear,
        min_filter: wgpu::FilterMode::Linear,
        // trilinear only when there is a chain to blend: a single-level texture keeps Nearest,
        // which is what every texture loaded before {mip: true} exists does
        mipmap_filter: if levels > 1 { wgpu::MipmapFilterMode::Linear } else { wgpu::MipmapFilterMode::Nearest },
        ..Default::default()
    });
    let bind = engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("kit texture"),
        layout: &engine.gpu.bgl_tex,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(&sampler) },
            wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(&view) },
        ],
    });
    let format_name = if srgb { "Rgba8UnormSrgb" } else { "Rgba8Unorm" };
    engine.op_log.lock().unwrap().push(format!(
        "TEXTURE label={label} mip_levels={levels} format={format_name} bytes={needs} level0={}",
        w as u64 * h as u64 * 4
    ));
    let mut st = engine.state.lock().unwrap();
    st.tex_bytes += needs;
    st.next_texture += 1;
    let id = st.next_texture;
    st.textures.insert(id, TexEntry { _tex: tex, sampler, view, bind, w, h, label });
    Ok(Val::num(id as f64))
}

// ---------------------------------------------------------------------------------------------
// kit.light: one directional light plus an ambient floor, scene-wide. Plain state: the scene pushes
// it once and may push an updated snapshot every frame (hw.kit.light(light) after a tween).
// ---------------------------------------------------------------------------------------------
fn light_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: kit.light expects { dir, color, intensity, ambient }"));
    }
    let dir = match opt_vec3(cx, opts, "dir") {
        Ok(d) => d.unwrap_or(LIGHT),
        Err(e) => return Err(e),
    };
    if (dir[0] * dir[0] + dir[1] * dir[1] + dir[2] * dir[2]).sqrt() < 1e-6 {
        return Err(cx.error("hw: kit.light dir must not be the zero vector"));
    }
    let color_v = cx.get(opts, "color").unwrap_or(Val::undefined());
    let color = if cx.array_len(color_v).is_none() {
        [1.0f32, 1.0, 1.0, 1.0]
    } else {
        match color_at(cx, color_v, "kit.light color") {
            Ok(c) => c,
            Err(e) => return Err(e),
        }
    };
    let intensity = match opt_f32(cx, opts, "intensity", 1.0) {
        Ok(v) => v,
        Err(e) => return Err(e),
    };
    if !(0.0..=8.0).contains(&intensity) {
        return Err(cx.error("hw: kit.light intensity must be within 0..=8"));
    }
    let ambient = match opt_f32(cx, opts, "ambient", AMBIENT) {
        Ok(v) => v,
        Err(e) => return Err(e),
    };
    if !(0.0..=1.0).contains(&ambient) {
        return Err(cx.error("hw: kit.light ambient must be within 0..=1"));
    }
    // S5-C shadow: absent keeps the previous setting (so a scene that only moves the light keeps its
    // shadow state); false / true / { on?, strength?, bias? }. Everything is validated before the
    // light is stored, so a rejected call never half-updates State.light.
    let prev_shadow = engine.state.lock().unwrap().light.shadow;
    let shadow_v = cx.get(opts, "shadow").unwrap_or(Val::undefined());
    let shadow = match cx.type_of(shadow_v) {
        "undefined" => prev_shadow,
        "boolean" => {
            if shadow_v.as_bool().unwrap_or(false) {
                // true starts from the documented defaults (strength 1, bias 0.002)
                ShadowCfg { on: true, strength: 1.0, bias: 0.002 }
            } else {
                ShadowCfg { on: false, ..prev_shadow }
            }
        }
        "object" => {
            let mut cfg = ShadowCfg { on: true, ..prev_shadow };
            let on_v = cx.get(shadow_v, "on").unwrap_or(Val::undefined());
            match cx.type_of(on_v) {
                "undefined" => {}
                "boolean" => cfg.on = on_v.as_bool().unwrap_or(true),
                _ => return Err(cx.error("hw: kit.light shadow on must be a boolean")),
            }
            let strength_v = cx.get(shadow_v, "strength").unwrap_or(Val::undefined());
            if cx.type_of(strength_v) != "undefined" {
                match strength_v.as_f64() {
                    Some(n) if n.is_finite() && (0.0..=1.0).contains(&n) => cfg.strength = n as f32,
                    Some(n) if n.is_finite() => {
                        return Err(cx.error("hw: kit.light shadow strength must be within 0..1"))
                    }
                    _ => return Err(cx.error("hw: kit.light shadow strength must be a finite number")),
                }
            }
            let bias_v = cx.get(shadow_v, "bias").unwrap_or(Val::undefined());
            if cx.type_of(bias_v) != "undefined" {
                match bias_v.as_f64() {
                    Some(n) if n.is_finite() && (0.0..=0.05).contains(&n) => cfg.bias = n as f32,
                    Some(n) if n.is_finite() => {
                        return Err(cx.error("hw: kit.light shadow bias must be within 0..0.05"))
                    }
                    _ => return Err(cx.error("hw: kit.light shadow bias must be a finite number")),
                }
            }
            cfg
        }
        _ => return Err(cx.error("hw: kit.light shadow must be true, false or { on, strength, bias }")),
    };
    let light = Light { dir, rgb: [color[0], color[1], color[2]], intensity, ambient, shadow };
    engine.state.lock().unwrap().light = light;
    let out = cx.object();
    let _ = cx.set(out, "dir", Val::num(dir[0] as f64));
    let _ = cx.set(out, "intensity", Val::num(intensity as f64));
    let _ = cx.set(out, "ambient", Val::num(ambient as f64));
    Ok(out)
}

// ---------------------------------------------------------------------------------------------
// kit.pbr (S9-A1): opt-in GGX PBR / extra directional lights / procedural IBL config. Sticky:
// omitted fields keep their previous value, and every field is validated before the whole cfg is
// committed, so a rejected call never partially updates State.pbr_cfg.
// ---------------------------------------------------------------------------------------------
fn pbr_finite<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, what: &str) -> Result<f32, Val<'a>> {
    match v.as_f64() {
        Some(n) if n.is_finite() && (n as f32).is_finite() => Ok(n as f32),
        _ => Err(cx.error(&format!("hw: kit.pbr {what} must be a finite number"))),
    }
}

fn pbr_range<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, what: &str, lo: f32, hi: f32) -> Result<f32, Val<'a>> {
    let n = pbr_finite(cx, v, what)?;
    if n < lo || n > hi {
        return Err(cx.error(&format!("hw: kit.pbr {what} must be within {lo}..={hi}")));
    }
    Ok(n)
}

fn pbr_vec3<'a>(
    cx: &mut HostCtx<'a>,
    v: Val<'a>,
    what: &str,
    range: Option<(f32, f32)>,
) -> Result<[f32; 3], Val<'a>> {
    let len = match cx.array_len(v) {
        Some(n) => n as usize,
        None => return Err(cx.error(&format!("hw: kit.pbr {what} must be an array of 3 numbers"))),
    };
    if len != 3 {
        return Err(cx.error(&format!("hw: kit.pbr {what} must have length 3, got {len}")));
    }
    let mut out = [0.0f32; 3];
    for i in 0..3 {
        let item = match cx.get_index(v, i as u32) {
            Ok(it) => it,
            Err(_) => return Err(cx.error(&format!("hw: kit.pbr {what}[{i}] is not readable"))),
        };
        let name = format!("{what}[{i}]");
        out[i] = match range {
            Some((lo, hi)) => pbr_range(cx, item, &name, lo, hi)?,
            None => pbr_finite(cx, item, &name)?,
        };
    }
    Ok(out)
}

fn pbr_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: kit.pbr expects an options object"));
    }
    let prev = engine.state.lock().unwrap().pbr_cfg.clone();
    let mut cfg = prev.clone();

    let brdf_v = cx.get(opts, "brdf").unwrap_or(Val::undefined());
    if cx.type_of(brdf_v) != "undefined" {
        let name = match cx.text(brdf_v) {
            Some(t) => t.into_owned(),
            None => return Err(cx.error("hw: kit.pbr brdf must be a string (\"legacy\" or \"ggx\")")),
        };
        cfg.ggx = match name.as_str() {
            "legacy" => false,
            "ggx" => true,
            _ => return Err(cx.error("hw: kit.pbr brdf must be \"legacy\" or \"ggx\"")),
        };
    }

    let ibl_v = cx.get(opts, "ibl").unwrap_or(Val::undefined());
    if cx.type_of(ibl_v) != "undefined" {
        if cx.type_of(ibl_v) != "object" {
            return Err(cx.error("hw: kit.pbr ibl must be an object"));
        }
        let iv = cx.get(ibl_v, "intensity").unwrap_or(Val::undefined());
        if cx.type_of(iv) != "undefined" {
            cfg.ibl_intensity = pbr_range(cx, iv, "ibl intensity", 0.0, 8.0)?;
        }
        let sky_v = cx.get(ibl_v, "sky").unwrap_or(Val::undefined());
        if cx.type_of(sky_v) != "undefined" {
            cfg.ibl_sky = pbr_vec3(cx, sky_v, "ibl sky", Some((0.0, 8.0)))?;
        }
        let ground_v = cx.get(ibl_v, "ground").unwrap_or(Val::undefined());
        if cx.type_of(ground_v) != "undefined" {
            cfg.ibl_ground = pbr_vec3(cx, ground_v, "ibl ground", Some((0.0, 8.0)))?;
        }
    }

    let lights_v = cx.get(opts, "lights").unwrap_or(Val::undefined());
    if cx.type_of(lights_v) != "undefined" {
        let len = match cx.array_len(lights_v) {
            Some(n) => n as usize,
            None => return Err(cx.error("hw: kit.pbr lights must be an array")),
        };
        if len > 3 {
            return Err(cx.error("hw: kit.pbr lights: at most 3 additional lights (4 total with hw.kit.light)"));
        }
        let mut lights: Vec<ExtLight> = Vec::with_capacity(len);
        for i in 0..len {
            let item = match cx.get_index(lights_v, i as u32) {
                Ok(it) => it,
                Err(_) => return Err(cx.error(&format!("hw: kit.pbr lights[{i}] is not readable"))),
            };
            if cx.type_of(item) != "object" {
                return Err(cx.error(&format!("hw: kit.pbr lights[{i}] must be an object")));
            }
            let dir_v = cx.get(item, "dir").unwrap_or(Val::undefined());
            if cx.type_of(dir_v) == "undefined" {
                return Err(cx.error(&format!("hw: kit.pbr lights[{i}] dir is required")));
            }
            let dir = pbr_vec3(cx, dir_v, &format!("lights[{i}] dir"), None)?;
            if dir[0] * dir[0] + dir[1] * dir[1] + dir[2] * dir[2] < 1e-12 {
                return Err(cx.error(&format!("hw: kit.pbr lights[{i}] dir must not be the zero vector")));
            }
            let color_v = cx.get(item, "color").unwrap_or(Val::undefined());
            let color = if cx.type_of(color_v) == "undefined" {
                [1.0f32, 1.0, 1.0]
            } else {
                pbr_vec3(cx, color_v, &format!("lights[{i}] color"), Some((0.0, 8.0)))?
            };
            let intensity_v = cx.get(item, "intensity").unwrap_or(Val::undefined());
            let intensity = if cx.type_of(intensity_v) == "undefined" {
                1.0f32
            } else {
                pbr_range(cx, intensity_v, &format!("lights[{i}] intensity"), 0.0, 8.0)?
            };
            lights.push(ExtLight { dir, color, intensity });
        }
        cfg.lights = lights;
    }

    let sb_v = cx.get(opts, "sortBlend").unwrap_or(Val::undefined());
    if cx.type_of(sb_v) != "undefined" {
        match cx.type_of(sb_v) {
            "boolean" => cfg.sort_blend = sb_v.as_bool().unwrap_or(false),
            _ => return Err(cx.error("hw: kit.pbr sortBlend must be a boolean")),
        }
    }
    let ms_v = cx.get(opts, "maskShadow").unwrap_or(Val::undefined());
    if cx.type_of(ms_v) != "undefined" {
        match cx.type_of(ms_v) {
            "boolean" => cfg.mask_shadow = ms_v.as_bool().unwrap_or(false),
            _ => return Err(cx.error("hw: kit.pbr maskShadow must be a boolean")),
        }
    }

    let changed = cfg != prev;
    {
        let mut st = engine.state.lock().unwrap();
        st.pbr_cfg = cfg.clone();
        if !st.pbr_uniform_logged {
            engine.op_log.lock().unwrap().push(format!(
                "PBR9_UNIFORM bytes={} slot_align={} ualign={}",
                UNIFORM_BYTES, engine.gpu.slot_align, engine.gpu.uniform_align
            ));
            st.pbr_uniform_logged = true;
        }
        if changed {
            engine.op_log.lock().unwrap().push(format!(
                "PBR9 mode={} lights_total={} ibl={} sort_blend={} mask_shadow={}",
                if cfg.ggx { "ggx" } else { "legacy" },
                1 + cfg.lights.len(),
                cfg.ibl_intensity,
                cfg.sort_blend,
                cfg.mask_shadow
            ));
        }
    }
    let out = cx.object();
    let _ = cx.set(out, "ok", Val::bool(true));
    let _ = cx.set(out, "ggx", Val::bool(cfg.ggx));
    let _ = cx.set(out, "lights", Val::num(cfg.lights.len() as f64));
    let _ = cx.set(out, "ibl", Val::num(cfg.ibl_intensity as f64));
    let _ = cx.set(out, "sortBlend", Val::bool(cfg.sort_blend));
    let _ = cx.set(out, "maskShadow", Val::bool(cfg.mask_shadow));
    Ok(out)
}

// ---------------------------------------------------------------------------------------------
// kit.clay (S11-A): opt-in clay/toon style config. Sticky; every field is validated before the
// whole cfg is committed, so a rejected call never partially updates State.clay_cfg.
// ---------------------------------------------------------------------------------------------
fn clay_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let opts = args.get(0);
    if cx.type_of(opts) != "object" || cx.array_len(opts).is_some() {
        return Err(cx.error("hw: kit.clay expects an options object"));
    }
    let prev = engine.state.lock().unwrap().clay_cfg;
    let mut cfg = prev;

    let toon_v = cx.get(opts, "toon").unwrap_or(Val::undefined());
    let tty = cx.type_of(toon_v);
    if tty != "undefined" && tty != "null" {
        if tty == "boolean" {
            if toon_v.as_bool().unwrap_or(false) {
                cfg.toon = ToonCfg::default();
            } else {
                cfg.toon.on = false;
            }
        } else if tty == "object" && cx.array_len(toon_v).is_none() {
            cfg.toon.on = true;
            let bands_v = cx.get(toon_v, "bands").unwrap_or(Val::undefined());
            let bty = cx.type_of(bands_v);
            if bty != "undefined" && bty != "null" {
                let n = match bands_v.as_f64() {
                    Some(n) if n.is_finite() && n.fract() == 0.0 && (2.0..=8.0).contains(&n) => n as f32,
                    _ => return Err(cx.error("hw: kit.clay toon bands must be an integer within 2..=8")),
                };
                cfg.toon.bands = n;
            }
            let soft_v = cx.get(toon_v, "softness").unwrap_or(Val::undefined());
            let sty = cx.type_of(soft_v);
            if sty != "undefined" && sty != "null" {
                let n = match soft_v.as_f64() {
                    Some(n) if n.is_finite() => n as f32,
                    _ => return Err(cx.error("hw: kit.clay toon softness must be within 0..=0.5")),
                };
                if !(0.0..=0.5).contains(&n) {
                    return Err(cx.error("hw: kit.clay toon softness must be within 0..=0.5"));
                }
                cfg.toon.softness = n;
            }
        } else {
            return Err(cx.error("hw: kit.clay toon must be a boolean or object"));
        }
    }

    let clay_v = cx.get(opts, "clay").unwrap_or(Val::undefined());
    let cty = cx.type_of(clay_v);
    if cty != "undefined" && cty != "null" {
        if cty == "boolean" {
            if clay_v.as_bool().unwrap_or(false) {
                cfg.clay = MatCfg::default();
            } else {
                cfg.clay.on = false;
            }
        } else if cty == "object" && cx.array_len(clay_v).is_none() {
            cfg.clay.on = true;
            let grain_v = cx.get(clay_v, "grain").unwrap_or(Val::undefined());
            let gty = cx.type_of(grain_v);
            if gty != "undefined" && gty != "null" {
                let n = match grain_v.as_f64() {
                    Some(n) if n.is_finite() => n as f32,
                    _ => return Err(cx.error("hw: kit.clay clay grain must be within 0..=1")),
                };
                if !(0.0..=1.0).contains(&n) {
                    return Err(cx.error("hw: kit.clay clay grain must be within 0..=1"));
                }
                cfg.clay.grain = n;
            }
            let scale_v = cx.get(clay_v, "grainScale").unwrap_or(Val::undefined());
            let scty = cx.type_of(scale_v);
            if scty != "undefined" && scty != "null" {
                let n = match scale_v.as_f64() {
                    Some(n) if n.is_finite() => n as f32,
                    _ => return Err(cx.error("hw: kit.clay clay grainScale must be within 0.5..=64")),
                };
                if !(0.5..=64.0).contains(&n) {
                    return Err(cx.error("hw: kit.clay clay grainScale must be within 0.5..=64"));
                }
                cfg.clay.grain_scale = n;
            }
            let wrap_v = cx.get(clay_v, "wrap").unwrap_or(Val::undefined());
            let wty = cx.type_of(wrap_v);
            if wty != "undefined" && wty != "null" {
                let n = match wrap_v.as_f64() {
                    Some(n) if n.is_finite() => n as f32,
                    _ => return Err(cx.error("hw: kit.clay clay wrap must be within 0..=1")),
                };
                if !(0.0..=1.0).contains(&n) {
                    return Err(cx.error("hw: kit.clay clay wrap must be within 0..=1"));
                }
                cfg.clay.wrap = n;
            }
            let rim_v = cx.get(clay_v, "rim").unwrap_or(Val::undefined());
            let rty = cx.type_of(rim_v);
            if rty != "undefined" && rty != "null" {
                let n = match rim_v.as_f64() {
                    Some(n) if n.is_finite() => n as f32,
                    _ => return Err(cx.error("hw: kit.clay clay rim must be within 0..=1")),
                };
                if !(0.0..=1.0).contains(&n) {
                    return Err(cx.error("hw: kit.clay clay rim must be within 0..=1"));
                }
                cfg.clay.rim = n;
            }
        } else {
            return Err(cx.error("hw: kit.clay clay must be a boolean or object"));
        }
    }

    let changed = cfg != prev;
    {
        let mut st = engine.state.lock().unwrap();
        st.clay_cfg = cfg;
        if !st.clay_uniform_logged {
            engine.op_log.lock().unwrap().push(format!("CLAY11_UNIFORM bytes={} binding=1", CLAY_BYTES));
            st.clay_uniform_logged = true;
        }
        if changed {
            engine.op_log.lock().unwrap().push(format!(
                "CLAY11 toon={} bands={} softness={} clay={} wrap={} grain={} grainScale={} rim={}",
                if cfg.toon.on { "on" } else { "off" },
                cfg.toon.bands,
                cfg.toon.softness,
                if cfg.clay.on { "on" } else { "off" },
                cfg.clay.wrap,
                cfg.clay.grain,
                cfg.clay.grain_scale,
                cfg.clay.rim
            ));
        }
    }
    let out = cx.object();
    let _ = cx.set(out, "ok", Val::bool(true));
    let _ = cx.set(out, "toon", Val::bool(cfg.toon.on));
    let _ = cx.set(out, "bands", Val::num(cfg.toon.bands as f64));
    let _ = cx.set(out, "softness", Val::num(cfg.toon.softness as f64));
    let _ = cx.set(out, "clay", Val::bool(cfg.clay.on));
    let _ = cx.set(out, "wrap", Val::num(cfg.clay.wrap as f64));
    let _ = cx.set(out, "grain", Val::num(cfg.clay.grain as f64));
    let _ = cx.set(out, "grainScale", Val::num(cfg.clay.grain_scale as f64));
    let _ = cx.set(out, "rim", Val::num(cfg.clay.rim as f64));
    Ok(out)
}

// ---------------------------------------------------------------------------------------------
// postFX: per-canvas grading state. Setting it to FX_IDENTITY restores the single-pass path, which
// is why scenes that never call it keep byte-identical output.
// ---------------------------------------------------------------------------------------------
fn post_fx_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let id = num_at(cx, args.get(0), "postFX canvas id")? as u32;
    let opts = args.get(1);
    if cx.type_of(opts) != "object" {
        return Err(cx.error("hw: postFX expects (canvas, { vignette, brightness, contrast, saturation, exposure, tonemap, bloom, bloomThreshold })"));
    }
    let fx = [
        opt_f32(cx, opts, "vignette", 0.0)?,
        opt_f32(cx, opts, "brightness", 1.0)?,
        opt_f32(cx, opts, "contrast", 1.0)?,
        opt_f32(cx, opts, "saturation", 1.0)?,
    ];
    if !(0.0..=1.0).contains(&fx[0]) {
        return Err(cx.error("hw: postFX vignette must be within 0..=1"));
    }
    if !(0.0..=4.0).contains(&fx[1]) || !(0.0..=4.0).contains(&fx[2]) || !(0.0..=4.0).contains(&fx[3]) {
        return Err(cx.error("hw: postFX brightness/contrast/saturation must be within 0..=4"));
    }
    // S5-B fields. A present value is validated strictly (a typo must not fall back to a default);
    // absent means the legacy value, so a scene that passes only the old four keeps the 8-bit path.
    let exposure = fx_range(cx, opts, "exposure", 1.0, 0.0, 16.0)?;
    let bloom = fx_range(cx, opts, "bloom", 0.0, 0.0, 4.0)?;
    let threshold = fx_range(cx, opts, "bloomThreshold", 1.0, 0.0, 16.0)?;
    let tonemap = match cx.get(opts, "tonemap") {
        Ok(v) if cx.type_of(v) != "undefined" && cx.type_of(v) != "null" => match cx.text(v) {
            Some(t) => match Tonemap::parse(t.trim()) {
                Some(m) => m,
                None => {
                    return Err(cx.error(&format!(
                        "hw: postFX tonemap must be one of \"none\", \"reinhard\", \"aces\" (got {t:?})"
                    )))
                }
            },
            None => {
                return Err(cx.error("hw: postFX tonemap must be one of \"none\", \"reinhard\", \"aces\" (got a non-string)"));
            }
        },
        _ => Tonemap::None,
    };
    let cfg = HdrCfg { exposure, tonemap, bloom, threshold };

    // S11-C aa: integer scale 1..=4 (absent/null = 1). The internal size cap needs the canvas
    // dimensions, so it is checked under the canvas lock before anything is committed.
    let aa_v = cx.get(opts, "aa").unwrap_or(Val::undefined());
    let aaty = cx.type_of(aa_v);
    let aa: u32 = if aaty == "undefined" || aaty == "null" {
        1
    } else {
        match aa_v.as_f64() {
            Some(n) if n.is_finite() && n.fract() == 0.0 && n >= 1.0 && (n as u32) <= AA_MAX => n as u32,
            _ => return Err(cx.error("hw: postFX aa must be an integer within 1..=4")),
        }
    };

    // S11-B outline: absent/null/false = off; true = defaults; object fields override defaults.
    let outline_v = cx.get(opts, "outline").unwrap_or(Val::undefined());
    let oty = cx.type_of(outline_v);
    let outline: Option<OutlineCfg> = if oty == "undefined" || oty == "null" {
        None
    } else if oty == "boolean" {
        if outline_v.as_bool().unwrap_or(false) {
            Some(OutlineCfg::default())
        } else {
            None
        }
    } else if oty == "object" && cx.array_len(outline_v).is_none() {
        let mut oc = OutlineCfg::default();
        let wv = cx.get(outline_v, "width").unwrap_or(Val::undefined());
        let wty = cx.type_of(wv);
        if wty != "undefined" && wty != "null" {
            let n = match wv.as_f64() {
                Some(n) if n.is_finite() && n.fract() == 0.0 && n >= 1.0 && n <= 8.0 => n,
                _ => return Err(cx.error("hw: postFX outline width must be an integer within 1..=8")),
            };
            oc.width = n as u32;
        }
        let col_v = cx.get(outline_v, "color").unwrap_or(Val::undefined());
        let col_ty = cx.type_of(col_v);
        if col_ty != "undefined" && col_ty != "null" {
            if cx.array_len(col_v) != Some(3) {
                return Err(cx.error("hw: postFX outline color must be [r,g,b] within 0..=1"));
            }
            let mut col = [0.0f32; 3];
            for i in 0..3 {
                let item = match cx.get_index(col_v, i as u32) {
                    Ok(it) => it,
                    Err(_) => return Err(cx.error("hw: postFX outline color must be [r,g,b] within 0..=1")),
                };
                match item.as_f64() {
                    Some(n) if n.is_finite() && (0.0..=1.0).contains(&n) => col[i] = n as f32,
                    _ => return Err(cx.error("hw: postFX outline color must be [r,g,b] within 0..=1")),
                }
            }
            oc.color = col;
        }
        let th_v = cx.get(outline_v, "threshold").unwrap_or(Val::undefined());
        let th_ty = cx.type_of(th_v);
        if th_ty != "undefined" && th_ty != "null" {
            let n = match th_v.as_f64() {
                Some(n) if n.is_finite() => n as f32,
                _ => return Err(cx.error("hw: postFX outline threshold must be within 0.01..=1")),
            };
            if !(0.01..=1.0).contains(&n) {
                return Err(cx.error("hw: postFX outline threshold must be within 0.01..=1"));
            }
            oc.threshold = n;
        }
        Some(oc)
    } else {
        return Err(cx.error("hw: postFX outline must be a boolean or object"));
    };

    {
        let mut st = engine.state.lock().unwrap();
        let Some(cv) = st.canvases.get_mut(&id) else {
            return Err(cx.error(&format!("hw: postFX on unknown canvas {id}")));
        };
        let iw = cv.w as u64 * aa as u64;
        let ih = cv.h as u64 * aa as u64;
        if iw > AA_MAX_DIM || ih > AA_MAX_DIM {
            return Err(cx.error(&format!(
                "hw: postFX aa {aa} internal size {iw}x{ih} exceeds 8192"
            )));
        }
        cv.fx = fx;
        cv.hdr = cfg;
        cv.finish = FinishCfg { aa, outline };
    }
    let out = cx.object();
    for (k, v) in [("vignette", fx[0]), ("brightness", fx[1]), ("contrast", fx[2]), ("saturation", fx[3])] {
        let _ = cx.set(out, k, Val::num(v as f64));
    }
    let _ = cx.set(out, "exposure", Val::num(exposure as f64));
    let tonemap_val = cx.string(tonemap.name());
    let _ = cx.set(out, "tonemap", tonemap_val);
    let _ = cx.set(out, "bloom", Val::num(bloom as f64));
    let _ = cx.set(out, "bloomThreshold", Val::num(threshold as f64));
    let _ = cx.set(out, "aa", Val::num(aa as f64));
    let _ = cx.set(out, "outline", Val::bool(outline.is_some()));
    Ok(out)
}

/// An optional S5-B postFX number: absent/undefined keeps the default, anything else must be a
/// finite f32 inside lo..=hi. Same strictness the material specular fields have.
fn fx_range<'a>(
    cx: &mut HostCtx<'a>,
    obj: Val<'a>,
    name: &str,
    default: f32,
    lo: f32,
    hi: f32,
) -> Result<f32, Val<'a>> {
    let v = match cx.get(obj, name) {
        Ok(v) => v,
        Err(_) => return Ok(default),
    };
    let ty = cx.type_of(v);
    if ty == "undefined" || ty == "null" {
        return Ok(default);
    }
    let n = match v.as_f64() {
        Some(n) if n.is_finite() => n as f32,
        _ => return Err(cx.error(&format!("hw: postFX {name} must be a finite number"))),
    };
    if !(lo..=hi).contains(&n) {
        return Err(cx.error(&format!("hw: postFX {name} must be within {lo}..{hi}")));
    }
    Ok(n)
}

/// Allocate the offscreen scene texture + fx uniform + bind group the first time a canvas needs
/// them. Canvases that never leave FX_IDENTITY never pay for these.
fn ensure_fx(gpu: &Gpu, cv: &mut Canvas) {
    if cv.fx_bind.is_some() {
        return;
    }
    let tex = gpu.device.create_texture(&wgpu::TextureDescriptor {
        label: Some("fx scene"),
        size: wgpu::Extent3d { width: cv.w, height: cv.h, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
    let sampler = gpu.device.create_sampler(&wgpu::SamplerDescriptor {
        label: Some("fx"),
        mag_filter: wgpu::FilterMode::Nearest,
        min_filter: wgpu::FilterMode::Nearest,
        ..Default::default()
    });
    let ubuf = gpu.device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("fx uniform"),
        size: FX_BYTES,
        usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let bind = gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("fx"),
        layout: &gpu.bgl_post,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(&sampler) },
            wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(&view) },
            wgpu::BindGroupEntry {
                binding: 2,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: &ubuf,
                    offset: 0,
                    size: wgpu::BufferSize::new(FX_BYTES),
                }),
            },
        ],
    });
    cv.fx_tex = Some(tex);
    cv.fx_view = Some(view);
    cv.fx_ubuf = Some(ubuf);
    cv.fx_bind = Some(bind);
}

/// CPU mirror of fspost, used only to keep the analytic pixel self-check meaningful when a grading
/// is active. Same order of operations as the WGSL.
fn apply_fx(c: [f32; 4], x: u32, y: u32, w: u32, h: u32, fx: [f32; 4]) -> [f32; 4] {
    if fx == FX_IDENTITY {
        return c;
    }
    let mut rgb = [c[0] * fx[1], c[1] * fx[1], c[2] * fx[1]];
    for v in rgb.iter_mut() {
        *v = (*v - 0.5) * fx[2] + 0.5;
    }
    let lum = rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
    for v in rgb.iter_mut() {
        *v = lum + (*v - lum) * fx[3];
    }
    let ux = (x as f32 + 0.5) / w as f32 - 0.5;
    let uy = (y as f32 + 0.5) / h as f32 - 0.5;
    let d = (ux * ux + uy * uy).sqrt() * 1.41421356;
    let k = 1.0 - fx[0] * d * d;
    [(rgb[0] * k).clamp(0.0, 1.0), (rgb[1] * k).clamp(0.0, 1.0), (rgb[2] * k).clamp(0.0, 1.0), c[3]]
}

/// Allocate the S5-B offscreen resources for a canvas on its first HDR frame: the Rgba16Float
/// scene target, the HDR uniform, and (only once bloom > 0) the half-resolution bloom buffer. The
/// budget is charged exactly once per buffer; later frames reuse what is here.
fn ensure_hdr(gpu: &Gpu, cv: &mut Canvas, tex_bytes: &mut u64, want_bloom: bool) -> Result<(), String> {
    if cv.hdr_view.is_none() {
        let need = cv.w as u64 * cv.h as u64 * 8;
        if *tex_bytes + need > TEXTURE_CAP_BYTES {
            return Err(format!(
                "texture_budget_exceeded: hdr target {}x{} needs {need} bytes, job already holds {} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
                cv.w, cv.h, *tex_bytes
            ));
        }
        let tex = gpu.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("hdr scene"),
            size: wgpu::Extent3d { width: cv.w, height: cv.h, depth_or_array_layers: 1 },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: HDR_FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
            texture_binding_view_dimension: None,
        });
        let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
        // Rgba16Float must be linearly filterable for the half-res bloom upsample; Metal/wgpu 31
        // advertise it, and the pipeline creation check in smoke_scenefinish proves it at runtime.
        let samp = gpu.device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("hdr"),
            address_mode_u: wgpu::AddressMode::ClampToEdge,
            address_mode_v: wgpu::AddressMode::ClampToEdge,
            address_mode_w: wgpu::AddressMode::ClampToEdge,
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            ..Default::default()
        });
        let ubuf = gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("hdr uniform"),
            size: HDR_UNIFORM_BYTES,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        cv.hdr_tex = Some(tex);
        cv.hdr_view = Some(view);
        cv.hdr_samp = Some(samp);
        cv.hdr_ubuf = Some(ubuf);
        *tex_bytes += need;
        cv.hdr_bind = Some(hdr_bind(gpu, cv, false));
    }
    if want_bloom && cv.bloom_view.is_none() {
        let bw = cv.w.div_ceil(2).max(1);
        let bh = cv.h.div_ceil(2).max(1);
        let need = bw as u64 * bh as u64 * 8;
        if *tex_bytes + need > TEXTURE_CAP_BYTES {
            return Err(format!(
                "texture_budget_exceeded: bloom buffer {bw}x{bh} needs {need} bytes, job already holds {} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
                *tex_bytes
            ));
        }
        let tex = gpu.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("bloom"),
            size: wgpu::Extent3d { width: bw, height: bh, depth_or_array_layers: 1 },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: HDR_FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
            texture_binding_view_dimension: None,
        });
        let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
        cv.bloom_tex = Some(tex);
        cv.bloom_view = Some(view);
        *tex_bytes += need;
        // the composite now samples the real bloom buffer instead of the scene fallback, and the
        // horizontal pass gets its own group whose binding 2 is never read
        // the horizontal pass must not have its own colour target bound as a sampled resource in
        // the same pass, so its group keeps the scene view at binding 2 (never read by fsbloom)
        cv.bloom_bind = Some(hdr_bind(gpu, cv, false));
        cv.hdr_bind = Some(hdr_bind(gpu, cv, true));
    }
    // S11: a finish frame may have created bloom_view without the legacy bind groups; when the
    // canvas returns to the legacy HDR path, bind them once so the bloom pass has its group.
    if want_bloom && cv.hdr_view.is_some() && cv.bloom_view.is_some() && cv.bloom_bind.is_none() {
        cv.bloom_bind = Some(hdr_bind(gpu, cv, false));
        cv.hdr_bind = Some(hdr_bind(gpu, cv, true));
    }
    Ok(())
}

/// The HDR post bind group: sampler, scene, bloom (or the scene itself when no bloom buffer exists;
/// the shader skips the taps because bloom strength is 0) and the uniform.
fn hdr_bind(gpu: &Gpu, cv: &Canvas, bloom: bool) -> wgpu::BindGroup {
    let second = match (bloom, cv.bloom_view.as_ref()) {
        (true, Some(v)) => v,
        _ => cv.hdr_view.as_ref().unwrap(),
    };
    gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("hdr post"),
        layout: &gpu.bgl_hdr,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(cv.hdr_samp.as_ref().unwrap()) },
            wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(cv.hdr_view.as_ref().unwrap()) },
            wgpu::BindGroupEntry { binding: 2, resource: wgpu::BindingResource::TextureView(second) },
            wgpu::BindGroupEntry {
                binding: 3,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: cv.hdr_ubuf.as_ref().unwrap(),
                    offset: 0,
                    size: wgpu::BufferSize::new(HDR_UNIFORM_BYTES),
                }),
            },
        ],
    })
}

/// S11: ensure the HDR sampler, 48-byte uniform and (only when want_bloom) the half-res bloom
/// buffer for a finish frame. Unlike ensure_hdr the Rgba16Float scene target is never allocated:
/// the scene already lives in the base (or SSAA-resolved base) texture and is sampled directly.
fn ensure_hdr_finish(gpu: &Gpu, cv: &mut Canvas, tex_bytes: &mut u64, want_bloom: bool) -> Result<(), String> {
    if cv.hdr_samp.is_none() {
        let samp = gpu.device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("hdr"),
            address_mode_u: wgpu::AddressMode::ClampToEdge,
            address_mode_v: wgpu::AddressMode::ClampToEdge,
            address_mode_w: wgpu::AddressMode::ClampToEdge,
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            ..Default::default()
        });
        cv.hdr_samp = Some(samp);
    }
    if cv.hdr_ubuf.is_none() {
        let ubuf = gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("hdr uniform"),
            size: HDR_UNIFORM_BYTES,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        cv.hdr_ubuf = Some(ubuf);
    }
    if want_bloom && cv.bloom_view.is_none() {
        let bw = cv.w.div_ceil(2).max(1);
        let bh = cv.h.div_ceil(2).max(1);
        let need = bw as u64 * bh as u64 * 8;
        if *tex_bytes + need > TEXTURE_CAP_BYTES {
            return Err(format!(
                "texture_budget_exceeded: bloom buffer {bw}x{bh} needs {need} bytes, job already holds {} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
                *tex_bytes
            ));
        }
        let tex = gpu.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("bloom"),
            size: wgpu::Extent3d { width: bw, height: bh, depth_or_array_layers: 1 },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: HDR_FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
            view_formats: &[],
            texture_binding_view_dimension: None,
        });
        let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
        cv.bloom_tex = Some(tex);
        cv.bloom_view = Some(view);
        *tex_bytes += need;
    }
    Ok(())
}

/// S11 finish budget check + charge. Error format is the documented finish message.
fn finish_charge(held: &mut u64, name: &str, w: u32, h: u32, need: u64) -> Result<(), String> {
    if *held + need > TEXTURE_CAP_BYTES {
        return Err(format!(
            "texture_budget_exceeded: finish {name} {w}x{h} needs {need} bytes, job already holds {} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
            *held
        ));
    }
    *held += need;
    Ok(())
}

/// S11 finish transient texture: renderable + sampleable, one mip, one layer.
fn make_transient(
    device: &wgpu::Device,
    label: &str,
    w: u32,
    h: u32,
    format: wgpu::TextureFormat,
) -> (wgpu::Texture, wgpu::TextureView) {
    let tex = device.create_texture(&wgpu::TextureDescriptor {
        label: Some(label),
        size: wgpu::Extent3d { width: w, height: h, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
    (tex, view)
}

fn resolve_ubuf(device: &wgpu::Device, queue: &wgpu::Queue, ss: u32) -> wgpu::Buffer {
    let ubuf = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("resolve uniform"),
        size: RESOLVE_UNIFORM_BYTES,
        usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    let bytes: Vec<u8> = [ss as f32, 0.0f32, 0.0, 0.0].iter().flat_map(|f| f.to_le_bytes()).collect();
    queue.write_buffer(&ubuf, 0, &bytes);
    ubuf
}

fn resolve_bind(gpu: &Gpu, src: &wgpu::TextureView, ubuf: &wgpu::Buffer) -> wgpu::BindGroup {
    gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("resolve"),
        layout: &gpu.bgl_resolve,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::TextureView(src) },
            wgpu::BindGroupEntry {
                binding: 1,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: ubuf,
                    offset: 0,
                    size: wgpu::BufferSize::new(RESOLVE_UNIFORM_BYTES),
                }),
            },
        ],
    })
}

fn resolve_depth_bind(gpu: &Gpu, src: &wgpu::TextureView, ubuf: &wgpu::Buffer) -> wgpu::BindGroup {
    gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("depth resolve"),
        layout: &gpu.bgl_dresolve,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::TextureView(src) },
            wgpu::BindGroupEntry {
                binding: 1,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: ubuf,
                    offset: 0,
                    size: wgpu::BufferSize::new(RESOLVE_UNIFORM_BYTES),
                }),
            },
        ],
    })
}

fn outline_bind(gpu: &Gpu, color: &wgpu::TextureView, depth: &wgpu::TextureView, ubuf: &wgpu::Buffer) -> wgpu::BindGroup {
    gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("outline"),
        layout: &gpu.bgl_outline,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::TextureView(color) },
            wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(depth) },
            wgpu::BindGroupEntry {
                binding: 2,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: ubuf,
                    offset: 0,
                    size: wgpu::BufferSize::new(OUTLINE_UNIFORM_BYTES),
                }),
            },
        ],
    })
}

/// S11 HDR post bind group with an explicit scene/second view (finish frames sample base_view or
/// bloom_view directly instead of cv.hdr_view).
fn hdr_bind_finish(
    gpu: &Gpu,
    samp: &wgpu::Sampler,
    scene: &wgpu::TextureView,
    second: &wgpu::TextureView,
    ubuf: &wgpu::Buffer,
) -> wgpu::BindGroup {
    gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("hdr post finish"),
        layout: &gpu.bgl_hdr,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(samp) },
            wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(scene) },
            wgpu::BindGroupEntry { binding: 2, resource: wgpu::BindingResource::TextureView(second) },
            wgpu::BindGroupEntry {
                binding: 3,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: ubuf,
                    offset: 0,
                    size: wgpu::BufferSize::new(HDR_UNIFORM_BYTES),
                }),
            },
        ],
    })
}

/// S11 legacy FX bind group with an explicit scene view (finish frames sample base_view).
fn fx_bind_finish(gpu: &Gpu, src: &wgpu::TextureView, ubuf: &wgpu::Buffer) -> wgpu::BindGroup {
    gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("fx finish"),
        layout: &gpu.bgl_post,
        entries: &[
            wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(&gpu.finish_sampler) },
            wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(src) },
            wgpu::BindGroupEntry {
                binding: 2,
                resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                    buffer: ubuf,
                    offset: 0,
                    size: wgpu::BufferSize::new(FX_BYTES),
                }),
            },
        ],
    })
}

/// CPU mirror of fspost_hdr with bloom off, in the same operation order, so the pixel self-check
/// still pins the centre/corner when exposure and/or tonemapping is on. Bloom frames cannot be
/// mirrored analytically (neighbouring texels feed each pixel), so do_render waives those.
fn apply_hdr_fx(c: [f32; 4], fx: [f32; 4], cfg: HdrCfg, x: u32, y: u32, w: u32, h: u32) -> [f32; 4] {
    let e = cfg.exposure;
    let mut rgb = [c[0] * e, c[1] * e, c[2] * e];
    for v in rgb.iter_mut() {
        let x0 = v.max(0.0);
        *v = match cfg.tonemap {
            Tonemap::None => x0,
            Tonemap::Reinhard => x0 / (1.0 + x0),
            Tonemap::Aces => {
                ((x0 * (2.51 * x0 + 0.03)) / (x0 * (2.43 * x0 + 0.59) + 0.14)).clamp(0.0, 1.0)
            }
        };
    }
    for v in rgb.iter_mut() {
        *v *= fx[1];
    }
    for v in rgb.iter_mut() {
        *v = (*v - 0.5) * fx[2] + 0.5;
    }
    let lum = rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
    for v in rgb.iter_mut() {
        *v = lum + (*v - lum) * fx[3];
    }
    let ux = (x as f32 + 0.5) / w as f32 - 0.5;
    let uy = (y as f32 + 0.5) / h as f32 - 0.5;
    let d = (ux * ux + uy * uy).sqrt() * 1.41421356;
    let k = 1.0 - fx[0] * d * d;
    [(rgb[0] * k).clamp(0.0, 1.0), (rgb[1] * k).clamp(0.0, 1.0), (rgb[2] * k).clamp(0.0, 1.0), c[3]]
}

// ---------------------------------------------------------------------------------------------
// rendering
// ---------------------------------------------------------------------------------------------
struct FrameReport {
    t: u32,
    path: String,
    bytes: u64,
    ok: bool,
    corner: [u8; 4],
    center: [u8; 4],
    expected: [u8; 4],
}

struct Hit {
    t: f32,
    n_local: V3,
    /// true when the hit sits far enough inside a face that the pixel is unambiguous
    interior: bool,
}

fn ray_cube(o: V3, d: V3) -> Option<Hit> {
    let half = 0.5f32;
    let mut tmin = f32::NEG_INFINITY;
    let mut tmax = f32::INFINITY;
    let mut axis = 0usize;
    let mut sign = 1.0f32;
    for i in 0..3 {
        if d[i].abs() < 1e-8 {
            if o[i].abs() > half {
                return None;
            }
            continue;
        }
        let inv = 1.0 / d[i];
        let ta = (-half - o[i]) * inv;
        let tb = (half - o[i]) * inv;
        let (tn, tf, s) = if ta < tb { (ta, tb, -1.0) } else { (tb, ta, 1.0) };
        if tn > tmin {
            tmin = tn;
            axis = i;
            sign = s;
        }
        if tf < tmax {
            tmax = tf;
        }
    }
    if tmin < 0.0 || tmax < tmin {
        return None;
    }
    let mut p = v_add(o, v_scale(d, tmin));
    p[axis] = sign * half;
    let other: Vec<usize> = (0..3).filter(|i| *i != axis).collect();
    let interior = p[other[0]].abs() < half * 0.97 && p[other[1]].abs() < half * 0.97;
    let mut n = [0.0f32; 3];
    n[axis] = sign;
    Some(Hit { t: tmin, n_local: n, interior })
}

fn ray_plane(o: V3, d: V3) -> Option<Hit> {
    if d[1].abs() < 1e-8 {
        return None;
    }
    let t = -o[1] / d[1];
    if t < 0.0 {
        return None;
    }
    let x = o[0] + t * d[0];
    let z = o[2] + t * d[2];
    if x.abs() > 0.5 || z.abs() > 0.5 {
        return None;
    }
    let interior = x.abs() < 0.5 * 0.97 && z.abs() < 0.5 * 0.97;
    Some(Hit { t, n_local: [0.0, 1.0, 0.0], interior })
}

/// Nearest triangle hit along [o, d) in mesh-local space. The normal is the barycentric blend of the
/// vertex normals — what the rasteriser interpolates at that same surface point — so a triangle
/// interior reports the same shading the shader will produce.
fn ray_mesh(tris: &[Tri3], o: V3, d: V3) -> Option<Hit> {
    let mut best: Option<(f32, [f32; 3], f32)> = None;
    for tr in tris {
        let e1 = v_sub(tr.p[1], tr.p[0]);
        let e2 = v_sub(tr.p[2], tr.p[0]);
        let pv = v_cross(d, e2);
        let det = v_dot(e1, pv);
        if det.abs() < 1e-12 {
            continue;
        }
        let inv = 1.0 / det;
        let tv = v_sub(o, tr.p[0]);
        let u = v_dot(tv, pv) * inv;
        if !(0.0..=1.0).contains(&u) {
            continue;
        }
        let qv = v_cross(tv, e1);
        let v = v_dot(d, qv) * inv;
        if v < 0.0 || u + v > 1.0 {
            continue;
        }
        let t = v_dot(e2, qv) * inv;
        if t <= 0.0 {
            continue;
        }
        if let Some((bt, _, _)) = best {
            if t >= bt {
                continue;
            }
        }
        let w = 1.0 - u - v;
        let blended = v_add(v_add(v_scale(tr.n[0], w), v_scale(tr.n[1], u)), v_scale(tr.n[2], v));
        let n = if v_dot(blended, blended) < 1e-12 {
            v_norm(v_cross(e1, e2))
        } else {
            v_norm(blended)
        };
        best = Some((t, n, u.min(v).min(w)));
    }
    best.map(|(t, n_local, margin)| Hit { t, n_local, interior: margin > 0.02 })
}

/// The colour a pixel must have, computed analytically from the same draws the GPU is about to
/// run: nearest surface along a camera ray, lambert shading identical to fs3.
/// `pixel` is Some((ndc_x, ndc_y)) for a general pixel ray built from the camera basis, or None
/// for the centre ray along the camera forward axis (keeps the historical centre expectations).
/// Returns (colour, interior, sampled, hit) where hit says whether any draw was intersected.
fn expected_center(
    draws: &[Draw3],
    meshes: &BTreeMap<u32, Mesh>,
    cameras: &BTreeMap<u32, Camera>,
    clear: [f32; 4],
    light: &Light,
    pixel: Option<(f32, f32)>,
) -> ([f32; 4], bool, bool, bool) {
    let l = v_norm(light.dir);
    // (distance along the ray, colour, face interior, texture sampled)
    let mut best: Option<(f32, [f32; 4], bool, bool)> = None;
    for d in draws {
        let mesh = meshes.get(&d.mesh);
        let cam = cameras.get(&d.camera);
        let (Some(mesh), Some(cam)) = (mesh, cam) else { continue };
        let s = d.scale * mesh.size;
        if s <= 0.0 {
            continue;
        }
        let r = rot_basis(d.rot);
        let dir = match pixel {
            None => cam.fwd,
            Some((nx, ny)) => v_norm(v_add(
                v_add(
                    v_scale(cam.right, nx * cam.aspect * cam.tan_half_fov),
                    v_scale(cam.up, ny * cam.tan_half_fov),
                ),
                cam.fwd,
            )),
        };
        let o_l = v_scale(rot_apply_t(&r, v_sub(cam.eye, d.pos)), 1.0 / s);
        let d_l = v_scale(rot_apply_t(&r, dir), 1.0 / s);
        let hit = match mesh.shape {
            Shape::Cube => ray_cube(o_l, d_l),
            Shape::Plane => ray_plane(o_l, d_l),
            Shape::Gltf => ray_mesh(&mesh.tris, o_l, d_l),
        };
        let Some(hit) = hit else { continue };
        let hit_local = v_add(o_l, v_scale(d_l, hit.t));
        let hit_world = v_add(d.pos, v_scale(rot_apply(&r, hit_local), s));
        let along = v_dot(v_sub(hit_world, cam.eye), dir);
        if along <= 0.0 {
            continue;
        }
        let take = match best {
            Some((t0, _, _, _)) => along < t0,
            None => true,
        };
        if !take {
            continue;
        }
        let n_world = v_norm(rot_apply(&r, hit.n_local));
        let base = d.color.or_else(|| mesh.material.map(|m| m.color)).unwrap_or([1.0, 1.0, 1.0, 1.0]);
        let emissive = d.color.and(Some(0.0)).or_else(|| mesh.material.map(|m| m.emissive)).unwrap_or(0.0);
        let lambert = v_dot(n_world, l).max(0.0);
        let k = light.ambient + (1.0 - light.ambient) * lambert * light.intensity + emissive;
        // a textured draw samples a filter PNG, which this analytic trace cannot reproduce, so the
        // self-check falls back to coverage for that surface instead of an exact colour
        let sampled = mesh.tex.is_some() || mesh.pbr.is_some();
        // the same Blinn-Phong term fs3 adds when specular > 0: H = normalize(L + V), V from the
        // surface to the camera eye. Skipped entirely at specular 0 so the old colour is untouched.
        let (specular, shininess) = mesh.material.map(|m| (m.specular, m.shininess)).unwrap_or((0.0, 32.0));
        let mut spec = [0.0f32; 3];
        if specular > 0.0 {
            let v = v_norm(v_sub(cam.eye, hit_world));
            let h = v_add(l, v);
            if v_dot(h, h) > 1e-12 {
                let sd = v_dot(n_world, v_norm(h)).max(0.0);
                let term = (1.0 - light.ambient) * specular * sd.powf(shininess) * light.intensity;
                for i in 0..3 {
                    spec[i] = light.rgb[i] * term;
                }
            }
        }
        best = Some((
            along,
            [
                base[0] * light.rgb[0] * k + spec[0],
                base[1] * light.rgb[1] * k + spec[1],
                base[2] * light.rgb[2] * k + spec[2],
                1.0,
            ],
            hit.interior,
            sampled,
        ));
    }
    match best {
        Some((_, c, interior, sampled)) => (c, interior, sampled, true),
        None => (clear, true, false, false),
    }
}

fn do_render(engine: &Engine, id: u32, pattern: &str) -> Result<FrameReport, String> {
    let mut st = engine.state.lock().unwrap();
    let t = st.frame_no;
    let State { canvases, meshes, cameras, light, textures, tex_bytes, shadow, shadow_logged, shadow_waived, pbr_cfg, clay_cfg, .. } =
        &mut *st;
    let light = *light;
    let pbr_cfg = pbr_cfg.clone();
    let clay_cfg = *clay_cfg;
    let Some(cv) = canvases.get_mut(&id) else {
        return Err(format!("renderFramePng on unknown canvas {id}"));
    };
    let (w, h, padded) = (cv.w, cv.h, cv.padded);

    // ---- postFX gate: a canvas still at FX_IDENTITY takes the original single-pass path ----
    let fx = cv.fx;
    let use_fx = fx != FX_IDENTITY;
    // ---- S5-B gate: exposure/tonemap/bloom all at their legacy values keeps the 8-bit path. ----
    // Anything else renders the scene into an Rgba16Float target and composites back through
    // fspost_hdr (bloom -> exposure -> tonemap -> grade), so the >1 range is preserved until then.
    // The composite already applies the legacy grade, so the 8-bit fx tex/pass is skipped in HDR.
    let hdr = cv.hdr;
    let hdr_on = hdr.hdr();
    let clay_active = clay_cfg.style_on();
    let finish = cv.finish;
    let finish_on = finish.on();
    if use_fx && !hdr_on && !finish_on {
        ensure_fx(&engine.gpu, cv);
    }
    let bloom_on = hdr_on && hdr.bloom > 0.0;
    if hdr_on {
        if !finish_on {
            if let Err(e) = ensure_hdr(&engine.gpu, cv, tex_bytes, bloom_on) {
                return Err(e);
            }
        }
        if cv.hdr_logged != Some(hdr) {
            engine.op_log.lock().unwrap().push(format!(
                "POSTFX_HDR format=Rgba16Float tonemap={} exposure={} bloom={} threshold={}",
                hdr.tonemap.name(),
                hdr.exposure,
                hdr.bloom,
                hdr.threshold
            ));
            cv.hdr_logged = Some(hdr);
        }
        if bloom_on && !cv.hdr_waived {
            engine.op_log.lock().unwrap().push(format!(
                "POSTFX_HDR_WAIVER bloom={} bloomThreshold={} analytic pixel self-check waived for this frame (bloom taps read neighbouring texels); centre/corner are reference values, smoke_scenefinish asserts the pixels",
                hdr.bloom, hdr.threshold
            ));
            cv.hdr_waived = true;
        }
    }
    // ---- S11 finish log + waivers (once per canvas) ----
    if finish_on {
        if cv.finish_logged != Some(finish) {
            let (ow, ot, ocol) = match finish.outline {
                Some(o) => (o.width, o.threshold, o.color),
                None => (0u32, 0.0f32, [0.0f32; 3]),
            };
            engine.op_log.lock().unwrap().push(format!(
                "FINISH11 aa={} outline={} width={} threshold={} color={},{},{}",
                finish.aa,
                if finish.outline.is_some() { "on" } else { "off" },
                ow, ot, ocol[0], ocol[1], ocol[2]
            ));
            cv.finish_logged = Some(finish);
        }
    } else {
        cv.finish_logged = None;
    }
    if clay_active && !cv.clay_waived {
        engine.op_log.lock().unwrap().push(
            "CLAY11_WAIVER clay/toon shading active; analytic pixel self-check waived; smoke_stage11 asserts the pixels"
                .to_string(),
        );
        cv.clay_waived = true;
    }
    if finish_on && !cv.finish_waived {
        engine.op_log.lock().unwrap().push(
            "FINISH11_WAIVER finish passes active (aa or outline); analytic pixel self-check waived; smoke_stage11 asserts the pixels"
                .to_string(),
        );
        cv.finish_waived = true;
    }
    let fmt = if hdr_on { HDR_FORMAT } else { wgpu::TextureFormat::Rgba8Unorm };
    let bpp: u64 = if hdr_on { 8 } else { 4 };
    let mut ss_tex: Option<(wgpu::Texture, u64)> = None;
    let mut ss_depth: Option<(wgpu::Texture, u64)> = None;
    let mut ss_view: Option<wgpu::TextureView> = None;
    let mut ss_dview: Option<wgpu::TextureView> = None;
    let mut base_tex: Option<(wgpu::Texture, u64)> = None;
    let mut base_view: Option<wgpu::TextureView> = None;
    let mut depth_lin_tex: Option<(wgpu::Texture, u64)> = None;
    let mut depth_lin_view: Option<wgpu::TextureView> = None;
    let mut graded_tex: Option<(wgpu::Texture, u64)> = None;
    let mut graded_view: Option<wgpu::TextureView> = None;
    let target_view;
    let scene_depth_view;
    if finish_on {
        if finish.aa > 1 {
            let wi = w * finish.aa;
            let hi = h * finish.aa;
            let cneed = wi as u64 * hi as u64 * bpp;
            let dneed = wi as u64 * hi as u64 * 4;
            let lneed = w as u64 * h as u64 * 4;
            let mut held = *tex_bytes;
            finish_charge(&mut held, "aa color", wi, hi, cneed)?;
            finish_charge(&mut held, "aa depth", wi, hi, dneed)?;
            if finish.outline.is_some() {
                finish_charge(&mut held, "depth_lin", w, h, lneed)?;
            }
            let (ct, cvw) = make_transient(&engine.gpu.device, "aa color", wi, hi, fmt);
            let (dt, dvw) = make_transient(&engine.gpu.device, "aa depth", wi, hi, DEPTH_FORMAT);
            *tex_bytes = held;
            ss_tex = Some((ct, cneed));
            ss_depth = Some((dt, dneed));
            ss_view = Some(cvw.clone());
            ss_dview = Some(dvw.clone());
            target_view = cvw;
            scene_depth_view = dvw;
            if finish.outline.is_some() {
                let (lt, lvw) = make_transient(&engine.gpu.device, "depth_lin", w, h, wgpu::TextureFormat::R32Float);
                depth_lin_tex = Some((lt, lneed));
                depth_lin_view = Some(lvw);
            }
        } else {
            // aa == 1 with outline: scene renders into base at output size, depth stays cv.depth
            let cneed = w as u64 * h as u64 * bpp;
            let lneed = w as u64 * h as u64 * 4;
            let mut held = *tex_bytes;
            finish_charge(&mut held, "base", w, h, cneed)?;
            finish_charge(&mut held, "depth_lin", w, h, lneed)?;
            let (bt, bvw) = make_transient(&engine.gpu.device, "base", w, h, fmt);
            let (lt, lvw) = make_transient(&engine.gpu.device, "depth_lin", w, h, wgpu::TextureFormat::R32Float);
            *tex_bytes = held;
            base_tex = Some((bt, cneed));
            base_view = Some(bvw.clone());
            depth_lin_tex = Some((lt, lneed));
            depth_lin_view = Some(lvw);
            target_view = bvw;
            scene_depth_view = cv.depth_view.clone();
        }
    } else {
        target_view = if hdr_on {
            cv.hdr_view.clone().unwrap()
        } else if use_fx {
            cv.fx_view.clone().unwrap()
        } else {
            cv.view.clone()
        };
        scene_depth_view = cv.depth_view.clone();
    }

    // ---- 2D vertices (stage2 path) ----
    let mut vertices: Vec<u8> = Vec::new();
    for tri in &cv.tris {
        for i in 0..3 {
            let p = ndc(tri.verts[i * 2], tri.verts[i * 2 + 1], w, h);
            for f in [p[0], p[1], tri.color[0], tri.color[1], tri.color[2], tri.color[3]] {
                vertices.extend_from_slice(&f.to_le_bytes());
            }
        }
    }
    let vertex_count = (cv.tris.len() * 3) as u32;
    let need = vertices.len().max(24) as u64;
    if cv.vbuf.is_none() || cv.vbuf_size < need {
        if let Some(old) = cv.vbuf.take() {
            old.destroy();
        }
        cv.vbuf = Some(engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("vertices"),
            size: need,
            usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        }));
        cv.vbuf_size = need;
    }
    let vbuf = cv.vbuf.as_ref().unwrap();
    if !vertices.is_empty() {
        engine.gpu.queue.write_buffer(vbuf, 0, &vertices);
    }

    // ---- 3D kit draws: one uniform slot per draw, dynamic offset selects it ----
    let draws: Vec<Draw3> = cv.draws.clone();
    // S7-C: any PBR MASK/BLEND draw in this frame waives the analytic centre check (still logs
    // corner); the waiver is recorded once per canvas, the exact pixels are checked by smoke_gltf7.
    let pbr_alpha = draws.iter().any(|d| {
        meshes
            .get(&d.mesh)
            .and_then(|m| m.pbr.as_ref())
            .map(|p| p.alpha_mode > 0.5)
            .unwrap_or(false)
    });
    if pbr_alpha && !cv.pbr_alpha_waived {
        engine.op_log.lock().unwrap().push(
            "PBR_ALPHA_WAIVER analytic centre+corner self-check relaxed on PBR alpha (MASK/BLEND) frames; smoke_gltf7 asserts the masked/blended pixels"
                .to_string(),
        );
        cv.pbr_alpha_waived = true;
    }
    let slot = engine.gpu.slot_align as u64;
    // ---- S5-C: shadow on/off for this frame and the light's orthographic view-projection, sized
    // from every kit draw's world AABB. Computed before the uniform write so each draw's U carries it.
    let shadow_on = light.shadow.on && !draws.is_empty();
    let mut light_vp: M4 = [0.0f32; 16];
    if shadow_on {
        if let Some((c, r)) = world_bounds(&draws, meshes) {
            light_vp = light_view_proj(light.dir, c, r);
        }
    }
    if !draws.is_empty() {
        let want = slot * draws.len() as u64;
        if cv.ubuf.is_none() || (cv.ubuf_slots as u64) < want {
            if let Some(old) = cv.ubuf.take() {
                old.destroy();
            }
            cv.ubuf = Some(engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("kit uniforms"),
                size: want,
                usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            }));
            cv.ubuf_slots = want as u32;
            cv.ubind = Some(engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
                label: Some("kit uniforms"),
                layout: &engine.gpu.bgl3,
                entries: &[
                    wgpu::BindGroupEntry {
                        binding: 0,
                        resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                            buffer: cv.ubuf.as_ref().unwrap(),
                            offset: 0,
                            size: wgpu::BufferSize::new(UNIFORM_BYTES),
                        }),
                    },
                    wgpu::BindGroupEntry {
                        binding: 1,
                        resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                            buffer: &engine.clay_ubuf,
                            offset: 0,
                            size: wgpu::BufferSize::new(CLAY_BYTES),
                        }),
                    },
                ],
            }));
        }
        let ubuf = cv.ubuf.as_ref().unwrap();
        for (i, d) in draws.iter().enumerate() {
            let Some(mesh) = meshes.get(&d.mesh) else { continue };
            let Some(cam) = cameras.get(&d.camera) else { continue };
            let s = d.scale * mesh.size;
            let model = m4_model(d.pos, d.rot, s);
            let mvp = m4_mul(&cam.vp, &model);
            let base = d.color.or_else(|| mesh.material.map(|m| m.color)).unwrap_or([1.0, 1.0, 1.0, 1.0]);
            let emissive = d.color.and(Some(0.0)).or_else(|| mesh.material.map(|m| m.emissive)).unwrap_or(0.0);
            let mut bytes = Vec::with_capacity(UNIFORM_BYTES as usize);
            for f in m4_cols(&mvp).iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            for f in m4_cols(&model).iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            for f in [light.dir[0], light.dir[1], light.dir[2], light.ambient].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            for f in [light.rgb[0], light.rgb[1], light.rgb[2], light.intensity].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            for f in [base[0], base[1], base[2], emissive].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            // eye feeds the Blinn-Phong half vector; a draw colour override only replaces base /
            // emissive, so specular/shininess always come from the material (0 = spec off).
            for f in [cam.eye[0], cam.eye[1], cam.eye[2], 0.0].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            let (specular, shininess) = mesh.material.map(|m| (m.specular, m.shininess)).unwrap_or((0.0, 32.0));
            for f in [specular, shininess, 0.0, 0.0].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            // S5-C tail: the light-space matrix and [enabled, strength, bias, 0]. A frame with
            // shadows off writes an identity-free zero matrix and enabled = 0, and the shadow-less
            // entries never read either field.
            for f in m4_cols(&light_vp).iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            let enabled = if shadow_on { 1.0f32 } else { 0.0 };
            for f in [enabled, light.shadow.strength, light.shadow.bias, 0.0].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            // S7-C tail: pbr0/pbr1/pbr2 (48 bytes). Legacy meshes write zeros; only the PBR entry
            // points read this tail, so the legacy pipeline arithmetic is untouched.
            if let Some(pbr) = mesh.pbr.as_ref() {
                for f in [pbr.metallic, pbr.roughness, pbr.occlusion_strength, pbr.alpha_cutoff].iter() {
                    bytes.extend_from_slice(&f.to_le_bytes());
                }
                for f in [pbr.emissive[0], pbr.emissive[1], pbr.emissive[2], pbr.normal_scale].iter() {
                    bytes.extend_from_slice(&f.to_le_bytes());
                }
                for f in [pbr.alpha_mode, pbr.base_alpha, 0.0, 0.0].iter() {
                    bytes.extend_from_slice(&f.to_le_bytes());
                }
            } else {
                for _ in 0..12 {
                    bytes.extend_from_slice(&0.0f32.to_le_bytes());
                }
            }
            // S9-A2 tail: 9 vec4 (144 bytes). Only GGX-on PBR meshes carry values; legacy/off and
            // non-PBR draws write zeros so every older path keeps its exact arithmetic.
            if pbr_cfg.ggx && mesh.pbr.is_some() {
                for f in [1.0f32, pbr_cfg.ibl_intensity, (1 + pbr_cfg.lights.len()) as f32, 0.0].iter() {
                    bytes.extend_from_slice(&f.to_le_bytes());
                }
                for f in [pbr_cfg.ibl_sky[0], pbr_cfg.ibl_sky[1], pbr_cfg.ibl_sky[2], 0.0].iter() {
                    bytes.extend_from_slice(&f.to_le_bytes());
                }
                for f in [pbr_cfg.ibl_ground[0], pbr_cfg.ibl_ground[1], pbr_cfg.ibl_ground[2], 0.0].iter() {
                    bytes.extend_from_slice(&f.to_le_bytes());
                }
                for j in 0..3 {
                    match pbr_cfg.lights.get(j) {
                        Some(l) => {
                            for f in [l.dir[0], l.dir[1], l.dir[2], 0.0].iter() {
                                bytes.extend_from_slice(&f.to_le_bytes());
                            }
                            for f in [l.color[0], l.color[1], l.color[2], l.intensity].iter() {
                                bytes.extend_from_slice(&f.to_le_bytes());
                            }
                        }
                        None => {
                            for _ in 0..8 {
                                bytes.extend_from_slice(&0.0f32.to_le_bytes());
                            }
                        }
                    }
                }
            } else {
                for _ in 0..36 {
                    bytes.extend_from_slice(&0.0f32.to_le_bytes());
                }
            }
            engine.gpu.queue.write_buffer(ubuf, i as u64 * slot, &bytes);
        }
    }

    // ---- S5-C shadows: the light looks at this frame's geometry from the light side, and the depth
    // pass fills a 1024x1024 Depth32Float map before the colour pass. The map is allocated (and
    // charged to the texture budget) once per job, only on a frame that actually runs the depth
    // pass (shadow on AND at least one kit draw) — a draw-less 2D frame never pays for it. ----
    if shadow_on {
        if shadow.is_none() {
            if *tex_bytes + SHADOW_BYTES > TEXTURE_CAP_BYTES {
                return Err(format!(
                    "texture_budget_exceeded: shadow map {SHADOW_SIZE}x{SHADOW_SIZE} needs {SHADOW_BYTES} bytes, job already holds {} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
                    *tex_bytes
                ));
            }
            let tex = engine.gpu.device.create_texture(&wgpu::TextureDescriptor {
                label: Some("shadow map"),
                size: wgpu::Extent3d { width: SHADOW_SIZE, height: SHADOW_SIZE, depth_or_array_layers: 1 },
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: DEPTH_FORMAT,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
                view_formats: &[],
                texture_binding_view_dimension: None,
            });
            let view = tex.create_view(&wgpu::TextureViewDescriptor::default());
            let sampler = engine.gpu.device.create_sampler(&wgpu::SamplerDescriptor {
                label: Some("shadow"),
                address_mode_u: wgpu::AddressMode::ClampToEdge,
                address_mode_v: wgpu::AddressMode::ClampToEdge,
                address_mode_w: wgpu::AddressMode::ClampToEdge,
                mag_filter: wgpu::FilterMode::Linear,
                min_filter: wgpu::FilterMode::Linear,
                compare: Some(wgpu::CompareFunction::LessEqual),
                ..Default::default()
            });
            let bind = engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
                label: Some("shadow map"),
                layout: &engine.gpu.bgl_shadow,
                entries: &[
                    wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(&sampler) },
                    wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(&view) },
                ],
            });
            *tex_bytes += SHADOW_BYTES;
            *shadow = Some(ShadowMap { _tex: tex, view, sampler, bind });
        }
        // one line per settings change (or the first activation), never one per frame
        if *shadow_logged != Some((light.shadow.strength, light.shadow.bias)) {
            engine.op_log.lock().unwrap().push(format!(
                "SHADOW map={}x{} format=Depth32Float bytes={} strength={} bias={}",
                SHADOW_SIZE, SHADOW_SIZE, SHADOW_BYTES, light.shadow.strength, light.shadow.bias
            ));
            *shadow_logged = Some((light.shadow.strength, light.shadow.bias));
        }
    }
    if shadow_on {
        // the analytic centre/corner check cannot know the shadowed colour, so the shadow frames
        // relax it to coverage; that waiver is recorded once, not per frame
        if !*shadow_waived {
            engine.op_log.lock().unwrap().push(
                "SHADOW_WAIVER analytic centre self-check relaxed to coverage on shadow frames; smoke_scenefinish asserts the shadowed and lit floor pixels"
                    .to_string(),
            );
            *shadow_waived = true;
        }
        // per-draw light-space MVP in the same U slot layout (only the mvp field is read)
        let want = slot * draws.len() as u64;
        if cv.shadow_ubuf.is_none() || (cv.shadow_slots as u64) < want {
            if let Some(old) = cv.shadow_ubuf.take() {
                old.destroy();
            }
            cv.shadow_ubuf = Some(engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("shadow uniforms"),
                size: want,
                usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            }));
            cv.shadow_slots = want as u32;
            cv.shadow_ubind = Some(engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
                label: Some("shadow uniforms"),
                layout: &engine.gpu.bgl3,
                entries: &[
                    wgpu::BindGroupEntry {
                        binding: 0,
                        resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                            buffer: cv.shadow_ubuf.as_ref().unwrap(),
                            offset: 0,
                            size: wgpu::BufferSize::new(UNIFORM_BYTES),
                        }),
                    },
                    wgpu::BindGroupEntry {
                        binding: 1,
                        resource: wgpu::BindingResource::Buffer(wgpu::BufferBinding {
                            buffer: &engine.clay_ubuf,
                            offset: 0,
                            size: wgpu::BufferSize::new(CLAY_BYTES),
                        }),
                    },
                ],
            }));
        }
        let subuf = cv.shadow_ubuf.as_ref().unwrap();
        for (i, d) in draws.iter().enumerate() {
            let Some(mesh) = meshes.get(&d.mesh) else { continue };
            let model = m4_model(d.pos, d.rot, d.scale * mesh.size);
            let lvpm = m4_mul(&light_vp, &model);
            let mut bytes = vec![0u8; UNIFORM_BYTES as usize];
            for (k, f) in m4_cols(&lvpm).iter().enumerate() {
                bytes[k * 4..k * 4 + 4].copy_from_slice(&f.to_le_bytes());
            }
            // S9-A4: mask caster reads pbr0.w (alpha_cutoff @300), pbr2.x (alpha_mode @320) and
            // pbr2.y (base_alpha @324). Legacy-only draws keep zeros; existing shadow pixels are
            // unchanged because pipeline_shadow only reads mvp.
            if let Some(pbr) = mesh.pbr.as_ref() {
                bytes[300..304].copy_from_slice(&pbr.alpha_cutoff.to_le_bytes());
                bytes[320..324].copy_from_slice(&pbr.alpha_mode.to_le_bytes());
                bytes[324..328].copy_from_slice(&pbr.base_alpha.to_le_bytes());
            }
            engine.gpu.queue.write_buffer(subuf, i as u64 * slot, &bytes);
        }
    }
    // ---- S11: per-frame clay/toon uniform (32 bytes, group 0 binding 1) ----
    {
        let bytes: Vec<u8> = clay_cfg.uniform().iter().flat_map(|f| f.to_le_bytes()).collect();
        engine.gpu.queue.write_buffer(&engine.clay_ubuf, 0, &bytes);
    }
    let mut encoder = engine.gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("frame") });
    // ---- S5-C: the depth-only light pass, same encoder, before the colour pass. Every draw of the
    // canvas is rendered (textured, detail and untextured alike) so the map holds the whole scene. ----
    if shadow_on {
        if let (Some(map), Some(bind)) = (shadow.as_ref(), cv.shadow_ubind.as_ref()) {
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("shadow"),
                color_attachments: &[],
                depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment {
                    view: &map.view,
                    depth_ops: Some(wgpu::Operations { load: wgpu::LoadOp::Clear(1.0), store: wgpu::StoreOp::Store }),
                    stencil_ops: None,
                }),
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(&engine.gpu.pipeline_shadow);
            let mut cur_mask = false;
            for (i, d) in draws.iter().enumerate() {
                let Some(mesh) = meshes.get(&d.mesh) else { continue };
                // S9-A4: BLEND (>1.5) never writes the shadow depth map. With maskShadow on, a
                // MASK (~1) mesh with uvs takes the cutout caster; OPAQUE/legacy keep pipeline_shadow.
                let mut use_mask = false;
                if let Some(pbr) = mesh.pbr.as_ref() {
                    if pbr.alpha_mode > 1.5 {
                        continue;
                    }
                    let is_mask = (pbr.alpha_mode - 1.0).abs() < 0.5;
                    use_mask = pbr_cfg.mask_shadow && is_mask && mesh.uvbuf.is_some();
                    if !use_mask && pbr.alpha_mode > 0.5 {
                        continue;
                    }
                }
                if use_mask {
                    if !cur_mask {
                        pass.set_pipeline(&engine.gpu.pipeline_shadow_pbr_mask);
                        cur_mask = true;
                    }
                    let pbr = mesh.pbr.as_ref().unwrap();
                    pass.set_bind_group(1, &pbr.bind, &[]);
                    pass.set_vertex_buffer(1, mesh.uvbuf.as_ref().unwrap().slice(..));
                } else if cur_mask {
                    pass.set_pipeline(&engine.gpu.pipeline_shadow);
                    cur_mask = false;
                }
                pass.set_bind_group(0, bind, &[(i as u32) * engine.gpu.slot_align]);
                pass.set_vertex_buffer(0, mesh.vbuf.slice(..));
                pass.set_index_buffer(mesh.ibuf.slice(..), mesh.index_format);
                pass.draw_indexed(0..mesh.index_count, 0, 0..1);
            }
        }
    }
    {
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("frame"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &target_view,
                depth_slice: None,
                resolve_target: None,
                ops: wgpu::Operations {
                    load: wgpu::LoadOp::Clear(wgpu::Color {
                        r: cv.clear[0] as f64,
                        g: cv.clear[1] as f64,
                        b: cv.clear[2] as f64,
                        a: cv.clear[3] as f64,
                    }),
                    store: wgpu::StoreOp::Store,
                },
            })],
            depth_stencil_attachment: Some(wgpu::RenderPassDepthStencilAttachment {
                view: &scene_depth_view,
                depth_ops: Some(wgpu::Operations { load: wgpu::LoadOp::Clear(1.0), store: wgpu::StoreOp::Store }),
                stencil_ops: None,
            }),
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
        // the HDR copies are the same entries with an Rgba16Float target: only the pipeline handle
        // differs, so the shading code is shared and the legacy pipelines are never touched
        // four handles: the 2D path plus one 3D variant per shape. With shadows on the shadow
        // entries replace the shadow-less ones (same shading + the visibility factor); the target
        // format decides which of the two sets is used, so a shadow frame can also be an HDR frame.
        let (p_2d, p_plain, p_tex, p_detail) = if shadow_on && hdr_on {
            (
                &engine.gpu.pipeline2d_hdr,
                &engine.gpu.pipeline3d_shadow_hdr,
                &engine.gpu.pipeline3d_tex_shadow_hdr,
                &engine.gpu.pipeline3d_detail_shadow_hdr,
            )
        } else if shadow_on {
            (
                &engine.gpu.pipeline2d,
                &engine.gpu.pipeline3d_shadow,
                &engine.gpu.pipeline3d_tex_shadow,
                &engine.gpu.pipeline3d_detail_shadow,
            )
        } else if hdr_on {
            (
                &engine.gpu.pipeline2d_hdr,
                &engine.gpu.pipeline3d_hdr,
                &engine.gpu.pipeline3d_tex_hdr,
                &engine.gpu.pipeline3d_detail_hdr,
            )
        } else {
            (&engine.gpu.pipeline2d, &engine.gpu.pipeline3d, &engine.gpu.pipeline3d_tex, &engine.gpu.pipeline3d_detail)
        };
        let (p_pbr, p_pbr_blend) = match (shadow_on, hdr_on) {
            (true, true) => (
                &engine.gpu.pipeline3d_pbr_shadow_hdr,
                &engine.gpu.pipeline3d_pbr_shadow_hdr_blend,
            ),
            (true, false) => (&engine.gpu.pipeline3d_pbr_shadow, &engine.gpu.pipeline3d_pbr_shadow_blend),
            (false, true) => (&engine.gpu.pipeline3d_pbr_hdr, &engine.gpu.pipeline3d_pbr_hdr_blend),
            (false, false) => (&engine.gpu.pipeline3d_pbr, &engine.gpu.pipeline3d_pbr_blend),
        };
        let shadow_bind = if shadow_on { shadow.as_ref().map(|s| &s.bind) } else { None };
        if vertex_count > 0 {
            pass.set_pipeline(p_2d);
            pass.set_vertex_buffer(0, vbuf.slice(..));
            pass.draw(0..vertex_count, 0..1);
        }
        if !draws.is_empty() {
            if let Some(ubind) = cv.ubind.as_ref() {
                // a draw whose material names a texture takes the textured pipeline (uv buffer +
                // sampler in group 1); every other draw keeps the original pipeline untouched.
                // S7-C PBR opaque/mask draws take the PBR pipeline here; PBR BLEND draws are
                // skipped here and issued in the second loop below.
                let mut cur = 0u8;
                for (i, d) in draws.iter().enumerate() {
                    let Some(mesh) = meshes.get(&d.mesh) else { continue };
                    if let Some(pbr) = mesh.pbr.as_ref() {
                        if pbr.alpha_mode > 1.5 {
                            continue;
                        }
                    }
                    let texed = mesh.tex.and_then(|t| textures.get(&t)).zip(mesh.uvbuf.as_ref());
                    if let (Some(pbr), Some(uvbuf)) = (mesh.pbr.as_ref(), mesh.uvbuf.as_ref()) {
                        let want = if shadow_on { 8 } else { 7 };
                        if cur != want {
                            pass.set_pipeline(p_pbr);
                            cur = want;
                        }
                        pass.set_bind_group(1, &pbr.bind, &[]);
                        if let Some(sb) = shadow_bind {
                            pass.set_bind_group(2, sb, &[]);
                        }
                        pass.set_vertex_buffer(0, mesh.vbuf.slice(..));
                        pass.set_vertex_buffer(1, uvbuf.slice(..));
                    } else if let Some((tex, uvbuf)) = texed {
                        // detail is a third pipeline variant (base sampler/texture + detail pair);
                        // everything else still runs the plain textured or the untextured pipeline.
                        // The shadow variant binds the shadow map one group further out, so the
                        // texture groups stay exactly where they were.
                        match mesh.detail_bind.as_ref() {
                            Some(dbind) => {
                                let want = if shadow_on { 6 } else { 3 };
                                if cur != want {
                                    pass.set_pipeline(p_detail);
                                    cur = want;
                                }
                                pass.set_bind_group(1, dbind, &[]);
                                if let Some(sb) = shadow_bind {
                                    pass.set_bind_group(2, sb, &[]);
                                }
                            }
                            None => {
                                let want = if shadow_on { 5 } else { 1 };
                                if cur != want {
                                    pass.set_pipeline(p_tex);
                                    cur = want;
                                }
                                pass.set_bind_group(1, &tex.bind, &[]);
                                if let Some(sb) = shadow_bind {
                                    pass.set_bind_group(2, sb, &[]);
                                }
                            }
                        }
                        pass.set_vertex_buffer(0, mesh.vbuf.slice(..));
                        pass.set_vertex_buffer(1, uvbuf.slice(..));
                    } else {
                        let want = if shadow_on { 4 } else { 2 };
                        if cur != want {
                            pass.set_pipeline(p_plain);
                            cur = want;
                        }
                        if let Some(sb) = shadow_bind {
                            pass.set_bind_group(1, sb, &[]);
                        }
                        pass.set_vertex_buffer(0, mesh.vbuf.slice(..));
                    }
                    pass.set_bind_group(0, ubind, &[(i as u32) * engine.gpu.slot_align]);
                    pass.set_index_buffer(mesh.ibuf.slice(..), mesh.index_format);
                    pass.draw_indexed(0..mesh.index_count, 0, 0..1);
                }
                // S7-C second loop: PBR BLEND draws, same render pass, alpha blend state with
                // depth write disabled, after every opaque/mask draw. S9-A4 sortBlend=true orders
                // them back-to-front by view-space depth of the mesh bounds centre (tie: draw idx).
                let mut blend_entries: Vec<(usize, f32)> = Vec::new();
                for (i, d) in draws.iter().enumerate() {
                    let Some(mesh) = meshes.get(&d.mesh) else { continue };
                    let Some(pbr) = mesh.pbr.as_ref() else { continue };
                    if pbr.alpha_mode <= 1.5 {
                        continue;
                    }
                    if mesh.uvbuf.is_none() {
                        continue;
                    }
                    let depth = match cameras.get(&d.camera) {
                        Some(cam) => {
                            let (lo, hi) = local_bounds(mesh);
                            let center = [
                                (lo[0] + hi[0]) * 0.5,
                                (lo[1] + hi[1]) * 0.5,
                                (lo[2] + hi[2]) * 0.5,
                            ];
                            let model = m4_model(d.pos, d.rot, d.scale * mesh.size);
                            let wc = m4_apply(&model, center);
                            v_dot(v_sub(wc, cam.eye), cam.fwd)
                        }
                        None => 0.0,
                    };
                    blend_entries.push((i, depth));
                }
                let blend_order: Vec<usize> = if pbr_cfg.sort_blend {
                    blend_sort_order(&blend_entries)
                } else {
                    blend_entries.iter().map(|e| e.0).collect()
                };
                let mut cur_blend = false;
                for i in blend_order {
                    let d = &draws[i];
                    let Some(mesh) = meshes.get(&d.mesh) else { continue };
                    let Some(pbr) = mesh.pbr.as_ref() else { continue };
                    let Some(uvbuf) = mesh.uvbuf.as_ref() else { continue };
                    if !cur_blend {
                        pass.set_pipeline(p_pbr_blend);
                        cur_blend = true;
                    }
                    pass.set_bind_group(1, &pbr.bind, &[]);
                    if let Some(sb) = shadow_bind {
                        pass.set_bind_group(2, sb, &[]);
                    }
                    pass.set_vertex_buffer(0, mesh.vbuf.slice(..));
                    pass.set_vertex_buffer(1, uvbuf.slice(..));
                    pass.set_bind_group(0, ubind, &[(i as u32) * engine.gpu.slot_align]);
                    pass.set_index_buffer(mesh.ibuf.slice(..), mesh.index_format);
                    pass.draw_indexed(0..mesh.index_count, 0, 0..1);
                }
            }
        }
    }
    if finish_on {
        // ---- S11 finish: submit #1 ends with the optional depth resolve; ss_depth is freed
        // right after so the color resolve allocation fits the texture budget. ----
        if finish.outline.is_some() {
            let src_view: &wgpu::TextureView = if finish.aa > 1 {
                ss_dview.as_ref().unwrap()
            } else {
                &cv.depth_view
            };
            let dview = depth_lin_view.as_ref().unwrap();
            let ubuf = resolve_ubuf(&engine.gpu.device, &engine.gpu.queue, finish.aa);
            let bind = resolve_depth_bind(&engine.gpu, src_view, &ubuf);
            {
                let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                    label: Some("depth resolve"),
                    color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                        view: dview,
                        depth_slice: None,
                        resolve_target: None,
                        ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                    })],
                    depth_stencil_attachment: None,
                    timestamp_writes: None,
                    occlusion_query_set: None,
                    multiview_mask: None,
                });
                pass.set_pipeline(&engine.gpu.pipeline_resolve_depth);
                pass.set_bind_group(0, &bind, &[]);
                pass.draw(0..3, 0..1);
            }
        }
        engine.gpu.queue.submit(Some(encoder.finish()));
        if let Some((tex, need)) = ss_depth.take() {
            tex.destroy();
            *tex_bytes -= need;
        }
        // ---- submit #2: SSAA color box resolve into base; ss_tex is freed right after ----
        if finish.aa > 1 {
            let cneed = w as u64 * h as u64 * bpp;
            finish_charge(tex_bytes, "base", w, h, cneed)?;
            let (bt, bvw) = make_transient(&engine.gpu.device, "base", w, h, fmt);
            {
                let src_view = ss_view.as_ref().unwrap();
                let ubuf = resolve_ubuf(&engine.gpu.device, &engine.gpu.queue, finish.aa);
                let bind = resolve_bind(&engine.gpu, src_view, &ubuf);
                let mut e2 = engine.gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
                    label: Some("resolve color"),
                });
                {
                    let mut pass = e2.begin_render_pass(&wgpu::RenderPassDescriptor {
                        label: Some("resolve color"),
                        color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                            view: &bvw,
                            depth_slice: None,
                            resolve_target: None,
                            ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                        })],
                        depth_stencil_attachment: None,
                        timestamp_writes: None,
                        occlusion_query_set: None,
                        multiview_mask: None,
                    });
                    pass.set_pipeline(if hdr_on { &engine.gpu.pipeline_resolve_hdr } else { &engine.gpu.pipeline_resolve_unorm });
                    pass.set_bind_group(0, &bind, &[]);
                    pass.draw(0..3, 0..1);
                }
                engine.gpu.queue.submit(Some(e2.finish()));
            }
            base_tex = Some((bt, cneed));
            base_view = Some(bvw);
            if let Some((tex, need)) = ss_tex.take() {
                tex.destroy();
                *tex_bytes -= need;
            }
            ss_view = None;
        }
        // ---- submit #3: post / outline into cv.view, followed by the shared readback copy ----
        encoder = engine.gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("finish") });
        let base_v = base_view.clone().unwrap();
        let oc = finish.outline;
        let post_active = hdr_on || use_fx;
        if oc.is_some() && post_active {
            let need = w as u64 * h as u64 * 4;
            finish_charge(tex_bytes, "graded", w, h, need)?;
            let (gt, gv) = make_transient(&engine.gpu.device, "graded", w, h, wgpu::TextureFormat::Rgba8Unorm);
            graded_tex = Some((gt, need));
            graded_view = Some(gv);
        }
        let post_target = if oc.is_some() && post_active { graded_view.as_ref().unwrap().clone() } else { cv.view.clone() };
        if hdr_on {
            ensure_hdr_finish(&engine.gpu, cv, tex_bytes, bloom_on)?;
            let (bw, bh) = match (bloom_on, cv.bloom_tex.as_ref()) {
                (true, Some(t)) => (t.width() as f32, t.height() as f32),
                _ => (1.0, 1.0),
            };
            let mut bytes = Vec::with_capacity(HDR_UNIFORM_BYTES as usize);
            for f in [hdr.exposure, hdr.bloom, hdr.threshold, hdr.tonemap.code()].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            for f in fx.iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            for f in [1.0 / bw, 1.0 / bh, 0.0, 0.0].iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            let hubuf = cv.hdr_ubuf.as_ref().unwrap();
            engine.gpu.queue.write_buffer(hubuf, 0, &bytes);
            let samp = cv.hdr_samp.as_ref().unwrap();
            if bloom_on {
                let bview = cv.bloom_view.as_ref().unwrap();
                let bind = hdr_bind_finish(&engine.gpu, samp, &base_v, &base_v, hubuf);
                let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                    label: Some("bloom h"),
                    color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                        view: bview,
                        depth_slice: None,
                        resolve_target: None,
                        ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                    })],
                    depth_stencil_attachment: None,
                    timestamp_writes: None,
                    occlusion_query_set: None,
                    multiview_mask: None,
                });
                pass.set_pipeline(&engine.gpu.pipeline_bloom);
                pass.set_bind_group(0, &bind, &[]);
                pass.draw(0..3, 0..1);
            }
            let second = if bloom_on { cv.bloom_view.as_ref().unwrap() } else { &base_v };
            let bind = hdr_bind_finish(&engine.gpu, samp, &base_v, second, hubuf);
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("postfx hdr"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &post_target,
                    depth_slice: None,
                    resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(&engine.gpu.pipeline_post_hdr);
            pass.set_bind_group(0, &bind, &[]);
            pass.draw(0..3, 0..1);
        } else if use_fx {
            ensure_fx(&engine.gpu, cv);
            let mut bytes = Vec::with_capacity(FX_BYTES as usize);
            for f in fx.iter() {
                bytes.extend_from_slice(&f.to_le_bytes());
            }
            let fubuf = cv.fx_ubuf.as_ref().unwrap();
            engine.gpu.queue.write_buffer(fubuf, 0, &bytes);
            let bind = fx_bind_finish(&engine.gpu, &base_v, fubuf);
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("postfx"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &post_target,
                    depth_slice: None,
                    resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(&engine.gpu.pipeline_post);
            pass.set_bind_group(0, &bind, &[]);
            pass.draw(0..3, 0..1);
        } else if oc.is_none() {
            let ubuf = resolve_ubuf(&engine.gpu.device, &engine.gpu.queue, 1);
            let bind = resolve_bind(&engine.gpu, &base_v, &ubuf);
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("copy base"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &cv.view,
                    depth_slice: None,
                    resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(&engine.gpu.pipeline_resolve_unorm);
            pass.set_bind_group(0, &bind, &[]);
            pass.draw(0..3, 0..1);
        }
        if let Some(o) = oc {
            let color_src = if post_active { graded_view.as_ref().unwrap() } else { &base_v };
            let (near, far) = draws
                .iter()
                .find_map(|d| cameras.get(&d.camera))
                .map(|c| (c.near, c.far))
                .unwrap_or((0.1, 200.0));
            let ubuf = engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
                label: Some("outline uniform"),
                size: OUTLINE_UNIFORM_BYTES,
                usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            });
            let data = [o.width as f32, o.threshold, near, far, o.color[0], o.color[1], o.color[2], 0.0];
            let bytes: Vec<u8> = data.iter().flat_map(|f| f.to_le_bytes()).collect();
            engine.gpu.queue.write_buffer(&ubuf, 0, &bytes);
            let bind = outline_bind(&engine.gpu, color_src, depth_lin_view.as_ref().unwrap(), &ubuf);
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("outline"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &cv.view,
                    depth_slice: None,
                    resolve_target: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(&engine.gpu.pipeline_outline);
            pass.set_bind_group(0, &bind, &[]);
            pass.draw(0..3, 0..1);
        }
    }
    if hdr_on && !finish_on {
        // HU: [exposure, bloom, threshold, tonemap] / the legacy grade / the bloom texel step
        let (bw, bh) = match (bloom_on, cv.bloom_tex.as_ref()) {
            (true, Some(t)) => (t.width() as f32, t.height() as f32),
            _ => (1.0, 1.0),
        };
        let mut bytes = Vec::with_capacity(HDR_UNIFORM_BYTES as usize);
        for f in [hdr.exposure, hdr.bloom, hdr.threshold, hdr.tonemap.code()].iter() {
            bytes.extend_from_slice(&f.to_le_bytes());
        }
        for f in fx.iter() {
            bytes.extend_from_slice(&f.to_le_bytes());
        }
        for f in [1.0 / bw, 1.0 / bh, 0.0, 0.0].iter() {
            bytes.extend_from_slice(&f.to_le_bytes());
        }
        engine.gpu.queue.write_buffer(cv.hdr_ubuf.as_ref().unwrap(), 0, &bytes);
        if bloom_on {
            // pass 1: bright(scene) horizontally blurred into the half-resolution buffer
            let view = cv.bloom_view.as_ref().unwrap();
            let bind = cv.bloom_bind.as_ref().unwrap();
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("bloom h"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view,
                    depth_slice: None,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Clear(wgpu::Color::BLACK),
                        store: wgpu::StoreOp::Store,
                    },
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
                multiview_mask: None,
            });
            pass.set_pipeline(&engine.gpu.pipeline_bloom);
            pass.set_bind_group(0, bind, &[]);
            pass.draw(0..3, 0..1);
        }
        // pass 2: vertical bloom taps + exposure + tonemap + the legacy grade, into the canvas
        let bind = cv.hdr_bind.as_ref().unwrap();
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("postfx hdr"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &cv.view,
                depth_slice: None,
                resolve_target: None,
                ops: wgpu::Operations {
                    load: wgpu::LoadOp::Clear(wgpu::Color::BLACK),
                    store: wgpu::StoreOp::Store,
                },
            })],
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
        pass.set_pipeline(&engine.gpu.pipeline_post_hdr);
        pass.set_bind_group(0, bind, &[]);
        pass.draw(0..3, 0..1);
    }
    if use_fx && !hdr_on && !finish_on {
        let mut bytes = Vec::with_capacity(FX_BYTES as usize);
        for f in fx.iter() {
            bytes.extend_from_slice(&f.to_le_bytes());
        }
        engine.gpu.queue.write_buffer(cv.fx_ubuf.as_ref().unwrap(), 0, &bytes);
        let bind = cv.fx_bind.clone().unwrap();
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("postfx"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &cv.view,
                depth_slice: None,
                resolve_target: None,
                ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color::BLACK), store: wgpu::StoreOp::Store },
            })],
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
        pass.set_pipeline(&engine.gpu.pipeline_post);
        pass.set_bind_group(0, &bind, &[]);
        pass.draw(0..3, 0..1);
    }
    encoder.copy_texture_to_buffer(
        wgpu::TexelCopyTextureInfo {
            texture: &cv.texture,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        wgpu::TexelCopyBufferInfo {
            buffer: &cv.readback,
            layout: wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(padded as u32), rows_per_image: Some(h) },
        },
        wgpu::Extent3d { width: w, height: h, depth_or_array_layers: 1 },
    );
    engine.gpu.queue.submit(Some(encoder.finish()));

    let (tx, rx) = mpsc::channel();
    cv.readback.slice(..).map_async(wgpu::MapMode::Read, move |r| {
        let _ = tx.send(r);
    });
    engine
        .gpu
        .device
        .poll(wgpu::PollType::Wait { submission_index: None, timeout: None })
        .map_err(|e| format!("poll failed: {e}"))?;
    rx.recv().map_err(|_| "map callback dropped".to_string())?.map_err(|e| format!("map failed: {e}"))?;

    let unpadded = (w * 4) as usize;
    let mut rgba = Vec::with_capacity(unpadded * h as usize);
    {
        let mapped = cv.readback.slice(..).get_mapped_range().map_err(|e| format!("mapped range: {e}"))?;
        for row in 0..h as usize {
            let start = row * padded;
            rgba.extend_from_slice(&mapped[start..start + unpadded]);
        }
    }
    cv.readback.unmap();

    // ---- S11: transient finish textures live until the readback is complete ----
    for slot in [&mut ss_tex, &mut ss_depth, &mut base_tex, &mut depth_lin_tex, &mut graded_tex] {
        if let Some((tex, need)) = slot.take() {
            tex.destroy();
            *tex_bytes -= need;
        }
    }

    // ---- pixel self-check: background corner + centre surface ----
    let clear = cv.clear;
    let corner = pixel(&rgba, w, 0, 0);
    let center = pixel(&rgba, w, w / 2, h / 2);
    let (expected_f, interior, sampled, _center_hit) = if draws.is_empty() {
        // stage2 path: the last triangle's flat colour covers the centre
        (cv.tris.last().map(|t| t.color).unwrap_or(clear), true, false, !cv.tris.is_empty())
    } else {
        expected_center(&draws, meshes, cameras, clear, &light, None)
    };
    let (corner_expected_f, corner_interior, corner_sampled, corner_hit) = if draws.is_empty() {
        (clear, true, false, false)
    } else {
        let ndc_x = 2.0 * (0.0 + 0.5) / w as f32 - 1.0;
        let ndc_y = 1.0 - 2.0 * (0.0 + 0.5) / h as f32;
        expected_center(&draws, meshes, cameras, clear, &light, Some((ndc_x, ndc_y)))
    };
    let on_clear = expected_f == clear;
    // with a grading (or the HDR finish) active the same chain is applied analytically before
    // comparing, so the self-check still pins the rendered surface, not just "something visible"
    let mirror = |c: [f32; 4], px: u32, py: u32| -> [f32; 4] {
        if hdr_on { apply_hdr_fx(c, fx, hdr, px, py, w, h) } else { apply_fx(c, px, py, w, h, fx) }
    };
    let tol = if use_fx || hdr_on { 8.0 } else { 2.0 };
    let clear_want = mirror(clear, w / 2, h / 2);
    let corner_want = mirror(clear, 0, 0);
    let center_ok = if pbr_alpha {
        // S7-C: a PBR MASK/BLEND frame may cut out or blend the centre pixel; the analytic trace
        // cannot mirror that, so the centre check is waived (PBR_ALPHA_WAIVER logged once per
        // canvas); the corner check below is waived on the same frames.
        true
    } else if shadow_on && !on_clear {
        // an S5-C shadow frame cannot be mirrored analytically (the map's PCF decides), so the
        // centre is checked for coverage and the smoke checks the shadowed/lit pixel values
        !matches(center, clear_want, tol)
    } else if sampled {
        // textured surface: require coverage, not an exact colour
        !matches(center, clear_want, tol)
    } else if on_clear {
        // the centre ray misses every draw: the centre must be pure background
        matches(center, clear_want, tol)
    } else if interior {
        // unambiguous face interior: the centre must carry exactly the analytic surface colour
        matches(center, mirror(expected_f, w / 2, h / 2), if use_fx || hdr_on { 8.0 } else { 4.0 })
    } else {
        // ray lands within a few pixels of a face edge, where the pixel may belong to either face:
        // require surface coverage instead of an exact colour
        !matches(center, clear_want, tol)
    };
    let corner_ok = if pbr_alpha {
        // S7-C: PBR MASK/BLEND frames waive the strict corner check as well as the centre check;
        // the corner stays a reference value and smoke_gltf7 asserts the actual pixels.
        true
    } else if !corner_hit {
        // the corner ray misses every draw: the corner must be pure background, as before
        matches(corner, corner_want, tol)
    } else if corner_sampled || shadow_on {
        // textured/PBR or shadowed: the analytic trace cannot reproduce the pixel, require coverage
        !matches(corner, corner_want, tol)
    } else if corner_interior {
        // unambiguous face interior: the corner must carry the analytic surface colour
        matches(corner, mirror(corner_expected_f, 0, 0), if use_fx || hdr_on { 8.0 } else { 4.0 })
    } else {
        // ray lands within a few pixels of a face edge: require surface coverage
        !matches(corner, corner_want, tol)
    };
    // bloom has no analytic mirror (each pixel sums neighbouring texels), so those frames are an
    // explicit waiver: ok=true with centre/corner left as reference values for the smoke to check.
    let ok = bloom_on || clay_active || finish_on || (corner_ok && center_ok);

    let path = engine.out_dir.join(frame_name(pattern, t));
    let path_str = path.to_string_lossy().into_owned();
    let bytes = encode_png(&path, w, h, &rgba)?;

    cv.draws.clear(); // kit draws are per-frame
    if !ok {
        st.fails.push(t);
    }
    st.frame_no += 1;
    Ok(FrameReport { t, path: path_str, bytes, ok, corner, center, expected: quantize(expected_f) })
}

fn frame_name(pattern: &str, t: u32) -> String {
    let mut out = String::with_capacity(pattern.len() + 8);
    let bytes = pattern.as_bytes();
    let mut i = 0usize;
    let mut substituted = false;
    while i < bytes.len() {
        if !substituted && bytes[i] == b'%' {
            let mut j = i + 1;
            while j < bytes.len() && bytes[j].is_ascii_digit() {
                j += 1;
            }
            if j < bytes.len() && bytes[j] == b'd' {
                let width = if j == i + 1 { 0 } else { pattern[i + 1..j].parse::<usize>().unwrap_or(0) };
                out.push_str(&format!("{:0width$}", t, width = width));
                i = j + 1;
                substituted = true;
                continue;
            }
        }
        out.push(bytes[i] as char);
        i += 1;
    }
    if !substituted {
        out.push_str(&format!("_{t:04}.png"));
    }
    match Path::new(&out).file_name() {
        Some(name) => name.to_string_lossy().into_owned(),
        None => format!("frame_{t:04}.png"),
    }
}

pub(crate) fn encode_png(path: &Path, w: u32, h: u32, rgba: &[u8]) -> Result<u64, String> {
    let file = std::fs::File::create(path).map_err(|e| format!("create {}: {e}", path.display()))?;
    let mut encoder = png::Encoder::new(std::io::BufWriter::new(file), w, h);
    encoder.set_color(png::ColorType::Rgba);
    encoder.set_depth(png::BitDepth::Eight);
    let mut writer = encoder.write_header().map_err(|e| e.to_string())?;
    writer.write_image_data(rgba).map_err(|e| e.to_string())?;
    writer.finish().map_err(|e| e.to_string())?;
    Ok(std::fs::metadata(path).map(|m| m.len()).unwrap_or(0))
}

fn ndc(x: f64, y: f64, w: u32, h: u32) -> [f32; 2] {
    let nx = (x / w as f64) * 2.0 - 1.0;
    let ny = 1.0 - (y / h as f64) * 2.0;
    [nx as f32, ny as f32]
}

fn pixel(rgba: &[u8], w: u32, x: u32, y: u32) -> [u8; 4] {
    let i = ((y * w + x) * 4) as usize;
    [rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]]
}

fn quantize(c: [f32; 4]) -> [u8; 4] {
    [
        (c[0].clamp(0.0, 1.0) * 255.0).round() as u8,
        (c[1].clamp(0.0, 1.0) * 255.0).round() as u8,
        (c[2].clamp(0.0, 1.0) * 255.0).round() as u8,
        (c[3].clamp(0.0, 1.0) * 255.0).round() as u8,
    ]
}

fn matches(got: [u8; 4], expected: [f32; 4], tol: f64) -> bool {
    let want = quantize(expected);
    (0..4).all(|i| (got[i] as f64 - want[i] as f64).abs() <= tol)
}

pub struct ScriptReport {
    pub rendered: u32,
    pub fails: Vec<u32>,
    pub log_lines: Vec<String>,
    pub texture_bytes: u64,
}

/// Runs one session's code against the shared device. A fresh Runtime per job keeps sessions isolated.
/// hw.loadGlb(path) — parse one .glb under the stage3 root, upload its primitives as engine meshes
/// and hand the VM the node list (mesh id + translation + Euler rotation + baseColorFactor). The
/// host knows nothing else about glTF: hw.kit.gltf builds the drawable nodes out of these entries
/// with the existing material/draw ops.
/// S7-C: pick the uploaded texture's sampler/view or the global fallback pair for a missing slot.
fn pbr_tex_pair<'a>(
    id: Option<u32>,
    textures: &'a BTreeMap<u32, TexEntry>,
    fb_sampler: &'a wgpu::Sampler,
    fb_view: &'a wgpu::TextureView,
) -> (&'a wgpu::Sampler, &'a wgpu::TextureView) {
    match id.and_then(|t| textures.get(&t)) {
        Some(e) => (&e.sampler, &e.view),
        None => (fb_sampler, fb_view),
    }
}

/// Apply CPU deform results (morph/skin) carried by glb node instances: overwrite the shared
/// primitive vertex buffer and keep Mesh::tris in sync for the analytic self-check/bounds/shadow.
fn apply_gltf_deform(
    gpu: &Gpu,
    scene: &crate::glb::Scene,
    mesh_ids: &[u32],
    insts: &[crate::glb::Inst],
    meshes: &mut BTreeMap<u32, Mesh>,
) -> Result<(), String> {
    // Pass 1: validate every deform instance and build its payload without mutating engine state.
    struct Pending {
        mesh_id: u32,
        bytes: Vec<u8>,
        tris: Vec<Tri3>,
    }
    let mut pending: Vec<Pending> = Vec::new();
    for (i, inst) in insts.iter().enumerate() {
        let Some(def) = inst.deform.as_ref() else { continue };
        for (j, other) in insts.iter().enumerate() {
            if i != j && other.prim == inst.prim {
                return Err(format!(
                    "hw: glb primitive {:?} has deform data and is drawn by more than one node instance (shared vertex buffer conflict)",
                    inst.name
                ));
            }
        }
        let prim = scene
            .prims
            .get(inst.prim)
            .ok_or_else(|| format!("hw: glb primitive {} is out of range", inst.prim))?;
        let mesh_id = *mesh_ids
            .get(inst.prim)
            .ok_or_else(|| format!("hw: glb primitive {} has no mesh", inst.prim))?;
        if !meshes.contains_key(&mesh_id) {
            return Err(format!("hw: glb mesh {mesh_id} is missing"));
        }
        let nverts = prim.positions.len() / 3;
        if def.positions.len() != nverts * 3 || def.normals.len() != nverts * 3 {
            return Err(format!("hw: glb primitive {:?} deform vertex count mismatch", prim.name));
        }
        let mut verts: Vec<f32> = Vec::with_capacity(nverts * 6);
        for v in 0..nverts {
            verts.extend_from_slice(&def.positions[v * 3..v * 3 + 3]);
            verts.extend_from_slice(&def.normals[v * 3..v * 3 + 3]);
        }
        let bytes: Vec<u8> = verts.iter().flat_map(|f| f.to_le_bytes()).collect();
        let mut tris: Vec<Tri3> = Vec::with_capacity(prim.indices.len() / 3);
        for c in prim.indices.chunks_exact(3) {
            let p = |idx: u32| {
                let o = idx as usize * 3;
                [def.positions[o], def.positions[o + 1], def.positions[o + 2]]
            };
            let n = |idx: u32| {
                let o = idx as usize * 3;
                [def.normals[o], def.normals[o + 1], def.normals[o + 2]]
            };
            tris.push(Tri3 { p: [p(c[0]), p(c[1]), p(c[2])], n: [n(c[0]), n(c[1]), n(c[2])] });
        }
        pending.push(Pending { mesh_id, bytes, tris });
    }
    // Pass 2: commit, only after every deform instance validated.
    for item in pending {
        let mesh = meshes
            .get_mut(&item.mesh_id)
            .ok_or_else(|| format!("hw: glb mesh {} is missing", item.mesh_id))?;
        gpu.queue.write_buffer(&mesh.vbuf, 0, &item.bytes);
        mesh.tris = item.tris;
    }
    Ok(())
}

fn load_glb_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let path = match cx.text(args.get(0)) {
        Some(t) => t.trim().to_string(),
        None => return Err(cx.error("hw: kit.gltf path must be a string")),
    };
    let scene = match crate::glb::load(&path) {
        Ok(scene) => scene,
        Err(m) => return Err(cx.error(&format!("hw: {m}"))),
    };

    // validate every primitive before touching engine state, so a bad file leaves nothing behind
    for (pi, prim) in scene.prims.iter().enumerate() {
        let nverts = prim.positions.len() / 3;
        let idx_len = prim.indices.len();
        if nverts == 0 || idx_len < 3 {
            return Err(cx.error(&format!("hw: glb primitive {pi} has no triangles")));
        }
        if let Some(uv) = &prim.uv {
            if uv.len() != nverts * 2 {
                return Err(cx.error(&format!(
                    "hw: glb primitive {pi} has {} uv values, expected {}",
                    uv.len(),
                    nverts * 2
                )));
            }
        }
    }

    // Resolve every distinct (image index, sampler, srgb) use once across all five slots: decode
    // the embedded images (PNG or JPEG) up front, before any state is mutated, and remember which
    // slot every primitive maps to. Same image used as sRGB and linear is uploaded twice.
    struct PendingTex {
        label: String,
        sampler: crate::glb::SamplerSpec,
        srgb: bool,
        w: u32,
        h: u32,
        rgba: Vec<u8>,
        levels: u32,
        needs: u64,
    }
    let mut pending: Vec<PendingTex> = Vec::new();
    let mut uniq: Vec<(usize, crate::glb::SamplerSpec, bool, usize)> = Vec::new();
    let mut prim_slots: Vec<[Option<usize>; 5]> = Vec::with_capacity(scene.prims.len());
    for prim in scene.prims.iter() {
        let uses: [Option<&crate::glb::TexUse>; 5] = [
            prim.texture.as_ref(),
            prim.metallic_roughness.as_ref(),
            prim.normal.as_ref(),
            prim.occlusion.as_ref(),
            prim.emissive_tex.as_ref(),
        ];
        let srgb_flags = [true, false, false, false, true];
        let mut slots: [Option<usize>; 5] = [None; 5];
        for si in 0..5 {
            let Some(tu) = uses[si] else { continue };
            let srgb = srgb_flags[si];
            if let Some((_, _, _, slot)) = uniq
                .iter()
                .find(|(im, sp, s, _)| *im == tu.image && *sp == tu.sampler && *s == srgb)
            {
                slots[si] = Some(*slot);
                continue;
            }
            let Some(img) = scene.images.get(tu.image) else {
                return Err(cx.error(&format!(
                    "hw: glb {} texture refers to missing image {}",
                    scene.file, tu.image
                )));
            };
            let label = format!("{}#image{}", scene.file, tu.image);
            let (w, h, rgba) = match decode_image(&img.mime, &img.bytes, &label) {
                Ok(t) => t,
                Err(m) => return Err(cx.error(&format!("hw: {m}"))),
            };
            let mip = tu.sampler.min.mipmap_filter().is_some();
            let levels = if mip { mip_levels_for(w, h) } else { 1 };
            let needs = mip_chain_bytes(w, h, levels);
            let slot = pending.len();
            pending.push(PendingTex { label, sampler: tu.sampler, srgb, w, h, rgba, levels, needs });
            uniq.push((tu.image, tu.sampler, srgb, slot));
            slots[si] = Some(slot);
        }
        prim_slots.push(slots);
    }
    let total_needs: u64 = pending.iter().map(|p| p.needs).sum();

    let mut st = engine.state.lock().unwrap();
    if st.tex_bytes + total_needs > TEXTURE_CAP_BYTES {
        let held = st.tex_bytes;
        let n = pending.len();
        drop(st);
        return Err(cx.error(&format!(
            "hw: texture_budget_exceeded: glb {} needs {total_needs} bytes for {n} texture(s), job already holds {held} bytes, cap is {TEXTURE_CAP_BYTES} bytes",
            scene.file
        )));
    }
    let mut tex_ids: Vec<u32> = Vec::with_capacity(pending.len());
    for p in pending.iter() {
        let (tex, view) = upload_texture(
            &engine.gpu,
            p.w,
            p.h,
            &p.rgba,
            &format!("kit texture {}", p.label),
            p.levels > 1,
            p.srgb,
        );
        let sampler = engine.gpu.device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("gltf sampler"),
            address_mode_u: match p.sampler.wrap_u {
                crate::glb::Wrap::ClampToEdge => wgpu::AddressMode::ClampToEdge,
                crate::glb::Wrap::MirroredRepeat => wgpu::AddressMode::MirrorRepeat,
                crate::glb::Wrap::Repeat => wgpu::AddressMode::Repeat,
            },
            address_mode_v: match p.sampler.wrap_v {
                crate::glb::Wrap::ClampToEdge => wgpu::AddressMode::ClampToEdge,
                crate::glb::Wrap::MirroredRepeat => wgpu::AddressMode::MirrorRepeat,
                crate::glb::Wrap::Repeat => wgpu::AddressMode::Repeat,
            },
            address_mode_w: wgpu::AddressMode::Repeat,
            mag_filter: match p.sampler.mag {
                crate::glb::Filter::Nearest => wgpu::FilterMode::Nearest,
                crate::glb::Filter::Linear => wgpu::FilterMode::Linear,
            },
            min_filter: match p.sampler.min.filter() {
                crate::glb::Filter::Nearest => wgpu::FilterMode::Nearest,
                crate::glb::Filter::Linear => wgpu::FilterMode::Linear,
            },
            mipmap_filter: match p.sampler.min.mipmap_filter() {
                Some(crate::glb::Filter::Nearest) => wgpu::MipmapFilterMode::Nearest,
                Some(crate::glb::Filter::Linear) => wgpu::MipmapFilterMode::Linear,
                None => wgpu::MipmapFilterMode::Nearest,
            },
            ..Default::default()
        });
        let bind = engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("gltf texture"),
            layout: &engine.gpu.bgl_tex,
            entries: &[
                wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(&sampler) },
                wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(&view) },
            ],
        });
        let format_name = if p.srgb { "Rgba8UnormSrgb" } else { "Rgba8Unorm" };
        engine.op_log.lock().unwrap().push(format!(
            "TEXTURE label={} mip_levels={} format={} bytes={} level0={}",
            p.label,
            p.levels,
            format_name,
            p.needs,
            p.w as u64 * p.h as u64 * 4
        ));
        st.tex_bytes += p.needs;
        st.next_texture += 1;
        let id = st.next_texture;
        st.textures.insert(
            id,
            TexEntry { _tex: tex, sampler, view, bind, w: p.w, h: p.h, label: p.label.clone() },
        );
        tex_ids.push(id);
    }

    let mut mesh_ids: Vec<u32> = Vec::with_capacity(scene.prims.len());
    let mut prims: Vec<Val<'a>> = Vec::with_capacity(scene.prims.len());
    for (pi, prim) in scene.prims.iter().enumerate() {
        let nverts = prim.positions.len() / 3;
        let idx_len = prim.indices.len();
        if nverts == 0 || idx_len < 3 {
            drop(st);
            return Err(cx.error(&format!("hw: glb primitive {pi} has no triangles")));
        }
        let mut verts: Vec<f32> = Vec::with_capacity(nverts * 6);
        for i in 0..nverts {
            verts.extend_from_slice(&prim.positions[i * 3..i * 3 + 3]);
            verts.extend_from_slice(&prim.normals[i * 3..i * 3 + 3]);
        }
        // index width follows the data: a u32 index buffer read as u16 would be garbage
        let wide = prim.indices.iter().any(|i| *i > 0xFFFF);
        let mut raw_idx: Vec<u8> = if wide {
            prim.indices.iter().flat_map(|i| i.to_le_bytes()).collect()
        } else {
            prim.indices.iter().flat_map(|i| (*i as u16).to_le_bytes()).collect()
        };
        // wgpu requires queue.write_buffer copies to be a multiple of COPY_BUFFER_ALIGNMENT (4):
        // u16 indices for an odd triangle count are 6/18 bytes, so zero-pad the buffer to a
        // multiple of 4 (index_count keeps the original index count).
        while raw_idx.len() % 4 != 0 {
            raw_idx.push(0);
        }
        let vbuf = engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("glb vertices"),
            size: verts.len() as u64 * 4,
            usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        engine.gpu.queue.write_buffer(&vbuf, 0, &verts.iter().flat_map(|f| f.to_le_bytes()).collect::<Vec<u8>>());
        let ibuf = engine.gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("glb indices"),
            size: raw_idx.len() as u64,
            usage: wgpu::BufferUsages::INDEX | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        engine.gpu.queue.write_buffer(&ibuf, 0, &raw_idx);

        let mut tris: Vec<Tri3> = Vec::with_capacity(idx_len / 3);
        for c in prim.indices.chunks_exact(3) {
            let p = |i: u32| {
                let o = i as usize * 3;
                [prim.positions[o], prim.positions[o + 1], prim.positions[o + 2]]
            };
            let n = |i: u32| {
                let o = i as usize * 3;
                [prim.normals[o], prim.normals[o + 1], prim.normals[o + 2]]
            };
            tris.push(Tri3 { p: [p(c[0]), p(c[1]), p(c[2])], n: [n(c[0]), n(c[1]), n(c[2])] });
        }

        let base_tex = prim_slots[pi][0].map(|s| tex_ids[s]);
        let pbr = if prim.needs_pbr {
            let fb = &engine.gpu.pbr_fallback;
            let bind = {
                let (b_s, b_v) = pbr_tex_pair(base_tex, &st.textures, &fb.sampler, &fb.white_srgb_view);
                let (m_s, m_v) =
                    pbr_tex_pair(prim_slots[pi][1].map(|s| tex_ids[s]), &st.textures, &fb.sampler, &fb.white_lin_view);
                let (n_s, n_v) = pbr_tex_pair(
                    prim_slots[pi][2].map(|s| tex_ids[s]),
                    &st.textures,
                    &fb.sampler,
                    &fb.normal_lin_view,
                );
                let (o_s, o_v) =
                    pbr_tex_pair(prim_slots[pi][3].map(|s| tex_ids[s]), &st.textures, &fb.sampler, &fb.white_lin_view);
                let (e_s, e_v) =
                    pbr_tex_pair(prim_slots[pi][4].map(|s| tex_ids[s]), &st.textures, &fb.sampler, &fb.white_srgb_view);
                engine.gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
                    label: Some("gltf pbr texture"),
                    layout: &engine.gpu.bgl_pbr,
                    entries: &[
                        wgpu::BindGroupEntry { binding: 0, resource: wgpu::BindingResource::Sampler(b_s) },
                        wgpu::BindGroupEntry { binding: 1, resource: wgpu::BindingResource::TextureView(b_v) },
                        wgpu::BindGroupEntry { binding: 2, resource: wgpu::BindingResource::Sampler(m_s) },
                        wgpu::BindGroupEntry { binding: 3, resource: wgpu::BindingResource::TextureView(m_v) },
                        wgpu::BindGroupEntry { binding: 4, resource: wgpu::BindingResource::Sampler(n_s) },
                        wgpu::BindGroupEntry { binding: 5, resource: wgpu::BindingResource::TextureView(n_v) },
                        wgpu::BindGroupEntry { binding: 6, resource: wgpu::BindingResource::Sampler(o_s) },
                        wgpu::BindGroupEntry { binding: 7, resource: wgpu::BindingResource::TextureView(o_v) },
                        wgpu::BindGroupEntry { binding: 8, resource: wgpu::BindingResource::Sampler(e_s) },
                        wgpu::BindGroupEntry { binding: 9, resource: wgpu::BindingResource::TextureView(e_v) },
                    ],
                })
            };
            let alpha_mode = match prim.alpha_mode {
                crate::glb::AlphaMode::Opaque => 0.0f32,
                crate::glb::AlphaMode::Mask => 1.0,
                crate::glb::AlphaMode::Blend => 2.0,
            };
            Some(PbrState {
                bind,
                metallic: prim.metallic,
                roughness: prim.roughness,
                normal_scale: prim.normal_scale,
                occlusion_strength: prim.occlusion_strength,
                emissive: prim.emissive,
                alpha_mode,
                base_alpha: prim.color[3],
                alpha_cutoff: prim.alpha_cutoff,
            })
        } else {
            None
        };

        st.next_mesh += 1;
        let id = st.next_mesh;
        st.meshes.insert(
            id,
            Mesh {
                shape: Shape::Gltf,
                size: 1.0,
                material: Some(Mat { color: prim.color, emissive: 0.0, specular: 0.0, shininess: 32.0 }),
                vbuf,
                ibuf,
                index_count: idx_len as u32,
                index_format: if wide { wgpu::IndexFormat::Uint32 } else { wgpu::IndexFormat::Uint16 },
                tris,
                uvbuf: prim.uv.as_deref().and_then(|uv| upload_uv(&engine.gpu, uv)),
                tex: base_tex,
                detail: None,
                detail_bind: None,
                pbr,
            },
        );
        mesh_ids.push(id);

        let pv = cx.object();
        let _ = cx.set(pv, "mesh", Val::num(id as f64));
        let name = cx.string(&prim.name);
        let _ = cx.set(pv, "name", name);
        let _ = cx.set(pv, "vertices", Val::num(nverts as f64));
        let _ = cx.set(pv, "triangles", Val::num((idx_len / 3) as f64));
        prims.push(pv);
    }

    if let Err(m) = apply_gltf_deform(&engine.gpu, &scene, &mesh_ids, &scene.nodes, &mut st.meshes) {
        drop(st);
        return Err(cx.error(&m));
    }

    let prim_tex_ids: Vec<u32> = (0..scene.prims.len())
        .map(|pi| prim_slots[pi][0].map(|s| tex_ids[s]).unwrap_or(0))
        .collect();
    let is_animated = scene.is_animated();
    let anim_meta: Vec<(String, f32)> =
        scene.animations.iter().map(|a| (a.name.clone(), a.duration)).collect();
    let anim_duration = scene.duration;
    let path_str = scene.file.clone();
    let scene_bytes = scene.bytes;
    let generator = scene.generator.clone().unwrap_or_default();
    let prim_count = scene.prims.len();
    let image_count = scene.images.len();
    let texture_count = scene.texture_count;
    let scene_nodes = scene.nodes.len();
    let pbr_prims = scene.prims.iter().filter(|p| p.needs_pbr).count();
    let jpeg_images = scene.images.iter().filter(|im| im.mime == "image/jpeg").count();
    let uploaded_textures = pending.len();
    let skin_count = scene.skins.len();
    let joint_total: usize = scene.skins.iter().map(|s| s.joints.len()).sum();
    let skinned_prims = scene.prims.iter().filter(|p| p.joints.is_some()).count();
    let morph_prims = scene.prims.iter().filter(|p| !p.morph_targets.is_empty()).count();
    let morph_targets_max = scene.prims.iter().map(|p| p.morph_targets.len()).max().unwrap_or(0);
    let weight_channels = scene
        .animations
        .iter()
        .flat_map(|a| a.channels.iter())
        .filter(|c| c.path == crate::glb::AnimPath::Weights)
        .count();

    let mut nodes: Vec<Val<'a>> = Vec::with_capacity(scene.nodes.len());
    for inst in scene.nodes.iter() {
        let color = scene.prims[inst.prim].color;
        let mesh_id = match mesh_ids.get(inst.prim) {
            Some(m) => *m,
            None => return Err(cx.error(&format!("hw: glb primitive {} has no mesh", inst.prim))),
        };
        let tex_id = prim_tex_ids.get(inst.prim).copied().unwrap_or(0);
        nodes.push(glb_node_val(cx, inst, mesh_id, color, tex_id, is_animated));
    }

    let handle = if is_animated {
        st.next_gltf += 1;
        let h = st.next_gltf;
        st.gltf_assets.insert(
            h,
            GltfAsset { scene, mesh_ids: mesh_ids.clone(), tex_ids: prim_tex_ids.clone() },
        );
        h
    } else {
        0
    };
    engine.op_log.lock().unwrap().push(format!(
        "GLTF path={} bytes={} prims={} nodes={} images={} textures={} animations={} duration={}",
        path_str,
        scene_bytes,
        prim_count,
        scene_nodes,
        image_count,
        texture_count,
        anim_meta.len(),
        anim_duration
    ));
    if pbr_prims > 0 {
        engine.op_log.lock().unwrap().push(format!(
            "GLTF_PBR path={} prims={} pbr_prims={} jpeg_images={} textures={}",
            path_str, prim_count, pbr_prims, jpeg_images, uploaded_textures
        ));
    }
    if skin_count > 0 || skinned_prims > 0 {
        engine.op_log.lock().unwrap().push(format!(
            "GLTF_SKIN path={} skins={} joints={} skinned_prims={} max_influences=4",
            path_str, skin_count, joint_total, skinned_prims
        ));
    }
    if morph_prims > 0 {
        engine.op_log.lock().unwrap().push(format!(
            "GLTF_MORPH path={} morph_prims={} targets={} weight_channels={}",
            path_str, morph_prims, morph_targets_max, weight_channels
        ));
    }
    drop(st);

    let out = cx.object();
    let path_val = cx.string(&path_str);
    let _ = cx.set(out, "path", path_val);
    let _ = cx.set(out, "bytes", Val::num(scene_bytes as f64));
    let gen_val = cx.string(&generator);
    let _ = cx.set(out, "generator", gen_val);
    let parr = cx.array(&prims);
    let _ = cx.set(out, "prims", parr);
    let narr = cx.array(&nodes);
    let _ = cx.set(out, "nodes", narr);
    let mut anim_vals: Vec<Val<'a>> = Vec::with_capacity(anim_meta.len());
    for (name, dur) in anim_meta.iter() {
        let av = cx.object();
        let nv = cx.string(name);
        let _ = cx.set(av, "name", nv);
        let _ = cx.set(av, "duration", Val::num(*dur as f64));
        anim_vals.push(av);
    }
    let aarr = cx.array(&anim_vals);
    let _ = cx.set(out, "animations", aarr);
    let _ = cx.set(out, "duration", Val::num(anim_duration as f64));
    let _ = cx.set(out, "handle", Val::num(handle as f64));
    Ok(out)
}

fn glb_node_val<'a>(
    cx: &mut HostCtx<'a>,
    inst: &crate::glb::Inst,
    mesh: u32,
    color: [f32; 4],
    texture: u32,
    scale_scalar: bool,
) -> Val<'a> {
    let ov = cx.object();
    let name = cx.string(&inst.name);
    let _ = cx.set(ov, "name", name);
    let _ = cx.set(ov, "mesh", Val::num(mesh as f64));
    let pos = cx.array(&[
        Val::num(inst.pos[0] as f64),
        Val::num(inst.pos[1] as f64),
        Val::num(inst.pos[2] as f64),
    ]);
    let _ = cx.set(ov, "pos", pos);
    let rot = cx.array(&[
        Val::num(inst.rot[0] as f64),
        Val::num(inst.rot[1] as f64),
        Val::num(inst.rot[2] as f64),
    ]);
    let _ = cx.set(ov, "rot", rot);
    if scale_scalar {
        let _ = cx.set(ov, "scale", Val::num(inst.scale[0] as f64));
    } else {
        let scl = cx.array(&[
            Val::num(inst.scale[0] as f64),
            Val::num(inst.scale[1] as f64),
            Val::num(inst.scale[2] as f64),
        ]);
        let _ = cx.set(ov, "scale", scl);
    }
    let col = cx.array(&[
        Val::num(color[0] as f64),
        Val::num(color[1] as f64),
        Val::num(color[2] as f64),
        Val::num(color[3] as f64),
    ]);
    let _ = cx.set(ov, "color", col);
    let _ = cx.set(ov, "texture", Val::num(texture as f64));
    ov
}

/// __hw.gltfPose(handle, time, animation): sample one registered animated glb and return the node
/// descriptors (name, mesh, pos, rot, uniform scalar scale, color, texture). No material call here.
fn gltf_pose_op<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, engine: &Arc<Engine>) -> Result<Val<'a>, Val<'a>> {
    let handle_f = match args.get(0).as_f64() {
        Some(n) if n.is_finite() && n >= 1.0 && n.fract() == 0.0 && n <= u32::MAX as f64 => n,
        _ => return Err(cx.error("hw: gltfPose handle must be a positive integer from hw.kit.gltf")),
    };
    let handle = handle_f as u32;
    let time = match args.get(1).as_f64() {
        Some(n) if n.is_finite() => n as f32,
        _ => return Err(cx.error("hw: gltfPose time must be a finite number (seconds)")),
    };
    let av = args.get(2);
    let anim_kind = cx.type_of(av);
    let anim_index_num = if anim_kind == "number" {
        match av.as_f64() {
            Some(n) if n.is_finite() && n >= 0.0 && n.fract() == 0.0 => Some(n as usize),
            _ => return Err(cx.error("hw: gltfPose animation index must be a non-negative integer")),
        }
    } else if anim_kind == "string" {
        None
    } else if anim_kind == "undefined" || anim_kind == "null" {
        Some(0)
    } else {
        return Err(cx.error(
            "hw: gltfPose animation must be an animation index, a name string, or omitted",
        ));
    };
    let anim_name = if anim_kind == "string" {
        Some(cx.text(av).unwrap_or_default().to_string())
    } else {
        None
    };

    let mut st = engine.state.lock().unwrap();
    let State { gltf_assets, meshes, .. } = &mut *st;
    let Some(asset) = gltf_assets.get(&handle) else {
        return Err(cx.error(&format!(
            "hw: gltfPose unknown handle {handle} (only files with animations have a pose handle)"
        )));
    };
    let anim_idx = match anim_index_num {
        Some(i) => {
            if i >= asset.scene.animations.len() {
                return Err(cx.error(&format!(
                    "hw: gltfPose animation index {i} is out of range ({} animation(s))",
                    asset.scene.animations.len()
                )));
            }
            i
        }
        None => {
            let name = anim_name.unwrap_or_default();
            match asset.scene.animations.iter().position(|a| a.name == name) {
                Some(i) => i,
                None => {
                    return Err(cx.error(&format!("hw: gltfPose unknown animation name {name:?}")))
                }
            }
        }
    };
    let insts = asset
        .scene
        .pose(anim_idx, time)
        .map_err(|m| cx.error(&format!("hw: {m}")))?;
    if let Err(m) = apply_gltf_deform(&engine.gpu, &asset.scene, &asset.mesh_ids, &insts, meshes) {
        return Err(cx.error(&m));
    }
    let arr = gltf_insts_val(cx, &asset.scene, &asset.mesh_ids, &asset.tex_ids, &insts, "gltfPose")?;
    drop(st);
    Ok(arr)
}

fn gltf_insts_val<'a>(
    cx: &mut HostCtx<'a>,
    scene: &crate::glb::Scene,
    mesh_ids: &[u32],
    tex_ids: &[u32],
    insts: &[crate::glb::Inst],
    op_name: &str,
) -> Result<Val<'a>, Val<'a>> {
    let mut nodes: Vec<Val<'a>> = Vec::with_capacity(insts.len());
    for inst in insts.iter() {
        let mesh = match mesh_ids.get(inst.prim) {
            Some(m) => *m,
            None => {
                return Err(cx.error(&format!("hw: {op_name} primitive {} has no mesh", inst.prim)))
            }
        };
        let color = match scene.prims.get(inst.prim) {
            Some(p) => p.color,
            None => return Err(cx.error(&format!("hw: {op_name} primitive {} is out of range", inst.prim))),
        };
        let texture = tex_ids.get(inst.prim).copied().unwrap_or(0);
        nodes.push(glb_node_val(cx, inst, mesh, color, texture, true));
    }
    Ok(cx.array(&nodes))
}

/// __hw.gltfPoseBlend(handle, clips): blend 1..=8 animation clips into one pose and return node
/// descriptors using the same shape as gltfPose. CPU deform is applied once for the blended pose.
fn gltf_pose_blend_op<'a>(
    cx: &mut HostCtx<'a>,
    args: Args<'a>,
    engine: &Arc<Engine>,
) -> Result<Val<'a>, Val<'a>> {
    let handle_f = match args.get(0).as_f64() {
        Some(n) if n.is_finite() && n >= 1.0 && n.fract() == 0.0 && n <= u32::MAX as f64 => n,
        _ => {
            return Err(cx.error(
                "hw: gltfPoseBlend handle must be a positive integer from hw.kit.gltf",
            ))
        }
    };
    let handle = handle_f as u32;
    let clips_v = args.get(1);
    let n_clips = match cx.array_len(clips_v) {
        Some(n) if (1..=8).contains(&n) => n as usize,
        Some(n) => {
            return Err(cx.error(&format!("hw: gltfPoseBlend needs 1..=8 clips (got {n})")))
        }
        None => {
            return Err(cx.error(
                "hw: gltfPoseBlend clips must be an array of {animation, time, weight} objects",
            ))
        }
    };

    let mut st = engine.state.lock().unwrap();
    let State { gltf_assets, meshes, .. } = &mut *st;
    let Some(asset) = gltf_assets.get(&handle) else {
        return Err(cx.error(&format!(
            "hw: gltfPoseBlend unknown handle {handle} (only files with animations have a pose handle)"
        )));
    };
    if !asset.scene.is_animated() {
        return Err(cx.error(
            "hw: gltfPoseBlend requires an animated glb (static files have no animations)",
        ));
    }
    let mut clips: Vec<crate::glb::ClipRef> = Vec::with_capacity(n_clips);
    for i in 0..n_clips {
        let item = match cx.get_index(clips_v, i as u32) {
            Ok(v) => v,
            Err(_) => return Err(cx.error(&format!("hw: gltfPoseBlend clip {i} is not readable"))),
        };
        if cx.type_of(item) != "object" {
            return Err(cx.error(&format!(
                "hw: gltfPoseBlend clip {i} must be an object {{animation, time, weight}}"
            )));
        }
        let av = cx.get(item, "animation").unwrap_or(Val::undefined());
        let anim_kind = cx.type_of(av);
        let anim_index_num = if anim_kind == "number" {
            match av.as_f64() {
                Some(n) if n.is_finite() && n >= 0.0 && n.fract() == 0.0 => Some(n as usize),
                _ => {
                    return Err(cx.error(&format!(
                        "hw: gltfPoseBlend clip {i} animation index must be a non-negative integer"
                    )))
                }
            }
        } else if anim_kind == "string" {
            None
        } else if anim_kind == "undefined" || anim_kind == "null" {
            Some(0)
        } else {
            return Err(cx.error(&format!(
                "hw: gltfPoseBlend clip {i} animation must be an index, a name string, or omitted"
            )));
        };
        let anim_name = if anim_kind == "string" {
            Some(cx.text(av).unwrap_or_default().to_string())
        } else {
            None
        };
        let anim_idx = match anim_index_num {
            Some(idx) => {
                if idx >= asset.scene.animations.len() {
                    return Err(cx.error(&format!(
                        "hw: gltfPoseBlend animation index {idx} is out of range ({} animation(s))",
                        asset.scene.animations.len()
                    )));
                }
                idx
            }
            None => {
                let name = anim_name.unwrap_or_default();
                match asset.scene.animations.iter().position(|a| a.name == name) {
                    Some(idx) => idx,
                    None => {
                        return Err(cx.error(&format!(
                            "hw: gltfPoseBlend unknown animation name \"{name}\""
                        )))
                    }
                }
            }
        };
        let tv = cx.get(item, "time").unwrap_or(Val::undefined());
        let time = match tv.as_f64() {
            Some(n) if n.is_finite() => n as f32,
            _ => {
                return Err(cx.error(&format!(
                    "hw: gltfPoseBlend clip {i} time must be a finite number (seconds)"
                )))
            }
        };
        let wv = cx.get(item, "weight").unwrap_or(Val::undefined());
        let weight = match wv.as_f64() {
            Some(n) if n.is_finite() && n >= 0.0 => n as f32,
            _ => {
                return Err(cx.error(&format!(
                    "hw: gltfPoseBlend clip {i} weight must be a finite number >= 0"
                )))
            }
        };
        clips.push(crate::glb::ClipRef { anim: anim_idx, time, weight });
    }
    let insts = match asset.scene.pose_blend(&clips) {
        Ok(v) => v,
        Err(m) => return Err(cx.error(&format!("hw: {m}"))),
    };
    if let Err(m) = apply_gltf_deform(&engine.gpu, &asset.scene, &asset.mesh_ids, &insts, meshes) {
        return Err(cx.error(&m));
    }
    let arr = gltf_insts_val(
        cx,
        &asset.scene,
        &asset.mesh_ids,
        &asset.tex_ids,
        &insts,
        "gltfPoseBlend",
    )?;
    drop(st);
    Ok(arr)
}

/// Human-readable diagnostic: location + kind + message, with hints appended. Existing smoke
/// tests match substrings from the diagnostic message, so the message itself is preserved.
pub fn format_diagnostic(d: &Diagnostic) -> String {
    let mut s = match d.location {
        Some((line, col)) => format!("psychoscript failed at {line}:{col} ({}): {}", d.kind, d.message_lossy()),
        None => format!("psychoscript failed ({}): {}", d.kind, d.message_lossy()),
    };
    let hints = d.suggestions_lossy();
    if !hints.is_empty() {
        s.push_str(&format!(" [hint: {}]", hints.join("; ")));
    }
    s
}

pub fn run_script(engine: &Arc<Engine>, code: &str, typescript: bool) -> Result<ScriptReport, String> {
    let timeout_ms = engine.params.script_timeout_ms.unwrap_or(30_000);
    let limits = Limits {
        timeout_ms: Some(timeout_ms),
        max_output_bytes: Some(1_048_576),
        max_result_bytes: Some(65_536),
        max_heap_bytes: Some(268_435_456),
        max_source_bytes: Some(1_048_576),
        clock: Clock::ThreadCpu,
        slice_ms: Some(5_000),
        max_steps: Some(50_000_000),
        ..Limits::default()
    };
    let runtime = Runtime::make().extension(Hw { engine: engine.clone() }).limits(limits);
    // the kit prelude goes in front of the scene so hw.kit.* exists before the scene runs
    let program_text = format!("{PRELUDE}\n{code}");
    let prelude_lines = PRELUDE.matches('\n').count() as u32 + 1;
    let compiled = runtime
        .compile_with(
            &program_text,
            &CompileOptions::new().typescript(typescript).line_offset(prelude_lines),
        )
        .map_err(|d| format_diagnostic(&d))?;
    let program = runtime.program(&compiled, &ProgramOptions::new().typescript(typescript));
    let outcome = program.run().map_err(|interrupted| format!("psychoscript interrupted: {interrupted:?}"))?;
    let mut log_lines: Vec<String> = outcome.log_lines();
    for w in &outcome.warnings {
        log_lines.push(format!("psychoscript warning {}: {}", w.kind, w.message_lossy()));
    }
    if outcome.truncated {
        log_lines.push("psychoscript warning Truncated: output truncated at max_output_bytes".to_string());
    }
    // host notes (texture mip levels / format / budget) ride along after the scene's own console.log
    log_lines.extend(engine.op_log.lock().unwrap().drain(..));
    if let Err(diagnostic) = &outcome.result {
        return Err(format_diagnostic(diagnostic));
    }
    let st = engine.state.lock().unwrap();
    Ok(ScriptReport { rendered: st.frame_no, fails: st.fails.clone(), log_lines, texture_bytes: st.tex_bytes })
}

pub fn encode_mp4(out: &Path, fps: u32) -> Result<(u64, String), String> {
    let pattern = out.join("frame_%04d.png");
    let mp4 = out.join("anim.mp4");
    let status = Command::new("ffmpeg")
        .args([
            "-framerate",
            &fps.to_string(),
            "-i",
            &pattern.to_string_lossy(),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-y",
            &mp4.to_string_lossy(),
        ])
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::piped())
        .output()
        .map_err(|e| format!("ffmpeg spawn failed: {e}"))?;
    if !status.status.success() {
        let err = String::from_utf8_lossy(&status.stderr);
        let tail: String = err.lines().rev().take(4).collect::<Vec<_>>().join(" | ");
        return Err(format!("ffmpeg exited with {} ({tail})", status.status));
    }
    Ok((std::fs::metadata(&mp4).map(|m| m.len()).unwrap_or(0), mp4.to_string_lossy().into_owned()))
}

pub fn probe_mp4(mp4: &str) -> Result<(u64, String), String> {
    let out = Command::new("ffprobe")
        .args([
            "-v",
            "error",
            "-count_frames",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=nb_read_frames,r_frame_rate",
            "-of",
            "csv=p=0",
            mp4,
        ])
        .output()
        .map_err(|e| format!("ffprobe spawn failed: {e}"))?;
    if !out.status.success() {
        return Err(format!("ffprobe failed: {}", String::from_utf8_lossy(&out.stderr)));
    }
    let text = String::from_utf8_lossy(&out.stdout).trim().to_string();
    let mut fps = String::from("?");
    let mut frames: u64 = 0;
    for part in text.split(',').map(|p| p.trim()) {
        if part.contains('/') {
            fps = part.to_string();
        } else if let Ok(n) = part.parse::<u64>() {
            frames = n;
        }
    }
    Ok((frames, fps))
}

#[cfg(test)]
mod tests {
    use super::{blend_sort_order, format_diagnostic, ClayCfg, FinishCfg, MatCfg, OutlineCfg, ToonCfg};
    use psychoscript::{Diagnostic, DiagnosticKind};

    #[test]
    fn diagnostic_format_location_kind_message_and_hint() {
        let d = Diagnostic {
            kind: DiagnosticKind::ExecutionFailure,
            message: "ReferenceError: intentional failure".into(),
            location: Some((3, 7)),
            suggestions: Vec::new(),
        };
        let s = format_diagnostic(&d);
        assert_eq!(s, "psychoscript failed at 3:7 (ExecutionFailure): ReferenceError: intentional failure");
        assert!(s.contains("intentional failure"));
        let mut d2 = Diagnostic {
            kind: DiagnosticKind::ParseError,
            message: "unexpected token".into(),
            location: None,
            suggestions: Vec::new(),
        };
        assert_eq!(format_diagnostic(&d2), "psychoscript failed (ParseError): unexpected token");
        d2.suggestions = vec!["did you mean x?".into(), "check line 2".into()];
        assert_eq!(
            format_diagnostic(&d2),
            "psychoscript failed (ParseError): unexpected token [hint: did you mean x?; check line 2]"
        );
    }

    /// CPU mirror of clay_toon (WGSL §2.1): s = max(softness, 0.0001), t = clamp(x,0,1)*bands,
    /// smoothstep((0.5-s)..(0.5+s), frac(t)).
    fn clay_toon_cpu(x: f32, bands: f32, softness: f32) -> f32 {
        let s = softness.max(0.0001);
        let q = x.clamp(0.0, 1.0);
        let t = q * bands;
        let f = t.floor();
        let fr = t - f;
        let lo = 0.5 - s;
        let hi = 0.5 + s;
        let raw = ((fr - lo) / (hi - lo)).clamp(0.0, 1.0);
        let ss = raw * raw * (3.0 - 2.0 * raw);
        (f + ss) / bands
    }

    fn clay_hash_cpu(i: [i32; 3]) -> u32 {
        let mut h = (i[0] as u32).wrapping_mul(374761393);
        h = (h.wrapping_add((i[1] as u32).wrapping_mul(668265263))) ^ (h >> 13);
        h = (h.wrapping_mul(1274126177)) ^ (h >> 16);
        h = h.wrapping_add((i[2] as u32).wrapping_mul(2147483647));
        h = (h ^ (h >> 15)).wrapping_mul(2246822519);
        h = h ^ (h >> 13);
        h
    }

    fn clay_hashf_cpu(i: [i32; 3]) -> f32 {
        (clay_hash_cpu(i) >> 8) as f32 / 16777215.0
    }

    fn clay_noise_cpu(p: [f32; 3]) -> f32 {
        let fl = [p[0].floor(), p[1].floor(), p[2].floor()];
        let f = [p[0] - fl[0], p[1] - fl[1], p[2] - fl[2]];
        let i = [fl[0] as i32, fl[1] as i32, fl[2] as i32];
        let u = [f[0] * f[0] * (3.0 - 2.0 * f[0]), f[1] * f[1] * (3.0 - 2.0 * f[1]), f[2] * f[2] * (3.0 - 2.0 * f[2])];
        let c = |dx: i32, dy: i32, dz: i32| clay_hashf_cpu([i[0] + dx, i[1] + dy, i[2] + dz]);
        let mix = |a: f32, b: f32, t: f32| a + (b - a) * t;
        let x00 = mix(c(0, 0, 0), c(1, 0, 0), u[0]);
        let x10 = mix(c(0, 1, 0), c(1, 1, 0), u[0]);
        let x01 = mix(c(0, 0, 1), c(1, 0, 1), u[0]);
        let x11 = mix(c(0, 1, 1), c(1, 1, 1), u[0]);
        let y0 = mix(x00, x10, u[1]);
        let y1 = mix(x01, x11, u[1]);
        mix(y0, y1, u[2])
    }

    #[test]
    fn clay_toon_levels_and_boundaries() {
        let (bands, soft) = (3.0f32, 0.05f32);
        assert!((clay_toon_cpu(0.05, bands, soft) - 0.0).abs() < 1e-6);
        assert!((clay_toon_cpu(0.40, bands, soft) - 1.0 / 3.0).abs() < 1e-6);
        assert!((clay_toon_cpu(0.75, bands, soft) - 2.0 / 3.0).abs() < 1e-6);
        assert!((clay_toon_cpu(0.99, bands, soft) - 1.0).abs() < 1e-6);
        // band midpoints (t = k + 0.5): smoothstep is exactly 0.5
        assert!((clay_toon_cpu(1.0 / 6.0, bands, soft) - 0.5 / 3.0).abs() < 1e-5);
        assert!((clay_toon_cpu(0.5, bands, soft) - 1.5 / 3.0).abs() < 1e-5);
        assert!((clay_toon_cpu(5.0 / 6.0, bands, soft) - 2.5 / 3.0).abs() < 1e-5);
        // clamping outside 0..=1
        assert!((clay_toon_cpu(-1.0, bands, soft) - 0.0).abs() < 1e-6);
        assert!((clay_toon_cpu(2.0, bands, soft) - 1.0).abs() < 1e-6);
        // wider softness spreads the transition (value at t=0.3 moves above the hard level 0)
        let narrow = clay_toon_cpu(0.1, bands, 0.05);
        let wide = clay_toon_cpu(0.1, bands, 0.5);
        assert!(narrow.abs() < 1e-6);
        assert!(wide > 0.05 && wide < 0.1);
    }

    #[test]
    fn clay_hash_noise_deterministic_and_bounded() {
        assert_eq!(clay_hash_cpu([1, 2, 3]), clay_hash_cpu([1, 2, 3]));
        assert_ne!(clay_hash_cpu([1, 2, 3]), clay_hash_cpu([3, 2, 1]));
        for i in -3..=3 {
            for j in -3..=3 {
                let h = clay_hashf_cpu([i, j, -i]);
                assert!((0.0..=1.0).contains(&h), "hashf out of range: {h}");
            }
        }
        let pts = [
            [0.0f32, 0.0, 0.0],
            [0.25, 0.5, 0.75],
            [-1.3, 2.7, 0.1],
            [4.95, -0.2, 3.33],
            [12.1, 7.7, -9.9],
        ];
        for p in pts {
            let a = clay_noise_cpu(p);
            let b = clay_noise_cpu(p);
            assert_eq!(a, b, "noise must be deterministic at {p:?}");
            assert!((0.0..=1.0).contains(&a), "noise out of range at {p:?}: {a}");
        }
        // varies across lattice cells
        assert_ne!(clay_noise_cpu([0.25, 0.5, 0.75]), clay_noise_cpu([2.25, 0.5, 0.75]));
    }

    #[test]
    fn finish_and_outline_defaults_and_on() {
        let oc = OutlineCfg::default();
        assert_eq!(oc.width, 2);
        assert_eq!(oc.color, [0.08f32, 0.07, 0.10]);
        assert_eq!(oc.threshold, 0.08);
        let fc = FinishCfg::default();
        assert_eq!(fc.aa, 1);
        assert_eq!(fc.outline, None);
        assert!(!fc.on());
        assert!(FinishCfg { aa: 2, outline: None }.on());
        assert!(FinishCfg { aa: 1, outline: Some(oc) }.on());
        assert!(FinishCfg { aa: 4, outline: None }.on());
        assert!(!FinishCfg { aa: 1, outline: None }.on());
    }

    #[test]
    fn clay_cfg_defaults_and_uniform() {
        let d = ClayCfg::default();
        assert!(!d.toon.on && !d.clay.on);
        assert_eq!(d.toon, ToonCfg { on: false, bands: 3.0, softness: 0.12 });
        assert_eq!(d.clay, MatCfg { on: false, grain: 0.25, grain_scale: 9.0, wrap: 0.35, rim: 0.15 });
        assert_eq!(d.uniform(), [0.0, 0.0, 3.0, 0.12, 0.0, 0.0, 9.0, 0.0]);
        let toon_only = ClayCfg { toon: ToonCfg { on: true, bands: 4.0, softness: 0.05 }, ..d };
        assert!(toon_only.style_on());
        assert_eq!(toon_only.uniform(), [1.0, 1.0, 4.0, 0.05, 0.0, 0.0, 9.0, 0.0]);
        let clay_on = ClayCfg { clay: MatCfg { on: true, grain: 0.3, grain_scale: 9.0, wrap: 0.5, rim: 0.2 }, ..d };
        assert_eq!(clay_on.uniform(), [1.0, 0.0, 3.0, 0.12, 0.5, 0.3, 9.0, 0.2]);
    }

    #[test]
    fn blend_sort_empty_and_single() {
        assert_eq!(blend_sort_order(&[]), Vec::<usize>::new());
        assert_eq!(blend_sort_order(&[(7, 1.5)]), vec![7]);
    }

    #[test]
    fn blend_sort_far_first() {
        let entries = [(0, 1.0f32), (1, 5.0), (2, 3.0), (3, 5.0)];
        assert_eq!(blend_sort_order(&entries), vec![1, 3, 2, 0]);
    }

    #[test]
    fn blend_sort_tie_breaks_by_index() {
        let entries = [(4, 2.0f32), (1, 2.0), (3, 2.0), (0, 2.0)];
        assert_eq!(blend_sort_order(&entries), vec![0, 1, 3, 4]);
    }

    #[test]
    fn blend_sort_uses_total_cmp() {
        let entries = [(0, -0.0f32), (1, 0.0f32), (2, -1.0f32)];
        assert_eq!(blend_sort_order(&entries), vec![1, 0, 2]);
    }
}