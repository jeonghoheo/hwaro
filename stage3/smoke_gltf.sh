#!/usr/bin/env bash
# stage3 glb smoke — the "start a scene from a model file" acceptance path:
#   clean -> assets/Box.glb present -> kit-only gltf scene -> 48-frame MP4 -> ffprobe frames
#   -> pixel coverage of the model (not just background) -> engine analytic colour == readback
#   -> two renders of the same scene byte-identical (md5 per PNG) -> path confinement holds
#   -> GLTF SMOKE OK
# Scope: writes only under stage3/ (run, sessions, state, artifacts).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 1; }
export HWARO_SOCK="$ROOT/run/hwaro.sock"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/gltf_scene.js
ASSET=assets/Box.glb
W=320
H=240
FRAMES=48

fails=0
ok()   { printf '  ok    %s\n' "$1"; }
bad()  { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }
now_ms() { python3 -c 'import time;print(int(time.time()*1000))'; }

echo "== stage3 glb smoke ($ROOT)"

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
  echo "== GLTF SMOKE FAILED: build"
  exit 1
fi

# --- 1. clean slate ---------------------------------------------------------
# glTF renders are kept in their own namespace (artifacts/gltf/passN) so this script never wipes
# another smoke's job dirs and its own frames/mp4/result.json survive for inspection.
rm -rf run sessions state artifacts/gltf
mkdir -p run sessions state artifacts artifacts/gltf
ok "clean: run/ sessions/ state/ reset, artifacts/gltf rebuilt"

# --- 2. the asset is in-tree ------------------------------------------------
if [ -s "$ASSET" ]; then
  ok "asset: $ASSET ($(wc -c <"$ASSET" | tr -d ' ') bytes, see assets/README.md for provenance)"
else
  bad "asset missing: $ASSET"
  echo "== GLTF SMOKE FAILED: asset"
  exit 1
fi

# --- 3. the scene uses kit only, and it really loads the glb (source proof) --
n_tri=$(grep -c 'hw\.tri' "$SCENE")
n_reset=$(grep -c 'hw\.reset' "$SCENE")
n_gltf=$(grep -c 'hw\.kit\.gltf' "$SCENE")
n_kit_camera=$(grep -c 'hw\.kit\.camera' "$SCENE")
n_kit_draw=$(grep -c 'hw\.kit\.draw' "$SCENE")
n_kit_tween=$(grep -c 'hw\.kit\.tween' "$SCENE")
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ]; then
  ok "scene has 0 raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
else
  bad "scene still uses raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
fi
if [ "$n_gltf" -ge 1 ] && [ "$n_kit_camera" -ge 1 ] && [ "$n_kit_draw" -ge 1 ] && [ "$n_kit_tween" -ge 1 ]; then
  ok "scene loads the glb through kit (gltf=$n_gltf camera=$n_kit_camera draw=$n_kit_draw tween=$n_kit_tween)"
else
  bad "scene is missing a kit primitive (gltf=$n_gltf camera=$n_kit_camera draw=$n_kit_draw tween=$n_kit_tween)"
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
  echo "== GLTF SMOKE FAILED: daemon"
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

# --- 5. render the gltf scene twice (determinism needs two identical renders)
J1=""
J2=""
for i in 1 2; do
  SID=$(create_session "$SCENE" "$W" "$H" "$FRAMES")
  if [ -z "$SID" ]; then
    bad "create_session rejected on pass $i"
    echo "== GLTF SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== GLTF SMOKE FAILED: submit"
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
    echo "== GLTF SMOKE FAILED: render"
    exit 1
  fi
  if [ "$i" -eq 1 ]; then J1=$JID; else J2=$JID; fi
done

# --- 6. result: MP4 on disk, frame count independent -------------------------
result_line=$("$CLIENT" result "$J1")
MP4=$(printf '%s' "$result_line" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
if [ -n "$MP4" ] && [ -f "$MP4" ]; then
  ok "result: $result_line"
else
  bad "result has no mp4 file: $result_line"
  echo "== GLTF SMOKE FAILED: result"
  exit 1
fi
ff_line=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,nb_read_frames -of csv=p=0 "$MP4" 2>/dev/null)
if printf '%s' "$ff_line" | grep -q ",$FRAMES$"; then
  ok "ffprobe: $ff_line (independent frame count)"
else
  bad "ffprobe frame count mismatch: got '$ff_line' want $FRAMES"
fi

# --- 7. pixel coverage + analytic colour agreement on the model -------------
if python3 - "artifacts/$J1" "$W" "$H" "$FRAMES" <<'PY'
import json, os, struct, sys, zlib

art, want_w, want_h, want_frames = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
problems = []

def check(cond, msg):
    print(("  ok    " if cond else "  FAIL  ") + msg)
    if not cond:
        problems.append(msg)

def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    i, idat = 8, b""
    w = h = None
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

res = json.load(open(os.path.join(art, "result.json")))
check(res.get("frames") == want_frames, "result.json frames=%s" % res.get("frames"))
check(res.get("fps") == "24/1", "result.json fps=%s" % res.get("fps"))
check(os.path.getsize(res["mp4"]) == res.get("mp4_bytes") and res["mp4_bytes"] > 0,
      "mp4 bytes=%s matches file" % res.get("mp4_bytes"))

log = res.get("js_log") or []
gltf_lines = [l for l in log if l.startswith("gltf path=")]
check(len(gltf_lines) == 1, "scene reported the loaded model: %s" % gltf_lines)
if gltf_lines:
    line = gltf_lines[0]
    ok_shape = ("path=assets/Box.glb" in line) and ("bytes=1664" in line)
    check(ok_shape, "model path+bytes come from the file: %s" % line)

probes = [l for l in log if l.startswith("PIXEL t=")]
check(len(probes) == 2, "scene logged 2 pixel probes")
for line in probes:
    parts = line.split()
    t = int(parts[1].split("=")[1])
    cur = tuple(int(v) for v in parts[2].split("=")[1].split(","))
    exp = tuple(int(v) for v in parts[3].split("=")[1].split(","))
    check(cur == exp, "engine frame %d: analytic colour == readback %s" % (t, cur))

w, h, px = read_png(os.path.join(art, "frame_0000.png"))
check((w, h) == (want_w, want_h), "frame_0000 is %dx%d" % (w, h))
bg = px(0, 0)
sampled = 0
covered = 0
for y in range(0, h, 2):
    for x in range(0, w, 2):
        sampled += 1
        if px(x, y) != bg:
            covered += 1
frac = covered / float(sampled)
check(frac >= 0.03, "model covers %.1f%% of the sampled frame (background=%s)" % (100.0 * frac, bg))
c = px(w // 2, h // 2)
check(c != bg, "centre pixel is model, not background: %s" % (c,))
check(c[0] > c[1] + 20 and c[0] > c[2] + 20,
      "centre pixel is the glb baseColorFactor (red): %s" % (c,))

raise SystemExit(1 if problems else 0)
PY
then
  ok "pixel checks passed"
else
  bad "pixel checks failed"
fi

# --- 8. determinism: the same scene twice, byte-identical frames ------------
n_png=$(ls artifacts/$J1/frame_*.png 2>/dev/null | wc -l | tr -d ' ')
same=0
diff_first=""
for f in artifacts/$J1/frame_*.png; do
  b=$(basename "$f")
  a1=$(md5 -q "$f")
  a2=$(md5 -q "artifacts/$J2/$b" 2>/dev/null)
  if [ "$a1" = "$a2" ]; then
    same=$((same + 1))
  elif [ -z "$diff_first" ]; then
    diff_first="$b ($a1 != $a2)"
  fi
done
if [ "$n_png" -eq "$FRAMES" ] && [ "$same" -eq "$n_png" ]; then
  ok "determinism: $same/$n_png PNGs identical across two renders (frame_0000 md5=$(md5 -q artifacts/$J1/frame_0000.png))"
else
  bad "determinism: $same/$n_png PNGs identical, first difference: ${diff_first:-none}"
fi

# --- 9. path confinement: a glb outside the stage3 root is refused ----------
cat >run/escape_scene.js <<'JS'
// confinement probe: this path reaches outside the stage3 root and must be refused
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
hw.kit.gltf("../stage2/assets/Box.glb");
hw.renderFramePng(cv, "frame_%04d.png");
JS
SID=$(create_session run/escape_scene.js 64 64 1)
JID=$(submit_session "$SID")
escape_line=$("$CLIENT" wait "$JID" 120)
verdict=$(job_status "$JID")
if printf '%s' "$verdict" | grep -q '^failed :: .*escapes stage3 root'; then
  ok "confinement: ../stage2/assets/Box.glb refused -> $(printf '%s' "$verdict" | sed -n 's/^failed :: //p' | cut -c1-90)"
else
  bad "confinement: escape path was not refused as expected ($escape_line / $verdict)"
fi

# --- 10. keep the glTF output under its own path ----------------------------
mkdir -p artifacts/gltf
kept=0
for pair in "1:$J1" "2:$J2"; do
  idx=${pair%%:*}
  jid=${pair##*:}
  dst="artifacts/gltf/pass$idx"
  rm -rf "$dst"
  if mv "artifacts/$jid" "$dst" 2>/dev/null; then kept=$((kept + 1)); fi
done
# the confinement probe's job dir holds no frames: drop it so the record is only the renders
rm -rf artifacts/j3
P1=artifacts/gltf/pass1
P2=artifacts/gltf/pass2
kept_frames=$(ls "$P1"/frame_*.png 2>/dev/null | wc -l | tr -d ' ')
if [ "$kept" -eq 2 ] && [ -s "$P1/anim.mp4" ] && [ -f "$P1/result.json" ] && [ "$kept_frames" -eq "$FRAMES" ]; then
  ok "kept: $P1 ($kept_frames frames + result.json + anim.mp4, $(wc -c <"$P1/anim.mp4" | tr -d ' ') bytes) and $P2"
else
  bad "kept: glTF output not preserved under artifacts/gltf ($kept/2 moved, $kept_frames/$FRAMES frames)"
fi

# --- 10b. mp4 determinism: the same scene twice must encode to the same bytes -----
mp4_a=$(md5 -q "$P1/anim.mp4" 2>/dev/null); mp4_b=$(md5 -q "$P2/anim.mp4" 2>/dev/null)
[ -n "$mp4_a" ] && [ "$mp4_a" = "$mp4_b" ] && ok "mp4 determinism: anim.mp4 md5=$mp4_a equal on pass1/pass2" || bad "mp4 determinism: anim.mp4 md5 differs (pass1=$mp4_a pass2=$mp4_b)"

# --- 11. verdict ------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES asset=$(wc -c <"$ASSET" | tr -d ' ')B mp4_bytes=$(wc -c <"$P1/anim.mp4" 2>/dev/null | tr -d ' ')"
echo "   kept=$P1 md5_frame0000=$(md5 -q "$P1/frame_0000.png" 2>/dev/null)"
if [ "$fails" -eq 0 ]; then
  echo "== GLTF SMOKE OK"
  exit 0
fi
echo "== GLTF SMOKE FAILED ($fails check(s))"
exit 1