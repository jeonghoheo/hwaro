#!/usr/bin/env bash
# stage3 smoke_teaser_body.sh — teaser body B1 end-to-end smoke:
#   static scene checks (kit-only, deterministic, 13 shots) -> Blender headless rebuild twice into
#   run/teaser_body_smoke_build{1,2} (2 builds md5 identical + matching assets + build_meta ok)
#   -> GLB byte/structure checks (2 primitives, 2 materials, 2 embedded 512 PNGs, skin/weights) ->
#   own daemon/root/socket -> hwagent run-scene --runs 2 (13 frames 1920x1080) -> dims/md5
#   determinism/13 distinct shots/pixel sanity/js_log/shots/result status=done ->
#   artifacts/teaser_body -> daemon shutdown and socket cleanup.
#   Last line on success: TEASER BODY OK (exit 0), else TEASER BODY FAILED (exit 1).
# Writes only run/teaser_body_smoke_* and artifacts/teaser_body. No external interpreter tokens.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BLENDER=/opt/homebrew/bin/blender
BUILD_SCRIPT=tools/blender/build_teaser_body.py
SCENE=scenes/teaser_body_scene.js
RUN1=run/teaser_body_smoke_build1
RUN2=run/teaser_body_smoke_build2
DRUN=run/teaser_body_smoke_root
SOCK="$ROOT/run/teaser_body_smoke.sock"
DLOG=run/teaser_body_smoke_daemon.log
BLOG1=run/teaser_body_smoke_build1.log
BLOG2=run/teaser_body_smoke_build2.log
CLOG=run/teaser_body_smoke_cargo.log
CHECKS_LOG=run/teaser_body_smoke_checks.log
OUT=artifacts/teaser_body
W=1920
H=1080
FRAMES=13
SEED=20261216
SHOTS="jh_front,jh_threequarter,jh_side,jh_back,lena_front,lena_threequarter,lena_side,lena_back,jh_detail,lena_detail,glove_closeup,boots_detail,test_pose_pair"
SHOT_NAMES=(jh_front jh_threequarter jh_side jh_back lena_front lena_threequarter lena_side lena_back jh_detail lena_detail glove_closeup boots_detail test_pose_pair)

fails=0
T0=$(date +%s)
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 teaser body B1 smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
mkdir -p run artifacts
rm -rf "$OUT" "$DRUN" "$RUN1" "$RUN2"
rm -f "$SOCK" "$DLOG" "$BLOG1" "$BLOG2" "$CLOG" "$CHECKS_LOG"
mkdir -p "$OUT" "$DRUN" "$RUN1" "$RUN2"
ok "clean: $OUT, $DRUN, $RUN1, $RUN2 rebuilt (other run/artifacts untouched)"

# --- 1. static scene checks: kit-only, deterministic, 13 shots -------------
n_tri=$(grep -c 'hw\.tri' "$SCENE" || true)
n_reset=$(grep -c 'hw\.reset' "$SCENE" || true)
n_rand=$(grep -c 'Math\.random\|Date\.now\|new Date' "$SCENE" || true)
n_kit=$(grep -c 'hw\.kit\.' "$SCENE" || true)
n_raw=$(grep -c 'hw\.mesh\|hw\.draw\|hw\.camera\|hw\.light' "$SCENE" || true)
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ] && [ "$n_raw" -eq 0 ] && [ "$n_kit" -gt 0 ]; then
  ok "scene kit-only: hw.kit calls=$n_kit raw ops (tri/reset/mesh/draw/camera/light)=0"
else
  bad "scene kit-only check failed (tri=$n_tri reset=$n_reset raw=$n_raw kit=$n_kit)"
fi
if [ "$n_rand" -eq 0 ]; then
  ok "scene deterministic: 0 Math.random/Date.now/new Date calls"
else
  bad "scene random/clock calls count=$n_rand"
fi
if grep -q 'hw\.kit\.gltf("assets/teaser/body/jeongho_body.glb")' "$SCENE" \
   && grep -q 'hw\.kit\.gltf("assets/teaser/body/lena_body.glb")' "$SCENE" \
   && grep -q 'hw\.kit\.clay(' "$SCENE" \
   && grep -q 'hw\.kit\.postFX(' "$SCENE" \
   && grep -q 'TEASER BODY ' "$SCENE" \
   && grep -q 'TEASER FRAME t=' "$SCENE" \
   && grep -q 'testpose' "$SCENE"; then
  ok "scene loads both body GLBs, uses hw.kit.clay+postFX, declares TEASER BODY/FRAME logs and testpose"
else
  bad "scene missing gltf paths / clay / postFX / TEASER BODY|FRAME log lines / testpose"
fi
if grep -q 'tonemap: "none"' "$SCENE" && grep -q 'bloom: 0.0' "$SCENE"; then
  ok "scene uses 8-bit finish path (tonemap none, bloom 0; 128MiB texture budget)"
else
  bad "scene missing 8-bit finish settings (tonemap none / bloom 0)"
fi
miss_names=0
for sname in "${SHOT_NAMES[@]}"; do
  if ! grep -q "name: \"${sname}\"" "$SCENE"; then
    bad "scene missing shot definition: $sname"
    miss_names=$((miss_names + 1))
  fi
done
if [ "$miss_names" -eq 0 ]; then
  ok "scene defines all $FRAMES shots (jh/lena front, 3/4, side, back + details + test pose)"
fi
FORBIDDEN_I="py""thon3"
FORBIDDEN_J="j""q"
n_forbid_i=$(grep -c "$FORBIDDEN_I" "${BASH_SOURCE[0]}" || true)
n_forbid_j=$(grep -c "$FORBIDDEN_J" "${BASH_SOURCE[0]}" || true)
if [ "$n_forbid_i" -eq 0 ] && [ "$n_forbid_j" -eq 0 ]; then
  ok "smoke script has 0 external interpreter tokens and 0 JSON-processor tokens"
else
  bad "smoke script contains forbidden tokens (interpreter=$n_forbid_i jsonproc=$n_forbid_j)"
fi

# --- 2. Blender rebuild twice -> md5 determinism + assets match + meta ok ---
build_once() { # $1 out_dir, $2 log, $3 label
  local out="$1" log="$2" label="$3"
  local bt0 bt1
  bt0=$(date +%s)
  if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- "$out" >"$log" 2>&1 \
     && grep -q 'BUILD OK teaser_body' "$log" \
     && [ -s "$out/jeongho_body.glb" ] && [ -s "$out/lena_body.glb" ] \
     && [ -s "$out/build_meta.json" ] \
     && grep -q '"ok": true' "$out/build_meta.json" \
     && ! grep -q '"ok": false' "$out/build_meta.json"; then
    bt1=$(date +%s)
    ok "$label ($((bt1 - bt0))s): $(grep 'BUILD OK teaser_body' "$log" | tail -1)"
  else
    bad "$label failed (see $log)"
    tail -20 "$log" || true
  fi
}
build_once "$RUN1" "$BLOG1" "blender build 1"
build_once "$RUN2" "$BLOG2" "blender build 2"
for ch in jeongho lena; do
  a_assets=$(md5 -q "assets/teaser/body/${ch}_body.glb" 2>/dev/null || true)
  a_b1=$(md5 -q "$RUN1/${ch}_body.glb" 2>/dev/null || true)
  a_b2=$(md5 -q "$RUN2/${ch}_body.glb" 2>/dev/null || true)
  if [ -n "$a_assets" ] && [ "$a_b1" = "$a_b2" ] && [ "$a_b1" = "$a_assets" ]; then
    ok "glb determinism ${ch}: build1=build2=assets md5=$a_assets bytes=$(wc -c < "assets/teaser/body/${ch}_body.glb" | tr -d ' ')"
  else
    bad "glb md5 mismatch ${ch}: assets=$a_assets build1=$a_b1 build2=$a_b2"
  fi
done
if [ -s "assets/teaser/body/build_meta.json" ] \
   && grep -q '"primitives": 2' "assets/teaser/body/build_meta.json" \
   && grep -q '"materials": 2' "assets/teaser/body/build_meta.json" \
   && grep -q '"images": 2' "assets/teaser/body/build_meta.json" \
   && grep -q '"joints": 104' "assets/teaser/body/build_meta.json" \
   && grep -q '"max_influences": 4' "assets/teaser/body/build_meta.json" \
   && grep -q '"zero_weight_vertices": 0' "assets/teaser/body/build_meta.json"; then
  ok "build_meta B1: primitives 2 / materials 2 / images 2 / joints 104 / max_influences 4 / zero_weight 0"
else
  bad "build_meta missing expected B1 contract values (primitives/materials/images/joints/weights)"
fi

# --- 3. GLB structure checks (hwaro constraints, raw greps on GLB bytes) ----
for ch in jeongho lena; do
  g="assets/teaser/body/${ch}_body.glb"
  if [ ! -s "$g" ]; then
    bad "glb missing: $g"
    continue
  fi
  n_ext=$(grep -a -o '"extensionsUsed"\|"extensionsRequired"\|"extensions"' "$g" | wc -l | tr -d ' ' || true)
  n_uri=$(grep -a -o '"uri"' "$g" | wc -l | tr -d ' ' || true)
  if [ "$n_ext" -eq 0 ] && [ "$n_uri" -eq 0 ]; then
    ok "glb structure ${ch}: 0 extension tokens, 0 uri tokens (single embedded buffer/images)"
  else
    bad "glb structure ${ch}: extension tokens=$n_ext uri tokens=$n_uri"
  fi
  if grep -a -q '"JOINTS_0"' "$g" && grep -a -q '"WEIGHTS_0"' "$g" \
     && grep -a -q '"TEXCOORD_0"' "$g" && grep -a -q '"NORMAL"' "$g" \
     && grep -a -q '"skins"' "$g" && grep -a -q '"testpose"' "$g" \
     && grep -a -q 'image/png' "$g" && grep -a -q '"bufferView"' "$g"; then
    ok "glb structure ${ch}: JOINTS_0/WEIGHTS_0/TEXCOORD_0/NORMAL/skins/testpose/embedded PNG present"
  else
    bad "glb structure ${ch}: missing required skin/attr/embedded PNG tokens"
  fi
  if ! grep -a -q '"JOINTS_1"\|"WEIGHTS_1"\|"TEXCOORD_1"' "$g"; then
    ok "glb structure ${ch}: no JOINTS_1/WEIGHTS_1/TEXCOORD_1"
  else
    bad "glb structure ${ch}: forbidden JOINTS_1/WEIGHTS_1/TEXCOORD_1 present"
  fi
  n_png=$(grep -a -o 'image/png' "$g" | wc -l | tr -d ' ' || true)
  prim_line=$(grep -a -o '"primitives":\[[^]]*\]' "$g" | head -1 || true)
  n_prim=$(printf '%s' "$prim_line" | grep -o '"indices"' | wc -l | tr -d ' ' || true)
  if [ "$n_png" -eq 2 ] && [ "$n_prim" -eq 2 ] \
     && printf '%s' "$prim_line" | grep -q '"material":1'; then
    ok "glb structure ${ch}: 2 primitives (materials 0/1), 2 embedded PNG images"
  else
    bad "glb structure ${ch}: primitives=$n_prim pngs=$n_png (want 2/2 with material 1)"
  fi
done

# --- 4. cargo build + own daemon on own root/socket -------------------------
if cargo build --release --bins --examples >"$CLOG" 2>&1 \
   && [ -x target/release/hwarod ] \
   && [ -x target/release/examples/smoke_client ] \
   && [ -x target/release/examples/hwagent ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "cargo build failed (see $CLOG)"
  tail -20 "$CLOG" || true
  echo "TEASER BODY FAILED: build"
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
    for _ in $(seq 1 60); do kill -0 "$DPID" 2>/dev/null || break; sleep 0.1; done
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
  echo "TEASER BODY FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

# --- 5. hwagent: 2 renders, 13 frames 1920x1080, validation, copy, summary --
RUN_T0=$(date +%s)
if "$AGENT" run-scene \
  --scene "$SCENE" --out "$OUT" --run-root "$DRUN" --sock "$SOCK" \
  --width "$W" --height "$H" --frames "$FRAMES" --fps 24 --seed "$SEED" \
  --runs 2 --shots "$SHOTS" --timeout 900 \
  2>&1 | tee "$CHECKS_LOG"; then
  ok "hwagent run-scene: 2 renders, all checks passed, artifacts copied"
else
  bad "hwagent run-scene failed (see $CHECKS_LOG)"
  tail -30 "$CHECKS_LOG" || true
fi
RUN_T1=$(date +%s)
RUN_WALL=$((RUN_T1 - RUN_T0))
ok "render+validate wall_s=$RUN_WALL"

# --- 6. independent output checks ------------------------------------------
n_png=$(ls "$OUT"/frame_*.png 2>/dev/null | wc -l | tr -d ' ')
if [ "$n_png" -eq "$FRAMES" ]; then
  ok "output frames: $n_png/$FRAMES PNGs in $OUT"
else
  bad "output frame count $n_png != $FRAMES in $OUT"
fi
if command -v file >/dev/null 2>&1; then
  bad_dims=0
  for t in $(seq 0 $((FRAMES - 1))); do
    f=$(printf '%s/frame_%04d.png' "$OUT" "$t")
    if [ ! -s "$f" ] || ! file "$f" | grep -q '1920 x 1080'; then
      bad_dims=$((bad_dims + 1))
    fi
  done
  if [ "$bad_dims" -eq 0 ]; then
    ok "output dims: ${FRAMES}/${FRAMES} frames are 1920x1080"
  else
    bad "output dims: $bad_dims frame(s) missing or not 1920x1080"
  fi
fi
if [ -s "$OUT/summary.json" ]; then
  ok "summary written: $OUT/summary.json"
  if grep -Eq '"determinism_ok"[[:space:]]*:[[:space:]]*true' "$OUT/summary.json" \
     && grep -a -F -q "determinism: ${FRAMES}/${FRAMES} frame PNG md5 identical across 2 render(s)" "$OUT/summary.json"; then
    ok "determinism: ${FRAMES}/${FRAMES} frame md5 identical across 2 renders"
  else
    bad "summary determinism_ok not true or determinism detail missing"
  fi
  if grep -Eq '"distinct_md5"[[:space:]]*:[[:space:]]*true' "$OUT/summary.json"; then
    ok "distinct: all $FRAMES shots have distinct frame md5"
  else
    bad "summary distinct_md5 not true"
  fi
  n_pix=$(grep -c '"name": "pixel_t' "$OUT/summary.json" || true)
  if [ "$n_pix" -eq "$FRAMES" ] && ! grep -q '"ok": false' "$OUT/summary.json"; then
    ok "pixel sanity: $n_pix/$FRAMES pixel_t checks ok, 0 failed checks in summary"
  else
    bad "pixel sanity checks count=$n_pix or summary has failed check"
  fi
else
  bad "missing $OUT/summary.json"
fi
if [ -s "$OUT/result.json" ]; then
  if grep -Eq '"status"[[:space:]]*:[[:space:]]*"done"' "$OUT/result.json"; then
    ok "result.json status=done"
  else
    bad "result.json status not done"
  fi
  if grep -a -F -q 'TEASER BODY jeongho path=assets/teaser/body/jeongho_body.glb' "$OUT/result.json" \
     && grep -a -F -q 'TEASER BODY lena path=assets/teaser/body/lena_body.glb' "$OUT/result.json"; then
    ok "js_log: TEASER BODY jeongho + lena lines present"
  else
    bad "js_log missing TEASER BODY jeongho/lena lines"
  fi
  n_shot=$(grep -a -o 'TEASER BODY SHOT t=' "$OUT/result.json" | wc -l | tr -d ' ')
  n_fr=$(grep -a -o 'TEASER FRAME t=' "$OUT/result.json" | wc -l | tr -d ' ')
  if [ "$n_shot" -eq "$FRAMES" ] && [ "$n_fr" -eq "$FRAMES" ]; then
    ok "js_log: $n_shot TEASER BODY SHOT lines and $n_fr TEASER FRAME lines"
  else
    bad "js_log counts: SHOT=$n_shot FRAME=$n_fr (want $FRAMES/$FRAMES)"
  fi
  miss=0
  for i in $(seq 0 $((FRAMES - 1))); do
    sname="${SHOT_NAMES[$i]}"
    if ! grep -a -F -q "TEASER FRAME t=${i} shot=${sname} " "$OUT/result.json"; then
      bad "js_log missing TEASER FRAME t=$i shot=$sname"
      miss=$((miss + 1))
    fi
  done
  if [ "$miss" -eq 0 ]; then
    ok "js_log: all $FRAMES shot names logged in order"
  fi
else
  bad "missing $OUT/result.json"
fi

# --- 7. daemon shutdown + socket cleanup ------------------------------------
if [ -n "${DPID:-}" ] && kill -0 "$DPID" 2>/dev/null; then
  "$CLIENT" send '{"op":"shutdown"}' >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do kill -0 "$DPID" 2>/dev/null || break; sleep 0.1; done
  if kill -0 "$DPID" 2>/dev/null; then
    kill "$DPID" 2>/dev/null || true
  fi
  wait "$DPID" 2>/dev/null || true
fi
DPID=""
rm -f "$SOCK"
if [ ! -e "$SOCK" ]; then
  ok "daemon stopped and socket removed"
else
  bad "socket still present: $SOCK"
fi

WALL=$(( $(date +%s) - T0 ))
echo "  info  wall_s=$WALL render_wall_s=$RUN_WALL"
if [ "$fails" -eq 0 ]; then
  echo "TEASER BODY OK"
  exit 0
fi
echo "TEASER BODY FAILED ($fails check(s))"
exit 1