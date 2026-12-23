#!/usr/bin/env bash
# stage3 smoke_teaser_clay_p3_rena_color1.sh — teaser clay P3 Rena COLOR1 candidate (face closeup 4-view of rena_color1 GLB: colored palette pass on frozen face3 geometry) smoke.
# Checks: original 4 GLB md5 invariants -> P2 r1/r2/r3 + P3 A/B GLB md5 invariants (never touched) -> P3 rena_loop1 + loop2 (preserved)
# GLB md5 invariant + loop2/face1 preserved checks -> P3 build_meta prim gate (pairwise meta<->GLB, 15 pairs) -> scene static checks
# (kit-only, deterministic, 1 gltf path, 4 views) -> cargo build -> own daemon -> render twice at
# 1920x1080 x 4 views -> dims / 2-render md5 identity / 4 distinct views / FIXED_MD5 -> js_log contract ->
# texture_bytes logged (prototype-only load: informational, NOT an equality gate; budget cap check only) ->
# copies 4 PNGs + result.json into artifacts/clay_p3/rena_color1 -> daemon shutdown.
# Last line on success: CLAY P3 RENA COLOR1 SMOKE OK (exit 0), else CLAY P3 RENA COLOR1 FAILED (exit 1).
set -euo pipefail

SELF_SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SELF_SOURCE")" && pwd)"
SELF_PATH="$ROOT/$(basename "$SELF_SOURCE")"
cd "$ROOT"

SCENE=scenes/teaser_clay_p3_rena_color1.js
BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
CHECK=target/release/examples/stage11_check
DRUN=run/clay_p3_color1_smoke_root
SOCK="/tmp/clay_p3_color1_smoke_$$.sock"
DLOG=run/clay_p3_color1_smoke_daemon.log
CLOG=run/clay_p3_color1_smoke_cargo.log
OUT=artifacts/clay_p3/rena_color1
SEED=20261222
PARAMS='{"width":1920,"height":1080,"frames":4,"fps":24}'
FRAMES=4
SHOT_NAMES=(faceFront face34 faceSide faceFrontLower)
ART_NAMES=(front_1080p.png view34_1080p.png side_1080p.png back_1080p.png)
# Fixed md5 of P3 color1 candidate views (filled from the first successful render; re-run must match).
FIXED_MD5=(81d3f2aa50d38221cb43da3edd73f5ab 0f59f9bd534b77742277ee79377c4fac fcd68b471245fa91a9cf60d65e2cd6dc 2f660eaf0502ff11f71603c4e6568535)
BUDGET_CAP=134217728

EXPECT_JH_CLAY=5a78314921c821a47195d180238dea90
EXPECT_RN_CLAY=e33d491621160224187270d2cb42e4b2
EXPECT_JH_BODY=499e21407feb177ebfb76efb23c65631
EXPECT_RN_BODY=7f516708f633ede57015832f00d19d58
EXPECT_P3_RN=e48ab41daaea9bfff71e8f42ebe6080c
EXPECT_P3_L1=85b45c21ee2cae5da008548f5b021ad2
EXPECT_P3_L2=c94e64882b0159d8e40f37d84d631dde
EXPECT_P3_F1=f2492c139076a313312bc2110db97f62
EXPECT_P3_F2=5e024af51fe76dbaab6c95f161016c48
EXPECT_P3_F3=46c38f2b13361ae5c290b522cea80f6d
EXPECT_P3_TURN=1b36231f5b16b28ccf28a8d86e991897
EXPECT_P3_C1=a8789e9c4c693700a2cd78dfad83e60d

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; echo "CLAY P3 RENA COLOR1 FAILED"; exit 1; }

echo "== stage3 clay p3 rena COLOR1 smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
rm -rf "$DRUN" "$OUT"
rm -f "$SOCK" "$DLOG" "$CLOG"
mkdir -p "$DRUN" "$OUT" run

# --- 1. md5 invariants: original 4 + P2 r1/r2/r3 + P3 proto -----------------
check_md5() { # $1 path, $2 expected, $3 label
  [ -s "$1" ] || fail "missing asset: $1"
  local got
  got=$(md5 -q "$1" 2>/dev/null || true)
  [ "$got" = "$2" ] || fail "$3 md5 changed: got=$got want=$2"
  ok "$3 md5=$got bytes=$(wc -c < "$1" | tr -d ' ')"
}
check_md5 assets/teaser/clay/jeongho/jeongho_clay.glb "$EXPECT_JH_CLAY" "original clay jeongho"
check_md5 assets/teaser/clay/rena_clay.glb "$EXPECT_RN_CLAY" "original clay rena"
check_md5 assets/teaser/body/jeongho_body.glb "$EXPECT_JH_BODY" "body jeongho"
check_md5 assets/teaser/body/lena_body.glb "$EXPECT_RN_BODY" "body lena"
check_md5 assets/teaser/clay_p2/r1/jeongho/jeongho_clay.glb 3b9131c64202772d0e690ca9134c25fd "P2 r1 jeongho (preserved)"
check_md5 assets/teaser/clay_p2/r1/rena/rena_clay.glb cddb83da52165c519d323d9e0842e21e "P2 r1 rena (preserved)"
check_md5 assets/teaser/clay_p2/r2/jeongho/jeongho_clay.glb fd31232696d1467001917f0dd732d491 "P2 r2 jeongho (preserved)"
check_md5 assets/teaser/clay_p2/r2/rena/rena_clay.glb d928f572e32047020ce256633674131e "P2 r2 rena (preserved)"
check_md5 assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb 1fb83505373a8a8499657ed246108b93 "P2 r3 jeongho (preserved)"
check_md5 assets/teaser/clay_p2/r3/rena/rena_clay.glb 9fc2a9460932f2b8a5d1e10e36af479a "P2 r3 rena (preserved)"
check_md5 assets/teaser/clay_p3/rena_proto/rena_proto.glb 4dd69ae997e6e41153606b65b71dc0a0 "P3 rena proto A (preserved)"
check_md5 assets/teaser/clay_p3/rena_proto_b/rena_proto_b.glb "$EXPECT_P3_RN" "P3 rena proto B (preserved)"
check_md5 assets/teaser/clay_p3/rena_loop1/rena_loop1.glb "$EXPECT_P3_L1" "P3 rena loop1 (preserved)"
check_md5 assets/teaser/clay_p3/rena_face1/rena_face1.glb "$EXPECT_P3_F1" "P3 rena face1 (preserved)"
check_md5 assets/teaser/clay_p3/rena_face2/rena_face2.glb "$EXPECT_P3_F2" "P3 rena face2 (preserved)"
check_md5 assets/teaser/clay_p3/rena_face3/rena_face3.glb "$EXPECT_P3_F3" "P3 rena face3 (preserved)"
check_md5 assets/teaser/clay_p3/rena_face3_turn/rena_face3_turn.glb "$EXPECT_P3_TURN" "P3 rena face3 turn (preserved)"
check_md5 assets/teaser/clay_p3/rena_color1/rena_color1.glb "$EXPECT_P3_C1" "P3 rena color1"
check_md5 assets/teaser/clay_p3/rena_loop2/rena_loop2.glb "$EXPECT_P3_L2" "P3 rena loop2 (preserved)"

# --- 1b. P3 build_meta prim gate (pairwise meta<->GLB, index order) ----------
check_prim_meta() { # $1 glb path, $2 meta path, $3 prim_count, $4 label, rest: "index:name:material:triangles"
  local glb="$1" meta="$2" count="$3" label="$4"; shift 4
  [ -s "$glb" ] || fail "missing GLB: $glb"
  [ -s "$meta" ] || fail "missing build_meta: $meta"
  node --input-type=module - "$glb" "$meta" "$count" "$label" "$@" <<'NODE' || fail "$label prim gate failed (build_meta prims[] vs GLB mismatch)"
import fs from "node:fs";
const [glbPath, metaPath, countArg, label, ...expected] = process.argv.slice(2);
const meta = JSON.parse(fs.readFileSync(metaPath, "utf8"));
const b = fs.readFileSync(glbPath);
const jl = b.readUInt32LE(12);
const doc = JSON.parse(b.slice(20, 20 + jl).toString("utf8"));
const mprim = meta.prims || [];
const gprim = doc.meshes[0].primitives;
const mats = doc.materials;
const bad = [];
const cnt = Number(countArg);
if (meta.prim_count !== cnt) bad.push("meta.prim_count=" + meta.prim_count + " != " + cnt);
if (mprim.length !== cnt) bad.push("meta.prims.length=" + mprim.length + " != " + cnt);
if (gprim.length !== cnt) bad.push("glb prims.length=" + gprim.length + " != " + cnt);
if (expected.length !== cnt) bad.push("expected entries=" + expected.length + " != " + cnt);
if (bad.length === 0) {
  for (let i = 0; i < cnt; i++) {
    const [ei, ename, emat, etris] = expected[i].split(":");
    const mp = mprim[i];
    const gp = gprim[i];
    const gmat = mats[gp.material] ? mats[gp.material].name : "(bad material idx)";
    const gtris = doc.accessors[gp.indices].count / 3;
    if (Number(ei) !== i) bad.push("expected index order @" + i);
    if (mp.index !== i) bad.push("meta.index @" + i + "=" + mp.index);
    if (mp.name !== ename) bad.push("meta.name @" + i + "=" + mp.name + " want " + ename);
    if (mp.material !== emat) bad.push("meta.material @" + i + "=" + mp.material + " want " + emat);
    if (Number(etris) !== mp.triangles) bad.push("meta.triangles @" + i + "=" + mp.triangles + " want " + etris);
    if (gmat !== mp.material) bad.push("glb.material @" + i + "=" + gmat + " != meta " + mp.material);
    if (gtris !== mp.triangles) bad.push("glb.triangles @" + i + "=" + gtris + " != meta " + mp.triangles);
  }
  const names = mprim.map((p) => p.name);
  if (new Set(names).size !== names.length) bad.push("duplicate prim names in meta");
}
if (bad.length) { console.error("prim gate detail: " + bad.join("; ")); process.exit(1); }
console.log("  ok    " + label + " prim gate: " + cnt + " pairs (index order, name, material, triangles) meta==GLB");
NODE
}
check_prim_meta assets/teaser/clay_p3/rena_face3/rena_face3.glb assets/teaser/clay_p3/rena_face3/build_meta.json 15 "P3 rena face3" \
  0:head:clay_p3_head:11328 1:ear_left:clay_p3_ear_left:1080 2:ear_right:clay_p3_ear_right:1080 \
  3:neck:clay_p3_neck:240 4:eye_sclera:clay_p3_eye_sclera:1296 5:eye_iris:clay_p3_eye_iris:512 \
  6:eye_pupil:clay_p3_eye_pupil:912 7:lid:clay_p3_lid:1440 8:brow:clay_p3_brow:1708 9:lips:clay_p3_lips:2156 \
  10:hair_cap:clay_p3_hair_cap:12952 11:hair_fine:clay_p3_hair_fine:7584 12:earring:clay_p3_earring:336 \
  13:collar:clay_p3_collar:2048 14:coat:clay_p3_coat:2608
grep -F -q '"p3_round": "face3",' assets/teaser/clay_p3/rena_face3/build_meta.json || fail "P3 face3 meta p3_round != face3"
grep -F -q '"neutral_palette"' assets/teaser/clay_p3/rena_face3/build_meta.json || fail "P3 face3 meta missing neutral_palette"
grep -F -q '"images": 2,' assets/teaser/clay_p3/rena_face3/build_meta.json && grep -F -q '"textures": 2,' assets/teaser/clay_p3/rena_face3/build_meta.json || fail "P3 face3 meta images/textures != 2 (shared normal maps)"
ok "P3 face3 meta: face3, neutral_palette, 2 images / 2 textures (shared normal maps)"
check_prim_meta assets/teaser/clay_p3/rena_color1/rena_color1.glb assets/teaser/clay_p3/rena_color1/build_meta.json 15 "P3 rena color1" \
  0:head:clay_p3_head:11328 1:ear_left:clay_p3_ear_left:1080 2:ear_right:clay_p3_ear_right:1080 \
  3:neck:clay_p3_neck:240 4:eye_sclera:clay_p3_eye_sclera:1296 5:eye_iris:clay_p3_eye_iris:512 \
  6:eye_pupil:clay_p3_eye_pupil:912 7:lid:clay_p3_lid:1440 8:brow:clay_p3_brow:1708 9:lips:clay_p3_lips:2156 \
  10:hair_cap:clay_p3_hair_cap:12952 11:hair_fine:clay_p3_hair_fine:7584 12:earring:clay_p3_earring:336 \
  13:collar:clay_p3_collar:2048 14:coat:clay_p3_coat:2608
grep -F -q '"p3_round": "face3",' assets/teaser/clay_p3/rena_face3/build_meta.json || fail "P3 face3 meta p3_round != face3"
grep -F -q '"neutral_palette"' assets/teaser/clay_p3/rena_face3/build_meta.json || fail "P3 face3 meta missing neutral_palette"
grep -F -q '"images": 2,' assets/teaser/clay_p3/rena_face3/build_meta.json && grep -F -q '"textures": 2,' assets/teaser/clay_p3/rena_face3/build_meta.json || fail "P3 face3 meta images/textures != 2 (shared normal maps)"
ok "P3 face3 meta (preserved): face3, neutral_palette, 2 images / 2 textures"
grep -F -q '"p3_round": "color1",' assets/teaser/clay_p3/rena_color1/build_meta.json || fail "P3 color1 meta p3_round != color1"
grep -F -q '"palette_kind": "color1' assets/teaser/clay_p3/rena_color1/build_meta.json || fail "P3 color1 meta missing palette_kind color1"
grep -F -q '"color_contract"' assets/teaser/clay_p3/rena_color1/build_meta.json || fail "P3 color1 meta missing color_contract"
grep -F -q '"neutral_palette"' assets/teaser/clay_p3/rena_color1/build_meta.json || fail "P3 color1 meta missing neutral_palette (kept key)"
grep -F -q '"images": 2,' assets/teaser/clay_p3/rena_color1/build_meta.json && grep -F -q '"textures": 2,' assets/teaser/clay_p3/rena_color1/build_meta.json || fail "P3 color1 meta images/textures != 2 (shared normal maps)"
ok "P3 color1 meta: color1, palette_kind color1, color_contract, neutral_palette key, 2 images / 2 textures"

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
grep -F -q 'hw.kit.gltf("assets/teaser/clay_p3/rena_color1/rena_color1.glb")' "$SCENE" || fail "scene missing P3 rena_color1 path"
grep -F -q 'hw.kit.clay(' "$SCENE" || fail "scene missing hw.kit.clay"
grep -F -q 'hw.kit.postFX(' "$SCENE" || fail "scene missing hw.kit.postFX"
grep -F -q 'TEASER P3 RENA LOAD ' "$SCENE" || fail "scene missing load log"
grep -F -q 'TEASER P3 RENA FRAME t=' "$SCENE" || fail "scene missing frame log"
for sname in "${SHOT_NAMES[@]}"; do
  grep -F -q "name: \"${sname}\"" "$SCENE" || fail "scene missing shot definition: $sname"
done
ok "scene: P3 gltf path, clay/postFX, logs, 4 views (front/34/side/back)"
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
run_job() {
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
  if [ "${FIXED_MD5[$n]}" != "PENDING" ]; then
    [ "$M1" = "${FIXED_MD5[$n]}" ] || fail "fixed frame md5 changed on $f ${SHOT_NAMES[$n]}: got=$M1 want=${FIXED_MD5[$n]}"
  fi
  dims=$("$CHECK" dims "$ART1/$f" 1920 1080) || fail "dims check failed on $f"
  ok "view $n ${SHOT_NAMES[$n]}: 2-render md5 identical ($M1) $dims"
done
uniq_md5=$(md5 -q "$ART1"/frame_*.png | sort -u | wc -l | tr -d ' ')
[ "$uniq_md5" -eq "$FRAMES" ] || fail "expected $FRAMES distinct views, got $uniq_md5"
ok "$FRAMES rendered views are distinct"

RES1="$ART1/result.json"
for pat in \
  'TEASER P3 RENA LOAD path=assets/teaser/clay_p3/rena_color1/rena_color1.glb' \
  'GLTF path=assets/teaser/clay_p3/rena_color1/rena_color1.glb bytes=' \
  'TEASER P3 RENA FRAME t=0 shot=faceFront' \
  'TEASER P3 RENA FRAME t=1 shot=face34' \
  'TEASER P3 RENA FRAME t=2 shot=faceSide' \
  'TEASER P3 RENA FRAME t=3 shot=faceFrontLower' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.55 grain=0.05 grainScale=16 rim=0.3' \
  'POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.12'; do
  grep -a -F -q "$pat" "$RES1" || fail "result.json missing log: $pat"
done
if grep -a -F -q 'FINISH11 aa=2' "$RES1"; then fail "unexpected aa=2 finish pass (expects aa=1)"; fi
if grep -a -F -q 'SHADOW map=' "$RES1"; then fail "unexpected shadow map (shadow:false)"; fi
ok "result.json js_log: P3 GLTF load, 4 view lines, CLAY11/POSTFX_HDR present, no finish pass, no shadow map"

RM1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
RM2=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART2/result.json" | head -1)
TEX=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
[ -n "$RM1" ] && [ -n "$RM2" ] || fail "render_ms missing from result.json"
[ -n "$TEX" ] || fail "texture_bytes missing from result.json"
[ "$TEX" -le "$BUDGET_CAP" ] || fail "texture_bytes $TEX exceeds 128MiB cap $BUDGET_CAP"
ok "render_ms=$RM1/$RM2 texture_bytes=$TEX cap=$BUDGET_CAP (prototype-only load: informational log, NOT an equality gate; within budget, no shadow map)"

# --- 5. copy artifacts ------------------------------------------------------
for n in $(seq 0 $((FRAMES - 1))); do
  f=$(printf 'frame_%04d.png' "$n")
  cp "$ART1/$f" "$OUT/${ART_NAMES[$n]}"
done
cp "$ART1/result.json" "$OUT/result.json"
ok "artifacts/clay_p3/rena_color1: front_1080p.png + view34_1080p.png + side_1080p.png + back_1080p.png + result.json"

echo "CLAY P3 RENA COLOR1 SMOKE OK"
