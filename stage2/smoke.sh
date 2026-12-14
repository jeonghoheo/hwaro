#!/usr/bin/env bash
# Stage 2 smoke: warm daemon (unix socket, JSON lines) proved end to end.
#   ① 3 roundtrips (create_session -> submit -> status -> result, result = MP4 path + JSON)
#   ② serialization proof (2 jobs submitted, one render worker, ordered log)
#   ③ crash recovery (kill -9 during a job, restart, session + job recovered)
#   ④ texture budget rejection (sum cap 64MB)
#   ⑥ cancel: queued job dies immediately, running job stops at a frame boundary, no partial artifacts
# Scope: /Users/heojeongho/Desktop/My/hwaro/stage2 only.
set -uo pipefail

ROOT="${HWARO_ROOT:-/Users/heojeongho/Desktop/My/hwaro/stage2}"
SOCK="$ROOT/run/hwaro.sock"
export HWARO_SOCK="$SOCK"
BIN="$ROOT/target/release/hwarod"
CLIENT="$ROOT/target/release/examples/smoke_client"
LOG="$ROOT/run/daemon.log"
SCRIPT="$ROOT/scripts/anim.js"
PASS=0
FAIL=0
DAEMON_PID=""

say() { printf '\n===== %s =====\n' "$*"; }
ok() { PASS=$((PASS + 1)); printf 'PASS  %s\n' "$*"; }
bad() { FAIL=$((FAIL + 1)); printf 'FAIL  %s\n' "$*"; }
nowms() { python3 -c 'import time;print(int(time.time()*1000))'; }
cleanup() { if [[ -n "$DAEMON_PID" ]]; then kill -9 "$DAEMON_PID" 2>/dev/null; fi; }
trap cleanup EXIT

field() { printf '%s' "$1" | sed -n "s/.* $2=\([^ ]*\).*/\1/p"; }

start_daemon() {
  "$BIN" daemon --root "$ROOT" >>"$LOG" 2>&1 &
  DAEMON_PID=$!
  local i
  for i in $(seq 1 400); do
    if "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then return 0; fi
    if ! kill -0 "$DAEMON_PID" 2>/dev/null; then return 1; fi
    sleep 0.1
  done
  return 1
}

[[ -x "$BIN" ]] || { echo "missing $BIN — run: cargo build --release --bins --examples"; exit 1; }
[[ -x "$CLIENT" ]] || { echo "missing $CLIENT — run: cargo build --release --bins --examples"; exit 1; }

say "0. clean state + start warm daemon"
rm -rf "$ROOT/run" "$ROOT/sessions" "$ROOT/state" "$ROOT/artifacts"
mkdir -p "$ROOT/run" "$ROOT/sessions" "$ROOT/state" "$ROOT/artifacts"
: >"$LOG"
if start_daemon; then
  ok "daemon up pid=$DAEMON_PID sock=$SOCK"
  grep -E "GPU READY|READY sock" "$LOG"
else
  bad "daemon did not start"
  tail -20 "$LOG"
  exit 1
fi

say "① 3 roundtrips: create_session -> submit -> status -> result"
n=0
for dims in "320 240 24" "384 288 24" "256 192 12"; do
  set -- $dims
  n=$((n + 1))
  line=$("$CLIENT" roundtrip "$SCRIPT" "$1" "$2" "$3" "rt$n")
  echo "$line"
  mp4=$(field "$line" mp4)
  if printf '%s' "$line" | grep -q 'status=done' && [[ -s "$mp4" ]]; then
    ok "① roundtrip rt$n: MP4 $(basename "$mp4") $(stat -f%z "$mp4") bytes, result returned path+JSON"
  else
    bad "① roundtrip rt$n (line: $line)"
  fi
done

say "② serialization: submit 2 jobs back to back, max_concurrent_renders=1"
outA=$("$CLIENT" submit "$SCRIPT" 480 360 48)
echo "$outA"
jobA=$(field "$outA" job)
outB=$("$CLIENT" submit "$SCRIPT" 480 360 48)
echo "$outB"
jobB=$(field "$outB" job)
echo "queue snapshot: $("$CLIENT" send '{"op":"list"}')"
waitA=$("$CLIENT" wait "$jobA")
echo "$waitA"
waitB=$("$CLIENT" wait "$jobB")
echo "$waitB"

nAs=$(grep -n "RENDER START job=$jobA " "$LOG" | head -1 | cut -d: -f1); nAs=${nAs:-0}
nAe=$(grep -n "RENDER END job=$jobA " "$LOG" | head -1 | cut -d: -f1); nAe=${nAe:-0}
nBs=$(grep -n "RENDER START job=$jobB " "$LOG" | head -1 | cut -d: -f1); nBs=${nBs:-0}
nBe=$(grep -n "RENDER END job=$jobB " "$LOG" | head -1 | cut -d: -f1); nBe=${nBe:-0}
overlap=99
if (( nAs > 0 && nAe > 0 )); then
  overlap=$(sed -n "${nAs},${nAe}p" "$LOG" | grep -c "RENDER START")
fi
echo "--- serialization evidence (daemon log) ---"
if (( nAs > 0 && nAe > 0 )); then sed -n "${nAs},${nAe}p" "$LOG"; fi
if (( nBs > 0 && nBe > 0 )); then sed -n "${nBs},${nBe}p" "$LOG"; fi
if (( nAs > 0 && nAs < nAe && nAe < nBs && overlap == 1 )); then
  ok "② serial: A($jobA) lines $nAs..$nAe then B($jobB) lines $nBs..$nBe, concurrent starts inside A = $overlap"
else
  bad "② serial: A=$jobA($nAs..$nAe) B=$jobB($nBs..$nBe) overlap=$overlap"
fi

say "③ crash recovery: kill -9 during a job, restart, session+job recovered"
outC=$("$CLIENT" submit "$SCRIPT" 640 480 240)
echo "$outC"
jobC=$(field "$outC" job)
frames_before=0
st=running
for i in $(seq 1 400); do
  line=$("$CLIENT" status "$jobC")
  st=$(field "$line" status)
  frames_before=$(printf '%s' "$line" | sed -n 's/.*frames=\([0-9]*\)\/.*/\1/p')
  frames_before=${frames_before:-0}
  if [[ "$st" == "running" ]] && (( frames_before >= 1 )); then break; fi
  sleep 0.05
done
echo "pre-crash: $line"
t_crash=$(nowms)
echo "CRASH kill -9 pid=$DAEMON_PID job=$jobC status=$st frames_done=$frames_before t_ms=$t_crash"
kill -9 "$DAEMON_PID" 2>/dev/null
wait "$DAEMON_PID" 2>/dev/null
DAEMON_PID=""
sleep 0.3
if "$CLIENT" send '{"op":"ping"}' >/dev/null 2>&1; then
  bad "③ daemon still answering after kill -9"
else
  ok "③ daemon is dead after kill -9 (job $jobC was mid-render at frame $frames_before)"
fi
t_restart=$(nowms)
if start_daemon; then
  ok "③ daemon restarted pid=$DAEMON_PID after $(( $(nowms) - t_restart ))ms"
else
  bad "③ restart failed"
  tail -20 "$LOG"
fi
echo "--- recovery evidence (daemon log after restart) ---"
grep -E "RECOVER|QUEUE warm|GPU READY" "$LOG" | tail -6
if grep -q "RECOVER job=$jobC " "$LOG"; then
  ok "③ recovery log: $(grep "RECOVER job=$jobC " "$LOG" | tail -1)"
else
  bad "③ no RECOVER line for job $jobC"
fi
waitC=$("$CLIENT" wait "$jobC" 900)
echo "$waitC"
resC=$("$CLIENT" result "$jobC")
echo "$resC"
mp4C=$(field "$resC" mp4)
if printf '%s' "$waitC" | grep -q 'status=done' && [[ -s "$mp4C" ]]; then
  ok "③ recovered job finished: MP4 $(basename "$mp4C") $(stat -f%z "$mp4C") bytes, $(( $(nowms) - t_crash ))ms after the crash"
else
  bad "③ recovered job did not finish (wait: $waitC)"
fi

say "④ texture budget: sum cap 64MiB"
raw=$("$CLIENT" send '{"op":"submit","session_id":"s1","params":{"width":4096,"height":4096,"frames":2}}')
rc=$?
echo "response(exit=$rc): $raw"
if (( rc != 0 )) && printf '%s' "$raw" | grep -q 'texture_budget_exceeded'; then
  ok "④ rejected 4096x4096 job with a clear error: $(printf '%s' "$raw" | sed -n 's/.*\(texture_budget_exceeded[^"]*\).*/\1/p' | cut -c1-120)"
else
  bad "④ budget rejection missing (exit=$rc)"
fi

say "⑥ cancel: queued job (immediate) + running job (frame boundary)"
outR=$("$CLIENT" submit "$SCRIPT" 640 480 600)
echo "$outR"
jobR=$(field "$outR" job)
outQ=$("$CLIENT" submit "$SCRIPT" 640 480 600)
echo "$outQ"
jobQ=$(field "$outQ" job)
sig=$("$CLIENT" waitstate "$jobR" running 300)
echo "$sig"
if printf '%s' "$sig" | grep -q 'status=running'; then
  ok "⑥ long job $jobR is running (600 frames), $jobQ waits queued behind it"
else
  bad "⑥ long job never reached running (line: $sig)"
fi

outCq=$("$CLIENT" cancel "$jobQ")
echo "$outCq"
if printf '%s' "$outCq" | grep -q 'phase=queued' && printf '%s' "$outCq" | grep -q 'status=canceled'; then
  ok "⑥ queued job $jobQ canceled immediately: round trip $(field "$outCq" wall_ms)ms, nothing rendered"
else
  bad "⑥ queued cancel was not immediate (line: $outCq)"
fi

t_cr=$(nowms)
outCr=$("$CLIENT" cancel "$jobR")
echo "$outCr"
if printf '%s' "$outCr" | grep -q 'phase=running'; then
  ok "⑥ running job $jobR accepted the cancel request (phase=running, flag read at the next frame boundary)"
else
  bad "⑥ running cancel request failed (line: $outCr)"
fi
outEnd=$("$CLIENT" waitstate "$jobR" canceled 900)
echo "$outEnd"
crms=$(( $(nowms) - t_cr ))
if printf '%s' "$outEnd" | grep -q 'status=canceled'; then
  ok "⑥ running job $jobR ended canceled in ${crms}ms at frames=$(field "$outEnd" frames)"
else
  bad "⑥ running job did not end canceled (line: $outEnd)"
fi
if [[ ! -e "$ROOT/artifacts/$jobR" ]]; then
  ok "⑥ no partial artifacts: artifacts/$jobR absent (no PNG frames, no MP4)"
else
  bad "⑥ artifacts/$jobR survived the cancel: $(ls -1 "$ROOT/artifacts/$jobR" 2>/dev/null | head -3 | tr '\n' ' ')"
fi
if grep -q "RENDER END job=$jobR status=canceled phase=frame_boundary" "$LOG"; then
  ok "⑥ frame-boundary stop logged: $(grep "RENDER END job=$jobR " "$LOG" | tail -1)"
else
  bad "⑥ no frame_boundary cancel line for $jobR in the daemon log"
fi

say "⑤ artifacts on disk"
find "$ROOT/artifacts" -name '*.mp4' -size +0 | sort | while read -r f; do
  echo "MP4 $(basename "$(dirname "$f")")/$(basename "$f") $(stat -f%z "$f") bytes"
done
mp4count=$(find "$ROOT/artifacts" -name '*.mp4' -size +0 | wc -l | tr -d ' ')
if (( mp4count >= 6 )); then
  ok "⑤ $mp4count MP4 files under stage2/artifacts/<job>/"
else
  bad "⑤ only $mp4count MP4 files (expected >= 6)"
fi

say "summary"
printf 'PASS=%d FAIL=%d\n' "$PASS" "$FAIL"
if (( FAIL == 0 )); then
  echo "SMOKE OK — ① roundtrips ② serialization ③ crash recovery ④ texture cap ⑥ cancel(queued+running) ⑤ artifacts"
  exit 0
fi
echo "SMOKE FAILED"
exit 1
