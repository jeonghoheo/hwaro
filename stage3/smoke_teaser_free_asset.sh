#!/usr/bin/env bash
# stage3 teaser CC0 free-asset smoke: Blender headless import/clean/export of Poly Haven
# Lantern_01 (CC0) -> hwaro hw.kit.gltf load -> 3-frame winter-night render.
#
#   (a) verify input source exists, (b) rebuild assets/teaser/free_lantern.glb with Blender twice
#   and compare md5, (c) static scene/script checks, (d) GLB structure checks (no extensions,
#   embedded image, TRIANGLES attrs), (e) own daemon on own root+socket, (f) hwagent renders twice
#   and validates PNGs/md5/pixels/js_log/summary, (g) TEASER FREE ASSET OK on success.
#   Writes only run/teaser_free_asset* / run/teaser_free_root / run/teaser_free.* and
#   artifacts/teaser_free_asset (never touches run/teaser_free_src).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BLENDER=/opt/homebrew/bin/blender
BUILD_SCRIPT=tools/blender/import_teaser_free_asset.py
SRC_GLTF=run/teaser_free_src/Lantern_01/Lantern_01_1k.gltf
GLB=assets/teaser/free_lantern.glb
GLB_ALT=run/teaser_free_asset_rebuild.glb
SCENE=scenes/teaser_free_asset_scene.js
DRUN=run/teaser_free_root
SOCK="$ROOT/run/teaser_free.sock"
DLOG=run/teaser_free_daemon.log
BLOG=run/teaser_free_build.log
BLOG2=run/teaser_free_rebuild.log
CLOG=run/teaser_free_cargo.log
CHECKS_LOG=run/teaser_free_checks.log
OUT=artifacts/teaser_free_asset
W=1280
H=720
FRAMES=3
SEED=20261215
SHOTS="free_lantern_hero,free_lantern_angle,free_lantern_close"

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 teaser free asset smoke ($ROOT)"

# --- 0. input source must exist (explicit failure) --------------------------
if [ ! -s "$SRC_GLTF" ]; then
  echo "  FAIL  input source missing: $SRC_GLTF"
  echo "  (expected CC0 Poly Haven Lantern_01 1k glTF + bin + textures under run/teaser_free_src/Lantern_01)"
  echo "== TEASER FREE ASSET FAILED: missing input source"
  exit 1
fi
ok "input source present: $SRC_GLTF ($(wc -c < "$SRC_GLTF" | tr -d ' ') bytes)"

# --- 1. own namespace only --------------------------------------------------
mkdir -p run
rm -rf "$OUT" "$DRUN"
rm -f "$SOCK" "$DLOG" "$GLB_ALT" "$BLOG" "$BLOG2" "$CLOG" "$CHECKS_LOG"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT, $DRUN rebuilt (other run/artifacts untouched, teaser_free_src kept)"

# --- 2. Blender headless GLB import/clean/export (twice, md5 must match) ----
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$SRC_GLTF" "$GLB" >"$BLOG" 2>&1 \
   && grep -q 'BUILD OK free_lantern' "$BLOG" && [ -s "$GLB" ]; then
  ok "blender build: $(grep 'BUILD free_lantern' "$BLOG" | tail -1)"
else
  bad "blender build failed (see $BLOG)"
  tail -20 "$BLOG" || true
fi
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$SRC_GLTF" "$GLB_ALT" >"$BLOG2" 2>&1 \
   && grep -q 'BUILD OK free_lantern' "$BLOG2" && [ -s "$GLB_ALT" ]; then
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
rm -f "$GLB_ALT"

# --- 3. GLB structure checks ------------------------------------------------
if [ -s "$GLB" ]; then
  n_ext=$(grep -a -c '"extensionsUsed"\|"extensionsRequired"\|"extensions"' "$GLB" || true)
  n_uri=$(grep -a -c '"uri"' "$GLB" || true)
  if [ "$n_ext" -eq 0 ] && [ "$n_uri" -eq 0 ]; then
    ok "glb structure: 0 extension tokens, 0 object uri tokens (single embedded buffer/images)"
  else
    bad "glb structure: extensions=$n_ext uri=$n_uri"
  fi
  if grep -a -q '"POSITION"' "$GLB" && grep -a -q '"NORMAL"' "$GLB" \
     && grep -a -q '"TEXCOORD_0"' "$GLB" && grep -a -q '"indices"' "$GLB" \
     && grep -a -q 'image/jpeg\|image/png' "$GLB" && grep -a -q '"bufferView"' "$GLB"; then
    ok "glb structure: POSITION/NORMAL/TEXCOORD_0/indices/embedded image present"
  else
    bad "glb structure: missing POSITION/NORMAL/TEXCOORD_0/indices/embedded image tokens"
  fi
  if ! grep -a -q '"JOINTS_0"\|"WEIGHTS_0"\|"skins"\|"animations"' "$GLB"; then
    ok "glb structure: no skin/animation tokens (static prop)"
  else
    bad "glb structure: unexpected skin/animation tokens present"
  fi
else
  bad "glb missing: $GLB"
fi

# --- 4. static checks: scene kit-only/deterministic, script token-free ------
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
if grep -q 'hw\.kit\.gltf("assets/teaser/free_lantern.glb")' "$SCENE" \
   && grep -q 'TEASER FREE free_lantern' "$SCENE" \
   && grep -q 'TEASER FRAME t=' "$SCENE"; then
  ok "scene loads assets/teaser/free_lantern.glb and declares TEASER FREE/FRAME logs"
else
  bad "scene missing gltf path or TEASER FREE/FRAME log lines"
fi
FORBIDDEN_I="py""thon3"
n_ext=$(grep -c "$FORBIDDEN_I" "${BASH_SOURCE[0]}" || true)
n_forbid=$(grep -c 'j''q' "${BASH_SOURCE[0]}" || true)
if [ "$n_ext" -eq 0 ] && [ "$n_forbid" -eq 0 ]; then
  ok "smoke script has 0 external interpreter tokens and 0 JSON-processor tokens"
else
  bad "smoke script contains forbidden tokens (interpreter=$n_ext jsonproc=$n_forbid)"
fi

# --- 5. cargo build + own daemon --------------------------------------------
if cargo build --release --bins --examples >"$CLOG" 2>&1 \
   && [ -x target/release/hwarod ] \
   && [ -x target/release/examples/smoke_client ] \
   && [ -x target/release/examples/hwagent ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "cargo build failed (see $CLOG)"
  tail -20 "$CLOG" || true
  echo "== TEASER FREE ASSET FAILED: build"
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
  echo "== TEASER FREE ASSET FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

# --- 6. render twice + validate + copy + summary in one Rust CLI pass -------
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

# --- 7. summary presence + js_log TEASER FREE/FRAME ------------------------
if [ -s "$OUT/summary.json" ]; then
  ok "summary written: $OUT/summary.json"
else
  bad "missing $OUT/summary.json"
fi
if [ -s "$OUT/result.json" ] && grep -q 'TEASER FREE free_lantern' "$OUT/result.json"; then
  ok "js_log contains TEASER FREE free_lantern"
else
  bad "result.json missing TEASER FREE free_lantern js_log line"
fi
n_fr=$(grep -a -o 'TEASER FRAME t=' "$OUT/result.json" 2>/dev/null | wc -l | tr -d ' ')
if [ "$n_fr" -eq "$FRAMES" ]; then
  ok "js_log has $FRAMES TEASER FRAME lines"
else
  bad "js_log TEASER FRAME line count $n_fr != $FRAMES"
fi
if [ -s "$OUT/summary.json" ] && \
   grep -Eq '"determinism_ok"[[:space:]]*:[[:space:]]*true' "$OUT/summary.json" && \
   grep -Eq '"distinct_md5"[[:space:]]*:[[:space:]]*true' "$OUT/summary.json"; then
  ok "summary determinism_ok=true distinct_md5=true"
else
  bad "summary missing determinism_ok=true / distinct_md5=true"
fi

if [ "$fails" -eq 0 ]; then
  echo "TEASER FREE ASSET OK"
  exit 0
fi
echo "TEASER FREE ASSET FAILED ($fails check(s))"
exit 1
