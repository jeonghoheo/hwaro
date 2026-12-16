#!/usr/bin/env bash
# stage3 teaser asset smoke: Blender headless GLB build -> hwaro hw.kit.gltf load -> 2-frame render.
#
#   (a) rebuild assets/teaser/clay_matrioshka.glb with Blender (no render in Blender), build twice
#       and compare md5, (b) static scene/script checks, (c) own daemon on own root+socket,
#       (d) hwagent run-scene renders twice, validates PNGs/md5/pixels/js_log, writes summary.json,
#       (e) TEASER ASSET OK on success. Scope: writes only run/teaser_asset_* and artifacts/teaser_asset.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BLENDER=/opt/homebrew/bin/blender
BUILD_SCRIPT=tools/blender/build_teaser_prop.py
GLB=assets/teaser/clay_matrioshka.glb
GLB_ALT=run/teaser_asset_rebuild.glb
SCENE=scenes/teaser_clay_prop_scene.js
DRUN=run/teaser_asset_root
SOCK="$ROOT/run/teaser_asset.sock"
DLOG=run/teaser_asset_daemon.log
BLOG=run/teaser_asset_build.log
BLOG2=run/teaser_asset_rebuild.log
CLOG=run/teaser_asset_cargo.log
CHECKS_LOG=run/teaser_asset_checks.log
OUT=artifacts/teaser_asset
W=1280
H=720
FRAMES=2
SEED=20261215
SHOTS="clay_hero,clay_angle"

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 teaser asset smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
mkdir -p run
rm -rf "$OUT" "$DRUN"
rm -f "$SOCK" "$DLOG" "$GLB_ALT"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT, $DRUN rebuilt (other run/artifacts untouched)"

# --- 1. Blender headless GLB build (twice, md5 must match) ------------------
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$GLB" >"$BLOG" 2>&1 \
   && grep -q 'BUILD OK clay_matrioshka' "$BLOG" && [ -s "$GLB" ]; then
  ok "blender build: $(grep 'BUILD clay_matrioshka' "$BLOG" | tail -1)"
else
  bad "blender build failed (see $BLOG)"
  tail -20 "$BLOG" || true
fi
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$GLB_ALT" >"$BLOG2" 2>&1 \
   && grep -q 'BUILD OK clay_matrioshka' "$BLOG2" && [ -s "$GLB_ALT" ]; then
  md5_a=$(md5 -q "$GLB")
  md5_b=$(md5 -q "$GLB_ALT")
  if [ -n "$md5_a" ] && [ "$md5_a" = "$md5_b" ]; then
    ok "glb build determinism: 2 builds md5 identical ($md5_a) bytes=$(wc -c < "$GLB" | tr -d ' ')"
  else
    bad "glb build md5 differs across 2 builds: $md5_a vs $md5_b"
  fi
else
  bad "blender rebuild failed (see $BLOG2)"
  tail -20 "$BLOG2" || true
fi

# --- 2. static checks: scene kit-only/deterministic, script token-free ------
n_tri=$(grep -c 'hw\.tri' "$SCENE" || true)
n_reset=$(grep -c 'hw\.reset' "$SCENE" || true)
n_rand=$(grep -c 'Math\.random\|Date\.now\|new Date' "$SCENE" || true)
n_kit=$(grep -c 'hw\.kit\.' "$SCENE" || true)
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ] && [ "$n_kit" -gt 0 ]; then
  ok "scene has 0 raw geometry ops (hw.kit calls=$n_kit)"
else
  bad "scene raw op check failed (hw.tri=$n_tri hw.reset=$n_reset hw.kit=$n_kit)"
fi
if [ "$n_rand" -eq 0 ]; then
  ok "scene is deterministic: 0 Math.random/Date calls"
else
  bad "scene uses random/clock calls (count=$n_rand)"
fi
if grep -q 'hw\.kit\.gltf("assets/teaser/clay_matrioshka.glb")' "$SCENE" \
   && grep -q 'TEASER ASSET clay_matrioshka' "$SCENE" \
   && grep -q 'TEASER FRAME t=' "$SCENE"; then
  ok "scene loads assets/teaser/clay_matrioshka.glb and declares TEASER ASSET/FRAME logs"
else
  bad "scene missing gltf path or TEASER ASSET/FRAME log lines"
fi
FORBIDDEN_I="py""thon3"
n_ext=$(grep -c "$FORBIDDEN_I" "${BASH_SOURCE[0]}" || true)
if [ "$n_ext" -eq 0 ]; then
  ok "smoke script has 0 external interpreter tokens"
else
  bad "smoke script contains external interpreter token (count=$n_ext)"
fi

# --- 3. cargo build + own daemon --------------------------------------------
if cargo build --release --bins --examples >"$CLOG" 2>&1 \
   && [ -x target/release/hwarod ] \
   && [ -x target/release/examples/smoke_client ] \
   && [ -x target/release/examples/hwagent ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "cargo build failed (see $CLOG)"
  tail -20 "$CLOG" || true
  echo "== TEASER ASSET FAILED: build"
  exit 1
fi

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
AGENT=target/release/examples/hwagent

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
  echo "== TEASER ASSET FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

# --- 4. render twice + validate + copy + summary in one Rust CLI pass -------
if "$AGENT" run-scene \
  --scene "$SCENE" --out "$OUT" --run-root "$DRUN" --sock "$SOCK" \
  --width "$W" --height "$H" --frames "$FRAMES" --fps 24 --seed "$SEED" \
  --runs 2 --shots "$SHOTS" \
  2>&1 | tee "$CHECKS_LOG"; then
  ok "hwagent run-scene: 2 renders, validation, copy, summary"
else
  bad "hwagent run-scene failed (see $CHECKS_LOG)"
  tail -30 "$CHECKS_LOG" || true
fi

# --- 5. summary presence + TEASER ASSET js_log ------------------------------
if [ -s "$OUT/summary.json" ]; then
  ok "summary written: $OUT/summary.json"
else
  bad "missing $OUT/summary.json"
fi
if [ -s "$OUT/result.json" ] && grep -q 'TEASER ASSET clay_matrioshka' "$OUT/result.json"; then
  ok "js_log contains TEASER ASSET clay_matrioshka"
else
  bad "result.json missing TEASER ASSET clay_matrioshka js_log line"
fi
if [ -s "$OUT/summary.json" ] && \
   grep -Eq '"determinism_ok"[[:space:]]*:[[:space:]]*true' "$OUT/summary.json" && \
   grep -Eq '"distinct_md5"[[:space:]]*:[[:space:]]*true' "$OUT/summary.json"; then
  ok "summary determinism_ok=true distinct_md5=true"
else
  bad "summary missing determinism_ok=true / distinct_md5=true"
fi

if [ "$fails" -eq 0 ]; then
  echo "TEASER ASSET OK"
  exit 0
fi
echo "TEASER ASSET FAILED ($fails check(s))"
exit 1
