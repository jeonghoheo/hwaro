#!/usr/bin/env bash
# stage3 texlight smoke — the "texture + light" acceptance path:
#   clean -> assets/tex_checker.png present -> kit-only scene (hw.kit.texture load, material
#   texture, hw.kit.light with a tween driving intensity) -> 24-frame MP4 -> ffprobe frames
#   -> pixel checks: clear background, light on/off brightness, checker contrast in a face band
#   -> engine readback agrees with the decoded PNGs -> 2 renders byte-identical (md5 per PNG and
#   per MP4) -> path confinement + built-in checker without a file -> artifacts/texlight kept.
# Scope: writes only under stage3/ (run, sessions, state, artifacts/texlight).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 1; }
export HWARO_SOCK="$ROOT/run/hwaro.sock"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/texlight_scene.js
ASSET=assets/tex_checker.png
W=320
H=240
FRAMES=24

fails=0
ok()   { printf '  ok    %s\n' "$1"; }
bad()  { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }
now_ms() { python3 -c 'import time;print(int(time.time()*1000))'; }

echo "== stage3 texlight smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
t_build0=$(now_ms)
cargo build --release --bins --examples >run/build.log 2>&1
build_rc=$?
build_ms=$(( $(now_ms) - t_build0 ))
if [ $build_rc -eq 0 ] && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples (${build_ms}ms)"
else
  bad "build failed (see run/build.log)"
  echo "== TEXLIGHT SMOKE FAILED: build"
  exit 1
fi

# --- 1. clean slate (own namespace only: other smokes keep their artifacts) --
rm -rf run sessions state artifacts/texlight
mkdir -p run sessions state artifacts artifacts/texlight
ok "clean: run/ sessions/ state/ reset, artifacts/texlight rebuilt"

# --- 2. the texture asset is in-tree ---------------------------------------
if [ -s "$ASSET" ]; then
  ok "asset: $ASSET ($(wc -c <"$ASSET" | tr -d ' ') bytes, md5=$(md5 -q "$ASSET"))"
else
  bad "asset missing: $ASSET"
  echo "== TEXLIGHT SMOKE FAILED: asset"
  exit 1
fi

# --- 3. kit-only + it really uses the new primitives (source proof) ---------
n_tri=$(grep -c 'hw\.tri' "$SCENE")
n_reset=$(grep -c 'hw\.reset' "$SCENE")
n_tex=$(grep -c 'hw\.kit\.texture' "$SCENE")
n_light=$(grep -c 'hw\.kit\.light' "$SCENE")
n_mat_tex=$(grep -c 'texture: tex' "$SCENE")
n_kit_camera=$(grep -c 'hw\.kit\.camera' "$SCENE")
n_kit_draw=$(grep -c 'hw\.kit\.draw' "$SCENE")
n_kit_tween=$(grep -c 'hw\.kit\.tween' "$SCENE")
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ]; then
  ok "scene has 0 raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
else
  bad "scene still uses raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
fi
if [ "$n_tex" -ge 1 ] && [ "$n_light" -ge 1 ] && [ "$n_mat_tex" -ge 1 ] &&
   [ "$n_kit_camera" -ge 1 ] && [ "$n_kit_draw" -ge 1 ] && [ "$n_kit_tween" -ge 1 ]; then
  ok "scene uses the new primitives (texture=$n_tex light=$n_light material.texture=$n_mat_tex camera=$n_kit_camera draw=$n_kit_draw tween=$n_kit_tween)"
else
  bad "scene is missing a kit primitive (texture=$n_tex light=$n_light material.texture=$n_mat_tex camera=$n_kit_camera draw=$n_kit_draw tween=$n_kit_tween)"
fi

# --- 4. daemon up -----------------------------------------------------------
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
  echo "== TEXLIGHT SMOKE FAILED: daemon"
  exit 1
fi

create_session() { # $1 script path, $2 w, $3 h, $4 frames -> session id
  local req out
  req=$(python3 - "$1" "$2" "$3" "$4" <<'PY'
import json, sys
script = open(sys.argv[1]).read()
print(json.dumps({
    "op": "create_session",
    "script": script,
    "seed": 20260101,
    "params": {"width": int(sys.argv[2]), "height": int(sys.argv[3]), "frames": int(sys.argv[4]), "fps": 24},
}))
PY
)
  out=$("$CLIENT" send "$req")
  printf '%s' "$out" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("session_id",""))' 2>/dev/null
}

submit_session() { # $1 session id -> job id
  "$CLIENT" send "{\"op\":\"submit\",\"session_id\":\"$1\"}" \
    | python3 -c 'import json,sys;print(json.load(sys.stdin).get("job_id",""))' 2>/dev/null
}

job_status() { # $1 job id -> "status :: error"
  "$CLIENT" send "{\"op\":\"status\",\"job_id\":\"$1\"}" | python3 -c '
import json, sys
d = json.load(sys.stdin)
job = d.get("job") or d
print(str(job.get("status")) + " :: " + str(job.get("error") or ""))
' 2>/dev/null
}

# --- 5. render twice: determinism needs two identical renders ---------------
J1=""
J2=""
for i in 1 2; do
  SID=$(create_session "$SCENE" "$W" "$H" "$FRAMES")
  if [ -z "$SID" ]; then
    bad "create_session rejected on pass $i"
    echo "== TEXLIGHT SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== TEXLIGHT SMOKE FAILED: submit"
    exit 1
  fi
  t_render0=$(now_ms)
  wait_line=$("$CLIENT" wait "$JID" 600)
  render_wall_ms=$(( $(now_ms) - t_render0 ))
  if printf '%s' "$wait_line" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done in ${render_wall_ms}ms"
  else
    bad "pass $i render did not finish done: $wait_line (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -8 run/daemon.log)"
    echo "== TEXLIGHT SMOKE FAILED: render"
    exit 1
  fi
  if [ "$i" -eq 1 ]; then J1=$JID; else J2=$JID; fi
done

# --- 6. result: MP4 on disk, frame count independent ------------------------
result_line=$("$CLIENT" result "$J1")
MP4=$(printf '%s' "$result_line" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
if [ -n "$MP4" ] && [ -f "$MP4" ]; then
  ok "result: $result_line"
else
  bad "result has no mp4 file: $result_line"
  echo "== TEXLIGHT SMOKE FAILED: result"
  exit 1
fi
ff_line=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,nb_read_frames -of csv=p=0 "$MP4" 2>/dev/null)
if printf '%s' "$ff_line" | grep -q ",$FRAMES$"; then
  ok "ffprobe: $ff_line (independent frame count)"
else
  bad "ffprobe frame count mismatch: got '$ff_line' want $FRAMES"
fi

# --- 7. pixels: light on/off brightness, checker contrast, clear background --
if python3 - "artifacts/$J1" "$W" "$H" <<'PY'
import json, os, struct, sys, zlib

art, want_w, want_h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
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
            w, h, bd, ct, _c, _f, inter = struct.unpack(">IIBBBBB", body)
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

res = json.load(open(os.path.join(art, "result.json")))
check(res.get("frames") == 24, "result.json frames=%s" % res.get("frames"))
check(res.get("fps") == "24/1", "result.json fps=%s" % res.get("fps"))

w0, h0, px0 = read_png(os.path.join(art, "frame_0000.png"))
w12, h12, px12 = read_png(os.path.join(art, "frame_0012.png"))
check((w0, h0) == (want_w, want_h) and (w12, h12) == (want_w, want_h),
      "frames decoded at %dx%d" % (w0, h0))

clear = tuple(round(v * 255) for v in (0.02, 0.02, 0.04))

def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]

# the checker cells are 8px on a cube face filling the middle of the frame, so a band around the
# centre stays on one face: brightness there is one lambert value modulated by the texture
x0, x1 = int(w0 * 0.44), int(w0 * 0.56)
y0, y1 = int(h0 * 0.44), int(h0 * 0.56)

def band(px):
    vals = [lum(px(x, y)) for y in range(y0, y1) for x in range(x0, x1)]
    vals.sort()
    return vals

def mean(v):
    return sum(v) / len(v)

def pct(v, q):
    return v[min(len(v) - 1, int(q * len(v)))]

b0, b12 = band(px0), band(px12)
m0, m12 = mean(b0), mean(b12)

check(all(abs(a - b) <= 2 for a, b in zip(px0(0, 0), clear)),
      "frame 0 corner %s == clear %s (background untouched)" % (px0(0, 0), clear))
check(all(abs(a - b) <= 2 for a, b in zip(px12(0, 0), clear)),
      "frame 12 corner %s == clear %s (background untouched)" % (px12(0, 0), clear))

ratio = m0 / max(m12, 1e-6)
check(ratio > 2.5, "light on/off: band mean luminance %.1f -> %.1f (%.2fx, intensity 1.0 -> 0.0)"
      % (m0, m12, ratio))

spread0 = pct(b0, 0.9) - pct(b0, 0.1)
spread12 = pct(b12, 0.9) - pct(b12, 0.1)
check(spread0 > 25.0, "texture visible at frame 0: band p90-p10 = %.1f (checker cells, not a flat face)" % spread0)
check(spread12 > 8.0, "texture still visible with the light off: band p90-p10 = %.1f" % spread12)
check(m12 > lum(clear) + 8.0,
      "ambient floor survives intensity 0: band %.1f > clear %.1f" % (m12, lum(clear)))

log = res.get("js_log") or []
probes = [l for l in log if l.startswith("TEXLIGHT t=")]
check(len(probes) == 2, "scene logged 2 texlight probes")
vals = {}
for line in probes:
    parts = line.split()
    t = int(parts[1].split("=")[1])
    inten = float(parts[2].split("=")[1])
    c = tuple(int(v) for v in parts[4].split("=")[1].split(","))
    vals[t] = (inten, c)
if 0 in vals and 12 in vals:
    check(vals[0][0] > 0.99, "tween drove intensity at t=0: %.4f (light on)" % vals[0][0])
    check(vals[12][0] < 0.01, "tween drove intensity at t=12: %.4f (light off)" % vals[12][0])
    d = lum(vals[0][1]) - lum(vals[12][1])
    check(d > 40.0, "engine readback centre luminance %.1f -> %.1f (delta %.1f)"
          % (lum(vals[0][1]), lum(vals[12][1]), d))
    c0 = px0(w0 // 2, h0 // 2)
    c12 = px12(w12 // 2, h12 // 2)
    check(max(abs(a - b) for a, b in zip(c0, vals[0][1])) <= 2,
          "decoded frame 0 centre %s == engine readback %s" % (c0, vals[0][1]))
    check(max(abs(a - b) for a, b in zip(c12, vals[12][1])) <= 2,
          "decoded frame 12 centre %s == engine readback %s" % (c12, vals[12][1]))
else:
    check(False, "probes do not cover t=0 and t=12: %s" % sorted(vals))

print()
print("TEXLIGHT PIXEL CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "pixel verification: light on/off + texture contrast + ambient floor"
else
  bad "pixel verification failed"
fi

# --- 8. determinism: same scene twice -> identical PNGs and MP4 --------------
n_png=0
same=0
diff_first=""
for f in artifacts/"$J1"/frame_*.png; do
  b=$(basename "$f")
  n_png=$((n_png + 1))
  a_md5=$(md5 -q "artifacts/$J1/$b")
  b_md5=$(md5 -q "artifacts/$J2/$b" 2>/dev/null)
  if [ -n "$b_md5" ] && [ "$a_md5" = "$b_md5" ]; then
    same=$((same + 1))
  elif [ -z "$diff_first" ]; then
    diff_first="$b"
  fi
done
agg1=$(cat artifacts/"$J1"/frame_*.png | md5 -q)
agg2=$(cat artifacts/"$J2"/frame_*.png | md5 -q)
if [ "$n_png" -eq "$FRAMES" ] && [ "$same" -eq "$n_png" ] && [ "$agg1" = "$agg2" ]; then
  ok "determinism: $same/$n_png PNGs identical across two renders (all-frames md5=$agg1)"
else
  bad "determinism: $same/$n_png PNGs identical (md5 $agg1 vs $agg2), first difference: $diff_first"
fi

# --- 9. path confinement: three escapes must be refused ---------------------
cat >run/escape_scene.js <<'JS'
// confinement probe: this path climbs out of the stage3 root and must be refused
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
hw.kit.texture("../stage2/assets/tex.png");
hw.renderFramePng(cv, "frame_%04d.png");
JS
cat >run/abs_scene.js <<'JS'
// confinement probe: an absolute path is not inside the stage3 root and must be refused
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
hw.kit.texture("/etc/hostname.png");
hw.renderFramePng(cv, "frame_%04d.png");
JS
cat >run/missing_scene.js <<'JS'
// missing file probe: a confined path that does not exist must be refused, not silently guessed
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
hw.kit.texture("assets/does_not_exist.png");
hw.renderFramePng(cv, "frame_%04d.png");
JS
probe_escape() { # $1 scene, $2 label, $3 grep pattern -> prints job id
  local sid jid verdict
  sid=$(create_session "$1" 64 64 1)
  jid=$(submit_session "$sid")
  "$CLIENT" wait "$jid" 120 >/dev/null 2>&1
  verdict=$(job_status "$jid")
  if printf '%s' "$verdict" | grep -q "$3"; then
    ok "$2 refused -> $(printf '%s' "$verdict" | sed -n 's/^failed :: //p' | cut -c1-92)"
  else
    bad "$2 was not refused as expected ($verdict)"
  fi
  printf '%s' "$jid"
}
P_ESC=$(probe_escape run/escape_scene.js "confinement: ../stage2/assets/tex.png" "escapes the stage3 root")
P_ABS=$(probe_escape run/abs_scene.js "confinement: /etc/hostname.png" "must be relative to the stage3 root")
P_MIS=$(probe_escape run/missing_scene.js "missing: assets/does_not_exist.png" "cannot read texture")

# --- 10. the built-in checker needs no file at all --------------------------
cat >run/checker_scene.js <<'JS'
// no file on disk: hw.kit.texture() without a path must still give a usable procedural texture
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const tex = hw.kit.texture();
const m = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: m, color: [1, 1, 1], texture: tex });
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3.2], lookAt: [0, 0, 0] });
hw.kit.light({ dir: [0.2, 0.4, 0.9], intensity: 1, ambient: 0.2 });
hw.kit.draw(cv, { mesh: m, camera: cam, rot: [0, 0.4, 0] });
const info = hw.renderFramePng(cv, "frame_%04d.png");
console.log("BUILTIN_CHECKER texture=" + tex + " ok=" + info.ok + " center=" + info.center.join(","));
JS
SID=$(create_session run/checker_scene.js 64 64 1)
J_BUILTIN=$(submit_session "$SID")
"$CLIENT" wait "$J_BUILTIN" 120 >/dev/null 2>&1
verdict=$(job_status "$J_BUILTIN")
if printf '%s' "$verdict" | grep -q '^done'; then
  builtin_line=$(python3 - "artifacts/$J_BUILTIN/result.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
print([l for l in (d.get("js_log") or []) if l.startswith("BUILTIN_CHECKER")][0])
PY
)
  ok "built-in checker (no path): $builtin_line"
else
  bad "built-in checker probe did not render: $verdict"
fi
if python3 - "artifacts/$J_BUILTIN/frame_0000.png" <<'PY'
import struct, sys, zlib
data = open(sys.argv[1], "rb").read()
i, idat = 8, b""
w = h = ct = None
while i < len(data):
    ln = struct.unpack(">I", data[i:i + 4])[0]
    typ = data[i + 4:i + 8]
    body = data[i + 8:i + 8 + ln]
    i += 12 + ln
    if typ == b"IHDR":
        w, h, bd, ct = struct.unpack(">IIBB", body[:10])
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

vals = sorted(0.299 * px(x, y)[0] + 0.587 * px(x, y)[1] + 0.114 * px(x, y)[2]
              for y in range(int(h * 0.44), int(h * 0.56))
              for x in range(int(w * 0.44), int(w * 0.56)))
spread = vals[int(0.9 * len(vals))] - vals[int(0.1 * len(vals))]
if spread > 25:
    print("  ok    built-in checker pixels: band p90-p10 = %.1f" % spread)
    sys.exit(0)
print("  FAIL  built-in checker is flat (band p90-p10 = %.1f)" % spread)
sys.exit(1)
PY
then
  :
else
  bad "built-in checker did not produce texture contrast"
fi

# --- 11. keep this unit's output under its own path -------------------------
mkdir -p artifacts/texlight
kept=0
for pair in "1:$J1" "2:$J2"; do
  idx=${pair%%:*}
  jid=${pair##*:}
  dst="artifacts/texlight/pass$idx"
  rm -rf "$dst"
  if mv "artifacts/$jid" "$dst" 2>/dev/null; then kept=$((kept + 1)); fi
done
# probe job dirs hold no frames worth keeping
for pj in "$P_ESC" "$P_ABS" "$P_MIS" "$J_BUILTIN"; do
  [ -n "$pj" ] && rm -rf "artifacts/$pj"
done
P1=artifacts/texlight/pass1
P2=artifacts/texlight/pass2
kept_frames=$(ls "$P1"/frame_*.png 2>/dev/null | wc -l | tr -d ' ')
if [ "$kept" -eq 2 ] && [ -s "$P1/anim.mp4" ] && [ -f "$P1/result.json" ] && [ "$kept_frames" -eq "$FRAMES" ]; then
  ok "kept: $P1 ($kept_frames frames + result.json + anim.mp4, $(wc -c <"$P1/anim.mp4" | tr -d ' ') bytes) and $P2"
else
  bad "kept: texlight output not preserved under artifacts/texlight ($kept/2 moved, $kept_frames/$FRAMES frames)"
fi

mp4_a=$(md5 -q "$P1/anim.mp4" 2>/dev/null)
mp4_b=$(md5 -q "$P2/anim.mp4" 2>/dev/null)
if [ -n "$mp4_a" ] && [ "$mp4_a" = "$mp4_b" ]; then
  ok "mp4 determinism: anim.mp4 md5=$mp4_a equal on pass1/pass2"
else
  bad "mp4 determinism: anim.mp4 md5 differs (pass1=$mp4_a pass2=$mp4_b)"
fi

# --- 12. verdict -----------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES asset=$(wc -c <"$ASSET" | tr -d ' ')B mp4_bytes=$(wc -c <"$P1/anim.mp4" 2>/dev/null | tr -d ' ')"
echo "   kept=$P1 md5_frame0000=$(md5 -q "$P1/frame_0000.png" 2>/dev/null) md5_frame0012=$(md5 -q "$P1/frame_0012.png" 2>/dev/null)"
if [ "$fails" -eq 0 ]; then
  echo "== TEXLIGHT SMOKE OK"
  exit 0
fi
echo "== TEXLIGHT SMOKE FAILED ($fails check(s))"
exit 1