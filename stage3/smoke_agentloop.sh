#!/usr/bin/env bash
# stage3 smoke_agentloop.sh — agent-loop MCP surface smoke over the real stdio path (no python3/jq).
#
#   bash smoke_agentloop.sh
#     build (run/agentloop_build.log) -> target/release/examples/mcp_agentloop mcp
#     target/release/hwarod run/agentloop_root -> checks initialize/tools/list (6 tools),
#     TypeScript render + hwaro_wait progress notifications + small/full/none/invalid attach,
#     runtime/parse line:column diagnostics, script_timeout_ms 150ms TimeoutExceeded + daemon
#     survival, script_timeout_ms=0 bad_params, snapshot typescript/script_timeout_ms round-trip,
#     hwaro_wait timeout_ms timed_out, and daemon/socket cleanup.
#     Last line on success: AGENTLOOP SMOKE OK pass=N fail=0 (exit 0), else AGENTLOOP SMOKE FAILED.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

BIN=target/release/hwarod
HELPER=target/release/examples/mcp_agentloop
RUNROOT="run/agentloop_root"
LOG="run/agentloop_smoke.log"
BUILDLOG="run/agentloop_build.log"

echo "== stage3 agent-loop MCP smoke ($ROOT)"

rm -rf "$RUNROOT" "$LOG" "$BUILDLOG"
mkdir -p run "$RUNROOT/run"

if cargo build --release --bins --examples >"$BUILDLOG" 2>&1 && [ -x "$BIN" ] && [ -x "$HELPER" ]; then
  echo "  ok    build: cargo build --release --bins --examples"
else
  echo "  FAIL  build (see $BUILDLOG)"
  tail -20 "$BUILDLOG" || true
  echo "AGENTLOOP SMOKE FAILED"
  exit 1
fi

set +e
"$HELPER" mcp "$BIN" "$RUNROOT" 2>&1 | tee "$LOG"
rc=${PIPESTATUS[0]}
set -e

if [ "$rc" -ne 0 ] || grep -q '^AGENTLOOP FAIL' "$LOG"; then
  printf '  ---- smoke log tail ----\n'
  tail -20 "$LOG" || true
  if [ -f "$RUNROOT/run/daemon.log" ]; then
    printf '  ---- daemon log tail ----\n'
    tail -10 "$RUNROOT/run/daemon.log" || true
  fi
  pkill -f "hwarod.*agentloop_root" 2>/dev/null || true
  echo "AGENTLOOP SMOKE FAILED"
  exit 1
fi

summary=$(grep '^AGENTLOOP OK pass=[0-9][0-9]* fail=0$' "$LOG" | tail -1 || true)
if [ -z "$summary" ]; then
  tail -10 "$LOG" || true
  echo "AGENTLOOP SMOKE FAILED"
  exit 1
fi
pass=$(printf '%s' "$summary" | sed 's/^AGENTLOOP OK pass=\([0-9][0-9]*\) fail=0$/\1/')

if [ -e "$RUNROOT/run/hwaro.sock" ] || pgrep -f "hwarod.*agentloop_root" >/dev/null 2>&1; then
  echo "  FAIL  daemon/socket left behind under $RUNROOT"
  pgrep -fl "hwarod.*agentloop_root" || true
  pkill -f "hwarod.*agentloop_root" 2>/dev/null || true
  echo "AGENTLOOP SMOKE FAILED"
  exit 1
fi
echo "  ok    daemon shut down, no socket/process left under $RUNROOT"
echo "AGENTLOOP SMOKE OK pass=$pass fail=0"
