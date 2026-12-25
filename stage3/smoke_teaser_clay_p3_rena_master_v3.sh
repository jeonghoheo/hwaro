#!/usr/bin/env bash
# stage3 smoke_teaser_clay_p3_rena_master_v3.sh — teaser clay P3 Rena MASTER v3 (level-3 rebuild R1 preview of
# rena_master_v3.glb R2: 17 prims, 4 embedded textures: clay_normal/fiber_normal shared normal maps + freckle/iris
# baseColorTexture; 12 round-section wavy locks in prim hair_lock; separate iris-inner slot; R2 render-match albedo hair/lips) smoke.
# Fork of smoke_teaser_clay_p3_rena_master_v1.sh: preserved GLB md5 invariants (original 4 + P2 r1/r2/r3 + P3 preserved
# incl. master_v1 + new master_v3) -> v3 build_meta contract gate (JSON: contract v3, p3_round, palette hex 14 keys,
# S0 approval/source, 30/30 checks, freckles.implemented=true (v3 actual), iris inner slot, counts 17 prims / 4 images /
# 4 textures / 11 pbr prims + GLB baseColorTexture refs head->freckle, iris+iris_inner->iris) -> pairwise meta<->GLB prim gate
# (17 pairs) -> scene static checks (kit-only, deterministic, 1 v3 gltf path, fov 26, 4 closeup views + 1 master portrait) ->
# cargo build -> own daemon -> render twice at 1920x1080 x 4 views AND twice at 1280x1600 x 1 master-framing front view ->
# dims / 2-render md5 identity / FIXED_MD5 -> js_log contract (v3 GLTF load, 4 views, CLAY11, POSTFX_HDR, no finish/shadow) ->
# texture_bytes budget <= 134217728 -> copies PNGs + result JSONs into artifacts/clay_p3/rena_master_v3 ->
# GLB md5 before/after invariance -> daemon shutdown. Bash smoke is the contract (Blood smoke_runner whitelist does not
# contain this new name; not extended here).
# Last line on success: CLAY P3 RENA MASTER_V3 SMOKE OK (exit 0), else CLAY P3 RENA MASTER_V3 FAILED (exit 1).
set -euo pipefail

SELF_SOURCE="${BASH_SOURCE[0]}"
ROOT="$(cd "$(dirname "$SELF_SOURCE")" && pwd)"
SELF_PATH="$ROOT/$(basename "$SELF_SOURCE")"
cd "$ROOT"

SCENE=scenes/teaser_clay_p3_rena_master_v3.js
BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
CHECK=target/release/examples/stage11_check
DRUN=run/clay_p3_master_v3_smoke_root
SOCK="/tmp/clay_p3_master_v3_smoke_$$.sock"
DLOG=run/clay_p3_master_v3_smoke_daemon.log
CLOG=run/clay_p3_master_v3_smoke_cargo.log
OUT=artifacts/clay_p3/rena_master_v3
SEED=20261225
PARAMS='{"width":1920,"height":1080,"frames":4,"fps":24}'
PARAMS_PORTRAIT='{"width":1280,"height":1600,"frames":1,"fps":24}'
FRAMES=4
SHOT_NAMES=(faceFront face34 faceSide faceFrontLower)
ART_NAMES=(front_1080p.png view34_1080p.png side_1080p.png frontLower_1080p.png)
MASTER_SHOT=faceFrontMaster
MASTER_ART=front_master_1280x1600.png
# Fixed md5 of master_v3 views (filled from the first successful render; re-run must match).
FIXED_MD5=(1cc759c414011687fd92bed15847ce16 cf98c1263befdaf7d2ce03307fe45081 342c90146d3164a2dc1e5c163ce85f36 2788d1a34af339ea5c8d9dbdd8c40e52)
FIXED_PORTRAIT_MD5=60fe683858b617e5c2a080d2bd3d2dbe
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
EXPECT_MASTER=2d71d0329533e4b3bc38d375ee0c0841
EXPECT_MASTER_V3=a4425407c13dc41246c3601cb8d80e40

ok()  { printf '  ok    %s\n' "$1"; }
fail() { printf '  FAIL  %s\n' "$1"; echo "CLAY P3 RENA MASTER_V3 FAILED"; exit 1; }

echo "== stage3 clay p3 rena MASTER v3 smoke ($ROOT)"

# --- 0. own namespace only --------------------------------------------------
[ "$OUT" = "artifacts/clay_p3/rena_master_v3" ] || fail "OUT guard failed: $OUT"
[ "$DRUN" = "run/clay_p3_master_v3_smoke_root" ] || fail "DRUN guard failed: $DRUN"
rm -rf -- "$OUT"
rm -rf -- "$DRUN"
rm -f "$SOCK" "$DLOG" "$CLOG"
mkdir -p "$DRUN" "$OUT" run

# --- 1. md5 invariants: original 4 + P2 r1/r2/r3 + P3 preserved + color1 ----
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
check_md5 assets/teaser/clay_p3/rena_color1/rena_color1.glb "$EXPECT_P3_C1" "P3 rena color1 (preserved)"
check_md5 assets/teaser/clay_p3/rena_loop2/rena_loop2.glb "$EXPECT_P3_L2" "P3 rena loop2 (preserved)"
check_md5 assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb "$EXPECT_MASTER" "P3 rena master_v1 (S1 GLB, preserved)"
check_md5 assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb "$EXPECT_MASTER_V3" "P3 rena master_v3 (v3 GLB, this round)"
MASTER_MD5_BEFORE=$(md5 -q assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb)
MASTER_GLB=assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb
MASTER_V3_GLB=assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb
MASTER_V3_MD5_BEFORE=$(md5 -q "$MASTER_V3_GLB")

# --- 1b. master_v3 build_meta contract + GLB texture refs + pairwise prim gate ----
V3_GLB=assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb
V3_META=assets/teaser/clay_p3/rena_master_v3/build_meta.json
[ -s "$V3_META" ] || fail "missing build_meta: $V3_META"
node --input-type=module - "$V3_GLB" "$V3_META" "$EXPECT_MASTER_V3" <<'NODE' || fail "master_v3 build_meta contract gate failed"
import fs from "node:fs";
import crypto from "node:crypto";
const [glbPath, metaPath, expectMd5] = process.argv.slice(2);
const m = JSON.parse(fs.readFileSync(metaPath, "utf8"));
const bad = [];
const hex = {
  p3_skin_freckled: "#FFB59A", p3_skin: "#FFB59A", p3_eye_light: "#F5EADF", p3_eye_iris: "#85803F",
  p3_eye_iris_inner: "#B87F36", p3_eye_pupil: "#2B211C", p3_feature: "#883C19", p3_lips: "#FFA39A",
  p3_hair: "#CC8B78", p3_hair_lock: "#CC8B78", p3_hair_fine: "#CC8B78", p3_stud: "#C7AD94",
  p3_knit: "#FCC2B6", p3_coat: "#FCC2B6"
};
if (m.contract_version !== "v3") bad.push("contract_version=" + m.contract_version);
if (m.p3_round !== "master_v3") bad.push("p3_round=" + m.p3_round);
if (typeof m.palette_kind !== "string" || !m.palette_kind.startsWith("master_v3")) bad.push("palette_kind=" + m.palette_kind);
if (!m.color_contract || !m.color_contract.expected_hex_by_base) bad.push("missing color_contract.expected_hex_by_base");
else for (const k of Object.keys(hex)) if (m.color_contract.expected_hex_by_base[k] !== hex[k]) bad.push("hex " + k + "=" + m.color_contract.expected_hex_by_base[k]);
if (!m.s0_approval || m.s0_approval.status !== "S0 가정 승인됨(2026-12-25)") bad.push("s0_approval=" + JSON.stringify(m.s0_approval && m.s0_approval.status));
if (!m.s0_source || m.s0_source.master_md5 !== "2c9eef7de4f6972e66872187c9913be5") bad.push("s0_source.master_md5");
if (!m.s0_source || m.s0_source.metrics_md5 !== "34b7c1ee20f0d055e62ef95d4d632855") bad.push("s0_source.metrics_md5");
if (m.checks_all_pass !== true || m.checks_passed !== 30 || m.checks_total !== 30) bad.push("checks " + m.checks_passed + "/" + m.checks_total + " all=" + m.checks_all_pass);
// v3 actual (different from v1): freckles implemented via head baseColorTexture -> expect true, not false
if (!m.freckles || m.freckles.implemented !== true) bad.push("freckles.implemented=" + (m.freckles && m.freckles.implemented) + " (v3 expects true)");
if (!m.iris || m.iris.inner_hex !== "#B87F36" || m.iris.inner_hex_s0 !== "#5E451D" || m.iris.outer_hex !== "#85803F" || m.iris.outer_hex_s0 !== "#72501E" || m.iris.inner_slot !== "clay_p3_eye_iris_inner") bad.push("iris meta");
if (typeof m.stage_status !== "string" || !m.stage_status.includes("승인 대기")) bad.push("stage_status=" + m.stage_status);
if (m.prim_count !== 17 || m.primitives !== 17 || m.materials !== 17 || m.images !== 4 || m.textures !== 4 || m.pbr_prims !== 11) bad.push("counts prims/materials/images/textures/pbr");
if (m.triangles !== 63264 || m.bbox.height_gltf_y !== 1.09512) bad.push("triangles/height " + m.triangles + "/" + (m.bbox && m.bbox.height_gltf_y));
if (m.glb_md5 !== expectMd5) bad.push("meta.glb_md5=" + m.glb_md5);
const glbBytes = fs.readFileSync(glbPath);
const got = crypto.createHash("md5").update(glbBytes).digest("hex");
if (got !== expectMd5) bad.push("glb md5=" + got);
// GLB texture-ref gate: 4 images (clay_normal 1024, fiber_normal 1024, freckle 1024, iris 512), 4 textures, base refs
const jl = glbBytes.readUInt32LE(12);
const doc = JSON.parse(glbBytes.slice(20, 20 + jl).toString("utf8"));
const imgs = doc.images || [], texs = doc.textures || [], mats = doc.materials || [];
const imgName = (im) => String((im && im.name) || "").replace(".png", "").split("/").pop().toLowerCase();
const names = imgs.map(imgName).sort();
if (JSON.stringify(names) !== JSON.stringify(["clay_normal", "fiber_normal", "freckle", "iris"])) bad.push("images=" + names.join(","));
if (imgs.length !== 4 || texs.length !== 4) bad.push("glb images/textures=" + imgs.length + "/" + texs.length);
if (doc.meshes[0].primitives.length !== 17) bad.push("glb prims=" + doc.meshes[0].primitives.length);
const baseRef = {};
for (const mt of mats) {
  const bt = (mt.pbrMetallicRoughness || {}).baseColorTexture;
  if (bt && bt.index >= 0 && bt.index < texs.length) {
    const src = texs[bt.index].source;
    baseRef[mt.name] = imgName(imgs[src]);
  }
}
const expBase = { clay_p3_head: "freckle", clay_p3_eye_iris: "iris", clay_p3_eye_iris_inner: "iris" };
if (Object.keys(baseRef).length !== 3 || !Object.keys(expBase).every((k) => baseRef[k] === expBase[k])) bad.push("baseColorTexture refs=" + JSON.stringify(baseRef));
const normalMats = mats.filter((mt) => mt.normalTexture).length;
if (normalMats !== 11) bad.push("normalTexture mats=" + normalMats);
const innerMat = mats.find((mt) => mt.name === "clay_p3_eye_iris_inner");
if (!innerMat) bad.push("missing material clay_p3_eye_iris_inner");
if (bad.length) { console.error("meta gate detail: " + bad.join("; ")); process.exit(1); }
console.log("  ok    master_v3 build_meta contract: v3, p3_round=master_v3, palette 14 hex R4 iter2 targets, S0 approval/source, 30/30, freckles=true, iris inner #B87F36 (S0 #5E451D kept), 17 prims / 4 images / 4 textures / 11 pbr, stage_status waits for approval, glb md5");
console.log("  ok    master_v3 GLB texture refs: baseColorTexture head=freckle, eye_iris=iris, eye_iris_inner=iris (shared idx); normalTexture mats=11; images clay_normal/fiber_normal/freckle/iris");
NODE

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
check_prim_meta "$V3_GLB" "$V3_META" 17 "P3 rena master_v3" \
  0:head:clay_p3_head:20224 1:ear_left:clay_p3_ear_left:1080 2:ear_right:clay_p3_ear_right:1080 \
   3:neck:clay_p3_neck:616 4:eye_sclera:clay_p3_eye_sclera:1296 5:eye_iris:clay_p3_eye_iris:512 \
   6:eye_iris_inner:clay_p3_eye_iris_inner:512 7:eye_pupil:clay_p3_eye_pupil:912 8:lid:clay_p3_lid:1280 \
   9:brow:clay_p3_brow:480 10:lips:clay_p3_lips:1056 11:hair_cap:clay_p3_hair_cap:8720 \
   12:hair_lock:clay_p3_hair_lock:19320 13:hair_fine:clay_p3_hair_fine:2000 14:earring:clay_p3_earring:336 \
   15:collar:clay_p3_collar:864 16:coat:clay_p3_coat:2976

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
grep -F -q 'hw.kit.gltf("assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb")' "$SCENE" || fail "scene missing P3 rena_master_v3 path"
if grep -F -q 'rena_master_v1.glb' "$SCENE"; then fail "scene still references rena_master_v1.glb"; fi
if grep -F -q 'rena_color1.glb' "$SCENE"; then fail "scene still references rena_color1.glb"; fi
grep -F -q 'const FOV = 26;' "$SCENE" || fail "scene missing fov 26 convention"
grep -F -q 'hw.kit.clay(' "$SCENE" || fail "scene missing hw.kit.clay"
grep -F -q 'hw.kit.postFX(' "$SCENE" || fail "scene missing hw.kit.postFX"
grep -F -q 'TEASER P3 RENA MASTER LOAD ' "$SCENE" || fail "scene missing load log"
grep -F -q 'TEASER P3 RENA MASTER FRAME t=' "$SCENE" || fail "scene missing frame log"
for sname in "${SHOT_NAMES[@]}" "$MASTER_SHOT"; do
  grep -F -q "name: \"${sname}\"" "$SCENE" || fail "scene missing shot definition: $sname"
done
ok "scene: master_v3 gltf path, fov 26, clay/postFX, logs, 4 closeup views (front/34/side/frontLower) + master portrait view"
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

# --- 4. render twice (1920x1080 4-view) + twice (1280x1600 master portrait) --
run_job "$PARAMS" "render 1"
J1="$JOB_ID"; ART1="$JOB_ART"
run_job "$PARAMS" "render 2"
J2="$JOB_ID"; ART2="$JOB_ART"
ok "4-view renders done job1=$J1 job2=$J2"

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
ok "$FRAMES rendered 1080p views are distinct"

run_job "$PARAMS_PORTRAIT" "portrait render 1"
PJ1="$JOB_ID"; PART1="$JOB_ART"
run_job "$PARAMS_PORTRAIT" "portrait render 2"
PJ2="$JOB_ID"; PART2="$JOB_ART"
ok "master-portrait renders done job1=$PJ1 job2=$PJ2"
[ -s "$PART1/frame_0000.png" ] || fail "portrait render 1 missing frame_0000.png"
[ -s "$PART2/frame_0000.png" ] || fail "portrait render 2 missing frame_0000.png"
PM1=$(md5 -q "$PART1/frame_0000.png")
PM2=$(md5 -q "$PART2/frame_0000.png")
[ "$PM1" = "$PM2" ] || fail "portrait determinism md5 differs ($PM1 vs $PM2)"
if [ "$FIXED_PORTRAIT_MD5" != "PENDING" ]; then
  [ "$PM1" = "$FIXED_PORTRAIT_MD5" ] || fail "fixed portrait md5 changed: got=$PM1 want=$FIXED_PORTRAIT_MD5"
fi
pdims=$("$CHECK" dims "$PART1/frame_0000.png" 1280 1600) || fail "portrait dims check failed"
ok "master portrait ${MASTER_SHOT}: 2-render md5 identical ($PM1) $pdims"

RES1="$ART1/result.json"
for pat in \
  'TEASER P3 RENA MASTER LOAD path=assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb bytes=7106776 prims=17' \
  'GLTF path=assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb bytes=' \
  'GLTF_PBR path=assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb prims=17 pbr_prims=11 jpeg_images=0 textures=4' \
  'TEASER P3 RENA MASTER FRAME t=0 shot=faceFront' \
  'TEASER P3 RENA MASTER FRAME t=1 shot=face34' \
  'TEASER P3 RENA MASTER FRAME t=2 shot=faceSide' \
  'TEASER P3 RENA MASTER FRAME t=3 shot=faceFrontLower' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.55 grain=0.05 grainScale=16 rim=0.3' \
  'POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.12'; do
  grep -a -F -q "$pat" "$RES1" || fail "result.json missing log: $pat"
done
if grep -a -F -q 'FINISH11 aa=2' "$RES1"; then fail "unexpected aa=2 finish pass (expects aa=1)"; fi
if grep -a -F -q 'SHADOW map=' "$RES1"; then fail "unexpected shadow map (shadow:false)"; fi
ok "result.json js_log: master_v3 GLTF load (prims=17, bytes=7106776), GLTF_PBR prims=17 pbr=11 textures=4, 4 closeup view lines, CLAY11/POSTFX_HDR present, no finish pass, no shadow map"

RESP1="$PART1/result.json"
for pat in \
  'TEASER P3 RENA MASTER LOAD path=assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb bytes=7106776 prims=17' \
  'TEASER P3 RENA MASTER FRAME t=0 shot=faceFrontMaster' \
  'CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.55 grain=0.05 grainScale=16 rim=0.3' \
  'POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.12'; do
  grep -a -F -q "$pat" "$RESP1" || fail "portrait result.json missing log: $pat"
done
ok "portrait result.json js_log: master_v3 GLTF load, faceFrontMaster line, CLAY11/POSTFX_HDR present"

RM1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$RES1" | head -1)
RM2=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$ART2/result.json" | head -1)
TEX=$(sed -n 's/.*"texture_bytes": *\([0-9][0-9]*\).*/\1/p' "$RES1" | head -1)
PRM1=$(sed -n 's/.*"render_ms": *\([0-9][0-9]*\).*/\1/p' "$RESP1" | head -1)
[ -n "$RM1" ] && [ -n "$RM2" ] && [ -n "$PRM1" ] || fail "render_ms missing from result.json"
[ -n "$TEX" ] || fail "texture_bytes missing from result.json"
[ "$TEX" -le "$BUDGET_CAP" ] || fail "texture_bytes $TEX exceeds 128MiB cap $BUDGET_CAP"
ok "render_ms 1080p=$RM1/$RM2 portrait=$PRM1 texture_bytes=$TEX cap=$BUDGET_CAP (within budget, no shadow map)"

# --- 5. copy artifacts ------------------------------------------------------
for n in $(seq 0 $((FRAMES - 1))); do
  f=$(printf 'frame_%04d.png' "$n")
  cp "$ART1/$f" "$OUT/${ART_NAMES[$n]}"
done
cp "$PART1/frame_0000.png" "$OUT/$MASTER_ART"
cp "$RES1" "$OUT/result.json"
cp "$RESP1" "$OUT/result_portrait.json"
ok "artifacts/clay_p3/rena_master_v3: front_1080p.png + view34_1080p.png + side_1080p.png + frontLower_1080p.png + $MASTER_ART + result.json + result_portrait.json"

# --- 6. GLB md5 after renders ----------------------------------------------
MASTER_MD5_AFTER=$(md5 -q "$MASTER_GLB")
[ "$MASTER_MD5_BEFORE" = "$MASTER_MD5_AFTER" ] || fail "master_v1 GLB md5 changed during renders ($MASTER_MD5_BEFORE -> $MASTER_MD5_AFTER)"
MASTER_V3_MD5_AFTER=$(md5 -q "$MASTER_V3_GLB")
[ "$MASTER_V3_MD5_BEFORE" = "$MASTER_V3_MD5_AFTER" ] || fail "master_v3 GLB md5 changed during renders ($MASTER_V3_MD5_BEFORE -> $MASTER_V3_MD5_AFTER)"
[ "$MASTER_V3_MD5_AFTER" = "$EXPECT_MASTER_V3" ] || fail "master_v3 GLB md5 differs from expected ($MASTER_V3_MD5_AFTER != $EXPECT_MASTER_V3)"
check_md5 "$MASTER_GLB" "$EXPECT_MASTER" "P3 rena master_v1 after renders (unchanged)"
check_md5 "$MASTER_V3_GLB" "$EXPECT_MASTER_V3" "P3 rena master_v3 after renders (unchanged)"
check_md5 assets/teaser/clay_p3/rena_color1/rena_color1.glb "$EXPECT_P3_C1" "P3 rena color1 after renders (unchanged)"
ok "GLB md5 invariant before/after renders: master_v3=$MASTER_V3_MD5_AFTER master_v1=$MASTER_MD5_AFTER color1=$EXPECT_P3_C1"

echo "CLAY P3 RENA MASTER_V3 SMOKE OK"
