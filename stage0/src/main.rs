// Stage 0 spike: Psychoscript host ops -> wgpu (Metal) -> PNG readback.
// Scope: /Users/heojeongho/Desktop/My/hwaro/stage0 only.

use std::collections::BTreeMap;
use std::sync::mpsc;
use std::sync::{Arc, Mutex};

use psychoscript::{Args, Extension, HostCtx, HostFunction, HostValue, ProgramOptions, Run, Runtime, Val};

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

#[derive(Clone, Debug)]
struct Canvas {
    w: u32,
    h: u32,
    clear: [f32; 4],
    tris: Vec<Tri>,
}

#[derive(Clone, Debug)]
struct Frame {
    w: u32,
    h: u32,
    clear: [f32; 4],
    tri_color: [f32; 4],
    rgba: Vec<u8>,
    path: String,
    bytes: u64,
}

#[derive(Default)]
struct Scene {
    canvases: BTreeMap<u32, Canvas>,
    next_id: u32,
    last: Option<Frame>,
}

struct Hw {
    scene: Arc<Mutex<Scene>>,
}

impl Extension for Hw {
    fn globals(&self, _run: &Run) -> Vec<(String, HostValue)> {
        vec![("hw".to_string(), hw_namespace(self.scene.clone()))]
    }
}

fn hw_namespace(scene: Arc<Mutex<Scene>>) -> HostValue {
    let s1 = scene.clone();
    let s2 = scene.clone();
    let s3 = scene;
    HostValue::Object(vec![
        (
            "canvas".into(),
            HostFunction::direct(move |cx, args| canvas(cx, args, &s1)).into(),
        ),
        (
            "tri".into(),
            HostFunction::direct(move |cx, args| tri(cx, args, &s2)).into(),
        ),
        (
            "renderPng".into(),
            HostFunction::direct(move |cx, args| render_png(cx, args, &s3)).into(),
        ),
    ])
}

fn num_at<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, what: &str) -> Result<f64, Val<'a>> {
    match v.as_f64() {
        Some(n) if n.is_finite() => Ok(n),
        _ => Err(cx.error(&format!("hw: {what} must be a finite number"))),
    }
}

fn nums_at<'a>(cx: &mut HostCtx<'a>, v: Val<'a>, n: usize, what: &str) -> Result<Vec<f64>, Val<'a>> {
    let len = cx.array_len(v);
    if let Some(len) = len {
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

fn canvas<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, scene: &Arc<Mutex<Scene>>) -> Result<Val<'a>, Val<'a>> {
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
    let mut guard = scene.lock().unwrap();
    guard.next_id += 1;
    let id = guard.next_id;
    guard.canvases.insert(
        id,
        Canvas {
            w: w as u32,
            h: h as u32,
            clear,
            tris: Vec::new(),
        },
    );
    Ok(Val::num(id as f64))
}

fn tri<'a>(cx: &mut HostCtx<'a>, args: Args<'a>, scene: &Arc<Mutex<Scene>>) -> Result<Val<'a>, Val<'a>> {
    let id = num_at(cx, args.get(0), "tri canvas id")? as u32;
    let verts = nums_at(cx, args.get(1), 6, "tri vertices")?;
    let color = nums_at(cx, args.get(2), 4, "tri color")?;
    let mut guard = scene.lock().unwrap();
    let Some(cv) = guard.canvases.get_mut(&id) else {
        return Err(cx.error(&format!("hw: tri on unknown canvas {id}")));
    };
    let mut v = [0.0f64; 6];
    v.copy_from_slice(&verts);
    cv.tris.push(Tri {
        verts: v,
        color: [color[0] as f32, color[1] as f32, color[2] as f32, color[3] as f32],
    });
    Ok(Val::undefined())
}

fn render_png<'a>(
    cx: &mut HostCtx<'a>,
    args: Args<'a>,
    scene: &Arc<Mutex<Scene>>,
) -> Result<Val<'a>, Val<'a>> {
    let id = num_at(cx, args.get(0), "renderPng canvas id")? as u32;
    let path = match cx.text(args.get(1)) {
        Some(text) => text.into_owned(),
        None => return Err(cx.error("hw: renderPng path must be a string")),
    };
    let sink = args.get(2);
    let has_sink = cx.type_of(sink) != "undefined";

    let cv = {
        let guard = scene.lock().unwrap();
        match guard.canvases.get(&id) {
            Some(cv) => cv.clone(),
            None => return Err(cx.error(&format!("hw: renderPng on unknown canvas {id}"))),
        }
    };

    let rgba = match render(&cv) {
        Ok(rgba) => rgba,
        Err(message) => return Err(cx.error(&format!("hw: render failed: {message}"))),
    };
    let expect = (cv.w as usize) * (cv.h as usize) * 4;
    if rgba.len() != expect {
        return Err(cx.error(&format!("hw: readback size {} != {expect}", rgba.len())));
    }

    if has_sink {
        let Some(slice) = cx.bytes_mut(sink) else {
            return Err(cx.error("hw: renderPng sink must be a Uint8Array, ArrayBuffer or DataView"));
        };
        if slice.len() < expect {
            let got = slice.len();
            return Err(cx.error(&format!("hw: renderPng sink needs {expect} bytes, got {got}")));
        }
        slice[..expect].copy_from_slice(&rgba);
    }

    if let Some(parent) = std::path::Path::new(&path).parent() {
        if !parent.as_os_str().is_empty() {
            if let Err(e) = std::fs::create_dir_all(parent) {
                return Err(cx.error(&format!("hw: cannot create {}: {e}", parent.display())));
            }
        }
    }
    let bytes = match encode_png(&path, cv.w, cv.h, &rgba) {
        Ok(bytes) => bytes,
        Err(message) => return Err(cx.error(&format!("hw: PNG encoding failed: {message}"))),
    };

    let tri_color = cv.tris.last().map(|t| t.color).unwrap_or([0.0; 4]);
    {
        let mut guard = scene.lock().unwrap();
        guard.last = Some(Frame {
            w: cv.w,
            h: cv.h,
            clear: cv.clear,
            tri_color,
            rgba,
            path: path.clone(),
            bytes,
        });
    }

    let out = cx.object();
    let _ = cx.set(out, "ok", Val::bool(true));
    let _ = cx.set(out, "w", Val::num(cv.w as f64));
    let _ = cx.set(out, "h", Val::num(cv.h as f64));
    let path_val = cx.string(&path);
    let _ = cx.set(out, "path", path_val);
    let _ = cx.set(out, "bytes", Val::num(bytes as f64));
    Ok(out)
}

fn encode_png(path: &str, w: u32, h: u32, rgba: &[u8]) -> Result<u64, String> {
    let file = std::fs::File::create(path).map_err(|e| e.to_string())?;
    let mut encoder = png::Encoder::new(std::io::BufWriter::new(file), w, h);
    encoder.set_color(png::ColorType::Rgba);
    encoder.set_depth(png::BitDepth::Eight);
    let mut writer = encoder.write_header().map_err(|e| e.to_string())?;
    writer.write_image_data(rgba).map_err(|e| e.to_string())?;
    writer.finish().map_err(|e| e.to_string())?;
    Ok(std::fs::metadata(path).map(|m| m.len()).unwrap_or(0))
}

fn decode_png_rgba(path: &str) -> Result<(u32, u32, Vec<u8>), String> {
    let file = std::io::BufReader::new(std::fs::File::open(path).map_err(|e| e.to_string())?);
    let decoder = png::Decoder::new(file);
    let mut reader = decoder.read_info().map_err(|e| e.to_string())?;
    let (w, h) = { let info = reader.info(); (info.width, info.height) };
    let size = reader.output_buffer_size().ok_or("PNG output size overflow")?;
    let mut buf = vec![0u8; size];
    let out = reader.next_frame(&mut buf).map_err(|e| e.to_string())?;
    buf.truncate(out.buffer_size());
    Ok((w, h, buf))
}

fn ndc(x: f64, y: f64, w: u32, h: u32) -> [f32; 2] {
    let nx = (x / w as f64) * 2.0 - 1.0;
    let ny = 1.0 - (y / h as f64) * 2.0;
    [nx as f32, ny as f32]
}

fn render(cv: &Canvas) -> Result<Vec<u8>, String> {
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
        label: Some("stage0"),
        required_features: wgpu::Features::empty(),
        required_limits: adapter.limits(),
        default_queue: wgpu::QueueDescriptor { label: Some("stage0") },
        experimental_features: wgpu::ExperimentalFeatures::disabled(),
        memory_hints: wgpu::MemoryHints::default(),
        trace: wgpu::Trace::Off,
    }))
    .map_err(|e| format!("no device: {e}"))?;

    let w = cv.w;
    let h = cv.h;
    let format = wgpu::TextureFormat::Rgba8Unorm;
    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("frame"),
        size: wgpu::Extent3d {
            width: w,
            height: h,
            depth_or_array_layers: 1,
        },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
        texture_binding_view_dimension: None,
    });
    let view = texture.create_view(&wgpu::TextureViewDescriptor::default());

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
                    wgpu::VertexAttribute {
                        format: wgpu::VertexFormat::Float32x2,
                        offset: 0,
                        shader_location: 0,
                    },
                    wgpu::VertexAttribute {
                        format: wgpu::VertexFormat::Float32x4,
                        offset: 8,
                        shader_location: 1,
                    },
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

    let mut vertices: Vec<u8> = Vec::new();
    for t in &cv.tris {
        for i in 0..3 {
            let p = ndc(t.verts[i * 2], t.verts[i * 2 + 1], w, h);
            for f in [p[0], p[1], t.color[0], t.color[1], t.color[2], t.color[3]] {
                vertices.extend_from_slice(&f.to_le_bytes());
            }
        }
    }
    let vertex_count = (cv.tris.len() * 3) as u32;
    let vertex_buffer = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("vertices"),
        size: vertices.len().max(24) as u64,
        usage: wgpu::BufferUsages::VERTEX | wgpu::BufferUsages::COPY_DST,
        mapped_at_creation: false,
    });
    if !vertices.is_empty() {
        queue.write_buffer(&vertex_buffer, 0, &vertices);
    }

    let unpadded = (w * 4) as usize;
    let padded = (unpadded + 255) & !255;
    let readback = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("readback"),
        size: (padded * h as usize) as u64,
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });

    let mut encoder = device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
        label: Some("frame"),
    });
    {
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("frame"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &view,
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
        pass.set_pipeline(&pipeline);
        if vertex_count > 0 {
            pass.set_vertex_buffer(0, vertex_buffer.slice(..));
            pass.draw(0..vertex_count, 0..1);
        }
    }
    encoder.copy_texture_to_buffer(
        wgpu::TexelCopyTextureInfo {
            texture: &texture,
            mip_level: 0,
            origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        wgpu::TexelCopyBufferInfo {
            buffer: &readback,
            layout: wgpu::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(padded as u32),
                rows_per_image: Some(h),
            },
        },
        wgpu::Extent3d {
            width: w,
            height: h,
            depth_or_array_layers: 1,
        },
    );
    queue.submit(Some(encoder.finish()));

    let (tx, rx) = mpsc::channel();
    readback.slice(..).map_async(wgpu::MapMode::Read, move |r| {
        let _ = tx.send(r);
    });
    device
        .poll(wgpu::PollType::Wait {
            submission_index: None,
            timeout: None,
        })
        .map_err(|e| format!("poll failed: {e}"))?;
    rx.recv()
        .map_err(|_| "map callback dropped".to_string())?
        .map_err(|e| format!("map failed: {e}"))?;

    let mut out = Vec::with_capacity(unpadded * h as usize);
    {
        let mapped = readback
            .slice(..)
            .get_mapped_range()
            .map_err(|e| format!("mapped range: {e}"))?;
        for row in 0..h as usize {
            let start = row * padded;
            out.extend_from_slice(&mapped[start..start + unpadded]);
        }
    }
    readback.unmap();
    if !info.name.is_empty() {
        eprintln!(
            "render: adapter={} backend={:?} {}x{}",
            info.name, info.backend, w, h
        );
    }
    Ok(out)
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

fn main() {
    let code = match std::fs::read_to_string("scripts/tri.js") {
        Ok(code) => code,
        Err(e) => {
            eprintln!("cannot read scripts/tri.js: {e}");
            std::process::exit(1);
        }
    };
    let scene = Arc::new(Mutex::new(Scene::default()));
    let runtime = Runtime::make().extension(Hw { scene: scene.clone() });
    let program = runtime.program(code.as_str(), &ProgramOptions::new());
    let outcome = match program.run() {
        Ok(outcome) => outcome,
        Err(interrupted) => {
            eprintln!("PSYCHOSCRIPT INTERRUPTED: {interrupted:?}");
            std::process::exit(1);
        }
    };
    for line in outcome.log_lines() {
        println!("js> {line}");
    }
    if let Err(diagnostic) = &outcome.result {
        eprintln!("PSYCHOSCRIPT FAIL: {diagnostic:?}");
        std::process::exit(1);
    }
    eprintln!("script: ok (JS returned)");

    let frame = {
        let guard = scene.lock().unwrap();
        guard.last.clone()
    };
    let Some(frame) = frame else {
        eprintln!("FRAME FAIL: renderPng never ran");
        std::process::exit(1);
    };

    let mut failed = false;
    let corner = pixel(&frame.rgba, frame.w, 0, 0);
    let center = pixel(&frame.rgba, frame.w, frame.w / 2, frame.h / 2);

    if matches(corner, frame.clear, 2.0) {
        println!("CLEAR OK  pixel(0,0)={corner:?} js_clear={:?}", quantize(frame.clear));
    } else {
        println!("CLEAR FAIL pixel(0,0)={corner:?} js_clear={:?}", quantize(frame.clear));
        failed = true;
    }
    if matches(center, frame.tri_color, 2.0) {
        println!(
            "TRI OK    pixel({},{})={center:?} js_tri_color={:?}",
            frame.w / 2,
            frame.h / 2,
            quantize(frame.tri_color)
        );
    } else {
        println!(
            "TRI FAIL  pixel({},{})={center:?} js_tri_color={:?}",
            frame.w / 2,
            frame.h / 2,
            quantize(frame.tri_color)
        );
        failed = true;
    }
    println!(
        "PNG {} {}x{} {} bytes",
        frame.path, frame.w, frame.h, frame.bytes
    );
    match decode_png_rgba(&frame.path) {
        Ok((dw, dh, decoded))
            if dw == frame.w && dh == frame.h && decoded == frame.rgba =>
        {
            println!("PNG MATCH    decoded {}x{} {} bytes == readback", dw, dh, decoded.len());
        }
        Ok((dw, dh, decoded)) => {
            println!(
                "PNG MISMATCH decoded={}x{} {} bytes vs readback={}x{} {} bytes",
                dw, dh, decoded.len(), frame.w, frame.h, frame.rgba.len()
            );
            failed = true;
        }
        Err(e) => {
            println!("PNG MISMATCH decode of {} failed: {e}", frame.path);
            failed = true;
        }
    }
    if failed {
        std::process::exit(1);
    }
}
