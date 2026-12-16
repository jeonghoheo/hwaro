#!/usr/bin/env bash
# stage3 smoke_stage10.sh — Stage 10 E2E smoke (contact sheet, poseBlend/loop, camera up,
# hwagent sheet flags, MCP stdio surface). Uses only run/stage10_* and artifacts/stage10*.
# Last line on success: STAGE10 SMOKE OK. No external interpreter tokens are used.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
HWAGENT=target/release/examples/hwagent
M10=target/release/examples/mcp_stage10
SCENE="$ROOT/scenes/stage10_scene.js"
NEGSCENE="$ROOT/scenes/stage10_negative_scene.js"

DRUN="$ROOT/run/stage10_root"
SOCK="$ROOT/run/stage10_smoke.sock"
DLOG="$ROOT/run/stage10_smoke_daemon.log"
BUILDLOG="$ROOT/run/stage10_smoke_build.log"
HOUT="$ROOT/artifacts/stage10_hwagent"
HLOG="$ROOT/run/stage10_hwagent.log"
MCPROOT=run/stage10_mcp_root
MCPLOG="$ROOT/run/stage10_mcp.log"
SEED=20261010
W=320
H=240
FRAMES=8
FPS=24
PARAMS_SHEET='{"width":320,"height":240,"frames":8,"fps":24,"contact_sheet":{"tiles":4,"tile_width":64,"cols":2}}'
PARAMS_NONE='{"width":320,"height":240,"frames":8,"fps":24}'
PARAMS_SMALL='{"width":64,"height":64,"frames":1,"fps":24}'

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; exit 1; }

echo "== stage3 Stage 10 smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
rm -rf "$DRUN" "$HOUT" "$ROOT/run/stage10_hwagent_root" "$ROOT/$MCPROOT"
rm -f "$SOCK" "$DLOG" "$HLOG" "$MCPLOG"
mkdir -p "$DRUN" "$ROOT/artifacts"

# --- 1. build ---------------------------------------------------------------
if cargo build --release --bins --examples >"$BUILDLOG" 2>&1 \
   && [ -x "$BIN" ] && [ -x "$CLIENT" ] && [ -x "$HWAGENT" ] && [ -x "$M10" ]; then
  ok "build: cargo build --release --bins --examples"
else
  tail -20 "$BUILDLOG" || true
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
  tail -5 "$DLOG" || true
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

# --- 3. two full renders with contact sheet ---------------------------------
J1=$(create_submit "$SCENE" "$SEED" "$PARAMS_SHEET") || fail "render 1 create/submit"
HWARO_SOCK="$SOCK" "$CLIENT" wait "$J1" 120 || fail "render 1 wait failed"
ART1="$DRUN/artifacts/$J1"
[ -s "$ART1/result.json" ] || fail "render 1 result.json missing"
[ -s "$ART1/contact_sheet.png" ] || fail "render 1 contact_sheet.png missing"
ok "render 1 done job=$J1 artifacts=$ART1"

J2=$(create_submit "$SCENE" "$SEED" "$PARAMS_SHEET") || fail "render 2 create/submit"
HWARO_SOCK="$SOCK" "$CLIENT" wait "$J2" 120 || fail "render 2 wait failed"
ART2="$DRUN/artifacts/$J2"
[ -s "$ART2/result.json" ] || fail "render 2 result.json missing"
[ -s "$ART2/contact_sheet.png" ] || fail "render 2 contact_sheet.png missing"
ok "render 2 done job=$J2 artifacts=$ART2"

for t in 0 1 2 3 4 5 6 7; do
  fname=$(printf 'frame_%04d.png' "$t")
  m1=$(md5 -q "$ART1/$fname")
  m2=$(md5 -q "$ART2/$fname")
  [ "$m1" = "$m2" ] || fail "determinism: $fname md5 differs ($m1 vs $m2)"
done
ok "determinism: 8/8 frame PNG md5 identical across 2 renders"

CS1=$(md5 -q "$ART1/contact_sheet.png")
CS2=$(md5 -q "$ART2/contact_sheet.png")
[ "$CS1" = "$CS2" ] || fail "contact_sheet.png md5 differs ($CS1 vs $CS2)"
ok "contact sheet determinism: md5=$CS1 bytes=$(wc -c < "$ART1/contact_sheet.png" | tr -d ' ')"

grep -a -F -q '"frame_pattern": "frame_%04d.png"' "$ART1/result.json" || fail "result.json missing frame_pattern"
grep -a -F -q '"contact_sheet": {' "$ART1/result.json" || fail "result.json missing contact_sheet object"
ok "result.json: frame_pattern=frame_%04d.png and contact_sheet object present"

SHEET_OUT=$("$M10" sheet "$ART1/contact_sheet.png" "$ART1" 8 4 64 2) || { printf '%s\n' "$SHEET_OUT"; fail "sheet pixel/metadata verification failed"; }
printf '%s\n' "$SHEET_OUT"
printf '%s' "$SHEET_OUT" | grep -F -q 'SHEET OK width=128 height=96 tiles=4 cols=2 rows=2 tile_width=64 tile_height=48 bytes=' || fail "sheet dimensions/fields mismatch"
printf '%s' "$SHEET_OUT" | grep -F -q 'frame_indices=[0, 2, 4, 7]' || fail "sheet frame_indices mismatch"
ok "contact sheet metadata + tile pixels match nearest-neighbour formula (error 0)"

M0=$(md5 -q "$ART1/frame_0000.png")
M1=$(md5 -q "$ART1/frame_0001.png")
[ "$M0" = "$M1" ] || fail "t=0 single_pose and t=1 single_blend PNG md5 differ ($M0 vs $M1)"
ok "t=0 single_pose == t=1 single_blend PNG md5 ($M0)"

# --- 4. scene log checks ----------------------------------------------------
grep -a -F -q 'S10 WRAP repeat=0.650000 pingpong=0.350000 clamp_hi=0.800000 clamp_lo=0.200000 repeat_default=0.300000' "$ART1/result.json"   || fail "missing S10 WRAP log line"
grep -a -F -q 'S10 WRAP_POSE repeat_x=0.300000 repeat_ref=0.300000 match=true pingpong_x=-0.300000 pingpong_ref=-0.300000 match=true' "$ART1/result.json"   || fail "missing S10 WRAP_POSE match log line"
grep -a -F -q 'S10 BLEND_TRS pos=0.000000,0.000000,0.000000 rot=0.000000,0.000000,0.246542 scale=1.083333' "$ART1/result.json"   || fail "missing S10 BLEND_TRS log line"
NFR=$(grep -a -c 'S10 FRAME t=' "$ART1/result.json" || true)
[ "$NFR" -eq 8 ] || fail "S10 FRAME line count $NFR != 8"
for probe in single_pose single_blend trs_blend skin_blend morph_blend cam_topdown cam_roll pose_repeat; do
  grep -a -F -q "probe=$probe " "$ART1/result.json" || fail "missing S10 FRAME probe=$probe"
done
ok "scene logs: WRAP/WRAP_POSE/BLEND_TRS exact + 8 S10 FRAME probe lines"

# --- 5. pixel checks: skin blend, morph shift, camera up quads --------------
pixel_ok() { # png x y r g b tol label
  local out
  out=$("$M10" pixel "$1" "$2" "$3" "$4" "$5" "$6" "$7") || { printf '%s\n' "$out"; fail "pixel $8"; }
  printf '  ok    pixel %s: %s\n' "$8" "$(printf '%s' "$out" | sed 's/^PIXEL OK //')"
}

pixel_ok "$ART1/frame_0003.png" 160 120 51 204 102 4 "skin_blend center green"
pixel_ok "$ART1/frame_0003.png" 10 10 8 10 15 2 "skin_blend corner background"
# morph blend shifts the quad (+0.2,+0.2): left/bottom edges leave background, right/top reach green
pixel_ok "$ART1/frame_0004.png" 160 120 51 204 102 4 "morph_blend center still green"
pixel_ok "$ART1/frame_0004.png" 116 120 8 10 15 2 "morph_blend left of shifted edge is background"
pixel_ok "$ART1/frame_0004.png" 216 120 51 204 102 4 "morph_blend right edge shifted right"
pixel_ok "$ART1/frame_0004.png" 160 64 51 204 102 4 "morph_blend top edge shifted up"
pixel_ok "$ART1/frame_0004.png" 160 160 8 10 15 2 "morph_blend below shifted bottom is background"
# top-down camera up=[0,0,-1]: red top-right, green bottom-left
pixel_ok "$ART1/frame_0005.png" 238 40 229 51 51 8 "cam_topdown red cube top-right"
pixel_ok "$ART1/frame_0005.png" 80 198 51 229 51 8 "cam_topdown green cube bottom-left"
pixel_ok "$ART1/frame_0005.png" 80 40 8 10 15 2 "cam_topdown top-left background"
pixel_ok "$ART1/frame_0005.png" 240 180 8 10 15 2 "cam_topdown bottom-right background"
# rolled camera up=[1,0,0]: red moves to top (+x), green to right (-y)
pixel_ok "$ART1/frame_0006.png" 159 53 229 51 51 8 "cam_roll red cube top (up=+x)"
pixel_ok "$ART1/frame_0006.png" 225 119 51 229 51 8 "cam_roll green cube right (up=+x)"
pixel_ok "$ART1/frame_0006.png" 80 60 8 10 15 2 "cam_roll left background"
pixel_ok "$ART1/frame_0006.png" 240 180 8 10 15 2 "cam_roll bottom-right background"
ok "skin/morph/camera-up pixels verified"

# --- 6. contact sheet disabled job -----------------------------------------
J3=$(create_submit "$SCENE" "$SEED" "$PARAMS_NONE") || fail "inactive render create/submit"
HWARO_SOCK="$SOCK" "$CLIENT" wait "$J3" 120 || fail "inactive render wait failed"
ART3="$DRUN/artifacts/$J3"
[ -f "$ART3/contact_sheet.png" ] && fail "inactive job created contact_sheet.png"
grep -a -q 'contact_sheet' "$ART3/result.json" && fail "inactive job result.json contains contact_sheet"
ok "contact_sheet off: no contact_sheet.png and no contact_sheet field (job=$J3)"

# --- 7. invalid contact_sheet settings are rejected -------------------------
bad_sheet() { # label params JSON
  local label="$1" params="$2" res detail
  res=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"create_session\",\"script_path\":\"$SCENE\",\"seed\":1,\"params\":$params}" || true)
  printf '%s' "$res" | grep -F -q '"error":"bad_params"' || { echo "$res"; fail "$label: expected bad_params"; }
  printf '%s' "$res" | grep -F -q 'contact sheet:' || { echo "$res"; fail "$label: missing 'contact sheet:' detail"; }
  detail=$(printf '%s' "$res" | sed -n 's/.*"detail":"\([^"]*\)".*/\1/p')
  printf '  ok    reject %s: %s\n' "$label" "$detail"
}
bad_sheet "tiles=0" '{"width":320,"height":240,"frames":8,"fps":24,"contact_sheet":{"tiles":0,"tile_width":64}}'
bad_sheet "tiles=33" '{"width":320,"height":240,"frames":8,"fps":24,"contact_sheet":{"tiles":33,"tile_width":64}}'
bad_sheet "tile_width=8" '{"width":320,"height":240,"frames":8,"fps":24,"contact_sheet":{"tiles":4,"tile_width":8}}'
bad_sheet "tile_width=513" '{"width":320,"height":240,"frames":8,"fps":24,"contact_sheet":{"tiles":4,"tile_width":513}}'
bad_sheet "cols=9" '{"width":320,"height":240,"frames":8,"fps":24,"contact_sheet":{"tiles":4,"tile_width":64,"cols":9}}'
bad_sheet "sheet>4096" '{"width":100,"height":240,"frames":4,"fps":24,"contact_sheet":{"tiles":4,"tile_width":512,"cols":1}}'

PING=$(HWARO_SOCK="$SOCK" "$CLIENT" send '{"op":"ping"}')
printf '%s' "$PING" | grep -F -q '"pong":true' || fail "daemon not alive after invalid params"
ok "daemon alive after invalid contact_sheet requests"

# --- 8. negative animation/camera arguments + daemon survives --------------
while IFS='|' read -r seed needle; do
  [ -n "$seed" ] || continue
  JNEG=$(create_submit "$NEGSCENE" "$seed" "$PARAMS_SMALL") || fail "negative seed=$seed create/submit"
  HWARO_SOCK="$SOCK" "$CLIENT" wait "$JNEG" 30 >/dev/null 2>&1 || true
  ST=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"status\",\"job_id\":\"$JNEG\"}")
  printf '%s' "$ST" | grep -F -q '"status":"failed"' || { echo "$ST"; fail "negative seed=$seed job not failed"; }
  printf '%s' "$ST" | grep -F -q "$needle" || { echo "$ST"; fail "negative seed=$seed missing error: $needle"; }
  printf '  ok    negative seed=%s error=%s\n' "$seed" "$needle"
done <<'NEGCASES'
1|gltfPoseBlend needs 1..=8 clips
2|gltfPoseBlend clip 0 weight must be a finite number >= 0
3|pose_blend clips need a positive finite weight sum
4|gltf pose range must satisfy 0 <= start < end <= duration
5|gltf pose loop must be clamp, repeat or pingpong
6|kit.camera up must not be parallel to the view direction
7|kit.camera up must be a finite non-zero vector
8|up must be a finite number
NEGCASES

JOK=$(create_submit "$SCENE" "$SEED" "$PARAMS_SMALL") || fail "post-negative normal render create/submit"
HWARO_SOCK="$SOCK" "$CLIENT" wait "$JOK" 60 || fail "post-negative normal render wait failed"
OKST=$(HWARO_SOCK="$SOCK" "$CLIENT" send "{\"op\":\"status\",\"job_id\":\"$JOK\"}")
printf '%s' "$OKST" | grep -F -q '"status":"done"' || fail "post-negative normal render not done"
ok "daemon alive: normal render after negatives done (job=$JOK)"

# --- 9. hwagent extension over the existing daemon socket -------------------
if "$HWAGENT" run-scene \
     --scene "$SCENE" --out "$HOUT" --run-root "$DRUN" --sock "$SOCK" \
     --width "$W" --height "$H" --frames "$FRAMES" --fps "$FPS" --seed "$SEED" --runs 2 \
     --sheet-tiles 4 --sheet-tile-width 64 --sheet-cols 2 \
     --min-nonbg-pct 3 --expect-same 0,1 2>&1 | tee "$HLOG"; then
  grep -x -q 'HAGENT OK' "$HLOG" || fail "hwagent log missing HAGENT OK"
else
  fail "hwagent run-scene failed (see $HLOG)"
fi
[ -s "$HOUT/contact_sheet.png" ] || fail "hwagent out contact_sheet.png missing"
[ -s "$HOUT/summary.json" ] || fail "hwagent summary.json missing"
grep -F -q '"contact_sheet": {' "$HOUT/summary.json" || fail "summary contact_sheet object missing"
grep -F -q '"width": 128' "$HOUT/summary.json" || fail "summary contact_sheet width != 128"
grep -F -q '"height": 96' "$HOUT/summary.json" || fail "summary contact_sheet height != 96"
grep -F -q '"cols": 2' "$HOUT/summary.json" || fail "summary contact_sheet cols != 2"
grep -F -q '"rows": 2' "$HOUT/summary.json" || fail "summary contact_sheet rows != 2"
grep -F -q '"tiles": 4' "$HOUT/summary.json" || fail "summary contact_sheet tiles != 4"
grep -A2 '"name": "contact_sheet"' "$HOUT/summary.json" | grep -F -q '"ok": true' || fail "summary contact_sheet check not ok"
SM_MD5=$(sed -n 's/.*"md5": "\([0-9a-f][0-9a-f]*\)".*/\1/p' "$HOUT/summary.json" | head -1)
H_MD5=$(md5 -q "$HOUT/contact_sheet.png")
[ -n "$SM_MD5" ] && [ "$SM_MD5" = "$H_MD5" ] || fail "summary contact_sheet md5 $SM_MD5 != copied file md5 $H_MD5"
ok "hwagent: HAGENT OK, copied contact_sheet.png 128x96 md5=$H_MD5, summary check contact_sheet ok"

# --- 10. MCP stdio surface --------------------------------------------------
if "$M10" mcp "$BIN" "$MCPROOT" >"$MCPLOG" 2>&1; then
  :
else
  tail -20 "$MCPLOG" || true
  fail "mcp_stage10 mcp failed (see $MCPLOG)"
fi
grep -E -q '^MCP10 OK pass=[1-9][0-9]* fail=0$' "$MCPLOG" || { tail -20 "$MCPLOG" || true; fail "MCP10 pass/fail line missing"; }
! grep -q '^MCP10 FAIL' "$MCPLOG" || fail "MCP10 FAIL line present"
[ ! -S "$MCPROOT/run/hwaro.sock" ] || fail "MCP root socket still present"
! pgrep -f "hwarod.*stage10_mcp_root" >/dev/null 2>&1 || fail "MCP root daemon still running"
rm -rf "$MCPROOT"
ok "MCP stdio: $(grep '^MCP10 OK pass=' "$MCPLOG" | tail -1), root cleaned"

echo "STAGE10 SMOKE OK"
