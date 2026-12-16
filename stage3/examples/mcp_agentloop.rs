// Agent-loop verification helper (Rust only, no python3/jq):
//   mcp_agentloop mcp <hwarod> <root>
//       Drives `hwarod mcp` over stdio: tools/list (6 tools incl. hwaro_wait), TypeScript scene
//       with hwaro_wait + notifications/progress + attach small/full/none, line:column runtime and
//       parse diagnostics, script_timeout_ms (150ms timeout + 0 bad_params), snapshot round-trip
//       preserving typescript/script_timeout_ms, and hwaro_wait timeout_ms.
//   mcp_agentloop png <path>
//       Minimal PNG IHDR dimension check.
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Read, Write};
use std::os::unix::net::UnixStream;
use std::path::Path;
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::time::Duration;

fn png_info(bytes: &[u8]) -> Result<(u32, u32), String> {
    if bytes.len() < 24 || &bytes[0..8] != b"\x89PNG\r\n\x1a\n" || &bytes[12..16] != b"IHDR" {
        return Err("not a PNG (signature/IHDR missing)".to_string());
    }
    let w = u32::from_be_bytes([bytes[16], bytes[17], bytes[18], bytes[19]]);
    let h = u32::from_be_bytes([bytes[20], bytes[21], bytes[22], bytes[23]]);
    if w == 0 || h == 0 {
        return Err("PNG has zero dimensions".to_string());
    }
    Ok((w, h))
}

fn b64_decode(s: &str) -> Result<Vec<u8>, String> {
    let val = |c: u8| -> Option<u8> {
        match c {
            b'A'..=b'Z' => Some(c - b'A'),
            b'a'..=b'z' => Some(c - b'a' + 26),
            b'0'..=b'9' => Some(c - b'0' + 52),
            b'+' => Some(62),
            b'/' => Some(63),
            _ => None,
        }
    };
    let bytes = s.as_bytes();
    if bytes.is_empty() {
        return Ok(Vec::new());
    }
    if bytes.iter().any(|b| *b == b'\n' || *b == b'\r' || *b == b' ' || *b == b'\t') {
        return Err("base64 contains whitespace/newline".to_string());
    }
    if bytes.len() % 4 != 0 {
        return Err("base64 length is not a multiple of 4".to_string());
    }
    let chunks = bytes.chunks(4).count();
    let mut out = Vec::with_capacity(chunks * 3);
    for (i, chunk) in bytes.chunks(4).enumerate() {
        let last = i + 1 == chunks;
        let mut vals = [0u8; 4];
        let mut pad = 0usize;
        for (j, &b) in chunk.iter().enumerate() {
            if b == b'=' {
                if j < 2 || !last {
                    return Err("bad base64 padding".to_string());
                }
                pad += 1;
                vals[j] = 0;
            } else {
                if pad > 0 {
                    return Err("base64 data after padding".to_string());
                }
                vals[j] = val(b).ok_or_else(|| format!("bad base64 byte {}", b as char))?;
            }
        }
        let n = ((vals[0] as u32) << 18) | ((vals[1] as u32) << 12) | ((vals[2] as u32) << 6) | vals[3] as u32;
        out.push((n >> 16) as u8);
        if pad < 2 {
            out.push((n >> 8) as u8);
        }
        if pad < 1 {
            out.push(n as u8);
        }
    }
    Ok(out)
}

fn png_cmd(args: &[String]) -> i32 {
    if args.is_empty() {
        eprintln!("png needs <path>");
        return 64;
    }
    let path = Path::new(&args[0]);
    match std::fs::read(path).map_err(|e| format!("read {}: {e}", path.display())).and_then(|b| {
        let (w, h) = png_info(&b)?;
        Ok((w, h, b.len()))
    }) {
        Ok((w, h, n)) => {
            println!("PNG OK path={} width={w} height={h} bytes={n}", path.display());
            0
        }
        Err(e) => {
            println!("PNG FAIL {e}");
            1
        }
    }
}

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
        self.request("tools/call", json!({"name": name, "arguments": args}))
    }

    /// tools/call with _meta.progressToken; collects notifications/progress lines until the reply.
    fn call_tool_progress(&mut self, name: &str, args: Value, token: Value) -> Result<(Value, Vec<Value>), String> {
        let id = self.next_id;
        self.next_id += 1;
        self.send(&json!({
            "jsonrpc": "2.0",
            "id": id,
            "method": "tools/call",
            "params": {"name": name, "arguments": args, "_meta": {"progressToken": token}}
        }))?;
        let mut notes: Vec<Value> = Vec::new();
        loop {
            let mut line = String::new();
            let n = self.out.read_line(&mut line).map_err(|e| format!("read: {e}"))?;
            if n == 0 {
                return Err(format!("{name}: server closed stdout"));
            }
            let trimmed = line.trim();
            if trimmed.is_empty() {
                continue;
            }
            let msg: Value = serde_json::from_str(trimmed)
                .map_err(|e| format!("{name}: bad response line {trimmed:?}: {e}"))?;
            if msg.get("method").and_then(|v| v.as_str()) == Some("notifications/progress") {
                notes.push(msg.get("params").cloned().unwrap_or(Value::Null));
                continue;
            }
            if msg.get("id").and_then(|v| v.as_u64()) != Some(id) {
                if msg.get("method").is_some() {
                    continue;
                }
                return Err(format!("{name}: unexpected message {trimmed}"));
            }
            if let Some(err) = msg.get("error") {
                return Err(format!("{name}: rpc error {err}"));
            }
            let res = msg
                .get("result")
                .cloned()
                .ok_or_else(|| format!("{name}: response without result"))?;
            return Ok((res, notes));
        }
    }
}

fn structured(res: &Value) -> Value {
    res.get("structuredContent").cloned().unwrap_or(Value::Null)
}

fn is_error(res: &Value) -> bool {
    res.get("isError").and_then(|v| v.as_bool()).unwrap_or(false)
}

fn content_array(res: &Value) -> Vec<Value> {
    res.get("content")
        .and_then(|v| v.as_array())
        .cloned()
        .unwrap_or_default()
}

fn text_of(res: &Value) -> String {
    content_array(res)
        .get(0)
        .and_then(|c| c.get("text"))
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string()
}

/// Returns the first type=image content block as (data, mimeType).
fn image_block(res: &Value) -> Option<(String, String)> {
    for block in content_array(res) {
        if block.get("type").and_then(|v| v.as_str()) == Some("image") {
            let data = block.get("data").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let mime = block.get("mimeType").and_then(|v| v.as_str()).unwrap_or("").to_string();
            return Some((data, mime));
        }
    }
    None
}

fn num(v: &Value) -> u64 {
    v.as_u64().unwrap_or(0)
}

struct Checks {
    ok: u32,
    fail: u32,
}

impl Checks {
    fn check(&mut self, cond: bool, label: &str, detail: &str) {
        if cond {
            self.ok += 1;
            println!("AGENTLOOP OK {label} {detail}");
        } else {
            self.fail += 1;
            println!("AGENTLOOP FAIL {label} {detail}");
        }
    }
}

fn shutdown_root(root: &str) -> bool {
    let sock = Path::new(root).join("run/hwaro.sock");
    if !sock.exists() {
        return true;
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
        if UnixStream::connect(&sock).is_err() && !sock.exists() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    let _ = std::fs::remove_file(&sock);
    UnixStream::connect(&sock).is_err()
}

const TS_SCENE: &str = r#"const W: number = params.width;
const H: number = params.height;
const N: number = hw.frames();
const cv = hw.canvas(W, H, [0.08, 0.14, 0.22, 1.0]);
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.85, 0.45, 0.2] });
hw.kit.light({ dir: [0.3, 0.8, 0.5], color: [1, 1, 1], intensity: 1, ambient: 0.25 });
for (let t: number = 0; t < N; t++) {
  const cam = hw.kit.camera({ fov: 50, pos: [0, 1.5, 4], lookAt: [0, 0, 0] });
  hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, 0, 0], rot: [0.2, 0.4 * t, 0.1], scale: 1 });
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) { throw new Error("frame check failed at " + t); }
}
"#;

const PLAIN_SCENE: &str = r#"const W = params.width;
const H = params.height;
const N = hw.frames();
const cv = hw.canvas(W, H, [0.08, 0.14, 0.22, 1.0]);
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.3, 0.6, 0.85] });
for (let t = 0; t < N; t++) {
  const cam = hw.kit.camera({ fov: 50, pos: [0, 1.2, 4], lookAt: [0, 0, 0] });
  hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, 0, 0], rot: [0.1, 0.2 * t, 0.0], scale: 1 });
  const info = hw.renderFramePng(cv, "frame_%04d.png");
  if (!info.ok) { throw new Error("frame check failed at " + t); }
}
"#;

const RUNTIME_ERR_SCENE: &str = r#"const a = 1;
const b = a + 1;
throw new Error("agentloop intentional runtime failure");
"#;

const PARSE_ERR_SCENE: &str = r#"const ok = 1;
const = ;
"#;

fn mcp_cmd(args: &[String]) -> i32 {
    if args.len() < 2 {
        eprintln!("mcp needs <hwarod> <root>");
        return 64;
    }
    let bin = &args[0];
    let root = &args[1];
    let root_path = Path::new(root);
    if let Err(e) = std::fs::create_dir_all(root_path.join("run")) {
        eprintln!("AGENTLOOP FAIL setup create root: {e}");
        return 1;
    }
    let mut c = Checks { ok: 0, fail: 0 };
    let mut mcp = match Mcp::spawn(bin, root) {
        Ok(m) => m,
        Err(e) => {
            println!("AGENTLOOP FAIL setup {e}");
            return 1;
        }
    };
    let result = (|| -> Result<(), String> {
        // ---- 1. initialize + tools/list ------------------------------------------------
        let init = mcp.request(
            "initialize",
            json!({
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "hwaro-agentloop-smoke", "version": env!("CARGO_PKG_VERSION")}
            }),
        )?;
        let instr = init.get("instructions").and_then(|v| v.as_str()).unwrap_or("");
        c.check(
            init.get("serverInfo").and_then(|s| s.get("name")).and_then(|v| v.as_str()) == Some("hwaro")
                && instr.contains("hwaro_wait")
                && instr.contains("attach")
                && instr.contains("hwaro_result"),
            "initialize_instructions",
            &format!("instructions_bytes={}", instr.len()),
        );
        mcp.notify("notifications/initialized")?;

        let list = mcp.request("tools/list", json!({}))?;
        let tools = list.get("tools").and_then(|v| v.as_array()).cloned().unwrap_or_default();
        let names: Vec<String> = tools
            .iter()
            .filter_map(|t| t.get("name").and_then(|v| v.as_str()).map(|s| s.to_string()))
            .collect();
        let want = ["hwaro_render", "hwaro_status", "hwaro_result", "hwaro_wait", "hwaro_snapshot", "hwaro_cancel"];
        let all = want.iter().all(|w| names.iter().any(|n| n == w));
        c.check(names.len() == 6 && all, "tools_list", &format!("count={} tools={}", names.len(), names.join(",")));
        let find_props = |tool_name: &str| -> Value {
            tools
                .iter()
                .find(|t| t.get("name").and_then(|v| v.as_str()) == Some(tool_name))
                .and_then(|t| t.get("inputSchema"))
                .and_then(|s| s.get("properties"))
                .cloned()
                .unwrap_or(Value::Null)
        };
        let wait_props = find_props("hwaro_wait");
        let wait_attach = wait_props.get("attach").cloned().unwrap_or(Value::Null);
        let wait_enum: Vec<String> = wait_attach
            .get("enum")
            .and_then(|v| v.as_array())
            .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
            .unwrap_or_default();
        let wait_tm = wait_props.get("timeout_ms").cloned().unwrap_or(Value::Null);
        c.check(
            wait_enum == ["full", "small", "none"]
                && num(wait_tm.get("minimum").unwrap_or(&Value::Null)) == 1
                && num(wait_tm.get("maximum").unwrap_or(&Value::Null)) == 3600000,
            "tools_list_wait_schema",
            &format!("attach_enum={wait_enum:?} timeout_ms={}", wait_tm),
        );
        let render_props = find_props("hwaro_render");
        let ts_schema = render_props.get("typescript").cloned().unwrap_or(Value::Null);
        let st_schema = render_props.get("script_timeout_ms").cloned().unwrap_or(Value::Null);
        let result_attach = find_props("hwaro_result").get("attach").cloned().unwrap_or(Value::Null);
        let result_enum: Vec<String> = result_attach
            .get("enum")
            .and_then(|v| v.as_array())
            .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
            .unwrap_or_default();
        c.check(
            ts_schema.get("type").and_then(|v| v.as_str()) == Some("boolean")
                && st_schema.get("type").and_then(|v| v.as_str()) == Some("integer")
                && num(st_schema.get("minimum").unwrap_or(&Value::Null)) == 1
                && num(st_schema.get("maximum").unwrap_or(&Value::Null)) == 600000
                && result_enum == ["full", "small", "none"],
            "tools_list_render_and_result_schema",
            &format!("typescript={ts_schema} script_timeout_ms={st_schema} result_attach={result_enum:?}"),
        );

        // ---- 2. TS render + wait with progress + small attach -------------------------
        let render = mcp.call_tool(
            "hwaro_render",
            json!({
                "script": TS_SCENE,
                "seed": 7,
                "width": 640,
                "height": 360,
                "frames": 2,
                "fps": 24,
                "typescript": true,
                "script_timeout_ms": 10000
            }),
        )?;
        let rp = structured(&render);
        let job = rp.get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let session = rp.get("session").and_then(|v| v.as_str()).unwrap_or("").to_string();
        c.check(
            !is_error(&render)
                && !job.is_empty()
                && !session.is_empty()
                && rp.get("typescript").and_then(|v| v.as_bool()) == Some(true)
                && num(rp.get("script_timeout_ms").unwrap_or(&Value::Null)) == 10000,
            "render_typescript",
            &format!("job={job} session={session} typescript={:?} timeout={:?}", rp.get("typescript"), rp.get("script_timeout_ms")),
        );

        let token = json!("agentloop-progress-1");
        let (wait_res, notes) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": job, "attach": "small"}),
            token.clone(),
        )?;
        let wp = structured(&wait_res);
        let progress_vals: Vec<u64> = notes.iter().filter_map(|n| n.get("progress").and_then(|v| v.as_u64())).collect();
        let tokens_ok = notes.iter().all(|n| {
            n.get("progressToken") == Some(&token)
                && n.get("message").is_some()
                && n.get("total").and_then(|v| v.as_u64()) == Some(2)
                && n.get("progress").and_then(|v| v.as_u64()).map(|p| p <= 2).unwrap_or(false)
        });
        let monotonic = progress_vals.windows(2).all(|w| w[1] > w[0]);
        let ends_at_total = progress_vals.last() == Some(&2);
        c.check(
            !notes.is_empty()
                && tokens_ok
                && monotonic
                && ends_at_total
                && num(wp.get("progress_notifications").unwrap_or(&Value::Null)) == notes.len() as u64
                && num(wp.get("polls").unwrap_or(&Value::Null)) >= 1
                && wp.get("waited_ms").is_some(),
            "wait_progress_notifications",
            &format!(
                "count={} progress={:?} notifications_field={:?} polls={:?}",
                notes.len(),
                progress_vals,
                wp.get("progress_notifications"),
                wp.get("polls")
            ),
        );
        let text0 = content_array(&wait_res).get(0).cloned().unwrap_or(Value::Null);
        c.check(
            !is_error(&wait_res)
                && wp.get("ok").and_then(|v| v.as_bool()) == Some(true)
                && wp.get("status").and_then(|v| v.as_str()) == Some("done")
                && wp.get("job").and_then(|v| v.as_str()) == Some(job.as_str())
                && wp.get("frames").and_then(|v| v.as_u64()) == Some(2)
                && wp.get("mp4_exists").and_then(|v| v.as_bool()) == Some(true)
                && num(wp.get("png_count").unwrap_or(&Value::Null)) == 2
                && text0.get("type").and_then(|v| v.as_str()) == Some("text")
                && text0.get("text").and_then(|v| v.as_str()).map(|t| t.contains(&job)).unwrap_or(false),
            "wait_done_payload",
            &format!(
                "status={:?} frames={:?} png_count={:?} mp4_exists={:?} content0={:?}",
                wp.get("status"),
                wp.get("frames"),
                wp.get("png_count"),
                wp.get("mp4_exists"),
                text0.get("type")
            ),
        );
        let attach_meta = wp.get("attach").cloned().unwrap_or(Value::Null);
        let img = image_block(&wait_res);
        let mut img_ok = false;
        let mut img_detail = String::from("no image block");
        if let Some((data, mime)) = &img {
            match b64_decode(data) {
                Ok(bytes) => match png_info(&bytes) {
                    Ok((w, h)) => {
                        let max_side = w.max(h);
                        img_ok = mime == "image/png"
                            && bytes.len() as u64 == num(attach_meta.get("bytes").unwrap_or(&Value::Null))
                            && w as u64 == num(attach_meta.get("width").unwrap_or(&Value::Null))
                            && h as u64 == num(attach_meta.get("height").unwrap_or(&Value::Null))
                            && max_side <= 512
                            && attach_meta.get("mode").and_then(|v| v.as_str()) == Some("small")
                            && attach_meta.get("attached").and_then(|v| v.as_bool()) == Some(true)
                            && attach_meta.get("scaled").and_then(|v| v.as_bool()) == Some(true)
                            && num(attach_meta.get("source_width").unwrap_or(&Value::Null)) == 640
                            && num(attach_meta.get("source_height").unwrap_or(&Value::Null)) == 360
                            && content_array(&wait_res).len() == 2;
                        img_detail = format!(
                            "mime={mime} png={w}x{h} bytes={} meta={}x{} scaled={:?} source={:?}",
                            bytes.len(),
                            num(attach_meta.get("width").unwrap_or(&Value::Null)),
                            num(attach_meta.get("height").unwrap_or(&Value::Null)),
                            attach_meta.get("scaled"),
                            attach_meta.get("source")
                        );
                    }
                    Err(e) => img_detail = e,
                },
                Err(e) => img_detail = e,
            }
        }
        c.check(img_ok, "wait_small_attach", &img_detail);

        // ---- 3. hwaro_result full / none / invalid attach -----------------------------
        let frames_dir = wp.get("frames_dir").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let frame0 = Path::new(&frames_dir).join("frame_0000.png");
        let frame_bytes = std::fs::read(&frame0).map_err(|e| format!("read {}: {e}", frame0.display()))?;
        let full_res = mcp.call_tool("hwaro_result", json!({"job": job, "attach": "full"}))?;
        let fp = structured(&full_res);
        let full_img = image_block(&full_res);
        let mut full_ok = false;
        let mut full_detail = String::from("no image block");
        if let Some((data, mime)) = &full_img {
            let bytes = b64_decode(data)?;
            let meta = fp.get("attach").cloned().unwrap_or(Value::Null);
            full_ok = !is_error(&full_res)
                && mime == "image/png"
                && bytes == frame_bytes
                && meta.get("mode").and_then(|v| v.as_str()) == Some("full")
                && meta.get("attached").and_then(|v| v.as_bool()) == Some(true)
                && meta.get("scaled").and_then(|v| v.as_bool()) == Some(false)
                && num(meta.get("bytes").unwrap_or(&Value::Null)) == frame_bytes.len() as u64
                && num(meta.get("width").unwrap_or(&Value::Null)) == 640
                && num(meta.get("height").unwrap_or(&Value::Null)) == 360
                && meta.get("source").and_then(|v| v.as_str()) == Some("frame");
            full_detail = format!(
                "bytes={} original={} source={} path={}",
                bytes.len(),
                frame_bytes.len(),
                meta.get("source").map(|v| v.to_string()).unwrap_or_default(),
                frame0.display()
            );
        }
        c.check(full_ok, "result_full_attach_matches_frame0000", &full_detail);

        let none_res = mcp.call_tool("hwaro_result", json!({"job": job, "attach": "none"}))?;
        let np = structured(&none_res);
        let none_meta = np.get("attach").cloned().unwrap_or(Value::Null);
        c.check(
            !is_error(&none_res)
                && image_block(&none_res).is_none()
                && content_array(&none_res).len() == 1
                && none_meta.get("mode").and_then(|v| v.as_str()) == Some("none")
                && none_meta.get("attached").and_then(|v| v.as_bool()) == Some(false)
                && none_meta.get("reason").and_then(|v| v.as_str()) == Some("attach disabled"),
            "result_none_attach",
            &format!("content_blocks={} attach={}", content_array(&none_res).len(), none_meta),
        );

        let bad_attach = mcp.call_tool("hwaro_result", json!({"job": job, "attach": "huge"}))?;
        let bad_text = format!("{} {}", text_of(&bad_attach), structured(&bad_attach));
        c.check(
            is_error(&bad_attach) && bad_text.contains("attach must be full|small|none"),
            "result_invalid_attach",
            &format!("isError={} error_has_rule={}", is_error(&bad_attach), bad_text.contains("attach must be full|small|none")),
        );

        // ---- 4. runtime / parse errors keep user line:column -------------------------
        let rerr_render = mcp.call_tool(
            "hwaro_render",
            json!({"script": RUNTIME_ERR_SCENE, "seed": 1, "width": 96, "height": 72, "frames": 1}),
        )?;
        let rerr_job = structured(&rerr_render).get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (rerr_wait, _) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": rerr_job, "timeout_ms": 5000, "attach": "none"}),
            json!("agentloop-progress-2"),
        )?;
        let rerr = structured(&rerr_wait);
        let rerr_msg = rerr.get("error").and_then(|v| v.as_str()).unwrap_or("").to_string();
        c.check(
            is_error(&rerr_wait)
                && rerr.get("ok").and_then(|v| v.as_bool()) == Some(false)
                && rerr.get("status").and_then(|v| v.as_str()) == Some("failed")
                && rerr.get("note").and_then(|v| v.as_str()) == Some("job failed (terminal)")
                && rerr_msg.contains("3:")
                && rerr_msg.contains("ExecutionFailure")
                && rerr_msg.contains("agentloop intentional runtime failure")
                && image_block(&rerr_wait).is_none(),
            "runtime_error_line_column",
            &format!("error={}", rerr_msg.replace('\n', " | ").chars().take(160).collect::<String>()),
        );

        let perr_render = mcp.call_tool(
            "hwaro_render",
            json!({"script": PARSE_ERR_SCENE, "seed": 1, "width": 96, "height": 72, "frames": 1}),
        )?;
        let perr_job = structured(&perr_render).get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (perr_wait, _) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": perr_job, "timeout_ms": 5000, "attach": "none"}),
            json!("agentloop-progress-3"),
        )?;
        let perr = structured(&perr_wait);
        let perr_msg = perr.get("error").and_then(|v| v.as_str()).unwrap_or("").to_string();
        c.check(
            is_error(&perr_wait)
                && perr.get("status").and_then(|v| v.as_str()) == Some("failed")
                && perr_msg.contains("2:")
                && perr_msg.contains("ParseError"),
            "parse_error_line_column",
            &format!("error={}", perr_msg.replace('\n', " | ").chars().take(160).collect::<String>()),
        );

        // ---- 5. script_timeout_ms:150 -> TimeoutExceeded, daemon survives ------------
        let t_render = mcp.call_tool(
            "hwaro_render",
            json!({"script": "while (true) {}", "seed": 1, "width": 96, "height": 72, "frames": 1, "script_timeout_ms": 150}),
        )?;
        let t_job = structured(&t_render).get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (t_wait, _) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": t_job, "timeout_ms": 10000, "attach": "none"}),
            json!("agentloop-progress-4"),
        )?;
        let tp = structured(&t_wait);
        let t_msg = tp.get("error").and_then(|v| v.as_str()).unwrap_or("").to_string();
        c.check(
            is_error(&t_wait)
                && tp.get("status").and_then(|v| v.as_str()) == Some("failed")
                && t_msg.contains("TimeoutExceeded")
                && t_msg.contains("150"),
            "script_timeout_150ms",
            &format!("error={}", t_msg.chars().take(160).collect::<String>()),
        );
        let alive_render = mcp.call_tool(
            "hwaro_render",
            json!({"script": PLAIN_SCENE, "seed": 2, "width": 96, "height": 72, "frames": 1}),
        )?;
        let alive_job = structured(&alive_render).get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (alive_wait, _) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": alive_job, "timeout_ms": 5000, "attach": "none"}),
            json!("agentloop-progress-5"),
        )?;
        c.check(
            !is_error(&alive_wait)
                && structured(&alive_wait).get("status").and_then(|v| v.as_str()) == Some("done"),
            "daemon_alive_after_timeout_script",
            &format!("job={alive_job} status={:?}", structured(&alive_wait).get("status")),
        );

        // ---- 6. script_timeout_ms:0 rejected (bad_params) ---------------------------
        let bp_render = mcp.call_tool(
            "hwaro_render",
            json!({"script": PLAIN_SCENE, "seed": 1, "width": 96, "height": 72, "frames": 1, "script_timeout_ms": 0}),
        )?;
        let bp_text = format!("{} {}", text_of(&bp_render), structured(&bp_render));
        c.check(
            is_error(&bp_render) && bp_text.contains("bad_params"),
            "script_timeout_zero_bad_params",
            &format!("isError={} has_bad_params={}", is_error(&bp_render), bp_text.contains("bad_params")),
        );

        // ---- 7. snapshot save -> load keeps typescript + script_timeout_ms ----------
        let snap = mcp.call_tool("hwaro_snapshot", json!({"session": session}))?;
        let sp = structured(&snap);
        let snap_file = sp.get("snapshot_file").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let snap_json: Value = std::fs::read_to_string(&snap_file)
            .map_err(|e| format!("read snapshot {snap_file}: {e}"))
            .and_then(|t| serde_json::from_str(&t).map_err(|e| format!("parse snapshot: {e}")))?;
        c.check(
            !is_error(&snap)
                && sp.get("typescript").and_then(|v| v.as_bool()) == Some(true)
                && num(sp.get("params").and_then(|p| p.get("script_timeout_ms")).unwrap_or(&Value::Null)) == 10000
                && snap_json.get("typescript").and_then(|v| v.as_bool()) == Some(true)
                && num(snap_json.get("params").and_then(|p| p.get("script_timeout_ms")).unwrap_or(&Value::Null)) == 10000,
            "snapshot_save_preserves_fields",
            &format!(
                "file={snap_file} typescript={:?} timeout={:?}",
                sp.get("typescript"),
                sp.get("params").and_then(|p| p.get("script_timeout_ms"))
            ),
        );
        let load = mcp.call_tool("hwaro_snapshot", json!({"session": session, "mode": "load"}))?;
        let lp = structured(&load);
        let loaded_session = lp.get("loaded_session").and_then(|v| v.as_str()).unwrap_or("").to_string();
        c.check(
            !is_error(&load)
                && !loaded_session.is_empty()
                && lp.get("typescript").and_then(|v| v.as_bool()) == Some(true)
                && num(lp.get("params").and_then(|p| p.get("script_timeout_ms")).unwrap_or(&Value::Null)) == 10000,
            "snapshot_load_preserves_fields",
            &format!(
                "loaded={loaded_session} typescript={:?} timeout={:?}",
                lp.get("typescript"),
                lp.get("params").and_then(|p| p.get("script_timeout_ms"))
            ),
        );
        let resubmit = mcp.call_tool(
            "hwaro_render",
            json!({"session": loaded_session, "frames": 1, "fps": 24}),
        )?;
        let resubmit_p = structured(&resubmit);
        let resub_job = resubmit_p.get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (resub_wait, _) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": resub_job, "timeout_ms": 10000, "attach": "none"}),
            json!("agentloop-progress-6"),
        )?;
        let rsp = structured(&resub_wait);
        c.check(
            !is_error(&resub_wait)
                && resubmit_p.get("typescript").and_then(|v| v.as_bool()) == Some(true)
                && rsp.get("status").and_then(|v| v.as_str()) == Some("done")
                && rsp.get("frames").and_then(|v| v.as_u64()) == Some(1),
            "snapshot_loaded_session_resubmit",
            &format!(
                "job={resub_job} typescript={:?} status={:?} frames={:?}",
                resubmit_p.get("typescript"),
                rsp.get("status"),
                rsp.get("frames")
            ),
        );

        // ---- 8. hwaro_wait timeout_ms -> timed_out, then cancel the long job --------
        let long_render = mcp.call_tool(
            "hwaro_render",
            json!({"script": PLAIN_SCENE, "seed": 3, "width": 96, "height": 72, "frames": 600, "fps": 24}),
        )?;
        let long_job = structured(&long_render).get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (to_wait, _) = mcp.call_tool_progress(
            "hwaro_wait",
            json!({"job": long_job, "timeout_ms": 1, "attach": "none"}),
            json!("agentloop-progress-7"),
        )?;
        let top = structured(&to_wait);
        let cancel = mcp.call_tool("hwaro_cancel", json!({"job": long_job}))?;
        let cp = structured(&cancel);
        c.check(
            !is_error(&to_wait)
                && top.get("ok").and_then(|v| v.as_bool()) == Some(true)
                && top.get("done").and_then(|v| v.as_bool()) == Some(false)
                && top.get("timed_out").and_then(|v| v.as_bool()) == Some(true)
                && top.get("job").and_then(|v| v.as_str()) == Some(long_job.as_str())
                && image_block(&to_wait).is_none()
                && !is_error(&cancel)
                && cp.get("ok").and_then(|v| v.as_bool()) == Some(true),
            "wait_timeout_and_cancel",
            &format!(
                "job={long_job} status={:?} done={:?} timed_out={:?} cancel_phase={:?}",
                top.get("status"),
                top.get("done"),
                top.get("timed_out"),
                cp.get("phase")
            ),
        );
        Ok(())
    })();
    let _ = mcp.stdin.flush();
    drop(mcp.stdin);
    let mut rest = String::new();
    let _ = mcp.out.get_mut().read_to_string(&mut rest);
    let st = mcp.child.wait();
    if let Err(e) = result {
        c.check(false, "setup", &e);
    }
    let shutdown_ok = shutdown_root(root);
    c.check(shutdown_ok, "daemon_shutdown", "socket and process gone");
    let _ = st;
    println!("AGENTLOOP OK pass={} fail={}", c.ok, c.fail);
    if c.fail == 0 {
        0
    } else {
        1
    }
}

fn main() {
    let argv: Vec<String> = std::env::args().skip(1).collect();
    if argv.is_empty() {
        eprintln!("usage: mcp_agentloop mcp <hwarod> <root> | png <path>");
        std::process::exit(64);
    }
    let code = match argv[0].as_str() {
        "mcp" => mcp_cmd(&argv[1..]),
        "png" => png_cmd(&argv[1..]),
        other => {
            eprintln!("unknown mode: {other}");
            64
        }
    };
    std::process::exit(code);
}
