#!/usr/bin/env bash
# stage3 smoke_teaser_clay_p2_r3.sh — teaser clay couple P2 r3 preview smoke (2026-12-22, user-approved B-plan exception round; copy of smoke_teaser_clay_p2.sh). Preserves P2 r1/r2 GLBs (clay_p2/r1, clay_p2/r2) and artifacts.
# Checks: original 4 GLB md5 invariants (unchanged) -> P2 r1/r2 preserved + P2 r3 GLB md5 invariants -> P2 r3 build_meta
# prim contract (24 / 25 prims, name/index/material/triangles, 2 images / 2 textures) -> scene static
# checks (kit-only, deterministic, 4 gltf paths, PLACE constants, 8 gate cuts + assembly seam cut,
# assembly keep/drop lists) -> cargo build -> own daemon on own root/socket -> render twice at
# 1920x1080 x 9 frames -> dims/md5 determinism/9 distinct cuts -> js_log contract -> texture_bytes ==
# 63888720 (same as the 4-asset assembled budget) -> copies p2_*.png + result.json into
# artifacts/clay_p2/r3 -> daemon shutdown. Never touches run/backup_p2_v1/v2 or the original assets.
# Last line on success: CLAY P2 SMOKE OK (exit 0), else CLAY P2 FAILED (exit 1).
# Writes only run/clay_p2_r3_smoke_* and artifacts/clay_p2/r3.
set -euo pipefail

SELF_SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SELF_SOURCE")" && pwd)"
SELF_PATH="$ROOT/$(basename "$SELF_SOURCE")"
cd "$ROOT"

SCENE=scenes/teaser_clay_p2_r3_preview.js
BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
CHECK=target/release/examples/stage11_check
DRUN=run/clay_p2_r3_smoke_root
SOCK="/tmp/clay_p2_r3_smoke_$$.sock"
DLOG=run/clay_p2_r3_smoke_daemon.log
CLOG=run/clay_p2_r3_smoke_cargo.log
OUT=artifacts/clay_p2/r3
SEED=20261222
PARAMS='{"width":1920,"height":1080,"frames":9,"fps":24}'
FRAMES=9
# Fixed md5 of r3 frames 0..8 (filled from the first successful r3 technical render; re-run must match).
FIXED_MD5=(f23b00b13d38efb3cf9be2d9ed4028d8 602a263daaffaa5620ba7d9a90328522 8c756b5d8db1b41a064eb456ec8d37a6 7215e4e8281e988fec292323e5423fad 1628cf3db9a68fba149d5a877b8c8c0c 887205a782cdab15bab3fce6de4f5caf fe94573f012d93aa30fb41b5168437d9 7f0a500caf7e81b48a4c5d561ed516b2 62405c999a5922c3103ef8e8329d291f)
SHOT_NAMES=(jeongho_front jeongho_34 jeongho_side jeongho_half rena_front rena_34 rena_side rena_half assembly_pair)
ART_NAMES=(p2_jeongho_front.png p2_jeongho_34.png p2_jeongho_side.png p2_jeongho_half.png p2_rena_front.png p2_rena_34.png p2_rena_side.png p2_rena_half.png p2_assembly_pair.png)
BUDGET_CAP=134217728
EXPECT_TEX=63888720

EXPECT_JH_CLAY=5a78314921c821a47195d180238dea90
EXPECT_RN_CLAY=e33d491621160224187270d2cb42e4b2
EXPECT_JH_BODY=499e21407feb177ebfb76efb23c65631
EXPECT_RN_BODY=7f516708f633ede57015832f00d19d58
EXPECT_P2_JH=1fb83505373a8a8499657ed246108b93
EXPECT_P2_RN=9fc2a9460932f2b8a5d1e10e36af479a

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; echo "CLAY P2 FAILED"; exit 1; }

echo "== stage3 clay p2 smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
rm -rf "$DRUN" "$OUT"
rm -f "$SOCK" "$DLOG" "$CLOG"
mkdir -p "$DRUN" "$OUT" run

# --- 1. source GLB md5 invariants (original 4 + P2 r1 2) --------------------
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
check_md5 assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb "$EXPECT_P2_JH" "P2 r3 jeongho"
check_md5 assets/teaser/clay_p2/r3/rena/rena_clay.glb "$EXPECT_P2_RN" "P2 r3 rena"

# --- 1b. P2 build_meta prim contract ----------------------------------------
check_prim_meta() { # $1 glb path, $2 meta path, $3 prim_count, $4 label, rest: "index:name:material:triangles"
  local glb="$1" meta="$2" count="$3" label="$4"; shift 4
  [ -s "$glb" ] || fail "missing GLB: $glb"
  [ -s "$meta" ] || fail "missing build_meta: $meta"
  # F3: pairwise gate — build_meta prims[] vs GLB JSON primitives, in index order (no independent greps).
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
check_prim_meta assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb assets/teaser/clay_p2/r3/jeongho/build_meta.json 24 "P2 r3 jeongho" \
  0:head:clay_skin_head:10120 1:ear_skin_L:clay_skin_ear_l:2296 2:ear_skin_R:clay_skin_ear_r:2296 \
  3:ear_concha_L:clay_blush_concha_l:252 4:ear_concha_R:clay_blush_concha_r:252 5:neck:clay_skin_neck:400 \
  6:eye_sclera:clay_sclera:1392 7:eye_iris:clay_iris_brown:720 8:eye_pupil:clay_pupil:1112 \
  9:glasses:clay_glasses:4416 10:lid:clay_lid:1600 11:brow:clay_brow_mouth:2328 12:lips:clay_lips:1924 \
  13:hair_front_black:clay_hair_black_front:10212 14:hair_front_highlight:clay_hair_highlight_front:928 \
  15:hair_side_black:clay_hair_black_side:2736 16:hair_back_black:clay_hair_black_back:5324 \
  17:hair_fine_black:clay_hair_black_fine:6880 18:hair_fine_highlight:clay_hair_highlight_fine:5440 \
  19:collar:clay_fur_brown:13008 20:collar_knit:clay_knit_cream:1280 21:collar_scarf:clay_scarf_navy:3000 \
  22:outfit_rest:clay_parka_olive:3268 23:outfit_button:clay_button:756
check_prim_meta assets/teaser/clay_p2/r3/rena/rena_clay.glb assets/teaser/clay_p2/r3/rena/build_meta.json 25 "P2 r3 rena" \
  0:head:clay_skin_head:2376 1:nose:clay_nose:1896 2:ear_skin_L:clay_skin_ear_l:1636 3:ear_skin_R:clay_skin_ear_r:1636 \
  4:ear_concha_L:clay_blush_concha_l:168 5:ear_concha_R:clay_blush_concha_r:168 6:neck:clay_skin_neck:160 \
  7:eye_sclera:clay_sclera:720 8:eye_iris_rim:clay_iris_rim:448 9:eye_iris:clay_iris_hazel:448 \
  10:eye_pupil:clay_pupil:288 11:eye_highlight:clay_eye_hi:240 12:lid:clay_lid:1440 13:brow:clay_brow_mouth:3764 \
  14:lips:clay_lips:952 15:freckles:clay_freckle:1680 16:earring:clay_pearl:336 17:hair_front_copper:clay_hair_copper_front:4480 \
  18:hair_side_copper:clay_hair_copper_side:6720 19:hair_back_copper:clay_hair_copper_back:24424 \
  20:hair_back_deep:clay_hair_deep_back:11320 21:hair_fine_copper:clay_hair_copper_fine:6336 \
  22:collar:clay_knit_cream:2048 23:outfit_rest:clay_coat_mint:2608 24:outfit_button:clay_button:392
grep -F -q '"images": 2,' assets/teaser/clay_p2/r3/jeongho/build_meta.json && grep -F -q '"textures": 2,' assets/teaser/clay_p2/r3/jeongho/build_meta.json || fail "P2 r2 jeongho meta images/textures != 2"
grep -F -q '"images": 2,' assets/teaser/clay_p2/r3/rena/build_meta.json && grep -F -q '"textures": 2,' assets/teaser/clay_p2/r3/rena/build_meta.json || fail "P2 r2 rena meta images/textures != 2"
ok "P2 build_meta: 2 images / 2 textures (shared normal maps), no duplicated textures"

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
grep -F -q 'hw.kit.gltf("assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb")' "$SCENE" || fail "scene missing P2 jeongho path"
grep -F -q 'hw.kit.gltf("assets/teaser/clay_p2/r3/rena/rena_clay.glb")' "$SCENE" || fail "scene missing P2 rena path"
grep -F -q 'hw.kit.gltf("assets/teaser/body/jeongho_body.glb")' "$SCENE" || fail "scene missing jeongho body path"
grep -F -q 'hw.kit.gltf("assets/teaser/body/lena_body.glb")' "$SCENE" || fail "scene missing lena body path"
grep -F -q 'jeongho: { pos: [0.0, 0.9311, -0.09419], yaw: 0.0, scale: 1.0 }' "$SCENE" || fail "scene missing jeongho PLACE constant"
grep -F -q 'rena: { pos: [0.0, 0.79089, -0.08821], yaw: 0.0, scale: 1.0 }' "$SCENE" || fail "scene missing rena PLACE constant"
grep -F -q 'hw.kit.clay(' "$SCENE" || fail "scene missing hw.kit.clay"
grep -F -q 'hw.kit.postFX(' "$SCENE" || fail "scene missing hw.kit.postFX"
grep -F -q 'TEASER P2 LOAD ' "$SCENE" || fail "scene missing load log"
grep -F -q 'TEASER P2 FRAME t=' "$SCENE" || fail "scene missing frame log"
ok "scene: 4 gltf paths, P2 PLACE constants (scale 1, yaw 0), clay/postFX, logs present"
for sname in "${SHOT_NAMES[@]}"; do
  grep -F -q "name: \"${sname}\"" "$SCENE" || fail "scene missing shot definition: $sname"
done
ok "scene defines all $FRAMES shots (4+4 standalone gate cuts + 1 assembly seam cut)"
grep -F -q 'jeongho: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21]' "$SCENE" || fail "scene missing jeongho assembly keep list"
grep -F -q 'rena: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22]' "$SCENE" || fail "scene missing rena assembly keep list"
grep -F -q 'aa: 1, exposure: 1.18, tonemap: "aces"' "$SCENE" || fail "scene missing aa=1 budget grade"
ok "scene assembly keep/drop lists + aa=1 HDR grade present"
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
  if [ "${FIXED_MD5[$n]}" != "PENDING" ]; then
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
  'TEASER P2 LOAD jeongho path=assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb' \
  'TEASER P2 LOAD rena path=assets/teaser/clay_p2/r3/rena/rena_clay.glb' \
  'GLTF path=assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb bytes=' \
  'GLTF path=assets/teaser/clay_p2/r3/rena/rena_clay.glb bytes=' \
  'GLTF path=assets/teaser/body/jeongho_body.glb bytes=' \
  'GLTF path=assets/teaser/body/lena_body.glb bytes=' \
  'TEASER P2 FRAME t=0 shot=jeongho_front cut=front' \
  'TEASER P2 FRAME t=1 shot=jeongho_34 cut=34' \
  'TEASER P2 FRAME t=2 shot=jeongho_side cut=side' \
  'TEASER P2 FRAME t=3 shot=jeongho_half cut=half' \
  'TEASER P2 FRAME t=4 shot=rena_front cut=front' \
  'TEASER P2 FRAME t=5 shot=rena_34 cut=34' \
  'TEASER P2 FRAME t=6 shot=rena_side cut=side' \
  'TEASER P2 FRAME t=7 shot=rena_half cut=half' \
  'TEASER P2 FRAME t=8 shot=assembly_pair cut=assembly' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.56 grain=0.055 grainScale=16 rim=0.42' \
  'POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.18 bloom=0.46 threshold=0.6' \
  'assemblyKept=clay_jeongho/0,clay_jeongho/1,clay_jeongho/2,clay_jeongho/3,clay_jeongho/4,clay_jeongho/5,clay_jeongho/6,clay_jeongho/7,clay_jeongho/8,clay_jeongho/9,clay_jeongho/10,clay_jeongho/11,clay_jeongho/12,clay_jeongho/13,clay_jeongho/14,clay_jeongho/15,clay_jeongho/16,clay_jeongho/17,clay_jeongho/18,clay_jeongho/19,clay_jeongho/20,clay_jeongho/21 assemblyDropped=clay_jeongho/22,clay_jeongho/23' \
  'assemblyKept=clay_rena/0,clay_rena/1,clay_rena/2,clay_rena/3,clay_rena/4,clay_rena/5,clay_rena/6,clay_rena/7,clay_rena/8,clay_rena/9,clay_rena/10,clay_rena/11,clay_rena/12,clay_rena/13,clay_rena/14,clay_rena/15,clay_rena/16,clay_rena/17,clay_rena/18,clay_rena/19,clay_rena/20,clay_rena/21,clay_rena/22 assemblyDropped=clay_rena/23,clay_rena/24'; do
  grep -a -F -q "$pat" "$RES1" || fail "result.json missing log: $pat"
done
if grep -a -F -q 'FINISH11 aa=2' "$RES1"; then fail "unexpected aa=2 finish pass (budget resolution expects aa=1)"; fi
if grep -a -F -q 'SHADOW map=' "$RES1"; then fail "unexpected shadow map (shadow:false)"; fi
grep -a -F -q 'FINISH11 aa=' "$RES1" && fail "unexpected finish pass log (aa=1 without outline)"
ok "result.json js_log: 4x GLTF load, 9 shot lines, P2 load/assembly keep-drop lists, CLAY11/POSTFX_HDR present, no finish pass, no shadow map"

RM1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
RM2=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART2/result.json" | head -1)
TEX=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$ART1/result.json" | head -1)
[ -n "$RM1" ] && [ -n "$RM2" ] || fail "render_ms missing from result.json"
[ -n "$TEX" ] || fail "texture_bytes missing from result.json"
[ "$TEX" -le "$BUDGET_CAP" ] || fail "texture_bytes $TEX exceeds 128MiB cap $BUDGET_CAP"
[ "$TEX" -eq "$EXPECT_TEX" ] || fail "texture_bytes $TEX != expected 4-asset assembled budget $EXPECT_TEX (shared textures gate)"
ok "render_ms=$RM1/$RM2 texture_bytes=$TEX == $EXPECT_TEX (cap=$BUDGET_CAP, shared textures; no shadow map)"

# --- 5. copy artifacts ------------------------------------------------------
for n in $(seq 0 $((FRAMES - 1))); do
  f=$(printf 'frame_%04d.png' "$n")
  cp "$ART1/$f" "$OUT/${ART_NAMES[$n]}"
done
cp "$ART1/result.json" "$OUT/result.json"
ok "artifacts/clay_p2/r3: 8 p2_*.png gate cuts + p2_assembly_pair.png + result.json (r1/r2 preserved under artifacts/clay_p2/r1, r2)"

echo "CLAY P2 SMOKE OK"
