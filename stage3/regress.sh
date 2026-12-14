#!/usr/bin/env bash
# stage3 regress.sh — pixel regression gate for the four existing scenes.
#
#   bash regress.sh               compare artifacts/regress/<scene>/ against baseline/manifest.json
#                                 last line: BASELINE OK (4) | BASELINE DIFF (n) | BASELINE ERROR (..)
#   bash regress.sh --png-only    same, but the MP4 md5 is ignored (PNG md5 only)
#   BLESS=1 bash regress.sh       re-render and overwrite baseline/manifest.json (re-bless path)
#
# What it does
#   1. refuses to run unless target/release/hwarod + smoke_client already exist (no rebuild here)
#   2. starts its own daemon on a dedicated root/socket (run/regress + run/regress.sock); the
#      development socket run/hwaro.sock is never touched
#   3. renders the 4 scenes with exactly the parameters their smokes use (320x240, seed 20260101,
#      24 fps; kit 120, gltf 48, postfx 120, texlight 24 frames)
#   4. copies frames + mp4 to artifacts/regress/<scene>/ and hashes them
#   5. compares the baseline, or captures a new one with BLESS=1
#
# MP4 md5 is only comparable on the same machine + ffmpeg build that blessed it; --png-only skips it.
# Scope: writes only run/regress*, artifacts/regress/**, baseline/**. The other smokes' artifacts
# (artifacts/{gltf,postfx,texlight,j*}) are never read or removed.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
DRUN=run/regress
SOCK="$ROOT/run/regress.sock"
DLOG=run/regress_daemon.log
CMPLOG=run/regress_compare.log
OUT=artifacts/regress
MANIFEST=baseline/manifest.json

BLESS="${BLESS:-0}"
[ "$BLESS" = "1" ] || BLESS=0
PNG_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --png-only) PNG_ONLY=1 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "regress: unknown argument: $arg" >&2; exit 64 ;;
  esac
done

if [ ! -x "$BIN" ] || [ ! -x "$CLIENT" ]; then
  echo "regress: $BIN or $CLIENT missing — build once: cargo build --release --bins --examples"
  echo "BASELINE ERROR (no binary)"
  exit 1
fi
if [ "$BLESS" -eq 0 ] && [ ! -s "$MANIFEST" ]; then
  echo "regress: no baseline at $MANIFEST — capture one with: BLESS=1 bash regress.sh"
  echo "BASELINE ERROR (no baseline)"
  exit 1
fi

mkdir -p run "$DRUN"
rm -rf "$OUT"
mkdir -p "$OUT"

export HWARO_SOCK="$SOCK"
DPID=""
cleanup() {
  if [ -n "$DPID" ] && kill -0 "$DPID" 2>/dev/null; then
    "$CLIENT" send '{"op":"shutdown"}' >/dev/null 2>&1 || true
    for _ in $(seq 1 50); do kill -0 "$DPID" 2>/dev/null || break; sleep 0.1; done
    kill "$DPID" 2>/dev/null || true
    wait "$DPID" 2>/dev/null || true
  fi
  rm -f "$SOCK"
}
trap cleanup EXIT

"$BIN" daemon --root "$DRUN" --sock "$SOCK" >"$DLOG" 2>&1 &
DPID=$!

ready=0
for _ in $(seq 1 200); do
  if "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then ready=1; break; fi
  kill -0 "$DPID" 2>/dev/null || break
  sleep 0.1
done
if [ "$ready" -ne 1 ]; then
  echo "regress: daemon never answered ping (see $DLOG)"
  tail -5 "$DLOG" || true
  echo "BASELINE ERROR (daemon)"
  exit 1
fi

create_session() { # $1 script, $2 w, $3 h, $4 frames, $5 seed -> session id
  local req out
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
  out=$("$CLIENT" send "$req")
  printf '%s' "$out" | python3 -c 'import json,sys;print(json.load(sys.stdin).get("session_id",""))'
}

submit_session() { # $1 session -> job id
  "$CLIENT" send "{\"op\":\"submit\",\"session_id\":\"$1\"}" \
    | python3 -c 'import json,sys;print(json.load(sys.stdin).get("job_id",""))'
}

render_scene() { # $1 name, $2 script, $3 frames
  local scene="$1" script="$2" frames="$3"
  local sid jid wait_line mp4 src n
  sid=$(create_session "$script" 320 240 "$frames" 20260101)
  if [ -z "$sid" ]; then echo "regress: [$scene] create_session rejected"; return 1; fi
  jid=$(submit_session "$sid")
  if [ -z "$jid" ]; then echo "regress: [$scene] submit rejected"; return 1; fi
  wait_line=$("$CLIENT" wait "$jid" 900)
  if ! printf '%s' "$wait_line" | grep -q 'status=done'; then
    echo "regress: [$scene] render not done: $wait_line"
    tail -6 "$DLOG" || true
    return 1
  fi
  mp4=$("$CLIENT" result "$jid" | sed -n 's/.* mp4=\([^ ]*\).*/\1/p')
  src="$DRUN/artifacts/$jid"
  if [ -z "$mp4" ] || [ ! -s "$mp4" ] || [ ! -d "$src" ]; then
    echo "regress: [$scene] no mp4/frames on disk (mp4='$mp4' src='$src')"
    return 1
  fi
  mkdir -p "$OUT/$scene"
  cp "$src"/frame_*.png "$OUT/$scene/"
  cp "$mp4" "$OUT/$scene/anim.mp4"
  n=$(ls "$OUT/$scene"/frame_*.png | wc -l | tr -d ' ')
  echo "  rendered $scene: job=$jid frames=$n -> $OUT/$scene"
}

echo "== stage3 regress ($ROOT)  out=$OUT  bless=$BLESS png_only=$PNG_ONLY"

rc=0
while IFS='|' read -r scene script frames; do
  [ -z "$scene" ] && continue
  render_scene "$scene" "$script" "$frames" || { rc=1; break; }
done <<'SCENES'
kit|scenes/kit_scene.js|120
gltf|scenes/gltf_scene.js|48
postfx|scenes/postfx_scene.js|120
texlight|scenes/texlight_scene.js|24
SCENES
if [ "$rc" -ne 0 ]; then
  echo "BASELINE ERROR (render)"
  exit 1
fi

set +e
python3 - "$MANIFEST" "$BLESS" "$PNG_ONLY" >"$CMPLOG" 2>&1 <<'PY'
import glob, hashlib, json, os, subprocess, sys, time

manifest_path, bless, png_only = sys.argv[1], sys.argv[2] == "1", sys.argv[3] == "1"
outdir = "artifacts/regress"
W, H, FPS, SEED = 320, 240, 24, 20260101
SCENES = [
    ("kit", "scenes/kit_scene.js", 120),
    ("gltf", "scenes/gltf_scene.js", 48),
    ("postfx", "scenes/postfx_scene.js", 120),
    ("texlight", "scenes/texlight_scene.js", 24),
]

def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

problems = []

def observed(name, script, frames):
    d = os.path.join(outdir, name)
    pngs = []
    for p in sorted(glob.glob(os.path.join(d, "frame_*.png"))):
        try:
            n = int(os.path.basename(p)[len("frame_"):-len(".png")])
        except ValueError:
            continue
        pngs.append({"frame": n, "md5": md5(p), "bytes": os.path.getsize(p)})
    mp4p = os.path.join(d, "anim.mp4")
    if len(pngs) != frames:
        problems.append("%s: %d PNGs rendered, want %d" % (name, len(pngs), frames))
    if not os.path.exists(mp4p):
        problems.append("%s: anim.mp4 missing" % name)
    return {
        "scene": name, "script": script, "width": W, "height": H,
        "frames": frames, "fps": FPS, "seed": SEED,
        "png": pngs,
        "mp4": {"md5": md5(mp4p), "bytes": os.path.getsize(mp4p)} if os.path.exists(mp4p) else None,
    }

entries = [observed(*s) for s in SCENES]
if problems:
    for p in problems:
        print("ERROR " + p)
    sys.exit(1)

old = {}
if os.path.exists(manifest_path) and os.path.getsize(manifest_path) > 0:
    try:
        old = {s["scene"]: s for s in json.load(open(manifest_path)).get("scenes", [])}
    except Exception as e:
        print("WARN could not read old baseline: %s" % e)

if bless:
    ff = ""
    try:
        ff = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    except Exception as e:
        print("WARN ffmpeg -version failed: %s" % e)
    man = {
        "meta": {
            "ffmpeg": ff,
            "hwarod_sha256": hashlib.sha256(open("target/release/hwarod", "rb").read()).hexdigest(),
            "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "seed": SEED, "fps": FPS,
        },
        "scenes": entries,
    }
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w") as f:
        json.dump(man, f, indent=2)
        f.write("\n")
    for e in entries:
        b = old.get(e["scene"])
        same = (b is not None and b.get("png") == e["png"]
                and (b.get("mp4") or {}).get("md5") == (e["mp4"] or {}).get("md5"))
        note = "new" if b is None else ("unchanged" if same else "re-captured (changed)")
        print("  bless %-8s %3d png  mp4=%s  %s" % (e["scene"], len(e["png"]), (e["mp4"] or {}).get("md5", "-")[:12], note))
    print("  meta ffmpeg=%s" % ff[:60])
    print("  meta hwarod_sha256=%s" % man["meta"]["hwarod_sha256"])
    print("MANIFEST %s (%d scenes)" % (manifest_path, len(entries)))
    sys.exit(0)

if not old:
    print("ERROR no usable baseline at %s" % manifest_path)
    sys.exit(1)

bad = set()
# Design §1: PNG md5 is the hard gate everywhere; the MP4 md5 is only comparable on the machine +
# ffmpeg build that blessed it. When the ffmpeg build differs, an MP4 mismatch is a WARN, not a DIFF.
cur_ff = ""
try:
    cur_ff = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
except Exception as e:
    print("WARN ffmpeg -version failed: %s" % e)
base_ff = ""
try:
    base_ff = json.load(open(manifest_path)).get("meta", {}).get("ffmpeg", "")
except Exception as e:
    print("WARN could not read baseline meta: %s" % e)
ff_same = bool(base_ff) and base_ff == cur_ff
if not ff_same:
    print("WARN ffmpeg build differs from the baseline (mp4 md5 becomes advisory; PNG gate unchanged)")
for e in entries:
    name = e["scene"]
    b = old.get(name)
    if b is None:
        print("DIFF scene=%s missing from baseline" % name)
        bad.add(name)
        continue
    for key, want in (("script", e["script"]), ("width", W), ("height", H),
                      ("frames", e["frames"]), ("fps", FPS), ("seed", SEED)):
        if b.get(key) != want:
            print("DIFF scene=%s param %s baseline=%s now=%s" % (name, key, b.get(key), want))
            bad.add(name)
    want_png = {p["frame"]: p for p in b.get("png", [])}
    got_png = {p["frame"]: p for p in e["png"]}
    for f in sorted(set(want_png) | set(got_png)):
        w, g = want_png.get(f), got_png.get(f)
        if w is None:
            print("DIFF scene=%s frame=%04d unexpected frame in new render (md5=%s)" % (name, f, g["md5"]))
            bad.add(name)
        elif g is None:
            print("DIFF scene=%s frame=%04d missing in new render (baseline md5=%s)" % (name, f, w["md5"]))
            bad.add(name)
        elif w["md5"] != g["md5"] or w.get("bytes") != g.get("bytes"):
            print("DIFF scene=%s frame=%04d baseline md5=%s bytes=%s now md5=%s bytes=%s"
                  % (name, f, w["md5"], w.get("bytes"), g["md5"], g.get("bytes")))
            bad.add(name)
    if not png_only:
        bm = (b.get("mp4") or {}).get("md5")
        gm = (e["mp4"] or {}).get("md5")
        if bm != gm:
            if ff_same:
                print("DIFF scene=%s mp4 baseline md5=%s now md5=%s "
                      "(same machine required; use --png-only when the ffmpeg build differs)" % (name, bm, gm))
                bad.add(name)
            else:
                print("WARN scene=%s mp4 md5 differs (baseline ffmpeg=%s now=%s) — not a gate"
                      % (name, base_ff[:40], cur_ff[:40]))
    if name not in bad:
        print("  same  %-8s %3d png  mp4=%s" % (name, len(e["png"]), (e["mp4"] or {}).get("md5", "-")[:12]))

print("DIFFSCENES " + " ".join(e["scene"] for e in entries if e["scene"] in bad))
sys.exit(3 if bad else 0)
PY
py_rc=$?
set -e
cat "$CMPLOG"

if [ "$BLESS" -eq 1 ]; then
  if [ "$py_rc" -eq 0 ]; then
    echo "BASELINE BLESSED (4)"
    exit 0
  fi
  echo "BASELINE ERROR (bless rc=$py_rc)"
  exit 1
fi

if [ "$py_rc" -eq 0 ]; then
  echo "BASELINE OK (4)"
  exit 0
fi
if [ "$py_rc" -eq 3 ]; then
  n=$(sed -n 's/^DIFF scene=\([^ ]*\).*/\1/p' "$CMPLOG" | sort -u | wc -l | tr -d ' ')
  echo "BASELINE DIFF ($n)"
  exit 1
fi
echo "BASELINE ERROR (compare rc=$py_rc)"
exit 1