#!/usr/bin/env bash
# stage3 gltf7 smoke — Stage 7 acceptance path: JPEG baseColor, ignored glTF cameras, PBR
# texture slots (metallicRoughness, occlusion, emissive, normal) and alpha MASK/BLEND.
#
#   frames 0..7 (320x240, one job, rendered twice for determinism):
#     (1) gltf_jpeg.glb: embedded 16x16 JPEG baseColor left/right colour blocks render through
#         the legacy path to the sRGB-decoded colours within JPEG loss tolerance; TEXTURE log
#         names assets/gltf_jpeg.glb#image0 format=Rgba8UnormSrgb.
#     (2) gltf_camera.glb: textured quad + cameras[] array loads, renders non-background coverage,
#         GLTF summary logged (cameras ignored, scene camera is hw.kit.camera).
#     (3) gltf_pbr_mr.glb: MR texture drives metallic/roughness; left (metal 0/rough 1) ~ 255,
#         right (metal 1/rough 0.25) matches the PBR formula (~0.59*255 near 153); linear upload
#         format=Rgba8Unorm.
#     (4) gltf_pbr_occlusion.glb: grey 128 occlusion x strength 0.5 -> k = 0.8*mix(1,128/255,0.5)
#         -> pixel ~153.
#     (5) gltf_pbr_emissive.glb: light-independent emissiveFactor * sRGB->linear((255,128,0)) ->
#         pixel ~ (128,28,0).
#     (6) gltf_pbr_normal.glb: flat left vs tilted right normal map under dir [0.6,0,0.8];
#         each matches the derived-TBN formula and the two pixels differ visibly (>= 5).
#     (7) gltf_alpha_mask.glb: left alpha 255 shows the sRGB-decoded colour, right alpha 0 is
#         cut out and shows clear.
#     (8) gltf_alpha_blend.glb: alpha 128/255 blends src*alpha + clear*(1-alpha) in linear space.
#   host log: GLTF_PBR lines for the six PBR fixtures, PBR_ALPHA_WAIVER present, linear textures
#   Rgba8Unorm, JPEG Rgba8UnormSrgb.
#   determinism: 8/8 PNG md5 identical across two renders (ffprobe frames=8, result.json).
#
# Scope: writes only run/gltf7* and artifacts/gltf7. Other artifacts are never touched; the
# daemon is stopped with the shutdown op.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/gltf7_scene.js
DRUN=run/gltf7
SOCK="$ROOT/run/gltf7.sock"
DLOG=run/gltf7_daemon.log
OUT=artifacts/gltf7
W=320
H=240
FRAMES=8
SEED=20260104

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 gltf7 smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/gltf7_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/gltf7_build.log)"
  echo "== GLTF7 SMOKE FAILED: build"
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
  echo "== GLTF7 SMOKE FAILED: daemon"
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
    echo "== GLTF7 SMOKE FAILED: session"
    exit 1
  fi
  JID=$(submit_session "$SID")
  if [ -z "$JID" ]; then
    bad "submit rejected on pass $i"
    echo "== GLTF7 SMOKE FAILED: submit"
    exit 1
  fi
  WAIT=$("$CLIENT" wait "$JID" 300)
  if printf '%s' "$WAIT" | grep -q 'status=done'; then
    ok "pass $i: session=$SID job=$JID render done: $WAIT"
  else
    bad "pass $i render did not finish done: $WAIT (status: $(job_status "$JID"))"
    printf '  ---- daemon tail ----\n%s\n' "$(tail -12 "$DLOG")"
    echo "== GLTF7 SMOKE FAILED: render"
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
# 5. host-log, PBR formula and pixel checks
# ---------------------------------------------------------------------------------------------
if python3 - "$OUT" "$W" "$H" "$FRAMES" <<'PY' | tee run/gltf7_checks.log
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

def norm(v):
    l = math.sqrt(sum(x * x for x in v))
    return [x / l for x in v] if l > 1e-12 else [0.0, 0.0, 0.0]

def srgb_to_linear(v):
    c = v / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def q8(x):
    return int(round(255.0 * min(1.0, max(0.0, x))))

def q8v(v):
    return tuple(q8(c) for c in v)

def light_k(d):
    dr = norm(vec(d["dir"])); amb = float(d["ambient"]); inten = float(d["intensity"])
    return dr, vec(d["color"]), amb, inten

def full_pbr(d, cam, quad, u, v, base_lin, metallic, roughness, occ_factor, em_factor, n_tex=None):
    """Mirror of hw_pbr_shade for a flat +Z quad at the origin (linear-space output)."""
    dr, lc, amb, inten = light_k(d)
    wx = (u - 0.5) * quad
    wy = (0.5 - v) * quad
    wpos = [wx, wy, 0.0]
    n = [0.0, 0.0, 1.0]
    if n_tex is not None:
        nm = [n_tex[i] / 255.0 * 2.0 - 1.0 for i in range(3)]
        # T = +X, B = -Y (glTF v increases downward while world Y is up)
        n = norm([nm[0], -nm[1], nm[2]])
    L = dr
    eye = cam
    V = norm([eye[i] - wpos[i] for i in range(3)])
    hv = [L[i] + V[i] for i in range(3)]
    H = norm(hv) if sum(x * x for x in hv) > 1e-12 else list(L)
    dd = max(0.0, sum(n[i] * L[i] for i in range(3)))
    occ = occ_factor
    k = amb * occ + (1.0 - amb) * dd * inten
    diffuse = [base_lin[i] * (1.0 - metallic) * lc[i] * k for i in range(3)]
    shin = 128.0 + (4.0 - 128.0) * roughness
    nh = max(0.0, sum(n[i] * H[i] for i in range(3)))
    spec_amt = (1.0 - amb) * (nh ** shin) * (1.0 - roughness) * inten
    F0 = [0.04 * (1.0 - metallic) + base_lin[i] * metallic for i in range(3)]
    spec = [lc[i] * F0[i] * spec_amt for i in range(3)]
    rgb = [diffuse[i] + spec[i] + em_factor[i] * lc[i] for i in range(3)]
    return rgb

res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []

# --- parse every GLTF7 line ----------------------------------------------------------------
frames_log = {}
for l in log:
    if not l.startswith("GLTF7 t="):
        continue
    d = tokens(l)
    frames_log[int(d["t"])] = d
check(sorted(frames_log) == list(range(want_frames)),
      "host logged one GLTF7 line per frame 0..%d: %s" % (want_frames - 1, sorted(frames_log)))

PROBES = ["jpeg", "camera", "mr", "occlusion", "emissive", "normal", "alpha_mask", "alpha_blend"]
for t, want_probe in enumerate(PROBES):
    d = frames_log.get(t)
    check(d is not None and d.get("probe") == want_probe,
          "t=%d probe=%s" % (t, want_probe))

pngs = {}
for t in range(want_frames):
    p = os.path.join(art, "frame_%04d.png" % t)
    w, h, px = read_png(p)
    assert (w, h) == (want_w, want_h), (p, w, h)
    pngs[t] = px

def frame_md5(t):
    return md5(os.path.join(art, "frame_%04d.png" % t))

def sample_uv(t, d, u, v):
    cam = vec(d["cam"]); fov = float(d["fov"]); quad = float(d["quad"])
    ppu = (want_h / 2.0) / (cam[2] * math.tan(math.radians(fov) / 2.0))
    sx = want_w / 2.0 + (u - 0.5) * quad * ppu
    sy = want_h / 2.0 - (v - 0.5) * quad * ppu
    return pngs[t](int(round(sx)), int(round(sy))), (round(sx), round(sy))

# --- t=0 JPEG baseColor (legacy path) --------------------------------------------------------
d0 = frames_log[0]
cam0 = vec(d0["cam"]); fov0 = float(d0["fov"]); quad0 = float(d0["quad"])
dr, lc, amb, inten = light_k(d0)
ln = math.sqrt(sum(x * x for x in dr))
d_dot = dr[2] / (ln or 1.0)
k_jpeg = amb + (1.0 - amb) * max(0.0, d_dot) * inten
jpeg_cols = ((0.25, (220, 40, 40)), (0.75, (40, 160, 220)))
for u, texel in jpeg_cols:
    got, sc = sample_uv(0, d0, u, 0.5)
    want = q8v([srgb_to_linear(texel[i]) * k_jpeg for i in range(3)])
    print("   jpeg u=%.2f px=%s got=%s ~ want(decoded)=%s (tol 12, k=%.4f)" % (u, sc, got, want, k_jpeg))
    check(close(got, want, 12),
          "jpeg t=0 u=%.2f JPEG block pixel %s ~ sRGB-decoded expected %s (tol 12)" % (u, got, want))
gl, _ = sample_uv(0, d0, 0.25, 0.5)
gr, _ = sample_uv(0, d0, 0.75, 0.5)
check(max(abs(gl[i] - gr[i]) for i in range(3)) >= 30,
      "jpeg left/right blocks are visibly distinct: %s vs %s" % (gl, gr))

# --- t=1 gltf_camera: render coverage + summary ----------------------------------------------
d1 = frames_log[1]
clear_u8 = tuple(int(round(v * 255.0)) for v in vec(d1["clear"]))
bg = pngs[1](2, 2)
cov = sum(1 for y in range(want_h) for x in range(want_w)
          if max(abs(pngs[1](x, y)[i] - bg[i]) for i in range(3)) > 12)
print("   camera frame background=%s foreground_pixels=%d center=%s" % (bg, cov, pngs[1](want_w // 2, want_h // 2)))
check(close(bg, clear_u8, 2), "camera frame background matches logged clear %s: %s" % (clear_u8, bg))
check(cov >= 1500, "camera fixture renders non-background coverage: %d px (>= 1500)" % cov)
check(not close(pngs[1](want_w // 2, want_h // 2), clear_u8, 6),
      "camera fixture covers the centre pixel: %s" % (pngs[1](want_w // 2, want_h // 2),))

# --- t=2 MR: metallic/roughness drive the PBR shading ----------------------------------------
d2 = frames_log[2]
cam2 = vec(d2["cam"]); quad2 = float(d2["quad"])
check(cam2[2] == 3.2, "mr camera z=3.2 logged (cam=%s)" % d2["cam"])
got_l, scl = sample_uv(2, d2, 0.25, 0.5)
got_r, scr = sample_uv(2, d2, 0.75, 0.5)
# left texel: roughness 1.0, metallic 0.0; right texel: roughness 64/255, metallic 1.0
want_l = q8v(full_pbr(d2, cam2, quad2, 0.25, 0.5, [1.0, 1.0, 1.0], 0.0, 1.0, 1.0, [0.0, 0.0, 0.0]))
want_r = q8v(full_pbr(d2, cam2, quad2, 0.75, 0.5, [1.0, 1.0, 1.0], 1.0, 64.0 / 255.0, 1.0, [0.0, 0.0, 0.0]))
print("   mr left px=%s got=%s want=%s" % (scl, got_l, want_l))
print("   mr right px=%s got=%s want=%s (formula; ~0.6*255=153 ref)" % (scr, got_r, want_r))
check(close(got_l, want_l, 5), "mr left (metal 0/rough 1) pixel %s ~ white %s (tol 5)" % (got_l, want_l))
check(close(got_r, want_r, 6), "mr right (metal 1/rough 0.25) pixel %s ~ formula %s (tol 6)" % (got_r, want_r))
check(abs(got_r[0] - 153) <= 8, "mr right pixel %s sits near 0.6*255=153 (diff %d <= 8)" % (got_r, abs(got_r[0] - 153)))
check(abs(got_l[0] - got_r[0]) >= 80, "MR texture changes the pixel: left %d vs right %d" % (got_l[0], got_r[0]))

# --- t=3 occlusion: grey 128 occlusion x strength 0.5 reduces ambient ------------------------
d3 = frames_log[3]
cam3 = vec(d3["cam"]); quad3 = float(d3["quad"])
occ_mix = 1.0 + (128.0 / 255.0 - 1.0) * 0.5
occ_k = float(d3["ambient"]) * occ_mix
want_occ = q8v([occ_k for _ in range(3)])
got_occ, sco = sample_uv(3, d3, 0.5, 0.5)
print("   occlusion px=%s got=%s want=%s (k=0.8*mix(1,128/255,0.5)=%.5f -> %.1f)" %
      (sco, got_occ, want_occ, occ_k, occ_k * 255.0))
check(close(got_occ, want_occ, 4), "occlusion pixel %s ~ formula %s (tol 4)" % (got_occ, want_occ))
check(abs(got_occ[0] - 153) <= 4, "occlusion pixel %s near 153 (k*255=%.1f)" % (got_occ, occ_k * 255.0))

# --- t=4 emissive: factor * sRGB texture, independent of light -------------------------------
d4 = frames_log[4]
cam4 = vec(d4["cam"]); quad4 = float(d4["quad"])
em_tex = (255, 128, 0)
em_fac = [0.5, 0.5, 0.5]
want_em = q8v([em_fac[i] * srgb_to_linear(em_tex[i]) for i in range(3)])
got_em, sce = sample_uv(4, d4, 0.5, 0.5)
print("   emissive px=%s got=%s want=%s (raw linear %.4f,%.4f,%.4f)" %
      (sce, got_em, want_em, *(em_fac[i] * srgb_to_linear(em_tex[i]) for i in range(3))))
check(close(got_em, want_em, 4), "emissive pixel %s ~ factor*sRGB->linear %s (tol 4)" % (got_em, want_em))

# --- t=5 normal map: flat left vs tilted right under dir [0.6,0,0.8] -------------------------
d5 = frames_log[5]
cam5 = vec(d5["cam"]); quad5 = float(d5["quad"])
base5 = [0.5, 0.5, 0.5]
want_nl = q8v(full_pbr(d5, cam5, quad5, 0.25, 0.5, base5, 0.0, 1.0, 1.0, [0, 0, 0], (128, 128, 255)))
want_nr = q8v(full_pbr(d5, cam5, quad5, 0.75, 0.5, base5, 0.0, 1.0, 1.0, [0, 0, 0], (200, 100, 255)))
got_nl, scnl = sample_uv(5, d5, 0.25, 0.5)
got_nr, scnr = sample_uv(5, d5, 0.75, 0.5)
print("   normal left px=%s got=%s want=%s" % (scnl, got_nl, want_nl))
print("   normal right px=%s got=%s want=%s diff=%d" %
      (scnr, got_nr, want_nr, max(abs(got_nl[i] - got_nr[i]) for i in range(3))))
check(close(got_nl, want_nl, 4), "normal flat-left pixel %s ~ formula %s (tol 4)" % (got_nl, want_nl))
check(close(got_nr, want_nr, 4), "normal tilted-right pixel %s ~ formula %s (tol 4)" % (got_nr, want_nr))
check(max(abs(got_nl[i] - got_nr[i]) for i in range(3)) >= 5,
      "normal map visibly changes the pixel (flat %s vs tilted %s, >= 5)" % (got_nl, got_nr))

# --- t=6 alpha MASK: opaque left, discarded right -------------------------------------------
d6 = frames_log[6]
cam6 = vec(d6["cam"]); quad6 = float(d6["quad"])
mask_rgb = (255, 100, 0)
want_mask = q8v([srgb_to_linear(mask_rgb[i]) for i in range(3)])
got_ml, scml = sample_uv(6, d6, 0.25, 0.5)
got_mr, scmr = sample_uv(6, d6, 0.75, 0.5)
clear6 = tuple(int(round(v * 255.0)) for v in vec(d6["clear"]))
print("   alpha_mask left px=%s got=%s want=%s; right px=%s got=%s clear=%s" %
      (scml, got_ml, want_mask, scmr, got_mr, clear6))
check(close(got_ml, want_mask, 4), "alpha MASK left alpha=255 pixel %s ~ sRGB->linear %s (tol 4)" % (got_ml, want_mask))
check(close(got_mr, clear6, 2), "alpha MASK right alpha=0 is cut out to clear %s: %s" % (clear6, got_mr))

# --- t=7 alpha BLEND: src*alpha + clear*(1-alpha) in linear space ----------------------------
d7 = frames_log[7]
blend_rgb = (255, 100, 0)
alpha_b = 128.0 / 255.0
src_lin = [srgb_to_linear(blend_rgb[i]) for i in range(3)]
clear_lin = vec(d7["clear"])
want_blend = q8v([src_lin[i] * alpha_b + clear_lin[i] * (1.0 - alpha_b) for i in range(3)])
got_bl, scbl = sample_uv(7, d7, 0.5, 0.5)
print("   alpha_blend px=%s got=%s want=%s (alpha=128/255=%.5f, clear=%s)" %
      (scbl, got_bl, want_blend, alpha_b, d7["clear"]))
check(close(got_bl, want_blend, 5), "alpha BLEND pixel %s ~ src*alpha+clear*(1-alpha) %s (tol 5)" % (got_bl, want_blend))
check(not close(got_bl, q8v(src_lin), 8) and not close(got_bl, tuple(int(round(v * 255.0)) for v in clear_lin), 8),
      "alpha BLEND pixel sits between surface %s and clear" % (q8v(src_lin),))

# --- host logs: TEXTURE / GLTF / GLTF_PBR / PBR_ALPHA_WAIVER ---------------------------------
tex_lines = [l for l in log if l.startswith("TEXTURE ")]
for l in tex_lines:
    print("   log: " + l)
pbr_lines = [l for l in log if l.startswith("GLTF_PBR ")]
for l in pbr_lines:
    print("   log: " + l)
gltf_lines = [l for l in log if l.startswith("GLTF ")]
print("   GLTF summaries: %d" % len(gltf_lines))
for l in gltf_lines:
    print("     " + l)

def tex_line(label):
    hits = [l for l in tex_lines if l.startswith("TEXTURE label=%s " % label)]
    return hits[0] if len(hits) == 1 else None

tj = tex_line("assets/gltf_jpeg.glb#image0")
check(tj is not None and "format=Rgba8UnormSrgb" in tj and "level0=1024" in tj,
      "JPEG baseColor uploaded as Rgba8UnormSrgb 16x16 (label=assets/gltf_jpeg.glb#image0)")
for label in ("assets/gltf_pbr_mr.glb#image0", "assets/gltf_pbr_occlusion.glb#image0",
              "assets/gltf_pbr_normal.glb#image0"):
    tl = tex_line(label)
    check(tl is not None and "format=Rgba8Unorm " in (tl + " ") and "format=Rgba8UnormSrgb" not in tl,
          "linear texture %s uploaded format=Rgba8Unorm" % label)
for label in ("assets/gltf_pbr_emissive.glb#image0", "assets/gltf_alpha_mask.glb#image0",
              "assets/gltf_alpha_blend.glb#image0"):
    tl = tex_line(label)
    check(tl is not None and "format=Rgba8UnormSrgb" in tl,
          "sRGB texture %s uploaded format=Rgba8UnormSrgb" % label)
check(len(tex_lines) == 8, "8 TEXTURE uploads (one embedded image per fixture): %d" % len(tex_lines))

pbr_paths = set()
for l in pbr_lines:
    d = tokens(l)
    pbr_paths.add(d.get("path"))
for model in ("assets/gltf_pbr_mr.glb", "assets/gltf_pbr_occlusion.glb", "assets/gltf_pbr_emissive.glb",
              "assets/gltf_pbr_normal.glb", "assets/gltf_alpha_mask.glb", "assets/gltf_alpha_blend.glb"):
    hits = [l for l in pbr_lines if ("path=%s " % model) in l]
    check(len(hits) == 1 and "prims=1 pbr_prims=1" in hits[0],
          "GLTF_PBR line for %s with prims=1 pbr_prims=1" % model)
check(pbr_paths == {"assets/gltf_pbr_mr.glb", "assets/gltf_pbr_occlusion.glb", "assets/gltf_pbr_emissive.glb",
                    "assets/gltf_pbr_normal.glb", "assets/gltf_alpha_mask.glb", "assets/gltf_alpha_blend.glb"},
      "GLTF_PBR logged only for the six PBR fixtures (software-listed: %s)" % sorted(p for p in pbr_paths if p))
check(not any("assets/gltf_jpeg.glb" in l or "assets/gltf_camera.glb" in l for l in pbr_lines),
      "JPEG and camera fixtures stay on the legacy non-PBR path")
cam_sum = [l for l in gltf_lines if "path=assets/gltf_camera.glb " in l]
check(len(cam_sum) == 1 and "images=1 textures=1 animations=0 duration=0" in cam_sum[0],
      "GLTF summary for assets/gltf_camera.glb: images=1 textures=1 animations=0 duration=0")
waivers = [l for l in log if "PBR_ALPHA_WAIVER" in l]
check(len(waivers) == 1, "PBR_ALPHA_WAIVER logged once per canvas: %d line(s)" % len(waivers))

# --- result.json + artifacts -----------------------------------------------------------------
check(res.get("frames") == want_frames, "result.json frames=%s (want %d)" % (res.get("frames"), want_frames))
png_files = [f for f in os.listdir(art) if re.match(r"^frame_\d{4}\.png$", f)]
check(len(png_files) == want_frames, "artifacts holds %d frame PNGs (want %d)" % (len(png_files), want_frames))
check(os.path.exists(os.path.join(art, "result.json")), "artifacts holds result.json")

print()
print("GLTF7 CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "gltf7 log, PBR formula and pixel checks"
else
  bad "gltf7 log, PBR formula and pixel checks failed (see run/gltf7_checks.log)"
fi

# --- 6. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
echo "   md5 t0=$(md5 -q "$OUT/frame_0000.png") t1=$(md5 -q "$OUT/frame_0001.png") t2=$(md5 -q "$OUT/frame_0002.png") t3=$(md5 -q "$OUT/frame_0003.png") t4=$(md5 -q "$OUT/frame_0004.png") t5=$(md5 -q "$OUT/frame_0005.png") t6=$(md5 -q "$OUT/frame_0006.png") t7=$(md5 -q "$OUT/frame_0007.png")"
if [ "$fails" -eq 0 ]; then
  echo "GLTF7 SMOKE OK"
  exit 0
fi
echo "GLTF7 SMOKE FAILED ($fails check(s))"
exit 1
