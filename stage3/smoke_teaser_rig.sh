#!/usr/bin/env bash
# stage3 teaser character rig PoC smoke: Blender headless GLB build (skin+morph+anim+PNG texture)
# -> hwaro hw.kit.gltf load + pose(t, "wave") -> 5-frame render.
#
#   (a) rebuild assets/teaser/clay_test_character.glb with Blender twice and compare md5,
#   (b) static scene/script checks (kit-only, deterministic, no external interpreter tokens),
#   (c) GLB byte/text structure checks (no extensions, skin/animation/morph/embedded PNG present),
#   (d) own daemon on own root+socket, (e) hwagent renders twice and validates PNGs/md5/pixels/
#       js_log/summary, (f) TEASER RIG OK on success. Writes only run/teaser_rig_* and
#       artifacts/teaser_rig.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BLENDER=/opt/homebrew/bin/blender
BUILD_SCRIPT=tools/blender/build_teaser_character.py
GLB=assets/teaser/clay_test_character.glb
GLB_ALT=run/teaser_rig_rebuild.glb
SCENE=scenes/teaser_character_rig_scene.js
DRUN=run/teaser_rig_root
SOCK="$ROOT/run/teaser_rig.sock"
DLOG=run/teaser_rig_daemon.log
BLOG=run/teaser_rig_build.log
BLOG2=run/teaser_rig_rebuild.log
CLOG=run/teaser_rig_cargo.log
CHECKS_LOG=run/teaser_rig_checks.log
OUT=artifacts/teaser_rig
W=1280
H=720
FRAMES=5
SEED=20261215
SHOTS="rig_rest,rig_lift_a,rig_up,rig_down,rig_up_morph_b"

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 teaser rig smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
mkdir -p run
rm -rf "$OUT" "$DRUN"
rm -f "$SOCK" "$DLOG" "$GLB_ALT" "$BLOG" "$BLOG2" "$CLOG" "$CHECKS_LOG"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT, $DRUN rebuilt (other run/artifacts untouched)"

# --- 1. Blender headless GLB build (twice, md5 must match) ------------------
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$GLB" >"$BLOG" 2>&1 \
   && grep -q 'BUILD OK clay_test_character' "$BLOG" && [ -s "$GLB" ]; then
  ok "blender build: $(grep 'BUILD clay_test_character' "$BLOG" | tail -1)"
else
  bad "blender build failed (see $BLOG)"
  tail -20 "$BLOG" || true
fi
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$GLB_ALT" >"$BLOG2" 2>&1 \
   && grep -q 'BUILD OK clay_test_character' "$BLOG2" && [ -s "$GLB_ALT" ]; then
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

# --- 2. GLB structure checks (hwaro constraints, raw greps on GLB bytes) ----
if [ -s "$GLB" ]; then
  n_ext=$(grep -a -c '"extensionsUsed"\|"extensionsRequired"\|"extensions"' "$GLB" || true)
  n_uri=$(grep -a -c '"uri"' "$GLB" || true)
  if [ "$n_ext" -eq 0 ] && [ "$n_uri" -eq 0 ]; then
    ok "glb structure: 0 extension tokens, 0 object uri tokens (single embedded buffer/images)"
  else
    bad "glb structure: extensions=$n_ext uri=$n_uri"
  fi
  if grep -a -q '"JOINTS_0"' "$GLB" && grep -a -q '"WEIGHTS_0"' "$GLB" \
     && grep -a -q '"skins"' "$GLB" && grep -a -q '"animations"' "$GLB" \
     && grep -a -q '"targets"' "$GLB" && grep -a -q '"path":"weights"' "$GLB" \
     && grep -a -q '"TEXCOORD_0"' "$GLB" && grep -a -q '"NORMAL"' "$GLB" \
     && grep -a -q 'image/png' "$GLB"; then
    ok "glb structure: JOINTS_0/WEIGHTS_0/skins/animations/morph targets/weights channel/TEXCOORD_0/NORMAL/embedded image/png present"
  else
    bad "glb structure: missing required skin/anim/morph/embedded PNG tokens"
  fi
  if ! grep -a -q '"JOINTS_1"\|"WEIGHTS_1"\|"TEXCOORD_1"' "$GLB"; then
    ok "glb structure: no JOINTS_1/WEIGHTS_1/TEXCOORD_1"
  else
    bad "glb structure: forbidden JOINTS_1/WEIGHTS_1/TEXCOORD_1 present"
  fi
else
  bad "glb missing: $GLB"
fi

# --- 3. static checks: scene kit-only/deterministic, script token-free ------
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
if grep -q 'hw\.kit\.gltf("assets/teaser/clay_test_character.glb")' "$SCENE" \
   && grep -q 'model\.pose(step\.time, "wave")' "$SCENE" \
   && grep -q 'TEASER RIG clay_test_character' "$SCENE" \
   && grep -q 'TEASER FRAME t=' "$SCENE"; then
  ok "scene loads assets/teaser/clay_test_character.glb, poses wave, declares TEASER RIG/FRAME logs"
else
  bad "scene missing gltf path, wave pose call, or TEASER RIG/FRAME log lines"
fi
FORBIDDEN_I="py""thon3"
n_ext=$(grep -c "$FORBIDDEN_I" "${BASH_SOURCE[0]}" || true)
n_forbid=$(grep -c 'j''q' "${BASH_SOURCE[0]}" || true)
if [ "$n_ext" -eq 0 ] && [ "$n_forbid" -eq 0 ]; then
  ok "smoke script has 0 external interpreter tokens and 0 JSON-processor tokens"
else
  bad "smoke script contains forbidden tokens (interpreter=$n_ext jsonproc=$n_forbid)"
fi

# --- 4. cargo build + own daemon --------------------------------------------
if cargo build --release --bins --examples >"$CLOG" 2>&1 \
   && [ -x target/release/hwarod ] \
   && [ -x target/release/examples/smoke_client ] \
   && [ -x target/release/examples/hwagent ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "cargo build failed (see $CLOG)"
  tail -20 "$CLOG" || true
  echo "== TEASER RIG FAILED: build"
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
  echo "== TEASER RIG FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

# --- 5. render twice + validate + copy + summary in one Rust CLI pass -------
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

# --- 6. summary presence + js_log TEASER RIG/FRAME ------------------------
if [ -s "$OUT/summary.json" ]; then
  ok "summary written: $OUT/summary.json"
else
  bad "missing $OUT/summary.json"
fi
if [ -s "$OUT/result.json" ] && grep -q 'TEASER RIG clay_test_character' "$OUT/result.json"; then
  ok "js_log contains TEASER RIG clay_test_character"
else
  bad "result.json missing TEASER RIG clay_test_character js_log line"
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
if [ -s "$OUT/result.json" ] && grep -a -q 'TEASER FRAME t=2 shot=rig_up' "$OUT/result.json" \
   && grep -a -q 'TEASER FRAME t=4 shot=rig_up_morph_b' "$OUT/result.json"; then
  ok "pose frames t=2 rig_up and t=4 rig_up_morph_b both logged (morph-only pair)"
else
  bad "missing rig_up / rig_up_morph_b frame logs"
fi

if [ "$fails" -eq 0 ]; then
  echo "TEASER RIG OK"
  exit 0
fi
echo "TEASER RIG FAILED ($fails check(s))"
exit 1
