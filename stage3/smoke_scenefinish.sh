#!/usr/bin/env bash
# stage3 scenefinish smoke — the Stage 5 acceptance path, unit by unit.
#
#   unit S5-A (specular highlight): frames 0..3
#     clean -> build -> own daemon root/socket (run/scenefinish, run/scenefinish.sock) -> the same
#     scene rendered twice (two jobs, one seed) -> every PNG md5 equal across the two renders ->
#     frames kept under artifacts/scenefinish/ -> decoded pixels:
#       (1) t0 (material default) and t1 (specular: 0) are md5-identical: the opt-in really is opt-in
#       (2) t2 (specular: 0.8) peak luminance rises well above the t0 peak
#       (3) a dark surface patch far from the highlight does not move (no global lift)
#       (4) t3 (same specular, light moved) puts the peak somewhere else and drops the old peak
#       (5) a session asking for specular: -1 / shininess: 0 is rejected by the host
#       (6) the host log holds exactly 4 "SCENEFINISH t=" lines and no TEXTURE upload (there is none)
#
#   unit S5-B (HDR finish: exposure / tonemap / bloom): frames 4..12
#     (a) no postFX vs postFX(cv, {}) are md5-identical (the legacy gate really is the old path)
#     (b) exposure 1 vs 2 scales a 0.4 face linearly (102 -> 204, from the formula, not a constant)
#     (c) reinhard on a 4.0 face compresses to 4/5 (204) while tonemap none clips (255)
#     (d) aces on the same 4.0 face lands on the Narkowicz fit (248), distinct from reinhard
#     (e) bloom lifts the dark pixels just outside the emitter silhouette, far corner stays clear
#     (f) the host log carries POSTFX_HDR with format/tonemap/exposure/bloom/threshold, once per
#         settings change (not per frame), plus an explicit bloom self-check waiver line
#     (g) tonemap: "foo" and bloom: 5 are refused by the host
#
#   unit S5-C (directional shadows: 1024x1024 Depth32Float map + 3x3 PCF): frames 13..19
#     (a) the scene log's own numbers (dir/ambient/intensity/color/base/shadow/strength) drive every
#         expectation below: d = dot((0,1,0), normalize(dir)), k_lit = ambient+(1-ambient)*d*intensity,
#         k_sh(s) = ambient+(1-ambient)*d*intensity*(1-s), pixel = round(255*base*color*k)
#     (b) the shadow interior of t=14 (strength 1) lands on k_sh(1) = ambient, and the lit floor
#         beside it is unchanged from t=13 (no acne / no global darkening)
#     (c) t=15 (strength 0.5) lands on k_sh(0.5) and is distinct from both full and off
#     (d) t=16 (light moved) moves the mask (centroid shift + pixels lit/shadowed only in one config)
#     (e) t=17 (shadow:false) is md5-identical to t=13, t=18 (light state round trip) to t=14
#     (f) the host log carries SHADOW map=1024x1024 format=Depth32Float bytes=4194304 strength/bias
#         once per settings change, SHADOW_WAIVER once, and the shadow map is charged to the texture
#         budget exactly once (texture_bytes = canvas + hdr + bloom + shadow, all from this frame)
#     (g) shadow strengths/bias outside their ranges (1.5, -0.1) are refused by the host
#     (h) t=19 (specular + shadow + HDR + bloom) renders and still carries the shadow

# Later units append their own frames + checks behind the marked sections; the existing frame
# indices keep their meaning and this unit's checks stay as they are. (The only S5-A edits are the
# two whole-render count checks: result.json frames and the SCENEFINISH line count now follow
# FRAMES and the S5-A unit filter, because later units add frames behind these.)
# Scope: writes only run/scenefinish* and artifacts/scenefinish. Other smokes' artifacts are never
# read or removed; the daemon is stopped with the shutdown op.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/scenefinish_scene.js
DRUN=run/scenefinish
SOCK="$ROOT/run/scenefinish.sock"
DLOG=run/scenefinish_daemon.log
OUT=artifacts/scenefinish
W=320
H=240
FRAMES=20
SEED=20260101

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 scenefinish smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/scenefinish_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/scenefinish_build.log)"
  echo "== SCENEFINISH SMOKE FAILED: build"
  exit 1
fi

# --- 1. own namespace only --------------------------------------------------
rm -rf "$OUT"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT rebuilt (other artifacts untouched)"

# --- 2. daemon on its own root + socket -------------------------------------
export HWARO_SOCK="$SOCK"
"$BIN" daemon --root "$DRUN" --sock "$SOCK" >"$DLOG" 2>&1 &
DPID=$!
cleanup() {
  if [ -n "${DPID:-}" ] && kill -0 "$DPID" 2>/dev/null; then
    "$CLIENT" send '{"op":"shutdown"}' >/dev/null 2>&1 || true
    for _ in $(seq 1 50); do kill -0 "$DPID" 2>/dev/null || break; sleep 0.1; done
    kill "$DPID" 2>/dev/null || true
    wait "$DPID" 2>/dev/null || true
  fi
  rm -f "$SOCK"
}
trap cleanup EXIT
ready=0
for _ in $(seq 1 200); do
  if "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then ready=1; break; fi
  kill -0 "$DPID" 2>/dev/null || break
  sleep 0.1
done
if [ "$ready" -ne 1 ]; then
  bad "daemon never answered ping (see $DLOG)"
  tail -5 "$DLOG" || true
  echo "== SCENEFINISH SMOKE FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

create_session() { # $1 script path, $2 w, $3 h, $4 frames -> session id
  local req
  req=$(python3 - "$1" "$2" "$3" "$4" "$SEED" <<'PY'
import json, sys
print(json.dumps({
    "op": "create_session",
    "script": open(sys.argv[1]).read(),
    "seed": int(sys.argv[5]),
    "params": {"width": int(sys.argv[2]), "height": int(sys.argv[3]),
               "frames": int(sys.argv[4]), "fps": 24},
}))
PY
)
  "$CLIENT" send "$req" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("session_id",""))' 2>/dev/null
}

submit_session() { # $1 session -> job id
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

# --- 3. the same scene twice: determinism needs two identical renders -------
J1=""
J2=""
for i in 1 2; do
  SID=$(create_session "$SCENE" "$W" "$H" "$FRAMES")
  if [ -z "$SID" ]; then
    bad "create_session rejected on pass $i"
    echo "== SCENEFINISH SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== SCENEFINISH SMOKE FAILED: submit"
    exit 1
  fi
  WAIT=$("$CLIENT" wait "$JID" 600)
  if printf '%s' "$WAIT" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done: $WAIT"
  else
    bad "pass $i render did not finish done: $WAIT (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -8 "$DLOG")"
    echo "== SCENEFINISH SMOKE FAILED: render"
    exit 1
  fi
  if [ "$i" -eq 1 ]; then J1=$JID; else J2=$JID; fi
done

result_line=$("$CLIENT" result "$J1")
MP4=$(printf '%s' "$result_line" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
if [ -n "$MP4" ] && [ -s "$MP4" ]; then
  ok "result: mp4=$MP4 ($(wc -c <"$MP4" | tr -d ' ') bytes)"
else
  bad "no mp4 on disk for job $J1"
fi
ff_line=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$MP4" 2>/dev/null || true)
if [ "$(printf '%s' "$ff_line" | tr -d ' ')" = "$FRAMES" ]; then
  ok "ffprobe: $ff_line frames"
else
  bad "ffprobe frame count mismatch: got '$ff_line' want $FRAMES"
fi

# --- 4. keep this unit's frames + result and prove the rerun is identical ---
cp "$DRUN/artifacts/$J1"/frame_*.png "$OUT"/
cp "$DRUN/artifacts/$J1"/result.json "$OUT"/
n_png=0
same=0
for f in "$DRUN/artifacts/$J1"/frame_*.png; do
  b=$(basename "$f")
  n_png=$((n_png + 1))
  if [ "$(md5 -q "$DRUN/artifacts/$J1/$b")" = "$(md5 -q "$DRUN/artifacts/$J2/$b" 2>/dev/null)" ]; then
    same=$((same + 1))
  fi
done
if [ "$n_png" -eq "$FRAMES" ] && [ "$same" -eq "$n_png" ]; then
  ok "determinism: $same/$n_png PNGs identical across two renders (frames kept in $OUT)"
else
  bad "determinism: $same/$n_png PNGs identical across two renders"
fi

# ---------------------------------------------------------------------------------------------
# 5. S5-A pixel checks (frames 0..3)
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY'
import hashlib, json, os, struct, sys, zlib

art, want_w, want_h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
want_frames = int(sys.argv[4])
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

def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()

def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]

def mean(v):
    return sum(v) / len(v)

paths = [os.path.join(art, "frame_%04d.png" % t) for t in range(4)]
frames = []
for p in paths:
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    frames.append(px)
res = json.load(open(os.path.join(art, "result.json")))
check(res.get("frames") == want_frames,
      "result.json frames=%s (want %d: S5-A 4 + S5-B 9 + S5-C 7)" % (res.get("frames"), want_frames))

def peak(px):
    best = (-1.0, 0, 0)
    for y in range(want_h):
        for x in range(want_w):
            l = lum(px(x, y))
            if l > best[0]:
                best = (l, x, y)
    return best

peaks = [peak(px) for px in frames]
for t, (l, x, y) in enumerate(peaks):
    print("   t=%d peak lum=%.1f at (%d,%d)" % (t, l, x, y))

# (1) default material vs specular: 0 explicit -> byte identical
m0, m1 = md5(paths[0]), md5(paths[1])
check(m0 == m1, "t=0 (material default) == t=1 (specular: 0) md5 %s" % m0)

# (2) the highlight really lights up: t2 peak well above the t0 peak
check(peaks[2][0] >= peaks[0][0] + 60.0,
      "t=2 specular 0.8 peak %.1f > t=0 peak %.1f + 60" % (peaks[2][0], peaks[0][0]))
check(peaks[2][0] < 254.0,
      "t=2 peak %.1f is not a clipped plateau (specular 0.8 stays under 1.0)" % peaks[2][0])

# (3) a dark patch on the lower right of the sphere (far from the up-left highlight) stays put
dx0, dx1 = int(want_w * 0.575), int(want_w * 0.625)   # x 184..200
dy0, dy1 = int(want_h * 0.667), int(want_h * 0.733)   # y 160..176
def patch(px):
    return [lum(px(x, y)) for y in range(dy0, dy1) for x in range(dx0, dx1)]
d0, d2 = patch(frames[0]), patch(frames[2])
worst = max(abs(a - b) for a, b in zip(d0, d2))
print("   dark patch mean lum t0=%.2f t2=%.2f (largest per-pixel delta %.2f)"
      % (mean(d0), mean(d2), worst))
check(mean(d0) < 60.0, "the sampled patch really is a dark surface in t=0: mean lum %.1f < 60" % mean(d0))
check(abs(mean(d2) - mean(d0)) <= 1.0 and worst <= 3.0,
      "specular does not lift the dark side: delta mean %.2f, per-pixel max %.2f"
      % (mean(d2) - mean(d0), worst))

# (4) moving the light moves the highlight: new peak elsewhere, old peak down
l2, x2, y2 = peaks[2]
l3, x3, y3 = peaks[3]
at_old = lum(frames[3](x2, y2))
print("   t=3 peak lum=%.1f at (%d,%d); t=2's peak pixel is %.1f there (%.1f -> %.1f)"
      % (l3, x3, y3, at_old, l2, at_old))
check(abs(x3 - x2) >= 8 or abs(y3 - y2) >= 8,
      "t=3 highlight moves: (%d,%d) -> (%d,%d)" % (x2, y2, x3, y3))
check(at_old <= l2 - 60.0,
      "t=3 darkens t=2's peak pixel: %.1f -> %.1f (>= 60 lower)" % (l2, at_old))

# (6) host log: one SCENEFINISH line per frame, and no texture upload in this unit
log = res.get("js_log") or []
sf = [l for l in log if l.startswith("SCENEFINISH t=") and " unit=S5-A " in l]
check(len(sf) == 4, "host logged 4 SCENEFINISH unit=S5-A lines: %s" % [l.split()[1] for l in sf])
for t in range(4):
    check(any(l.startswith("SCENEFINISH t=%d " % t) for l in sf), "host logged t=%d" % t)
tex = [l for l in log if l.startswith("TEXTURE ")]
check(not tex, "S5-A uploads no texture (TEXTURE lines: %d)" % len(tex))

print()
print("SCENEFINISH PIXEL CHECK S5-A %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "S5-A pixel checks"
else
  bad "S5-A pixel checks failed"
fi

# ---------------------------------------------------------------------------------------------
# 6. S5-A negative: a bad specular/shininess must fail the job, not fall back to a default
# ---------------------------------------------------------------------------------------------
cat >run/scenefinish_bad_specular.js <<'JS'
// negative probe: specular below the 0..=4 range must be refused by hw.kit.material
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const m = hw.kit.mesh({ geom: hw.kit.primitives.sphere(0.5, 8) });
hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });
hw.kit.material({ mesh: m, color: [1, 1, 1], specular: -1 });
hw.kit.draw(cv, { mesh: m });
hw.renderFramePng(cv, "frame_%04d.png");
JS
cat >run/scenefinish_bad_shininess.js <<'JS'
// negative probe: shininess below the 1..=256 range must be refused by hw.kit.material
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const m = hw.kit.mesh({ geom: hw.kit.primitives.sphere(0.5, 8) });
hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });
hw.kit.material({ mesh: m, color: [1, 1, 1], shininess: 0 });
hw.kit.draw(cv, { mesh: m });
hw.renderFramePng(cv, "frame_%04d.png");
JS
probe_reject() { # $1 script, $2 label, $3 grep pattern
  local sid jid verdict
  sid=$(create_session "$1" 64 64 1)
  if [ -z "$sid" ]; then bad "$2: create_session rejected outright"; return 1; fi
  jid=$(submit_session "$sid")
  "$CLIENT" wait "$jid" 120 >/dev/null 2>&1 || true
  verdict=$(job_status "$jid")
  if printf '%s' "$verdict" | grep -q "$3"; then
    ok "$2 refused -> $(printf '%s' "$verdict" | sed -n 's/^failed :: //p' | cut -c1-96)"
  else
    bad "$2 was not refused as expected ($verdict)"
  fi
}
probe_reject run/scenefinish_bad_specular.js "S5-A specular: -1" "kit.material specular must be within 0..4"
probe_reject run/scenefinish_bad_shininess.js "S5-A shininess: 0" "kit.material shininess must be within 1..256"

# ---------------------------------------------------------------------------------------------
# 7. S5-B: HDR finish (frames 4..12) — the data path only; the scene already threw if info.ok was
#    false. Every expected value below is computed from the formula and the scene parameters, so a
#    changed constant in the scene shows up here instead of silently matching a hard-coded 204.
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" <<'PY'
import hashlib, json, os, struct, sys, zlib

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

def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()

def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]

frames = {}
for t in range(13):
    p = os.path.join(art, "frame_%04d.png" % t)
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    frames[t] = px
cx, cy = want_w // 2, want_h // 2
res = json.load(open(os.path.join(art, "result.json")))

# (a) the legacy gate: not calling postFX at all and calling it with the prelude defaults are the
# same 8-bit frame, byte for byte.
m4, m5 = md5(os.path.join(art, "frame_0004.png")), md5(os.path.join(art, "frame_0005.png"))
check(m4 == m5, "t=4 (no postFX) == t=5 (postFX(cv, {})) md5 %s" % m4)

# (b) exposure: the box front face is base 0.4 * light k 1.0 = 0.4, so 8-bit = 255*0.4*exposure
grey = 0.4
want_b1 = 255.0 * min(1.0, grey * 1.0)
want_b2 = 255.0 * min(1.0, grey * 2.0)
c6, c7 = frames[6](cx, cy), frames[7](cx, cy)
print("   exposure: base %.2f -> want t6=%.0f t7=%.0f, got t6=%d t7=%d" % (grey, want_b1, want_b2, c6[0], c7[0]))
check(all(abs(c6[i] - want_b1) <= 4 for i in range(3)),
      "t=6 exposure 1: %s ~ 255*%.2f = %.0f" % (c6, grey, want_b1))
check(all(abs(c7[i] - want_b2) <= 4 for i in range(3)),
      "t=7 exposure 2: %s ~ 255*%.2f = %.0f" % (c7, grey * 2, want_b2))
check(abs(c7[0] - 2.0 * c6[0]) <= 4,
      "exposure is linear: 2 * %d = %d vs %d" % (c6[0], 2 * c6[0], c7[0]))

# (c)(d) tonemapping: the same 4.0 face through none / reinhard / aces
bright = 4.0
want_lin = 255.0 * min(1.0, bright)
want_re = 255.0 * min(1.0, bright / (1.0 + bright))
x = bright
want_ac = 255.0 * min(1.0, (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))
c8, c9, c10 = frames[8](cx, cy), frames[9](cx, cy), frames[10](cx, cy)
print("   tonemap: c=%.1f -> none=%.1f reinhard=%.1f aces=%.1f | got tonemap none t9=%d reinhard t8=%d aces t10=%d"
      % (bright, want_lin, want_re, want_ac, c9[0], c8[0], c10[0]))
check(all(abs(c8[i] - want_re) <= 4 for i in range(3)),
      "t=8 reinhard: %s ~ 255*c/(1+c) = %.0f" % (c8, want_re))
check(c9[0] >= 254, "t=9 tonemap none clips the 4.0 face to %d (255)" % c9[0])
check(c9[0] - c8[0] >= 40, "reinhard really compresses: %d -> %d (>= 40 lower)" % (c9[0], c8[0]))
check(all(abs(c10[i] - want_ac) <= 4 for i in range(3)),
      "t=10 aces: %s ~ ACES(4.0) = %.0f" % (c10, want_ac))
check(abs(c10[0] - c8[0]) >= 20,
      "aces %d is distinct from reinhard %d (>= 20 apart)" % (c10[0], c8[0]))

# (e) bloom: the emitter is base 1 + emissive 1 = rgb 2.0 on a dark clear; bloom adds a halo just
# outside the silhouette but must leave the far corner at the clear colour.
emit = 2.0
inside_want = 255.0 * min(1.0, emit / (1.0 + emit))
p11, p12 = frames[11], frames[12]
print("   bloom: emitter rgb %.1f -> reinhard %.0f, got centre t11=%d t12=%d"
      % (emit, inside_want, p11(cx, cy)[0], p12(cx, cy)[0]))
check(abs(p11(cx, cy)[0] - inside_want) <= 4,
      "t=11 bloom 0 centre %s ~ %.0f" % (p11(cx, cy), inside_want))
row = [lum(p11(x, cy)) for x in range(want_w)]
xs = [x for x in range(want_w) if row[x] > 60.0]
check(len(xs) > 20, "emitter silhouette on the centre row: x %d..%d" % (min(xs), max(xs)) if xs else "no emitter found")
left, right = (min(xs), max(xs)) if xs else (cx, cx)
print("   bloom halo (centre row, outside the silhouette):")
gains = []
for d in (1, 2, 3, 4, 5, 6, 8):
    a0 = lum(p11(left - d, cy)) if left - d >= 0 else 0.0
    a1 = lum(p12(left - d, cy)) if left - d >= 0 else 0.0
    b0 = lum(p11(right + d, cy)) if right + d < want_w else 0.0
    b1 = lum(p12(right + d, cy)) if right + d < want_w else 0.0
    gains.append((d, a0, a1, b0, b1))
    print("     d=%d  left %.1f -> %.1f   right %.1f -> %.1f" % (d, a0, a1, b0, b1))
d3 = [g for g in gains if g[0] == 3][0]
check(d3[2] - d3[1] >= 20.0 and d3[4] - d3[3] >= 20.0,
      "bloom lifts the dark pixels 3px outside the silhouette: left %.1f -> %.1f, right %.1f -> %.1f"
      % (d3[1], d3[2], d3[3], d3[4]))
check(lum(p11(left - 3, cy)) < 60.0,
      "those neighbours are dark without bloom: %.1f < 60" % lum(p11(left - 3, cy)))
corner0, corner1 = p11(4, 4), p12(4, 4)
dmax = max(abs(a - b) for a, b in zip(corner0, corner1))
print("   corner (4,4): bloom 0 %s -> bloom 1 %s" % (corner0, corner1))
check(dmax <= 1 and lum(corner1) < 20.0,
      "the far corner stays at the clear colour: delta %d, lum %.1f < 20" % (dmax, lum(corner1)))
check(lum(p12(cx, cy)) > lum(p12(left - 3, cy)),
      "the halo is local: object %.1f > neighbour %.1f" % (lum(p12(cx, cy)), lum(p12(left - 3, cy))))

# (f) host log: one POSTFX_HDR line per settings change (5: exposure 2, reinhard, aces, the bloom-0
# frame's reinhard, bloom 1), never one per frame, plus the explicit bloom waiver.
log = res.get("js_log") or []
hdr = [l for l in log if l.startswith("POSTFX_HDR ")]
waiv = [l for l in log if l.startswith("POSTFX_HDR_WAIVER ")]
for l in hdr:
    print("   log: " + l)
check(len(hdr) == 5, "host logged 5 POSTFX_HDR lines (one per settings change): %d" % len(hdr))
check(all("format=Rgba16Float" in l for l in hdr), "every POSTFX_HDR line names format=Rgba16Float")
for need in ("tonemap=reinhard", "tonemap=aces", "exposure=2", "bloom=1", "threshold=1"):
    check(any(need in l for l in hdr), "host logged %s" % need)
check(len(waiv) == 1, "host logged the bloom self-check waiver exactly once: %d" % len(waiv))
check(any("bloom=" in l for l in waiv), "the waiver line names the bloom setting")

sfb = [l for l in log if l.startswith("SCENEFINISH t=") and " unit=S5-B " in l]
check(len(sfb) == 9, "host logged 9 SCENEFINISH unit=S5-B lines: %d" % len(sfb))
for t in range(4, 13):
    check(any(l.startswith("SCENEFINISH t=%d " % t) for l in sfb), "host logged S5-B t=%d" % t)

print()
print("SCENEFINISH PIXEL CHECK S5-B %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "S5-B pixel checks"
else
  bad "S5-B pixel checks failed"
fi

# ---------------------------------------------------------------------------------------------
# 7b. S5-B negative: a bad tonemap / out-of-range bloom must fail the job, not fall back
# ---------------------------------------------------------------------------------------------
cat >run/scenefinish_bad_tonemap.js <<'JS'
// negative probe: an unknown tonemap operator must be refused by hw.kit.postFX
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
hw.kit.postFX(cv, { tonemap: "foo" });
hw.renderFramePng(cv, "frame_%04d.png");
JS
cat >run/scenefinish_bad_bloom.js <<'JS'
// negative probe: bloom above the 0..=4 range must be refused by hw.kit.postFX
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
hw.kit.postFX(cv, { bloom: 5 });
hw.renderFramePng(cv, "frame_%04d.png");
JS
probe_reject run/scenefinish_bad_tonemap.js 'S5-B tonemap: "foo"' "postFX tonemap must be one of"
probe_reject run/scenefinish_bad_bloom.js "S5-B bloom: 5" "postFX bloom must be within 0..4"


# ---------------------------------------------------------------------------------------------
# 8. S5-C: directional shadows (frames 13..19) — every expected value comes from the numbers the
#    scene logged for that frame (dir/ambient/intensity/color/base/shadow/strength), never a
#    constant copied out of the scene, so a changed light or material shows up here.
# ---------------------------------------------------------------------------------------------
cat >run/scenefinish_bad_shadow_strength.js <<'JS'
// negative probe: shadow strength above the 0..=1 range must be refused by hw.kit.light
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const f = hw.kit.mesh({ geom: hw.kit.primitives.plane(2, 2) });
hw.kit.camera({ fov: 50, pos: [0, 2, 3], lookAt: [0, 0, 0] });
hw.kit.light({ dir: [0, 1, 0], shadow: { strength: 1.5 } });
hw.kit.draw(cv, { mesh: f });
hw.renderFramePng(cv, "frame_%04d.png");
JS
cat >run/scenefinish_bad_shadow_bias.js <<'JS'
// negative probe: a negative shadow bias must be refused by hw.kit.light
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const f = hw.kit.mesh({ geom: hw.kit.primitives.plane(2, 2) });
hw.kit.camera({ fov: 50, pos: [0, 2, 3], lookAt: [0, 0, 0] });
hw.kit.light({ dir: [0, 1, 0], shadow: { bias: -0.1 } });
hw.kit.draw(cv, { mesh: f });
hw.renderFramePng(cv, "frame_%04d.png");
JS
probe_reject run/scenefinish_bad_shadow_strength.js "S5-C shadow strength: 1.5" "kit.light shadow strength must be within 0..1"
probe_reject run/scenefinish_bad_shadow_bias.js "S5-C shadow bias: -0.1" "kit.light shadow bias must be within 0..0.05"

if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY'
import hashlib, json, math, os, re, struct, sys, zlib

art, want_w, want_h = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
want_frames = int(sys.argv[4])
problems = []

def check(cond, msg):
    print(("  ok    " if cond else "  FAIL  ") + msg)
    if not cond:
        problems.append(msg)

def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    i, idat = 8, b""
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

def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]

def norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return [c / n for c in v] if n > 1e-12 else [0.0, 0.0, 0.0]

def close(p, want, tol=3):
    return all(abs(a - b) <= tol for a, b in zip(p, want))

res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []

# --- (a) parse the scene's own S5-C log lines: one dict per frame -------------------------------
pat = re.compile(
    r"^SCENEFINISH t=(\d+) unit=S5-C note=(.*?) shadow=(on|off) strength=([-\d.e]+) "
    r"bias=([-\d.e]+) dir=([-\d.,]+) ambient=([-\d.e]+) intensity=([-\d.e]+) "
    r"color=([-\d.,]+) base=([-\d.,]+) fx=(\S+?) center=")
steps = {}
for l in log:
    m = pat.match(l)
    if not m:
        continue
    t = int(m.group(1))
    steps[t] = {
        "note": m.group(2),
        "on": m.group(3) == "on",
        "strength": float(m.group(4)),
        "bias": float(m.group(5)),
        "dir": [float(v) for v in m.group(6).split(",")],
        "ambient": float(m.group(7)),
        "intensity": float(m.group(8)),
        "color": [float(v) for v in m.group(9).split(",")],
        "base": [float(v) for v in m.group(10).split(",")],
        "fx": m.group(11),
    }
check(sorted(steps) == list(range(13, 20)), "host logged the 7 S5-C frames: %s" % sorted(steps))

def lit_k(s, t=None):
    d = max(0.0, norm((t or s)["dir"])[1])
    return s["ambient"] + (1.0 - s["ambient"]) * d * s["intensity"]

def shade(s, k, t=None):
    # the same product the shaders write: base * light.rgb * k, then the 8-bit unorm store
    lp = t or s
    return tuple(round(255.0 * min(1.0, s["base"][i] * lp["color"][i] * k)) for i in range(3))

frames = {}
for t in range(13, 20):
    w, h, px = read_png(os.path.join(art, "frame_%04d.png" % t))
    assert (w, h) == (want_w, want_h), (t, w, h)
    frames[t] = px

off, on, half, moved = steps[13], steps[14], steps[15], steps[16]
check(not off["on"] and on["on"] and half["on"] and moved["on"],
      "log: t13 shadow=off, t14/t15/t16 shadow=on (t15 strength %.2f, t16 dir %s)"
      % (half["strength"], moved["dir"]))
print("   t=13 k_lit=%.4f -> %s (centre %s)" % (lit_k(off), shade(off, lit_k(off)), frames[13](want_w // 2, want_h // 2)))
print("   t=14 k_sh(1)=%.4f -> %s (centre %s)" % (lit_k(on) * 0 + on["ambient"], shade(on, on["ambient"]), frames[14](want_w // 2, want_h // 2)))
check(close(frames[13](want_w // 2, want_h // 2), shade(off, lit_k(off)), 3),
      "t=13 centre is the lit floor: %s ~ base*light*k_lit = %s" % (frames[13](want_w // 2, want_h // 2), shade(off, lit_k(off))))

# --- (b) shadow interior of t=14 lands on k_sh(1) = ambient, the lit floor around it does not move
mask = [[False] * want_w for _ in range(want_h)]
for y in range(want_h):
    for x in range(want_w):
        if lum(frames[14](x, y)) < lum(frames[13](x, y)) - 30.0:
            mask[y][x] = True
n_mask = sum(1 for y in range(want_h) for x in range(want_w) if mask[y][x])
core = [(x, y) for y in range(1, want_h - 1) for x in range(1, want_w - 1)
        if all(mask[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))]
print("   t=14 shadow mask: %d px, 3x3-eroded interior %d px" % (n_mask, len(core)))
check(n_mask >= 500, "t=14 casts a real shadow on the floor: %d px (>= 500)" % n_mask)
check(len(core) >= 200, "the mask has an interior clear of the PCF edge: %d px (>= 200)" % len(core))

want_sh1 = shade(on, on["ambient"])
wrong = [p for p in core if not close(frames[14](*p), want_sh1, 3)]
print("   shadow interior want k_sh(1) = ambient -> %s; %d/%d pixels outside +/-3" % (want_sh1, len(wrong), len(core)))
for (x, y) in core[::max(1, len(core) // 5)][:5]:
    print("     sample (%3d,%3d) t13=%s t14=%s t15=%s" % (x, y, frames[13](x, y), frames[14](x, y), frames[15](x, y)))
check(not wrong, "every shadow-interior pixel equals k_sh(1) (%d px, +/-3)" % len(core))
check(close(frames[14](want_w // 2, want_h // 2), want_sh1, 3),
      "t=14 centre sits in the shadow: %s ~ %s" % (frames[14](want_w // 2, want_h // 2), want_sh1))

# lit floor: pixels that match k_lit in t=13, at least 2 px away from the mask (the PCF penumbra)
want_lit = shade(off, lit_k(off))
lit = [(x, y) for y in range(2, want_h - 2) for x in range(2, want_w - 2)
       if close(frames[13](x, y), want_lit, 2)
       and not any(mask[y + dy][x + dx] for dy in (-2, -1, 0, 1, 2) for dx in (-2, -1, 0, 1, 2))]
deltas = [max(abs(a - b) for a, b in zip(frames[13](x, y), frames[14](x, y))) for (x, y) in lit]
worst = max(deltas) if deltas else -1
mean_delta = sum(deltas) / len(deltas) if deltas else -1.0
print("   lit floor: %d px at %s, t13->t14 max channel delta %d, mean %.3f" % (len(lit), want_lit, worst, mean_delta))
check(len(lit) >= 5000, "a large lit floor area is sampled: %d px (>= 5000)" % len(lit))
check(worst <= 2 and mean_delta <= 0.5,
      "no acne / no global dimming on the lit floor: max %d, mean %.3f" % (worst, mean_delta))

# --- (c) strength 0.5 lands between off and full, on the formula ---------------------------------
k_half = on["ambient"] + (1.0 - on["ambient"]) * max(0.0, norm(half["dir"])[1]) * half["intensity"] * (1.0 - half["strength"])
want_half = shade(half, k_half)
wrong = [p for p in core if not close(frames[15](*p), want_half, 3)]
print("   t=15 strength %.1f k_sh=%.4f -> %s; %d/%d interior pixels outside +/-3"
      % (half["strength"], k_half, want_half, len(wrong), len(core)))
check(not wrong, "every shadow-interior pixel equals k_sh(%.1f) on t=15 (%d px, +/-3)" % (half["strength"], len(core)))
gap_off = max(abs(a - b) for a, b in zip(want_half, want_lit))
gap_full = max(abs(a - b) for a, b in zip(want_half, want_sh1))
check(gap_off >= 20 and gap_full >= 20,
      "strength 0.5 is distinct from off (%d) and full (%d) in 8 bits (>= 20)" % (gap_off, gap_full))

# --- (d) the light move really moves the mask ----------------------------------------------------
mask2 = [[False] * want_w for _ in range(want_h)]
for y in range(want_h):
    for x in range(want_w):
        if lum(frames[16](x, y)) < lum(frames[13](x, y)) - 30.0:
            mask2[y][x] = True
px1 = [(x, y) for y in range(want_h) for x in range(want_w) if mask[y][x]]
px2 = [(x, y) for y in range(want_h) for x in range(want_w) if mask2[y][x]]
cx1 = sum(p[0] for p in px1) / len(px1)
cx2 = sum(p[0] for p in px2) / len(px2)
newly = [p for p in px2 if not mask[p[1]][p[0]]]
lost = [p for p in px1 if not mask2[p[1]][p[0]]]
print("   mask centroid x: t=14 %.1f -> t=16 %.1f (shift %.1f px), %d px newly shadowed, %d px lit again"
      % (cx1, cx2, abs(cx2 - cx1), len(newly), len(lost)))
check(abs(cx2 - cx1) >= 40.0 or len(newly) >= 300,
      "t=16 shadow travels with the light: centroid %.1f -> %.1f, %d newly shadowed" % (cx1, cx2, len(newly)))
check(len(newly) >= 200 and len(lost) >= 200,
      "both directions move: %d newly shadowed and %d lit again (>= 200 each)" % (len(newly), len(lost)))
want_moved_lit = shade(moved, lit_k(moved))
x, y = lost[len(lost) // 2]
print("   (%d,%d) shadow in t=14 %s -> lit in t=16 %s (want k_lit(t16) = %s)"
      % (x, y, frames[14](x, y), frames[16](x, y), want_moved_lit))
check(close(frames[16](x, y), want_moved_lit, 3),
      "a pixel the old shadow covered is lit at the new light angle: %s ~ %s" % (frames[16](x, y), want_moved_lit))
x, y = newly[len(newly) // 2]
print("   (%d,%d) lit in t=14 %s -> shadow in t=16 %s (want k_sh(1) = %s)"
      % (x, y, frames[14](x, y), frames[16](x, y), shade(moved, moved["ambient"])))
check(close(frames[16](x, y), shade(moved, moved["ambient"]), 3),
      "a pixel the new shadow covers is at k_sh(1): %s ~ %s" % (frames[16](x, y), shade(moved, moved["ambient"])))

# --- (e) explicit false == omitted, and the light state round trip == the shadow frame -----------
def md5(t):
    return hashlib.md5(open(os.path.join(art, "frame_%04d.png" % t), "rb").read()).hexdigest()

check(md5(17) == md5(13), "t=17 shadow:false == t=13 omitted: md5 %s" % md5(17))
check(md5(18) == md5(14), "t=18 hw.kit.light(L) round trip == t=14: md5 %s" % md5(18))
check(steps[17]["on"] is False and steps[18]["on"] is True,
      "the returned light state carried shadow=off then shadow=on")

# --- (f) host log + the shadow map is charged to the texture budget exactly once -----------------
sh = [l for l in log if l.startswith("SHADOW ")]
for l in sh:
    print("   log: " + l)
check(len(sh) == 3, "host logged one SHADOW line per settings change (strength 1, 0.5, 1 back): %d" % len(sh))
check(any(l.startswith("SHADOW map=1024x1024 format=Depth32Float bytes=4194304 strength=1 bias=0.002") for l in sh),
      "SHADOW names map=1024x1024 format=Depth32Float bytes=4194304 strength=1 bias=0.002")
check(any("strength=0.5 " in l for l in sh), "SHADOW re-logged the strength 0.5 change")
check(all("bias=" in l for l in sh), "every SHADOW line names the bias")
waiv = [l for l in log if l.startswith("SHADOW_WAIVER ")]
check(len(waiv) == 1, "host logged the shadow self-check waiver exactly once: %d" % len(waiv))

shadow_bytes = 1024 * 1024 * 4
padded = (want_w * 4 + 255) & ~255
canvas_bytes = want_w * want_h * 4 + padded * want_h
hdr_bytes = (want_w * want_h + ((want_w + 1) // 2) * ((want_h + 1) // 2)) * 8
want_tex = canvas_bytes + hdr_bytes + shadow_bytes
print("   texture_bytes=%d = canvas %d + hdr+bloom %d + shadow %d (want %d)"
      % (res.get("texture_bytes", 0), canvas_bytes, hdr_bytes, shadow_bytes, want_tex))
check(res.get("texture_bytes", 0) == want_tex,
      "the texture budget is canvas + hdr + bloom + the shadow map counted exactly once")
check(res.get("texture_bytes", 0) < res.get("texture_cap_bytes", 0),
      "the shadow map fits under TEXTURE_CAP (%d < %d)" % (res.get("texture_bytes", 0), res.get("texture_cap_bytes", 0)))

# --- (g) the whole render really is 20 frames ----------------------------------------------------
check(res.get("frames") == want_frames, "result.json frames=%s (want %d)" % (res.get("frames"), want_frames))
pngs = [f for f in os.listdir(art) if re.match(r"^frame_\d{4}\.png$", f)]
check(len(pngs) == want_frames, "artifacts holds %d frame PNGs (want %d), so the two-render md5 loop compared all of them" % (len(pngs), want_frames))

# --- (h) the combination frame still carries the shadow ------------------------------------------
combo = steps[19]
check(combo["on"] and "reinhard" in combo["fx"] and "bloom:1" in combo["fx"],
      "t=19 combines specular + shadow + HDR(reinhard) + bloom: %s" % combo["fx"])
mono = lum(frames[19](want_w // 2, want_h // 2))
check(mono < lum(frames[13](want_w // 2, want_h // 2)) - 20.0,
      "t=19 centre is still shadowed: lum %.1f vs lit t=13 %.1f" % (mono, lum(frames[13](want_w // 2, want_h // 2))))
core_lum = [lum(frames[19](x, y)) for (x, y) in core]
lit_lum = [lum(frames[19](x, y)) for (x, y) in lit]
print("   t=19 mean lum: shadow interior %.1f, lit floor %.1f" % (sum(core_lum) / len(core_lum), sum(lit_lum) / len(lit_lum)))
check(sum(core_lum) / len(core_lum) < sum(lit_lum) / len(lit_lum) - 20.0,
      "t=19 shadow interior (%.1f) is well below the lit floor (%.1f)"
      % (sum(core_lum) / len(core_lum), sum(lit_lum) / len(lit_lum)))

print()
print("SCENEFINISH PIXEL CHECK S5-C %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "S5-C pixel checks"
else
  bad "S5-C pixel checks failed"
fi

# --- 9. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
echo "   md5 t0=$(md5 -q "$OUT/frame_0000.png") t1=$(md5 -q "$OUT/frame_0001.png") t2=$(md5 -q "$OUT/frame_0002.png") t3=$(md5 -q "$OUT/frame_0003.png")"
if [ "$fails" -eq 0 ]; then
  echo "SCENEFINISH SMOKE OK"
  exit 0
fi
echo "SCENEFINISH SMOKE FAILED ($fails check(s))"
exit 1