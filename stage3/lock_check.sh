#!/usr/bin/env bash
# stage3 scene lock gate (S4) — wrapper around scene_lock.py verify.
# It only runs the Python stdlib verifier and propagates its exit code (0 = LOCK OK, non-zero = refuse).
# No render call: this script never starts hwarod, never sends a render request, writes no files.
# Usage: lock_check.sh [--record PATH] [--glb PATH] [--scene PATH]
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$ROOT/tools/scene_lock.py" verify "$@"
