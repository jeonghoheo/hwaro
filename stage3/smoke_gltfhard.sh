#!/usr/bin/env bash
# stage3 gltfhard smoke — Stage 6 hardening: external Khronos assets + mipmap render evidence.
#
#   frames 0..4 (320x240, one job, rendered twice for determinism):
#     (1) assets/BoxTextured.glb (Khronos BoxTextured, palette PNG 256x256, minFilter 9986):
#         real rendered frame with foreground pixels and many colours; GLTF summary images=1
#         textures=1 animations=0 duration=0; TEXTURE log label=assets/BoxTextured.glb#image0
#         mip_levels=9 format=Rgba8UnormSrgb bytes=349524 level0=262144; result texture_bytes =
#         canvas + 349524. This frame is the rendered glTF *Mipmap* sampler evidence.
#     (2) assets/BoxAnimated.glb (one unnamed animation, duration ~3.70833 s): frames at
#         t=0, 1.25 (rotation key start), 1.875 (rotation midpoint), end; host-sampled pose is
#         checked against the GLB channel keys/formulas (LINEAR translation, slerp rotation),
#         projected mesh bounds from logged pose/camera match the rendered foreground bbox,
#         material colours match logged light + GLB baseColorFactor, and frames visibly change.
#   determinism: 5/5 PNG md5 identical across two renders (ffprobe frames=5, result.json).
#
# Scope: writes only run/gltfhard* and artifacts/gltfhard. Existing smokes/assets untouched;
# daemon stopped with the shutdown op.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/gltfhard_scene.js
DRUN=run/gltfhard
SOCK="$ROOT/run/gltfhard.sock"
DLOG=run/gltfhard_daemon.log
OUT=artifacts/gltfhard
W=320
H=240
FRAMES=5
SEED=20260103

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 gltfhard smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/gltfhard_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/gltfhard_build.log)"
  echo "== GLTFHARD SMOKE FAILED: build"
  exit 1
fi

# --- 1. own namespace only --------------------------------------------------
rm -rf "$OUT" "$DRUN"
rm -f "$SOCK" "$DLOG"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT, $DRUN rebuilt (other artifacts untouched)"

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
  echo "== GLTFHARD SMOKE FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

create_session() { # $1 script path, $2 w, $3 h, $4 frames -> session id
  local req
  req=$(python3 - "$1" "$2" "$3" "$4" <<'PY'
import json, sys
print(json.dumps({
    "op": "create_session",
    "script": open(sys.argv[1]).read(),
    "seed": 20260103,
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
    echo "== GLTFHARD SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== GLTFHARD SMOKE FAILED: submit"
    exit 1
  fi
  WAIT=$("$CLIENT" wait "$JID" 600)
  if printf '%s' "$WAIT" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done: $WAIT"
  else
    bad "pass $i render did not finish done: $WAIT (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -12 "$DLOG")"
    echo "== GLTFHARD SMOKE FAILED: render"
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
# 5. host-log, pose-math, projection and pixel checks
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY' | tee run/gltfhard_checks.log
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

def vec(s):
    return [float(v) for v in s.split(",")]

def close(p, want, tol=4):
    return all(abs(a - b) <= tol for a, b in zip(p, want))

def tokens(line):
    d = {}
    for tok in line.split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k] = v
    return d

def parse_pose(s):
    out = {}
    for spec in s.split(";"):
        parts = spec.split(":")
        name = parts[0]
        node = {}
        for tok in parts[1:]:
            if "=" not in tok:
                continue
            k, v = tok.split("=", 1)
            if k in ("pos", "rot"):
                node[k] = vec(v)
            elif k == "scale":
                node[k] = vec(v) if "," in v else float(v)
        out[name] = node
    return out

res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []

# --- assets are the committed external GLBs (unchanged bytes) -------------------------------
for name, want in (("BoxTextured.glb", "81b635f879b8095e5eba7d255cabb3ab"),
                   ("BoxAnimated.glb", "98dc0ea4fd7fd556ff1c250d5dd2087b")):
    got = md5(os.path.join("assets", name))
    check(got == want, "assets/%s md5 preserved: %s" % (name, got))

# --- GLTF summaries + TEXTURE upload log ----------------------------------------------------
gltf_lines = [l for l in log if l.startswith("GLTF ")]
print("   GLTF summaries: %d" % len(gltf_lines))
for l in gltf_lines:
    print("     " + l)
tex_lines = [l for l in log if l.startswith("TEXTURE ")]
for l in tex_lines:
    print("   log: " + l)
def gltf_summary(model):
    hits = [l for l in gltf_lines if ("path=%s " % model) in l]
    return tokens(hits[0]) if len(hits) == 1 else None
ts = gltf_summary("assets/BoxTextured.glb")
check(ts is not None and ts.get("images") == "1" and ts.get("textures") == "1" and
      ts.get("animations") == "0" and float(ts.get("duration", "-1")) == 0.0 and
      int(ts.get("bytes", "0")) == 5956,
      "GLTF summary for assets/BoxTextured.glb: bytes=5956 images=1 textures=1 animations=0 duration=0")
ans = gltf_summary("assets/BoxAnimated.glb")
check(ans is not None and ans.get("images") == "0" and ans.get("textures") == "0" and
      ans.get("animations") == "1" and abs(float(ans.get("duration", "-1")) - 3.70833) < 1e-3 and
      int(ans.get("bytes", "0")) == 11944,
      "GLTF summary for assets/BoxAnimated.glb: bytes=11944 images=0 textures=0 animations=1 duration~3.70833")

check(len(tex_lines) == 1, "exactly one TEXTURE upload (BoxTextured image0): %d" % len(tex_lines))
tw = [l for l in tex_lines if l.startswith("TEXTURE label=assets/BoxTextured.glb#image0 ")]
check(len(tw) == 1, "TEXTURE label=assets/BoxTextured.glb#image0")
if tw:
    for field in ("format=Rgba8UnormSrgb", "mip_levels=9", "bytes=349524", "level0=262144"):
        check(field in tw[0], "TEXTURE line carries %s" % field)
canvas_bytes = want_w * want_h * 4 + (((want_w * 4 + 255) & ~255) * want_h)
want_tex = canvas_bytes + 349524
check(res.get("texture_bytes", 0) == want_tex,
      "texture_bytes=%s = canvas %d + 349524" % (res.get("texture_bytes"), canvas_bytes))
check(res.get("texture_bytes", 0) < res.get("texture_cap_bytes", 0),
      "mip-textured job fits under TEXTURE_CAP (%s < %s)" % (res.get("texture_bytes"), res.get("texture_cap_bytes")))
check(res.get("frames") == want_frames, "result.json frames=%s (want %d)" % (res.get("frames"), want_frames))
png_files = [f for f in os.listdir(art) if re.match(r"^frame_\d{4}\.png$", f)]
check(len(png_files) == want_frames, "artifacts holds %d frame PNGs (want %d)" % (len(png_files), want_frames))

# --- parse every GLTFHARD line --------------------------------------------------------------
frames_log = {}
for l in log:
    if not l.startswith("GLTFHARD t="):
        continue
    d = tokens(l)
    frames_log[int(d["t"])] = d
check(sorted(frames_log) == list(range(want_frames)),
      "host logged one GLTFHARD line per frame 0..%d: %s" % (want_frames - 1, sorted(frames_log)))

pngs = {}
for t in range(want_frames):
    p = os.path.join(art, "frame_%04d.png" % t)
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    pngs[t] = px

def frame_md5(t):
    return md5(os.path.join(art, "frame_%04d.png" % t))

def mask_of(px, bg):
    m = []
    for y in range(want_h):
        for x in range(want_w):
            p = px(x, y)
            if max(abs(p[i] - bg[i]) for i in range(3)) > 25:
                m.append((x, y))
    return m

def centroid(m):
    return (sum(p[0] for p in m) / len(m), sum(p[1] for p in m) / len(m))

def bbox(m):
    xs = [p[0] for p in m]; ys = [p[1] for p in m]
    return (min(xs), min(ys), max(xs), max(ys))

def changed(a, b):
    return sum(1 for y in range(want_h) for x in range(want_w) if a(x, y) != b(x, y))

# --- BoxTextured rendered frame (mipmap sampler evidence) -----------------------------------
d0 = frames_log.get(0)
check(d0 is not None and d0.get("kind") == "textured" and d0.get("model") == "assets/BoxTextured.glb",
      "t=0 is the assets/BoxTextured.glb rendered frame")
bg0 = pngs[0](2, 2)
clear0 = tuple(int(round(v * 255.0)) for v in vec(d0["clear"]))
print("   BoxTextured clear px=%s (scene clear %s)" % (bg0, clear0))
check(close(bg0, clear0, 3), "background corner matches the logged clear colour: %s ~ %s" % (bg0, clear0))
for cx_, cy_ in ((want_w - 3, 2), (2, want_h - 3), (want_w - 3, want_h - 3)):
    check(close(pngs[0](cx_, cy_), bg0, 2), "background corner (%d,%d) equals clear %s" % (cx_, cy_, bg0))
m0 = mask_of(pngs[0], bg0)
cov0 = len(m0)
cols0 = set(pngs[0](x, y) for x, y in m0)
chroma0 = [c for c in cols0 if max(c) - min(c) >= 20]
bx0 = bbox(m0); ct0 = centroid(m0)
print("   BoxTextured foreground=%d px, distinct_colours=%d, chromatic=%d, bbox=%s centroid=(%.1f,%.1f)"
      % (cov0, len(cols0), len(chroma0), bx0, ct0[0], ct0[1]))
check(cov0 >= 1500, "BoxTextured frame is not background-only: %d foreground pixels (>= 1500)" % cov0)
check(len(cols0) >= 16, "BoxTextured frame has many foreground colours: %d distinct (>= 16)" % len(cols0))
check(len(chroma0) >= 4, "BoxTextured palette keeps non-grey colours: %d chromatic values (>= 4)" % len(chroma0))
check(abs(ct0[0] - want_w / 2.0) <= 8.0 and abs(ct0[1] - want_h / 2.0) <= 8.0,
      "BoxTextured foreground centroid sits on the logged camera axis: (%.1f,%.1f) ~ (%d,%d)"
      % (ct0[0], ct0[1], want_w // 2, want_h // 2))
check(50 <= bx0[2] - bx0[0] + 1 <= 140 and 50 <= bx0[3] - bx0[1] + 1 <= 140,
      "BoxTextured projected box bbox is plausible: %dx%d" % (bx0[2] - bx0[0] + 1, bx0[3] - bx0[1] + 1))

# --- GLB helpers for BoxAnimated math -------------------------------------------------------
def parse_glb(path):
    data = open(path, "rb").read()
    jlen = struct.unpack("<I", data[12:16])[0]
    doc = json.loads(data[20:20 + jlen])
    bin_off = 20 + jlen + 8
    return doc, data[bin_off:]

doc, binb = parse_glb("assets/BoxAnimated.glb")

COMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
def acc_values(ai):
    a = doc["accessors"][ai]
    bv = doc["bufferViews"][a["bufferView"]]
    n = COMP[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    vals = struct.unpack_from("<" + "f" * (a["count"] * n), binb, off)
    if n == 1:
        return list(vals)
    return [list(vals[i * n:(i + 1) * n]) for i in range(a["count"])]

def normalize(v):
    l = math.sqrt(sum(x * x for x in v))
    return [x / l for x in v] if l > 1e-8 else [0.0, 0.0, 0.0, 1.0]

def slerp_quat(a, b, u):
    a = normalize(a); b = normalize(b)
    dot = sum(a[i] * b[i] for i in range(4))
    if dot < 0.0:
        b = [-x for x in b]; dot = -dot
    if dot > 0.9995:
        return normalize([a[i] + (b[i] - a[i]) * u for i in range(4)])
    theta = math.acos(max(-1.0, min(1.0, dot)))
    sin_t = math.sin(theta)
    if abs(sin_t) < 1e-8:
        return a
    wa = math.sin((1.0 - u) * theta) / sin_t
    wb = math.sin(u * theta) / sin_t
    return normalize([a[i] * wa + b[i] * wb for i in range(4)])

def eval_linear3(t, times, outs):
    if t < times[0]: return list(outs[0])
    if t >= times[-1]: return list(outs[-1])
    i = 0
    while i + 1 < len(times) and times[i + 1] <= t:
        i += 1
    if i >= len(times) - 1: return list(outs[-1])
    dt = times[i + 1] - times[i]
    u = (t - times[i]) / dt if dt > 0 else 0.0
    return [outs[i][c] + (outs[i + 1][c] - outs[i][c]) * u for c in range(3)]

def eval_slerp4(t, times, outs):
    if t < times[0]: return normalize(outs[0])
    if t >= times[-1]: return normalize(outs[-1])
    i = 0
    while i + 1 < len(times) and times[i + 1] <= t:
        i += 1
    if i >= len(times) - 1: return normalize(outs[-1])
    dt = times[i + 1] - times[i]
    u = (t - times[i]) / dt if dt > 0 else 0.0
    return slerp_quat(outs[i], outs[i + 1], u)

anim = doc["animations"][0]
chan = {}
for ch in anim["channels"]:
    path = ch["target"]["path"]
    smp = anim["samplers"][ch["sampler"]]
    times = acc_values(smp["input"])
    outs = acc_values(smp["output"])
    chan[path] = (ch["target"]["node"], times, outs, smp.get("interpolation", "LINEAR"))
check(sorted(chan) == ["rotation", "translation"] and chan["rotation"][0] == 2 and
      chan["translation"][0] == 0,
      "BoxAnimated animation 0 drives node 2 rotation and node 0 translation")
rot_times, rot_outs = chan["rotation"][1], chan["rotation"][2]
tr_times, tr_outs = chan["translation"][1], chan["translation"][2]
check(rot_times == [1.25, 2.5] and abs(max(tr_times) - 3.70833) < 1e-3,
      "channel keys match the sample asset: rotation 1.25..2.5, translation 0..3.70833")

def quat_rows(q):
    x, y, z, w = normalize(q)
    return [
        [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
        [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
        [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)],
    ]

def rot_basis(rot):
    sx, cx = math.sin(rot[0]), math.cos(rot[0])
    sy, cy = math.sin(rot[1]), math.cos(rot[1])
    sz, cz = math.sin(rot[2]), math.cos(rot[2])
    return [
        [cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx],
        [cx * sz, cx * cz, -sx],
        [-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx],
    ]

def mat_diff(a, b):
    return max(abs(a[r][c] - b[r][c]) for r in range(3) for c in range(3))

def projector(d):
    cam = vec(d["cam"]); look = vec(d["look"]); fovy = math.radians(float(d["fov"]))
    f = normalize([look[i] - cam[i] for i in range(3)])
    up = [0.0, 1.0, 0.0]
    s = normalize([f[1] * up[2] - f[2] * up[1], f[2] * up[0] - f[0] * up[2], f[0] * up[1] - f[1] * up[0]])
    u = [s[1] * f[2] - s[2] * f[1], s[2] * f[0] - s[0] * f[2], s[0] * f[1] - s[1] * f[0]]
    tf = math.tan(fovy / 2.0)
    def proj(p):
        rel = [p[i] - cam[i] for i in range(3)]
        xv = sum(s[i] * rel[i] for i in range(3))
        yv = sum(u[i] * rel[i] for i in range(3))
        zv = sum(f[i] * rel[i] for i in range(3))
        return (want_w / 2.0 + xv * (want_h / 2.0) / (tf * zv),
                want_h / 2.0 - yv * (want_h / 2.0) / (tf * zv))
    return proj

mesh_pts = {}
def positions_for_mesh(mi):
    if mi not in mesh_pts:
        prim = doc["meshes"][mi]["primitives"][0]
        a = doc["accessors"][prim["attributes"]["POSITION"]]
        bv = doc["bufferViews"][a["bufferView"]]
        stride = bv.get("byteStride", 12)
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        pts = []
        for i in range(a["count"]):
            pts.append(struct.unpack_from("<fff", binb, off + i * stride))
        mesh_pts[mi] = pts
    return mesh_pts[mi]

def material_factor_for_node(node_idx):
    mi = doc["nodes"][node_idx]["mesh"]
    mat = doc["materials"][doc["meshes"][mi]["primitives"][0]["material"]]
    return mat["pbrMetallicRoughness"]["baseColorFactor"][:3]

def lambert(d, normal):
    dr = vec(d["dir"]); lc = vec(d["color"])
    ln = math.sqrt(sum(v * v for v in dr)) or 1.0
    dot = sum(dr[i] * normal[i] for i in range(3)) / ln
    amb = float(d["ambient"]); inten = float(d["intensity"])
    k = amb + (1.0 - amb) * max(0.0, dot) * inten
    return lc, k

def shade_solid(factor, lc, k):
    return tuple(int(round(255.0 * min(1.0, max(0.0, factor[i] * lc[i] * k)))) for i in range(3))

# --- BoxAnimated pose math + rendered bbox/colour for each animated frame ------------------
ANIM_NOTES = {1: "start", 2: "rot-start", 3: "rot-mid", 4: "end"}
anim_masks = {}
for t in range(1, want_frames):
    d = frames_log[t]
    check(d.get("kind") == "anim" and d.get("model") == "assets/BoxAnimated.glb" and
          d.get("anim") == "0", "t=%d is an assets/BoxAnimated.glb host-sampled pose frame" % t)
    time = float(d["time"])
    exp_tr = eval_linear3(time, tr_times, tr_outs)
    exp_q = eval_slerp4(time, rot_times, rot_outs)
    exp_R = quat_rows(exp_q)
    poses = parse_pose(d.get("nodes", ""))
    check(sorted(poses) == ["node2/0", "node3/0"],
          "t=%d logs both host-sampled nodes: %s" % (t, sorted(poses)))
    if "node2/0" in poses and "node3/0" in poses:
        n3, n2 = poses["node3/0"], poses["node2/0"]
        pos_err = max(abs(n2["pos"][i] - exp_tr[i]) for i in range(3))
        rot_err = mat_diff(rot_basis(n2["rot"]), exp_R)
        s2 = n2["scale"] if isinstance(n2["scale"], (int, float)) else n2["scale"][0]
        pos3 = max(abs(v) for v in n3["pos"])
        rot3 = mat_diff(rot_basis(n3["rot"]), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        s3 = n3["scale"] if isinstance(n3["scale"], (int, float)) else n3["scale"][0]
        print("   anim t=%d time=%.5f pos=%s rot_err=%.2e pos_err=%.2e" %
              (t, time, ["%.4f" % v for v in n2["pos"]], rot_err, pos_err))
        check(pos_err <= 2e-3 and abs(s2 - 1.0) <= 1e-3 and s2 > 0.0,
              "t=%d node2 pose matches LINEAR translation + slerp rotation keys (err %.2e)" % (t, pos_err))
        check(rot_err <= 2e-3, "t=%d node2 logged rot reconstructs the slerped rotation (matrix err %.2e)"
              % (t, rot_err))
        check(pos3 <= 2e-3 and rot3 <= 2e-3 and abs(s3 - 1.0) <= 1e-3,
              "t=%d static node3 pose is identity translation/rotation/scale" % t)

        # expected projected bbox from logged pose + camera + GLB positions
        proj = projector(d)
        xs, ys = [], []
        for name, ps in poses.items():
            nidx = int(re.match(r"node(\d+)/", name).group(1))
            R = rot_basis(ps["rot"])
            sc = ps["scale"] if isinstance(ps["scale"], (int, float)) else ps["scale"][0]
            for p in positions_for_mesh(doc["nodes"][nidx]["mesh"]):
                wp = [ps["pos"][r] + sc * sum(R[r][c] * p[c] for c in range(3)) for r in range(3)]
                sx, sy = proj(wp)
                xs.append(sx); ys.append(sy)
        exp_bbox = (math.floor(min(xs)), math.floor(min(ys)), math.ceil(max(xs)), math.ceil(max(ys)))
        bg = pngs[t](2, 2)
        clear_t = tuple(int(round(v * 255.0)) for v in vec(d["clear"]))
        m = mask_of(pngs[t], bg)
        anim_masks[t] = m
        got_bbox = bbox(m)
        ct = centroid(m)
        print("   anim t=%d pose-projected bbox=%s rendered bbox=%s centroid=(%.1f,%.1f) fg=%d"
              % (t, exp_bbox, got_bbox, ct[0], ct[1], len(m)))
        check(len(m) >= 1500, "t=%d animated frame has foreground: %d px (>= 1500)" % (t, len(m)))
        check(all(abs(got_bbox[i] - exp_bbox[i]) <= 4 for i in range(4)),
              "t=%d rendered bbox matches the pose-projected mesh bounds (tol 4px)" % t)
        check(abs(ct[0] - want_w / 2.0) <= 6.0,
              "t=%d foreground centroid x stays on the model axis: %.1f" % (t, ct[0]))

        # outer front-face pixel from logged light + GLB baseColorFactor (node3, local (0,0,0.5))
        nidx3 = 3
        R3 = rot_basis(n3["rot"])
        sc3 = n3["scale"] if isinstance(n3["scale"], (int, float)) else n3["scale"][0]
        pw = [n3["pos"][r] + sc3 * sum(R3[r][c] * [0.0, 0.0, 0.5][c] for c in range(3)) for r in range(3)]
        sx, sy = proj(pw)
        lc, k = lambert(d, [0.0, 0.0, 1.0])
        want_px = shade_solid(material_factor_for_node(nidx3), lc, k)
        got_px = pngs[t](int(round(sx)), int(round(sy)))
        print("   anim t=%d outer face px(%d,%d)=%s want %s k=%.4f" %
              (t, round(sx), round(sy), got_px, want_px, k))
        check(close(got_px, want_px, 8),
              "t=%d outer box front face pixel matches logged light x GLB baseColorFactor: %s ~ %s"
              % (t, got_px, want_px))

        # inner front-face pixel at the rotation-start frame (t=1.25, identity rotation)
        if ANIM_NOTES[t] == "rot-start":
            nidx2 = 2
            R2 = rot_basis(n2["rot"])
            sc2 = n2["scale"] if isinstance(n2["scale"], (int, float)) else n2["scale"][0]
            local = [0.0, 0.0, 0.33504]
            pw2 = [n2["pos"][r] + sc2 * sum(R2[r][c] * local[c] for c in range(3)) for r in range(3)]
            sx2, sy2 = proj(pw2)
            want_px2 = shade_solid(material_factor_for_node(nidx2), lc, k)
            got_px2 = pngs[t](int(round(sx2)), int(round(sy2)))
            print("   anim t=%d inner face px(%d,%d)=%s want %s" %
                  (t, round(sx2), round(sy2), got_px2, want_px2))
            check(close(got_px2, want_px2, 8),
                  "t=%d inner box front face pixel matches logged light x GLB baseColorFactor: %s ~ %s"
                  % (t, got_px2, want_px2))

# --- animation visibly changes the rendered frames (measured pixel diffs) ------------------
d01 = changed(pngs[0], pngs[1])
d12 = changed(pngs[1], pngs[2])
d23 = changed(pngs[2], pngs[3])
d34 = changed(pngs[3], pngs[4])
print("   changed pixels: t0->t1=%d t1->t2=%d t2->t3=%d t3->t4=%d" % (d01, d12, d23, d34))
check(d01 >= 300, "translation start->rot-start visibly moves the inner box: %d px changed" % d01)
check(d12 >= 150, "slerp rotation midpoint changes the rendered pose: %d px changed" % d12)
check(d34 >= 300, "end frame returns the inner box and changes pixels: %d px changed" % d34)
check(frame_md5(0) != frame_md5(1) and frame_md5(1) != frame_md5(2) and frame_md5(2) != frame_md5(3),
      "animated pose frames have distinct PNG md5s")
print("   md5 t0..t4: " + " ".join(frame_md5(t) for t in range(want_frames)))

print()
print("GLTFHARD CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "gltfhard log, pose, projection and pixel checks"
else
  bad "gltfhard log, pose, projection and pixel checks failed"
fi

# --- 6. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
echo "   md5 t0=$(md5 -q "$OUT/frame_0000.png") t1=$(md5 -q "$OUT/frame_0001.png") t2=$(md5 -q "$OUT/frame_0002.png") t3=$(md5 -q "$OUT/frame_0003.png") t4=$(md5 -q "$OUT/frame_0004.png")"
if [ "$fails" -eq 0 ]; then
  echo "GLTFHARD SMOKE OK"
  exit 0
fi
echo "GLTFHARD SMOKE FAILED ($fails check(s))"
exit 1
