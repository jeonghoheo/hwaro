// stage10 verification helper (Rust, no external interpreter):
//   mcp_stage10 mcp <hwarod> <root>
//       Drives `hwarod mcp` over stdio JSON-RPC: tools/list schema+descriptions,
//       hwaro_render(width=320,height=240,frames=4,contact_sheet={tiles:4,tile_width:64,cols:2}),
//       result.json / hwaro_result field checks, and failed-job isError/ok=false/poll-free note.
//   mcp_stage10 sheet <sheet.png> <artifacts_dir> <frames> <tiles_cfg> <tile_width_cfg> <cols_cfg>
//       Decodes the sheet + selected frame PNGs and checks every tile pixel against the nearest
//       neighbour formula (error 0), plus result.json contact_sheet fields and frame_pattern.
//   mcp_stage10 pixel <png> <x> <y> <r> <g> <b> [tol]
//       Checks one RGB pixel against an expected colour.
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Read, Write};
use std::os::unix::net::UnixStream;
use std::path::Path;
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::time::{Duration, Instant};

fn decode_png(path: &Path) -> Result<(u32, u32, Vec<u8>), String> {
    let bytes = std::fs::read(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let mut dec = png::Decoder::new(std::io::Cursor::new(bytes));
    dec.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = dec
        .read_info()
        .map_err(|e| format!("decode {}: {e}", path.display()))?;
    let need = reader
        .output_buffer_size()
        .ok_or_else(|| format!("decode {}: no output buffer", path.display()))?;
    let mut buf = vec![0u8; need];
    let info = reader
        .next_frame(&mut buf)
        .map_err(|e| format!("decode {}: {e}", path.display()))?;
    if info.bit_depth != png::BitDepth::Eight {
        return Err(format!("decode {}: not 8-bit", path.display()));
    }
    let (w, h) = (info.width, info.height);
    let px = &buf[..info.line_size * h as usize];
    let rgba: Vec<u8> = match info.color_type {
        png::ColorType::Rgba => px.to_vec(),
        png::ColorType::Rgb => px
            .chunks_exact(3)
            .flat_map(|p| [p[0], p[1], p[2], 255])
            .collect(),
        png::ColorType::Grayscale => px.iter().flat_map(|v| [*v, *v, *v, 255]).collect(),
        png::ColorType::GrayscaleAlpha => px
            .chunks_exact(2)
            .flat_map(|p| [p[0], p[0], p[0], 255])
            .collect(),
        png::ColorType::Indexed => {
            return Err(format!("decode {}: indexed PNG unsupported", path.display()))
        }
    };
    Ok((w, h, rgba))
}

fn pixel_cmd(args: &[String]) -> i32 {
    if args.len() < 7 {
        eprintln!("pixel needs <png> <x> <y> <r> <g> <b> [tol]");
        return 64;
    }
    let path = Path::new(&args[0]);
    let x: u32 = match args[1].parse() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("pixel x: {e}");
            return 64;
        }
    };
    let y: u32 = match args[2].parse() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("pixel y: {e}");
            return 64;
        }
    };
    let want: Vec<u32> = match args[3..6].iter().map(|s| s.parse::<u32>()).collect::<Result<Vec<_>, _>>() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("pixel rgb: {e}");
            return 64;
        }
    };
    let tol: i64 = args
        .get(6)
        .and_then(|s| s.parse::<i64>().ok())
        .unwrap_or(4)
        .max(0);
    let (w, h, rgba) = match decode_png(path) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("PIXEL FAIL {e}");
            return 1;
        }
    };
    if x >= w || y >= h {
        println!("PIXEL FAIL {} ({x},{y}) outside {w}x{h}", path.display());
        return 1;
    }
    let o = ((y * w + x) * 4) as usize;
    let got = [rgba[o] as u32, rgba[o + 1] as u32, rgba[o + 2] as u32];
    let ok = (0..3).all(|i| ((got[i] as i64) - (want[i] as i64)).abs() <= tol);
    println!(
        "PIXEL {} xy=({},{}) got={},{},{} want={},{},{} tol={} {}",
        if ok { "OK" } else { "FAIL" },
        x,
        y,
        got[0],
        got[1],
        got[2],
        want[0],
        want[1],
        want[2],
        tol,
        path.display()
    );
    if ok {
        0
    } else {
        1
    }
}

fn sheet_cmd(args: &[String]) -> i32 {
    if args.len() < 6 {
        eprintln!("sheet needs <sheet.png> <artifacts_dir> <frames> <tiles_cfg> <tile_width_cfg> <cols_cfg>");
        return 64;
    }
    let sheet_path = Path::new(&args[0]);
    let art = Path::new(&args[1]);
    let frames: u32 = match args[2].parse() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("sheet frames: {e}");
            return 64;
        }
    };
    let tiles_cfg: u32 = match args[3].parse() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("sheet tiles: {e}");
            return 64;
        }
    };
    let tw_cfg: u32 = match args[4].parse() {
        Ok(v) => v,
        Err(e) => {
            eprintln!("sheet tile_width: {e}");
            return 64;
        }
    };
    let cols_arg = &args[5];
    let result_path = art.join("result.json");
    let result: Value = match std::fs::read_to_string(&result_path)
        .map_err(|e| format!("read {}: {e}", result_path.display()))
        .and_then(|t| serde_json::from_str(&t).map_err(|e| format!("parse result.json: {e}")))
    {
        Ok(v) => v,
        Err(e) => {
            println!("SHEET FAIL {e}");
            return 1;
        }
    };
    let fw = result
        .get("params")
        .and_then(|p| p.get("width"))
        .and_then(|v| v.as_u64())
        .unwrap_or(0) as u32;
    let fh = result
        .get("params")
        .and_then(|p| p.get("height"))
        .and_then(|v| v.as_u64())
        .unwrap_or(0) as u32;
    if fw == 0 || fh == 0 {
        println!("SHEET FAIL result.json params width/height missing");
        return 1;
    }
    let t = tiles_cfg.min(frames);
    if t == 0 {
        println!("SHEET FAIL zero tiles");
        return 1;
    }
    let indices: Vec<u32> = if t == 1 {
        vec![0]
    } else {
        (0..t)
            .map(|k| ((k as u64 * (frames - 1) as u64) / (t - 1) as u64) as u32)
            .collect()
    };
    let cols: u32 = if cols_arg == "auto" {
        let mut c = 1u32;
        while c * c < t {
            c += 1;
        }
        c.min(t)
    } else {
        match cols_arg.parse() {
            Ok(v) => v,
            Err(e) => {
                eprintln!("sheet cols: {e}");
                return 64;
            }
        }
    };
    let rows = (t + cols - 1) / cols;
    let th = ((tw_cfg as u64 * fh as u64 + (fw as u64) / 2) / (fw as u64)).max(1) as u32;
    let want_w = cols * tw_cfg;
    let want_h = rows * th;
    let mut problems: Vec<String> = Vec::new();
    let (sw, sh, sheet_px) = match decode_png(sheet_path) {
        Ok(v) => v,
        Err(e) => {
            println!("SHEET FAIL {e}");
            return 1;
        }
    };
    if sw != want_w || sh != want_h {
        problems.push(format!("sheet dims {sw}x{sh} != expected {want_w}x{want_h}"));
    }
    let meta = result.get("contact_sheet").cloned().unwrap_or(Value::Null);
    let mw = meta.get("width").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mh = meta.get("height").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mtiles = meta.get("tiles").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mcols = meta.get("cols").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mrows = meta.get("rows").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mtw = meta.get("tile_width").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mth = meta.get("tile_height").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mbytes = meta.get("bytes").and_then(|v| v.as_u64()).unwrap_or(0);
    let mpath = meta.get("path").and_then(|v| v.as_str()).unwrap_or("").to_string();
    let midx: Vec<u32> = meta
        .get("frame_indices")
        .and_then(|v| v.as_array())
        .map(|a| a.iter().filter_map(|v| v.as_u64().map(|n| n as u32)).collect())
        .unwrap_or_default();
    if sw != mw || sh != mh {
        problems.push(format!("result.json dims {mw}x{mh} != decoded {sw}x{sh}"));
    }
    if mtiles != t || mcols != cols || mrows != rows || mtw != tw_cfg || mth != th {
        problems.push(format!(
            "result.json grid mismatch tiles={mtiles}/{t} cols={mcols}/{cols} rows={mrows}/{rows} tile={mtw}x{mth}/{tw_cfg}x{th}"
        ));
    }
    if midx != indices {
        problems.push(format!("frame_indices {midx:?} != expected {indices:?}"));
    }
    let disk_bytes = std::fs::metadata(sheet_path).map(|m| m.len()).unwrap_or(0);
    if mbytes != disk_bytes {
        problems.push(format!("result.json bytes {mbytes} != disk {disk_bytes}"));
    }
    if mpath.is_empty() || !Path::new(&mpath).is_file() {
        problems.push(format!("result.json contact_sheet.path missing: {mpath:?}"));
    } else {
        let a = std::fs::canonicalize(&mpath).ok();
        let b = std::fs::canonicalize(sheet_path).ok();
        if a != b {
            problems.push(format!("result.json path {mpath} != sheet arg {}", sheet_path.display()));
        }
    }
    let fp = result.get("frame_pattern").and_then(|v| v.as_str()).unwrap_or("");
    if fp != "frame_%04d.png" {
        problems.push(format!("result.json frame_pattern {fp:?} != frame_%04d.png"));
    }
    // decode selected frames and compare every sheet pixel against the nearest-neighbour formula
    let mut frame_px: Vec<(u32, u32, Vec<u8>)> = Vec::with_capacity(indices.len());
    for idx in &indices {
        let p = art.join(format!("frame_{idx:04}.png"));
        match decode_png(&p) {
            Ok((w, h, rgba)) => {
                if w != fw || h != fh {
                    problems.push(format!("frame {idx} dims {w}x{h} != {fw}x{fh}"));
                }
                frame_px.push((w, h, rgba));
            }
            Err(e) => problems.push(e),
        }
    }
    let mut mismatches: u64 = 0;
    let mut first_mismatch = String::new();
    if sw == want_w && sh == want_h && fw > 0 && fh > 0 && !frame_px.is_empty() {
        for y in 0..sh {
            let row = y / th;
            let ty = y % th;
            for x in 0..sw {
                let col = x / tw_cfg;
                let tx = x % tw_cfg;
                let k = (row * cols + col) as usize;
                let got = {
                    let o = ((y * sw + x) * 4) as usize;
                    [sheet_px[o], sheet_px[o + 1], sheet_px[o + 2], sheet_px[o + 3]]
                };
                let want = if k >= t as usize || k >= frame_px.len() {
                    [16u8, 16, 16, 255]
                } else {
                    let (w, h, rgba) = &frame_px[k];
                    let sx = ((tx as u64 * *w as u64) / tw_cfg as u64).min(*w as u64 - 1) as u32;
                    let sy = ((ty as u64 * *h as u64) / th as u64).min(*h as u64 - 1) as u32;
                    let o = ((sy * *w + sx) * 4) as usize;
                    [rgba[o], rgba[o + 1], rgba[o + 2], rgba[o + 3]]
                };
                if got != want {
                    mismatches += 1;
                    if first_mismatch.is_empty() {
                        first_mismatch = format!(
                            "first mismatch at ({x},{y}) k={k} got={got:?} want={want:?}"
                        );
                    }
                }
            }
        }
    }
    if mismatches > 0 {
        problems.push(format!("{mismatches} pixel mismatches: {first_mismatch}"));
    }
    if !problems.is_empty() {
        println!("SHEET FAIL {}", problems.join("; "));
        return 1;
    }
    println!(
        "SHEET OK width={sw} height={sh} tiles={t} cols={cols} rows={rows} tile_width={tw_cfg} tile_height={th} bytes={disk_bytes} frame_indices={indices:?}"
    );
    0
}

// --------------------------------------------------------------------- MCP stdio client

struct Mcp {
    child: Child,
    stdin: ChildStdin,
    out: BufReader<ChildStdout>,
    next_id: u64,
}

impl Mcp {
    fn spawn(bin: &str, root: &str) -> Result<Mcp, String> {
        let mut child = Command::new(bin)
            .arg("mcp")
            .arg("--root")
            .arg(root)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()
            .map_err(|e| format!("spawn {bin} mcp: {e}"))?;
        let stdin = child.stdin.take().ok_or("no child stdin")?;
        let stdout = child.stdout.take().ok_or("no child stdout")?;
        Ok(Mcp { child, stdin, out: BufReader::new(stdout), next_id: 1 })
    }

    fn send(&mut self, msg: &Value) -> Result<(), String> {
        let line = serde_json::to_string(msg).map_err(|e| e.to_string())?;
        self.stdin.write_all(line.as_bytes()).map_err(|e| format!("write: {e}"))?;
        self.stdin.write_all(b"\n").map_err(|e| format!("write: {e}"))?;
        self.stdin.flush().map_err(|e| format!("flush: {e}"))
    }

    fn notify(&mut self, method: &str) -> Result<(), String> {
        self.send(&json!({"jsonrpc": "2.0", "method": method}))
    }

    fn request(&mut self, method: &str, params: Value) -> Result<Value, String> {
        let id = self.next_id;
        self.next_id += 1;
        self.send(&json!({"jsonrpc": "2.0", "id": id, "method": method, "params": params}))?;
        loop {
            let mut line = String::new();
            let n = self.out.read_line(&mut line).map_err(|e| format!("read: {e}"))?;
            if n == 0 {
                return Err(format!("{method}: server closed stdout"));
            }
            let trimmed = line.trim();
            if trimmed.is_empty() {
                continue;
            }
            let msg: Value = serde_json::from_str(trimmed)
                .map_err(|e| format!("{method}: bad response line {trimmed:?}: {e}"))?;
            if msg.get("id").and_then(|v| v.as_u64()) != Some(id) {
                continue;
            }
            if let Some(err) = msg.get("error") {
                return Err(format!("{method}: rpc error {err}"));
            }
            return msg
                .get("result")
                .cloned()
                .ok_or_else(|| format!("{method}: response without result"));
        }
    }

    fn call_tool(&mut self, name: &str, args: Value) -> Result<Value, String> {
        let res = self.request("tools/call", json!({"name": name, "arguments": args}))?;
        let is_err = res.get("isError").and_then(|v| v.as_bool()).unwrap_or(false);
        let payload = res.get("structuredContent").cloned().unwrap_or(Value::Null);
        Ok(json!({"isError": is_err, "payload": payload, "raw": res}))
    }
}

struct Checks {
    ok: u32,
    fail: u32,
}

impl Checks {
    fn check(&mut self, cond: bool, label: &str, detail: &str) {
        if cond {
            self.ok += 1;
            println!("MCP10 OK {label} {detail}");
        } else {
            self.fail += 1;
            println!("MCP10 FAIL {label} {detail}");
        }
    }
}

fn num(v: &Value) -> u64 {
    v.as_u64().unwrap_or(0)
}

fn shutdown_root(root: &str) {
    let sock = Path::new(root).join("run/hwaro.sock");
    if !sock.exists() {
        return;
    }
    let req = "{\"op\":\"shutdown\"}\n";
    for _ in 0..60 {
        if let Ok(mut s) = UnixStream::connect(&sock) {
            let _ = s.write_all(req.as_bytes());
            let _ = s.flush();
            let mut buf = [0u8; 256];
            let _ = s.read(&mut buf);
            break;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    for _ in 0..100 {
        if UnixStream::connect(&sock).is_err() {
            break;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    let _ = std::fs::remove_file(&sock);
}

fn mcp_cmd(args: &[String]) -> i32 {
    if args.len() < 2 {
        eprintln!("mcp needs <hwarod> <root>");
        return 64;
    }
    let bin = &args[0];
    let root = &args[1];
    let root_path = Path::new(root);
    if let Err(e) = std::fs::create_dir_all(root_path.join("run")) {
        eprintln!("MCP10 FAIL setup create root: {e}");
        return 1;
    }
    let mut c = Checks { ok: 0, fail: 0 };
    let mut mcp = match Mcp::spawn(bin, root) {
        Ok(m) => m,
        Err(e) => {
            println!("MCP10 FAIL setup {e}");
            return 1;
        }
    };
    let result = (|| -> Result<(), String> {
        let init = mcp.request(
            "initialize",
            json!({
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "hwaro-stage10-smoke", "version": env!("CARGO_PKG_VERSION")}
            }),
        )?;
        let instr = init.get("instructions").and_then(|v| v.as_str()).unwrap_or("");
        let name = init
            .get("serverInfo")
            .and_then(|s| s.get("name"))
            .and_then(|v| v.as_str())
            .unwrap_or("");
        c.check(
            name == "hwaro"
                && instr.contains("contact_sheet")
                && instr.contains("poseBlend")
                && instr.contains("hw.kit"),
            "initialize",
            &format!("server={name} instructions_updated={}", instr.len()),
        );
        mcp.notify("notifications/initialized")?;

        let list = mcp.request("tools/list", json!({}))?;
        let tools = list.get("tools").and_then(|v| v.as_array()).cloned().unwrap_or_default();
        let render_tool = tools
            .iter()
            .find(|t| t.get("name").and_then(|v| v.as_str()) == Some("hwaro_render"))
            .cloned()
            .unwrap_or(Value::Null);
        let result_tool = tools
            .iter()
            .find(|t| t.get("name").and_then(|v| v.as_str()) == Some("hwaro_result"))
            .cloned()
            .unwrap_or(Value::Null);
        let props = render_tool
            .get("inputSchema")
            .and_then(|s| s.get("properties"))
            .cloned()
            .unwrap_or(Value::Null);
        let w_schema = props.get("width").cloned().unwrap_or(Value::Null);
        let h_schema = props.get("height").cloned().unwrap_or(Value::Null);
        let cs_schema = props.get("contact_sheet").cloned().unwrap_or(Value::Null);
        let cs_props = cs_schema.get("properties").cloned().unwrap_or(Value::Null);
        let script_desc = props
            .get("script")
            .and_then(|p| p.get("description"))
            .and_then(|v| v.as_str())
            .unwrap_or("");
        c.check(
            w_schema.get("type").and_then(|v| v.as_str()) == Some("integer")
                && num(w_schema.get("minimum").unwrap_or(&Value::Null)) == 1
                && num(w_schema.get("maximum").unwrap_or(&Value::Null)) == 4096
                && h_schema.get("type").and_then(|v| v.as_str()) == Some("integer")
                && num(h_schema.get("minimum").unwrap_or(&Value::Null)) == 1
                && num(h_schema.get("maximum").unwrap_or(&Value::Null)) == 4096,
            "schema_width_height",
            "width/height integer 1..4096",
        );
        c.check(
            cs_schema.get("type").and_then(|v| v.as_str()) == Some("object")
                && cs_schema.get("additionalProperties").and_then(|v| v.as_bool()) == Some(false)
                && num(cs_props.get("tiles").and_then(|v| v.get("minimum")).unwrap_or(&Value::Null)) == 1
                && num(cs_props.get("tiles").and_then(|v| v.get("maximum")).unwrap_or(&Value::Null)) == 32
                && num(cs_props.get("tile_width").and_then(|v| v.get("minimum")).unwrap_or(&Value::Null)) == 16
                && num(cs_props.get("tile_width").and_then(|v| v.get("maximum")).unwrap_or(&Value::Null)) == 512
                && num(cs_props.get("cols").and_then(|v| v.get("minimum")).unwrap_or(&Value::Null)) == 1
                && num(cs_props.get("cols").and_then(|v| v.get("maximum")).unwrap_or(&Value::Null)) == 8,
            "schema_contact_sheet",
            "contact_sheet object tiles/tile_width/cols bounds, additionalProperties=false",
        );
        c.check(
            script_desc.contains("hw.kit")
                && script_desc.contains("poseBlend")
                && script_desc.contains("renderFramePng")
                && script_desc.contains("frames"),
            "script_description",
            "script description covers hw.kit, poseBlend, renderFramePng, frames",
        );
        let result_desc = result_tool
            .get("description")
            .and_then(|v| v.as_str())
            .unwrap_or("");
        c.check(
            result_desc.contains("frames_dir")
                && result_desc.contains("contact_sheet")
                && result_desc.contains("js_log_tail")
                && result_desc.contains("texture_bytes"),
            "result_description",
            "hwaro_result description covers new result fields",
        );

        let script = r#"const W = params.width;
const H = params.height;
const N = hw.frames();
const cv = hw.canvas(W, H, [0.05, 0.10, 0.15, 1.0]);
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.9, 0.45, 0.2] });
hw.kit.light({ dir: [0.3, 0.8, 0.5], color: [1, 1, 1], intensity: 1, ambient: 0.25 });
for (let t = 0; t < N; t++) {
  hw.kit.tick(t);
  console.log("MCP10 t=" + t + " msg=tailcheck");
  const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });
  hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, 0, 0], rot: [0.2 * t, 0.4 * t, 0.1], scale: 1 });
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) { throw new Error("frame " + t + " check failed"); }
}
console.log("MCP10 done frames=" + N);"#;
        let render = mcp.call_tool(
            "hwaro_render",
            json!({
                "script": script,
                "seed": 12345,
                "width": 320,
                "height": 240,
                "frames": 4,
                "fps": 24,
                "contact_sheet": {"tiles": 4, "tile_width": 64, "cols": 2}
            }),
        )?;
        let rp = render.get("payload").cloned().unwrap_or(Value::Null);
        let job = rp.get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let echo_sheet = rp.get("contact_sheet").cloned().unwrap_or(Value::Null);
        c.check(
            render.get("isError").and_then(|v| v.as_bool()) == Some(false)
                && rp.get("ok").and_then(|v| v.as_bool()) == Some(true)
                && !job.is_empty()
                && num(rp.get("width").unwrap_or(&Value::Null)) == 320
                && num(rp.get("height").unwrap_or(&Value::Null)) == 240
                && echo_sheet.get("tiles").and_then(|v| v.as_u64()) == Some(4)
                && echo_sheet.get("tile_width").and_then(|v| v.as_u64()) == Some(64)
                && echo_sheet.get("cols").and_then(|v| v.as_u64()) == Some(2),
            "hwaro_render_echo",
            &format!("job={job} width=320 height=240 contact_sheet echo present"),
        );
        // poll status until done
        let mut state = String::from("?");
        for _ in 0..1200 {
            let st = mcp.call_tool("hwaro_status", json!({"job": job}))?;
            let sp = st.get("payload").cloned().unwrap_or(Value::Null);
            state = sp.get("status").and_then(|v| v.as_str()).unwrap_or("?").to_string();
            if state == "done" || state == "failed" || state == "canceled" {
                break;
            }
            std::thread::sleep(Duration::from_millis(100));
        }
        c.check(state == "done", "hwaro_status_done", &format!("job={job} status={state}"));
        let result_json_path = root_path.join("artifacts").join(&job).join("result.json");
        let detail: Value = match std::fs::read_to_string(&result_json_path)
            .ok()
            .and_then(|t| serde_json::from_str(&t).ok())
        {
            Some(v) => v,
            None => Value::Null,
        };
        let cs = detail.get("contact_sheet").cloned().unwrap_or(Value::Null);
        let cs_tw = cs.get("tile_width").and_then(|v| v.as_u64()).unwrap_or(0);
        let cs_th = cs.get("tile_height").and_then(|v| v.as_u64()).unwrap_or(0);
        let cs_bytes = cs.get("bytes").and_then(|v| v.as_u64()).unwrap_or(0);
        let cs_path = cs.get("path").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let cs_disk = std::fs::metadata(&cs_path).map(|m| m.len()).unwrap_or(0);
        c.check(
            detail.get("params").and_then(|p| p.get("width")).and_then(|v| v.as_u64()) == Some(320)
                && detail.get("params").and_then(|p| p.get("height")).and_then(|v| v.as_u64()) == Some(240)
                && detail.get("params").and_then(|p| p.get("frames")).and_then(|v| v.as_u64()) == Some(4)
                && detail.get("frame_pattern").and_then(|v| v.as_str()) == Some("frame_%04d.png"),
            "result_json_params",
            &format!("result.json {} at {}", result_json_path.display(), "320x240 frames=4 frame_pattern"),
        );
        c.check(
            !cs_path.is_empty()
                && cs_disk == cs_bytes
                && cs_bytes > 0
                && cs.get("width").and_then(|v| v.as_u64()) == Some(128)
                && cs_th > 0
                && cs.get("height").and_then(|v| v.as_u64()) == Some(2 * cs_th)
                && cs.get("tiles").and_then(|v| v.as_u64()) == Some(4)
                && cs.get("cols").and_then(|v| v.as_u64()) == Some(2)
                && cs.get("rows").and_then(|v| v.as_u64()) == Some(2)
                && cs_tw == 64
                && cs.get("frame_indices").cloned() == Some(json!([0, 1, 2, 3])),
            "result_json_contact_sheet",
            &format!("sheet=128x{} bytes={} tile=64x{} path={}", 2 * cs_th, cs_bytes, cs_th, cs_path),
        );

        let result = mcp.call_tool("hwaro_result", json!({"job": job}))?;
        let res_p = result.get("payload").cloned().unwrap_or(Value::Null);
        let out_cs = res_p.get("contact_sheet").cloned().unwrap_or(Value::Null);
        let frames_dir = res_p.get("frames_dir").and_then(|v| v.as_str()).unwrap_or("");
        let artifacts_dir = res_p.get("artifacts_dir").and_then(|v| v.as_str()).unwrap_or("");
        let js_tail = res_p.get("js_log_tail").cloned().unwrap_or(Value::Null);
        let tail_len = js_tail.as_array().map(|a| a.len()).unwrap_or(0);
        let tail_text = js_tail
            .as_array()
            .map(|a| {
                a.iter()
                    .filter_map(|v| v.as_str())
                    .collect::<Vec<_>>()
                    .join("\n")
            })
            .unwrap_or_default();
        let tex_bytes = num(res_p.get("texture_bytes").unwrap_or(&Value::Null));
        c.check(
            result.get("isError").and_then(|v| v.as_bool()) == Some(false)
                && res_p.get("ok").and_then(|v| v.as_bool()) == Some(true)
                && res_p.get("status").and_then(|v| v.as_str()) == Some("done")
                && !frames_dir.is_empty()
                && Path::new(frames_dir).is_dir()
                && !artifacts_dir.is_empty()
                && res_p.get("frame_pattern").and_then(|v| v.as_str()) == Some("frame_%04d.png")
                && num(res_p.get("png_count").unwrap_or(&Value::Null)) == 4
                && res_p.get("js_log_lines").and_then(|v| v.as_u64()).unwrap_or(0) >= 5
                && tail_len >= 1
                && tail_len <= 20
                && tail_text.contains("MCP10 done frames=4")
                && tex_bytes > 0,
            "hwaro_result_fields",
            &format!(
                "frames_dir={frames_dir} frame_pattern=frame_%04d.png png_count=4 js_log_lines={} js_log_tail={tail_len} texture_bytes={tex_bytes}",
                res_p.get("js_log_lines").and_then(|v| v.as_u64()).unwrap_or(0)
            ),
        );
        c.check(
            out_cs.get("path").and_then(|v| v.as_str()) == Some(cs_path.as_str())
                && out_cs.get("exists").and_then(|v| v.as_bool()) == Some(true)
                && out_cs.get("bytes").and_then(|v| v.as_u64()) == Some(cs_bytes)
                && out_cs.get("width").and_then(|v| v.as_u64()) == Some(128)
                && out_cs.get("height").and_then(|v| v.as_u64()) == Some(2 * cs_th),
            "hwaro_result_contact_sheet",
            &format!("path={} exists=true bytes={} width=128 height={}", cs_path, cs_bytes, 2 * cs_th),
        );

        // failed script job: hwaro_result must be terminal error (isError, ok=false, no poll note)
        let fail_render = mcp.call_tool(
            "hwaro_render",
            json!({
                "script": "throw new Error(\"mcp_stage10 intentional failure\");",
                "seed": 1,
                "width": 64,
                "height": 64,
                "frames": 2,
                "fps": 24
            }),
        )?;
        let fail_job = fail_render
            .get("payload")
            .and_then(|p| p.get("job"))
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string();
        let mut fail_state = String::from("?");
        for _ in 0..600 {
            let st = mcp.call_tool("hwaro_status", json!({"job": fail_job}))?;
            let sp = st.get("payload").cloned().unwrap_or(Value::Null);
            fail_state = sp.get("status").and_then(|v| v.as_str()).unwrap_or("?").to_string();
            if fail_state == "failed" || fail_state == "done" || fail_state == "canceled" {
                break;
            }
            std::thread::sleep(Duration::from_millis(50));
        }
        c.check(
            fail_state == "failed",
            "failed_job_status",
            &format!("job={fail_job} status={fail_state}"),
        );
        let fail_res = mcp.call_tool("hwaro_result", json!({"job": fail_job}))?;
        let fp = fail_res.get("payload").cloned().unwrap_or(Value::Null);
        let err_text = fp.get("error").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let note = fp.get("note").and_then(|v| v.as_str()).unwrap_or("").to_string();
        c.check(
            fail_res.get("isError").and_then(|v| v.as_bool()) == Some(true)
                && fp.get("ok").and_then(|v| v.as_bool()) == Some(false)
                && fp.get("status").and_then(|v| v.as_str()) == Some("failed")
                && !err_text.is_empty()
                && err_text.contains("intentional failure")
                && note == "job failed (terminal)"
                && !note.contains("poll")
                && fp.get("frames_total").and_then(|v| v.as_u64()) == Some(2)
                && fp.get("frames_done").is_some(),
            "failed_job_result",
            &format!("isError=true ok=false note={note:?} error_len={}", err_text.len()),
        );
        // daemon still alive: prior done job still answers status
        let alive = mcp.call_tool("hwaro_status", json!({"job": job}))?;
        c.check(
            alive.get("isError").and_then(|v| v.as_bool()) == Some(false)
                && alive
                    .get("payload")
                    .and_then(|p| p.get("status"))
                    .and_then(|v| v.as_str())
                    == Some("done"),
            "daemon_alive_after_failed_job",
            "prior done job status remains reachable",
        );
        Ok(())
    })();
    let _ = mcp.stdin.flush();
    drop(mcp.stdin);
    let _ = mcp.child.wait();
    shutdown_root(root);
    if let Err(e) = result {
        c.check(false, "rpc", &e);
    }
    if c.fail == 0 {
        println!("MCP10 OK pass={} fail=0", c.ok);
        0
    } else {
        println!("MCP10 FAILED pass={} fail={}", c.ok, c.fail);
        1
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        eprintln!("usage: mcp_stage10 mcp <hwarod> <root> | sheet ... | pixel ...");
        std::process::exit(64);
    }
    let code = match args[0].as_str() {
        "mcp" => mcp_cmd(&args[1..]),
        "sheet" => sheet_cmd(&args[1..]),
        "pixel" => pixel_cmd(&args[1..]),
        other => {
            eprintln!("unknown command: {other}");
            64
        }
    };
    std::process::exit(code);
}
