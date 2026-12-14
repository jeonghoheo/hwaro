// Node driver for the same contracts the tear suite runs (contract/*.tear.ts).
// Usage: node run.mjs [name ...]   (no args = all seven)
import { CONTRACTS } from "./lib/contracts.mjs";

const only = process.argv.slice(2);
const names = only.length ? only : Object.keys(CONTRACTS);
let failed = 0;
for (const name of names) {
  const fn = CONTRACTS[name];
  if (!fn) {
    console.log(JSON.stringify({ contract: name, ok: false, errs: ["unknown contract"] }));
    failed++;
    continue;
  }
  const t0 = Date.now();
  try {
    const r = await fn();
    if (!r.ok) failed++;
    console.log(JSON.stringify({ contract: name, ok: r.ok, ms: Date.now() - t0, errs: r.errs, detail: r.detail }));
  } catch (e) {
    failed++;
    console.log(JSON.stringify({ contract: name, ok: false, ms: Date.now() - t0, errs: [String(e && e.message || e)] }));
  }
}
console.log(failed === 0 ? `TEAR CONTRACT OK (${names.length})` : `TEAR CONTRACT FAILED (${failed}/${names.length})`);
process.exit(failed === 0 ? 0 : 1);
