/** Design §9 (a), job contract + ordering: two submits on one session stay queued in submit order,
 *  exactly one renders at a time, and the second starts only after the first has finished.
 *  One local host = one real hwarod child process on its own unix socket and mktemp root. */
import { assert, choice, host, test } from "@anomaly/tear/mbt";
import fs from "node:fs";

type Act = { op: "Order" };
interface App {
  d: any; // lib/daemon.mjs Daemon (JS module, so typed loosely)
  done: boolean;
  errs: string[];
  detail: Record<string, unknown>;
}
interface Snap {
  done: boolean;
  maxRunning: number;
  statuses: readonly string[];
  frames: readonly number[];
  errs: readonly string[];
}

const SCENES = new URL("../scenes/contract.js", import.meta.url);
const SMALL = { width: 96, height: 72, frames: 3, fps: 24 };

export const orderingHost = host<App, Act, Snap, Snap>({
  async open() {
    const { Daemon } = await import("../lib/daemon.mjs");
    const d = await new Daemon("tear-ordering").start();
    return { d, done: false, errs: [], detail: {} };
  },
  async act(app) {
    const { frameMd5s } = await import("../lib/daemon.mjs");
    const script = fs.readFileSync(SCENES, "utf8");
    const errs: string[] = [];
    const d = app.d;
    const cs = await d.call({ op: "create_session", script, seed: 11, params: SMALL });
    if (!cs.ok) throw new Error("create_session: " + JSON.stringify(cs));
    const j1 = await d.call({ op: "submit", session_id: cs.session_id, params: { ...SMALL, frames: 8 } });
    const j2 = await d.call({ op: "submit", session_id: cs.session_id, params: { ...SMALL, frames: 8 } });
    if (!j1.ok || !j2.ok) throw new Error("submit: " + JSON.stringify([j1, j2]));
    const firstStatus = [j1.job.status, j2.job.status];
    if (j1.queue_depth !== 0) errs.push("first submit queue_depth=" + j1.queue_depth);
    if (j2.queue_depth !== 1) errs.push("second submit queue_depth=" + j2.queue_depth + " (concurrent=1 expected)");
    let maxRunning = 0;
    const deadline = Date.now() + 120000;
    for (;;) {
      const s1 = (await d.call({ op: "status", job_id: j1.job_id })).job;
      const s2 = (await d.call({ op: "status", job_id: j2.job_id })).job;
      const running = [s1, s2].filter((j: any) => j.status === "running").length;
      maxRunning = Math.max(maxRunning, running);
      if (["done", "failed", "canceled"].includes(s1.status) && ["done", "failed", "canceled"].includes(s2.status)) {
        if (s1.status !== "done" || s2.status !== "done") errs.push("job did not finish done: " + s1.status + "/" + s2.status);
        if (!(s2.started_ms >= s1.finished_ms)) errs.push(`second job started_ms ${s2.started_ms} < first finished_ms ${s1.finished_ms}`);
        if (s2.frames_done !== 8 || s1.frames_done !== 8) errs.push("frames_done " + s1.frames_done + "/" + s2.frames_done);
        if (maxRunning !== 1) errs.push("never exactly one job running (maxRunning=" + maxRunning + ")");
        app.errs = errs;
        app.detail = {
          firstStatus,
          maxRunning,
          j1: { status: s1.status, started: s1.started_ms, finished: s1.finished_ms },
          j2: { status: s2.status, started: s2.started_ms, finished: s2.finished_ms },
          frames: [frameMd5s(d.artifacts(j1.job_id)).length, frameMd5s(d.artifacts(j2.job_id)).length],
        };
        app.done = true;
        const { writeReport } = await import("../lib/report.mjs");
        writeReport("ordering", { contract: "a/ordering", ok: errs.length === 0, errs, detail: app.detail });
        return;
      }
      if (Date.now() > deadline) throw new Error("ordering timeout");
      await d.sleep(10);
    }
  },
  observe: (app) => ({
    done: app.done,
    maxRunning: (app.detail.maxRunning as number) ?? 0,
    statuses: (app.detail.firstStatus as string[]) ?? [],
    frames: (app.detail.frames as number[]) ?? [],
    errs: app.errs,
  }),
  async close(app) {
    await app.d.cleanup();
  },
});

export default test<Act, { steps: number }>({
  id: "hwarod-ordering",
  description: "hwarod child process: concurrent=1, second submit queued (queue_depth=1) and started after the first finished",
  maxSteps: 1,
  hosts: { hwaro: orderingHost },
  state: () => ({ steps: 0 }),
  choices: () => [choice<Act>({ op: "Order" })],
  act(w, action) {
    w.hosts.hwaro.send(action);
    w.state.steps += 1;
  },
  check(w) {
    const s = w.snapshots.hwaro;
    for (const e of s.errs) assert(false, "job-contract", e);
    if (w.step > 0) assert(s.done, "ran", "ordering contract never reached a verdict");
  },
});
