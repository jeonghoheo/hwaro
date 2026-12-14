#!/usr/bin/env bash
# stage3 postFX smoke — the primitives + postFX acceptance path in one run:
#   daemon up -> postfx scene (kit only: geometry built in JS from hw.kit.primitives, grading from
#   hw.kit.postFX) -> two 120-frame MP4s with the same seed -> independent pixel verification of the
#   grading -> frame md5 determinism -> POSTFX SMOKE OK
# Scope: this smoke uses its own daemon root under artifacts/postfx, so it only ever resets
# artifacts/postfx. It never removes artifacts/j* (kit smoke) or artifacts/gltf (glb smoke).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 1; }
SOCK="$ROOT/run/postfx.sock"
export HWARO_SOCK="$SOCK"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/postfx_scene.js
W=320
H=240
FRAMES=120
STAGE=artifacts/postfx

fails=0
ok()   { printf '  ok    %s\n' "$1"; }
bad()  { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }
now_ms() { python3 -c 'import time;print(int(time.time()*1000))'; }

echo "== stage3 postfx smoke ($ROOT)"

mkdir -p run "$STAGE"

# --- 0. build ---------------------------------------------------------------
t_build0=$(now_ms)
cargo build --release --bins --examples >run/postfx_build.log 2>&1
build_rc=$?
build_ms=$(( $(now_ms) - t_build0 ))
if [ $build_rc -eq 0 ] && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples (${build_ms}ms)"
else
  bad "build failed (see run/postfx_build.log)"
  echo "== POSTFX SMOKE FAILED: build"
  exit 1
fi

# --- 1. clean slate: this smoke's own directory only -------------------------
rm -rf "$STAGE"
mkdir -p "$STAGE"
ok "clean: $STAGE reset (artifacts/j* and artifacts/gltf untouched)"

# --- 2. the scene is kit only, and uses the two new kit surfaces ------------
n_tri=$(grep -c 'hw\.tri' "$SCENE")
n_reset=$(grep -c 'hw\.reset' "$SCENE")
n_prim=$(grep -c 'hw\.kit\.primitives' "$SCENE")
n_fx=$(grep -c 'hw\.kit\.postFX' "$SCENE")
n_camera=$(grep -c 'hw\.kit\.camera' "$SCENE")
n_mesh=$(grep -c 'hw\.kit\.mesh' "$SCENE")
n_material=$(grep -c 'hw\.kit\.material' "$SCENE")
n_tween=$(grep -c 'hw\.kit\.tween' "$SCENE")
n_draw=$(grep -c 'hw\.kit\.draw' "$SCENE")
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ]; then
  ok "scene has 0 raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
else
  bad "scene still uses raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
fi
if [ "$n_prim" -ge 1 ] && [ "$n_fx" -ge 1 ] && [ "$n_camera" -ge 1 ] && [ "$n_mesh" -ge 1 ] && [ "$n_material" -ge 1 ] && [ "$n_tween" -ge 1 ] && [ "$n_draw" -ge 1 ]; then
  ok "scene builds everything from kit (primitives=$n_prim postFX=$n_fx camera=$n_camera mesh=$n_mesh material=$n_material tween=$n_tween draw=$n_draw)"
else
  bad "scene is missing a kit surface (primitives=$n_prim postFX=$n_fx camera=$n_camera mesh=$n_mesh material=$n_material tween=$n_tween draw=$n_draw)"
fi

# --- 3. daemon up, isolated root (its own sessions/state/artifacts) ----------
"$BIN" daemon --root "$STAGE/root" --sock "$SOCK" >run/postfx_daemon.log 2>&1 &
DPID=$!
cleanup() { kill "$DPID" 2>/dev/null; wait "$DPID" 2>/dev/null; rm -f "$SOCK"; }
trap cleanup EXIT
ready=0
for _ in $(seq 1 200); do
  if "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then ready=1; break; fi
  sleep 0.1
done
if [ "$ready" -eq 1 ]; then
  ok "daemon ready on $SOCK (pid=$DPID, root=$STAGE/root)"
else
  bad "daemon never answered ping (see run/postfx_daemon.log)"
  echo "== POSTFX SMOKE FAILED: daemon"
  exit 1
fi

# --- 4. one full run: session -> submit -> wait -> result -------------------
run_once() {
  local label="$1" sid jid line mp4
  python3 - "$SCENE" "$W" "$H" "$FRAMES" >run/postfx_create.json <<'PY'
import json, sys
script, w, h, frames = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
print(json.dumps({
    "op": "create_session",
    "script": open(script).read(),
    "seed": 20260101,
    "params": {"width": w, "height": h, "frames": frames, "fps": 24},
}))
PY
  sid=$("$CLIENT" send "$(cat run/postfx_create.json)" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("session_id",""))' 2>/dev/null)
  if [ -z "$sid" ]; then
    bad "$label: create_session rejected"
    return 1
  fi
  jid=$("$CLIENT" send "{\"op\":\"submit\",\"session_id\":\"$sid\"}" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("job_id",""))' 2>/dev/null)
  if [ -z "$jid" ]; then
    bad "$label: submit rejected"
    return 1
  fi
  line=$("$CLIENT" wait "$jid" 600)
  if ! printf '%s' "$line" | grep -q 'status=done'; then
    bad "$label: render did not finish done: $line"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -8 run/postfx_daemon.log)"
    return 1
  fi
  printf '%s' "$line" >"$STAGE/$label.wait.txt"
  mp4=$("$CLIENT" result "$jid" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
  if [ -z "$mp4" ] || [ ! -f "$mp4" ]; then
    bad "$label: result has no mp4"
    return 1
  fi
  printf '%s' "$jid" >"$STAGE/$label.job.txt"
  printf '%s' "$mp4" >"$STAGE/$label.mp4.txt"
  ok "$label: job $jid done -> $mp4"
  return 0
}

t_render0=$(now_ms)
run_once run1 || { echo "== POSTFX SMOKE FAILED: run1"; exit 1; }
run_once run2 || { echo "== POSTFX SMOKE FAILED: run2"; exit 1; }
render_wall_ms=$(( $(now_ms) - t_render0 ))

JID1=$(cat "$STAGE/run1.job.txt")
MP41=$(cat "$STAGE/run1.mp4.txt")
MP42=$(cat "$STAGE/run2.mp4.txt")
FRAMES1="$STAGE/root/artifacts/$JID1"

# --- 5. independent frame count --------------------------------------------
ff1=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,nb_read_frames -of csv=p=0 "$MP41" 2>/dev/null)
ff2=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=codec_name,nb_read_frames -of csv=p=0 "$MP42" 2>/dev/null)
if printf '%s' "$ff1" | grep -q ",$FRAMES$" && printf '%s' "$ff2" | grep -q ",$FRAMES$"; then
  ok "ffprobe: $ff1 and $ff2 (independent frame count)"
else
  bad "ffprobe frame count mismatch: run1='$ff1' run2='$ff2' want $FRAMES"
fi

md41=$(md5 -q "$MP41" 2>/dev/null)
md42=$(md5 -q "$MP42" 2>/dev/null)
if [ -n "$md41" ] && [ "$md41" = "$md42" ]; then
  ok "determinism: mp4 md5 $md41 identical across both runs"
else
  bad "determinism: mp4 md5 differ (run1=$md41 run2=$md42) — the frame md5 check below says where"
fi

# --- 6. pixel verification (decoded PNGs from disk) -------------------------
python3 - "$FRAMES1/result.json" "$FRAMES1" "$STAGE/root/artifacts/$(cat "$STAGE/run2.job.txt")" <<'PY'
import json, struct, sys, zlib, os, glob, hashlib

res1, frames1, frames2 = sys.argv[1], sys.argv[2], sys.argv[3]
res = json.load(open(res1))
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
    def patch(x, y, k):
        acc = [0, 0, 0]
        for yy in range(y, y + k):
            for xx in range(x, x + k):
                p = px(xx, yy)
                for i in range(3):
                    acc[i] += p[i]
        return tuple(v // (k * k) for v in acc)
    return w, h, px, patch

W, H, px0, patch0 = read_png(os.path.join(frames1, "frame_0000.png"))
W2, H2, pxl, patchl = read_png(os.path.join(frames1, "frame_0119.png"))

CLEAR = (round(0.12 * 255), round(0.16 * 255), round(0.22 * 255))

def close(a, b, tol):
    return all(abs(int(x) - int(y)) <= tol for x, y in zip(a, b))

def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def spread(c):
    return max(c) - min(c)

check(res.get("frames") == 120, "result.json frames=%s" % res.get("frames"))
check(W == 320 and H == 240, "frame size %dx%d" % (W, H))

# --- frame 0: neutral grading must be the untouched scene (identity = single-pass path)
corner0 = patch0(1, 1, 3)
check(close(corner0, CLEAR, 2), "t=0 corner %s == canvas clear %s (neutral grading, no-op path)" % (corner0, CLEAR))
c0 = patch0(W // 2 - 3, H // 2 - 3, 6)
check(spread(c0) >= 20, "t=0 centre %s is coloured (channel spread %d)" % (c0, spread(c0)))

# --- last frame: saturation 0 -> grey, brightness/contrast -> brighter, vignette -> dark corners
cl = patchl(W // 2 - 3, H // 2 - 3, 6)
cornerl = patchl(1, 1, 3)
topmid = patchl(W // 2 - 3, 1, 6)
check(spread(cl) <= 4, "t=119 centre %s is grey (spread %d <= 4, saturation 0)" % (cl, spread(cl)))
check(cornerl[0] + cornerl[1] + cornerl[2] < 0.45 * (corner0[0] + corner0[1] + corner0[2]),
      "vignette: corner %s -> %s (sum ratio %.2f < 0.45)" %
      (corner0, cornerl, (cornerl[0] + cornerl[1] + cornerl[2]) / max(1.0, (corner0[0] + corner0[1] + corner0[2]))))
check(lum(cornerl) < 0.6 * lum(topmid),
      "vignette is radial: corner lum %.1f < 0.6 * top-centre lum %.1f" % (lum(cornerl), lum(topmid)))
check(lum(cl) > 1.15 * lum(c0), "brightness: centre lum %.1f > 1.15 * %.1f" % (lum(cl), lum(c0)))

# --- determinism: same script + same seed -> same pixels, same mp4
def digests(dirpath):
    return [hashlib.md5(open(p, "rb").read()).hexdigest() for p in sorted(glob.glob(os.path.join(dirpath, "frame_*.png")))]

a = digests(frames1)
b = digests(frames2)
check(len(a) == 120 and len(b) == 120, "frame counts run1=%d run2=%d" % (len(a), len(b)))
check(a == b, "determinism: 120/120 frame md5 identical (first %s last %s)" % (a[0][:12], a[-1][:12]))

print()
print("PIXEL CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
pixel_rc=$?
if [ $pixel_rc -ne 0 ]; then
  bad "pixel verification failed"
fi

# --- 7. summary -------------------------------------------------------------
cleanup
trap - EXIT
bytes=$(stat -f%z "$MP41" 2>/dev/null || echo 0)
echo
echo "-- measurements"
echo "   build_ms=$build_ms render_wall_ms=$render_wall_ms mp4_bytes=$bytes md5=$md41"
echo "   mp4=$MP41"
echo "   frames=$FRAMES1"
echo "   root=$STAGE/root (this smoke's own daemon root)"
if [ $fails -eq 0 ]; then
  echo "POSTFX SMOKE OK"
  exit 0
fi
echo "POSTFX SMOKE FAILED: $fails check(s)"
exit 1
