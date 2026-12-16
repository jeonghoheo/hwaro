#!/usr/bin/env bash
# Deterministic contract suite for hwarod (design §9). Drives real hwarod child processes over a
# unix socket, each in its own mktemp root — the dev daemon at stage3/run/hwaro.sock is never touched.
#   bash run.sh          -> tear MBT path: all eight contracts (contract/*.tear.ts), verdict last
#   bash run.sh --node   -> the same eight contracts through the plain node driver (run.mjs)
# Six tear files cover eight contracts: determinism.tear.ts = b (determinism) + c (warm/cold) + f
# (snapshot), ordering.tear.ts = a (job contract + ordering), params.tear.ts = d (bad_params),
# cancel.tear.ts = e (cancel), concurrency.tear.ts = g (live socket / used root refused, 2 daemons),
# script.tear.ts = h (PsychoScript line:column, script_timeout_ms, typescript, snapshot fields).
# The verdict counts contracts (8), not test files (6) — the names come from lib/contracts.mjs.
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
rm -f run/ordering.json run/params.json run/cancel.json run/concurrency.json run/script.json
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

contracts=$(node --input-type=module -e 'import("./lib/contracts.mjs").then((m) => console.log(Object.keys(m.CONTRACTS).length))' 2>/dev/null || echo 0)
if [ "$rc" -eq 0 ] && [ "$passes" -eq "$files" ] && [ "$contracts" -gt 0 ]; then
  echo "   tear: $passes/$files test files passed, $contracts contracts (runs=$RUNS)"
  echo "TEAR CONTRACT OK ($contracts)"
  exit 0
fi
echo "   tear: $passes/$files test files passed, tear exit=$rc (see run/tear.log)"
echo "TEAR CONTRACT FAILED ($passes/$files)"
exit 1