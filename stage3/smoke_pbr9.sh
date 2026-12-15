#!/usr/bin/env bash
# stage3 pbr9 smoke — Stage 9 acceptance path: opt-in GGX PBR, 4 lights, hemisphere IBL,
# sortBlend, maskShadow.
#
#   frames 0..18 (320x240, one job, rendered twice for determinism):
#     (0) legacy roughness grid, Stage 7 approximation reference
#     (1) ggx roughness grid, 8 patches vs independent Python GGX reference
#     (2..5) GGX pure-specular peaks at the 4 roughness bands (monotonic decrease)
#     (6) GGX main + 2 additional lights (sum reference)
#     (7..8) IBL only, sky-side vs ground-side tilted quad (pixel difference >= 20)
#     (9..10) IBL intensity 0 control (up/down probe difference 0)
#     (11..12) sortBlend=true near/far orders -> identical PNG; composite formula
#     (13..14) sortBlend=false near/far orders -> different PNG
#     (15..16) BLEND quads over wall, shadow off/on -> covered pixels unchanged
#     (17..18) MASK over wall, shadow on, maskShadow false/true -> shadowed cutout view
#   host log: 1x PBR9_UNIFORM bytes=480 slot_align=512 ualign=256; PBR9 mode=... per change.
#   negatives: 6 bad hw.kit.pbr calls fail with their named error; daemon survives.
#   perf: 320x240 8 frames GGX(4 lights+IBL) vs OFF, 3 repeats, render_ms median ratio <= 2.0.
#
# Scope: writes only run/pbr9* and artifacts/pbr9 (plus regenerating the deterministic assets).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/pbr9_scene.js
DRUN=run/pbr9_root
SOCK="$ROOT/run/pbr9.sock"
DLOG=run/pbr9_daemon.log
NEG=run/pbr9_neg
OUT=artifacts/pbr9
W=320
H=240
FRAMES=19
SEED=20260215

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 pbr9 smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/pbr9_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/pbr9_build.log)"
  tail -20 run/pbr9_build.log || true
  echo "== PBR9 SMOKE FAILED: build"
  exit 1
fi

# --- 1. own namespace only --------------------------------------------------
rm -rf "$OUT" "$DRUN" "$NEG"
rm -f "$SOCK" "$DLOG"
mkdir -p "$OUT" "$DRUN" "$NEG"
ok "clean: $OUT, $DRUN, $NEG rebuilt (other artifacts untouched)"

# --- 2. fixtures: regenerate deterministic assets ---------------------------
if python3 tools/make_gltf_fixtures.py >run/pbr9_fixtures.log 2>&1 \
   && [ -s assets/gltf_pbr9_roughness.glb ] \
   && [ -s assets/gltf_pbr9_blend2.glb ] \
   && [ -s assets/gltf_pbr9_mask_shadow.glb ]; then
  ok "fixtures: deterministic positives regenerated (3 new gltf_pbr9_* present)"
else
  bad "fixture generator failed (see run/pbr9_fixtures.log)"
  tail -20 run/pbr9_fixtures.log || true
  echo "== PBR9 SMOKE FAILED: fixtures"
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
  echo "== PBR9 SMOKE FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

create_session() { # $1 script path, $2 w, $3 h, $4 frames, $5 seed -> session id
  local req
  req=$(python3 - "$1" "$2" "$3" "$4" "$5" <<'PY'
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

# --- 4. main scene twice: determinism needs two identical renders -----------
J1=""
J2=""
for i in 1 2; do
  SID=$(create_session "$SCENE" "$W" "$H" "$FRAMES" "$SEED")
  if [ -z "$SID" ]; then
    bad "create_session rejected on pass $i"
    echo "== PBR9 SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== PBR9 SMOKE FAILED: submit"
    exit 1
  fi
  WAIT=$("$CLIENT" wait "$JID" 300 || true)
  if printf '%s' "$WAIT" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done: $WAIT"
  else
    bad "pass $i render did not finish done: $WAIT (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -12 "$DLOG")"
    echo "== PBR9 SMOKE FAILED: render"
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

# --- 5. performance runs: 3x GGX (4 lights+IBL) vs 3x OFF, 8 frames ---------
for i in 1 2 3; do
  for mode in ggx off; do
    if [ "$mode" = "ggx" ]; then PSEED=9101; else PSEED=9102; fi
    PSID=$(create_session "$SCENE" "$W" "$H" 8 "$PSEED")
    if [ -z "$PSID" ]; then
      bad "perf create_session rejected ($mode $i)"
      continue
    fi
    PJID=$(submit_session "$PSID")
    if [ -z "$PJID" ]; then
      bad "perf submit rejected ($mode $i)"
      continue
    fi
    PWAIT=$("$CLIENT" wait "$PJID" 300 || true)
    if printf '%s' "$PWAIT" | grep -q 'status=done'; then
      cp "$DRUN/artifacts/$PJID/result.json" "$OUT/perf_${mode}_${i}.json"
      ok "perf $mode#$i job=$PJID render_ms=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["render_ms"])' "$OUT/perf_${mode}_${i}.json")"
    else
      bad "perf $mode#$i did not finish done: $PWAIT (status: $(job_status "$PJID"))"
    fi
  done
done

# ---------------------------------------------------------------------------------------------
# 6. host-log, pixel, formula, blend, mask and perf checks
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY' | tee run/pbr9_checks.log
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

def close(p, want, tol=3):
    return all(abs(a - b) <= tol for a, b in zip(p, want))

def norm(v):
    l = math.sqrt(sum(x * x for x in v))
    return [x / l for x in v] if l > 1e-12 else [0.0, 0.0, 0.0]

def dot(a, b):
    return sum(x * y for x, y in zip(a, b))

def add(a, b):
    return [a[i] + b[i] for i in range(len(a))]

def sub(a, b):
    return [a[i] - b[i] for i in range(len(a))]

def mul(a, s):
    return [x * s for x in a]

def mix(a, b, t):
    return [a[i] * (1.0 - t) + b[i] * t for i in range(len(a))]

def q8(x):
    return int(round(255.0 * min(1.0, max(0.0, x))))

def q8v(v):
    return tuple(q8(c) for c in v)

def srgb_to_linear(v):
    c = v / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

# fixed camera (0,0,3.2), fov 50, 320x240
CAM = [0.0, 0.0, 3.2]
FOV = 50.0
PPU = (want_h / 2.0) / (3.2 * math.tan(math.radians(FOV) / 2.0))
TAN_H = math.tan(math.radians(FOV) / 2.0)

def world_at_pixel(px, py):
    return [((px + 0.5) - want_w / 2.0) / PPU, (want_h / 2.0 - (py + 0.5)) / PPU, 0.0]

# fallback flat normal texture (128,128,255) decoded linear and mapped through the TBN path:
# image value 128/255*2-1 = 0.0039215..., 255 -> 1.0, normalized
NM_FLAT = norm([128.0 / 255.0 * 2.0 - 1.0, 128.0 / 255.0 * 2.0 - 1.0, 255.0 / 255.0 * 2.0 - 1.0])

def mapped_normal(theta=0.0):
    # local quad: T=+X (u right), B=-local Y (v down), n0=+local Z; rotate about X by theta
    c, s = math.cos(theta), math.sin(theta)
    T = [1.0, 0.0, 0.0]
    B = [0.0, -c, -s]
    n0 = [0.0, -s, c]
    pert = [T[i] * NM_FLAT[0] + B[i] * NM_FLAT[1] + n0[i] * NM_FLAT[2] for i in range(3)]
    return norm(pert)

N_FLAT = mapped_normal(0.0)

# 8x8 metallicRoughness fixture texture: G roughness columns, B metallic rows (top 0 / bottom 255)
MR_G = [26, 26, 89, 89, 166, 166, 255, 255]

def mr_texel(u, v):
    col = min(7, max(0, int(math.floor(u * 8.0))))
    row = min(7, max(0, int(math.floor(v * 8.0))))
    return MR_G[col] / 255.0, (0.0 if row < 4 else 1.0)

def shade_ggx(wpos, n, base, metallic, rough, light_dir, light_color=(1, 1, 1),
              light_int=1.0, ambient=0.25, extras=None, ibl_int=0.0,
              sky=(1, 1, 1), ground=(0.25, 0.25, 0.25), occ=1.0, em=(0, 0, 0)):
    r = min(max(rough, 0.04), 1.0)
    a = r * r
    a2 = a * a
    f0 = [0.04 * (1.0 - metallic) + base[i] * metallic for i in range(3)]
    V = norm(sub(CAM, wpos))
    ndotv = max(dot(n, V), 0.0)
    def one(ldir, lcol, vis=1.0):
        L = norm(ldir)
        ndotl = max(dot(n, L), 0.0)
        if ndotl <= 0.0 or ndotv <= 0.0:
            return [0.0, 0.0, 0.0]
        H = norm(add(L, V))
        ndoth = max(dot(n, H), 0.0)
        vdoth = max(dot(V, H), 0.0)
        dd = max(ndoth * ndoth * (a2 - 1.0) + 1.0, 1e-6)
        D = a2 / (3.14159265 * dd * dd)
        k = (r + 1.0) * (r + 1.0) / 8.0
        g1l = ndotl / (ndotl * (1.0 - k) + k)
        g1v = ndotv / (ndotv * (1.0 - k) + k)
        G = g1l * g1v
        F = [f0[i] + (1.0 - f0[i]) * ((1.0 - vdoth) ** 5.0) for i in range(3)]
        diff = [(1.0 - F[i]) * (1.0 - metallic) * base[i] / 3.14159265 for i in range(3)]
        spec = [D * G * F[i] / max(4.0 * ndotl * ndotv, 1e-6) for i in range(3)]
        return [(diff[i] + spec[i]) * lcol[i] * ndotl * vis for i in range(3)]
    direct = one(light_dir, mul(light_color, light_int), 1.0)
    if extras:
        for ex in extras:
            c = one(ex["dir"], mul(ex["color"], ex["intensity"]), 1.0)
            direct = add(direct, c)
    diff_amb = [base[i] * (1.0 - metallic) * light_color[i] * ambient * occ for i in range(3)]
    ibl_scale = ibl_int * occ
    hemi_n = mul(mix(ground, sky, min(max(0.5 + 0.5 * n[1], 0.0), 1.0)), ibl_scale)
    ibl_diff = [base[i] * (1.0 - metallic) * hemi_n[i] for i in range(3)]
    R = [-V[i] + 2.0 * dot(n, V) * n[i] for i in range(3)]
    hemi_r = mul(mix(ground, sky, min(max(0.5 + 0.5 * R[1], 0.0), 1.0)), ibl_scale)
    c0 = [-1.0, -0.0275, -0.572, 0.022]
    c1 = [1.0, 0.0425, 1.04, -0.04]
    rr = [r * c0[i] + c1[i] for i in range(4)]
    nv_cl = min(max(ndotv, 0.0), 1.0)
    a004 = min(rr[0] * rr[0], 2.0 ** (-9.28 * nv_cl)) * rr[0] + rr[1]
    abx = -1.04 * a004 + rr[2]
    aby = 1.04 * a004 + rr[3]
    env_brdf = [f0[i] * abx + aby for i in range(3)]
    ibl_spec = [env_brdf[i] * hemi_r[i] for i in range(3)]
    return [direct[i] + diff_amb[i] + ibl_diff[i] + ibl_spec[i] + em[i] for i in range(3)]

def shade_legacy(wpos, n, base, metallic, rough, light_dir, light_color=(1, 1, 1),
                 light_int=1.0, ambient=0.25, occ=1.0, em=(0, 0, 0)):
    L = norm(light_dir)
    d = max(dot(n, L), 0.0)
    k = ambient * occ + (1.0 - ambient) * d * light_int
    diffuse = [base[i] * (1.0 - metallic) * light_color[i] * k for i in range(3)]
    V = norm(sub(CAM, wpos))
    hv = add(L, V)
    H = norm(hv)
    shin = 128.0 + (4.0 - 128.0) * rough
    spec_amt = (1.0 - ambient) * (max(dot(n, H), 0.0) ** shin) * (1.0 - rough) * light_int
    F0 = [0.04 * (1.0 - metallic) + base[i] * metallic for i in range(3)]
    spec = [light_color[i] * F0[i] * spec_amt for i in range(3)]
    return [diffuse[i] + spec[i] + em[i] for i in range(3)]

res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []

PROBES = ["legacy", "ggx_rough", "peak0", "peak1", "peak2", "peak3", "ext2",
          "ibl_up", "ibl_down", "ibl_off_up", "ibl_off_down",
          "blend_sorted_nf", "blend_sorted_fn", "blend_unsorted_nf", "blend_unsorted_fn",
          "blend_shadow_off", "blend_shadow_on", "mask_shadow_off", "mask_shadow_on"]

frames_log = {}
for l in log:
    if not l.startswith("PBR9_FRAME "):
        continue
    d = tokens(l)
    frames_log[int(d["t"])] = d
check(sorted(frames_log) == list(range(want_frames)),
      "host logged one PBR9_FRAME line per frame 0..%d: %s" % (want_frames - 1, sorted(frames_log)))
for t, want_probe in enumerate(PROBES):
    d = frames_log.get(t)
    check(d is not None and d.get("probe") == want_probe, "t=%d probe=%s" % (t, want_probe))

pngs = {}
for t in range(want_frames):
    p = os.path.join(art, "frame_%04d.png" % t)
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    pngs[t] = px

def frame_md5(t):
    return md5(os.path.join(art, "frame_%04d.png" % t))

CLEAR = (0.03, 0.04, 0.06)
CLEAR8 = q8v(CLEAR)
check(close(pngs[1](2, 2), CLEAR8, 3), "background pixel matches clear %s: %s" % (CLEAR8, pngs[1](2, 2)))

# --- roughness grid: 4 columns x 2 metallic rows ----------------------------
ROUGH_PX = [100, 140, 180, 220]
ROUGH_PY = [80, 160]  # top metallic 0, bottom metallic 1
EXT2 = [
    {"dir": [0.6, 0.3, 0.7], "color": [1.0, 0.6, 0.3], "intensity": 0.5},
    {"dir": [-0.5, 0.4, 0.5], "color": [0.3, 0.8, 1.0], "intensity": 0.4},
]

def rough_probe_expected(t, px, py):
    wp = world_at_pixel(px, py)
    u = (wp[0] + 1.0) / 2.0
    v = (1.0 - wp[1]) / 2.0
    rough, metallic = mr_texel(u, v)
    base = [1.0, 1.0, 1.0]
    if t == 0:
        rgb = shade_legacy(wp, N_FLAT, base, metallic, rough, [0, 0, 1], (1, 1, 1), 1.0, 0.25)
    elif t == 1:
        rgb = shade_ggx(wp, N_FLAT, base, metallic, rough, [0, 0, 1], (1, 1, 1), 1.0, 0.25)
    else:
        rgb = shade_ggx(wp, N_FLAT, base, metallic, rough, [0, 0, 1], (1, 1, 1), 0.8, 0.1, extras=EXT2)
    return q8v(rgb), rough, metallic, (u, v)

for t, label in ((0, "legacy Stage 7 formula"), (1, "GGX reference"), (6, "GGX + 2 extra lights")):
    worst = 0
    for py in ROUGH_PY:
        for px in ROUGH_PX:
            got = pngs[t](px, py)
            want, rough, metallic, uv = rough_probe_expected(t, px, py)
            diff = max(abs(got[i] - want[i]) for i in range(3))
            worst = max(worst, diff)
            check(diff <= 3, "t=%d %s px(%d,%d) uv(%.3f,%.3f) r=%.3f m=%.1f got=%s want=%s diff=%d"
                  % (t, label, px, py, uv[0], uv[1], rough, metallic, got, want, diff))
    print("   t=%d %s worst channel diff=%d/255" % (t, label, worst))

# --- roughness peak monotonicity (frames 2..5) ------------------------------
peak_vals = []
for k in range(4):
    t = 2 + k
    px = ROUGH_PX[k]
    py = 80
    wp = world_at_pixel(px, py)
    ldir = norm([wp[0], wp[1], 3.2])
    u = (wp[0] + 1.0) / 2.0
    v = (1.0 - wp[1]) / 2.0
    rough, metallic = mr_texel(u, v)
    want_linear = shade_ggx(wp, N_FLAT, [0.0, 0.0, 0.0], metallic, rough, ldir,
                            (1, 1, 1), 1.0, 0.0)
    want = q8v(want_linear)
    got = pngs[t](px, py)
    peak_vals.append(got[0])
    check(close(got, want, 3), "t=%d peak col=%d rough=%.3f metal=%.1f px(%d,%d) got=%s want=%s"
          % (t, k, rough, metallic, px, py, got, want))
check(peak_vals[0] > peak_vals[1] > peak_vals[2] > peak_vals[3],
      "roughness peak strictly decreases 0.102>0.349>0.651>1.0: pixels=%s" % peak_vals)

# --- IBL sky/ground (frames 7..10) at probe px=(220,80) ---------------------
IBL_SKY = [0.8, 0.9, 1.0]
IBL_GROUND = [0.04, 0.06, 0.03]

def hit_rot_quad_x(px, py, theta):
    fbx = px + 0.5
    fby = py + 0.5
    dx = (fbx - want_w / 2.0) * TAN_H / (want_h / 2.0)
    dy = (want_h / 2.0 - fby) * TAN_H / (want_h / 2.0)
    c, s = math.cos(theta), math.sin(theta)
    d = 3.2 * c / (c + s * dy)
    p = [dx * d, dy * d, 3.2 - d]
    q = [p[0], p[1] - 0.0, p[2] - 0.0]
    ly = q[1] * c + q[2] * s
    lx = q[0]
    u = (lx + 1.0) / 2.0
    v = (1.0 - ly) / 2.0
    return p, u, v

def ibl_expected(t, px=220, py=80):
    up = t in (7, 9)
    theta = -0.7 if up else 0.7
    wp, u, v = hit_rot_quad_x(px, py, theta)
    rough, metallic = mr_texel(u, v)
    n = mapped_normal(theta)
    ibl_int = 1.0 if t in (7, 8) else 0.0
    rgb = shade_ggx(wp, n, [1.0, 1.0, 1.0], metallic, rough, [0, 0, 1],
                    (1, 1, 1), 0.0, 0.0, ibl_int=ibl_int, sky=IBL_SKY, ground=IBL_GROUND)
    return q8v(rgb), (u, v), (rough, metallic), n

ibl_px = {}
for t in (7, 8, 9, 10):
    got = pngs[t](220, 80)
    want, uv, rm, n = ibl_expected(t)
    ibl_px[t] = got
    check(0.75 <= uv[0] < 1.0 and 0.0 < uv[1] < 0.5,
          "t=%d IBL probe uv=(%.3f,%.3f) in rough=1/metal=0 patch" % (t, uv[0], uv[1]))
    check(close(got, want, 3), "t=%d IBL probe px(220,80) got=%s want=%s (uv %.3f,%.3f)"
          % (t, got, want, uv[0], uv[1]))
diff_ibl = max(abs(ibl_px[7][i] - ibl_px[8][i]) for i in range(3))
check(diff_ibl >= 20, "IBL sky vs ground probe diff=%d/255 >= 20 (up=%s down=%s)"
      % (diff_ibl, ibl_px[7], ibl_px[8]))
diff_off = max(abs(ibl_px[9][i] - ibl_px[10][i]) for i in range(3))
check(diff_off == 0, "IBL intensity 0 up/down control diff=%d == 0 (up=%s down=%s)"
      % (diff_off, ibl_px[9], ibl_px[10]))

# --- BLEND sortBlend + composite formula (frames 11..14) --------------------
check(frame_md5(11) == frame_md5(12),
      "sortBlend=true near->far and far->near PNG md5 identical (%s)" % frame_md5(11))
check(frame_md5(13) != frame_md5(14),
      "sortBlend=false near->far and far->near PNG md5 differ (%s vs %s)" % (frame_md5(13), frame_md5(14)))

def blend_comp(far_first):
    red = [1.0, 0.0, 0.0]
    blue = [0.0, 0.0, 1.0]
    a = 0.5
    def over(src, dst):
        return [src[i] * a + dst[i] * (1.0 - a) for i in range(3)]
    if far_first:
        c1 = over(blue, CLEAR)
        return over(red, c1)
    c1 = over(red, CLEAR)
    return over(blue, c1)

want_sorted = q8v(blend_comp(True))
want_unsorted = q8v(blend_comp(False))
got11 = pngs[11](160, 120)
got13 = pngs[13](160, 120)
check(close(got11, want_sorted, 3),
      "sorted BLEND centre px=%s ~ far-blue then near-red composite %s (tol 3)" % (got11, want_sorted))
check(close(got13, want_unsorted, 3),
      "unsorted BLEND centre px=%s ~ near-red then far-blue composite %s (tol 3)" % (got13, want_unsorted))
check(max(abs(got11[i] - got13[i]) for i in range(3)) >= 40,
      "BLEND draw order visibly changes centre: sorted %s vs unsorted %s" % (got11, got13))

# --- BLEND shadow on/off covered pixels unchanged ---------------------------
diff_cov = 0
for y in range(60, 181):
    for x in range(100, 221):
        if pngs[15](x, y) != pngs[16](x, y):
            diff_cov += 1
check(diff_cov == 0, "BLEND shadow on/off covered pixels differ=%d (0 expected, rect 100..220 x 60..180)" % diff_cov)
check(not close(pngs[15](160, 120), CLEAR8, 6),
      "BLEND shadow frame has blended surface at centre: %s" % (pngs[15](160, 120),))

# --- MASK maskShadow false vs true ------------------------------------------
SHADOW_LIGHT = [-0.5, 0.15, 1.0]
Lsh = norm(SHADOW_LIGHT)
wall_base = [0.6, 0.62, 0.66]
d_wall = max(dot([0.0, 0.0, 1.0], Lsh), 0.0)
k_wall = 0.25 + 0.75 * d_wall * 1.0
wall_lit = q8v([wall_base[i] * k_wall for i in range(3)])

def mask_surface_expected():
    px, py = 128, 120
    wp = world_at_pixel(px, py)
    u = (wp[0] + 0.85) / 1.7
    v = (0.85 - wp[1]) / 1.7
    base = [1.0, srgb_to_linear(100), 0.0]
    rgb = shade_ggx(wp, N_FLAT, base, 0.0, 1.0, SHADOW_LIGHT, (1, 1, 1), 1.0, 0.25)
    return q8v(rgb), u, v

want_mask_surface, mask_u, mask_v = mask_surface_expected()
lit_probe = pngs[17](201, 120)
shadow_probe_off = pngs[17](168, 120)
shadow_probe_on = pngs[18](168, 120)
opaque_off = pngs[17](128, 120)
opaque_on = pngs[18](128, 120)

check(mask_u < 0.5, "mask opaque probe uv u=%.3f < 0.5 (left opaque half)" % mask_u)
check(close(lit_probe, wall_lit, 3),
      "maskShadow=false cutout lit wall px(201,120)=%s ~ wall lit %s" % (lit_probe, wall_lit))
check(close(shadow_probe_off, wall_lit, 3),
      "maskShadow=false cutout target px(168,120)=%s ~ wall lit %s (lit)" % (shadow_probe_off, wall_lit))
diff_mask = max(abs(shadow_probe_off[i] - shadow_probe_on[i]) for i in range(3))
check(diff_mask >= 20,
      "maskShadow=true cutout target shadowed: off=%s on=%s diff=%d >= 20"
      % (shadow_probe_off, shadow_probe_on, diff_mask))
check(close(pngs[18](201, 120), wall_lit, 3),
      "maskShadow=true cutout lit side px(201,120)=%s ~ wall lit %s" % (pngs[18](201, 120), wall_lit))
check(close(opaque_off, want_mask_surface, 3),
      "MASK opaque surface px(128,120)=%s ~ sRGB orange GGX %s" % (opaque_off, want_mask_surface))
check(opaque_off == opaque_on,
      "MASK opaque surface unchanged shadow off/on: %s vs %s" % (opaque_off, opaque_on))
check(max(abs(opaque_off[i] - wall_lit[i]) for i in range(3)) >= 30,
      "MASK opaque surface contrasts with floor: %s vs wall %s" % (opaque_off, wall_lit))

# --- host logs: PBR9_UNIFORM + PBR9 mode changes ----------------------------
uniform_lines = [l for l in log if l.startswith("PBR9_UNIFORM ")]
for l in uniform_lines:
    print("   log: " + l)
check(len(uniform_lines) == 1,
      "exactly one PBR9_UNIFORM line: %d" % len(uniform_lines))
if len(uniform_lines) == 1:
    u = tokens(uniform_lines[0])
    check(u.get("bytes") == "480" and u.get("slot_align") == "512" and u.get("ualign") == "256",
          "PBR9_UNIFORM bytes=480 slot_align=512 ualign=256: %s" % uniform_lines[0])

DEFAULT_MODE_LINE = "PBR9 mode=legacy lights_total=1 ibl=0 sort_blend=false mask_shadow=false"
expected_lines = []
for t in range(want_frames):
    cfg = frames_log.get(t, {}).get("cfg", "")
    parts = cfg.split(":")
    if len(parts) != 5:
        check(False, "t=%d cfg token malformed: %s" % (t, cfg))
        continue
    line = "PBR9 mode=%s lights_total=%s ibl=%s sort_blend=%s mask_shadow=%s" % tuple(parts)
    if not expected_lines:
        if line != DEFAULT_MODE_LINE:
            expected_lines.append(line)
    elif line != expected_lines[-1]:
        expected_lines.append(line)
mode_lines = [l for l in log if l.startswith("PBR9 mode=")]
for l in mode_lines:
    print("   log: " + l)
check(mode_lines == expected_lines,
      "PBR9 mode lines equal requested config changes (%d lines): %s" % (len(mode_lines), mode_lines))

# --- fixture PBR summaries --------------------------------------------------
gltf_pbr = [l for l in log if l.startswith("GLTF_PBR ")]
for path, want in (("assets/gltf_pbr9_roughness.glb", "prims=1 pbr_prims=1"),
                   ("assets/gltf_pbr9_blend2.glb", "prims=2 pbr_prims=2"),
                   ("assets/gltf_pbr9_mask_shadow.glb", "prims=1 pbr_prims=1")):
    hits = [l for l in gltf_pbr if ("path=%s " % path) in l]
    check(len(hits) == 1 and want in hits[0], "GLTF_PBR %s: %s" % (path, want))

# --- performance: median render_ms ratio <= 2.0 -----------------------------
def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return None
    return s[n // 2] if n % 2 == 1 else 0.5 * (s[n // 2 - 1] + s[n // 2])

perf = {}
for mode in ("ggx", "off"):
    vals = []
    for i in (1, 2, 3):
        p = os.path.join(art, "perf_%s_%d.json" % (mode, i))
        if not os.path.exists(p):
            check(False, "missing perf result %s" % p)
            continue
        d = json.load(open(p))
        if d.get("status") != "done" or d.get("frames") != 8:
            check(False, "perf %s#%d result bad: status=%s frames=%s" % (mode, i, d.get("status"), d.get("frames")))
        vals.append(float(d.get("render_ms", 0)))
    perf[mode] = vals
if len(perf.get("ggx", [])) == 3 and len(perf.get("off", [])) == 3:
    mg = median(perf["ggx"])
    mo = median(perf["off"])
    ratio = (mg / mo) if mo > 0 else float("inf")
    check(mo > 0 and ratio <= 2.0,
          "perf median render_ms GGX=%s OFF=%s ratio=%.3f <= 2.0 (ggx=%s off=%s)"
          % (mg, mo, ratio, perf["ggx"], perf["off"]))

check(res.get("frames") == want_frames, "result.json frames=%s (want %d)" % (res.get("frames"), want_frames))
png_files = [f for f in os.listdir(art) if re.match(r"^frame_\d{4}\.png$", f)]
check(len(png_files) == want_frames, "artifacts holds %d frame PNGs (want %d)" % (len(png_files), want_frames))
check(os.path.exists(os.path.join(art, "result.json")), "artifacts holds result.json")

print()
print("PBR9 CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "pbr9 logs, pixel, formula, blend, mask and perf checks"
else
  bad "pbr9 log/pixel checks failed (see run/pbr9_checks.log)"
  tail -30 run/pbr9_checks.log || true
fi

# ---------------------------------------------------------------------------------------------
# 7. negative kit.pbr configs: each must fail the job with its named error, daemon survives
# ---------------------------------------------------------------------------------------------
cat >"$NEG/neg_lights4.js" <<'JS'
hw.kit.pbr({ lights: [ { dir: [1,0,0] }, { dir: [0,1,0] }, { dir: [0,0,1] }, { dir: [1,1,1] } ] });
JS
cat >"$NEG/neg_zero_dir.js" <<'JS'
hw.kit.pbr({ lights: [ { dir: [0,0,0] } ] });
JS
cat >"$NEG/neg_ibl9.js" <<'JS'
hw.kit.pbr({ ibl: { intensity: 9 } });
JS
cat >"$NEG/neg_sky.js" <<'JS'
hw.kit.pbr({ ibl: { sky: [9, 1, 1] } });
JS
cat >"$NEG/neg_brdf.js" <<'JS'
hw.kit.pbr({ brdf: "phong" });
JS
cat >"$NEG/neg_type.js" <<'JS'
hw.kit.pbr({ sortBlend: "yes" });
JS

neg_probe() { # $1 script path, $2 label, $3 exact error substring
  local script="$1" label="$2" pat="$3" sid jid verdict
  sid=$(create_session "$script" 64 64 1 "$SEED")
  if [ -z "$sid" ]; then bad "$label: create_session rejected outright"; return 1; fi
  jid=$(submit_session "$sid")
  if [ -z "$jid" ]; then bad "$label: submit rejected"; return 1; fi
  "$CLIENT" wait "$jid" 120 >/dev/null 2>&1 || true
  verdict=$(job_status "$jid")
  if printf '%s' "$verdict" | grep -q '^failed :: ' && printf '%s' "$verdict" | grep -F -q "$pat"; then
    ok "$label failed the job -> $(printf '%s' "$verdict" | sed -n 's/^failed :: //p' | cut -c1-110)"
  else
    bad "$label was not refused as expected ($verdict)"
  fi
}

neg_probe "$NEG/neg_lights4.js" "pbr lights 4 entries" "at most 3 additional lights (4 total with hw.kit.light)"
neg_probe "$NEG/neg_zero_dir.js" "pbr zero dir" "zero vector"
neg_probe "$NEG/neg_ibl9.js" "pbr ibl intensity 9" "ibl intensity must be within 0..=8"
neg_probe "$NEG/neg_sky.js" "pbr ibl sky out of range" "ibl sky[0] must be within 0..=8"
neg_probe "$NEG/neg_brdf.js" "pbr brdf invalid" 'hw: kit.pbr brdf must be'
neg_probe "$NEG/neg_type.js" "pbr type error sortBlend" "sortBlend must be a boolean"

if kill -0 "$DPID" 2>/dev/null && "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then
  ok "daemon still alive after 6 negative pbr jobs"
else
  bad "daemon did not survive the negative pbr jobs"
fi

# --- 8. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
echo "   md5 t0=$(md5 -q "$OUT/frame_0000.png") t1=$(md5 -q "$OUT/frame_0001.png") t11=$(md5 -q "$OUT/frame_0011.png") t12=$(md5 -q "$OUT/frame_0012.png") t13=$(md5 -q "$OUT/frame_0013.png") t14=$(md5 -q "$OUT/frame_0014.png") t17=$(md5 -q "$OUT/frame_0017.png") t18=$(md5 -q "$OUT/frame_0018.png")"
if [ "$fails" -eq 0 ]; then
  echo "PBR9 SMOKE OK"
  exit 0
fi
echo "PBR9 SMOKE FAILED ($fails check(s))"
exit 1
