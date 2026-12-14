#!/usr/bin/env bash
# stage3 smoke — the Stage 3 acceptance path in one run:
#   daemon up -> kit-only scene (hw.kit.camera/mesh/material/tween/draw) -> 120-frame MP4
#   -> status -> result -> independent pixel verification of two frames -> KIT SMOKE OK
# Scope: writes only under stage3/ (run, sessions, state, artifacts).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 1; }
export HWARO_SOCK="$ROOT/run/hwaro.sock"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/kit_scene.js
W=320
H=240
FRAMES=120

fails=0
ok()   { printf '  ok    %s\n' "$1"; }
bad()  { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }
now_ms() { python3 -c 'import time;print(int(time.time()*1000))'; }

echo "== stage3 kit smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
t_build0=$(now_ms)
cargo build --release --bins --examples >run/build.log 2>&1
build_rc=$?
build_ms=$(( $(now_ms) - t_build0 ))
if [ $build_rc -eq 0 ] && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples (${build_ms}ms)"
else
  bad "build failed (see run/build.log)"
  echo "== SMOKE FAILED: build"
  exit 1
fi

# --- 1. clean slate ---------------------------------------------------------
# only this smoke's own job dirs are reset: artifacts/gltf keeps the glb smoke's renders
rm -rf run sessions state artifacts/j*
mkdir -p run sessions state artifacts
ok "clean: run/ sessions/ state/ artifacts/j* reset (artifacts/gltf kept)"

# --- 2. the scene uses kit only (source-level proof) ------------------------
n_tri=$(grep -c 'hw\.tri' "$SCENE")
n_reset=$(grep -c 'hw\.reset' "$SCENE")
n_kit_camera=$(grep -c 'hw\.kit\.camera' "$SCENE")
n_kit_mesh=$(grep -c 'hw\.kit\.mesh' "$SCENE")
n_kit_material=$(grep -c 'hw\.kit\.material' "$SCENE")
n_kit_tween=$(grep -c 'hw\.kit\.tween' "$SCENE")
n_kit_draw=$(grep -c 'hw\.kit\.draw' "$SCENE")
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ]; then
  ok "scene has 0 raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
else
  bad "scene still uses raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
fi
if [ "$n_kit_camera" -ge 1 ] && [ "$n_kit_mesh" -ge 1 ] && [ "$n_kit_material" -ge 1 ] && [ "$n_kit_tween" -ge 1 ] && [ "$n_kit_draw" -ge 1 ]; then
  ok "scene builds everything from kit (camera=$n_kit_camera mesh=$n_kit_mesh material=$n_kit_material tween=$n_kit_tween draw=$n_kit_draw)"
else
  bad "scene is missing a kit primitive (camera=$n_kit_camera mesh=$n_kit_mesh material=$n_kit_material tween=$n_kit_tween draw=$n_kit_draw)"
fi

# --- 3. daemon up -----------------------------------------------------------
"$BIN" daemon >run/daemon.log 2>&1 &
DPID=$!
cleanup() { kill "$DPID" 2>/dev/null; wait "$DPID" 2>/dev/null; }
trap cleanup EXIT
ready=0
for _ in $(seq 1 200); do
  if "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then ready=1; break; fi
  sleep 0.1
done
if [ "$ready" -eq 1 ]; then
  ok "daemon ready on $HWARO_SOCK (pid=$DPID)"
else
  bad "daemon never answered ping (see run/daemon.log)"
  echo "== SMOKE FAILED: daemon"
  exit 1
fi

# --- 4. session + job -------------------------------------------------------
python3 - "$SCENE" "$W" "$H" "$FRAMES" >run/create.json <<'PY'
import json, sys
script, w, h, frames = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
print(json.dumps({
    "op": "create_session",
    "script": open(script).read(),
    "seed": 20260101,
    "params": {"width": w, "height": h, "frames": frames, "fps": 24},
}))
PY
sess_json=$("$CLIENT" send "$(cat run/create.json)")
SID=$(printf '%s' "$sess_json" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("session_id",""))' 2>/dev/null)
if [ -n "$SID" ]; then
  ok "create_session -> $SID (${W}x${H}, $FRAMES frames, 24fps)"
else
  bad "create_session rejected: $sess_json"
  echo "== SMOKE FAILED: session"
  exit 1
fi

job_json=$("$CLIENT" send "{\"op\":\"submit\",\"session_id\":\"$SID\"}")
JID=$(printf '%s' "$job_json" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("job_id",""))' 2>/dev/null)
if [ -z "$JID" ]; then
  bad "submit rejected: $job_json"
  echo "== SMOKE FAILED: submit"
  exit 1
fi
ok "submit -> job $JID"

# --- 5. wait + status -------------------------------------------------------
t_render0=$(now_ms)
wait_line=$("$CLIENT" wait "$JID" 600)
render_wall_ms=$(( $(now_ms) - t_render0 ))
if printf '%s' "$wait_line" | grep -q 'status=done'; then
  ok "render done: $wait_line"
else
  bad "render did not finish done: $wait_line"
  printf '  ---- daemon tail ----\n%s\n' "$(tail -8 run/daemon.log)"
  echo "== SMOKE FAILED: render"
  exit 1
fi

status_line=$("$CLIENT" status "$JID")
if printf '%s' "$status_line" | grep -q 'status=done'; then
  ok "status: $status_line"
else
  bad "status not done: $status_line"
fi

# --- 6. result: MP4 on disk -------------------------------------------------
result_line=$("$CLIENT" result "$JID")
MP4=$(printf '%s' "$result_line" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
if [ -n "$MP4" ] && [ -f "$MP4" ]; then
  ok "result: $result_line"
else
  bad "result has no mp4 file: $result_line"
  echo "== SMOKE FAILED: result"
  exit 1
fi

ff_line=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,nb_read_frames -of csv=p=0 "$MP4" 2>/dev/null)
if printf '%s' "$ff_line" | grep -q ",$FRAMES$"; then
  ok "ffprobe: $ff_line (independent frame count)"
else
  bad "ffprobe frame count mismatch: got '$ff_line' want $FRAMES"
fi

# --- 7. pixel self-verification (two frames, decoded from disk) -------------
python3 - "artifacts/$JID/result.json" 0 60 <<'PY'
import json, struct, sys, zlib, os

result_path, t_a, t_b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
art = os.path.dirname(result_path)
res = json.load(open(result_path))
problems = []

def check(cond, msg):
    print(("  ok    " if cond else "  FAIL  ") + msg)
    if not cond:
        problems.append(msg)

def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    i, idat = 8, b""
    w = h = bd = ct = None
    while i < len(data):
        ln = struct.unpack(">I", data[i:i + 4])[0]
        typ = data[i + 4:i + 8]
        body = data[i + 8:i + 8 + ln]
        i += 12 + ln
        if typ == b"IHDR":
            w, h, bd, ct, _comp, _filt, inter = struct.unpack(">IIBBBBB", body)
            assert bd == 8 and inter == 0, (bd, inter)
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ct]
    raw = zlib.decompress(idat)
    stride = w * ch
    out = bytearray(h * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(h):
        f = raw[pos]; pos += 1
        line = bytearray(raw[pos:pos + stride]); pos += stride
        if f == 1:
            for x in range(ch, stride):
                line[x] = (line[x] + line[x - ch]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - ch] if x >= ch else 0
                b = prev[x]
                c = prev[x - ch] if x >= ch else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    def px(x, y):
        o = y * stride + x * ch
        return tuple(out[o:o + 3])
    return w, h, px

def close(a, b, tol):
    return all(abs(int(x) - int(y)) <= tol for x, y in zip(a, b))

# --- result.json numbers
check(res.get("frames") == 120, "result.json frames=%s" % res.get("frames"))
check(res.get("fps") == "24/1", "result.json fps=%s" % res.get("fps"))
check(os.path.getsize(res["mp4"]) == res.get("mp4_bytes") and res["mp4_bytes"] > 0,
      "mp4 bytes=%s matches file" % res.get("mp4_bytes"))
check(res.get("render_ms", 0) > 0 and res.get("encode_ms", 0) > 0,
      "render_ms=%s encode_ms=%s" % (res.get("render_ms"), res.get("encode_ms")))

# --- engine per-frame verdict: every frame passed the analytic check
log = res.get("js_log") or []
pixel_lines = [l for l in log if l.startswith("PIXEL t=")]
check(len(pixel_lines) == 2, "scene logged 2 pixel probes: %s" % pixel_lines)
probe = {}
for line in pixel_lines:
    parts = line.split()
    t = int(parts[1].split("=")[1])
    c = tuple(int(v) for v in parts[2].split("=")[1].split(","))
    e = tuple(int(v) for v in parts[3].split("=")[1].split(","))
    probe[t] = (c, e)
    check(c == e, "engine frame %d: analytic colour == readback %s" % (t, c))
for t in (t_a, t_b):
    check(t in probe, "probe present for frame %d" % t)

# --- independent decode of the two frames
clear = (round(0.10 * 255), round(0.20 * 255), round(0.30 * 255))
w_a, h_a, px_a = read_png(os.path.join(art, "frame_%04d.png" % t_a))
w_b, h_b, px_b = read_png(os.path.join(art, "frame_%04d.png" % t_b))
cx, cy = w_a // 2, h_a // 2
corner_a, center_a = px_a(0, 0), px_a(cx, cy)
corner_b, center_b = px_b(0, 0), px_b(cx, cy)

check(close(corner_a, clear, 2), "frame %d corner %s == clear %s (background)" % (t_a, corner_a, clear))
check(close(corner_b, clear, 2), "frame %d corner %s == clear %s (background)" % (t_b, corner_b, clear))
check(not close(center_a, clear, 8), "frame %d centre %s is covered by the cube" % (t_a, center_a))
check(not close(center_b, clear, 8), "frame %d centre %s is covered by the cube" % (t_b, center_b))
if t_a in probe and t_b in probe:
    check(close(center_a, probe[t_a][1], 4),
          "frame %d centre %s <=> expected %s (decoded PNG vs analytic)" % (t_a, center_a, probe[t_a][1]))
    check(close(center_b, probe[t_b][1], 4),
          "frame %d centre %s <=> expected %s (decoded PNG vs analytic)" % (t_b, center_b, probe[t_b][1]))
diff = max(abs(int(x) - int(y)) for x, y in zip(center_a, center_b))
check(diff > 32, "tween recoloured the cube: frame %d %s -> frame %d %s (max channel delta %d)"
      % (t_a, center_a, t_b, center_b, diff))

print()
print("PIXEL CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
pixel_rc=$?
if [ $pixel_rc -ne 0 ]; then
  bad "pixel verification failed"
fi

# --- 8. summary -------------------------------------------------------------
bytes=$(stat -f%z "$MP4" 2>/dev/null || echo 0)
render_ms=$(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d.get("render_ms"))' "artifacts/$JID/result.json")
encode_ms=$(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]));print(d.get("encode_ms"))' "artifacts/$JID/result.json")
echo
echo "-- measurements"
echo "   build_ms=$build_ms render_ms=$render_ms encode_ms=$encode_ms wall_ms=$render_wall_ms mp4_bytes=$bytes"
echo "   mp4=$MP4"
echo "   job=$JID session=$SID"

cleanup
trap - EXIT
if [ $fails -eq 0 ]; then
  echo "KIT SMOKE OK"
  exit 0
fi
echo "KIT SMOKE FAILED: $fails check(s)"
exit 1