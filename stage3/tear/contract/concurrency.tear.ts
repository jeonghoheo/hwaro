/** Design §9 (g), concurrency: a second daemon must not steal a live socket or a root in use
 *  (SOCKET IN USE / ROOT IN USE, non-zero exit, no unlink), a dead socket/dead pid is reclaimed,
 *  and two daemons on different roots+socks render the same bytes as a serial reference.
 *  The whole scenario lives in lib/contracts.mjs so this file and run.mjs run the same code. */
import { assert, choice, host, test } from "@anomaly/tear/mbt";

type Act = { op: "TwoDaemons" };
interface App {
  done: boolean;
  result: any;
}
interface Snap {
  done: boolean;
  socket_in_use_exit: number | null;
  socket_in_use_log: string | null;
  root_in_use_exit: number | null;
  root_in_use_log: string | null;
  root_reclaimed: boolean;
  parallel_status: readonly string[] | null;
  md5: readonly string[] | null;
  serial_md5: readonly string[] | null;
  errs: readonly string[];
}

export const concurrencyHost = host<App, Act, Snap, Snap>({
  async open() {
    return { done: false, result: null };
  },
  async act(app) {
    const { concurrency } = await import("../lib/contracts.mjs");
    const r = await concurrency();
    app.result = r;
    app.done = true;
    const { writeReport } = await import("../lib/report.mjs");
    writeReport("concurrency", { contract: "g/concurrency", ok: r.ok, errs: r.errs, detail: r.detail });
  },
  observe: (app) => {
    const d = app.result?.detail ?? {};
    return {
      done: app.done,
      socket_in_use_exit: d.socket_in_use?.exit ?? null,
      socket_in_use_log: d.socket_in_use?.log || null,
      root_in_use_exit: d.root_in_use?.exit ?? null,
      root_in_use_log: d.root_in_use?.log || null,
      root_reclaimed: d.root_reclaimed?.started === true,
      parallel_status: d.parallel ? [d.parallel.a, d.parallel.b] : null,
      md5: d.parallel?.a_md5 ?? null,
      serial_md5: d.parallel?.serial_md5 ?? null,
      errs: app.result?.errs ?? [],
    };
  },
  async close() {},
});

export default test<Act, { steps: number }>({
  id: "hwarod-concurrency",
  description: "hwarod: live socket and used root refused (SOCKET IN USE / ROOT IN USE, no unlink), dead pid reclaimed, two daemons on separate roots+socks match a serial reference render",
  maxSteps: 1,
  hosts: { hwaro: concurrencyHost },
  state: () => ({ steps: 0 }),
  choices: () => [choice<Act>({ op: "TwoDaemons" })],
  act(w, action) {
    w.hosts.hwaro.send(action);
    w.state.steps += 1;
  },
  check(w) {
    const s = w.snapshots.hwaro;
    for (const e of s.errs) assert(false, "concurrency", e);
    if (w.step > 0) assert(s.done, "ran", "concurrency contract never reached a verdict");
  },
});
