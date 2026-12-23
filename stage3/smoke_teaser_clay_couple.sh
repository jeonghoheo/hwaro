#!/usr/bin/env bash
# stage3 smoke_teaser_clay_couple.sh — Stage 12 G1 diagnostics + G2 hero v1 + P1 hero_relight smoke.
# Checks: 4 GLB md5 invariants -> scene static checks (kit-only, deterministic, PLACE constants,
# 5 G1 diagnostics + hero v1 + hero_relight, backdrop/bokeh/relight wall+sparkles+tint+shadow,
# 4 gltf paths) -> cargo build -> own daemon on own root/socket -> render twice at 1920x1080 x
# 7 frames -> dims/md5 determinism/7 distinct shots + fixed md5 for frames 0..5 (diag5+hero v1) ->
# js_log contract (selective primitives, GLTF x4, CLAY11 rim 0.42/0.48, POSTFX_HDR, no shadow
# map after shadow:true trial was rejected -> shadow:false fallback) ->
# texture_bytes <= 128MiB -> copies diag_*.png + hero_1080p.png + hero_relight_1080p.png +
# result.json -> daemon shutdown. Never touches run/backup_g2_v1.
# Last line on success: CLAY COUPLE SMOKE OK (exit 0), else CLAY COUPLE FAILED (exit 1).
# Writes only run/clay_couple_smoke_* and artifacts/clay_couple.
set -euo pipefail

SELF_SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SELF_SOURCE")" && pwd)"
SELF_PATH="$ROOT/$(basename "$SELF_SOURCE")"
cd "$ROOT"

SCENE=scenes/teaser_clay_couple_scene.js
BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
CHECK=target/release/examples/stage11_check
DRUN=run/clay_couple_smoke_root
SOCK="/tmp/clay_couple_smoke_$$.sock"
DLOG=run/clay_couple_smoke_daemon.log
CLOG=run/clay_couple_smoke_cargo.log
OUT=artifacts/clay_couple
SEED=20261222
PARAMS='{"width":1920,"height":1080,"frames":7,"fps":24}'
FRAMES=7
SHOT_NAMES=(diag_jeongho_front_neck diag_jeongho_34_neck diag_rena_front_neck diag_rena_34_neck diag_pair_wide hero_pair_34 hero_relight)
# Fixed md5 of frames 0..5 (G1 diagnostics x5 + G2 hero v1) — must equal backup_g2_v1 / G1 G2 evidence.
FIXED_MD5=(5ffc5c40b30cbda3bf9db6a2e6e73f2a 26349ed595bf65a715101b891ad8caca 19bff5d1ef5757aa207a582f314016dc 88fdafec271fdf999f3539f1a7629a05 264efca246f7ea3bc579cdf0f9ab394f 0ae2efffd21f50a7b7c916f476f14c4e)
BUDGET_CAP=134217728

EXPECT_JH_CLAY=5a78314921c821a47195d180238dea90
EXPECT_RN_CLAY=e33d491621160224187270d2cb42e4b2
EXPECT_JH_BODY=499e21407feb177ebfb76efb23c65631
EXPECT_RN_BODY=7f516708f633ede57015832f00d19d58

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; echo "CLAY COUPLE FAILED"; exit 1; }

echo "== stage3 clay couple smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
rm -rf "$DRUN" "$OUT"
rm -f "$SOCK" "$DLOG" "$CLOG"
mkdir -p "$DRUN" "$OUT" run

# --- 1. source GLB md5 invariants (4 assets) --------------------------------
check_md5() { # $1 path, $2 expected, $3 label
  [ -s "$1" ] || fail "missing asset: $1"
  local got
  got=$(md5 -q "$1" 2>/dev/null || true)
  [ "$got" = "$2" ] || fail "$3 md5 changed: got=$got want=$2"
  ok "$3 md5=$got bytes=$(wc -c < "$1" | tr -d ' ')"
}
check_md5 assets/teaser/clay/jeongho/jeongho_clay.glb "$EXPECT_JH_CLAY" "clay jeongho"
check_md5 assets/teaser/clay/rena_clay.glb "$EXPECT_RN_CLAY" "clay rena"
check_md5 assets/teaser/body/jeongho_body.glb "$EXPECT_JH_BODY" "body jeongho"
check_md5 assets/teaser/body/lena_body.glb "$EXPECT_RN_BODY" "body lena"

# --- 2. static scene checks: kit-only/deterministic/contract ----------------
n_tri=$(grep -c 'hw\.tri' "$SCENE" || true)
n_reset=$(grep -c 'hw\.reset' "$SCENE" || true)
n_rand=$(grep -c 'Math\.random\|Date\.now\|new Date' "$SCENE" || true)
n_kit=$(grep -c 'hw\.kit\.' "$SCENE" || true)
n_raw=$(grep -c 'hw\.mesh\|hw\.draw\|hw\.camera\|hw\.light' "$SCENE" || true)
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ] && [ "$n_raw" -eq 0 ] && [ "$n_kit" -gt 0 ]; then
  ok "scene kit-only: hw.kit calls=$n_kit raw ops=0"
else
  fail "scene raw op check failed (tri=$n_tri reset=$n_reset raw=$n_raw kit=$n_kit)"
fi
[ "$n_rand" -eq 0 ] || fail "scene uses random/clock calls ($n_rand)"
ok "scene is deterministic: 0 Math.random/Date calls"
# exact PLACE contract (translation = bodySeam - bustNeckBase from tools/measure_clay_couple.mjs)
grep -F -q 'hw.kit.gltf("assets/teaser/clay/jeongho/jeongho_clay.glb")' "$SCENE" || fail "scene missing jeongho clay path"
grep -F -q 'hw.kit.gltf("assets/teaser/clay/rena_clay.glb")' "$SCENE" || fail "scene missing rena clay path"
grep -F -q 'hw.kit.gltf("assets/teaser/body/jeongho_body.glb")' "$SCENE" || fail "scene missing jeongho body path"
grep -F -q 'hw.kit.gltf("assets/teaser/body/lena_body.glb")' "$SCENE" || fail "scene missing lena body path"
grep -F -q 'jeongho: { pos: [0.0, 0.9311, -0.09419], yaw: 0.0, scale: 1.0 }' "$SCENE" || fail "scene missing jeongho PLACE constant"
grep -F -q 'rena: { pos: [0.0, 0.79089, -0.08821], yaw: 0.0, scale: 1.0 }' "$SCENE" || fail "scene missing rena PLACE constant"
grep -F -q 'hw.kit.clay(' "$SCENE" || fail "scene missing hw.kit.clay"
grep -F -q 'hw.kit.postFX(' "$SCENE" || fail "scene missing hw.kit.postFX"
grep -F -q 'TEASER CLAY COUPLE ' "$SCENE" || fail "scene missing declaration log"
grep -F -q 'TEASER FRAME t=' "$SCENE" || fail "scene missing frame log"
ok "scene: 4 gltf paths, PLACE constants (scale 1, yaw 0), clay/postFX, logs present"
miss=0
for sname in "${SHOT_NAMES[@]}"; do
  if ! grep -F -q "name: \"${sname}\"" "$SCENE"; then
    fail "scene missing shot definition: $sname"
    miss=$((miss + 1))
  fi
done
[ "$miss" -eq 0 ] || fail "scene missing $miss shot(s)"
ok "scene defines all $FRAMES shots (5 G1 diagnostics + G2 hero v1 + hero_relight)"
grep -F -q 'name: "hero_relight", relight: true' "$SCENE" || fail "scene missing hero_relight shot flag"
grep -F -q 'RELIGHT_WALL_MESH' "$SCENE" && grep -F -q 'RELIGHT_SPARKLES' "$SCENE" && grep -F -q 'RELIGHT_HAIR_COLOR' "$SCENE" && grep -F -q 'LIGHT_RELIGHT' "$SCENE" || fail "scene missing relight constants"
grep -A4 'const LIGHT_RELIGHT = {' "$SCENE" | grep -F -q 'shadow: false' || fail "scene LIGHT_RELIGHT must use shadow:false fallback"
ok "scene relight: minimal wall, sparkles-only, rena hair prim 4/5 tint, relight light, shadow:false fallback"
grep -F -q 'name: "hero_pair_34", hero: true' "$SCENE" || fail "scene missing hero shot flag"
grep -F -q 'HERO_WALL_MESH' "$SCENE" && grep -F -q 'HERO_BOKEH' "$SCENE" && grep -F -q 'HERO_SPARKLES' "$SCENE" || fail "scene missing hero backdrop/bokeh"
ok "scene hero: full-coverage backdrop box + asymmetric bokeh/sparkles + hero flag present"
grep -F -q 'jeongho: [0, 1, 2, 3, 4, 5, 11, 12, 13]' "$SCENE" || fail "scene missing jeongho primitive keep list"
grep -F -q 'rena: [0, 1, 2, 3, 4, 5, 8, 10, 11, 12, 13, 14]' "$SCENE" || fail "scene missing rena primitive keep list"
ok "scene declares selective primitive keep lists (clothing prims dropped)"
grep -F -q 'aa: 1, exposure: 1.18, tonemap: "aces"' "$SCENE" || fail "scene missing aa=1 budget grade"
ok "scene grade aa=1 + HDR ACES/bloom (1080p 4-asset texture budget)"
FORBIDDEN_I="py""thon3"
FORBIDDEN_J="j""q"
n_forbid_i=$(grep -c "$FORBIDDEN_I" "$SELF_PATH" || true)
n_forbid_j=$(grep -c "$FORBIDDEN_J" "$SELF_PATH" || true)
if [ "$n_forbid_i" -eq 0 ] && [ "$n_forbid_j" -eq 0 ]; then
  ok "smoke script has 0 external interpreter tokens and 0 JSON-processor tokens"
else
  fail "smoke script contains forbidden tokens (interpreter=$n_forbid_i jsonproc=$n_forbid_j)"
fi

# --- 3. cargo build + own daemon --------------------------------------------
if cargo build --release --bins --examples >"$CLOG" 2>&1 \
   && [ -x "$BIN" ] && [ -x "$CLIENT" ] && [ -x "$CHECK" ]; then
  ok "build: cargo build --release --bins --examples"
else
  tail -20 "$CLOG" || true
  fail "cargo build failed (see $CLOG)"
fi

export HWARO_SOCK="$SOCK"
"$BIN" daemon --root "$DRUN" --sock "$SOCK" >"$DLOG" 2>&1 &
DPID=$!
cleanup() {
  if [ -n "${DPID:-}" ] && kill -0 "$DPID" 2>/dev/null; then
    HWARO_SOCK="$SOCK" "$CLIENT" send '{"op":"shutdown"}' >/dev/null 2>&1 || true
    for _ in $(seq 1 60); do kill -0 "$DPID" 2>/dev/null || break; sleep 0.1; done
    kill "$DPID" 2>/dev/null || true
    wait "$DPID" 2>/dev/null || true
  fi
  rm -f "$SOCK"
}
trap cleanup EXIT
ready=0
for _ in $(seq 1 200); do
  if HWARO_SOCK="$SOCK" "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then ready=1; break; fi
  kill -0 "$DPID" 2>/dev/null || break
  sleep 0.1
done
if [ "$ready" -ne 1 ]; then
  tail -10 "$DLOG" || true
  fail "daemon never answered ping"
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

create_submit() { # $1 scene path, $2 seed, $3 params JSON -> prints job id
  local sp="$1" seed="$2" params="$3" res sid sub jid
  res=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"create_session\",\"script_path\":\"$sp\",\"seed\":$seed,\"params\":$params}")
  printf '%s' "$res" | grep -F -q '"ok":true' || { echo "create_session rejected: $res" >&2; return 1; }
  sid=$(printf '%s' "$res" | sed -n 's/.*"session_id":"\([^"]*\)".*/\1/p')
  [ -n "$sid" ] || { echo "no session id: $res" >&2; return 1; }
  sub=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"submit\",\"session_id\":\"$sid\"}")
  printf '%s' "$sub" | grep -F -q '"ok":true' || { echo "submit rejected: $sub" >&2; return 1; }
  jid=$(printf '%s' "$sub" | sed -n 's/.*"job_id":"\([^"]*\)".*/\1/p')
  [ -n "$jid" ] || { echo "no job id: $sub" >&2; return 1; }
  printf '%s' "$jid"
}

JOB_ID=""
JOB_ART=""
run_job() { # $1 params JSON, $2 label
  local params="$1" label="$2" st
  JOB_ID=$(create_submit "$SCENE" "$SEED" "$params") || fail "$label create/submit"
  HWARO_SOCK="$SOCK" "$CLIENT" wait "$JOB_ID" 300 >/dev/null || fail "$label wait failed"
  st=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"status\",\"job_id\":\"$JOB_ID\"}")
  printf '%s' "$st" | grep -F -q '"status":"done"' || { echo "$st"; fail "$label status not done"; }
  JOB_ART="$DRUN/artifacts/$JOB_ID"
  [ -s "$JOB_ART/result.json" ] || fail "$label result.json missing"
}

# --- 4. render twice, compare md5/dims/logs ---------------------------------
run_job "$PARAMS" "render 1"
J1="$JOB_ID"; ART1="$JOB_ART"
run_job "$PARAMS" "render 2"
J2="$JOB_ID"; ART2="$JOB_ART"
ok "renders done job1=$J1 job2=$J2"

for n in $(seq 0 $((FRAMES - 1))); do
  f=$(printf 'frame_%04d.png' "$n")
  [ -s "$ART1/$f" ] || fail "render 1 missing $f"
  [ -s "$ART2/$f" ] || fail "render 2 missing $f"
  M1=$(md5 -q "$ART1/$f")
  M2=$(md5 -q "$ART2/$f")
  [ "$M1" = "$M2" ] || fail "render determinism md5 differs on $f ($M1 vs $M2)"
  if [ "$n" -lt 6 ]; then
    [ "$M1" = "${FIXED_MD5[$n]}" ] || fail "fixed frame md5 changed on $f ${SHOT_NAMES[$n]}: got=$M1 want=${FIXED_MD5[$n]}"
  fi
  dims=$("$CHECK" dims "$ART1/$f" 1920 1080) || fail "dims check failed on $f"
  ok "frame $n ${SHOT_NAMES[$n]}: 2-render md5 identical ($M1) $dims"
done
uniq_md5=$(md5 -q "$ART1"/frame_*.png | sort -u | wc -l | tr -d ' ')
[ "$uniq_md5" -eq "$FRAMES" ] || fail "expected $FRAMES distinct frames, got $uniq_md5"
ok "$FRAMES rendered frames are distinct"

RES1="$ART1/result.json"
for pat in \
  'TEASER CLAY COUPLE jeongho bust=assets/teaser/clay/jeongho/jeongho_clay.glb' \
  'TEASER CLAY COUPLE rena bust=assets/teaser/clay/rena_clay.glb' \
  'TEASER FRAME t=0 shot=diag_jeongho_front_neck' \
  'TEASER FRAME t=1 shot=diag_jeongho_34_neck' \
  'TEASER FRAME t=2 shot=diag_rena_front_neck' \
  'TEASER FRAME t=3 shot=diag_rena_34_neck' \
  'TEASER FRAME t=4 shot=diag_pair_wide' \
  'TEASER FRAME t=5 shot=hero_pair_34' \
  'TEASER FRAME t=6 shot=hero_relight' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.56 grain=0.055 grainScale=16 rim=0.48' \
  'GLTF path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=' \
  'GLTF path=assets/teaser/clay/rena_clay.glb bytes=' \
  'GLTF path=assets/teaser/body/jeongho_body.glb bytes=' \
  'GLTF path=assets/teaser/body/lena_body.glb bytes=' \
  'TEASER CLAY COUPLE jeongho bust=assets/teaser/clay/jeongho/jeongho_clay.glb prims=14 nodes=14 kept=clay_jeongho/0,clay_jeongho/1,clay_jeongho/2,clay_jeongho/3,clay_jeongho/4,clay_jeongho/5,clay_jeongho/11,clay_jeongho/12,clay_jeongho/13 dropped=clay_jeongho/6,clay_jeongho/7,clay_jeongho/8,clay_jeongho/9,clay_jeongho/10' \
  'TEASER CLAY COUPLE rena bust=assets/teaser/clay/rena_clay.glb prims=15 nodes=15 kept=clay_rena/0,clay_rena/1,clay_rena/2,clay_rena/3,clay_rena/4,clay_rena/5,clay_rena/8,clay_rena/10,clay_rena/11,clay_rena/12,clay_rena/13,clay_rena/14 dropped=clay_rena/6,clay_rena/7,clay_rena/9' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.56 grain=0.055 grainScale=16 rim=0.42' \
  'POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.18 bloom=0.46 threshold=0.6'; do
  grep -a -F -q "$pat" "$RES1" || fail "result.json missing log: $pat"
done
if grep -a -F -q 'FINISH11 aa=2' "$RES1"; then fail "unexpected aa=2 finish pass (budget resolution expects aa=1)"; fi
if grep -a -F -q 'SHADOW map=' "$RES1"; then fail "unexpected shadow map (relight fallback is shadow:false)"; fi
grep -a -F -q 'FINISH11 aa=' "$RES1" && fail "unexpected finish pass log (aa=1 without outline disables finish; 128MiB budget)"
ok "result.json js_log: 4x GLTF load, 7 shot lines, selective prim drops, CLAY11/POSTFX_HDR present, no finish pass (aa=1), no shadow map"

RM1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
RM2=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART2/result.json" | head -1)
TEX=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
[ -n "$RM1" ] && [ -n "$RM2" ] || fail "render_ms missing from result.json"
[ -n "$TEX" ] || fail "texture_bytes missing from result.json"
[ "$TEX" -le "$BUDGET_CAP" ] || fail "texture_bytes $TEX exceeds 128MiB cap $BUDGET_CAP"
ok "render_ms=$RM1/$RM2 texture_bytes=$TEX cap=$BUDGET_CAP (within budget; no shadow map)"

# --- 5. copy artifacts ------------------------------------------------------
cp "$ART1/frame_0000.png" "$OUT/diag_jeongho_front_neck.png"
cp "$ART1/frame_0001.png" "$OUT/diag_jeongho_34_neck.png"
cp "$ART1/frame_0002.png" "$OUT/diag_rena_front_neck.png"
cp "$ART1/frame_0003.png" "$OUT/diag_rena_34_neck.png"
cp "$ART1/frame_0004.png" "$OUT/diag_pair_wide.png"
cp "$ART1/frame_0005.png" "$OUT/hero_1080p.png"
cp "$ART1/frame_0006.png" "$OUT/hero_relight_1080p.png"
cp "$ART1/result.json" "$OUT/result.json"
ok "artifacts/clay_couple: 5 diag_*.png + hero_1080p.png + hero_relight_1080p.png + result.json"

echo "CLAY COUPLE SMOKE OK"
