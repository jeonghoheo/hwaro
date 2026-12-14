#!/usr/bin/env bash
# stage3 gltfext smoke — the Stage 6 acceptance path (glTF materials/textures + node animation).
#
#   unit S6-A (embedded PNG, sampler, sRGB upload), frames 0..1
#     (1) gltf_tex.glb: left/right quadrants + the grey centre decode to the scene-logged light and
#         baseColorFactor through sRGB->linear and lambert k (+/-tol). The right quad proves the
#         per-channel factor (red/blue halves, green full) and the grey block proves the decode.
#     (2) gltf_wrap.glb: at uv u=1.25 the clamp quad shows the last column while the repeat quad
#         shows column 2 of the same image, so one sample pair distinguishes the wrap modes.
#     (3) host log: one TEXTURE line for assets/gltf_tex.glb#image0 (2 nodes / 2 materials share the
#         image), format=Rgba8UnormSrgb, bytes=level0=256; GLTF summaries carry the real
#         images/textures/animations/duration; texture_bytes = canvas + 4 texture uploads (256 each).
#
#   unit S6-B (node TRS animation), frames 2..16
#     (4) Move: child centroid x follows the logged posed translation left->middle->right, and the
#         frame beyond the end is md5-identical to t=1, negative time to t=0 (clamp).
#     (5) Spin: the host-sampled pose at t=0.5 is the 45 deg slerp midpoint, the rendered bbox grows
#         to the analytic rotated rectangle, and the name pick is md5-identical to the index pick.
#     (6) Pulse: CUBICSPLINE zero-tangent scale is 1.25 at t=0.5 and 1.5 at t=1; coverage area grows
#         by scale^2 (printed).
#     (7) gltf_anim_tex.glb: quadrant colours are unchanged while the parent moves.
#
#   negatives: 9 generated fixtures (run/gltfext_neg) each fail the job with its named loader error:
#     neg_webp_mime (image/webp), neg_image_uri (uri), neg_alpha_invalid (alphaMode),
#     neg_texcoord1 (TEXCOORD_0), neg_missing_texcoord (TEXCOORD_0), neg_anim_weights (weights),
#     neg_anim_interpolation (interpolation), neg_anim_scale_nonuniform (uniform world scale),
#     neg_texture_budget (2x 4096x4096 embedded PNG = 128 MiB + canvas > 128 MiB cap,
#     texture_budget_exceeded). JPEG/BLEND/normalTexture are now supported
#     and are covered by smoke_gltf7.sh instead of being rejected here.
#   determinism: the same 17-frame scene renders twice, every PNG md5 equal (ffprobe frames, result).
#
# Scope: writes only run/gltfext* and artifacts/gltfext. Other artifacts are never touched; the
# daemon is stopped with the shutdown op.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/gltfext_scene.js
DRUN=run/gltfext
SOCK="$ROOT/run/gltfext.sock"
DLOG=run/gltfext_daemon.log
OUT=artifacts/gltfext
NEG=run/gltfext_neg
W=320
H=240
FRAMES=17
SEED=20260102

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 gltfext smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/gltfext_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/gltfext_build.log)"
  echo "== GLTFEXT SMOKE FAILED: build"
  exit 1
fi

# --- 1. own namespace only --------------------------------------------------
rm -rf "$OUT" "$DRUN" "$NEG"
rm -f "$SOCK" "$DLOG"
mkdir -p "$OUT" "$DRUN" "$NEG"
ok "clean: $OUT, $DRUN, $NEG rebuilt (other artifacts untouched)"

# --- 2. fixtures: positives must already be in-tree; write the negatives ----
if python3 tools/make_gltf_fixtures.py --negatives "$NEG" >run/gltfext_fixtures.log 2>&1; then
  ok "fixtures: positives regenerated (same md5) + 9 negatives in $NEG"
else
  bad "fixture generator failed (see run/gltfext_fixtures.log)"
  echo "== GLTFEXT SMOKE FAILED: fixtures"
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
  echo "== GLTFEXT SMOKE FAILED: daemon"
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
    echo "== GLTFEXT SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== GLTFEXT SMOKE FAILED: submit"
    exit 1
  fi
  WAIT=$("$CLIENT" wait "$JID" 600)
  if printf '%s' "$WAIT" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done: $WAIT"
  else
    bad "pass $i render did not finish done: $WAIT (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -12 "$DLOG")"
    echo "== GLTFEXT SMOKE FAILED: render"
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
# 6. S6-A + S6-B pixel and host-log checks
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY'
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

def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]

def close(p, want, tol=4):
    return all(abs(a - b) <= tol for a, b in zip(p, want))

def vec(s):
    return [float(v) for v in s.split(",")]

res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []

# --- parse every GLTFEXT line ---------------------------------------------------------------
frames_log = {}
for l in log:
    if not l.startswith("GLTFEXT t="):
        continue
    parts = l.split()
    d = {}
    for tok in parts[1:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    frames_log[int(d["t"])] = d
check(sorted(frames_log) == list(range(want_frames)),
      "host logged one GLTFEXT line per frame 0..%d: %s" % (want_frames - 1, sorted(frames_log)))

pngs = {}
for t in range(want_frames):
    p = os.path.join(art, "frame_%04d.png" % t)
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    pngs[t] = px

def frame_md5(t):
    return md5(os.path.join(art, "frame_%04d.png" % t))

def project(cam, fov, x, y):
    f = math.tan(math.radians(fov) / 2.0)
    ppu = (want_h / 2.0) / (cam[2] * f)
    return (want_w / 2.0 + x * ppu, want_h / 2.0 - y * ppu)

def srgb_to_linear(v):
    c = v / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def shade(texel, factor, light, k):
    out = []
    for i in range(3):
        v = srgb_to_linear(texel[i]) * factor[i] * light[i] * k
        out.append(int(round(255.0 * min(1.0, max(0.0, v)))))
    return tuple(out)

def lambert(d):
    dr = vec(d["dir"]); lc = vec(d["color"])
    n = [0.0, 0.0, 1.0]
    ln = math.sqrt(sum(v * v for v in dr))
    dot = sum(dr[i] * n[i] for i in range(3)) / (ln or 1.0)
    amb = float(d["ambient"]); inten = float(d["intensity"])
    return max(0.0, dot), lc, amb + (1.0 - amb) * max(0.0, dot) * inten

def sample_world(px, x, y):
    return px(int(round(x)), int(round(y)))

def texel_at(u, v):
    x = min(7, max(0, int(u * 8)))
    y = min(7, max(0, int(v * 8)))
    if 3 <= x <= 4 and 3 <= y <= 4:
        return (128, 128, 128)
    if x < 4 and y < 4:
        return (255, 0, 0)
    if x >= 4 and y < 4:
        return (0, 255, 0)
    if x < 4 and y >= 4:
        return (0, 0, 255)
    return (255, 255, 0)

def uv_world(cam, fov, center, size, uvmax, u, v):
    x = center[0] + (u / uvmax - 0.5) * size
    y = center[1] + (0.5 - v / uvmax) * size
    return project(cam, fov, x, y)

def parse_pose(d):
    return d.get("nodes", "")

def pose_node(d):
    s = d.get("nodes", "")
    first = s.split(";")[0]
    out = {"name": first.split(":")[0]}
    for tok in first.split(":")[1:]:
        if "=" in tok:
            k, v = tok.split("=", 1)
            out[k] = v
    return {k: (vec(v) if k in ("pos", "rot") else float(v)) for k, v in out.items() if k != "name"}

# --- S6-A tex: sRGB decode, uv orientation, per-channel baseColorFactor ---------------------
d0 = frames_log.get(0)
check(d0 is not None and d0.get("note") == "tex", "t=0 is the gltf_tex S6-A frame")
cam0 = vec(d0["cam"]); fov0 = float(d0["fov"]); size0 = float(d0["quad"])
dot, lc, k0 = lambert(d0)
print("   tex light: dot=%.3f k=%.4f dir=%s color=%s" % (dot, k0, d0["dir"], d0["color"]))
pts = [(0.25, 0.25, "TL"), (0.75, 0.25, "TR"), (0.25, 0.75, "BL"), (0.75, 0.75, "BR")]
for cname, ckey, fkey in (("left", "left", "lf"), ("right", "right", "rf")):
    center = vec(d0[ckey])
    factor = vec(d0[fkey])
    for u, v, label in pts:
        sx, sy = uv_world(cam0, fov0, center, size0, float(d0["uvmax"]), u, v)
        got = sample_world(pngs[0], sx, sy)
        want = shade(texel_at(u, v), factor, lc, k0)
        check(close(got, want), "tex %s %s at uv(%.2f,%.2f) px(%d,%d): %s ~ %s (factor %s)"
              % (cname, label, u, v, round(sx), round(sy), got, want, factor))
    sx, sy = uv_world(cam0, fov0, center, size0, float(d0["uvmax"]), 0.5, 0.5)
    got = sample_world(pngs[0], sx, sy)
    want = shade((128, 128, 128), factor, lc, k0)
    check(close(got, want), "tex %s grey centre px(%d,%d): %s ~ sRGB(128)->linear %s"
          % (cname, round(sx), round(sy), got, want))
# the grey block is the sRGB proof: the 8-bit value must be about 0.216*255, not 128
grey_px = sample_world(pngs[0], *uv_world(cam0, fov0, vec(d0["left"]), size0, 1.0, 0.5, 0.5))
check(grey_px[0] < 80, "the grey texel renders around linear 55, not the 8-bit 128: %s" % (grey_px,))

# --- S6-A wrap: clamp edge vs repeat tile at the same u=1.25 --------------------------------
d1 = frames_log.get(1)
check(d1 is not None and d1.get("note") == "wrap", "t=1 is the gltf_wrap S6-A frame")
cam1 = vec(d1["cam"]); fov1 = float(d1["fov"]); size1 = float(d1["quad"]); uvmax1 = float(d1["uvmax"])
dot, lc, k1 = lambert(d1)
check(uvmax1 == 2.0, "wrap fixture logs uvmax=2 (uv 0..2 across the quad)")
for v, label in ((0.25, "top"), (0.75, "bottom")):
    edge = int(round((1.0 / uvmax1) * 8 - 0.5))
    rep_u = 1.25 - math.floor(1.25)
    edge_texel = texel_at(0.999, v)
    rep_texel = texel_at(rep_u, v)
    sx_c, sy_c = uv_world(cam1, fov1, vec(d1["clamp"]), size1, uvmax1, 1.25, v)
    sx_r, sy_r = uv_world(cam1, fov1, vec(d1["repeat"]), size1, uvmax1, 1.25, v)
    got_c = sample_world(pngs[1], sx_c, sy_c)
    got_r = sample_world(pngs[1], sx_r, sy_r)
    want_c = shade(edge_texel, vec(d1["lf"]), lc, k1)
    want_r = shade(rep_texel, vec(d1["rf"]), lc, k1)
    print("   wrap %s: clamp px(%d,%d)=%s want %s (edge texel %s), repeat px(%d,%d)=%s want %s (texel %s)"
          % (label, round(sx_c), round(sy_c), got_c, want_c, edge_texel,
             round(sx_r), round(sy_r), got_r, want_r, rep_texel))
    check(close(got_c, want_c), "wrap %s clamp at u=1.25 shows the edge column: %s ~ %s" % (label, got_c, want_c))
    check(close(got_r, want_r), "wrap %s repeat at u=1.25 shows column 2: %s ~ %s" % (label, got_r, want_r))
    check(got_c != got_r, "wrap %s clamp %s is distinct from repeat %s" % (label, got_c, got_r))
check(not close(sample_world(pngs[1], *uv_world(cam1, fov1, vec(d1["clamp"]), size1, 2.0, 1.25, 0.25)),
                sample_world(pngs[1], *uv_world(cam1, fov1, vec(d1["repeat"]), size1, 2.0, 1.25, 0.25))),
      "the two wrap quads really differ at uv u=1.25")

# --- background mask + centroid/bbox ------------------------------------------------------
bg = pngs[0](2, 2)
def mask_of(px):
    m = []
    for y in range(want_h):
        for x in range(want_w):
            p = px(x, y)
            if lum(p) > 40.0 and max(abs(p[i] - bg[i]) for i in range(3)) > 25:
                m.append((x, y))
    return m

def centroid(m):
    return (sum(p[0] for p in m) / len(m), sum(p[1] for p in m) / len(m))

def bbox(m):
    xs = [p[0] for p in m]; ys = [p[1] for p in m]
    return (min(xs), min(ys), max(xs), max(ys))

# --- S6-B Move: logged pose drives the expected centroid; md5 clamp checks ----------------
for t in (2, 3, 4):
    d = frames_log[t]
    pn = pose_node(d)
    sx, sy = project(vec(d["cam"]), float(d["fov"]), pn["pos"][0], pn["pos"][1])
    m = mask_of(pngs[t]); cx, cy = centroid(m)
    print("   Move t=%s pose.x=%.2f expected px %.1f measured %.1f (%d px)"
          % (d["time"], pn["pos"][0], sx, cx, len(m)))
    check(abs(cx - sx) <= 3.0, "Move t=%s centroid x follows the posed translation: %.1f ~ %.1f" % (d["time"], cx, sx))
    check(abs(cy - sy) <= 3.0, "Move t=%s centroid y stays on the model: %.1f ~ %.1f" % (d["time"], cy, sy))
cx2 = centroid(mask_of(pngs[2]))[0]
cx3 = centroid(mask_of(pngs[3]))[0]
cx4 = centroid(mask_of(pngs[4]))[0]
check(cx2 + 50.0 <= cx3 <= cx4 - 50.0,
      "Move centroid travels left->middle->right: %.1f -> %.1f -> %.1f" % (cx2, cx3, cx4))
check(pose_node(frames_log[5])["pos"][0] == 1.0, "Move t=1.5 clamps the logged pose to x=1")
check(pose_node(frames_log[6])["pos"][0] == -1.0, "Move t=-0.5 clamps the logged pose to x=-1")
check(frame_md5(5) == frame_md5(4), "Move beyond the end is md5-identical to t=1 (%s)" % frame_md5(4))
check(frame_md5(6) == frame_md5(2), "Move negative time is md5-identical to t=0 (%s)" % frame_md5(2))
check(frames_log[7].get("pick") == "name" and frame_md5(7) == frame_md5(3),
      "Move t=0.5 selected by name is md5-identical to the index pick (%s)" % frame_md5(3))

# --- S6-B Spin: slerp midpoint pose + analytic rotated bbox + visible change ----------------
sz = float(frames_log[8]["quad"].split("x")[0]); sh = float(frames_log[8]["quad"].split("x")[1])
ppu = (want_h / 2.0) / (float(frames_log[8]["cam"][-1]) * math.tan(math.radians(float(frames_log[8]["fov"])) / 2.0))
for t, want_ang in ((8, 0.0), (9, math.pi / 4.0)):
    d = frames_log[t]
    pn = pose_node(d)
    ang = pn["rot"][2]
    print("   Spin t=%s logged rot.z=%.5f rad (want %.5f)" % (d["time"], ang, want_ang))
    check(abs(ang - want_ang) <= 0.02, "Spin t=%s pose is the expected slerp rotation (%.3f ~ %.3f)" % (d["time"], ang, want_ang))
    m = mask_of(pngs[t]); x0, y0, x1, y1 = bbox(m)
    ew = (sz * abs(math.cos(ang)) + sh * abs(math.sin(ang))) * ppu
    eh = (sz * abs(math.sin(ang)) + sh * abs(math.cos(ang))) * ppu
    got_w = x1 - x0 + 1; got_h = y1 - y0 + 1
    print("   Spin t=%s bbox %dx%d want %.1fx%.1f" % (d["time"], got_w, got_h, ew, eh))
    check(abs(got_w - ew) <= 5.0 and abs(got_h - eh) <= 5.0,
          "Spin t=%s bbox matches the rotated rectangle formula" % d["time"])
diff = sum(1 for y in range(want_h) for x in range(want_w) if pngs[8](x, y) != pngs[9](x, y))
print("   Spin t=0 -> t=0.5 changed pixels: %d" % diff)
check(diff >= 300, "Spin t=0.5 visibly differs from t=0: %d pixels changed (>= 300)" % diff)
check(frames_log[16].get("pick") == "name" and frame_md5(16) == frame_md5(9),
      "Spin t=0.5 selected by name is md5-identical to the index pick (%s)" % frame_md5(9))

# --- S6-B Pulse: CUBICSPLINE scale + coverage area follows scale^2 --------------------------
base_cov = len(mask_of(pngs[10]))
for t, want_scale in ((10, 1.0), (11, 1.25), (12, 1.5)):
    d = frames_log[t]
    pn = pose_node(d)
    sc = pn["scale"]
    cov = len(mask_of(pngs[t]))
    ratio = cov / base_cov
    print("   Pulse t=%s logged scale=%.4f coverage=%d ratio=%.4f want %.4f"
          % (d["time"], sc, cov, ratio, want_scale * want_scale))
    check(abs(sc - want_scale) <= 5e-3, "Pulse t=%s pose scale is %.3f (got %.4f)" % (d["time"], want_scale, sc))
    if t > 10:
        want_ratio = want_scale * want_scale
        check(abs(ratio - want_ratio) <= 0.10 * want_ratio,
              "Pulse t=%s coverage scales as scale^2: %.3f ~ %.3f" % (d["time"], ratio, want_ratio))

# --- S6-B anim_tex: textures survive the animation -----------------------------------------
for t in (13, 14, 15):
    d = frames_log[t]
    pn = pose_node(d)
    center = pn["pos"]
    sx0, _ = project(vec(d["cam"]), float(d["fov"]), center[0], center[1])
    print("   animtex t=%s pose.x=%.2f screen x=%.1f" % (d["time"], center[0], sx0))
    check(abs(sx0 - (want_w / 2.0 + center[0] * ppu)) <= 0.5,
          "animtex t=%s parent translation moves the decoded screen x" % d["time"])
    factor = vec(d["lf"]); light = vec(d["color"]); dot, lc, k = lambert(d)
    for u, v, label in pts:
        sx, sy = uv_world(vec(d["cam"]), float(d["fov"]), center, float(d["quad"]), 1.0, u, v)
        got = sample_world(pngs[t], sx, sy)
        want = shade(texel_at(u, v), factor, lc, k)
        check(close(got, want), "animtex t=%s %s at uv(%.2f,%.2f): %s ~ %s"
              % (d["time"], label, u, v, got, want))
    sx, sy = uv_world(vec(d["cam"]), float(d["fov"]), center, float(d["quad"]), 1.0, 0.5, 0.5)
    got = sample_world(pngs[t], sx, sy)
    want = shade((128, 128, 128), factor, lc, k)
    check(close(got, want), "animtex t=%s grey centre %s ~ %s" % (d["time"], got, want))

# --- host logs: texture sharing / upload bytes / GLTF summary ------------------------------
tex_lines = [l for l in log if l.startswith("TEXTURE ")]
for l in tex_lines:
    print("   log: " + l)
tex_shared = [l for l in tex_lines if l.startswith("TEXTURE label=assets/gltf_tex.glb#image0 ")]
check(len(tex_shared) == 1,
      "gltf_tex image is uploaded once for 2 nodes / 2 materials: %d line(s)" % len(tex_shared))
check(any("format=Rgba8UnormSrgb" in l and "bytes=256" in l and "level0=256" in l and "mip_levels=1" in l
          for l in tex_shared),
      "the shared upload names Rgba8UnormSrgb bytes=256 level0=256 mip_levels=1")
check(len([l for l in tex_lines if l.startswith("TEXTURE label=assets/gltf_wrap.glb#image0 ")]) == 2,
      "gltf_wrap uploads the same image twice (clamp vs repeat sampler)")
check(len(tex_lines) == 4, "4 texture uploads in total (tex 1, wrap 2, anim_tex 1): %d" % len(tex_lines))

gltf_lines = [l for l in log if l.startswith("GLTF ")]
print("   GLTF summaries: %d" % len(gltf_lines))
for l in gltf_lines:
    print("     " + l)
need = {
    "assets/gltf_tex.glb": "images=1 textures=1 animations=0 duration=0",
    "assets/gltf_wrap.glb": "images=1 textures=2 animations=0 duration=0",
    "assets/gltf_anim.glb": "images=0 textures=0 animations=3 duration=1",
    "assets/gltf_anim_tex.glb": "images=1 textures=1 animations=1 duration=1",
}
for model, tail in need.items():
    line = [l for l in gltf_lines if ("path=%s " % model) in l]
    check(len(line) == 1 and tail in line[0], "GLTF summary for %s carries %s" % (model, tail))

unpadded = want_w * 4
padded = (unpadded + 255) & ~255
canvas_bytes = want_w * want_h * 4 + padded * want_h
want_tex = canvas_bytes + 4 * 256
print("   texture_bytes=%d = canvas %d + 4*256; cap=%d"
      % (res.get("texture_bytes", 0), canvas_bytes, res.get("texture_cap_bytes", 0)))
check(res.get("texture_bytes", 0) == want_tex,
      "texture_bytes is canvas + 4 one-time texture uploads (256 bytes each)")
check(res.get("texture_bytes", 0) < res.get("texture_cap_bytes", 0), "the textures fit under TEXTURE_CAP")
check(res.get("frames") == want_frames, "result.json frames=%s (want %d)" % (res.get("frames"), want_frames))
png_files = [f for f in os.listdir(art) if re.match(r"^frame_\d{4}\.png$", f)]
check(len(png_files) == want_frames, "artifacts holds %d frame PNGs (want %d)" % (len(png_files), want_frames))

print()
print("GLTFEXT PIXEL CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "S6-A/S6-B pixel and log checks"
else
  bad "S6-A/S6-B pixel and log checks failed"
fi

# ---------------------------------------------------------------------------------------------
# 7. negative fixtures: each one must fail the job with its named loader error
# ---------------------------------------------------------------------------------------------
probe_reject() { # $1 glb file name, $2 label, $3 grep pattern
  local base name sid jid verdict script
  base="$1"; name="$2"
  script="$NEG/probe_${base%.glb}.js"
  cat >"$script" <<JS
// negative probe generated by smoke_gltfext.sh: loading $base must fail the job
const cv = hw.canvas(64, 64, [0, 0, 0, 1]);
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 3], lookAt: [0, 0, 0] });
const m = hw.kit.gltf("run/gltfext_neg/$base");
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

probe_reject neg_webp_mime.glb "S7 unsupported webp mime" "image/webp"
probe_reject neg_image_uri.glb "S6-A image uri" "uri"
probe_reject neg_alpha_invalid.glb "S7 invalid alphaMode" "alphaMode"
probe_reject neg_texcoord1.glb "S7 texCoord 1 rejected" "TEXCOORD_0"
probe_reject neg_missing_texcoord.glb "S6-A missing TEXCOORD_0" "TEXCOORD_0"
probe_reject neg_anim_weights.glb "S6-B weights path" "weights"
probe_reject neg_anim_interpolation.glb "S6-B unknown interpolation" "interpolation"
probe_reject neg_anim_scale_nonuniform.glb "S6-B non-uniform world scale" "uniform world scale"
probe_reject neg_texture_budget.glb "S6-A embedded texture budget" "texture_budget_exceeded: glb run/gltfext_neg/neg_texture_budget.glb needs 134217728 bytes for 2 texture(s).*cap is 134217728 bytes"

# --- 8. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
echo "   md5 t0=$(md5 -q "$OUT/frame_0000.png") t1=$(md5 -q "$OUT/frame_0001.png") t4=$(md5 -q "$OUT/frame_0004.png") t5=$(md5 -q "$OUT/frame_0005.png")"
if [ "$fails" -eq 0 ]; then
  echo "GLTFEXT SMOKE OK"
  exit 0
fi
echo "GLTFEXT SMOKE FAILED ($fails check(s))"
exit 1