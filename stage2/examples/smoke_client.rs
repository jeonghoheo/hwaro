// Stage 2 smoke client. Drives the hwarod unix socket with JSON lines.
// Scope: /Users/heojeongho/Desktop/My/hwaro/stage2 only.
//
//   HWARO_SOCK=<path> smoke_client send '<json>'
//   HWARO_SOCK=<path> smoke_client roundtrip <script> <w> <h> <frames> <label>
//   HWARO_SOCK=<path> smoke_client submit <script> <w> <h> <frames>
//   HWARO_SOCK=<path> smoke_client wait <job> [timeout_s]
//   HWARO_SOCK=<path> smoke_client status <job>
//   HWARO_SOCK=<path> smoke_client result <job>
//   HWARO_SOCK=<path> smoke_client cancel <job>
//   HWARO_SOCK=<path> smoke_client waitstate <job> <state> [timeout_s]
use serde_json::{json, Value};
use std::io::{BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::path::PathBuf;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

fn sock_path() -> PathBuf {
    match std::env::var("HWARO_SOCK") {
        Ok(p) if !p.is_empty() => PathBuf::from(p),
        _ => PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/run/hwaro.sock")),
    }
}

fn now_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as u64).unwrap_or(0)
}

fn call(req: &Value) -> Result<Value, String> {
    let sock = sock_path();
    let mut stream = UnixStream::connect(&sock).map_err(|e| format!("connect {}: {e}", sock.display()))?;
    let line = serde_json::to_string(req).map_err(|e| e.to_string())?;
    stream.write_all(line.as_bytes()).map_err(|e| format!("write: {e}"))?;
    stream.write_all(b"\n").map_err(|e| format!("write: {e}"))?;
    stream.flush().map_err(|e| format!("flush: {e}"))?;
    let mut reader = BufReader::new(stream);
    let mut out = String::new();
    reader.read_line(&mut out).map_err(|e| format!("read: {e}"))?;
    if out.trim().is_empty() {
        return Err("empty response (daemon closed the connection)".to_string());
    }
    serde_json::from_str(out.trim()).map_err(|e| format!("bad response {out:?}: {e}"))
}

fn ok(res: &Value) -> bool {
    res.get("ok").and_then(|v| v.as_bool()).unwrap_or(false)
}

fn job_field(res: &Value, key: &str) -> Option<Value> {
    res.get("job").and_then(|j| j.get(key)).cloned()
}

fn create_session(script: &str, w: u32, h: u32, frames: u32, seed: u64) -> Result<String, String> {
    let text = std::fs::read_to_string(script).map_err(|e| format!("read {script}: {e}"))?;
    let res = call(&json!({
        "op": "create_session",
        "script": text,
        "seed": seed,
        "params": {"width": w, "height": h, "frames": frames, "fps": 24},
    }))?;
    if !ok(&res) {
        return Err(format!("create_session rejected: {res}"));
    }
    Ok(res.get("session_id").and_then(|v| v.as_str()).unwrap_or("").to_string())
}

fn submit(session_id: &str) -> Result<String, String> {
    let res = call(&json!({"op": "submit", "session_id": session_id}))?;
    if !ok(&res) {
        return Err(format!("submit rejected: {res}"));
    }
    Ok(res.get("job_id").and_then(|v| v.as_str()).unwrap_or("").to_string())
}

fn status(job: &str) -> Result<Value, String> {
    let res = call(&json!({"op": "status", "job_id": job}))?;
    if !ok(&res) {
        return Err(format!("status rejected: {res}"));
    }
    match res.get("job") {
        Some(job) => Ok(job.clone()),
        None => Err(format!("status without job: {res}")),
    }
}

fn wait_job(job: &str, timeout: Duration) -> Result<Value, String> {
    let started = Instant::now();
    loop {
        let st = status(job)?;
        let state = st.get("status").and_then(|v| v.as_str()).unwrap_or("?");
        if state == "done" || state == "failed" {
            return Ok(st);
        }
        if started.elapsed() > timeout {
            return Err(format!("wait timeout after {:?} (status={state})", started.elapsed()));
        }
        std::thread::sleep(Duration::from_millis(100));
    }
}

fn num(job: &Value, key: &str) -> u64 {
    job.get(key).and_then(|v| v.as_u64()).unwrap_or(0)
}

fn frames_total(job: &Value) -> u64 {
    job.get("params").and_then(|p| p.get("frames")).and_then(|v| v.as_u64()).unwrap_or(0)
}

fn roundtrip(args: &[String]) -> i32 {
    if args.len() < 5 {
        eprintln!("roundtrip needs <script> <w> <h> <frames> <label>");
        return 64;
    }
    let script = &args[0];
    let w: u32 = args[1].parse().unwrap_or(0);
    let h: u32 = args[2].parse().unwrap_or(0);
    let frames: u32 = args[3].parse().unwrap_or(0);
    let label = &args[4];
    let seed = 20260101u64 + (w as u64 + h as u64 + frames as u64);

    let session = match create_session(script, w, h, frames, seed) {
        Ok(s) => s,
        Err(e) => {
            println!("RT label={label} FAIL {e}");
            return 1;
        }
    };
    let job = match submit(&session) {
        Ok(j) => j,
        Err(e) => {
            println!("RT label={label} session={session} FAIL {e}");
            return 1;
        }
    };
    let st = match wait_job(&job, Duration::from_secs(900)) {
        Ok(st) => st,
        Err(e) => {
            println!("RT label={label} session={session} job={job} FAIL {e}");
            return 1;
        }
    };
    if st.get("status").and_then(|v| v.as_str()) != Some("done") {
        println!("RT label={label} session={session} job={job} FAIL status={:?} error={:?}", st.get("status"), st.get("error"));
        return 1;
    }
    let res = match call(&json!({"op": "result", "job_id": job})) {
        Ok(res) => res,
        Err(e) => {
            println!("RT label={label} job={job} FAIL result {e}");
            return 1;
        }
    };
    let job_json = res.get("job").cloned().unwrap_or(Value::Null);
    let mp4 = job_json.get("mp4").and_then(|v| v.as_str()).unwrap_or("");
    let bytes = num(&job_json, "mp4_bytes");
    let exists = !mp4.is_empty() && std::path::Path::new(mp4).exists();
    println!(
        "RT label={label} session={session} job={job} status=done mp4={mp4} bytes={bytes} frames={} elapsed_ms={} result=ok exists={exists}",
        num(&job_json, "frames_done"),
        num(&job_json, "elapsed_ms")
    );
    if exists {
        0
    } else {
        println!("RT label={label} job={job} FAIL mp4 missing on disk");
        1
    }
}

fn submit_cmd(args: &[String]) -> i32 {
    if args.len() < 4 {
        eprintln!("submit needs <script> <w> <h> <frames>");
        return 64;
    }
    let w: u32 = args[1].parse().unwrap_or(0);
    let h: u32 = args[2].parse().unwrap_or(0);
    let frames: u32 = args[3].parse().unwrap_or(0);
    let session = match create_session(&args[0], w, h, frames, 777) {
        Ok(s) => s,
        Err(e) => {
            println!("SUBMIT FAIL {e}");
            return 1;
        }
    };
    match submit(&session) {
        Ok(job) => {
            println!("SUBMIT session={session} job={job} status=queued t_ms={}", now_ms());
            0
        }
        Err(e) => {
            println!("SUBMIT session={session} FAIL {e}");
            1
        }
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        eprintln!("commands: send | roundtrip | submit | wait | status | result | cancel | waitstate");
        std::process::exit(64);
    }
    let rest = &args[1..];
    let code = match args[0].as_str() {
        "send" => {
            let raw = match rest.first() {
                Some(raw) => raw,
                None => {
                    eprintln!("send needs a JSON request");
                    std::process::exit(64);
                }
            };
            let req: Value = match serde_json::from_str(raw) {
                Ok(req) => req,
                Err(e) => {
                    eprintln!("bad request json: {e}");
                    std::process::exit(64);
                }
            };
            match call(&req) {
                Ok(res) => {
                    println!("{res}");
                    if ok(&res) {
                        0
                    } else {
                        2
                    }
                }
                Err(e) => {
                    println!("{{\"ok\":false,\"error\":\"client\",\"detail\":{}}}", serde_json::to_string(&e).unwrap_or_default());
                    2
                }
            }
        }
        "roundtrip" => roundtrip(rest),
        "cancel" => {
            let job = match rest.first() {
                Some(job) => job.clone(),
                None => {
                    eprintln!("cancel needs a job id");
                    std::process::exit(64);
                }
            };
            let t = Instant::now();
            match call(&json!({"op": "cancel", "job_id": job})) {
                Ok(res) if ok(&res) => {
                    let j = res.get("job").cloned().unwrap_or(Value::Null);
                    println!(
                        "CANCEL job={job} phase={} status={} frames_done={} cancel_requested={} wall_ms={}",
                        res.get("phase").and_then(|v| v.as_str()).unwrap_or("?"),
                        j.get("status").and_then(|v| v.as_str()).unwrap_or("?"),
                        num(&j, "frames_done"),
                        j.get("cancel_requested").and_then(|v| v.as_bool()).unwrap_or(false),
                        t.elapsed().as_millis()
                    );
                    0
                }
                Ok(res) => {
                    println!("CANCEL job={job} FAIL {res}");
                    2
                }
                Err(e) => {
                    println!("CANCEL job={job} FAIL {e}");
                    2
                }
            }
        }
        "waitstate" => {
            let job = match rest.first() {
                Some(job) => job.clone(),
                None => {
                    eprintln!("waitstate needs a job id and a state");
                    std::process::exit(64);
                }
            };
            let want = rest.get(1).cloned().unwrap_or_else(|| "running".to_string());
            let timeout = rest.get(2).and_then(|s| s.parse::<u64>().ok()).unwrap_or(300);
            let t = Instant::now();
            let deadline = Duration::from_secs(timeout);
            let mut code = 1;
            loop {
                match call(&json!({"op": "status", "job_id": job})) {
                    Ok(res) if ok(&res) => {
                        let st = res.get("job").cloned().unwrap_or(Value::Null);
                        let state = st.get("status").and_then(|v| v.as_str()).unwrap_or("?").to_string();
                        if state == want {
                            println!(
                                "STATE job={job} status={state} want={want} frames={}/{} wall_ms={}",
                                num(&st, "frames_done"),
                                frames_total(&st),
                                t.elapsed().as_millis()
                            );
                            code = 0;
                            break;
                        }
                        if state == "done" || state == "failed" || state == "canceled" {
                            println!("STATE job={job} status={state} want={want} ended_before_want wall_ms={}", t.elapsed().as_millis());
                            code = 1;
                            break;
                        }
                    }
                    Ok(res) => {
                        println!("STATE job={job} FAIL {res}");
                        code = 2;
                        break;
                    }
                    Err(e) => {
                        println!("STATE job={job} FAIL {e}");
                        code = 2;
                        break;
                    }
                }
                if t.elapsed() > deadline {
                    println!("STATE job={job} TIMEOUT want={want} wall_ms={}", t.elapsed().as_millis());
                    code = 1;
                    break;
                }
                std::thread::sleep(Duration::from_millis(50));
            }
            code
        }
        "submit" => submit_cmd(rest),
        "wait" => {
            let job = match rest.first() {
                Some(job) => job,
                None => {
                    eprintln!("wait needs a job id");
                    std::process::exit(64);
                }
            };
            let timeout = rest.get(1).and_then(|s| s.parse::<u64>().ok()).unwrap_or(900);
            match wait_job(job, Duration::from_secs(timeout)) {
                Ok(st) => {
                    let state = st.get("status").and_then(|v| v.as_str()).unwrap_or("?");
                    println!(
                        "WAIT job={job} status={state} frames={}/{} elapsed_ms={} recovered={} t_ms={}",
                        num(&st, "frames_done"),
                        frames_total(&st),
                        num(&st, "elapsed_ms"),
                        st.get("recovered").and_then(|v| v.as_bool()).unwrap_or(false),
                        now_ms()
                    );
                    if state == "done" {
                        0
                    } else {
                        println!("WAIT job={job} error={:?}", st.get("error"));
                        1
                    }
                }
                Err(e) => {
                    println!("WAIT job={job} FAIL {e}");
                    1
                }
            }
        }
        "status" => {
            let job = match rest.first() {
                Some(job) => job,
                None => {
                    eprintln!("status needs a job id");
                    std::process::exit(64);
                }
            };
            match status(job) {
                Ok(st) => {
                    println!(
                        "STATUS job={job} status={} frames={}/{} recovered={} error={:?} t_ms={}",
                        st.get("status").and_then(|v| v.as_str()).unwrap_or("?"),
                        num(&st, "frames_done"),
                        frames_total(&st),
                        st.get("recovered").and_then(|v| v.as_bool()).unwrap_or(false),
                        st.get("error").and_then(|v| v.as_str()),
                        now_ms()
                    );
                    0
                }
                Err(e) => {
                    println!("STATUS job={job} FAIL {e}");
                    1
                }
            }
        }
        "result" => {
            let job = match rest.first() {
                Some(job) => job,
                None => {
                    eprintln!("result needs a job id");
                    std::process::exit(64);
                }
            };
            match call(&json!({"op": "result", "job_id": job})) {
                Ok(res) => {
                    if ok(&res) {
                        let job_json = res.get("job").cloned().unwrap_or(Value::Null);
                        println!(
                            "RESULT job={job} status={} mp4={} bytes={} frames={} elapsed_ms={}",
                            job_json.get("status").and_then(|v| v.as_str()).unwrap_or("?"),
                            job_json.get("mp4").and_then(|v| v.as_str()).unwrap_or(""),
                            num(&job_json, "mp4_bytes"),
                            num(&job_json, "frames_done"),
                            num(&job_json, "elapsed_ms")
                        );
                        0
                    } else {
                        println!("RESULT job={job} FAIL {res}");
                        1
                    }
                }
                Err(e) => {
                    println!("RESULT job={job} FAIL {e}");
                    1
                }
            }
        }
        _ => {
            eprintln!("unknown command");
            std::process::exit(64);
        }
    };
    std::process::exit(code)
}
