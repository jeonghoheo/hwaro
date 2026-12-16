#!/usr/bin/env bash
# stage3 smoke_stage11.sh — Stage 11 E2E smoke: clay/toon/wrap/rim/grain, glTF clay (legacy + PBR),
# clay shadow, depth outline, post+outline, SSAA+outline HDR/bloom, AA box resolve, 18 negatives,
# and the 1080p aa2+outline+shadow+bloom budget sample.
# Uses only run/stage11_* and artifacts/stage11*. Last line on success: STAGE11 SMOKE OK.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
CHECK=target/release/examples/stage11_check
SCENE="$ROOT/scenes/stage11_scene.js"
AASCENE="$ROOT/scenes/stage11_aa_scene.js"
NEGSCENE="$ROOT/scenes/stage11_negative_scene.js"
HDSCENE="$ROOT/scenes/stage11_hd_scene.js"
PERFSCENE="$ROOT/run/stage11_perf_scene.js"

DRUN="$ROOT/run/stage11_root"
SOCK="$ROOT/run/stage11_smoke.sock"
DLOG="$ROOT/run/stage11_smoke_daemon.log"
BUILDLOG="$ROOT/run/stage11_smoke_build.log"
OUT="$ROOT/artifacts/stage11"
AA320="$ROOT/run/stage11_aa_320.png"
AA160="$ROOT/run/stage11_aa_160.png"
AA640="$ROOT/run/stage11_aa_640.png"
SEED=20261115
PARAMS_MAIN='{"width":320,"height":240,"frames":22,"fps":24}'
PARAMS_320='{"width":320,"height":240,"frames":1,"fps":24}'
PARAMS_160='{"width":160,"height":120,"frames":1,"fps":24}'
PARAMS_640='{"width":640,"height":480,"frames":1,"fps":24}'
PARAMS_1080='{"width":1920,"height":1080,"frames":1,"fps":24}'
PARAMS_NEG='{"width":64,"height":64,"frames":1,"fps":24}'

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; exit 1; }

echo "== stage3 Stage 11 smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
rm -rf "$DRUN" "$OUT"
rm -f "$SOCK" "$DLOG" "$BUILDLOG" "$AA320" "$AA160" "$AA640" "$PERFSCENE"
mkdir -p "$DRUN"

# --- 1. build ---------------------------------------------------------------
if cargo build --release --bins --examples >"$BUILDLOG" 2>&1 \
   && [ -x "$BIN" ] && [ -x "$CLIENT" ] && [ -x "$CHECK" ]; then
  ok "build: cargo build --release --bins --examples"
else
  tail -30 "$BUILDLOG" || true
  fail "build failed (see $BUILDLOG)"
fi

# --- 2. own daemon on own root + socket -------------------------------------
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
run_job() { # $1 scene path, $2 params JSON, $3 label (sets JOB_ID, JOB_ART)
  local scene="$1" params="$2" label="$3" st
  JOB_ID=$(create_submit "$scene" "$SEED" "$params") || fail "$label create/submit"
  HWARO_SOCK="$SOCK" "$CLIENT" wait "$JOB_ID" 240 >/dev/null || fail "$label wait failed"
  st=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"status\",\"job_id\":\"$JOB_ID\"}")
  printf '%s' "$st" | grep -F -q '"status":"done"' || { echo "$st"; fail "$label status not done"; }
  JOB_ART="$DRUN/artifacts/$JOB_ID"
  [ -s "$JOB_ART/result.json" ] || fail "$label result.json missing"
}

# --- 3. main scene: two full 22-frame renders -------------------------------
run_job "$SCENE" "$PARAMS_MAIN" "main render 1"
J1="$JOB_ID"; ART1="$JOB_ART"
run_job "$SCENE" "$PARAMS_MAIN" "main render 2"
J2="$JOB_ID"; ART2="$JOB_ART"
ok "main renders done job1=$J1 job2=$J2"

mkdir -p "$OUT"
cp "$ART1"/frame_*.png "$OUT/"
cp "$ART1/result.json" "$OUT/"
cp "$ART1/anim.mp4" "$OUT/"
ok "artifacts/stage11: 22 frame PNGs + result.json + anim.mp4"

for t in $(seq 0 21); do
  fname=$(printf 'frame_%04d.png' "$t")
  m1=$(md5 -q "$ART1/$fname")
  m2=$(md5 -q "$ART2/$fname")
  [ "$m1" = "$m2" ] || fail "determinism: $fname md5 differs ($m1 vs $m2)"
done
ok "determinism: 22/22 frame PNG md5 identical across 2 renders"

M0=$(md5 -q "$ART1/frame_0000.png")
M1=$(md5 -q "$ART1/frame_0001.png")
M15=$(md5 -q "$ART1/frame_0015.png")
[ "$M0" = "$M1" ] || fail "t0 legacy_ref != t1 clay_reset_same ($M0 vs $M1)"
[ "$M0" = "$M15" ] || fail "t0 legacy_ref != t15 restore_legacy ($M0 vs $M15)"
ok "t0 == t1 == t15 PNG md5 ($M0)"

DISTINCT=$(for t in $(seq 0 21); do md5 -q "$ART1/$(printf 'frame_%04d.png' "$t")"; done | sort -u | wc -l | tr -d ' ')
[ "$DISTINCT" -ge 18 ] || fail "distinct frame md5 count $DISTINCT < 18"
ok "distinct frame md5 count=$DISTINCT (>=18)"

# --- 4. main scene logs -----------------------------------------------------
RES1="$ART1/result.json"
grep -a -F -q '"js_log": [' "$RES1" || fail "result.json missing js_log array"
NU=$(grep -a -c -F 'CLAY11_UNIFORM bytes=32 binding=1' "$RES1" || true)
[ "$NU" -eq 1 ] || fail "CLAY11_UNIFORM line count $NU != 1"
ok "js_log: CLAY11_UNIFORM bytes=32 binding=1 exactly once"

NCLAY=$(grep -a -c -F 'CLAY11 toon=' "$RES1" || true)
[ "$NCLAY" -eq 11 ] || fail "CLAY11 settings line count $NCLAY != 11"
while IFS= read -r line; do
  [ -n "$line" ] || continue
  grep -a -F -q "CLAY11 $line" "$RES1" || fail "missing CLAY11 line: $line"
done <<'CLAYLINES'
toon=on bands=3 softness=0.02 clay=off wrap=0.35 grain=0.25 grainScale=9 rim=0.15
toon=off bands=3 softness=0.02 clay=on wrap=0.5 grain=0 grainScale=9 rim=0
toon=off bands=3 softness=0.02 clay=on wrap=0 grain=0 grainScale=9 rim=0
toon=off bands=3 softness=0.02 clay=on wrap=0 grain=0 grainScale=9 rim=0.6
toon=off bands=3 softness=0.02 clay=on wrap=0 grain=0.6 grainScale=10 rim=0
toon=off bands=3 softness=0.02 clay=off wrap=0 grain=0.6 grainScale=10 rim=0
toon=on bands=3 softness=0.1 clay=on wrap=0.35 grain=0.25 grainScale=9 rim=0.15
toon=off bands=3 softness=0.1 clay=off wrap=0.35 grain=0.25 grainScale=9 rim=0.15
toon=off bands=3 softness=0.1 clay=on wrap=0.35 grain=0 grainScale=9 rim=0.15
toon=off bands=3 softness=0.1 clay=on wrap=0 grain=0 grainScale=9 rim=0
CLAYLINES
ok "js_log: 11 CLAY11 state lines match the sticky sequence"

NFIN=$(grep -a -c -F 'FINISH11 aa=' "$RES1" || true)
[ "$NFIN" -eq 4 ] || fail "FINISH11 settings line count $NFIN != 4"
grep -a -F -q 'FINISH11 aa=1 outline=on width=1 threshold=0.08 color=1,0,0' "$RES1" || fail "missing FINISH11 aa=1 outline width=1 line"
grep -a -F -q 'FINISH11 aa=1 outline=on width=2 threshold=0.08 color=1,0,0' "$RES1" || fail "missing FINISH11 aa=1 outline width=2 line"
grep -a -F -q 'FINISH11 aa=2 outline=on width=1 threshold=0.08 color=1,0,0' "$RES1" || fail "missing FINISH11 aa=2 outline width=1 line"
ok "js_log: 4 FINISH11 lines (aa=1 w1/w2, aa=2 w1)"

CW=$(grep -a -c -F 'CLAY11_WAIVER clay/toon shading active' "$RES1" || true)
FW=$(grep -a -c -F 'FINISH11_WAIVER finish passes active' "$RES1" || true)
[ "$CW" -eq 1 ] || fail "CLAY11_WAIVER count $CW != 1"
[ "$FW" -eq 1 ] || fail "FINISH11_WAIVER count $FW != 1"
ok "js_log: CLAY11_WAIVER=1 FINISH11_WAIVER=1"

NNEG=$(grep -a -c -F 'S11 NEG_CAUGHT' "$RES1" || true)
[ "$NNEG" -eq 2 ] || fail "S11 NEG_CAUGHT count $NNEG != 2"
grep -a -F -q 'S11 NEG_CAUGHT yes which=clay' "$RES1" || fail "missing S11 NEG_CAUGHT clay"
grep -a -F -q 'S11 NEG_CAUGHT yes which=postFX' "$RES1" || fail "missing S11 NEG_CAUGHT postFX"
! grep -a -F -q 'S11 NEG_CAUGHT no' "$RES1" || fail "a bad call was not caught"
ok "js_log: S11 NEG_CAUGHT yes x2 (clay, postFX)"

NFR=$(grep -a -c -F 'S11 FRAME t=' "$RES1" || true)
[ "$NFR" -eq 22 ] || fail "S11 FRAME count $NFR != 22"
for probe in legacy_ref clay_reset_same toon_sphere clay_wrap clay_norim clay_rim clay_grain clay_tex_off clay_tex_on outline_off outline_on outline_w2 outline_postfx aa2_outline_hdr aa2_outline_bloom restore_legacy clay_pbr_off clay_pbr_on clay_shadow_off clay_shadow_on clay_pbr_shadow_off clay_pbr_shadow_on; do
  grep -a -F -q "probe=$probe " "$RES1" || fail "missing S11 FRAME probe=$probe"
done
grep -a -F -q 'S11 FRAME t=7 probe=clay_tex_off ' "$RES1" || fail "missing S11 FRAME t=7 clay_tex_off"
grep -a -F -q 'S11 FRAME t=8 probe=clay_tex_on ' "$RES1" || fail "missing S11 FRAME t=8 clay_tex_on"
grep -a -F -q 'S11 FRAME t=16 probe=clay_pbr_off ' "$RES1" || fail "missing S11 FRAME t=16 clay_pbr_off"
grep -a -F -q 'S11 FRAME t=17 probe=clay_pbr_on ' "$RES1" || fail "missing S11 FRAME t=17 clay_pbr_on"
grep -a -F -q 'S11 FRAME t=18 probe=clay_shadow_off ' "$RES1" || fail "missing S11 FRAME t=18 clay_shadow_off"
grep -a -F -q 'S11 FRAME t=19 probe=clay_shadow_on ' "$RES1" || fail "missing S11 FRAME t=19 clay_shadow_on"
grep -a -F -q 'S11 FRAME t=20 probe=clay_pbr_shadow_off ' "$RES1" || fail "missing S11 FRAME t=20 clay_pbr_shadow_off"
grep -a -F -q 'S11 FRAME t=21 probe=clay_pbr_shadow_on ' "$RES1" || fail "missing S11 FRAME t=21 clay_pbr_shadow_on"
ok "js_log: 22 S11 FRAME lines, all probes present"

grep -a -F -q 'POSTFX_HDR format=Rgba16Float tonemap=none exposure=1 bloom=0.5 threshold=0.3' "$RES1" || fail "missing t14 POSTFX_HDR bloom line"
grep -a -F -q 'POSTFX_HDR_WAIVER bloom=0.5 bloomThreshold=0.3' "$RES1" || fail "missing t14 POSTFX_HDR_WAIVER bloom line"
ok "js_log: t14 HDR bloom exposure/tonemap line + POSTFX_HDR_WAIVER present"

# --- 5. main scene pixel checks (Rust checker) ------------------------------
check_ok() { # label cmd...
  local label="$1"; shift
  local out
  out=$("$CHECK" "$@") || { printf '%s\n' "$out"; fail "checker $label"; }
  printf '  ok    %s: %s\n' "$label" "$out"
}

check_ok "t0 legacy_ref center" pixel "$ART1/frame_0000.png" 160 120 170 107 64 4
check_ok "t2 toon bands" toon "$ART1/frame_0002.png" 0.8 0.8 0.8 0.25 1 3 300 0.20
check_ok "t3 clay wrap center" wrap "$ART1/frame_0003.png" 160 120 0.8 0.5 0.3 0.25 1 0.5 0.5 4
check_ok "t4/t5 clay rim" rim "$ART1/frame_0004.png" "$ART1/frame_0005.png" 160 120 68 2 8
check_ok "t6 clay grain CPU mirror" grain "$ART1/frame_0006.png" 130 90 190 150 0.8 0.5 0.3 0.25 1 0.6 10 4 50 320 240 0.5
check_ok "t7/t8 gltf clay diff" diff "$ART1/frame_0007.png" "$ART1/frame_0008.png" 500
check_ok "t9 outline_off center" pixel "$ART1/frame_0009.png" 160 120 51 178 230 4

OUT10=$("$CHECK" outline "$ART1/frame_0009.png" "$ART1/frame_0010.png" 255 0 0 200 0) || { printf '%s\n' "$OUT10"; fail "checker t10 outline"; }
printf '  ok    t10 outline w1: %s\n' "$OUT10"
C10=$(printf '%s' "$OUT10" | sed -n 's/.*outline_px=\([0-9]*\).*/\1/p')
OUT11=$("$CHECK" outline "$ART1/frame_0009.png" "$ART1/frame_0011.png" 255 0 0 300 0) || { printf '%s\n' "$OUT11"; fail "checker t11 outline"; }
printf '  ok    t11 outline w2: %s\n' "$OUT11"
C11=$(printf '%s' "$OUT11" | sed -n 's/.*outline_px=\([0-9]*\).*/\1/p')
[ -n "$C10" ] && [ -n "$C11" ] || fail "could not parse outline counts ($C10, $C11)"
[ "$((C11 * 2))" -gt "$((C10 * 3))" ] || fail "outline width2 count $C11 not > 1.5x width1 count $C10"
ok "outline width increase: w1=$C10 w2=$C11 (ratio > 1.5)"

check_ok "t12 outline_postfx" outline_postfx "$ART1/frame_0012.png" "$ART1/frame_0009.png" 255 0 0 200 160 120
check_ok "t12 graded center" pixel "$ART1/frame_0012.png" 160 120 25 58 66 4
check_ok "t13 aa2 outline hdr" outline_postfx "$ART1/frame_0013.png" "$ART1/frame_0009.png" 255 0 0 200 160 120
check_ok "t13 center" pixel "$ART1/frame_0013.png" 160 120 46 111 127 4
check_ok "t14 aa2 outline bloom" outline_postfx "$ART1/frame_0014.png" "$ART1/frame_0009.png" 255 0 0 200 160 120
check_ok "t14 center" pixel "$ART1/frame_0014.png" 160 120 51 229 255 4
check_ok "t13 vs t14 center differ" pixdiff "$ART1/frame_0013.png" "$ART1/frame_0014.png" 160 120 5
check_ok "t14 bloom halo (198,120)" brighter "$ART1/frame_0014.png" "$ART1/frame_0009.png" 198 120 8
check_ok "t0 == t1 pixels" same "$ART1/frame_0000.png" "$ART1/frame_0001.png"
check_ok "t0 == t15 pixels" same "$ART1/frame_0000.png" "$ART1/frame_0015.png"

NDL_PBR=$(awk 'BEGIN { printf "%.6f", 0.8 / sqrt(0.4 * 0.4 + 0.5 * 0.5 + 0.8 * 0.8) }')
for xy in "128 90" "192 90" "128 150" "192 150"; do
  read -r px py <<<"$xy"
  check_ok "t17 clay PBR patch ($px,$py)" wrap "$ART1/frame_0017.png" "$px" "$py" 1 1 1 0.25 1 "$NDL_PBR" 0.35 4
done
check_ok "t16/t17 PBR clay diff" diff "$ART1/frame_0016.png" "$ART1/frame_0017.png" 500
check_ok "t17 == t20 PBR clay shadow-off branch" same "$ART1/frame_0017.png" "$ART1/frame_0020.png"
check_ok "t17 == t21 PBR clay shadow-on branch" same "$ART1/frame_0017.png" "$ART1/frame_0021.png"

NDL_PLANE=$(awk 'BEGIN { printf "%.6f", 0.6 / sqrt(0.4 * 0.4 + 0.6 * 0.6 + 0.8 * 0.8) }')
check_ok "t19 clay shadow plane dark" pixel "$ART1/frame_0019.png" 109 118 51 54 57 4
check_ok "t18 same pixel lit (shadow off)" wrap "$ART1/frame_0018.png" 109 118 0.8 0.85 0.9 0.25 1 "$NDL_PLANE" 0 4
check_ok "t19 lit plane pixel" wrap "$ART1/frame_0019.png" 160 200 0.8 0.85 0.9 0.25 1 "$NDL_PLANE" 0 4
check_ok "t18 lit plane pixel" wrap "$ART1/frame_0018.png" 160 200 0.8 0.85 0.9 0.25 1 "$NDL_PLANE" 0 4
check_ok "t18/t19 clay shadow diff" diff "$ART1/frame_0018.png" "$ART1/frame_0019.png" 500

# --- 6. AA scene: 320(2), 160(4), 640(1) ------------------------------------
run_job "$AASCENE" "$PARAMS_320" "aa 320 render 1"
grep -a -F -q 'S11AA FRAME w=320 h=240 aa=2' "$JOB_ART/result.json" || fail "aa 320 log line missing"
cp "$JOB_ART/frame_0000.png" "$AA320"
MD5_320_1=$(md5 -q "$AA320")
run_job "$AASCENE" "$PARAMS_320" "aa 320 render 2"
MD5_320_2=$(md5 -q "$JOB_ART/frame_0000.png")
[ "$MD5_320_1" = "$MD5_320_2" ] || fail "aa 320 determinism md5 differs"
ok "aa 320x240 (aa=2) 2 renders md5 identical ($MD5_320_1)"

run_job "$AASCENE" "$PARAMS_160" "aa 160 render 1"
grep -a -F -q 'S11AA FRAME w=160 h=120 aa=4' "$JOB_ART/result.json" || fail "aa 160 log line missing"
cp "$JOB_ART/frame_0000.png" "$AA160"
MD5_160_1=$(md5 -q "$AA160")
run_job "$AASCENE" "$PARAMS_160" "aa 160 render 2"
MD5_160_2=$(md5 -q "$JOB_ART/frame_0000.png")
[ "$MD5_160_1" = "$MD5_160_2" ] || fail "aa 160 determinism md5 differs"
ok "aa 160x120 (aa=4) 2 renders md5 identical ($MD5_160_1)"

run_job "$AASCENE" "$PARAMS_640" "aa 640 render"
grep -a -F -q 'S11AA FRAME w=640 h=480 aa=1' "$JOB_ART/result.json" || fail "aa 640 log line missing"
cp "$JOB_ART/frame_0000.png" "$AA640"
ok "aa 640x480 (aa=1) render done job=$JOB_ID"

check_ok "aa 320 blended" blended "$AA320" 50
check_ok "aa 160 blended" blended "$AA160" 50
check_ok "aa box 320->640 x2" box "$AA320" "$AA640" 2 2
check_ok "aa box 160->640 x4" box "$AA160" "$AA640" 4 2

# --- 7. negative cases: 18 seeds, daemon survives ----------------------------
NPASS=0
while IFS='|' read -r seed needle; do
  [ -n "$seed" ] || continue
  JNEG=$(create_submit "$NEGSCENE" "$seed" "$PARAMS_NEG") || fail "negative seed=$seed create/submit"
  HWARO_SOCK="$SOCK" "$CLIENT" wait "$JNEG" 30 >/dev/null 2>&1 || true
  ST=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"status\",\"job_id\":\"$JNEG\"}")
  printf '%s' "$ST" | grep -F -q '"status":"failed"' || { echo "$ST"; fail "negative seed=$seed job not failed"; }
  printf '%s' "$ST" | grep -F -q "$needle" || { echo "$ST"; fail "negative seed=$seed missing error: $needle"; }
  NPASS=$((NPASS + 1))
  printf '  ok    negative seed=%s error=%s\n' "$seed" "$needle"
done <<'NEGCASES'
1|kit.clay expects an options object
2|kit.clay toon bands must be an integer within 2..=8
3|kit.clay toon bands must be an integer within 2..=8
4|kit.clay toon softness must be within 0..=0.5
5|kit.clay toon must be a boolean or object
6|kit.clay clay grain must be within 0..=1
7|kit.clay clay grainScale must be within 0.5..=64
8|kit.clay clay wrap must be within 0..=1
9|kit.clay clay rim must be within 0..=1
10|kit.clay clay must be a boolean or object
11|postFX aa must be an integer within 1..=4
12|postFX aa must be an integer within 1..=4
13|postFX aa must be an integer within 1..=4
14|postFX outline width must be an integer within 1..=8
15|postFX outline color must be [r,g,b] within 0..=1
16|postFX outline threshold must be within 0.01..=1
17|postFX outline must be a boolean or object
18|postFX aa 4 internal size 12000x400 exceeds 8192
NEGCASES
[ "$NPASS" -eq 18 ] || fail "negative case count $NPASS != 18"
ok "negative cases: 18/18 failed with the named error"

PING=$(HWARO_SOCK="$SOCK" "$CLIENT" send '{"op":"ping"}')
printf '%s' "$PING" | grep -F -q '"pong":true' || fail "daemon not alive after negatives"
run_job "$AASCENE" "$PARAMS_320" "post-negative normal render"
grep -a -F -q 'S11AA FRAME w=320 h=240 aa=2' "$JOB_ART/result.json" || fail "post-negative normal render log missing"
ok "daemon alive: ping pong + normal render done (job=$JOB_ID)"

# --- 8. perf reference: 320x240 16f best-effort + 1080p aa2 outline HDR 1f -----
REND1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
cat > "$PERFSCENE" <<'JS'
const W = params.width;
const H = params.height;
const cv = hw.canvas(W, H, [0.03, 0.04, 0.06, 1.0]);
const cube = hw.kit.mesh({ shape: "cube", size: 1 });
hw.kit.material({ mesh: cube, color: [0.2, 0.7, 0.9] });
hw.kit.postFX(cv, {
  vignette: 0, brightness: 1, contrast: 1, saturation: 1,
  aa: 2, exposure: 1.1, tonemap: "reinhard", bloom: 0.0, bloomThreshold: 1.0,
  outline: { width: 1, color: [1, 0, 0], threshold: 0.08 }
});
hw.kit.light({ dir: [0, 0, 1], color: [1, 1, 1], intensity: 0, ambient: 1 });
const cam = hw.kit.camera({ fov: 50, pos: [0, 0, 4], lookAt: [0, 0, 0] });
hw.kit.draw(cv, { mesh: cube, camera: cam, pos: [0, 0, 0], scale: 1 });
const info = hw.renderFramePng(cv, "frame_%04d.png");
if (!info.ok) { throw new Error("perf frame self-check failed"); }
console.log("S11 PERF frame ok center=" + info.center.join(",") + " corner=" + info.corner.join(","));
JS
run_job "$PERFSCENE" "$PARAMS_1080" "1080p aa2 outline hdr perf"
REND1080=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$JOB_ART/result.json" | head -1)
TEX1080=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$JOB_ART/result.json" | head -1)
grep -a -F -q 'S11 PERF frame ok' "$JOB_ART/result.json" || fail "1080p perf log line missing"
ok "perf reference: main 320x240 22f render_ms=$REND1; 1080p aa2 outline HDR 1f render_ms=$REND1080 texture_bytes=$TEX1080"

# --- 9. 1080p worst-case finish sample: aa=2 + outline(w2) + shadow + bloom + clay/toon ----
run_job "$HDSCENE" "$PARAMS_1080" "hd 1080p render 1"
HD1_ART="$JOB_ART"
run_job "$HDSCENE" "$PARAMS_1080" "hd 1080p render 2"
HD2_ART="$JOB_ART"
check_ok "hd render 1 frame dims" dims "$HD1_ART/frame_0000.png" 1920 1080
check_ok "hd render 2 frame dims" dims "$HD2_ART/frame_0000.png" 1920 1080
for art in "$HD1_ART" "$HD2_ART"; do
  grep -a -F -q 'S11HD FRAME w=1920 h=1080 ' "$art/result.json" || fail "hd S11HD FRAME log missing ($art)"
  grep -a -F -q 'FINISH11 aa=2 outline=on width=2 threshold=0.08 color=0.08,0.07,0.1' "$art/result.json" || fail "hd FINISH11 aa=2 outline=on width=2 line missing ($art)"
  grep -a -F -q 'CLAY11_WAIVER clay/toon shading active' "$art/result.json" || fail "hd CLAY11_WAIVER missing ($art)"
  grep -a -F -q 'FINISH11_WAIVER finish passes active' "$art/result.json" || fail "hd FINISH11_WAIVER missing ($art)"
done
HD_M1=$(md5 -q "$HD1_ART/frame_0000.png")
HD_M2=$(md5 -q "$HD2_ART/frame_0000.png")
[ "$HD_M1" = "$HD_M2" ] || fail "hd 1080p determinism md5 differs ($HD_M1 vs $HD_M2)"
HD_R1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$HD1_ART/result.json" | head -1)
HD_R2=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$HD2_ART/result.json" | head -1)
[ -n "$HD_R1" ] && [ -n "$HD_R2" ] || fail "hd render_ms missing ($HD_R1,$HD_R2)"
HD_AVG=$(awk -v a="$HD_R1" -v b="$HD_R2" 'BEGIN { printf "%.0f", (a + b) / 2 }')
HD_TEX=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$HD2_ART/result.json" | head -1)
ok "hd 1080p aa2 outline(w2) shadow bloom clay/toon: md5=$HD_M1 render_ms=$HD_R1/$HD_R2 avg=$HD_AVG texture_bytes=$HD_TEX"

echo "STAGE11 SMOKE OK"
