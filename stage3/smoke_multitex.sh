#!/usr/bin/env bash
# stage3 multitex smoke — the S4-B acceptance path for the three opt-in texture features:
#   clean -> build -> own daemon root/socket (run/multitex, run/multitex.sock) -> one 5-frame render
#   of scenes/multitex_scene.js -> host TEXTURE log lines (mip_levels/format/bytes) are asserted ->
#   decoded frames are measured: minified high-frequency energy with mip off vs on, sRGB brightness
#   drop, and the base*detail band ratio against (58/235)^2. Two combos are measured as well:
#   {mip:true, srgb:true} (the sRGB mip blit path) and an sRGB base times a unorm detail, whose band
#   ratio is derived from the asset with the exact sRGB EOTF instead of a 2.2 power.
# Scope: writes only run/multitex*, artifacts/multitex. The gltf/postfx/texlight/regress artifact
# directories are never read or removed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
SCENE=scenes/multitex_scene.js
DRUN=run/multitex
SOCK="$ROOT/run/multitex.sock"
DLOG=run/multitex_daemon.log
OUT=artifacts/multitex
W=320
H=240
FRAMES=7

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 multitex smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >run/multitex_build.log 2>&1 && [ -x "$BIN" ] && [ -x "$CLIENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see run/multitex_build.log)"
  echo "== MULTITEX SMOKE FAILED: build"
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
  echo "== MULTITEX SMOKE FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

# --- 3. one render ----------------------------------------------------------
REQ=$(python3 - "$SCENE" "$W" "$H" "$FRAMES" <<'PY'
import json, sys
print(json.dumps({
    "op": "create_session",
    "script": open(sys.argv[1]).read(),
    "seed": 20260101,
    "params": {"width": int(sys.argv[2]), "height": int(sys.argv[3]),
               "frames": int(sys.argv[4]), "fps": 24},
}))
PY
)
SID=$("$CLIENT" send "$REQ" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("session_id",""))')
if [ -z "$SID" ]; then
  bad "create_session rejected"
  echo "== MULTITEX SMOKE FAILED: session"
  exit 1
fi
JID=$("$CLIENT" send "{\"op\":\"submit\",\"session_id\":\"$SID\"}" \
  | python3 -c 'import json,sys;print(json.load(sys.stdin).get("job_id",""))')
if [ -z "$JID" ]; then
  bad "submit rejected"
  echo "== MULTITEX SMOKE FAILED: submit"
  exit 1
fi
WAIT=$("$CLIENT" wait "$JID" 600)
if printf '%s' "$WAIT" | grep -q 'status=done'; then
  ok "render done: $WAIT"
else
  bad "render did not finish done: $WAIT"
  tail -20 "$DLOG" || true
  echo "== MULTITEX SMOKE FAILED: render"
  exit 1
fi

SRC="$DRUN/artifacts/$JID"
MP4=$("$CLIENT" result "$JID" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
if [ -n "$MP4" ] && [ -s "$MP4" ]; then
  ok "result: mp4=$MP4 ($(wc -c <"$MP4" | tr -d ' ') bytes)"
else
  bad "no mp4 on disk for job $JID"
fi
ff_line=$(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=nb_read_frames -of csv=p=0 "$MP4" 2>/dev/null)
if [ "$(printf '%s' "$ff_line" | tr -d ' ')" = "$FRAMES" ]; then
  ok "ffprobe: $ff_line frames"
else
  bad "ffprobe frame count mismatch: got '$ff_line' want $FRAMES"
fi

# keep this unit's frames under its own path
cp "$SRC"/frame_*.png "$OUT"/
cp "$SRC"/result.json "$OUT"/
ok "frames kept under $OUT ($(ls "$OUT"/frame_*.png | wc -l | tr -d ' ') png)"

# --- 4. assertions: host texture log + decoded pixels ----------------------
if python3 - "$OUT" "$ROOT/assets/tex_hf512.png" "$ROOT/assets/tex_checker.png" <<'PY'
import glob, json, math, os, struct, sys, zlib

art, asset_hf, asset_checker = sys.argv[1], sys.argv[2], sys.argv[3]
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
        return out[o:o + 3]
    return w, h, px

def lum(p):
    return 0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]

def mean(v):
    return sum(v) / len(v)

def pct(v, q):
    s = sorted(v)
    return s[min(len(s) - 1, int(q * len(s)))]

def s2l(c):
    # exact sRGB EOTF (IEC 61966-2-1), not a 2.2 power
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

# --- host log: one TEXTURE line per upload, with mip/format/bytes ------------
res = json.load(open(os.path.join(art, "result.json")))
log = res.get("js_log") or []
tex_lines = [l for l in log if l.startswith("TEXTURE ")]
check(len(tex_lines) == 5, "host logged 5 TEXTURE lines: %s" % tex_lines)
def field(line, key):
    for tok in line.split():
        if tok.startswith(key + "="):
            return tok[len(key) + 1:]
    return ""
mip_lines = [l for l in tex_lines if field(l, "mip_levels") != "1"]
check(len(mip_lines) == 2, "two textures carry a mip chain (unorm + sRGB): %s" % mip_lines)
mip_unorm = [l for l in mip_lines if field(l, "format") == "Rgba8Unorm"]
mip_srgb = [l for l in mip_lines if field(l, "format") == "Rgba8UnormSrgb"]
check(len(mip_unorm) == 1 and len(mip_srgb) == 1,
      "one chain is Rgba8Unorm, the other Rgba8UnormSrgb: %s" % mip_lines)
for l in mip_lines:
    check(field(l, "mip_levels") == "10",
          "%s chain has 10 levels (mip_levels=%s)" % (field(l, "format"), field(l, "mip_levels")))
    check(field(l, "bytes") == "1398100" and field(l, "level0") == "1048576",
          "%s budget charges the whole chain: bytes=%s level0=%s (4/3 of level 0)"
          % (field(l, "format"), field(l, "bytes"), field(l, "level0")))
check(bool(mip_srgb) and field(mip_srgb[0], "label") == "assets/tex_hf512.png",
      "the sRGB chain is the 512px file, not the 64px checker: %s" % mip_srgb)
srgb_lines = [l for l in tex_lines if field(l, "format") == "Rgba8UnormSrgb"]
check(len(srgb_lines) == 2 and len([l for l in srgb_lines if field(l, "mip_levels") == "1"]) == 1,
      "two sRGB uploads: the 64px one single level, the 512px one with a chain: %s" % srgb_lines)
plain = [l for l in tex_lines if field(l, "label") == "assets/tex_checker.png"
         and field(l, "format") == "Rgba8Unorm" and field(l, "mip_levels") == "1"]
check(len(plain) == 1 and field(plain[0], "bytes") == "16384",
      "the default 64px texture stays Rgba8Unorm, one level, 16384 bytes: %s" % plain)
big_plain = [l for l in tex_lines if field(l, "label") == "assets/tex_hf512.png"
             and field(l, "mip_levels") == "1"]
check(len(big_plain) == 1 and field(big_plain[0], "bytes") == field(big_plain[0], "level0"),
      "the same file without {mip} stays a single level: %s" % big_plain)
multitex = [l for l in log if l.startswith("MULTITEX t=")]
check(len(multitex) == 7, "scene logged all 7 frame steps")

# --- B1: minified high frequency, mip off vs on -----------------------------
w, h, px = read_png(os.path.join(art, "frame_0000.png"))
_x, _y, px1 = read_png(os.path.join(art, "frame_0001.png"))
cx, cy, half = w // 2, h // 2, 32
def hf(pxf):
    ds = []
    for y in range(cy - half + 6, cy + half - 6):
        for x in range(cx - half + 6, cx + half - 7):
            ds.append(abs(lum(pxf(x + 1, y)) - lum(pxf(x, y))))
    return mean(ds)
def region_mean(pxf):
    return mean([lum(pxf(x, y))
                 for y in range(cy - half + 6, cy + half - 6)
                 for x in range(cx - half + 6, cx + half - 6)])
hf_off, hf_on = hf(px), hf(px1)
m_off, m_on = region_mean(px), region_mean(px1)
print("   mip high-frequency: off=%.2f on=%.2f (ratio %.3f)  band mean off=%.1f on=%.1f"
      % (hf_off, hf_on, hf_on / max(hf_off, 1e-6), m_off, m_on))
check(hf_off > 8.0, "mip off really aliases: adjacent-pixel |dL| mean = %.2f" % hf_off)
check(hf_on < 0.5 * hf_off, "mip on drops the high frequency: %.2f vs %.2f (%.0f%% lower)"
      % (hf_on, hf_off, 100.0 * (1.0 - hf_on / max(hf_off, 1e-6))))
check(abs(m_on - m_off) < 40.0, "both mip variants keep the same average tone: %.1f vs %.1f" % (m_off, m_on))

# --- B1b: {mip:true, srgb:true} - the sRGB mip blit path actually runs -------
_w, _h, px5 = read_png(os.path.join(art, "frame_0005.png"))
hf_srgb = hf(px5)
m_srgb = region_mean(px5)
print("   mip+srgb high-frequency: off=%.2f mip-unorm=%.2f srgb-mip=%.2f (%.0f%% lower than off)"
      % (hf_off, hf_on, hf_srgb, 100.0 * (1.0 - hf_srgb / max(hf_off, 1e-6))))
check(hf_srgb < 0.5 * hf_off,
      "the sRGB mip chain still kills the aliasing: %.2f vs %.2f (mip off)"
      % (hf_srgb, hf_off))
check(hf_srgb < 0.5 * hf_off and abs(m_srgb - m_off) > 5.0,
      "the sRGB chain is a real sRGB texture, not the unorm one (tone %.1f vs %.1f)"
      % (m_srgb, m_off))
# sRGB sampling returns linear light, so this quad must come out darker by exactly the asset's
# linear-mean / unorm-mean. A chain built without decoding, or an unorm sample, lands on 1.0.
aw, ah, apx = read_png(asset_hf)
raw = [lum(apx(x, y)) / 255.0 for y in range(ah) for x in range(aw)]
want_tone = mean([s2l(v) for v in raw]) / mean(raw)
got_tone = m_srgb / max(m_on, 1e-6)
print("   mip+srgb tone: mip-unorm=%.1f srgb=%.1f -> %.3f (asset linear/unorm mean %.3f)"
      % (m_on, m_srgb, got_tone, want_tone))
check(abs(got_tone - want_tone) <= 0.20 * want_tone,
      "the sRGB mip chain stays in linear light end to end: tone ratio %.3f vs %.3f"
      % (got_tone, want_tone))

# --- B2: sRGB decoding darkens the same texture -----------------------------
_w, _h, px2 = read_png(os.path.join(art, "frame_0002.png"))
_x, _y, px3 = read_png(os.path.join(art, "frame_0003.png"))
half = 62
def face_mean(pxf):
    return mean([lum(pxf(x, y))
                 for y in range(cy - half, cy + half)
                 for x in range(cx - half, cx + half)])
off_m, on_m = face_mean(px2), face_mean(px3)
ratio = on_m / max(off_m, 1e-6)
print("   sRGB brightness: unorm=%.1f srgb=%.1f (ratio %.3f)" % (off_m, on_m, ratio))
check(on_m < 0.92 * off_m, "sRGB texture samples linearly and renders darker: %.1f -> %.1f" % (off_m, on_m))
check(ratio > 0.60, "the sRGB drop is a tone shift, not a black frame (ratio %.3f)" % ratio)

# --- B3: base * detail, darkest band over brightest band --------------------
_w, _h, px4 = read_png(os.path.join(art, "frame_0004.png"))
vals = [lum(px4(x, y))
        for y in range(cy - half, cy + half)
        for x in range(cx - half, cx + half)]
dark, bright = pct(vals, 0.05), pct(vals, 0.95)
band = dark / max(bright, 1e-6)
want = (58.0 / 235.0) ** 2
print("   detail band ratio: p5=%.1f p95=%.1f -> %.4f (checker^2 expects %.4f)"
      % (dark, bright, band, want))
check(abs(band - want) <= 0.25 * want,
      "base*detail darkest/brightest band matches (58/235)^2: %.4f vs %.4f" % (band, want))

# --- B4: sRGB base * unorm detail -------------------------------------------
_w, _h, px6 = read_png(os.path.join(art, "frame_0006.png"))
vals = [lum(px6(x, y))
        for y in range(cy - half, cy + half)
        for x in range(cx - half, cx + half)]
dark, bright = pct(vals, 0.05), pct(vals, 0.95)
band = dark / max(bright, 1e-6)
# expected from the asset itself: base decoded through the sRGB EOTF, detail left as unorm
cw, chh, cpx = read_png(asset_checker)
texels = sorted({lum(cpx(x, y)) for y in range(chh) for x in range(cw)})
lo, hi = texels[0] / 255.0, texels[-1] / 255.0
want = (s2l(lo) * lo) / (s2l(hi) * hi)
no_lin = (lo * lo) / (hi * hi)   # base not linearised: the plain (58/235)^2 band, 0.0609
print("   srgb base * detail: p5=%.1f p95=%.1f -> %.4f (sRGB base * unorm detail expects %.4f, "
      "no linearisation would be %.4f)" % (dark, bright, band, want, no_lin))
check(abs(band - want) <= 0.40 * want,
      "sRGB base * detail band matches the linearised expectation: %.4f vs %.4f" % (band, want))
check(abs(band - want) < abs(band - no_lin),
      "the base really was linearised: %.4f is closer to %.4f than to %.4f" % (band, want, no_lin))

print()
print("MULTITEX PIXEL CHECK %s (%d problems)" % ("OK" if not problems else "FAILED", len(problems)))
sys.exit(0 if not problems else 1)
PY
then
  ok "host log + pixel measurements"
else
  bad "host log or pixel measurement failed"
fi

# --- 5. verdict -------------------------------------------------------------
echo
echo "-- measurements"
echo "   frames=$FRAMES out=$OUT mp4_bytes=$(wc -c <"$MP4" 2>/dev/null | tr -d ' ')"
if [ "$fails" -eq 0 ]; then
  echo "== MULTITEX SMOKE OK"
  exit 0
fi
echo "== MULTITEX SMOKE FAILED ($fails check(s))"
exit 1
