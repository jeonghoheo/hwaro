#!/usr/bin/env bash
# stage3 gltf8 smoke — Stage 8 acceptance path: CPU skins + morph targets/weights.
#
#   frames 0..8 (320x240, one job, rendered twice for determinism):
#     (0) gltf_skin.glb t=0: 2-bone indexed quads, IBM translations, f32 weights, NORMAL.
#     (1) gltf_skin.glb t=1: joint1 rotates 90deg about Z around pivot (0.5,0,0).
#     (2) gltf_skin_flat.glb t=0: no NORMAL (flat expansion), non-indexed, u16 joints, u8 weights.
#     (3) gltf_skin_flat.glb t=1: md5-identical to frame 1 (flat + u8 path equivalent).
#     (4) gltf_morph.glb t=0: 2 targets POSITION/NORMAL, LINEAR weights [0,0].
#     (5) gltf_morph.glb t=1: weights [1,1] shift the quad +0.4 in x and y.
#     (6) gltf_morph_cubic.glb t=0.5: CUBICSPLINE Hermite weight 0.625 (x shift 2.0*0.625=1.25).
#     (7) gltf_morph_skin.glb static: node weights [1] applied in local space then 90deg skin.
#     (8) gltf_morph.glb t=1: directional light (intensity 1, ambient 0.25) shading the morphed
#         NORMAL deltas: base +Z + [1,0,0] + [0,1,0] -> normalize([1,1,1]) lambert pixel.
#   frames 0..7 name their ambient-only light explicitly; frame 8 names the directional light.
#   host log: GLTF_SKIN for skin/flat/morph_skin, GLTF_MORPH for morph/cubic/morph_skin.
#   negatives: 10 generated fixtures must fail with their named loader error; daemon survives.
#   determinism: 9/9 PNG md5 identical across two renders (ffprobe frames=9, result.json).
#
# Scope: writes only run/gltf8*, artifacts/gltf8 and regenerated assets positives (same md5);
# the daemon is stopped with the shutdown op.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/gltf8_scene.js
DRUN=run/gltf8
SOCK="$ROOT/run/gltf8.sock"
DLOG=run/gltf8_daemon.log
NEG=run/gltf8_neg
OUT=artifacts/gltf8
W=320
H=240
FRAMES=9
SEED=20260105

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 gltf8 smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/gltf8_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/gltf8_build.log)"
  echo "== GLTF8 SMOKE FAILED: build"
  exit 1
fi

# --- 1. own namespace only --------------------------------------------------
rm -rf "$OUT" "$DRUN" "$NEG"
rm -f "$SOCK" "$DLOG"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT, $DRUN, $NEG rebuilt (other artifacts untouched)"

# --- 2. fixtures: positives must be in-tree; write the negatives -------------
if python3 tools/make_gltf_fixtures.py --negatives "$NEG" >run/gltf8_fixtures.log 2>&1; then
  ok "fixtures: positives regenerated (same md5) + 19 negatives in $NEG (10 Stage 8)"
else
  bad "fixture generator failed (see run/gltf8_fixtures.log)"
  echo "== GLTF8 SMOKE FAILED: fixtures"
  exit 1
fi

# --- 3. daemon on its own root + socket -------------------------------------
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
  echo "== GLTF8 SMOKE FAILED: daemon"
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

# --- 4. the same scene twice: determinism needs two identical renders -------
J1=""
J2=""
for i in 1 2; do
  SID=$(create_session "$SCENE" "$W" "$H" "$FRAMES")
  if [ -z "$SID" ]; then
    bad "create_session rejected on pass $i"
    echo "== GLTF8 SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== GLTF8 SMOKE FAILED: submit"
    exit 1
  fi
  WAIT=$("$CLIENT" wait "$JID" 300 || true)
  if printf '%s' "$WAIT" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done: $WAIT"
  else
    bad "pass $i render did not finish done: $WAIT (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -12 "$DLOG")"
    echo "== GLTF8 SMOKE FAILED: render"
    exit 1
  fi
  if [ "$i" -eq 1 ]; then J1=$JID; else J2=$JID; fi
done

result_line=$("$CLIENT" result "$J1")
MP4=$(printf '%s' "$result_line" | sed -n 's/.* mp4=\([^ ]*\) .*/\1/p')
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

# --- 5. keep this unit's frames + result and prove the rerun is identical ---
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
# 6. host-log, pixel and equivalence checks
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY' | tee run/gltf8_checks.log
import hashlib, json, math, os, re, struct, sys, zlib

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

def tokens(line):
    d = {}
    for tok in line.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    return d

def close(p, want, tol=4):
    return all(abs(a - b) <= tol for a, b in zip(p, want))

res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []
pngs = {}
for t in range(want_frames):
    p = os.path.join(art, "frame_%04d.png" % t)
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    pngs[t] = px

def frame_md5(t):
    return md5(os.path.join(art, "frame_%04d.png" % t))

frames_log = {}
for l in log:
    if not l.startswith("GLTF8 t="):
        continue
    d = tokens(l)
    frames_log[int(d["t"])] = d
check(sorted(frames_log) == list(range(want_frames)),
      "host logged one GLTF8 line per frame 0..%d: %s" % (want_frames - 1, sorted(frames_log)))

PROBES = ["skin", "skin_rot", "skin_flat", "skin_flat_rot", "morph0", "morph1", "cubic_mid", "morph_skin", "morph1_lit"]
for t, want_probe in enumerate(PROBES):
    d = frames_log.get(t)
    check(d is not None and d.get("probe") == want_probe, "t=%d probe=%s" % (t, want_probe))

BG = (8, 10, 15)
MAT = (51, 204, 102)

def sample_world(t, x, y):
    # camera (0,0,3.2), fov 50, 320x240 (world +Y up, screen y down)
    ppu = (want_h / 2.0) / (3.2 * math.tan(math.radians(50.0) / 2.0))
    sx = int(round(want_w / 2.0 + x * ppu))
    sy = int(round(want_h / 2.0 - y * ppu))
    return pngs[t](sx, sy), (sx, sy)

def want_mat(t, x, y, label):
    got, sc = sample_world(t, x, y)
    check(close(got, MAT, 4), "t=%d %s world(%.2f,%.2f) px%s = %s ~ material %s" % (t, label, x, y, sc, got, MAT))

def want_bg(t, x, y, label):
    got, sc = sample_world(t, x, y)
    check(close(got, BG, 3), "t=%d %s world(%.2f,%.2f) px%s = %s ~ clear %s" % (t, label, x, y, sc, got, BG))

check(close(pngs[0](2, 2), BG, 3), "background pixel matches clear q8 %s: %s" % (BG, pngs[0](2, 2)))

# t=0/1 skin: rest vs 90deg rotation about pivot (0.4,0,0)
want_mat(0, -0.6, 0.0, "skin rest left")
want_mat(0, 0.75, 0.0, "skin rest right")
want_bg(0, 0.4, 0.3, "skin rest above right strip")
want_mat(1, -0.6, 0.0, "skin rotated left unchanged")
want_bg(1, 0.75, 0.0, "skin rotated old right area cleared")
want_mat(1, 0.5, 0.3, "skin rotated right strip now vertical")
want_mat(1, 0.0, 0.0, "skin rotated centre stays inside left strip")
diff01 = sum(1 for y in range(want_h) for x in range(want_w) if pngs[0](x, y) != pngs[1](x, y))
check(diff01 >= 300, "skin rotation visibly changes frame 0 -> 1: %d pixels" % diff01)
check("skinned/0:pos=0,0,0:rot=0,0,0:scale=1" in (frames_log.get(0, {}).get("nodes") or ""),
      "skinned node logs zero transform (world-space skin result)")

# flat-normal + normalized u8 weights must match the f32/NORMAL path pixel-for-pixel
check(frame_md5(2) == frame_md5(0), "skin_flat t=0 PNG md5 == skin t=0 (%s)" % frame_md5(0))
check(frame_md5(3) == frame_md5(1), "skin_flat t=1 PNG md5 == skin t=1 (%s)" % frame_md5(1))
check(frame_md5(2) != frame_md5(3), "skin_flat t=0 differs from t=1")

# t=4/5 morph: weights [0,0] -> [1,1] shift +0.4 x and +0.4 y
want_mat(4, 0.0, 0.0, "morph t0 centre")
want_mat(4, -0.4, -0.4, "morph t0 lower-left")
want_bg(4, 0.85, 0.85, "morph t0 upper-right gap")
want_mat(5, 0.85, 0.85, "morph t1 upper-right covered")
want_bg(5, -0.4, -0.4, "morph t1 lower-left cleared")
want_mat(5, 0.0, 0.0, "morph t1 centre")
diff45 = sum(1 for y in range(want_h) for x in range(want_w) if pngs[4](x, y) != pngs[5](x, y))
check(diff45 >= 300, "morph t=0 -> t=1 visibly changes frame: %d pixels" % diff45)

# t=6 CUBICSPLINE weights: Hermite mid weight 0.625 -> x shift 1.25, quad x [0.65,1.85]
want_mat(6, 0.9, 0.0, "cubic mid inside (x>0.65)")
want_mat(6, 1.75, 0.0, "cubic mid tangent-derived edge (x>1.6 wrong-weight bound)")
want_bg(6, 0.0, 0.0, "cubic mid old base area cleared")
diff46 = sum(1 for y in range(want_h) for x in range(want_w) if pngs[4](x, y) != pngs[6](x, y))
check(diff46 >= 300, "cubic mid visibly differs from morph t=0: %d pixels" % diff46)

# t=7 static combined: local morph (+0.4 x) then 90deg Z skin -> x[-0.6,0.6], y[-0.2,1.0]
want_mat(7, -0.4, 0.8, "morph_skin correct-order only point")
want_bg(7, 0.8, -0.4, "morph_skin reversed-order-only point cleared")
want_mat(7, 0.0, 0.4, "morph_skin centre")
want_bg(7, 0.0, -0.5, "morph_skin below y=-0.2 cleared")

# t=8 morph t=1 + directional light: engine lambert with morphed normal normalize([1,1,1])
# ambient 0.25, intensity 1, dir (0,0,1), color (1,1,1), baseColorFactor (0.2,0.8,0.4)
n8 = [1.0 / math.sqrt(3.0)] * 3
k8 = 0.25 + (1.0 - 0.25) * max(n8[2], 0.0) * 1.0
LIT = tuple(int(round(c * 255.0 * k8)) for c in (0.2, 0.8, 0.4))
for wx, wy in ((0.0, 0.0), (0.8, 0.8)):
    got, sc = sample_world(8, wx, wy)
    check(close(got, LIT, 4),
          "t=8 morph1_lit lambert world(%.2f,%.2f) px%s = %s ~ expected %s (k=%.4f)" % (wx, wy, sc, got, LIT, k8))
amb5, _ = sample_world(5, 0.0, 0.0)
lit8, _ = sample_world(8, 0.0, 0.0)
check(sum(abs(a - b) for a, b in zip(amb5, lit8)) > 30,
      "t=8 directional light darkens morphed surface vs ambient t=5: %s -> %s" % (amb5, lit8))
diff58 = sum(1 for y in range(want_h) for x in range(want_w) if pngs[5](x, y) != pngs[8](x, y))
check(diff58 >= 300, "morph t=1 ambient (t=5) vs lit (t=8) differs: %d pixels" % diff58)

# --- host logs --------------------------------------------------------------
skin_lines = [l for l in log if l.startswith("GLTF_SKIN ")]
morph_lines = [l for l in log if l.startswith("GLTF_MORPH ")]
for l in skin_lines:
    print("   log: " + l)
for l in morph_lines:
    print("   log: " + l)
for path, joints in (("assets/gltf_skin.glb", 2), ("assets/gltf_skin_flat.glb", 2), ("assets/gltf_morph_skin.glb", 1)):
    hits = [l for l in skin_lines if ("path=%s " % path) in l]
    want = "skins=1 joints=%d skinned_prims=1 max_influences=4" % joints
    check(len(hits) == 1 and want in hits[0], "GLTF_SKIN %s: %s" % (path, want))
for path, targets, channels in (("assets/gltf_morph.glb", 2, 1), ("assets/gltf_morph_cubic.glb", 1, 1), ("assets/gltf_morph_skin.glb", 1, 0)):
    hits = [l for l in morph_lines if ("path=%s " % path) in l]
    want = "morph_prims=1 targets=%d weight_channels=%d" % (targets, channels)
    check(len(hits) == 1 and want in hits[0], "GLTF_MORPH %s: %s" % (path, want))
check(len(skin_lines) == 3, "exactly 3 GLTF_SKIN lines: %d" % len(skin_lines))
check(len(morph_lines) == 3, "exactly 3 GLTF_MORPH lines: %d" % len(morph_lines))
check(not any("gltf_skin.glb" in l or "gltf_skin_flat.glb" in l for l in morph_lines),
      "skin fixtures log no GLTF_MORPH line")
check(not any("gltf_morph.glb" in l or "gltf_morph_cubic.glb" in l for l in skin_lines),
      "morph-only fixtures log no GLTF_SKIN line")

check(res.get("frames") == want_frames, "result.json frames=%s (want %d)" % (res.get("frames"), want_frames))
png_files = [f for f in os.listdir(art) if re.match(r"^frame_\d{4}\.png$", f)]
check(len(png_files) == want_frames, "artifacts holds %d frame PNGs (want %d)" % (len(png_files), want_frames))
check(os.path.exists(os.path.join(art, "result.json")), "artifacts holds result.json")

print()
print("GLTF8 CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "gltf8 logs, pixel, equivalence and deform checks"
else
  bad "gltf8 log/pixel checks failed (see run/gltf8_checks.log)"
fi

# ---------------------------------------------------------------------------------------------
# 7. negative fixtures: each one must fail the job with its named loader error
# ---------------------------------------------------------------------------------------------
probe_reject() { # $1 glb file name, $2 label, $3 grep pattern
  local base name sid jid verdict script
  base="$1"; name="$2"
  script="$NEG/probe_${base%.glb}.js"
  cat >"$script" <<JS
// negative probe generated by smoke_gltf8.sh: loading $base must fail the job
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });
const m = hw.kit.gltf("run/gltf8_neg/$base");
const n = m.nodes[0];
hw.kit.draw(cv, { mesh: n.mesh, camera: cam });
hw.renderFramePng(cv, "frame_%04d.png");
JS
  sid=$(create_session "$script" 64 64 1)
  if [ -z "$sid" ]; then bad "$name: create_session rejected outright"; return 1; fi
  jid=$(submit_session "$sid")
  "$CLIENT" wait "$jid" 120 >/dev/null 2>&1 || true
  verdict=$(job_status "$jid")
  if printf '%s' "$verdict" | grep -q "$3"; then
    ok "$name failed the job -> $(printf '%s' "$verdict" | sed -n 's/^failed :: //p' | cut -c1-96)"
  else
    bad "$name was not refused as expected ($verdict)"
  fi
}

probe_reject neg_skin_joints1.glb "S8 JOINTS_1/WEIGHTS_1 refused" "JOINTS_1"
probe_reject neg_skin_bad_ibm_count.glb "S8 inverseBindMatrices count" "inverseBindMatrices"
probe_reject neg_skin_joint_oob.glb "S8 joint index out of range" "out of range"
probe_reject neg_skin_weight_negative.glb "S8 negative skin weight" "negative"
probe_reject neg_skin_weights_count.glb "S8 WEIGHTS_0 count" "WEIGHTS_0"
probe_reject neg_morph_target_count_mismatch.glb "S8 morph target count mismatch" "target count mismatch"
probe_reject neg_morph_weights_scalar_count.glb "S8 weights scalar count" "weights output"
probe_reject neg_morph_weights_cubic_count.glb "S8 weights CUBICSPLINE count" "weights output"
probe_reject neg_morph_node_weights_len.glb "S8 node weights length" "node 0 weights"
probe_reject neg_skin_multi_instance_conflict.glb "S8 multi-instance deform conflict" "more than one node instance"

if kill -0 "$DPID" 2>/dev/null && "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then
  ok "daemon still alive after 10 negative fixture jobs"
else
  bad "daemon did not survive the negative fixture jobs"
fi

# --- 8. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
echo "   md5 t0=$(md5 -q "$OUT/frame_0000.png") t1=$(md5 -q "$OUT/frame_0001.png") t2=$(md5 -q "$OUT/frame_0002.png") t3=$(md5 -q "$OUT/frame_0003.png") t4=$(md5 -q "$OUT/frame_0004.png") t5=$(md5 -q "$OUT/frame_0005.png") t6=$(md5 -q "$OUT/frame_0006.png") t7=$(md5 -q "$OUT/frame_0007.png") t8=$(md5 -q "$OUT/frame_0008.png")"
if [ "$fails" -eq 0 ]; then
  echo "GLTF8 SMOKE OK"
  exit 0
fi
echo "GLTF8 SMOKE FAILED ($fails check(s))"
exit 1
