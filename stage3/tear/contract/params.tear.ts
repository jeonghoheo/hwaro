/** Design §9 (d), bad_params: out-of-range frames/fps are rejected with error=bad_params, never
 *  silently clamped — and the boundary values 3600 / 120 are accepted and preserved.
 *  One local host = one real hwarod child process on its own unix socket and mktemp root. */
import { assert, choice, host, test } from "@anomaly/tear/mbt";
import fs from "node:fs";

type Act = { op: "Params" };
interface App {
  d: any;
  done: boolean;
  errs: string[];
  observed: Array<{ label: string; ok: boolean; error: string | null; frames: number | null; fps: number | null }>;
}
interface Snap {
  done: boolean;
  rejected: readonly string[];
  accepted: readonly string[];
  errs: readonly string[];
}

const SCENES = new URL("../scenes/contract.js", import.meta.url);
const SMALL = { width: 96, height: 72, frames: 3, fps: 24 };

export const paramsHost = host<App, Act, Snap, Snap>({
  async open() {
    const { Daemon } = await import("../lib/daemon.mjs");
    const d = await new Daemon("tear-params").start();
    return { d, done: false, errs: [], observed: [] };
  },
  async act(app) {
    const script = fs.readFileSync(SCENES, "utf8");
    const d = app.d;
    const cases = [
      { label: "frames=3601", params: { ...SMALL, frames: 3601 } },
      { label: "fps=121", params: { ...SMALL, fps: 121 } },
      { label: "frames=3600", params: { ...SMALL, frames: 3600 } },
      { label: "fps=120", params: { ...SMALL, fps: 120 } },
    ];
    const observed: App["observed"] = [];
    for (const c of cases) {
      const res = await d.call({ op: "create_session", script, seed: 1, params: c.params });
      observed.push({ label: c.label, ok: !!res.ok, error: res.error ?? null, frames: res.params?.frames ?? null, fps: res.params?.fps ?? null });
    }
    const errs: string[] = [];
    const over = observed.slice(0, 2);
    for (const o of over) if (o.ok || o.error !== "bad_params") errs.push(`${o.label} was not rejected with bad_params (ok=${o.ok} error=${o.error})`);
    const edge = observed.slice(2);
    for (const o of edge) if (!o.ok) errs.push(`${o.label} should be accepted (got ${o.error})`);
    if (edge[0]?.frames !== 3600) errs.push("frames=3600 not preserved: " + edge[0]?.frames);
    if (edge[1]?.fps !== 120) errs.push("fps=120 not preserved: " + edge[1]?.fps);
    app.errs = errs;
    app.observed = observed;
    app.done = true;
    const { writeReport } = await import("../lib/report.mjs");
    writeReport("params", { contract: "d/params", ok: errs.length === 0, errs, detail: { observed, policy: "reject (bad_params)" } });
    return;
  },
  observe: (app) => ({
    done: app.done,
    rejected: app.observed.filter((o) => !o.ok).map((o) => o.label + ":" + o.error),
    accepted: app.observed.filter((o) => o.ok).map((o) => o.label),
    errs: app.errs,
  }),
  async close(app) {
    await app.d.cleanup();
  },
});

export default test<Act, { steps: number }>({
  id: "hwarod-params",
  description: "hwarod child process: frames=3601 and fps=121 rejected with bad_params; 3600 and 120 accepted unchanged",
  maxSteps: 1,
  hosts: { hwaro: paramsHost },
  state: () => ({ steps: 0 }),
  choices: () => [choice<Act>({ op: "Params" })],
  act(w, action) {
    w.hosts.hwaro.send(action);
    w.state.steps += 1;
  },
  check(w) {
    const s = w.snapshots.hwaro;
    for (const e of s.errs) assert(false, "bad-params", e);
    if (w.step > 0) assert(s.done, "ran", "params contract never reached a verdict");
  },
});
