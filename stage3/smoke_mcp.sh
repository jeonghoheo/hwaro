#!/usr/bin/env bash
# stage3 smoke_mcp.sh — MCP E2E smoke over the real stdio path (hwarod mcp, 5 tools).
#
#   bash smoke_mcp.sh
#     build (run/mcp_build.log) -> two isolated E2E runs of target/release/examples/mcp_client
#     (run/mcp_root1, run/mcp_root2; 48 frames @24fps, seed 20260104) -> daemon shutdown + no
#     leftovers -> checks: MCP SMOKE OK pass=10 fail=0 in both logs, hwaro_result MP4 path/bytes
#     on disk, ffprobe 48 frames @ 24/1 fps, MP4 md5 identical across the two runs (determinism),
#     frame_0000..0047 PNGs present -> artifacts/mcp/ keeps run 1's frames/result.json/MP4.
#     Output last line: MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=<md5> ...  (exit 0)
#     or MCP SMOKE FAILED (exit 1). Check transcript is kept in run/mcp_checks.log (ignored).
#
# Scope: cleans and writes only run/mcp_* and artifacts/mcp. Daemons are auto-spawned by
# hwarod mcp under each run/mcp_rootN and shut down explicitly after each run.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/mcp_client
SCENE="$PWD/scenes/mcp_demo_scene.js"
OUT=artifacts/mcp
FRAMES=48
FPS=24
SEED=20260104
LONG_FRAMES=1200
RUN_TIMEOUT=30

echo "== stage3 MCP E2E smoke ($ROOT)"

ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; }

# --- 0. own namespace only --------------------------------------------------
rm -rf run/mcp_* artifacts/mcp
mkdir -p run artifacts

# --- 1. build ---------------------------------------------------------------
if cargo build --release --bins --examples >run/mcp_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/mcp_build.log)"
  tail -10 run/mcp_build.log || true
  echo "MCP SMOKE FAILED"
  exit 1
fi

# --- helpers ----------------------------------------------------------------
timeout_run() { # $1 seconds, rest command
  local secs="$1"; shift
  python3 - "$secs" "$@" <<'PY'
import subprocess, sys
secs = int(sys.argv[1])
p = subprocess.Popen(sys.argv[2:])
try:
    rc = p.wait(timeout=secs)
except subprocess.TimeoutExpired:
    p.kill()
    p.wait()
    print("TIMEOUT %ds" % secs, flush=True)
    sys.exit(124)
sys.exit(rc)
PY
}

shutdown_root() { # $1 run number
  local n="$1"
  local sock="$ROOT/run/mcp_root$n/run/hwaro.sock"
  if [ -S "$sock" ]; then
    HWARO_SOCK="$sock" "$CLIENT" send '{"op":"shutdown"}' >/dev/null 2>&1 || true
  fi
  local i=0
  while [ "$i" -lt 100 ]; do
    if [ ! -e "$sock" ] && ! pgrep -f "hwarod.*mcp_root$n" >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.1
    i=$((i + 1))
  done
  # still alive: stop only processes under this run's root
  pkill -f "hwarod.*mcp_root$n" 2>/dev/null || true
  sleep 0.2
  rm -f "$sock"
}

cleanup() {
  local n
  for n in 1 2; do
    shutdown_root "$n" || true
  done
}
trap cleanup EXIT

# --- 2. two isolated MCP E2E runs -------------------------------------------
for n in 1 2; do
  root="$ROOT/run/mcp_root$n"
  log="$ROOT/run/mcp_run$n.log"
  mkdir -p "$root" "$root/run"
  set +e
  HWARO_ROOT="$root" \
  HWARO_BIN="$BIN" \
  HWARO_SCRIPT="$SCENE" \
  HWARO_MCP_FRAMES="$FRAMES" \
  HWARO_MCP_SEED="$SEED" \
  HWARO_MCP_LONG_FRAMES="$LONG_FRAMES" \
    timeout_run "$RUN_TIMEOUT" "$CLIENT" 2>&1 | tee "$log"
  rc=${PIPESTATUS[0]}
  set -e
  if [ "$rc" -ne 0 ] || ! grep -q '^MCP SMOKE OK pass=10 fail=0' "$log"; then
    bad "run $n: mcp_client exit=$rc or missing MCP SMOKE OK pass=10 fail=0 (log $log)"
    printf '  ---- run %s tail ----\n' "$n"
    tail -20 "$log" || true
    if [ -f "$root/run/daemon.log" ]; then
      printf '  ---- daemon log tail ----\n'
      tail -12 "$root/run/daemon.log" || true
    fi
    echo "MCP SMOKE FAILED"
    exit 1
  fi
  ok "run $n: MCP SMOKE OK pass=10 fail=0 (root=$root log=$log)"

  # --- 3. shutdown this run's daemon and prove nothing is left behind -------
  shutdown_root "$n"
  sock="$root/run/hwaro.sock"
  if [ -e "$sock" ] || pgrep -f "hwarod.*mcp_root$n" >/dev/null 2>&1; then
    bad "run $n: daemon/socket left behind (sock=$sock)"
    pgrep -fl "hwarod.*mcp_root$n" || true
    echo "MCP SMOKE FAILED"
    exit 1
  fi
  ok "run $n: daemon shut down, no socket/process left under run/mcp_root$n"
done

# --- 4. checks, determinism, ffprobe, artifact copy (kept in run/mcp_checks.log)
set +e
python3 - "$ROOT/run/mcp_run1.log" "$ROOT/run/mcp_run2.log" \
  "$ROOT/run/mcp_root1" "$ROOT/run/mcp_root2" "$FRAMES" "$FPS" "$OUT" 2>&1 <<'PY' | tee run/mcp_checks.log
import glob, hashlib, os, re, shutil, subprocess, sys

log1_path, log2_path, root1, root2, want_frames, want_fps, outdir = sys.argv[1:8]
want_frames = int(want_frames)
want_fps = int(want_fps)
problems = []

def check(cond, msg):
    print(("  ok    " if cond else "  FAIL  ") + msg)
    if not cond:
        problems.append(msg)

def tokens(line):
    d = {}
    for tok in line.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    return d

def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def parse_log(path, label):
    raw = open(path).read()
    lines = raw.splitlines()
    steps = []
    result = None
    total_ms = None
    for l in lines:
        if l.startswith("MCP OK "):
            parts = l.split()
            t = tokens(l)
            name = parts[2] if len(parts) > 2 else "?"
            timings = {k: v for k, v in t.items() if k.endswith("_ms")}
            steps.append({"label": name, "timings": timings, "line": l})
            if name == "hwaro_result":
                result = t
        elif l.startswith("MCP TOTAL "):
            total_ms = tokens(l).get("client_wall_ms")
    check("MCP SMOKE OK pass=10 fail=0" in raw,
          "%s: log contains 'MCP SMOKE OK pass=10 fail=0'" % label)
    check(len(steps) == 10, "%s: 10 MCP OK steps logged (%d)" % (label, len(steps)))
    return {"steps": steps, "result": result, "total_ms": total_ms, "raw": raw}

def result_fields(info, label):
    r = info["result"]
    check(r is not None, "%s: hwaro_result step present" % label)
    if r is None:
        return None
    mp4 = r.get("mp4", "")
    nbytes = int(r.get("bytes", "-1"))
    nframes = int(r.get("frames", "-1"))
    check(bool(mp4) and os.path.isfile(mp4), "%s: hwaro_result mp4 exists: %s" % (label, mp4))
    if not (mp4 and os.path.isfile(mp4)):
        return None
    on_disk = os.path.getsize(mp4)
    check(on_disk == nbytes, "%s: mp4 size matches hwaro_result bytes (%d == %d)" % (label, on_disk, nbytes))
    check(nframes == want_frames, "%s: hwaro_result frames=%d (want %d)" % (label, nframes, want_frames))
    return {"mp4": mp4, "bytes": on_disk, "logged_bytes": nbytes, "frames": nframes,
            "wall_ms": r.get("wall_ms", "?"), "md5": md5(mp4)}

a = parse_log(log1_path, "run1")
b = parse_log(log2_path, "run2")
r1 = result_fields(a, "run1")
r2 = result_fields(b, "run2")

if r1 and r2:
    check(r1["md5"] == r2["md5"],
          "determinism: run1 mp4 md5 == run2 mp4 md5 (%s)" % r1["md5"])
    check(r1["bytes"] == r2["bytes"],
          "determinism: run1 mp4 bytes == run2 mp4 bytes (%d)" % r1["bytes"])
    check(r1["mp4"] != r2["mp4"], "run1/run2 artifacts are separate root directories")

    def ffprobe(mp4):
        cmd = ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
               "-show_entries", "stream=nb_read_frames,r_frame_rate", "-of", "csv=p=0", mp4]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                               stdin=subprocess.DEVNULL)
            return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
        except Exception as e:
            return 99, "", str(e)

    for label, rr in (("run1", r1), ("run2", r2)):
        rc, out, err = ffprobe(rr["mp4"])
        print("   %s ffprobe: rc=%d out=%r err=%r" % (label, rc, out, err))
        vals = [v.strip() for v in out.replace("\n", ",").split(",") if v.strip()]
        fps_tok = "%d/1" % want_fps
        check(rc == 0 and str(want_frames) in vals and fps_tok in vals,
              "%s: ffprobe reports %d frames @ %s (got %r)" % (label, want_frames, fps_tok, out))

    # PNG sequence + result.json on disk for both runs
    png_md5 = {}
    for label, rr in (("run1", r1), ("run2", r2)):
        adir = os.path.dirname(rr["mp4"])
        pngs = sorted(glob.glob(os.path.join(adir, "frame_*.png")))
        check(len(pngs) == want_frames,
              "%s: artifacts holds %d frame PNGs (want %d) in %s" % (label, len(pngs), want_frames, adir))
        check(os.path.isfile(os.path.join(adir, "frame_0000.png")),
              "%s: frame_0000.png exists" % label)
        check(os.path.isfile(os.path.join(adir, "frame_%04d.png" % (want_frames - 1))),
              "%s: frame_%04d.png exists" % (label, want_frames - 1))
        check(os.path.isfile(os.path.join(adir, "result.json")),
              "%s: result.json exists in artifacts dir" % label)
        png_md5[label] = [md5(p) for p in pngs]
    same_png = sum(1 for x, y in zip(png_md5["run1"], png_md5["run2"]) if x == y)
    check(same_png == want_frames,
          "determinism: %d/%d frame PNGs identical across run1/run2" % (same_png, want_frames))

    # keep representative run1 artifacts under artifacts/mcp
    adir1 = os.path.dirname(r1["mp4"])
    os.makedirs(outdir, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(adir1, "frame_*.png"))):
        shutil.copy2(p, os.path.join(outdir, os.path.basename(p)))
    shutil.copy2(os.path.join(adir1, "result.json"), os.path.join(outdir, "result.json"))
    shutil.copy2(r1["mp4"], os.path.join(outdir, "mcp_demo.mp4"))
    check(os.path.isfile(os.path.join(outdir, "frame_0000.png")) and
          os.path.isfile(os.path.join(outdir, "result.json")) and
          os.path.isfile(os.path.join(outdir, "mcp_demo.mp4")),
          "artifacts copied to %s/ (frames, result.json, mcp_demo.mp4)" % outdir)

    print("-- step timings (run1, cited from run/mcp_run1.log)")
    for s in a["steps"]:
        ts = " ".join("%s=%s" % (k, v) for k, v in sorted(s["timings"].items()))
        print("   %-28s %s" % (s["label"], ts if ts else "(no *_ms field)"))
    print("   TOTAL client_wall_ms=%s" % a["total_ms"])
    print("   hwaro_result wall_ms=%s mp4=%s" % (r1["wall_ms"], r1["mp4"]))
    print("-- measurements")
    print("   run1: mp4_bytes=%d mp4_md5=%s frames=%d" % (r1["bytes"], r1["md5"], r1["frames"]))
    print("   run2: mp4_bytes=%d mp4_md5=%s frames=%d" % (r2["bytes"], r2["md5"], r2["frames"]))
    print("   run2 total client_wall_ms=%s" % b["total_ms"])
    if problems:
        print("MCP CHECK FAILED (%d problem(s))" % len(problems))
        sys.exit(1)
    print("MCP SMOKE OK pass=10 fail=0 frames=%d mp4_md5=%s mp4_bytes=%d fps=%d/1"
          % (r1["frames"], r1["md5"], r1["bytes"], want_fps))
    sys.exit(0)

print("MCP CHECK FAILED (%d problem(s))" % (len(problems) + 1))
sys.exit(1)
PY
rc=${PIPESTATUS[0]}
set -e
if [ "$rc" -ne 0 ]; then
  echo "MCP SMOKE FAILED"
  exit 1
fi
exit 0
