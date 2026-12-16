// hwarod — warm WebGPU render daemon (Stage 2).
// Scope: stage2 only.
//
// Shape: one device/adapter/pipeline for the daemon's lifetime (Stage 1 init path), one warm render
// worker thread (concurrent renders = 1), JSON-lines protocol on a unix socket, sessions and jobs
// journaled to disk so a kill -9 leaves recoverable state.
mod engine;
mod glb;
mod mcp;
mod preview;
mod sheet;
mod store;

use engine::{Engine, Gpu, Progress};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::fs::OpenOptions;
use std::io::{BufRead, BufReader, ErrorKind, Write};
use std::os::unix::net::{UnixListener, UnixStream};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc;
use std::sync::{Arc, Mutex, OnceLock};
use std::time::Instant;

use store::{now_ms, Job, Params, ParamsOverride, Session, Store, TEXTURE_CAP_BYTES};

static T0: OnceLock<Instant> = OnceLock::new();

fn t0() -> &'static Instant {
    T0.get_or_init(Instant::now)
}

fn log(msg: impl AsRef<str>) {
    println!("[hwarod +{}ms] {}", t0().elapsed().as_millis(), msg.as_ref());
    let _ = std::io::stdout().flush();
}

struct App {
    root: PathBuf,
    store: Mutex<Store>,
    tx: mpsc::Sender<String>,
    /// job id -> cancel flag, registered for exactly the lifetime of one render worker pass.
    cancels: Mutex<BTreeMap<String, Arc<AtomicBool>>>,
}

fn main() {
    let mut root = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    let mut sock: Option<PathBuf> = None;
    let mut cmd = String::new();
    let mut print_config = false;
    let argv: Vec<String> = std::env::args().skip(1).collect();
    let mut i = 0usize;
    while i < argv.len() {
        match argv[i].as_str() {
            "daemon" => {
                cmd = "daemon".to_string();
                i += 1;
            }
            "mcp" => {
                cmd = "mcp".to_string();
                i += 1;
            }
            "--print-config" => {
                print_config = true;
                i += 1;
            }
            "--root" => {
                root = PathBuf::from(argv.get(i + 1).cloned().unwrap_or_default());
                i += 2;
            }
            "--sock" => {
                sock = Some(PathBuf::from(argv.get(i + 1).cloned().unwrap_or_default()));
                i += 2;
            }
            other => {
                eprintln!("unknown argument: {other}");
                std::process::exit(64);
            }
        }
    }
    match cmd.as_str() {
        "daemon" => run_daemon(root, sock),
        "mcp" => {
            if print_config {
                mcp::print_config(&root);
                std::process::exit(0);
            }
            mcp::run(root, sock)
        }
        _ => {
            eprintln!("usage: hwarod daemon [--root DIR] [--sock PATH]");
            eprintln!("       hwarod mcp    [--root DIR] [--sock PATH]   # MCP server on stdio");
            eprintln!("       hwarod mcp --print-config                 # opencode.jsonc mcp.servers.hwaro block on stdout");
            std::process::exit(64);
        }
    }
}

/// True when a process with that pid exists and we may signal it (kill -0 succeeds).
fn pid_alive(pid: u32) -> bool {
    std::process::Command::new("kill")
        .args(["-0", &pid.to_string()])
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::null())
        .status()
        .map(|s| s.success())
        .unwrap_or(false)
}

fn read_pid(path: &Path) -> Option<u32> {
    std::fs::read_to_string(path).ok()?.trim().parse::<u32>().ok()
}

/// One daemon per root: pid journal at root/run/hwaro.lock. Only `hwarod daemon` takes it — `mcp`
/// never does, so the MCP auto-spawn path still starts the daemon that owns the lock.
/// A pid that no longer answers `kill -0` is stale and is reclaimed (same rule as a dead socket).
fn acquire_root_lock(root: &Path) -> PathBuf {
    let run_dir = root.join("run");
    if let Err(e) = std::fs::create_dir_all(&run_dir) {
        log(format!("LOCK DIR FAIL {}: {e}", run_dir.display()));
        std::process::exit(1);
    }
    let lock = run_dir.join("hwaro.lock");
    let body = format!("{}\n", std::process::id());
    // O_EXCL create, not read-then-write: two daemons racing on the same root must not both win.
    // The loser sees AlreadyExists, checks whether the holder is alive, and gives up.
    for attempt in 0..2 {
        match OpenOptions::new().write(true).create_new(true).open(&lock) {
            Ok(mut f) => {
                let _ = f.write_all(body.as_bytes());
                return lock;
            }
            Err(e) if e.kind() == ErrorKind::AlreadyExists => {
                match read_pid(&lock) {
                    Some(pid) if pid_alive(pid) => {
                        log(format!("ROOT IN USE {} (pid={pid}) — refusing to start", root.display()));
                        std::process::exit(2);
                    }
                    Some(pid) => log(format!("stale root lock removed: {} (pid={pid} gone)", lock.display())),
                    None => log(format!("stale root lock removed: {} (unreadable pid)", lock.display())),
                }
                let _ = std::fs::remove_file(&lock);
                if attempt == 1 {
                    log(format!("LOCK CONTENDED {} — refusing to start", lock.display()));
                    std::process::exit(2);
                }
            }
            Err(e) => {
                log(format!("LOCK WRITE FAIL {}: {e}", lock.display()));
                std::process::exit(1);
            }
        }
    }
    log(format!("LOCK FAIL {} — refusing to start", lock.display()));
    std::process::exit(2);
}

fn run_daemon(root: PathBuf, sock: Option<PathBuf>) -> ! {
    let _ = t0();
    let sock = sock.unwrap_or_else(|| root.join("run/hwaro.sock"));
    if let Err(e) = std::fs::create_dir_all(sock.parent().unwrap_or(&root)) {
        eprintln!("cannot create socket dir: {e}");
        std::process::exit(1);
    }
    // A socket file alone proves nothing: it is stale only if nobody answers on it. Probing first
    // means a live daemon's socket is never unlinked out from under it (design §9 C1).
    if sock.exists() {
        match UnixStream::connect(&sock) {
            Ok(_) => {
                let pid = read_pid(&root.join("run/hwaro.lock"));
                log(format!(
                    "SOCKET IN USE {} (pid={}) — refusing to start",
                    sock.display(),
                    pid.map(|p| p.to_string()).unwrap_or_else(|| "unknown".to_string())
                ));
                std::process::exit(2);
            }
            Err(_) => {
                let _ = std::fs::remove_file(&sock);
                log(format!("stale socket removed: {}", sock.display()));
            }
        }
    }
    let _ = acquire_root_lock(&root);
    log(format!("root={} sock={} pid={}", root.display(), sock.display(), std::process::id()));

    let t_gpu = Instant::now();
    let gpu = match Gpu::new() {
        Ok(gpu) => gpu,
        Err(e) => {
            log(format!("GPU INIT FAIL: {e}"));
            std::process::exit(1);
        }
    };
    log(format!(
        "GPU READY adapter={} backend={} init={}ms (device/adapter/pipeline created once for daemon lifetime)",
        gpu.adapter,
        gpu.backend,
        t_gpu.elapsed().as_millis()
    ));

    let mut store = match Store::open(&root) {
        Ok(store) => store,
        Err(e) => {
            log(format!("STORE FAIL: {e}"));
            std::process::exit(1);
        }
    };

    // ---- recovery: rebuild session/job state from disk, requeue anything that was in flight ----
    let sessions = store.sessions.len();
    let jobs = store.jobs.len();
    let mut requeue: Vec<String> = Vec::new();
    let mut recovered: Vec<String> = Vec::new();
    for job in store.jobs.values_mut() {
        if job.status == "queued" || job.status == "running" {
            let was = job.status.clone();
            job.status = "queued".to_string();
            job.recovered = true;
            job.frames_done = 0;
            job.started_ms = None;
            job.finished_ms = None;
            job.error = Some(format!("interrupted by daemon crash (was {was}) — requeued"));
            recovered.push(format!("RECOVER job={} session={} was={} now=queued frames={}", job.id, job.session_id, was, job.params.frames));
            requeue.push(job.id.clone());
        }
    }
    let _ = store.save_jobs();
    log(format!("RECOVER sessions={sessions} jobs={jobs} requeued={}", requeue.len()));
    for line in &recovered {
        log(line);
    }

    let listener = match UnixListener::bind(&sock) {
        Ok(listener) => listener,
        Err(e) => {
            log(format!("SOCKET BIND FAIL {}: {e}", sock.display()));
            std::process::exit(1);
        }
    };

    let (tx, rx) = mpsc::channel::<String>();
    let app = Arc::new(App {
        root: root.clone(),
        store: Mutex::new(store),
        tx: tx.clone(),
        cancels: Mutex::new(BTreeMap::new()),
    });
    {
        let app = app.clone();
        let gpu = Arc::new(gpu);
        std::thread::spawn(move || render_loop(app, gpu, rx));
    }
    log(format!(
        "QUEUE warm render worker started (max_concurrent_renders=1, texture_cap={}MB)",
        TEXTURE_CAP_BYTES / (1024 * 1024)
    ));
    for id in requeue {
        let _ = app.tx.send(id);
    }
    log(format!("READY sock={} listening", sock.display()));

    for conn in listener.incoming() {
        match conn {
            Ok(stream) => {
                let app = app.clone();
                std::thread::spawn(move || handle_conn(app, stream));
            }
            Err(e) => log(format!("ACCEPT error: {e}")),
        }
    }
    std::process::exit(0)
}

// ------------------------------------------------------------------ render worker

fn render_loop(app: Arc<App>, gpu: Arc<Gpu>, rx: mpsc::Receiver<String>) {
    while let Ok(job_id) = rx.recv() {
        run_job(&app, &gpu, &job_id);
    }
}

fn run_job(app: &Arc<App>, gpu: &Arc<Gpu>, job_id: &str) {
    // The cancel flag exists for exactly one worker pass, so a queued-then-canceled job is skipped
    // by the status check below and a running job is stopped on a frame boundary.
    let cancel = Arc::new(AtomicBool::new(false));
    app.cancels.lock().unwrap().insert(job_id.to_string(), cancel.clone());
    run_job_inner(app, gpu, job_id, &cancel);
    app.cancels.lock().unwrap().remove(job_id);
}

fn run_job_inner(app: &Arc<App>, gpu: &Arc<Gpu>, job_id: &str, cancel: &Arc<AtomicBool>) {
    let (session, params) = {
        let mut st = app.store.lock().unwrap();
        let Some(job) = st.jobs.get_mut(job_id) else {
            log(format!("RENDER SKIP job={job_id} (unknown)"));
            return;
        };
        if job.status != "queued" {
            log(format!("RENDER SKIP job={job_id} status={}", job.status));
            return;
        }
        job.status = "running".to_string();
        job.started_ms = Some(now_ms());
        job.frames_done = 0;
        let sid = job.session_id.clone();
        let params = job.params.clone();
        let session = st.sessions.get(&sid).cloned();
        let _ = st.save_jobs();
        match session {
            Some(session) => (session, params),
            None => {
                drop(st);
                fail_job(app, job_id, &format!("unknown session {sid}"));
                return;
            }
        }
    };

    log(format!(
        "RENDER START job={job_id} session={} {}x{} frames={} fps={} concurrent=1",
        session.id, params.width, params.height, params.frames, params.fps
    ));
    let t_job = Instant::now();
    let out_dir = app.root.join("artifacts").join(job_id);
    if out_dir.exists() {
        let _ = std::fs::remove_dir_all(&out_dir);
    }
    if let Err(e) = std::fs::create_dir_all(&out_dir) {
        fail_job(app, job_id, &format!("create artifacts dir: {e}"));
        return;
    }

    let progress: Progress = {
        let app = app.clone();
        let jid = job_id.to_string();
        Arc::new(move |done: u32| {
            let mut st = app.store.lock().unwrap();
            if let Some(job) = st.jobs.get_mut(&jid) {
                job.frames_done = done;
            }
            let _ = st.save_jobs();
        })
    };

    let engine = Arc::new(Engine::new(
        gpu.clone(),
        out_dir.clone(),
        params.clone(),
        session.seed,
        job_id.to_string(),
        progress,
        cancel.clone(),
    ));
    let report = match engine::run_script(&engine, &session.script, session.typescript) {
        Ok(report) => report,
        Err(e) => {
            if cancel.load(Ordering::SeqCst) {
                finish_canceled(app, job_id, "frame_boundary", &out_dir);
            } else {
                fail_job(app, job_id, &e);
            }
            return;
        }
    };
    if cancel.load(Ordering::SeqCst) {
        finish_canceled(app, job_id, "frame_boundary", &out_dir);
        return;
    }
    if report.rendered < params.frames {
        fail_job(app, job_id, &format!("frames rendered {}/{}", report.rendered, params.frames));
        return;
    }
    if let Some(bad) = report.fails.first() {
        fail_job(app, job_id, &format!("frame pixel verification failed at t={bad}"));
        return;
    }
    let render_ms = t_job.elapsed().as_millis() as u64;

    if cancel.load(Ordering::SeqCst) {
        finish_canceled(app, job_id, "pre_encode", &out_dir);
        return;
    }

    let t_enc = Instant::now();
    let (mp4_bytes, mp4_path) = match engine::encode_mp4(&out_dir, params.fps) {
        Ok(v) => v,
        Err(e) => {
            fail_job(app, job_id, &e);
            return;
        }
    };
    let encode_ms = t_enc.elapsed().as_millis() as u64;
    let (frames, fps) = match engine::probe_mp4(&mp4_path) {
        Ok(v) => v,
        Err(e) => {
            fail_job(app, job_id, &e);
            return;
        }
    };
    if frames != params.frames as u64 || fps != format!("{}/1", params.fps) {
        fail_job(app, job_id, &format!("mp4 probe mismatch: expected {} frames @{}/1, got {} @{}", params.frames, params.fps, frames, fps));
        return;
    }
    let sheet_info = if let Some(cfg) = params.contact_sheet.as_ref() {
        match sheet::make_contact_sheet(&out_dir, params.frames, cfg, params.width, params.height) {
            Ok(info) => Some(info),
            Err(e) => {
                fail_job(app, job_id, &e);
                return;
            }
        }
    } else {
        None
    };
    let elapsed_ms = t_job.elapsed().as_millis() as u64;

    let mut result = json!({
        "job_id": job_id,
        "session_id": session.id,
        "seed": session.seed,
        "status": "done",
        "params": serde_json::to_value(&params).unwrap_or(Value::Null),
        "mp4": mp4_path,
        "mp4_bytes": mp4_bytes,
        "frames": frames,
        "fps": fps,
        "frame_pattern": "frame_%04d.png",
        "render_ms": render_ms,
        "encode_ms": encode_ms,
        "elapsed_ms": elapsed_ms,
        "texture_bytes": report.texture_bytes,
        "texture_cap_bytes": TEXTURE_CAP_BYTES,
        "js_log": report.log_lines,
        "daemon_pid": std::process::id(),
        "recovered": recovered_flag(app, job_id),
    });
    if let Some(info) = sheet_info.as_ref() {
        if let Some(obj) = result.as_object_mut() {
            obj.insert(
                "contact_sheet".to_string(),
                serde_json::to_value(info).unwrap_or(Value::Null),
            );
        }
    }
    let result_path = out_dir.join("result.json");
    if let Err(e) = std::fs::write(&result_path, serde_json::to_vec_pretty(&result).unwrap_or_default()) {
        fail_job(app, job_id, &format!("write result.json: {e}"));
        return;
    }

    {
        let mut st = app.store.lock().unwrap();
        if let Some(job) = st.jobs.get_mut(job_id) {
            job.status = "done".to_string();
            job.frames_done = params.frames;
            job.mp4 = Some(mp4_path.clone());
            job.mp4_bytes = Some(mp4_bytes);
            job.result_json = Some(result_path.to_string_lossy().into_owned());
            job.elapsed_ms = Some(elapsed_ms);
            job.finished_ms = Some(now_ms());
            job.error = None;
            job.contact_sheet = sheet_info.as_ref().map(|i| i.path.clone());
        }
        let _ = st.save_jobs();
    }
    log(format!(
        "RENDER END job={job_id} status=done mp4={mp4_path} bytes={mp4_bytes} frames={frames} fps={fps} render={render_ms}ms encode={encode_ms}ms total={elapsed_ms}ms"
    ));
}

fn recovered_flag(app: &Arc<App>, job_id: &str) -> bool {
    app.store.lock().unwrap().jobs.get(job_id).map(|j| j.recovered).unwrap_or(false)
}

fn fail_job(app: &Arc<App>, job_id: &str, message: &str) {
    let elapsed = {
        let mut st = app.store.lock().unwrap();
        let Some(job) = st.jobs.get_mut(job_id) else {
            return;
        };
        job.status = "failed".to_string();
        job.error = Some(message.to_string());
        job.finished_ms = Some(now_ms());
        let started = job.started_ms.unwrap_or_else(now_ms);
        job.elapsed_ms = Some(now_ms().saturating_sub(started));
        let elapsed = job.elapsed_ms.unwrap_or(0);
        let _ = st.save_jobs();
        elapsed
    };
    log(format!("RENDER END job={job_id} status=failed error={message} total={elapsed}ms"));
}


/// Cancel: a queued job ends right here; a running job gets a flag that the render loop reads only
/// on a frame boundary, and its partial artifacts are discarded — only the status survives.
fn finish_canceled(app: &Arc<App>, job_id: &str, phase: &str, out_dir: &Path) {
    // Invariant: observing the terminal status "canceled" means cleanup is already complete. Callers
    // (contract wrapper) scan the artifact dir the moment they see the status, so the partial frames
    // must be gone *before* the status becomes visible — publishing first left a window where a
    // concurrent readdir/md5 hit frames being deleted underneath it (ENOENT in frame_0001.png).
    // out_dir is derived from this job's own id and only this render loop calls us, so a job that is
    // already gone from the store has nothing to delete here either.
    let artifacts_removed = std::fs::remove_dir_all(out_dir).is_ok() || !out_dir.exists();
    let (frames_done, frames_total, elapsed) = {
        let mut st = app.store.lock().unwrap();
        let Some(job) = st.jobs.get_mut(job_id) else {
            return;
        };
        job.status = "canceled".to_string();
        job.cancel_requested = true;
        job.error = None;
        job.finished_ms = Some(now_ms());
        let started = job.started_ms.unwrap_or_else(now_ms);
        job.elapsed_ms = Some(now_ms().saturating_sub(started));
        let v = (job.frames_done, job.params.frames, job.elapsed_ms.unwrap_or(0));
        let _ = st.save_jobs();
        v
    };
    log(format!(
        "RENDER END job={job_id} status=canceled phase={phase} frames={frames_done}/{frames_total} artifacts_removed={artifacts_removed} total={elapsed}ms"
    ));
}

fn cancel(app: &Arc<App>, req: &Value) -> Value {
    let Some(job_id) = req.get("job_id").and_then(|v| v.as_str()) else {
        return json!({"ok": false, "error": "missing_job_id"});
    };
    let flag = app.cancels.lock().unwrap().get(job_id).cloned();
    let mut st = app.store.lock().unwrap();
    let Some(job) = st.jobs.get_mut(job_id) else {
        return json!({"ok": false, "error": "unknown_job", "detail": job_id});
    };
    match job.status.as_str() {
        "queued" => {
            job.status = "canceled".to_string();
            job.cancel_requested = true;
            job.error = None;
            job.finished_ms = Some(now_ms());
            job.elapsed_ms = Some(0);
            let job_json = serde_json::to_value(&*job).unwrap_or(Value::Null);
            let _ = st.save_jobs();
            drop(st);
            log(format!("CANCEL job={job_id} phase=queued immediate"));
            json!({
                "ok": true,
                "job": job_json,
                "phase": "queued",
                "canceled": true,
                "detail": "job was still queued — canceled immediately, nothing was rendered",
            })
        }
        "running" => {
            let Some(flag) = flag else {
                return json!({"ok": false, "error": "cancel_flag_missing", "detail": "running job has no cancel flag yet"});
            };
            flag.store(true, Ordering::SeqCst);
            job.cancel_requested = true;
            let frames_done = job.frames_done;
            let frames_total = job.params.frames;
            let job_json = serde_json::to_value(&*job).unwrap_or(Value::Null);
            let _ = st.save_jobs();
            drop(st);
            log(format!("CANCEL job={job_id} phase=running flag=set frames={frames_done}/{frames_total}"));
            json!({
                "ok": true,
                "job": job_json,
                "phase": "running",
                "canceled": false,
                "cancel_requested": true,
                "frames_done": frames_done,
                "frames_total": frames_total,
                "detail": "cancel flag set — the render loop stops at the next frame boundary; partial artifacts are discarded and the job ends as canceled",
            })
        }
        other => json!({"ok": false, "error": "not_cancelable", "status": other, "detail": format!("job already ended: {other}")}),
    }
}

/// Design §10 snapshot(save/load): put a data-only snapshot (script + seed + params) back into the
/// daemon's session store so it can be submitted again — no live VM tokens involved.
fn load_session(app: &Arc<App>, req: &Value) -> Value {
    let (file, text) = if let Some(path) = req.get("file").and_then(|v| v.as_str()) {
        match std::fs::read_to_string(path) {
            Ok(text) => (PathBuf::from(path), text),
            Err(e) => return json!({"ok": false, "error": "snapshot_read_failed", "detail": format!("{path}: {e}")}),
        }
    } else if let Some(sid) = req.get("session_id").and_then(|v| v.as_str()) {
        let path = app.root.join("sessions").join(format!("{sid}.json"));
        match std::fs::read_to_string(&path) {
            Ok(text) => (path, text),
            Err(e) => return json!({"ok": false, "error": "snapshot_read_failed", "detail": format!("{}: {e}", path.display())}),
        }
    } else {
        return json!({"ok": false, "error": "missing_snapshot", "detail": "send file or session_id"});
    };
    let snap: Value = match serde_json::from_str(&text) {
        Ok(v) => v,
        Err(e) => return json!({"ok": false, "error": "snapshot_parse_failed", "detail": e.to_string()}),
    };
    let script = snap.get("script").and_then(|v| v.as_str()).unwrap_or("").to_string();
    if script.trim().is_empty() {
        return json!({"ok": false, "error": "snapshot_invalid", "detail": "snapshot has no script"});
    }
    let seed = snap.get("seed").and_then(|v| v.as_u64()).unwrap_or(0);
    let params = match snap.get("params") {
        Some(p) => match serde_json::from_value::<Params>(p.clone()) {
            Ok(params) => params,
            Err(e) => return json!({"ok": false, "error": "bad_params", "detail": e.to_string()}),
        },
        None => Params::default(),
    };
    if let Err(e) = params.validate() {
        return json!({"ok": false, "error": "bad_params", "detail": e});
    }
    let script_bytes = script.len();
    let mut st = app.store.lock().unwrap();
    let wanted = snap.get("id").and_then(|v| v.as_str()).map(|s| s.to_string());
    let id = match wanted {
        Some(id) if !st.sessions.contains_key(&id) => id,
        _ => st.alloc_session_id(),
    };
    let typescript = snap.get("typescript").and_then(|v| v.as_bool()).unwrap_or(false);
    let stored_as = id.clone();
    let session = Session { id, script, seed, params: params.clone(), typescript };
    if let Err(e) = st.save_session(&session) {
        return json!({"ok": false, "error": "session_write_failed", "detail": e});
    }
    st.sessions.insert(stored_as.clone(), session);
    let sessions = st.sessions.len();
    drop(st);
    log(format!(
        "SNAPSHOT LOAD session={stored_as} file={} script_bytes={script_bytes} sessions={sessions}",
        file.display()
    ));
    json!({
        "ok": true,
        "session": stored_as,
        "snapshot_file": file.to_string_lossy(),
        "bytes": text.len(),
        "seed": seed,
        "params": serde_json::to_value(&params).unwrap_or(Value::Null),
        "typescript": typescript,
        "script_bytes": script_bytes,
        "sessions": sessions,
        "loaded": true,
        "kind": "data_only (script + seed + params; no live VM tokens)",
    })
}

// ------------------------------------------------------------------ protocol

fn handle_conn(app: Arc<App>, stream: UnixStream) {
    let mut writer = match stream.try_clone() {
        Ok(w) => w,
        Err(e) => {
            log(format!("CONN clone failed: {e}"));
            return;
        }
    };
    let reader = BufReader::new(stream);
    for line in reader.lines() {
        let line = match line {
            Ok(line) => line,
            Err(_) => break,
        };
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let t_req = Instant::now();
        let req: Value = match serde_json::from_str(trimmed) {
            Ok(req) => req,
            Err(e) => {
                reply(&mut writer, json!({"ok": false, "error": "bad_json", "detail": e.to_string()}));
                continue;
            }
        };
        let op = req.get("op").and_then(|v| v.as_str()).unwrap_or("").to_string();
        let (res, shutdown) = dispatch(&app, &op, &req);
        let ok = res.get("ok").and_then(|v| v.as_bool()).unwrap_or(false);
        log(format!("REQ op={op} ok={ok} ms={}", t_req.elapsed().as_millis()));
        reply(&mut writer, res);
        if shutdown {
            log("SHUTDOWN acknowledged — exiting");
            let _ = std::fs::remove_file(app.root.join("run/hwaro.lock"));
            let _ = writer.flush();
            std::process::exit(0);
        }
    }
}

fn reply(writer: &mut UnixStream, value: Value) {
    let line = value.to_string();
    let _ = writer.write_all(line.as_bytes());
    let _ = writer.write_all(b"\n");
    let _ = writer.flush();
}

fn dispatch(app: &Arc<App>, op: &str, req: &Value) -> (Value, bool) {
    match op {
        "ping" => (
            json!({"ok": true, "pong": true, "pid": std::process::id(), "uptime_ms": t0().elapsed().as_millis() as u64}),
            false,
        ),
        "create_session" => (create_session(app, req), false),
        "submit" => (submit(app, req), false),
        "status" | "result" => (job_lookup(app, req), false),
        "cancel" => (cancel(app, req), false),
        "load_session" => (load_session(app, req), false),
        "list" => (list(app), false),
        "shutdown" => {
            let pending = {
                let st = app.store.lock().unwrap();
                st.jobs.values().filter(|j| j.status == "queued" || j.status == "running").count()
            };
            (json!({"ok": true, "shutdown": true, "pending_jobs": pending}), true)
        }
        other => (json!({"ok": false, "error": "unknown_op", "detail": other}), false),
    }
}

fn create_session(app: &Arc<App>, req: &Value) -> Value {
    let script = if let Some(path) = req.get("script_path").and_then(|v| v.as_str()) {
        match std::fs::read_to_string(path) {
            Ok(text) => text,
            Err(e) => return json!({"ok": false, "error": "script_read_failed", "detail": format!("{path}: {e}")}),
        }
    } else {
        req.get("script").and_then(|v| v.as_str()).unwrap_or("").to_string()
    };
    if script.trim().is_empty() {
        return json!({"ok": false, "error": "empty_script", "detail": "send script or script_path"});
    }
    let seed = req.get("seed").and_then(|v| v.as_u64()).unwrap_or(0);
    let typescript = req.get("typescript").and_then(|v| v.as_bool()).unwrap_or(false);
    let ov: ParamsOverride = serde_json::from_value(req.get("params").cloned().unwrap_or_else(|| json!({}))).unwrap_or_default();
    let params = ov.merged(&Params::default());
    if let Err(e) = params.validate() {
        return json!({"ok": false, "error": "bad_params", "detail": e});
    }

    let mut st = app.store.lock().unwrap();
    let id = st.alloc_session_id();
    let session = Session { id: id.clone(), script, seed, params: params.clone(), typescript };
    if let Err(e) = st.save_session(&session) {
        return json!({"ok": false, "error": "session_write_failed", "detail": e});
    }
    st.sessions.insert(id.clone(), session.clone());
    let file = st.session_path(&id).to_string_lossy().into_owned();
    let script_bytes = session.script.len();
    log(format!(
        "SESSION created id={id} seed={seed} script_bytes={script_bytes} {}x{}/{}f/{}fps file={file}",
        params.width, params.height, params.frames, params.fps
    ));
    json!({
        "ok": true,
        "session_id": id,
        "session_file": file,
        "seed": seed,
        "params": serde_json::to_value(&params).unwrap_or(Value::Null),
        "typescript": typescript,
        "script_bytes": script_bytes,
    })
}

fn submit(app: &Arc<App>, req: &Value) -> Value {
    let sid = match req.get("session_id").and_then(|v| v.as_str()) {
        Some(sid) => sid.to_string(),
        None => return json!({"ok": false, "error": "missing_session_id"}),
    };
    let ov: ParamsOverride = match serde_json::from_value(req.get("params").cloned().unwrap_or_else(|| json!({}))) {
        Ok(ov) => ov,
        Err(e) => return json!({"ok": false, "error": "bad_params", "detail": e.to_string()}),
    };
    let mut st = app.store.lock().unwrap();
    let Some(session) = st.sessions.get(&sid).cloned() else {
        return json!({"ok": false, "error": "unknown_session", "detail": sid});
    };
    let params = ov.merged(&session.params);
    if let Err(e) = params.validate() {
        return json!({"ok": false, "error": "bad_params", "detail": e});
    }

    // texture arbitration: summed live estimate (queued + running) must stay under the TEXTURE_CAP_BYTES cap (128 MiB)
    let need = params.texture_bytes();
    let live = st.live_texture_bytes();
    if need > TEXTURE_CAP_BYTES || live + need > TEXTURE_CAP_BYTES {
        let detail = format!(
            "texture_budget_exceeded: job needs {need} bytes at {}x{}, live jobs hold {live} bytes, cap is {} bytes ({:.0} MB)",
            params.width,
            params.height,
            TEXTURE_CAP_BYTES,
            TEXTURE_CAP_BYTES as f64 / 1048576.0
        );
        log(format!("REJECT job session={sid} {detail}"));
        return json!({
            "ok": false,
            "error": "texture_budget_exceeded",
            "detail": detail,
            "need_bytes": need,
            "live_bytes": live,
            "cap_bytes": TEXTURE_CAP_BYTES,
        });
    }

    let id = st.alloc_job_id();
    let depth = st.jobs.values().filter(|j| j.status == "queued" || j.status == "running").count();
    let job = Job {
        id: id.clone(),
        session_id: sid.clone(),
        params: params.clone(),
        status: "queued".to_string(),
        frames_done: 0,
        texture_bytes: need,
        created_ms: now_ms(),
        started_ms: None,
        finished_ms: None,
        elapsed_ms: None,
        mp4: None,
        mp4_bytes: None,
        result_json: None,
        error: None,
        recovered: false,
        cancel_requested: false,
        contact_sheet: None,
    };
    if let Err(e) = st.insert_job(job.clone()) {
        log(format!("SUBMIT persist failed job={id}: {e}"));
        return json!({"ok": false, "error": "job_persist_failed", "detail": e});
    }
    drop(st);
    let _ = app.tx.send(id.clone());
    log(format!("SUBMIT job={id} session={sid} frames={} texture_bytes={need} queue_depth={depth}", params.frames));
    json!({"ok": true, "job_id": id, "job": serde_json::to_value(&job).unwrap_or(Value::Null), "queue_depth": depth, "session_typescript": session.typescript})
}

fn job_lookup(app: &Arc<App>, req: &Value) -> Value {
    let jid = match req.get("job_id").and_then(|v| v.as_str()) {
        Some(jid) => jid,
        None => return json!({"ok": false, "error": "missing_job_id"}),
    };
    let st = app.store.lock().unwrap();
    match st.jobs.get(jid) {
        Some(job) => json!({"ok": true, "job": serde_json::to_value(job).unwrap_or(Value::Null)}),
        None => json!({"ok": false, "error": "unknown_job", "detail": jid}),
    }
}

fn list(app: &Arc<App>) -> Value {
    let st = app.store.lock().unwrap();
    let sessions: Vec<String> = st.sessions.keys().cloned().collect();
    let jobs: Vec<Value> = st
        .jobs
        .values()
        .map(|j| json!({"id": j.id, "session_id": j.session_id, "status": j.status, "frames_done": j.frames_done, "frames_total": j.params.frames, "recovered": j.recovered}))
        .collect();
    json!({
        "ok": true,
        "daemon_pid": std::process::id(),
        "sessions": sessions,
        "jobs": jobs,
        "live_texture_bytes": st.live_texture_bytes(),
        "texture_cap_bytes": TEXTURE_CAP_BYTES,
        "artifacts_dir": app.root.join("artifacts").to_string_lossy(),
    })
}
