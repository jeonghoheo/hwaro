#!/usr/bin/env bash
# stage3 smoke_teaser_clay_jeongho.sh — Blender clay Jeongho bust build -> hwaro 1080p one-cut render.
# Builds the asset twice (md5 must match), checks scene determinism, renders twice (1920x1080 PNG
# md5/dims/logs), copies artifacts/clay_jeongho, prints CLAY JEONGHO SMOKE OK. Own run namespace only.
set -euo pipefail

SELF_SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SELF_SOURCE")" && pwd)"
SELF_PATH="$ROOT/$(basename "$SELF_SOURCE")"
cd "$ROOT"

BLENDER=/opt/homebrew/bin/blender
BUILD_SCRIPT=tools/blender/build_clay_jeongho.py
ASSET_DIR=assets/teaser/clay/jeongho
GLB=$ASSET_DIR/jeongho_clay.glb
GLB_ALT=run/clay_jeongho_rebuild/jeongho_clay.glb
SCENE=scenes/teaser_clay_jeongho_scene.js
BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
CHECK=target/release/examples/stage11_check
DRUN=run/clay_jeongho_smoke_root
SOCK="/tmp/clay_jeongho_smoke_$$.sock"
DLOG=run/clay_jeongho_smoke_daemon.log
BUILDLOG=run/clay_jeongho_smoke_build.log
BLOG1=run/clay_jeongho_smoke_blender1.log
BLOG2=run/clay_jeongho_smoke_blender2.log
CLOG=run/clay_jeongho_smoke_cargo.log
OUT=artifacts/clay_jeongho
SEED=20261217
PARAMS='{"width":1920,"height":1080,"frames":1,"fps":24}'

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; exit 1; }

echo "== stage3 clay Jeongho smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
rm -rf "$DRUN" "$OUT" run/clay_jeongho_rebuild
rm -f "$SOCK" "$DLOG" "$BUILDLOG" "$BLOG1" "$BLOG2" "$CLOG"
mkdir -p "$DRUN" run

# --- 1. Blender build twice, md5 must match ---------------------------------
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" >"$BLOG1" 2>&1 \
   && grep -q 'CLAY_JEONGHO_BUILD ok ' "$BLOG1" && grep -q 'checks=25_all_pass' "$BLOG1" && [ -s "$GLB" ]; then
  ok "blender build 1: $(grep 'CLAY_JEONGHO_BUILD ok ' "$BLOG1" | tail -1)"
else
  tail -30 "$BLOG1" || true
  fail "blender build 1 failed (see $BLOG1)"
fi
if "$BLENDER" -b --factory-startup --python "$BUILD_SCRIPT" -- run/clay_jeongho_rebuild >"$BLOG2" 2>&1 \
   && grep -q 'CLAY_JEONGHO_BUILD ok ' "$BLOG2" && grep -q 'checks=25_all_pass' "$BLOG2" && [ -s "$GLB_ALT" ]; then
  MD5_A=$(md5 -q "$GLB")
  MD5_B=$(md5 -q "$GLB_ALT")
  [ -n "$MD5_A" ] && [ "$MD5_A" = "$MD5_B" ] || fail "glb md5 differs across 2 builds: $MD5_A vs $MD5_B"
  ok "glb build determinism: 2 builds md5 identical ($MD5_A) bytes=$(wc -c < "$GLB" | tr -d ' ')"
else
  tail -30 "$BLOG2" || true
  fail "blender build 2 failed (see $BLOG2)"
fi
[ -s "$ASSET_DIR/build_meta.json" ] || fail "build_meta.json missing"
[ -s "$ASSET_DIR/README.md" ] || fail "README.md missing"
ok "asset files: jeongho_clay.glb + build_meta.json + README.md"

# --- 2. static scene checks: kit-only/deterministic/token-free --------------
n_tri=$(grep -c 'hw\.tri' "$SCENE" || true)
n_reset=$(grep -c 'hw\.reset' "$SCENE" || true)
n_rand=$(grep -c 'Math\.random\|Date\.now\|new Date' "$SCENE" || true)
n_kit=$(grep -c 'hw\.kit\.' "$SCENE" || true)
[ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ] && [ "$n_kit" -gt 0 ] || fail "scene raw op check failed (tri=$n_tri reset=$n_reset kit=$n_kit)"
ok "scene has 0 raw geometry ops (hw.kit calls=$n_kit)"
[ "$n_rand" -eq 0 ] || fail "scene uses random/clock calls ($n_rand)"
ok "scene is deterministic: 0 Math.random/Date calls"
grep -q 'hw\.kit\.gltf("assets/teaser/clay/jeongho/jeongho_clay.glb")' "$SCENE" || fail "scene missing gltf path"
grep -q 'TEASER CLAY JEONGHO' "$SCENE" && grep -q 'TEASER FRAME t=' "$SCENE" || fail "scene missing declaration logs"
ok "scene loads assets/teaser/clay/jeongho/jeongho_clay.glb and declares TEASER CLAY JEONGHO/FRAME logs"
FORBIDDEN_I="py""thon3"
n_ext=$(grep -c "$FORBIDDEN_I" "$SELF_PATH" || true)
[ "$n_ext" -eq 0 ] || fail "smoke script contains external interpreter token ($n_ext)"
ok "smoke script has 0 external interpreter tokens"
case "$SOCK" in /tmp/*) ;; *) fail "socket must be under /tmp" ;; esac
ok "socket namespace: $SOCK"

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
  HWARO_SOCK="$SOCK" "$CLIENT" wait "$JOB_ID" 240 >/dev/null || fail "$label wait failed"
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

M1=$(md5 -q "$ART1/frame_0000.png")
M2=$(md5 -q "$ART2/frame_0000.png")
[ "$M1" = "$M2" ] || fail "render determinism md5 differs ($M1 vs $M2)"
ok "1080p determinism: 2 renders md5 identical ($M1)"

out_dims=$("$CHECK" dims "$ART1/frame_0000.png" 1920 1080) || fail "dims check failed"
ok "1080p dims: $out_dims"

RES1="$ART1/result.json"
for pat in \
  'TEASER CLAY JEONGHO path=assets/teaser/clay/jeongho/jeongho_clay.glb' \
  'TEASER FRAME t=0 shot=clay_jeongho_34' \
  'GLTF path=assets/teaser/clay/jeongho/jeongho_clay.glb bytes=' \
  'images=2 textures=2 animations=0 duration=0' \
  'GLTF_PBR path=assets/teaser/clay/jeongho/jeongho_clay.glb prims=14 pbr_prims=10 jpeg_images=0 textures=2' \
  'TEXTURE label=assets/teaser/clay/jeongho/jeongho_clay.glb#image0' \
  'TEXTURE label=assets/teaser/clay/jeongho/jeongho_clay.glb#image1' \
  'CLAY11_UNIFORM bytes=32 binding=1' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.56 grain=0.055 grainScale=16 rim=0.15' \
  'FINISH11 aa=2 outline=on width=1 threshold=0.08 color=0.2,0.13,0.1' \
  'CLAY11_WAIVER clay/toon shading active' \
  'FINISH11_WAIVER finish passes active'; do
  grep -a -F -q "$pat" "$RES1" || fail "result.json missing log: $pat"
done
n_tex=$(grep -a -c 'TEXTURE label=assets/teaser/clay/jeongho/jeongho_clay.glb#image' "$RES1" || true)
[ "$n_tex" -eq 2 ] || fail "expected 2 GLB TEXTURE upload logs, got $n_tex"
grep -a -F -q 'format=Rgba8Unorm bytes=5592404 level0=4194304' "$RES1" || fail "normal texture upload format/bytes unexpected"
ok "result.json js_log: GLTF images=2 textures=2, GLTF_PBR prims=14 pbr_prims=10, 2 normal TEXTURE loads, clay/finish logs and waiver present"

RM1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
RM2=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART2/result.json" | head -1)
TEX=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
[ -n "$RM1" ] && [ -n "$RM2" ] || fail "render_ms missing from result.json"
ok "render_ms=$RM1/$RM2 texture_bytes=$TEX"

# --- 5. copy artifacts ------------------------------------------------------
mkdir -p "$OUT"
cp "$ART1/frame_0000.png" "$OUT/jeongho_clay_1080p.png"
cp "$ART1/frame_0000.png" "$OUT/frame_0000.png"
cp "$ART1/result.json" "$OUT/result.json"
cp "$ART1/anim.mp4" "$OUT/anim.mp4"
ok "artifacts/clay_jeongho: jeongho_clay_1080p.png + frame_0000.png + result.json + anim.mp4"

echo "CLAY JEONGHO SMOKE OK"
