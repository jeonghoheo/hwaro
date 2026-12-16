#!/usr/bin/env bash
# stage3 teaser characters preview smoke — 5-shot character/bible preview (1280x720, 5 frames).
#
#   t0 wide_two_shot (jeongho no glasses + lena), t1 jeongho_closeup (no glasses),
#   t2 lena_closeup, t3 mystery_glasses (jeongho wearing round silver glasses + glowing
#   matryoshka prop), t4 warm_two_shot.
#   Renders twice with the same seed through the Rust hwagent CLI (no external interpreter),
#   checks 5 PNGs at 1280x720, md5 determinism, unique frames, pixel sanity, JS feature logs,
#   and all 5 shot names. Writes artifacts/teaser_chars/{frame_*.png,result.json,summary.json}.
# Scope: writes only run/teaser_chars* and artifacts/teaser_chars. Other run/artifacts untouched.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
CLIENT=target/release/examples/smoke_client
AGENT=target/release/examples/hwagent
SCENE=scenes/teaser_characters_scene.js
DRUN=run/teaser_chars_root
SOCK="$ROOT/run/teaser_chars.sock"
DLOG=run/teaser_chars_daemon.log
BLOG=run/teaser_chars_build.log
OUT=artifacts/teaser_chars
CHECKS_LOG=run/teaser_chars_checks.log
W=1280
H=720
FRAMES=5
SEED=20261215
SHOTS="wide_two_shot,jeongho_closeup,lena_closeup,mystery_glasses,warm_two_shot"
CHARS="jeongho,lena"

fails=0
ok()  { printf '  ok    %s\n' "$1"; }
bad() { printf '  FAIL  %s\n' "$1"; fails=$((fails + 1)); }

echo "== stage3 teaser characters smoke ($ROOT)"

# --- 0. build ---------------------------------------------------------------
mkdir -p run
if cargo build --release --bins --examples >"$BLOG" 2>&1 \
   && [ -x "$BIN" ] && [ -x "$CLIENT" ] && [ -x "$AGENT" ]; then
  ok "build: cargo build --release --bins --examples"
else
  bad "build failed (see $BLOG)"
  tail -20 "$BLOG" || true
  echo "== TEASER CHARACTERS FAILED: build"
  exit 1
fi

# --- 1. own namespace only --------------------------------------------------
rm -rf "$OUT" "$DRUN"
rm -f "$SOCK" "$DLOG"
mkdir -p "$OUT" "$DRUN"
ok "clean: $OUT, $DRUN rebuilt (other run/artifacts untouched)"

# --- 2. scene sanity: kit only, deterministic, character logs present -------
n_tri=$(grep -c 'hw\.tri' "$SCENE" || true)
n_reset=$(grep -c 'hw\.reset' "$SCENE" || true)
n_rand=$(grep -c 'Math\.random\|Date\.now\|new Date' "$SCENE" || true)
n_kit=$(grep -c 'hw\.kit\.' "$SCENE" || true)
if [ "$n_tri" -eq 0 ] && [ "$n_reset" -eq 0 ]; then
  ok "scene has 0 raw geometry ops (kit calls=$n_kit)"
else
  bad "scene uses raw geometry ops (hw.tri=$n_tri hw.reset=$n_reset)"
fi
if [ "$n_rand" -eq 0 ]; then
  ok "scene is deterministic: no Math.random/clock calls"
else
  bad "scene uses random/clock calls (count=$n_rand)"
fi
if grep -q 'TEASER CHAR jeongho' "$SCENE" && grep -q 'TEASER CHAR lena' "$SCENE"; then
  ok "scene declares character feature logs (jeongho, lena)"
else
  bad "scene missing TEASER CHAR jeongho/lena feature log lines"
fi

# self-check: this smoke script itself must have 0 external interpreter calls/tokens
FORBIDDEN_I="py""thon3"
n_ext=$(grep -c "$FORBIDDEN_I" "${BASH_SOURCE[0]}" || true)
if [ "$n_ext" -eq 0 ]; then
  ok "smoke script has 0 external interpreter tokens"
else
  bad "smoke script contains external interpreter token (count=$n_ext)"
fi

# --- 3. daemon on its own root + socket -------------------------------------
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
  echo "== TEASER CHARACTERS FAILED: daemon"
  exit 1
fi
ok "daemon ready on $SOCK (root=$DRUN pid=$DPID)"

# --- 4. render twice + validate + copy + summary in one Rust CLI pass ------
if "$AGENT" run-scene \
  --scene "$SCENE" --out "$OUT" --run-root "$DRUN" --sock "$SOCK" \
  --width "$W" --height "$H" --frames "$FRAMES" --fps 24 --seed "$SEED" \
  --runs 2 --shots "$SHOTS" --require-char "$CHARS" \
  2>&1 | tee "$CHECKS_LOG"; then
  ok "hwagent run-scene: 2 renders, validation, copy, summary"
else
  bad "hwagent run-scene failed (see $CHECKS_LOG)"
  tail -30 "$CHECKS_LOG" || true
fi

# --- 5. summary presence + verdict -----------------------------------------
# hwagent already printed the "-- measurements" lines (teed to $CHECKS_LOG).
if [ -s "$OUT/summary.json" ]; then
  ok "summary written: $OUT/summary.json"
else
  bad "missing $OUT/summary.json"
fi

if [ "$fails" -eq 0 ]; then
  echo "TEASER CHARACTERS OK"
  exit 0
fi
echo "TEASER CHARACTERS FAILED ($fails check(s))"
exit 1