// Stage 2 MCP client example — spawns `hwarod mcp` and drives the stdio JSON-RPC surface.
// Stage 2 + agent-loop MCP surface (6 tools, incl. hwaro_wait).
//
//   mcp_client [<hwarod path>]        # HWARO_ROOT, HWARO_SCRIPT, HWARO_MCP_FRAMES, HWARO_MCP_SEED
//
// Order: initialize -> notifications/initialized -> tools/list -> hwaro_render -> hwaro_status (poll)
//        -> hwaro_result -> hwaro_snapshot. Prints one `MCP OK <step>` line per step with measured times.
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Read, Write};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::time::{Duration, Instant};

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
                eprintln!("[client] stray message: {trimmed}");
                continue;
            }
            if let Some(err) = msg.get("error") {
                return Err(format!("{method}: rpc error {err}"));
            }
            return msg.get("result").cloned().ok_or_else(|| format!("{method}: response without result"));
        }
    }

    fn tool(&mut self, name: &str, args: Value) -> Result<Value, String> {
        let res = self.request("tools/call", json!({"name": name, "arguments": args}))?;
        if res.get("isError").and_then(|v| v.as_bool()) == Some(true) {
            let text = res
                .get("content")
                .and_then(|c| c.get(0))
                .and_then(|c| c.get("text"))
                .and_then(|t| t.as_str())
                .unwrap_or("?");
            return Err(format!("{name} returned isError: {text}"));
        }
        Ok(res)
    }
}

fn structured(res: &Value) -> Value {
    res.get("structuredContent").cloned().unwrap_or(Value::Null)
}

fn text_of(res: &Value) -> String {
    res.get("content")
        .and_then(|c| c.get(0))
        .and_then(|c| c.get("text"))
        .and_then(|t| t.as_str())
        .unwrap_or("")
        .to_string()
}

fn num(v: &Value) -> u64 {
    v.as_u64().unwrap_or(0)
}

fn main() {
    let argv: Vec<String> = std::env::args().skip(1).collect();
    let root = std::env::var("HWARO_ROOT")
        .unwrap_or_else(|_| concat!(env!("CARGO_MANIFEST_DIR")).to_string());
    let bin = argv
        .first()
        .cloned()
        .or_else(|| std::env::var("HWARO_BIN").ok())
        .unwrap_or_else(|| format!("{root}/target/release/hwarod"));
    let script_path = std::env::var("HWARO_SCRIPT").unwrap_or_else(|_| format!("{root}/scripts/anim.js"));
    let frames: u64 = std::env::var("HWARO_MCP_FRAMES").ok().and_then(|v| v.parse().ok()).unwrap_or(24);
    let seed: u64 = std::env::var("HWARO_MCP_SEED").ok().and_then(|v| v.parse().ok()).unwrap_or(7);

    let mut fails: Vec<String> = Vec::new();
    let mut ok = |cond: bool, label: &str, detail: String, fails: &mut Vec<String>| {
        if cond {
            println!("MCP OK {label} {detail}");
        } else {
            println!("MCP FAIL {label} {detail}");
            fails.push(label.to_string());
        }
    };

    let script = match std::fs::read_to_string(&script_path) {
        Ok(s) => s,
        Err(e) => {
            println!("MCP FAIL setup cannot read {script_path}: {e}");
            std::process::exit(1);
        }
    };

    let t_spawn = Instant::now();
    let mut mcp = match Mcp::spawn(&bin, &root) {
        Ok(m) => m,
        Err(e) => {
            println!("MCP FAIL setup {e}");
            std::process::exit(1);
        }
    };

    // 1. initialize
    let t = Instant::now();
    let init = mcp.request(
        "initialize",
        json!({
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "hwaro-mcp-smoke", "version": env!("CARGO_PKG_VERSION")}
        }),
    );
    match init {
        Ok(res) => {
            let pv = res.get("protocolVersion").and_then(|v| v.as_str()).unwrap_or("");
            let has_tools = res.get("capabilities").and_then(|c| c.get("tools")).is_some();
            let name = res.get("serverInfo").and_then(|s| s.get("name")).and_then(|v| v.as_str()).unwrap_or("");
            ok(
                !pv.is_empty() && has_tools && name == "hwaro",
                "initialize",
                format!("protocol={pv} capabilities.tools={has_tools} server={name} wall_ms={}", t.elapsed().as_millis()),
                &mut fails,
            );
        }
        Err(e) => ok(false, "initialize", e, &mut fails),
    }

    // 2. notifications/initialized (no response expected)
    let notified = mcp.notify("notifications/initialized");
    ok(notified.is_ok(), "notifications/initialized", format!("sent={} wall_ms={}", notified.is_ok(), t.elapsed().as_millis()), &mut fails);

    // 3. tools/list
    let t = Instant::now();
    let mut tools: Vec<String> = Vec::new();
    match mcp.request("tools/list", json!({})) {
        Ok(res) => {
            if let Some(list) = res.get("tools").and_then(|v| v.as_array()) {
                for tool in list {
                    if let Some(n) = tool.get("name").and_then(|v| v.as_str()) {
                        tools.push(n.to_string());
                    }
                }
            }
            let want = [
                "hwaro_render",
                "hwaro_status",
                "hwaro_result",
                "hwaro_snapshot",
                "hwaro_cancel",
                "hwaro_wait",
            ];
            let all = want.iter().all(|w| tools.iter().any(|t| t == w));
            let schemas = res
                .get("tools")
                .and_then(|v| v.as_array())
                .map(|l| l.iter().all(|t| t.get("inputSchema").and_then(|s| s.get("type")).and_then(|v| v.as_str()) == Some("object")))
                .unwrap_or(false);
            ok(
                tools.len() == 6 && all && schemas,
                "tools/list",
                format!("count={} tools={} inputSchema=object wall_ms={}", tools.len(), tools.join(","), t.elapsed().as_millis()),
                &mut fails,
            );
        }
        Err(e) => ok(false, "tools/list", e, &mut fails),
    }

    // 4. hwaro_render — session + job submit (this is where a cold daemon gets spawned)
    let t = Instant::now();
    let render = mcp.tool(
        "hwaro_render",
        json!({"script": script, "seed": seed, "frames": frames, "fps": 24}),
    );
    let (job, session) = match render {
        Ok(res) => {
            let s = structured(&res);
            let job = s.get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let session = s.get("session").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let status = s.get("status").and_then(|v| v.as_str()).unwrap_or("");
            let daemon = s.get("daemon").cloned().unwrap_or(Value::Null);
            let spawned = daemon.get("auto_spawned").and_then(|v| v.as_bool()).unwrap_or(false);
            let spawn_ms = num(&daemon.get("spawn_ms").cloned().unwrap_or(Value::Null));
            let pid = num(&daemon.get("pid").cloned().unwrap_or(Value::Null));
            ok(
                !job.is_empty() && !session.is_empty() && (status == "queued" || status == "running"),
                "hwaro_render",
                format!(
                    "job={job} session={session} status={status} frames={frames} wall_ms={} daemon_pid={pid} daemon_auto_spawned={spawned} daemon_spawn_ms={spawn_ms}",
                    t.elapsed().as_millis()
                ),
                &mut fails,
            );
            (job, session)
        }
        Err(e) => {
            ok(false, "hwaro_render", e, &mut fails);
            (String::new(), String::new())
        }
    };

    // 5. hwaro_status — poll until done
    let t = Instant::now();
    let mut polls = 0u32;
    let mut last = Value::Null;
    let mut state = String::from("?");
    if !job.is_empty() {
        for _ in 0..1800 {
            polls += 1;
            match mcp.tool("hwaro_status", json!({"job": job})) {
                Ok(res) => {
                    last = structured(&res);
                    state = last.get("status").and_then(|v| v.as_str()).unwrap_or("?").to_string();
                    if state == "done" || state == "failed" {
                        break;
                    }
                }
                Err(e) => {
                    state = format!("error: {e}");
                    break;
                }
            }
            std::thread::sleep(Duration::from_millis(100));
        }
    }
    let fd = num(&last.get("frames_done").cloned().unwrap_or(Value::Null));
    let ft = num(&last.get("frames_total").cloned().unwrap_or(Value::Null));
    ok(
        state == "done" && fd == frames && ft == frames,
        "hwaro_status",
        format!("job={job} status={state} frames={fd}/{ft} polls={polls} wall_ms={}", t.elapsed().as_millis()),
        &mut fails,
    );

    // 6. hwaro_result — status + MP4 path + frames + bytes + wall time
    let t = Instant::now();
    let mut mp4 = String::new();
    match mcp.tool("hwaro_result", json!({"job": job})) {
        Ok(res) => {
            let s = structured(&res);
            let status = s.get("status").and_then(|v| v.as_str()).unwrap_or("");
            mp4 = s.get("mp4").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let mp4_bytes = num(&s.get("mp4_bytes").cloned().unwrap_or(Value::Null));
            let exists_flag = s.get("mp4_exists").and_then(|v| v.as_bool()).unwrap_or(false);
            let on_disk = std::fs::metadata(&mp4).map(|m| m.len()).unwrap_or(0);
            let rframes = num(&s.get("frames").cloned().unwrap_or(Value::Null));
            let wall_ms = num(&s.get("wall_ms").cloned().unwrap_or(Value::Null));
            let text_bytes = text_of(&res).len();
            let struct_bytes = serde_json::to_string(&s).map(|t| t.len()).unwrap_or(0);
            println!("MCP RESULT-JSON bytes_text={text_bytes} bytes_structured={struct_bytes} keys={}", {
                let mut k: Vec<String> = s.as_object().map(|o| o.keys().cloned().collect()).unwrap_or_default();
                k.sort();
                k.join(",")
            });
            ok(
                status == "done" && exists_flag && mp4_bytes > 0 && on_disk == mp4_bytes && rframes == frames && wall_ms > 0,
                "hwaro_result",
                format!(
                    "job={job} status={status} mp4={mp4} bytes={mp4_bytes} frames={rframes} wall_ms={wall_ms} mp4_on_disk={on_disk} json_bytes={text_bytes} rpc_wall_ms={}",
                    t.elapsed().as_millis()
                ),
                &mut fails,
            );
        }
        Err(e) => ok(false, "hwaro_result", e, &mut fails),
    }

    // 7. hwaro_snapshot — data-only session snapshot path
    let t = Instant::now();
    match mcp.tool("hwaro_snapshot", json!({"session": session})) {
        Ok(res) => {
            let s = structured(&res);
            let file = s.get("snapshot_file").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let bytes = num(&s.get("bytes").cloned().unwrap_or(Value::Null));
            let on_disk = std::fs::metadata(&file).map(|m| m.len()).unwrap_or(0);
            let fp = s.get("fingerprint").and_then(|v| v.as_str()).unwrap_or("");
            let cseed = num(&s.get("seed").cloned().unwrap_or(Value::Null));
            ok(
                !file.is_empty() && on_disk > 0 && bytes == on_disk && cseed == seed && !fp.is_empty(),
                "hwaro_snapshot",
                format!("session={session} file={file} bytes={on_disk} seed={cseed} fingerprint={fp} wall_ms={}", t.elapsed().as_millis()),
                &mut fails,
            );
        }
        Err(e) => ok(false, "hwaro_snapshot", e, &mut fails),
    }

    // 8/9. hwaro_cancel — queued job canceled immediately, running job stopped at a frame boundary
    let long_frames: u64 = std::env::var("HWARO_MCP_LONG_FRAMES")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(600);
    let mut long_job = String::new();
    let mut queued_job = String::new();
    match mcp.tool("hwaro_render", json!({"script": script, "seed": seed, "frames": long_frames, "fps": 24})) {
        Ok(res) => {
            let s = structured(&res);
            long_job = s.get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        }
        Err(e) => ok(false, "hwaro_render(long)", e, &mut fails),
    }
    match mcp.tool("hwaro_render", json!({"script": script, "seed": seed, "frames": long_frames, "fps": 24})) {
        Ok(res) => {
            let s = structured(&res);
            queued_job = s.get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
        }
        Err(e) => ok(false, "hwaro_render(queued)", e, &mut fails),
    }

    let t = Instant::now();
    match mcp.tool("hwaro_cancel", json!({"job": queued_job})) {
        Ok(res) => {
            let s = structured(&res);
            let phase = s.get("phase").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let st = s.get("status").and_then(|v| v.as_str()).unwrap_or("").to_string();
            ok(
                phase == "queued" && st == "canceled",
                "hwaro_cancel(queued)",
                format!(
                    "job={queued_job} behind_long_job={long_job} phase={phase} status={st} cancel_to_canceled_ms={}",
                    t.elapsed().as_millis()
                ),
                &mut fails,
            );
        }
        Err(e) => ok(false, "hwaro_cancel(queued)", e, &mut fails),
    }

    // wait until the long job is really running before asking for a running cancel
    let mut running = false;
    for _ in 0..1200 {
        if let Ok(res) = mcp.tool("hwaro_status", json!({"job": long_job})) {
            let st = structured(&res).get("status").and_then(|v| v.as_str()).unwrap_or("").to_string();
            if st == "running" {
                running = true;
                break;
            }
            if st == "done" || st == "failed" || st == "canceled" {
                break;
            }
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    let t = Instant::now();
    let mut phase = String::new();
    match mcp.tool("hwaro_cancel", json!({"job": long_job})) {
        Ok(res) => {
            let s = structured(&res);
            phase = s.get("phase").and_then(|v| v.as_str()).unwrap_or("").to_string();
        }
        Err(e) => ok(false, "hwaro_cancel(running)", e, &mut fails),
    }
    let mut final_state = String::from("?");
    let mut frames_at_cancel = 0u64;
    for _ in 0..3600 {
        if let Ok(res) = mcp.tool("hwaro_status", json!({"job": long_job})) {
            let s = structured(&res);
            final_state = s.get("status").and_then(|v| v.as_str()).unwrap_or("?").to_string();
            frames_at_cancel = num(&s.get("frames_done").cloned().unwrap_or(Value::Null));
            if final_state == "canceled" || final_state == "done" || final_state == "failed" {
                break;
            }
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    let cancel_ms = t.elapsed().as_millis();
    let artifacts = format!("{root}/artifacts/{long_job}");
    let artifacts_gone = !std::path::Path::new(&artifacts).exists();
    ok(
        running && phase == "running" && final_state == "canceled" && artifacts_gone && frames_at_cancel < long_frames,
        "hwaro_cancel(running)",
        format!(
            "job={long_job} was_running={running} phase={phase} status={final_state} frames_at_stop={frames_at_cancel}/{long_frames} artifacts_removed={artifacts_gone} cancel_to_canceled_ms={cancel_ms}"
        ),
        &mut fails,
    );

    // 10. hwaro_snapshot mode=load — the same data-only file goes back in, then renders
    let t = Instant::now();
    match mcp.tool("hwaro_snapshot", json!({"session": session, "mode": "load"})) {
        Ok(res) => {
            let s = structured(&res);
            let mode = s.get("mode").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let loaded = s.get("loaded_session").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let script_bytes = num(&s.get("script_bytes").cloned().unwrap_or(Value::Null));
            let mut rjob = String::new();
            let mut rstate = String::from("?");
            if mode == "load" && !loaded.is_empty() {
                if let Ok(r) = mcp.tool("hwaro_render", json!({"session": loaded, "frames": 6, "fps": 24})) {
                    rjob = structured(&r).get("job").and_then(|v| v.as_str()).unwrap_or("").to_string();
                }
                for _ in 0..1800 {
                    if let Ok(st) = mcp.tool("hwaro_status", json!({"job": rjob})) {
                        let s2 = structured(&st);
                        rstate = s2.get("status").and_then(|v| v.as_str()).unwrap_or("?").to_string();
                        if rstate == "done" || rstate == "failed" || rstate == "canceled" {
                            break;
                        }
                    }
                    std::thread::sleep(Duration::from_millis(50));
                }
            }
            ok(
                mode == "load" && !loaded.is_empty() && script_bytes > 0 && rstate == "done",
                "hwaro_snapshot(load)",
                format!(
                    "source_session={session} mode={mode} loaded_session={loaded} script_bytes={script_bytes} loaded_render_job={rjob} loaded_render_status={rstate} wall_ms={}",
                    t.elapsed().as_millis()
                ),
                &mut fails,
            );
        }
        Err(e) => ok(false, "hwaro_snapshot(load)", e, &mut fails),
    }

    println!("MCP TOTAL client_wall_ms={}", t_spawn.elapsed().as_millis());
    let _ = mcp.stdin.flush();
    // close stdin so the server exits, then reap it
    drop(mcp.stdin);
    let mut rest = String::new();
    let _ = mcp.out.get_mut().read_to_string(&mut rest);
    let st = mcp.child.wait();
    println!("MCP SERVER exit={:?}", st.map(|s| s.code()));

    if fails.is_empty() {
        println!("MCP SMOKE OK pass=10 fail=0 tools={}", tools.join(","));
        std::process::exit(0);
    }
    println!("MCP SMOKE FAILED fail={} steps={}", fails.len(), fails.join(","));
    std::process::exit(1);
}