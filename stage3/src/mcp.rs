// hwarod mcp — MCP server over stdio (JSON-RPC 2.0, one JSON object per line = MCP stdio transport).
// Scope: stage2 only. Design §10: MCP is the first-class surface.
//
// This server is a thin proxy: every render decision (queue, texture cap, sessions, artifacts)
// stays inside the warm daemon. If the daemon socket is absent, we spawn `hwarod daemon` once and
// retry the call — the daemon then owns the GPU and outlives this MCP process.
use crate::preview::{self, AttachMode};
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

const SERVER_NAME: &str = "hwaro";
const VERSION: &str = env!("CARGO_PKG_VERSION");
#[allow(dead_code)]
const PROTOCOL_FALLBACK: &str = "2025-06-18";

fn log_err(msg: impl AsRef<str>) {
    eprintln!("[hwaro mcp] {}", msg.as_ref());
    let _ = std::io::stderr().flush();
}

struct State {
    root: PathBuf,
    sock: PathBuf,
    spawned: bool,
    spawn_ms: u64,
    daemon_pid: Option<u64>,
    connect_ms: u64,
    calls: u64,
}

pub fn run(root: PathBuf, sock: Option<PathBuf>) -> ! {
    let sock = sock.unwrap_or_else(|| root.join("run/hwaro.sock"));
    let mut state = State {
        root,
        sock,
        spawned: false,
        spawn_ms: 0,
        daemon_pid: None,
        connect_ms: 0,
        calls: 0,
    };
    log_err(format!(
        "ready pid={} root={} sock={} (stdio JSON-RPC 2.0, daemon auto-spawn on demand)",
        std::process::id(),
        state.root.display(),
        state.sock.display()
    ));
    if let Err(e) = std::fs::create_dir_all(state.root.join("run")) {
        log_err(format!("cannot create run dir: {e}"));
    }

    let stdin = std::io::stdin();
    let stdout = std::io::stdout();
    let mut out = stdout.lock();
    let mut input = stdin.lock();
    let mut line = String::new();
    loop {
        line.clear();
        match input.read_line(&mut line) {
            Ok(0) => break,
            Ok(_) => {}
            Err(e) => {
                log_err(format!("stdin read failed: {e}"));
                break;
            }
        }
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let req: Value = match serde_json::from_str(trimmed) {
            Ok(v) => v,
            Err(e) => {
                write_msg(
                    &mut out,
                    json!({"jsonrpc": "2.0", "id": Value::Null, "error": {"code": -32700, "message": format!("parse error: {e}")}}),
                );
                continue;
            }
        };
        let id = req.get("id").cloned();
        let method = req.get("method").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let params = req.get("params").cloned().unwrap_or(Value::Null);
        let t = Instant::now();
        let handled: Result<Value, (i64, String)> = match method.as_str() {
            "initialize" => Ok(initialize(&params)),
            "notifications/initialized" | "initialized" | "notifications/cancelled" | "notifications/roots/list_changed" => {
                Ok(Value::Null)
            }
            "ping" => Ok(json!({})),
            "tools/list" => Ok(json!({"tools": tool_defs()})),
            "tools/call" => tools_call(&mut state, &params, &mut out),
            other => Err((-32601, format!("method not found: {other}"))),
        };
        if id.is_none() {
            if let Err((_, msg)) = handled {
                log_err(format!("notification {method} ignored: {msg}"));
            }
            continue;
        }
        let msg = match handled {
            Ok(result) => json!({"jsonrpc": "2.0", "id": id, "result": result}),
            Err((code, message)) => json!({"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}),
        };
        log_err(format!("rpc method={method} ms={}", t.elapsed().as_millis()));
        write_msg(&mut out, msg);
    }
    log_err("stdin closed — exiting");
    std::process::exit(0)
}

fn write_msg(out: &mut impl Write, msg: Value) {
    let line = msg.to_string();
    let _ = out.write_all(line.as_bytes());
    let _ = out.write_all(b"\n");
    let _ = out.flush();
}

// ------------------------------------------------------------------ MCP methods

fn initialize(params: &Value) -> Value {
    let requested = params.get("protocolVersion").and_then(|v| v.as_str()).unwrap_or(PROTOCOL_FALLBACK);
    json!({
        "protocolVersion": requested,
        "capabilities": {"tools": {"listChanged": false}},
        "serverInfo": {"name": SERVER_NAME, "version": VERSION},
        "instructions": "hwaro — warm WebGPU render daemon. hwaro_render runs a Psychoscript 0.10 scene (hw.kit.* helpers, hw.kit.gltf pose/poseBlend, hw.renderFramePng/hw.frames) with optional width/height/contact_sheet, script_timeout_ms (1..=600000, default 30000) and opt-in erasable typescript and returns a job id; hwaro_status reports progress; hwaro_wait polls a job to completion (optional timeout_ms, emits notifications/progress when _meta.progressToken is supplied) and returns the same payload as hwaro_result; hwaro_result returns MP4, frames/frames_dir/artifacts_dir/frame_pattern/png_count, contact_sheet, js_log_lines/js_log_tail, texture_bytes, wall time and an image preview chosen by attach: full|small|none (default small; image content block + structuredContent.attach metadata). Typed errors carry script line:column. Failed/canceled jobs return ok=false with isError=true and the terminal error; hwaro_snapshot returns the data-only session snapshot file (including typescript/script_timeout_ms).",
    })
}

fn tool_defs() -> Value {
    json!([
        {
            "name": "hwaro_render",
            "description": "Submit a Psychoscript scene to the warm hwaro GPU daemon. Creates a data-only session (script + seed + params), queues one render job (max_concurrent_renders=1) and returns the job id immediately.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "script": {"type": "string", "description": "Psychoscript (confined JS) scene source. hw.kit.* helpers (camera/mesh/material/light/gltf/draw/postFX/tween) are available; hw.kit.gltf returns pose(time, animation, opts), wrapTime(animation, time, opts) and poseBlend(clips) for animated GLB; frames are emitted with hw.renderFramePng(cv, 'frame_%04d.png') and counted with hw.frames()."},
                    "seed": {"type": "integer", "minimum": 0, "description": "Deterministic seed handed to the script as `seed` (default 0)."},
                    "width": {"type": "integer", "minimum": 1, "maximum": 4096, "description": "Canvas width in pixels (default 640)."},
                    "height": {"type": "integer", "minimum": 1, "maximum": 4096, "description": "Canvas height in pixels (default 480)."},
                    "frames": {"type": "integer", "minimum": 1, "maximum": 3600, "description": "Frame count (default 120)."},
                    "fps": {"type": "integer", "minimum": 1, "maximum": 120, "description": "MP4 frame rate (default 24)."},
                    "script_timeout_ms": {"type": "integer", "minimum": 1, "maximum": 600000, "description": "Per-job script execution budget in milliseconds (1..=600000, default 30000; measured as thread CPU time so host rendering is not charged)."},
                    "typescript": {"type": "boolean", "description": "Opt-in erasable TypeScript mode for the scene source (default false; stored on the session and preserved in snapshots)."},
                    "contact_sheet": {
                        "type": "object",
                        "description": "Opt-in deterministic contact sheet PNG composed from selected frames (default off).",
                        "properties": {
                            "tiles": {"type": "integer", "minimum": 1, "maximum": 32, "description": "Number of tiles T=min(tiles, frames) (default 12)."},
                            "tile_width": {"type": "integer", "minimum": 16, "maximum": 512, "description": "Tile width in pixels (default 160); tile height preserves frame aspect."},
                            "cols": {"type": "integer", "minimum": 1, "maximum": 8, "description": "Grid columns (default min(T, ceil(sqrt(T))))."}
                        },
                        "additionalProperties": false
                    },
                    "session": {"type": "string", "description": "Optional: submit into an existing session instead of creating one (e.g. a session brought back by hwaro_snapshot mode=load). When set, the script is taken from that session."}
                },
                "additionalProperties": false
            }
        },
        {
            "name": "hwaro_status",
            "description": "Progress of one job: status (queued|running|done|failed), frames_done/frames_total, elapsed_ms.",
            "inputSchema": {
                "type": "object",
                "properties": {"job": {"type": "string", "description": "Job id from hwaro_render (e.g. j7)."}},
                "required": ["job"],
                "additionalProperties": false
            }
        },
        {
            "name": "hwaro_result",
            "description": "Final artifacts of one job: status, MP4 path (checked to exist on disk), frames_dir/artifacts_dir, frame_pattern, png_count, contact_sheet (path+exists, or null), js_log_lines/js_log_tail (last 20 lines), texture_bytes, frame count, MP4 bytes and wall time, plus an image preview content block chosen by attach (default small; structuredContent.attach describes mode/source/path/width/height/bytes/scaled). A failed job returns ok=false with isError=true and the terminal error; a canceled job returns ok=false with status=canceled and note 'job canceled (terminal)'.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "job": {"type": "string", "description": "Job id from hwaro_render."},
                    "attach": {"type": "string", "enum": ["full", "small", "none"], "description": "Preview image attachment: full = original source PNG bytes (contact_sheet when present, else first frame_*.png); small (default) = max side 512px deterministic box average; none = no image block."}
                },
                "required": ["job"],
                "additionalProperties": false
            }
        },
        {
            "name": "hwaro_wait",
            "description": "Wait for one job to reach a terminal status (done|failed|canceled). Polls the daemon every 25ms; when params._meta.progressToken is provided, emits notifications/progress lines (progress = frames_done, total = frames_total, first state and each frame-count increase). On done returns the same result payload as hwaro_result (with attach image preview, default small, plus waited_ms/polls/progress_notifications); failed/canceled return terminal payloads with isError=true. With timeout_ms, returns ok=true done=false timed_out=true and the current status instead of waiting forever.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "job": {"type": "string", "description": "Job id from hwaro_render."},
                    "timeout_ms": {"type": "integer", "minimum": 1, "maximum": 3600000, "description": "Maximum wait in milliseconds (1..=3600000). Omit to wait until the job finishes."},
                    "attach": {"type": "string", "enum": ["full", "small", "none"], "description": "Preview image attachment for a done job (default small)."}
                },
                "required": ["job"],
                "additionalProperties": false
            }
        },
        {
            "name": "hwaro_snapshot",
            "description": "Data-only session snapshot (script + seed + params + typescript flag, no live VM tokens): mode=save returns the snapshot file including typescript and script_timeout_ms, mode=load puts that snapshot back into the daemon so it can be submitted again (replay / rollback).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "session": {"type": "string", "description": "Session id from hwaro_render (e.g. s3)."},
                    "mode": {"type": "string", "enum": ["save", "load"], "description": "save (default) returns the snapshot file; load restores it into the daemon session store."}
                },
                "required": ["session"],
                "additionalProperties": false
            }
        },
        {
            "name": "hwaro_cancel",
            "description": "Cancel one job. A queued job ends immediately (nothing is rendered); a running job stops at the next frame boundary, its partial artifacts are discarded and the job ends as canceled.",
            "inputSchema": {
                "type": "object",
                "properties": {"job": {"type": "string", "description": "Job id from hwaro_render."}},
                "required": ["job"],
                "additionalProperties": false
            }
        }
    ])
}

fn emit_progress(out: &mut impl Write, token: &Value, progress: u64, total: u64, message: &str) {
    write_msg(
        out,
        json!({
            "jsonrpc": "2.0",
            "method": "notifications/progress",
            "params": {
                "progressToken": token,
                "progress": progress,
                "total": total,
                "message": message,
            }
        }),
    );
}

/// Attach a preview image block for a done payload (design agent-loop-plan §2.2). Inserts
/// structuredContent.attach and returns the MCP image content block when one was produced.
fn apply_attach(mode: AttachMode, payload: &mut Value) -> Result<Option<Value>, String> {
    let (meta, png) = preview::attach(mode, payload)?;
    if let Some(obj) = payload.as_object_mut() {
        obj.insert("attach".to_string(), meta);
    }
    Ok(png.map(|bytes| {
        json!({
            "type": "image",
            "data": preview::base64_encode(&bytes),
            "mimeType": "image/png",
        })
    }))
}

fn tools_call(state: &mut State, params: &Value, out: &mut impl Write) -> Result<Value, (i64, String)> {
    let name = params
        .get("name")
        .and_then(|v| v.as_str())
        .ok_or((-32602, "tools/call requires params.name".to_string()))?;
    let args = params.get("arguments").cloned().unwrap_or_else(|| json!({}));
    let t = Instant::now();
    let result: Result<(Value, Option<Value>), String> = match name {
        "hwaro_render" => tool_render(state, &args).map(|p| (p, None)),
        "hwaro_status" => tool_status(state, &args).map(|p| (p, None)),
        "hwaro_result" => tool_result(state, &args),
        "hwaro_wait" => tool_wait(state, &args, params, out),
        "hwaro_snapshot" => tool_snapshot(state, &args).map(|p| (p, None)),
        "hwaro_cancel" => tool_cancel(state, &args).map(|p| (p, None)),
        other => return Err((-32602, format!("unknown tool: {other}"))),
    };
    let rpc_ms = t.elapsed().as_millis() as u64;
    let (mut payload, image, is_error) = match result {
        Ok((payload, image)) => {
            let failed = payload.get("ok").and_then(|v| v.as_bool()) == Some(false);
            (payload, image, failed)
        }
        Err(err) => (json!({"tool": name, "ok": false, "error": err}), None, true),
    };
    if let Some(obj) = payload.as_object_mut() {
        obj.insert("tool".to_string(), json!(name));
        obj.insert("rpc_ms".to_string(), json!(rpc_ms));
        obj.insert("daemon".to_string(), daemon_meta(state));
    }
    let text = serde_json::to_string_pretty(&payload).unwrap_or_else(|_| payload.to_string());
    log_err(format!("tool={name} is_error={is_error} rpc_ms={rpc_ms}"));
    let mut content = vec![json!({"type": "text", "text": text})];
    if let Some(img) = image {
        content.push(img);
    }
    Ok(json!({
        "content": content,
        "structuredContent": payload,
        "isError": is_error
    }))
}

// ------------------------------------------------------------------ tools

fn tool_render(state: &mut State, args: &Value) -> Result<Value, String> {
    let script = args.get("script").and_then(|v| v.as_str()).unwrap_or("");
    let reuse = args.get("session").and_then(|v| v.as_str()).map(|s| s.to_string());
    if reuse.is_none() && script.trim().is_empty() {
        return Err("hwaro_render requires a non-empty `script` string (or an existing `session`)".to_string());
    }
    let seed = args.get("seed").and_then(|v| v.as_u64()).unwrap_or(0);
    let typescript = args.get("typescript").and_then(|v| v.as_bool()).unwrap_or(false);
    let mut params = serde_json::Map::new();
    for key in ["width", "height", "frames", "fps"] {
        if let Some(v) = args.get(key).and_then(|v| v.as_u64()) {
            params.insert(key.to_string(), json!(v));
        }
    }
    if let Some(v) = args.get("script_timeout_ms") {
        if !v.is_null() {
            params.insert("script_timeout_ms".to_string(), v.clone());
        }
    }
    if let Some(v) = args.get("contact_sheet") {
        if !v.is_null() {
            params.insert("contact_sheet".to_string(), v.clone());
        }
    }

    let (session, created) = match &reuse {
        Some(sid) => (sid.clone(), Value::Null),
        None => {
            let created = daemon_call(
                state,
                &json!({"op": "create_session", "script": script, "seed": seed, "typescript": typescript, "params": Value::Object(params.clone())}),
            )?;
            if !is_ok(&created) {
                return Err(format!("daemon rejected create_session: {created}"));
            }
            (created.get("session_id").and_then(|v| v.as_str()).unwrap_or("").to_string(), created)
        }
    };
    let submitted = daemon_call(
        state,
        &json!({"op": "submit", "session_id": session, "params": Value::Object(params)}),
    )?;
    if !is_ok(&submitted) {
        return Err(format!("daemon rejected submit: {submitted}"));
    }
    let job_id = submitted.get("job_id").and_then(|v| v.as_str()).unwrap_or("").to_string();
    let job = submitted.get("job").cloned().unwrap_or(Value::Null);
    let echo_sheet = match args.get("contact_sheet") {
        Some(v) if !v.is_null() => v.clone(),
        _ => job
            .get("params")
            .and_then(|p| p.get("contact_sheet"))
            .cloned()
            .unwrap_or(Value::Null),
    };
    Ok(json!({
        "ok": true,
        "job": job_id,
        "session": session,
        "session_file": created.get("session_file").cloned().unwrap_or(Value::Null),
        "status": job.get("status").cloned().unwrap_or(json!("queued")),
        "width": job.get("params").and_then(|p| p.get("width")).cloned().unwrap_or(Value::Null),
        "height": job.get("params").and_then(|p| p.get("height")).cloned().unwrap_or(Value::Null),
        "frames": job.get("params").and_then(|p| p.get("frames")).cloned().unwrap_or(Value::Null),
        "fps": job.get("params").and_then(|p| p.get("fps")).cloned().unwrap_or(Value::Null),
        "contact_sheet": echo_sheet,
        "seed": seed,
        "typescript": if reuse.is_some() {
            submitted.get("session_typescript").cloned().unwrap_or(Value::Null)
        } else {
            created.get("typescript").cloned().unwrap_or(json!(typescript))
        },
        "script_timeout_ms": job.get("params").and_then(|p| p.get("script_timeout_ms")).cloned().unwrap_or(Value::Null),
        "queue_depth": submitted.get("queue_depth").cloned().unwrap_or(Value::Null),
        "texture_bytes": job.get("texture_bytes").cloned().unwrap_or(Value::Null),
    }))
}

fn job_arg(args: &Value, key: &str) -> Result<String, String> {
    args.get(key)
        .and_then(|v| v.as_str())
        .map(|s| s.to_string())
        .ok_or_else(|| format!("missing `{key}`"))
}

fn tool_status(state: &mut State, args: &Value) -> Result<Value, String> {
    let job_id = job_arg(args, "job")?;
    let res = daemon_call(state, &json!({"op": "status", "job_id": job_id}))?;
    if !is_ok(&res) {
        return Err(format!("daemon status failed: {res}"));
    }
    let job = res.get("job").cloned().unwrap_or(Value::Null);
    let frames_total = job.get("params").and_then(|p| p.get("frames")).and_then(|v| v.as_u64()).unwrap_or(0);
    let frames_done = job.get("frames_done").and_then(|v| v.as_u64()).unwrap_or(0);
    let progress = if frames_total > 0 { (frames_done as f64 / frames_total as f64 * 1000.0).round() / 10.0 } else { 0.0 };
    Ok(json!({
        "ok": true,
        "job": job_id,
        "status": job.get("status").cloned().unwrap_or(Value::Null),
        "frames_done": frames_done,
        "frames_total": frames_total,
        "progress_pct": progress,
        "elapsed_ms": job.get("elapsed_ms").cloned().unwrap_or(Value::Null),
        "queue_depth": job.get("queue_depth").cloned().unwrap_or(Value::Null),
        "error": job.get("error").cloned().unwrap_or(Value::Null),
        "texture_bytes": job.get("texture_bytes").cloned().unwrap_or(Value::Null),
    }))
}

fn frames_total_of(job: &Value) -> Value {
    job.get("params").and_then(|p| p.get("frames")).cloned().unwrap_or(Value::Null)
}

fn failed_payload(job_id: &str, job: &Value) -> Value {
    json!({
        "ok": false,
        "job": job_id,
        "status": "failed",
        "frames_done": job.get("frames_done").cloned().unwrap_or(Value::Null),
        "frames_total": frames_total_of(job),
        "error": job.get("error").cloned().unwrap_or(Value::Null),
        "note": "job failed (terminal)",
    })
}

fn canceled_payload(job_id: &str, job: &Value) -> Value {
    json!({
        "ok": false,
        "job": job_id,
        "status": "canceled",
        "frames_done": job.get("frames_done").cloned().unwrap_or(Value::Null),
        "frames_total": frames_total_of(job),
        "error": job.get("error").cloned().unwrap_or(Value::Null),
        "note": "job canceled (terminal)",
    })
}

fn attach_mode_arg(args: &Value) -> Result<AttachMode, String> {
    match args.get("attach") {
        Some(v) if !v.is_null() => AttachMode::parse(v.as_str().unwrap_or("")),
        _ => Ok(AttachMode::Small),
    }
}

fn tool_result(state: &mut State, args: &Value) -> Result<(Value, Option<Value>), String> {
    let job_id = job_arg(args, "job")?;
    let mode = attach_mode_arg(args)?;
    let res = daemon_call(state, &json!({"op": "result", "job_id": job_id}))?;
    if !is_ok(&res) {
        return Err(format!("daemon result failed: {res}"));
    }
    let job = res.get("job").cloned().unwrap_or(Value::Null);
    let status = job.get("status").cloned().unwrap_or(Value::Null);
    if status.as_str() == Some("failed") {
        return Ok((failed_payload(&job_id, &job), None));
    }
    if status.as_str() == Some("canceled") {
        return Ok((canceled_payload(&job_id, &job), None));
    }
    if status.as_str() != Some("done") {
        return Ok((
            json!({
                "ok": true,
                "job": job_id,
                "status": status,
                "frames_done": job.get("frames_done").cloned().unwrap_or(Value::Null),
                "frames_total": frames_total_of(&job),
                "error": job.get("error").cloned().unwrap_or(Value::Null),
                "note": "job has not finished yet — poll hwaro_status",
            }),
            None,
        ));
    }
    let mut payload = build_done_payload(&job_id, &job);
    let image = apply_attach(mode, &mut payload)?;
    Ok((payload, image))
}

/// Shared done-job payload builder: hwaro_result and hwaro_wait(done) return the same fields.
fn build_done_payload(job_id: &str, job: &Value) -> Value {
    let mp4 = job.get("mp4").and_then(|v| v.as_str()).unwrap_or("").to_string();
    let result_json = job.get("result_json").and_then(|v| v.as_str()).unwrap_or("").to_string();

    // richer numbers come from the daemon's own result.json (frames/fps/render_ms/encode_ms/js_log)
    let mut detail = Value::Null;
    if !result_json.is_empty() {
        if let Ok(text) = std::fs::read_to_string(&result_json) {
            if let Ok(v) = serde_json::from_str::<Value>(&text) {
                detail = v;
            }
        }
    }
    let from_detail = |key: &str| -> Value {
        detail.get(key).cloned().unwrap_or(Value::Null)
    };
    let mp4_bytes = job
        .get("mp4_bytes")
        .cloned()
        .unwrap_or(Value::Null)
        .as_u64()
        .or_else(|| std::fs::metadata(&mp4).ok().map(|m| m.len()))
        .unwrap_or(0);
    let mp4_exists = !mp4.is_empty() && Path::new(&mp4).is_file();
    let frames = from_detail("frames");
    let wall_ms = job
        .get("elapsed_ms")
        .cloned()
        .unwrap_or_else(|| from_detail("elapsed_ms"));
    let artifacts_dir = Path::new(&mp4)
        .parent()
        .map(|p| p.to_string_lossy().into_owned())
        .unwrap_or_default();
    let frames_dir = match from_detail("frames_dir").as_str() {
        Some(s) if !s.is_empty() => s.to_string(),
        _ => artifacts_dir.clone(),
    };
    let frame_pattern = match from_detail("frame_pattern").as_str() {
        Some(s) if !s.is_empty() => s.to_string(),
        _ => "frame_%04d.png".to_string(),
    };
    let png_count = if artifacts_dir.is_empty() {
        0u64
    } else {
        std::fs::read_dir(&artifacts_dir)
            .map(|rd| {
                rd.flatten()
                    .filter(|e| {
                        let name = e.file_name().to_string_lossy().into_owned();
                        name.starts_with("frame_") && name.ends_with(".png")
                    })
                    .count() as u64
            })
            .unwrap_or(0)
    };
    let mut contact_sheet = from_detail("contact_sheet");
    if let Some(obj) = contact_sheet.as_object_mut() {
        let path = obj
            .get("path")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string();
        let exists = !path.is_empty() && Path::new(&path).is_file();
        obj.insert("exists".to_string(), json!(exists));
    } else if let Some(path) = job.get("contact_sheet").and_then(|v| v.as_str()) {
        contact_sheet = json!({
            "path": path,
            "exists": !path.is_empty() && Path::new(path).is_file(),
        });
    }
    let js_log: Vec<Value> = detail
        .get("js_log")
        .and_then(|v| v.as_array())
        .cloned()
        .unwrap_or_default();
    let js_log_lines = js_log.len();
    let js_log_tail: Vec<Value> = js_log.iter().rev().take(20).rev().cloned().collect();
    let texture_bytes = {
        let v = from_detail("texture_bytes");
        if v.is_null() {
            job.get("texture_bytes").cloned().unwrap_or(Value::Null)
        } else {
            v
        }
    };

    json!({
        "ok": mp4_exists,
        "job": job_id,
        "session": job.get("session_id").cloned().unwrap_or(Value::Null),
        "status": "done",
        "mp4": mp4,
        "mp4_exists": mp4_exists,
        "mp4_bytes": mp4_bytes,
        "frames": frames,
        "fps": from_detail("fps"),
        "width": job.get("params").and_then(|p| p.get("width")).cloned().unwrap_or(Value::Null),
        "height": job.get("params").and_then(|p| p.get("height")).cloned().unwrap_or(Value::Null),
        "render_ms": from_detail("render_ms"),
        "encode_ms": from_detail("encode_ms"),
        "wall_ms": wall_ms,
        "artifacts_dir": artifacts_dir,
        "frames_dir": frames_dir,
        "result_json": result_json,
        "frame_pattern": frame_pattern,
        "png_count": png_count,
        "contact_sheet": contact_sheet,
        "js_log_lines": js_log_lines,
        "js_log_tail": js_log_tail,
        "texture_bytes": texture_bytes,
        "seed": from_detail("seed"),
        "daemon_pid": job.get("daemon_pid").cloned().unwrap_or(Value::Null),
    })
}

fn add_wait_fields(payload: &mut Value, waited_ms: u64, polls: u64, progress_notifications: u64) {
    if let Some(obj) = payload.as_object_mut() {
        obj.insert("waited_ms".to_string(), json!(waited_ms));
        obj.insert("polls".to_string(), json!(polls));
        obj.insert("progress_notifications".to_string(), json!(progress_notifications));
    }
}

fn tool_wait(
    state: &mut State,
    args: &Value,
    params: &Value,
    out: &mut impl Write,
) -> Result<(Value, Option<Value>), String> {
    let job_id = job_arg(args, "job")?;
    let timeout_ms = match args.get("timeout_ms") {
        Some(v) if !v.is_null() => {
            let ms = v
                .as_u64()
                .ok_or_else(|| "timeout_ms must be within 1..=3600000".to_string())?;
            if !(1..=3_600_000).contains(&ms) {
                return Err("timeout_ms must be within 1..=3600000".to_string());
            }
            Some(ms)
        }
        _ => None,
    };
    let mode = attach_mode_arg(args)?;
    let token = params.get("_meta").and_then(|m| m.get("progressToken")).cloned();
    let t0 = Instant::now();
    let deadline = timeout_ms.map(|ms| t0 + Duration::from_millis(ms));
    let mut polls: u64 = 0;
    let mut progress_notifications: u64 = 0;
    let mut last_progress: Option<u64> = None;
    loop {
        let res = daemon_call(state, &json!({"op": "status", "job_id": job_id}))?;
        if !is_ok(&res) {
            return Err(format!("daemon status failed: {res}"));
        }
        polls += 1;
        let job = res.get("job").cloned().unwrap_or(Value::Null);
        let status = job.get("status").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let frames_done = job.get("frames_done").and_then(|v| v.as_u64()).unwrap_or(0);
        let frames_total = job
            .get("params")
            .and_then(|p| p.get("frames"))
            .and_then(|v| v.as_u64())
            .unwrap_or(0);
        // One notification on the first state, then only when frames_done increases, so
        // progress is monotonic and never exceeds total even when status changes at a fixed frame.
        let send_progress = match last_progress {
            None => true,
            Some(prev) => frames_done > prev,
        };
        if send_progress {
            last_progress = Some(frames_done);
            if let Some(tok) = &token {
                let total = frames_total.max(frames_done);
                let msg = format!("status={status} frames={frames_done}/{frames_total}");
                emit_progress(out, tok, frames_done, total, &msg);
                progress_notifications += 1;
            }
        }
        let waited_ms = t0.elapsed().as_millis() as u64;
        if status == "done" {
            let mut payload = build_done_payload(&job_id, &job);
            let image = apply_attach(mode, &mut payload)?;
            add_wait_fields(&mut payload, waited_ms, polls, progress_notifications);
            return Ok((payload, image));
        }
        if status == "failed" {
            let mut payload = failed_payload(&job_id, &job);
            add_wait_fields(&mut payload, waited_ms, polls, progress_notifications);
            return Ok((payload, None));
        }
        if status == "canceled" {
            let mut payload = canceled_payload(&job_id, &job);
            add_wait_fields(&mut payload, waited_ms, polls, progress_notifications);
            return Ok((payload, None));
        }
        if let Some(dl) = deadline {
            if Instant::now() >= dl {
                let payload = json!({
                    "ok": true,
                    "job": job_id,
                    "done": false,
                    "timed_out": true,
                    "status": status,
                    "frames_done": frames_done,
                    "frames_total": frames_total,
                    "error": job.get("error").cloned().unwrap_or(Value::Null),
                    "note": "hwaro_wait timeout_ms elapsed — job has not finished",
                    "waited_ms": waited_ms,
                    "polls": polls,
                    "progress_notifications": progress_notifications,
                });
                return Ok((payload, None));
            }
        }
        std::thread::sleep(Duration::from_millis(25));
    }
}

fn tool_cancel(state: &mut State, args: &Value) -> Result<Value, String> {
    let job_id = job_arg(args, "job")?;
    let res = daemon_call(state, &json!({"op": "cancel", "job_id": job_id}))?;
    if !is_ok(&res) {
        let err = res.get("error").and_then(|v| v.as_str()).unwrap_or("cancel_failed");
        return Err(format!("daemon rejected cancel ({err}): {res}"));
    }
    let job = res.get("job").cloned().unwrap_or(Value::Null);
    Ok(json!({
        "ok": true,
        "job": job_id,
        "phase": res.get("phase").cloned().unwrap_or(Value::Null),
        "status": job.get("status").cloned().unwrap_or(Value::Null),
        "canceled": res.get("canceled").cloned().unwrap_or(json!(false)),
        "cancel_requested": res.get("cancel_requested").cloned().unwrap_or(json!(false)),
        "frames_done": job.get("frames_done").cloned().unwrap_or(Value::Null),
        "frames_total": job.get("params").and_then(|p| p.get("frames")).cloned().unwrap_or(Value::Null),
        "detail": res.get("detail").cloned().unwrap_or(Value::Null),
    }))
}

fn tool_snapshot(state: &mut State, args: &Value) -> Result<Value, String> {
    let session_id = job_arg(args, "session")?;
    let mode = args.get("mode").and_then(|v| v.as_str()).unwrap_or("save");
    if mode == "load" {
        // design §10: snapshot(save/load) — the same data-only file goes back into the daemon
        let res = daemon_call(state, &json!({"op": "load_session", "session_id": session_id}))?;
        if !is_ok(&res) {
            let err = res.get("error").and_then(|v| v.as_str()).unwrap_or("load_failed");
            return Err(format!("daemon rejected load_session ({err}): {res}"));
        }
        let mut out = res.clone();
        if let Some(obj) = out.as_object_mut() {
            obj.insert("mode".to_string(), json!("load"));
            obj.insert("loaded_session".to_string(), res.get("session").cloned().unwrap_or(Value::Null));
        }
        return Ok(out);
    }
    if mode != "save" {
        return Err(format!("hwaro_snapshot mode must be save or load (got {mode})"));
    }
    let file = state.root.join("sessions").join(format!("{session_id}.json"));
    let exists = file.is_file();
    let mut out = json!({
        "ok": exists,
        "session": session_id,
        "snapshot_file": file.to_string_lossy(),
        "exists": exists,
    });
    if let Ok(text) = std::fs::read_to_string(&file) {
        if let Ok(v) = serde_json::from_str::<Value>(&text) {
            if let Some(obj) = out.as_object_mut() {
                obj.insert("bytes".to_string(), json!(text.len()));
                obj.insert("fingerprint".to_string(), json!(fnv1a64(&text)));
                obj.insert("seed".to_string(), v.get("seed").cloned().unwrap_or(Value::Null));
                obj.insert("params".to_string(), v.get("params").cloned().unwrap_or(Value::Null));
                obj.insert("typescript".to_string(), v.get("typescript").cloned().unwrap_or(json!(false)));
                obj.insert("script_bytes".to_string(), json!(v.get("script").and_then(|s| s.as_str()).map(|s| s.len()).unwrap_or(0)));
                obj.insert("kind".to_string(), json!("data_only (script + seed + params; no live VM tokens)"));
            }
        }
    }
    Ok(out)
}

/// Design §10 등록 DX: print the opencode.jsonc block `mcp.servers.hwaro` to stdout and nothing
/// else. No config file is written and nothing is registered — the user pastes it.
pub fn print_config(root: &Path) {
    let exe = std::env::current_exe()
        .map(|p| p.to_string_lossy().into_owned())
        .unwrap_or_else(|_| format!("{}/target/release/hwarod", root.display()));
    let block = json!({
        "mcp": {
            "servers": {
                "hwaro": {"type": "local", "command": [exe, "mcp"]}
            }
        }
    });
    println!("{}", serde_json::to_string_pretty(&block).unwrap_or_default());
}

fn fnv1a64(text: &str) -> String {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for b in text.as_bytes() {
        h ^= *b as u64;
        h = h.wrapping_mul(0x100_0000_01b3);
    }
    format!("{h:016x}")
}

// ------------------------------------------------------------------ daemon link (thin proxy)

fn is_ok(res: &Value) -> bool {
    res.get("ok").and_then(|v| v.as_bool()).unwrap_or(false)
}

fn daemon_meta(state: &State) -> Value {
    json!({
        "pid": state.daemon_pid,
        "sock": state.sock.to_string_lossy(),
        "auto_spawned": state.spawned,
        "spawn_ms": state.spawn_ms,
        "connect_ms": state.connect_ms,
        "calls": state.calls,
    })
}

fn daemon_call(state: &mut State, req: &Value) -> Result<Value, String> {
    let mut last = String::new();
    for _ in 0..2 {
        ensure_daemon(state)?;
        match daemon_once(&state.sock, req) {
            Ok(res) => {
                state.calls += 1;
                return Ok(res);
            }
            Err(e) => {
                last = e;
                // the daemon went away between the probe and the call: drop the stale socket and retry once
                let _ = std::fs::remove_file(&state.sock);
                state.spawned = false;
            }
        }
    }
    Err(format!("daemon call failed after retry: {last}"))
}

fn daemon_once(sock: &Path, req: &Value) -> Result<Value, String> {
    let mut stream = UnixStream::connect(sock).map_err(|e| format!("connect {}: {e}", sock.display()))?;
    let line = serde_json::to_string(req).map_err(|e| e.to_string())?;
    stream.write_all(line.as_bytes()).map_err(|e| format!("write: {e}"))?;
    stream.write_all(b"\n").map_err(|e| format!("write: {e}"))?;
    stream.flush().map_err(|e| format!("flush: {e}"))?;
    let mut reader = BufReader::new(stream);
    let mut out = String::new();
    reader.read_line(&mut out).map_err(|e| format!("read: {e}"))?;
    if out.trim().is_empty() {
        return Err("empty daemon response".to_string());
    }
    serde_json::from_str(out.trim()).map_err(|e| format!("bad daemon response: {e}"))
}

fn ensure_daemon(state: &mut State) -> Result<(), String> {
    let t_probe = Instant::now();
    if UnixStream::connect(&state.sock).is_ok() {
        state.connect_ms = t_probe.elapsed().as_millis() as u64;
        if state.daemon_pid.is_none() {
            if let Ok(pong) = daemon_once(&state.sock, &json!({"op": "ping"})) {
                state.daemon_pid = pong.get("pid").and_then(|v| v.as_u64());
            }
        }
        return Ok(());
    }
    // no daemon: a leftover socket file (crash) must not survive a fresh bind
    if state.sock.exists() {
        let _ = std::fs::remove_file(&state.sock);
    }
    let t = Instant::now();
    spawn_daemon(state)?;
    let mut last = String::new();
    for _ in 0..1200 {
        if state.sock.exists() && UnixStream::connect(&state.sock).is_ok() {
            state.spawned = true;
            state.spawn_ms = t.elapsed().as_millis() as u64;
            state.connect_ms = state.spawn_ms;
            if let Ok(pong) = daemon_once(&state.sock, &json!({"op": "ping"})) {
                state.daemon_pid = pong.get("pid").and_then(|v| v.as_u64());
            }
            log_err(format!(
                "daemon auto-spawned pid={:?} spawn_ms={} sock={}",
                state.daemon_pid, state.spawn_ms, state.sock.display()
            ));
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(25));
        last = std::fs::read_to_string(state.root.join("run/daemon.log"))
            .map(|s| s.lines().last().unwrap_or("").to_string())
            .unwrap_or_default();
    }
    Err(format!("daemon did not come up at {} within 30s (log tail: {last})", state.sock.display()))
}

fn spawn_daemon(state: &mut State) -> Result<(), String> {
    let exe = std::env::current_exe().map_err(|e| format!("current_exe: {e}"))?;
    let log_path = state.root.join("run/daemon.log");
    if let Some(dir) = log_path.parent() {
        let _ = std::fs::create_dir_all(dir);
    }
    let log = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(&log_path)
        .map_err(|e| format!("open {}: {e}", log_path.display()))?;
    let stderr_log = log.try_clone().map_err(|e| format!("clone log: {e}"))?;
    let child = Command::new(&exe)
        .arg("daemon")
        .arg("--root")
        .arg(&state.root)
        .arg("--sock")
        .arg(&state.sock)
        .stdin(Stdio::null())
        .stdout(Stdio::from(log))
        .stderr(Stdio::from(stderr_log))
        .spawn()
        .map_err(|e| format!("spawn {} daemon: {e}", exe.display()))?;
    state.daemon_pid = Some(child.id() as u64);
    log_err(format!("spawned daemon pid={} exe={} log={}", child.id(), exe.display(), log_path.display()));
    Ok(())
}