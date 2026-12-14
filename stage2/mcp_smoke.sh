#!/usr/bin/env bash
# Stage 2 MCP smoke — proves the OpenCode-first MCP surface (§10) end to end over stdio.
#   ① cold start: no daemon, no socket -> hwarod mcp auto-spawns `hwarod daemon`
#   ② initialize -> notifications/initialized -> tools/list (5 tools)
#   ③ hwaro_render -> hwaro_status (poll) -> hwaro_result (MP4 path + frames + bytes + wall time)
#   ④ hwaro_snapshot -> data-only session snapshot path
# Scope: /Users/heojeongho/Desktop/My/hwaro/stage2 only.
set -uo pipefail

ROOT="${HWARO_ROOT:-/Users/heojeongho/Desktop/My/hwaro/stage2}"
BIN="$ROOT/target/release/hwarod"
CLIENT="$ROOT/target/release/examples/mcp_client"
SOCK="$ROOT/run/hwaro.sock"
LOG="$ROOT/run/daemon.log"
FRAMES="${HWARO_MCP_FRAMES:-24}"
PASS=0
FAIL=0
DAEMON_PID=""

say() { printf '\n===== %s =====\n' "$*"; }
ok() { PASS=$((PASS + 1)); printf 'PASS  %s\n' "$*"; }
bad() { FAIL=$((FAIL + 1)); printf 'FAIL  %s\n' "$*"; }
nowms() { python3 -c 'import time;print(int(time.time()*1000))'; }
cleanup() {
  if [[ "${HWARO_KEEP_DAEMON:-0}" != "1" && -n "$DAEMON_PID" ]]; then kill -9 "$DAEMON_PID" 2>/dev/null; fi
}
trap cleanup EXIT

[[ -x "$BIN" ]] || { echo "missing $BIN — run: cargo build --release --bins --examples"; exit 1; }
[[ -x "$CLIENT" ]] || { echo "missing $CLIENT — run: cargo build --release --bins --examples"; exit 1; }

say "① cold start — no daemon, no socket (auto-spawn must be proved here)"
pkill -9 -f "hwarod daemon --root $ROOT" 2>/dev/null
for _ in $(seq 1 100); do
  pgrep -f "hwarod daemon --root $ROOT" >/dev/null 2>&1 || break
  sleep 0.1
done
rm -f "$SOCK"
running=$(pgrep -f "hwarod daemon --root $ROOT" 2>/dev/null | wc -l | tr -d ' ')
if [[ "$running" == "0" && ! -S "$SOCK" ]]; then
  ok "cold state: 0 hwarod daemons, socket absent (proves ⑤)"
else
  bad "cold state not reached: daemons=$running sock=$([[ -S "$SOCK" ]] && echo present || echo absent)"
fi

say "②③④ stdio MCP session (hwarod mcp as a child process)"
t_client=$(nowms)
out=$(HWARO_ROOT="$ROOT" HWARO_MCP_FRAMES="$FRAMES" HWARO_MCP_SEED=7 "$CLIENT" "$BIN" 2>&1)
rc=$?
client_ms=$(( $(nowms) - t_client ))
printf '%s\n' "$out"

# --- per-step field checks ------------------------------------------------
if printf '%s\n' "$out" | grep -q 'MCP OK initialize protocol=' && printf '%s\n' "$out" | grep -q 'capabilities.tools=true'; then
  ok "① initialize: $(printf '%s\n' "$out" | sed -n 's/.*\(MCP OK initialize .*\)/\1/p')"
else
  bad "① initialize response missing protocolVersion/capabilities.tools"
fi

if printf '%s\n' "$out" | grep -q 'MCP OK notifications/initialized'; then
  ok "① notifications/initialized accepted"
else
  bad "① notifications/initialized missing"
fi

if printf '%s\n' "$out" | grep -q 'MCP OK tools/list count=5' \
  && grep -q 'hwaro_render,hwaro_status,hwaro_result,hwaro_snapshot,hwaro_cancel' <<<"$(printf '%s\n' "$out" | grep 'MCP OK tools/list')"; then
  ok "② tools/list: $(printf '%s\n' "$out" | sed -n 's/.*\(MCP OK tools\/list .*\)/\1/p')"
else
  bad "② tools/list did not expose the 5 hwaro tools"
fi

if printf '%s\n' "$out" | grep -q 'MCP OK hwaro_render job='; then
  render_line=$(printf '%s\n' "$out" | grep 'MCP OK hwaro_render' | head -1)
  ok "③ hwaro_render: $render_line"
  if grep -q 'daemon_auto_spawned=true' <<<"$render_line"; then
    spawn_ms=$(sed -n 's/.*daemon_spawn_ms=\([0-9]*\).*/\1/p' <<<"$render_line")
    ok "⑤ auto-spawn from cold state: daemon came up in ${spawn_ms}ms and took the job"
  else
    bad "⑤ hwaro_render did not report an auto-spawn"
  fi
else
  bad "③ hwaro_render did not return a job id"
fi

if printf '%s\n' "$out" | grep -q 'MCP OK hwaro_status job=.* status=done'; then
  ok "③ hwaro_status (poll): $(printf '%s\n' "$out" | sed -n 's/.*\(MCP OK hwaro_status .*\)/\1/p')"
else
  bad "③ hwaro_status never reported done"
fi

res_line=$(printf '%s\n' "$out" | grep 'MCP OK hwaro_result' | head -1)
mp4=$(sed -n 's/.* mp4=\([^ ]*\).*/\1/p' <<<"$res_line")
mp4_bytes=$(sed -n 's/.* bytes=\([0-9]*\).*/\1/p' <<<"$res_line")
res_frames=$(sed -n 's/.* frames=\([0-9]*\).*/\1/p' <<<"$res_line")
res_wall=$(sed -n 's/.* wall_ms=\([0-9]*\).*/\1/p' <<<"$res_line")
json_bytes=$(printf '%s\n' "$out" | sed -n 's/.*bytes_text=\([0-9]*\).*/\1/p' | tail -1)
if [[ -n "$res_line" && -f "$mp4" && -s "$mp4" ]]; then
  on_disk=$(stat -f%z "$mp4")
  ok "③ hwaro_result: MP4 $(basename "$(dirname "$mp4")")/$(basename "$mp4") exists, frames=$res_frames (asked $FRAMES), bytes=$mp4_bytes (on disk $on_disk), wall_ms=$res_wall, result JSON ${json_bytes}B"
else
  bad "③ hwaro_result: MP4 path missing on disk (line: ${res_line:-none})"
fi

snap_line=$(printf '%s\n' "$out" | grep 'MCP OK hwaro_snapshot' | head -1)
snap_file=$(sed -n 's/.* file=\([^ ]*\).*/\1/p' <<<"$snap_line")
if [[ -n "$snap_line" && -f "$snap_file" ]]; then
  ok "④ hwaro_snapshot: $(basename "$snap_file") $(stat -f%z "$snap_file") bytes, data-only session snapshot"
else
  bad "④ hwaro_snapshot did not return an existing file (line: ${snap_line:-none})"
fi

say "⑤ daemon side evidence"
DAEMON_PID=$(printf '%s\n' "$out" | sed -n 's/.*daemon_pid=\([0-9]*\).*/\1/p' | tail -1)
echo "daemon pid=$DAEMON_PID sock=$SOCK frames=$FRAMES client_wall_ms=$client_ms"
grep -E "READY|GPU READY|RENDER START|RENDER END" "$LOG" | tail -4
if [[ -n "$DAEMON_PID" ]] && kill -0 "$DAEMON_PID" 2>/dev/null; then
  ok "⑤ daemon pid=$DAEMON_PID was spawned by the MCP server and is serving the socket"
else
  bad "⑤ no live daemon pid from the MCP server (pid=${DAEMON_PID:-none})"
fi

say "⑥ artifacts on disk"
find "$ROOT/artifacts" -name '*.mp4' -size +0 -newermt "-10 minutes" | sort | while read -r f; do
  echo "MP4 $(basename "$(dirname "$f")")/$(basename "$f") $(stat -f%z "$f") bytes"
done
fresh=$(find "$ROOT/artifacts" -name '*.mp4' -size +0 -newermt "-10 minutes" | wc -l | tr -d ' ')
if (( fresh >= 1 )); then
  ok "⑥ $fresh fresh MP4 file(s) produced through the MCP path"
else
  bad "⑥ no fresh MP4 under $ROOT/artifacts"
fi

say "⑦ cancel over MCP: queued + running"
cq_line=$(printf '%s\n' "$out" | grep 'MCP OK hwaro_cancel(queued)' | head -1)
if [[ -n "$cq_line" ]] && grep -q ' phase=queued status=canceled' <<<"$cq_line"; then
  cq_ms=$(sed -n 's/.*cancel_to_canceled_ms=\([0-9]*\).*/\1/p' <<<"$cq_line")
  ok "⑦ hwaro_cancel(queued): cancel_to_canceled_ms=${cq_ms} $(sed -n 's/.*\(MCP OK hwaro_cancel(queued) .*\)/\1/p' <<<"$cq_line")"
else
  bad "⑦ hwaro_cancel(queued) did not confirm an immediate cancel (line: ${cq_line:-none})"
fi

cr_line=$(printf '%s\n' "$out" | grep 'MCP OK hwaro_cancel(running)' | head -1)
if [[ -n "$cr_line" ]] && grep -q ' phase=running status=canceled' <<<"$cr_line" && grep -q 'artifacts_removed=true' <<<"$cr_line"; then
  ok "⑦ hwaro_cancel(running): $(sed -n 's/.*\(frames_at_stop=[0-9/]*\).*\(cancel_to_canceled_ms=[0-9]*\).*/\1 \2/p' <<<"$cr_line") no partial artifacts"
else
  bad "⑦ hwaro_cancel(running) did not end canceled at a frame boundary (line: ${cr_line:-none})"
fi

say "⑧ snapshot load over MCP"
sl_line=$(printf '%s\n' "$out" | grep 'MCP OK hwaro_snapshot(load)' | head -1)
if [[ -n "$sl_line" ]] && grep -q 'loaded_render_status=done' <<<"$sl_line"; then
  ok "⑧ hwaro_snapshot(mode=load): $(sed -n 's/.*\(loaded_session=[^ ]*\).*\(loaded_render_status=[a-z]*\).*/\1 \2/p' <<<"$sl_line")"
else
  bad "⑧ snapshot load did not produce a renderable session (line: ${sl_line:-none})"
fi

say "summary"
printf 'PASS=%d FAIL=%d client_wall_ms=%d\n' "$PASS" "$FAIL" "$client_ms"
if printf '%s\n' "$out" | grep -q 'MCP SMOKE OK'; then
  echo "MCP SMOKE OK — init/list(5)/render/status/result/snapshot save+load/cancel(queued+running) over stdio JSON-RPC 2.0, cold-start auto-spawn"
fi
if (( rc == 0 && FAIL == 0 )); then
  exit 0
fi
echo "MCP SMOKE FAILED (client exit=$rc)"
exit 1