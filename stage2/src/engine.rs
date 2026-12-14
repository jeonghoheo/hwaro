// Stage 2 renderer: copied from stage1/src/main.rs (persistent device, frame loop, ffmpeg encode).
// stage1 is untouched; the difference is that instance/adapter/device/pipeline live for the life of
// the daemon and each job gets a fresh scene state on top of that same device.
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc;
use std::sync::{Arc, Mutex};

use psychoscript::{Args, Extension, HostCtx, HostFunction, HostValue, ProgramOptions, Run, Runtime, Val};

use crate::store::{Params, TEXTURE_CAP_BYTES};

pub type Progress = Arc<dyn Fn(u32) + Send + Sync>;

const WGSL: &str = r#"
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
"#;

#[derive(Clone, Debug)]
struct Tri {
    verts: [f64; 6],
    color: [f32; 4],
}

struct Canvas {
    w: u32,
    h: u32,
    clear: [f32; 4],
    tris: Vec<Tri>,
    texture: wgpu::Texture,
    view: wgpu::TextureView,
    readback: wgpu::Buffer,
    vbuf: Option<wgpu::Buffer>,
    vbuf_size: u64,
    padded: usize,
    bytes: u64,
}

pub struct Gpu {
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
    pub pipeline: wgpu::RenderPipeline,
    pub adapter: String,
    pub backend: String,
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
            label: Some("tri"),
            source: wgpu::ShaderSource::Wgsl(WGSL.into()),
        });
        let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("tri"),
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
            depth_stencil: None,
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
        Ok(Gpu { device, queue, pipeline, adapter: info.name, backend: format!("{:?}", info.backend) })
    }
}

#[derive(Default)]
struct State {
    canvases: BTreeMap<u32, Canvas>,
    next_id: u32,
    frame_no: u32,
    fails: Vec<u32>,
    tex_bytes: u64,
}

pub struct Engine {
    gpu: Arc<Gpu>,
    pub out_dir: PathBuf,
    pub frames: u32,
    pub seed: u64,
    pub params: Params,
    pub job_id: String,
    state: Mutex<State>,
    progress: Progress,
    /// Set by the daemon's `cancel` op; only ever read between frames (frame boundary).
    cancel: Arc<AtomicBool>,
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
        Engine { gpu, out_dir, frames: params.frames, seed, params, job_id, state: Mutex::new(State::default()), progress, cancel }
    }

    /// Frame boundary: the only place a running job is allowed to stop.
    pub fn canceled(&self) -> bool {
        self.cancel.load(Ordering::SeqCst)
    }

    pub fn texture_bytes(&self) -> u64 {
        self.state.lock().unwrap().tex_bytes
    }
}

struct Hw {
    engine: Arc<Engine>,
}

impl Extension for Hw {
    fn globals(&self, _run: &Run) -> Vec<(String, HostValue)> {
        let e1 = self.engine.clone();
        let e2 = self.engine.clone();
        let e3 = self.engine.clone();
        let e4 = self.engine.clone();
        let e5 = self.engine.clone();
        let p = &self.engine.params;
        vec![
            (
                "hw".to_string(),
                HostValue::Object(vec![
                    ("canvas".into(), HostFunction::direct(move |cx, args| canvas(cx, args, &e1)).into()),
                    ("reset".into(), HostFunction::direct(move |cx, args| reset(cx, args, &e2)).into()),
                    ("tri".into(), HostFunction::direct(move |cx, args| tri(cx, args, &e3)).into()),
                    ("frames".into(), HostFunction::direct(move |cx, args| frames(cx, args, &e4)).into()),
                    ("renderFramePng".into(), HostFunction::direct(move |cx, args| render_frame_png(cx, args, &e5)).into()),
                ]),
            ),
            // session snapshot input: code + data + seed (design §4)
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

    // per-canvas texture budget, same 64MB cap the submit-time admission check uses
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
        Canvas { w, h, clear, tris: Vec::new(), texture, view, readback, vbuf: None, vbuf_size: 0, padded, bytes },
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
    let corner_ok = matches(report.corner, report.clear, 2.0);
    let center_ok = matches(report.center, report.tri_color, 2.0);
    let out = cx.object();
    let _ = cx.set(out, "ok", Val::bool(corner_ok && center_ok));
    let _ = cx.set(out, "t", Val::num(report.t as f64));
    let _ = cx.set(out, "bytes", Val::num(report.bytes as f64));
    let path_val = cx.string(&report.path);
    let _ = cx.set(out, "path", path_val);
    Ok(out)
}

struct FrameReport {
    t: u32,
    path: String,
    bytes: u64,
    corner: [u8; 4],
    center: [u8; 4],
    clear: [f32; 4],
    tri_color: [f32; 4],
}

fn do_render(engine: &Engine, id: u32, pattern: &str) -> Result<FrameReport, String> {
    let mut st = engine.state.lock().unwrap();
    let t = st.frame_no;
    let Some(cv) = st.canvases.get_mut(&id) else {
        return Err(format!("renderFramePng on unknown canvas {id}"));
    };
    let (w, h, padded) = (cv.w, cv.h, cv.padded);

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

    let mut encoder = engine.gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("frame") });
    {
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("frame"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &cv.view,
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
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
        pass.set_pipeline(&engine.gpu.pipeline);
        if vertex_count > 0 {
            pass.set_vertex_buffer(0, vbuf.slice(..));
            pass.draw(0..vertex_count, 0..1);
        }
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

    let clear = cv.clear;
    let tri_color = cv.tris.last().map(|tri| tri.color).unwrap_or([0.0; 4]);
    let corner = pixel(&rgba, w, 0, 0);
    let center = pixel(&rgba, w, w / 2, h / 2);

    let path = engine.out_dir.join(frame_name(pattern, t));
    let path_str = path.to_string_lossy().into_owned();
    let bytes = encode_png(&path, w, h, &rgba)?;

    if !(matches(corner, clear, 2.0) && matches(center, tri_color, 2.0)) {
        st.fails.push(t);
    }
    st.frame_no += 1;
    Ok(FrameReport { t, path: path_str, bytes, corner, center, clear, tri_color })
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

fn encode_png(path: &Path, w: u32, h: u32, rgba: &[u8]) -> Result<u64, String> {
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

fn quantize(c: [f32; 4]) -> [f64; 4] {
    [
        (c[0] as f64 * 255.0).round(),
        (c[1] as f64 * 255.0).round(),
        (c[2] as f64 * 255.0).round(),
        (c[3] as f64 * 255.0).round(),
    ]
}

fn matches(got: [u8; 4], expected: [f32; 4], tol: f64) -> bool {
    let want = quantize(expected);
    (0..4).all(|i| (got[i] as f64 - want[i]).abs() <= tol)
}

pub struct ScriptReport {
    pub rendered: u32,
    pub fails: Vec<u32>,
    pub log_lines: Vec<String>,
    pub texture_bytes: u64,
}

/// Runs one session's code against the shared device. A fresh Runtime per job keeps sessions isolated.
pub fn run_script(engine: &Arc<Engine>, code: &str) -> Result<ScriptReport, String> {
    let runtime = Runtime::make().extension(Hw { engine: engine.clone() });
    let program = runtime.program(code, &ProgramOptions::new());
    let outcome = program.run().map_err(|interrupted| format!("psychoscript interrupted: {interrupted:?}"))?;
    let log_lines: Vec<String> = outcome.log_lines().iter().map(|l| l.to_string()).collect();
    if let Err(diagnostic) = &outcome.result {
        return Err(format!("psychoscript failed: {diagnostic:?}"));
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
