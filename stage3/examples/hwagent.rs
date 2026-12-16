// hwagent — agent-facing single-command render + validate + collect CLI for hwarod.
//
//   HWARO_SOCK=<path> hwagent run-scene --scene <path> --out <dir> --run-root <dir> \
//       --width W --height H --frames N --fps F --seed S --runs 2 \
//       --shots a,b,c --require-char name1,name2
//
// Connects to a running daemon over the unix socket (JSON lines), renders the scene --runs times,
// copies the first run's frame PNGs + result.json into --out, validates dimensions/determinism/
// distinctness/pixel sanity/js_log, writes --out/summary.json, and exits non-zero on any failure.
// No external interpreter or crate is used (png/serde/serde_json + std only).
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

struct Config {
    scene: PathBuf,
    out: PathBuf,
    run_root: PathBuf,
    sock: PathBuf,
    width: u32,
    height: u32,
    frames: u32,
    fps: u32,
    seed: u64,
    runs: u32,
    shots: Vec<String>,
    require_chars: Vec<String>,
    timeout_secs: u64,
    sheet_tiles: Option<u32>,
    sheet_tile_width: Option<u32>,
    sheet_cols: Option<u32>,
    min_nonbg_pct: Option<u32>,
    expect_same: Vec<(u32, u32)>,
}

struct Check {
    name: String,
    ok: bool,
    detail: String,
}

fn default_sock() -> PathBuf {
    match std::env::var("HWARO_SOCK") {
        Ok(p) if !p.is_empty() => PathBuf::from(p),
        _ => PathBuf::from(concat!(env!("CARGO_MANIFEST_DIR"), "/run/hwaro.sock")),
    }
}

fn usage() {
    eprintln!("usage: hwagent run-scene [--scene PATH] [--out DIR] [--run-root DIR] [--sock PATH]");
    eprintln!("                         [--width W] [--height H] [--frames N] [--fps F] [--seed S]");
    eprintln!("                         [--runs R] [--shots a,b,c] [--require-char n1,n2] [--timeout S]");
    eprintln!("                         [--sheet-tiles N] [--sheet-tile-width W] [--sheet-cols C]");
    eprintln!("                         [--min-nonbg-pct P] [--expect-same A,B]");
}

fn parse_pair(s: &str) -> Result<(u32, u32), String> {
    let parts: Vec<&str> = s.split(',').collect();
    if parts.len() != 2 {
        return Err(format!("pair must be A,B (got {s:?})"));
    }
    let a = parts[0].trim().parse::<u32>().map_err(|e| format!("pair A: {e}"))?;
    let b = parts[1].trim().parse::<u32>().map_err(|e| format!("pair B: {e}"))?;
    Ok((a, b))
}

fn parse_list(s: &str) -> Vec<String> {
    s.split(',')
        .map(|v| v.trim().to_string())
        .filter(|v| !v.is_empty())
        .collect()
}

fn parse_args(args: &[String]) -> Result<Config, String> {
    let mut cfg = Config {
        scene: PathBuf::from("scenes/teaser_characters_scene.js"),
        out: PathBuf::from("artifacts/teaser_chars"),
        run_root: PathBuf::from("run/teaser_chars_root"),
        sock: default_sock(),
        width: 1280,
        height: 720,
        frames: 5,
        fps: 24,
        seed: 20261215,
        runs: 2,
        shots: Vec::new(),
        require_chars: Vec::new(),
        timeout_secs: 600,
        sheet_tiles: None,
        sheet_tile_width: None,
        sheet_cols: None,
        min_nonbg_pct: None,
        expect_same: Vec::new(),
    };
    let mut i = 0usize;
    while i < args.len() {
        let key = args[i].as_str();
        let val = args
            .get(i + 1)
            .ok_or_else(|| format!("missing value for {key}"))?;
        match key {
            "--scene" => cfg.scene = PathBuf::from(val),
            "--out" => cfg.out = PathBuf::from(val),
            "--run-root" => cfg.run_root = PathBuf::from(val),
            "--sock" => cfg.sock = PathBuf::from(val),
            "--width" => cfg.width = val.parse().map_err(|e| format!("--width: {e}"))?,
            "--height" => cfg.height = val.parse().map_err(|e| format!("--height: {e}"))?,
            "--frames" => cfg.frames = val.parse().map_err(|e| format!("--frames: {e}"))?,
            "--fps" => cfg.fps = val.parse().map_err(|e| format!("--fps: {e}"))?,
            "--seed" => cfg.seed = val.parse().map_err(|e| format!("--seed: {e}"))?,
            "--runs" => cfg.runs = val.parse().map_err(|e| format!("--runs: {e}"))?,
            "--shots" => cfg.shots = parse_list(val),
            "--require-char" => cfg.require_chars = parse_list(val),
            "--timeout" => cfg.timeout_secs = val.parse().map_err(|e| format!("--timeout: {e}"))?,
            "--sheet-tiles" => cfg.sheet_tiles = Some(val.parse().map_err(|e| format!("--sheet-tiles: {e}"))?),
            "--sheet-tile-width" => {
                cfg.sheet_tile_width = Some(val.parse().map_err(|e| format!("--sheet-tile-width: {e}"))?)
            }
            "--sheet-cols" => cfg.sheet_cols = Some(val.parse().map_err(|e| format!("--sheet-cols: {e}"))?),
            "--min-nonbg-pct" => {
                let p: u32 = val.parse().map_err(|e| format!("--min-nonbg-pct: {e}"))?;
                if p > 100 {
                    return Err("--min-nonbg-pct must be within 0..=100".to_string());
                }
                cfg.min_nonbg_pct = Some(p);
            }
            "--expect-same" => {
                for part in val.split(';').filter(|s| !s.trim().is_empty()) {
                    cfg.expect_same.push(parse_pair(part.trim())?);
                }
            }
            other => return Err(format!("unknown argument: {other}")),
        }
        i += 2;
    }
    if cfg.runs == 0 {
        return Err("--runs must be >= 1".to_string());
    }
    if cfg.frames == 0 {
        return Err("--frames must be >= 1".to_string());
    }
    Ok(cfg)
}

fn call(sock: &Path, req: &Value) -> Result<Value, String> {
    let mut stream =
        UnixStream::connect(sock).map_err(|e| format!("connect {}: {e}", sock.display()))?;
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

struct RunOut {
    session_id: String,
    job_id: String,
}

fn sheet_active(cfg: &Config) -> bool {
    cfg.sheet_tiles.is_some() || cfg.sheet_tile_width.is_some() || cfg.sheet_cols.is_some()
}

fn run_once(cfg: &Config, script: &str) -> Result<RunOut, String> {
    let mut params = serde_json::Map::new();
    params.insert("width".to_string(), json!(cfg.width));
    params.insert("height".to_string(), json!(cfg.height));
    params.insert("frames".to_string(), json!(cfg.frames));
    params.insert("fps".to_string(), json!(cfg.fps));
    if sheet_active(cfg) {
        let mut sheet = serde_json::Map::new();
        sheet.insert("tiles".to_string(), json!(cfg.sheet_tiles.unwrap_or(12)));
        sheet.insert("tile_width".to_string(), json!(cfg.sheet_tile_width.unwrap_or(160)));
        if let Some(cols) = cfg.sheet_cols {
            sheet.insert("cols".to_string(), json!(cols));
        }
        params.insert("contact_sheet".to_string(), Value::Object(sheet));
    }
    let res = call(
        &cfg.sock,
        &json!({
            "op": "create_session",
            "script": script,
            "seed": cfg.seed,
            "params": Value::Object(params),
        }),
    )?;
    if !ok(&res) {
        return Err(format!("create_session rejected: {res}"));
    }
    let session_id = res
        .get("session_id")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    if session_id.is_empty() {
        return Err(format!("create_session returned no session_id: {res}"));
    }

    let res = call(&cfg.sock, &json!({"op": "submit", "session_id": session_id}))?;
    if !ok(&res) {
        return Err(format!("submit rejected: {res}"));
    }
    let job_id = res
        .get("job_id")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    if job_id.is_empty() {
        return Err(format!("submit returned no job_id: {res}"));
    }

    let started = Instant::now();
    let timeout = Duration::from_secs(cfg.timeout_secs);
    loop {
        let res = call(&cfg.sock, &json!({"op": "status", "job_id": job_id}))?;
        if !ok(&res) {
            return Err(format!("status rejected: {res}"));
        }
        let job = res.get("job").cloned().unwrap_or(Value::Null);
        let state = job.get("status").and_then(|v| v.as_str()).unwrap_or("?");
        if state == "done" {
            break;
        }
        if state == "failed" || state == "canceled" {
            return Err(format!(
                "job {job_id} ended status={state} error={}",
                job.get("error").and_then(|v| v.as_str()).unwrap_or("")
            ));
        }
        if started.elapsed() > timeout {
            return Err(format!(
                "wait timeout after {}s job={job_id} state={state}",
                cfg.timeout_secs
            ));
        }
        std::thread::sleep(Duration::from_millis(100));
    }

    let res = call(&cfg.sock, &json!({"op": "result", "job_id": job_id}))?;
    if !ok(&res) {
        return Err(format!("result rejected: {res}"));
    }
    Ok(RunOut { session_id, job_id })
}

fn record(checks: &mut Vec<Check>, name: &str, ok: bool, detail: String) {
    println!("  {:<4}  {}", if ok { "ok" } else { "FAIL" }, detail);
    checks.push(Check {
        name: name.to_string(),
        ok,
        detail,
    });
}

fn decode_png(path: &Path) -> Result<(u32, u32, Vec<u8>), String> {
    let bytes = fs::read(path).map_err(|e| format!("read {}: {e}", path.display()))?;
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

/// Standard MD5 (RFC 1321), output as lowercase 32-hex. Kept in-tree so hwagent needs no extra crate.
fn md5_hex(data: &[u8]) -> String {
    const S: [u32; 64] = [
        7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 5, 9, 14, 20, 5, 9, 14, 20,
        5, 9, 14, 20, 5, 9, 14, 20, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 6,
        10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21,
    ];
    let mut k = [0u32; 64];
    for (i, v) in k.iter_mut().enumerate() {
        *v = (((i as f64 + 1.0).sin().abs()) * 4294967296.0) as u32;
    }
    let bit_len = (data.len() as u64).wrapping_mul(8);
    let mut msg = Vec::with_capacity(data.len() + 72);
    msg.extend_from_slice(data);
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bit_len.to_le_bytes());

    let mut a0: u32 = 0x67452301;
    let mut b0: u32 = 0xefcdab89;
    let mut c0: u32 = 0x98badcfe;
    let mut d0: u32 = 0x10325476;

    for chunk in msg.chunks_exact(64) {
        let mut m = [0u32; 16];
        for i in 0..16 {
            m[i] = u32::from_le_bytes([
                chunk[4 * i],
                chunk[4 * i + 1],
                chunk[4 * i + 2],
                chunk[4 * i + 3],
            ]);
        }
        let (mut a, mut b, mut c, mut d) = (a0, b0, c0, d0);
        for i in 0..64 {
            let (f, g) = match i {
                0..=15 => ((b & c) | (!b & d), i),
                16..=31 => ((d & b) | (!d & c), (5 * i + 1) % 16),
                32..=47 => (b ^ c ^ d, (3 * i + 5) % 16),
                _ => (c ^ (b | !d), (7 * i) % 16),
            };
            let temp = d;
            d = c;
            c = b;
            let sum = a.wrapping_add(f).wrapping_add(k[i]).wrapping_add(m[g]);
            b = b.wrapping_add(sum.rotate_left(S[i]));
            a = temp;
        }
        a0 = a0.wrapping_add(a);
        b0 = b0.wrapping_add(b);
        c0 = c0.wrapping_add(c);
        d0 = d0.wrapping_add(d);
    }

    let mut out = String::with_capacity(32);
    for word in [a0, b0, c0, d0] {
        for byte in word.to_le_bytes() {
            out.push_str(&format!("{byte:02x}"));
        }
    }
    out
}

fn frame_path(dir: &Path, t: u32) -> PathBuf {
    dir.join(format!("frame_{t:04}.png"))
}

fn check_contact_sheet(
    cfg: &Config,
    first_art: &Path,
    result: &Value,
    checks: &mut Vec<Check>,
) -> (Value, Option<String>) {
    let src = first_art.join("contact_sheet.png");
    let dst = cfg.out.join("contact_sheet.png");
    let mut problems: Vec<String> = Vec::new();
    let meta = result.get("contact_sheet").cloned().unwrap_or(Value::Null);
    if !meta.is_object() {
        problems.push("result.json has no contact_sheet object".to_string());
    }
    let mw = meta.get("width").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mh = meta.get("height").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mtw = meta.get("tile_width").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mth = meta.get("tile_height").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mcols = meta.get("cols").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mrows = meta.get("rows").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let mtiles = meta.get("tiles").and_then(|v| v.as_u64()).unwrap_or(0) as u32;
    let frame_indices = meta.get("frame_indices").cloned().unwrap_or(json!([]));
    let fi_count = frame_indices.as_array().map(|a| a.len()).unwrap_or(0);
    if !src.is_file() {
        problems.push(format!("missing {}", src.display()));
    } else if let Err(e) = fs::copy(&src, &dst) {
        problems.push(format!("copy {} -> {}: {e}", src.display(), dst.display()));
    }
    let mut bytes_len = 0u64;
    let mut md5 = String::new();
    let mut decoded: Option<(u32, u32)> = None;
    if dst.is_file() {
        match fs::read(&dst) {
            Ok(bytes) => {
                bytes_len = bytes.len() as u64;
                md5 = md5_hex(&bytes);
                match decode_png(&dst) {
                    Ok((w, h, _)) => decoded = Some((w, h)),
                    Err(e) => problems.push(e),
                }
            }
            Err(e) => problems.push(format!("read {}: {e}", dst.display())),
        }
    }
    if let Some((w, h)) = decoded {
        if w != mw || h != mh {
            problems.push(format!("decoded sheet {w}x{h} != result.json {mw}x{mh}"));
        }
        if mcols == 0 || mrows == 0 || mtw == 0 || mth == 0 {
            problems.push(format!(
                "invalid sheet metadata cols={mcols} rows={mrows} tile={mtw}x{mth}"
            ));
        } else if w != mcols * mtw || h != mrows * mth {
            problems.push(format!(
                "decoded sheet {w}x{h} != cols*tile {mcols}*{mtw} x {mrows}*{mth}"
            ));
        }
    }
    if fi_count == 0 || fi_count != mtiles as usize {
        problems.push(format!(
            "frame_indices count {fi_count} does not match tiles {mtiles}"
        ));
    }
    match meta.get("path").and_then(|v| v.as_str()) {
        Some(p) if !p.is_empty() && Path::new(p).is_file() => {}
        Some(p) => problems.push(format!("result contact_sheet.path missing on disk: {p}")),
        None => problems.push("result contact_sheet.path missing".to_string()),
    }
    let ok = problems.is_empty();
    let summary = if ok {
        json!({
            "path": dst.to_string_lossy(),
            "bytes": bytes_len,
            "width": mw,
            "height": mh,
            "md5": md5,
            "cols": mcols,
            "rows": mrows,
            "tiles": mtiles,
            "frame_indices": frame_indices,
        })
    } else {
        Value::Null
    };
    let measure = if ok {
        Some(format!(
            "contact sheet path={} bytes={} width={} height={} cols={} rows={} tiles={} md5={}",
            dst.display(),
            bytes_len,
            mw,
            mh,
            mcols,
            mrows,
            mtiles,
            md5
        ))
    } else {
        None
    };
    record(
        checks,
        "contact_sheet",
        ok,
        if ok {
            measure.clone().unwrap()
        } else {
            format!("contact sheet check failed: {}", problems.join("; "))
        },
    );
    (summary, measure)
}

fn run_scene(args: &[String]) -> i32 {
    let cfg = match parse_args(args) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("hwagent: {e}");
            usage();
            return 64;
        }
    };
    let total_start = Instant::now();
    let mut checks: Vec<Check> = Vec::new();
    let mut frames_md5: Vec<String> = Vec::new();
    let mut distinct_md5 = false;
    let mut determinism_ok = false;
    let mut timings_runs: Vec<u64> = Vec::new();
    let mut job_ids: Vec<String> = Vec::new();
    let mut fatal: Option<String> = None;
    let mut result_value: Value = Value::Null;
    let mut contact_sheet_json: Value = Value::Null;
    let mut contact_sheet_measure: Option<String> = None;

    println!(
        "== hwagent run-scene scene={} out={} runs={}",
        cfg.scene.display(),
        cfg.out.display(),
        cfg.runs
    );

    let script = match fs::read_to_string(&cfg.scene) {
        Ok(s) if !s.trim().is_empty() => s,
        Ok(_) => {
            fatal = Some(format!("scene script is empty: {}", cfg.scene.display()));
            String::new()
        }
        Err(e) => {
            fatal = Some(format!("read scene {}: {e}", cfg.scene.display()));
            String::new()
        }
    };

    if fatal.is_none() {
        for i in 0..cfg.runs {
            let started = Instant::now();
            match run_once(&cfg, &script) {
                Ok(run) => {
                    let ms = started.elapsed().as_millis() as u64;
                    timings_runs.push(ms);
                    record(
                        &mut checks,
                        &format!("run_{}_render", i + 1),
                        true,
                        format!(
                            "pass {}: session={} job={} render done status=done wall_ms={}",
                            i + 1,
                            run.session_id,
                            run.job_id,
                            ms
                        ),
                    );
                    job_ids.push(run.job_id);
                }
                Err(e) => {
                    timings_runs.push(started.elapsed().as_millis() as u64);
                    record(
                        &mut checks,
                        &format!("run_{}_render", i + 1),
                        false,
                        format!("pass {} render FAILED: {e}", i + 1),
                    );
                    fatal = Some(e);
                    break;
                }
            }
        }
    }

    if fatal.is_none() {
        // ---- copy first run artifacts into --out -------------------------------------------
        let first_art = cfg.run_root.join("artifacts").join(&job_ids[0]);
        let mut copy_errors: Vec<String> = Vec::new();
        if let Err(e) = fs::create_dir_all(&cfg.out) {
            copy_errors.push(format!("create {}: {e}", cfg.out.display()));
        }
        for t in 0..cfg.frames {
            let src = frame_path(&first_art, t);
            let dst = frame_path(&cfg.out, t);
            if let Err(e) = fs::copy(&src, &dst) {
                copy_errors.push(format!("{}: {e}", src.display()));
            }
        }
        let src_result = first_art.join("result.json");
        let dst_result = cfg.out.join("result.json");
        if let Err(e) = fs::copy(&src_result, &dst_result) {
            copy_errors.push(format!("{}: {e}", src_result.display()));
        }
        record(
            &mut checks,
            "copy_artifacts",
            copy_errors.is_empty(),
            if copy_errors.is_empty() {
                format!(
                    "copied {} frames + result.json to {}",
                    cfg.frames,
                    cfg.out.display()
                )
            } else {
                format!("copy artifacts failed: {}", copy_errors.join("; "))
            },
        );

        // ---- out frames: existence + PNG decode + dimensions -------------------------------
        let out_paths: Vec<PathBuf> = (0..cfg.frames).map(|t| frame_path(&cfg.out, t)).collect();
        let all_exist = out_paths.iter().all(|p| p.exists());
        let mut dims: Vec<String> = Vec::new();
        let mut decode_errs: Vec<String> = Vec::new();
        for p in &out_paths {
            match decode_png(p) {
                Ok((w, h, _)) => dims.push(format!("{w}x{h}")),
                Err(e) => decode_errs.push(e),
            }
        }
        let dims_ok = all_exist
            && decode_errs.is_empty()
            && dims.len() == cfg.frames as usize
            && dims.iter().all(|d| d == &format!("{}x{}", cfg.width, cfg.height));
        record(
            &mut checks,
            "out_frames_dims",
            dims_ok,
            if dims_ok {
                format!(
                    "frame PNG dimensions are {}x{} in {}: {:?}",
                    cfg.width,
                    cfg.height,
                    cfg.out.display(),
                    dims
                )
            } else {
                format!(
                    "frame PNG check failed in {} (exist={}, decode_errors={}, dims={:?})",
                    cfg.out.display(),
                    all_exist,
                    decode_errs.len(),
                    dims
                )
            },
        );

        // ---- each run: N frames exist, decode, dimensions match ----------------------------
        for (r, jid) in job_ids.iter().enumerate() {
            let art = cfg.run_root.join("artifacts").join(jid);
            let mut run_dims: Vec<String> = Vec::new();
            let mut run_errs: Vec<String> = Vec::new();
            for t in 0..cfg.frames {
                let p = frame_path(&art, t);
                match decode_png(&p) {
                    Ok((w, h, _)) => run_dims.push(format!("{w}x{h}")),
                    Err(e) => run_errs.push(e),
                }
            }
            let ok_dims = run_errs.is_empty()
                && run_dims.len() == cfg.frames as usize
                && run_dims
                    .iter()
                    .all(|d| d == &format!("{}x{}", cfg.width, cfg.height));
            record(
                &mut checks,
                &format!("run_{}_frames", r + 1),
                ok_dims,
                if ok_dims {
                    format!(
                        "run {} frames: {} PNGs decode at {}x{} (job={})",
                        r + 1,
                        cfg.frames,
                        cfg.width,
                        cfg.height,
                        jid
                    )
                } else {
                    format!(
                        "run {} frames failed (job={}, errors={:?}, dims={:?})",
                        r + 1,
                        jid,
                        run_errs,
                        run_dims
                    )
                },
            );
        }

        // ---- md5 + determinism + distinctness ----------------------------------------------
        let first_root = cfg.run_root.join("artifacts").join(&job_ids[0]);
        let mut base_bytes: Vec<Option<Vec<u8>>> = Vec::new();
        for t in 0..cfg.frames {
            let bytes = fs::read(frame_path(&first_root, t)).ok();
            let md5 = bytes.as_deref().map(md5_hex).unwrap_or_default();
            frames_md5.push(md5);
            base_bytes.push(bytes);
        }

        let mut same = 0u32;
        for t in 0..cfg.frames as usize {
            let Some(base) = base_bytes[t].as_deref() else {
                continue;
            };
            let mut all_same = true;
            for jid in job_ids.iter().skip(1) {
                let p = frame_path(&cfg.run_root.join("artifacts").join(jid), t as u32);
                match fs::read(&p) {
                    Ok(other) if other == base => {}
                    _ => all_same = false,
                }
            }
            if all_same {
                same += 1;
            }
        }
        determinism_ok = cfg.runs >= 2 && same == cfg.frames;
        record(
            &mut checks,
            "determinism",
            determinism_ok,
            format!(
                "determinism: {}/{} frame PNG md5 identical across {} render(s)",
                same, cfg.frames, cfg.runs
            ),
        );

        let non_empty = frames_md5.iter().filter(|m| !m.is_empty()).count();
        let unique: BTreeSet<&String> = frames_md5.iter().filter(|m| !m.is_empty()).collect();
        let mut expect_ok = true;
        let mut reserved: BTreeSet<usize> = BTreeSet::new();
        let mut expected_dups = 0usize;
        for (a, b) in &cfg.expect_same {
            let (ai, bi) = (*a as usize, *b as usize);
            if ai >= cfg.frames as usize || bi >= cfg.frames as usize || ai == bi {
                expect_ok = false;
                continue;
            }
            if frames_md5[ai].is_empty() || frames_md5[ai] != frames_md5[bi] {
                expect_ok = false;
            }
            let new_a = reserved.insert(ai);
            let new_b = reserved.insert(bi);
            if new_a && new_b {
                expected_dups += 1;
            } else if new_a || new_b {
                expect_ok = false;
            }
        }
        let expected_unique = cfg.frames as usize - expected_dups;
        distinct_md5 = non_empty == cfg.frames as usize
            && expect_ok
            && unique.len() == expected_unique;
        record(
            &mut checks,
            "distinct_md5",
            distinct_md5,
            if distinct_md5 {
                if expected_dups == 0 {
                    format!("all {} shots are distinct frames (unique md5)", cfg.frames)
                } else {
                    format!(
                        "{} distinct frame md5 values with {} expected identical pair(s)",
                        unique.len(), expected_dups
                    )
                }
            } else {
                format!(
                    "distinct md5 failed: {} unique of {} frames, expected {} identical pair(s) valid={}",
                    unique.len(),
                    cfg.frames,
                    expected_dups,
                    expect_ok
                )
            },
        );

        // ---- pixel sanity on out frames ----------------------------------------------------
        for t in 0..cfg.frames {
            let p = frame_path(&cfg.out, t);
            let detail = match decode_png(&p) {
                Ok((w, h, rgba)) => {
                    let mut n = 0u32;
                    let mut mn = 255u32;
                    let mut mx = 0u32;
                    let mut y = 0u32;
                    while y < h {
                        let mut x = 0u32;
                        while x < w {
                            let o = ((y * w + x) * 4) as usize;
                            let r = rgba[o] as u32;
                            let g = rgba[o + 1] as u32;
                            let b = rgba[o + 2] as u32;
                            let lum = (r + g + b) / 3;
                            mn = mn.min(lum);
                            mx = mx.max(lum);
                            if lum > 12 {
                                n += 1;
                            }
                            x += 12;
                        }
                        y += 12;
                    }
                    let total = ((h + 11) / 12) * ((w + 11) / 12);
                    let passed = match cfg.min_nonbg_pct {
                        None => n > total / 3 && (mx - mn) > 60,
                        Some(p) => n * 100 > total * p && (mx - mn) > 60,
                    };
                    (
                        passed,
                        format!(
                            "t={} non-background samples {}/{} lum range {}..{}",
                            t, n, total, mn, mx
                        ),
                    )
                }
                Err(e) => (false, format!("t={t} pixel sanity decode failed: {e}")),
            };
            record(
                &mut checks,
                &format!("pixel_t{t}"),
                detail.0,
                detail.1,
            );
        }

        // ---- result.json / js_log checks ---------------------------------------------------
        let result_path = cfg.out.join("result.json");
        let parsed = fs::read_to_string(&result_path)
            .map_err(|e| format!("read {}: {e}", result_path.display()))
            .and_then(|text| {
                serde_json::from_str::<Value>(&text).map_err(|e| format!("parse result.json: {e}"))
            });
        match parsed {
            Ok(val) => {
                result_value = val;
                record(
                    &mut checks,
                    "result_json",
                    true,
                    format!("result.json parsed: {}", result_path.display()),
                );
                let log: Vec<String> = result_value
                    .get("js_log")
                    .and_then(|v| v.as_array())
                    .map(|arr| {
                        arr.iter()
                            .filter_map(|v| v.as_str().map(|s| s.to_string()))
                            .collect()
                    })
                    .unwrap_or_default();
                let char_lines: Vec<&String> = log
                    .iter()
                    .filter(|l| l.starts_with("TEASER CHAR "))
                    .collect();
                for name in &cfg.require_chars {
                    let has = char_lines.iter().any(|l| l.contains(name.as_str()));
                    record(
                        &mut checks,
                        &format!("js_log_char_{name}"),
                        has,
                        if has {
                            format!("js_log has TEASER CHAR {name} feature line")
                        } else {
                            format!("js_log missing TEASER CHAR {name} feature line")
                        },
                    );
                }
                let frame_lines: Vec<&String> = log
                    .iter()
                    .filter(|l| l.split_whitespace().nth(1) == Some("FRAME"))
                    .collect();
                let frame_count_ok = frame_lines.len() == cfg.frames as usize;
                record(
                    &mut checks,
                    "js_log_frame_count",
                    frame_count_ok,
                    format!(
                        "js_log has {} FRAME lines (got {})",
                        cfg.frames,
                        frame_lines.len()
                    ),
                );
                if !cfg.shots.is_empty() {
                    let mut got: Vec<String> = Vec::new();
                    for line in &frame_lines {
                        let shot = line
                            .split_whitespace()
                            .find_map(|tok| tok.strip_prefix("shot=").map(|s| s.to_string()))
                            .unwrap_or_else(|| "<missing>".to_string());
                        got.push(shot);
                    }
                    let mut want_counts: BTreeMap<String, usize> = BTreeMap::new();
                    for s in &cfg.shots {
                        *want_counts.entry(s.clone()).or_insert(0) += 1;
                    }
                    let mut got_counts: BTreeMap<String, usize> = BTreeMap::new();
                    for s in &got {
                        *got_counts.entry(s.clone()).or_insert(0) += 1;
                    }
                    let missing: Vec<String> = want_counts
                        .iter()
                        .filter(|(k, c)| got_counts.get(*k).copied().unwrap_or(0) < **c)
                        .map(|(k, _)| k.clone())
                        .collect();
                    let extra: Vec<String> = got_counts
                        .iter()
                        .filter(|(k, _)| !want_counts.contains_key(*k))
                        .map(|(k, _)| k.clone())
                        .collect();
                    let mut want_sorted = cfg.shots.clone();
                    want_sorted.sort();
                    let mut got_sorted = got.clone();
                    got_sorted.sort();
                    let shots_ok = want_sorted == got_sorted && missing.is_empty() && extra.is_empty();
                    record(
                        &mut checks,
                        "js_log_shots",
                        shots_ok,
                        format!(
                            "js_log has all {} shot names (missing={:?} extra={:?})",
                            cfg.shots.len(),
                            missing,
                            extra
                        ),
                    );
                }

                let r_status = result_value
                    .get("status")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();
                let r_frames = result_value
                    .get("frames")
                    .and_then(|v| v.as_u64())
                    .unwrap_or(0);
                let r_fps = result_value
                    .get("fps")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();
                let meta_ok = r_status == "done"
                    && r_frames == cfg.frames as u64
                    && r_fps == format!("{}/1", cfg.fps);
                record(
                    &mut checks,
                    "result_meta",
                    meta_ok,
                    format!(
                        "result.json status={} frames={} fps={} (want done/{}/{} /1)",
                        r_status, r_frames, r_fps, cfg.frames, cfg.fps
                    ),
                );

                let mp4 = result_value
                    .get("mp4")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();
                let mp4_bytes_field = result_value
                    .get("mp4_bytes")
                    .and_then(|v| v.as_u64())
                    .unwrap_or(0);
                let mp4_path = PathBuf::from(&mp4);
                let mp4_size = fs::metadata(&mp4_path).map(|m| m.len()).unwrap_or(0);
                let mp4_ok = !mp4.is_empty()
                    && mp4_size > 0
                    && (mp4_bytes_field == 0 || mp4_size == mp4_bytes_field);
                record(
                    &mut checks,
                    "mp4_exists",
                    mp4_ok,
                    if mp4_ok {
                        format!("result: mp4={mp4} ({mp4_size} bytes)")
                    } else {
                        format!(
                            "result mp4 missing or size mismatch: mp4={mp4} disk={mp4_size} field={mp4_bytes_field}"
                        )
                    },
                );
                if sheet_active(&cfg) {
                    let (cs, measure) =
                        check_contact_sheet(&cfg, &first_art, &result_value, &mut checks);
                    contact_sheet_json = cs;
                    contact_sheet_measure = measure;
                }
            }
            Err(e) => {
                record(
                    &mut checks,
                    "result_json",
                    false,
                    format!("result.json unreadable: {e}"),
                );
            }
        }
    }

    // ---- summary.json ----------------------------------------------------------------------
    let result_render_ms = result_value.get("render_ms").and_then(|v| v.as_u64()).unwrap_or(0);
    let result_encode_ms = result_value.get("encode_ms").and_then(|v| v.as_u64()).unwrap_or(0);
    let result_mp4_bytes = result_value.get("mp4_bytes").and_then(|v| v.as_u64()).unwrap_or(0);
    let result_fps = result_value
        .get("fps")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    let result_status = result_value
        .get("status")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    let total_ms = total_start.elapsed().as_millis() as u64;

    let checks_json: Vec<Value> = checks
        .iter()
        .map(|c| json!({"name": c.name, "ok": c.ok, "detail": c.detail}))
        .collect();
    let summary = json!({
        "scene": cfg.scene.to_string_lossy(),
        "width": cfg.width,
        "height": cfg.height,
        "frames": cfg.frames,
        "fps": cfg.fps,
        "seed": cfg.seed,
        "runs": cfg.runs,
        "frames_md5": frames_md5,
        "distinct_md5": distinct_md5,
        "determinism_ok": determinism_ok,
        "checks": checks_json,
        "result": {
            "render_ms": result_render_ms,
            "encode_ms": result_encode_ms,
            "mp4_bytes": result_mp4_bytes,
            "fps": result_fps,
            "status": result_status,
        },
        "contact_sheet": contact_sheet_json,
        "timings": {
            "total_ms": total_ms,
            "run_ms": timings_runs,
        },
    });
    if let Err(e) = fs::create_dir_all(&cfg.out) {
        eprintln!("hwagent: create {}: {e}", cfg.out.display());
    }
    let summary_path = cfg.out.join("summary.json");
    let mut summary_write_ok = true;
    if let Err(e) = fs::write(&summary_path, serde_json::to_vec_pretty(&summary).unwrap_or_default()) {
        eprintln!("hwagent: write {}: {e}", summary_path.display());
        summary_write_ok = false;
    }

    println!();
    println!("-- measurements");
    println!(
        "   frames={} res={}x{} out={}",
        cfg.frames,
        cfg.width,
        cfg.height,
        cfg.out.display()
    );
    for (t, md5) in frames_md5.iter().enumerate() {
        println!("   md5 t{t}={md5}");
    }
    println!(
        "   result render_ms={} encode_ms={} mp4_bytes={} fps={} status={}",
        result_render_ms, result_encode_ms, result_mp4_bytes, result_fps, result_status
    );
    if let Some(line) = &contact_sheet_measure {
        println!("   {line}");
    }

    let failed = checks.iter().filter(|c| !c.ok).count();
    if fatal.is_some() && checks.iter().all(|c| c.name != "render_fatal") {
        // fatal was already recorded as run_N_render failure
    }
    if failed == 0 && fatal.is_none() && summary_write_ok {
        println!("HAGENT OK");
        0
    } else {
        let extra = if summary_write_ok { "" } else { " (summary write failed)" };
        println!("HAGENT FAILED ({failed} check(s)){extra}");
        1
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        usage();
        std::process::exit(64);
    }
    let code = match args[0].as_str() {
        "run-scene" => run_scene(&args[1..]),
        "--help" | "-h" | "help" => {
            usage();
            0
        }
        other => {
            eprintln!("hwagent: unknown command: {other}");
            usage();
            64
        }
    };
    std::process::exit(code);
}
