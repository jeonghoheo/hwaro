/** Design §9 (h), script: PsychoScript 0.10 line:column diagnostics (runtime + parse),
 *  script_timeout_ms TimeoutExceeded with daemon survival, erasable TypeScript render, snapshot
 *  typescript/script_timeout_ms preservation across load_session, script_timeout_ms=0 bad_params.
 *  The logic lives in lib/contracts.mjs script() so the tear wrapper and node driver share it. */
import { assert, choice, host, test } from "@anomaly/tear/mbt";

type Act = { op: "Script" };
interface App {
  done: boolean;
  res: any;
  errs: string[];
}
interface Snap {
  done: boolean;
  script_status: string | null;
  errs: readonly string[];
}

export const scriptHost = host<App, Act, Snap, Snap>({
  async open() {
    return { done: false, res: null, errs: [] };
  },
  async act(app) {
    const { script } = await import("../lib/contracts.mjs");
    const r = await script();
    app.res = r;
    app.errs = r.errs;
    app.done = true;
    const { writeReport } = await import("../lib/report.mjs");
    writeReport("script", { contract: "h/script", ok: r.ok, errs: r.errs, detail: r.detail });
    return;
  },
  observe: (app) => ({
    done: app.done,
    script_status: app.res?.detail?.timeout?.status ?? null,
    errs: app.errs,
  }),
  async close() {},
});

export default test<Act, { steps: number }>({
  id: "hwarod-script",
  description: "hwarod child process: line:column diagnostics, script_timeout_ms TimeoutExceeded + daemon survival, typescript render, snapshot fields, bad_params",
  maxSteps: 1,
  hosts: { hwaro: scriptHost },
  state: () => ({ steps: 0 }),
  choices: () => [choice<Act>({ op: "Script" })],
  act(w, action) {
    w.hosts.hwaro.send(action);
    w.state.steps += 1;
  },
  check(w) {
    const s = w.snapshots.hwaro;
    for (const e of s.errs) assert(false, "script", e);
    if (w.step > 0) assert(s.done, "ran", "script contract never reached a verdict");
  },
});
