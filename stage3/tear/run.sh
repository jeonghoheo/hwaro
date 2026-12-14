#!/usr/bin/env bash
# Deterministic contract suite for hwarod (design §9). Drives real hwarod child processes over a
# unix socket, each in its own mktemp root — the dev daemon at stage3/run/hwaro.sock is never touched.
#   bash run.sh          -> tear MBT path: all six contracts (contract/*.tear.ts), verdict last
#   bash run.sh --node   -> the same six contracts through the plain node driver (run.mjs)
# Four tear files cover six contracts: determinism.tear.ts = b (determinism) + c (warm/cold) + f
# (snapshot), ordering.tear.ts = a (job contract + ordering), params.tear.ts = d (bad_params),
# cancel.tear.ts = e (cancel).
set -uo pipefail
cd "$(dirname "$0")"
BIN="${HWAROD_BIN:-../target/release/hwarod}"
export HWAROD_BIN="$(cd "$(dirname "$BIN")" && pwd)/$(basename "$BIN")"
if [ ! -x "$HWAROD_BIN" ]; then echo "missing binary: $HWAROD_BIN (cargo build --release)" >&2; exit 1; fi

if [ "${1:-}" = "--node" ]; then exec node run.mjs; fi

# Trials per test file: RUNS (alias TEAR_RUNS) repeats each contract N times; default 1 keeps the
# default path's cost unchanged.   RUNS=2 bash run.sh
RUNS="${RUNS:-${TEAR_RUNS:-1}}"
mkdir -p run
rm -f run/ordering.json run/params.json run/cancel.json
node_modules/.bin/tear test contract/*.tear.ts --fixed --runs "$RUNS" 2>&1 | tee run/tear.log
rc=${PIPESTATUS[0]}
files=$(ls contract/*.tear.ts | wc -l | tr -d ' ')
passes=$(grep -c '^PASS test ' run/tear.log 2>/dev/null || true)
passes=${passes:-0}

echo
echo "-- contract evidence (tear/run/*.json)"
python3 - run <<'PY'
import glob, json, os, sys
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.json"))):
    d = json.load(open(p))
    print("   %-12s ok=%s %s" % (d.get("contract", os.path.basename(p)), d.get("ok"), json.dumps(d.get("detail"))))
PY

if [ "$rc" -eq 0 ] && [ "$passes" -eq "$files" ]; then
  echo "   tear: $passes/$files test files passed (runs=$RUNS)"
  echo "TEAR CONTRACT OK (6)"
  exit 0
fi
echo "   tear: $passes/$files test files passed, tear exit=$rc (see run/tear.log)"
echo "TEAR CONTRACT FAILED ($passes/$files)"
exit 1