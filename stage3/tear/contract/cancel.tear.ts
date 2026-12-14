/** Design §9 (e), cancel: a queued job is canceled immediately, a running job stops at a frame
 *  boundary, and the partial output (frames, mp4) of the canceled job is discarded.
 *  One local host = one real hwarod child process on its own unix socket and mktemp root. */
import { assert, choice, host, test } from "@anomaly/tear/mbt";
import fs from "node:fs";

type Act = { op: "Cancel" };
interface App {
  d: any;
  done: boolean;
  errs: string[];
  detail: Record<string, unknown>;
}
interface Snap {
  done: boolean;
  queued_after_cancel: string | null;
  running_status: string | null;
  frames_done_at_cancel: number;
  final_status: string | null;
  mp4: string | null;
  partial_frames_left: number;
  errs: readonly string[];
}

const SCENES = new URL("../scenes/contract.js", import.meta.url);
const SMALL = { width: 96, height: 72, frames: 3, fps: 24 };

export const cancelHost = host<App, Act, Snap, Snap>({
  async open() {
    const { Daemon } = await import("../lib/daemon.mjs");
    const d = await new Daemon("tear-cancel").start();
    return { d, done: false, errs: [], detail: {} };
  },
  async act(app) {
    const { frameMd5s } = await import("../lib/daemon.mjs");
    const script = fs.readFileSync(SCENES, "utf8");
    const d = app.d;
    const errs: string[] = [];
    const cs = await d.call({ op: "create_session", script, seed: 3, params: SMALL });
    if (!cs.ok) throw new Error("create_session: " + JSON.stringify(cs));
    const long1 = await d.call({ op: "submit", session_id: cs.session_id, params: { ...SMALL, frames: 160 } });
    const queued = await d.call({ op: "submit", session_id: cs.session_id, params: { ...SMALL, frames: 4 } });
    if (!long1.ok || !queued.ok) throw new Error("submit: " + JSON.stringify([long1, queued]));
    const cQueued = await d.call({ op: "cancel", job_id: queued.job_id });
    if (cQueued.ok !== true) errs.push("cancel of queued job failed: " + JSON.stringify(cQueued));
    if (cQueued.status && cQueued.status !== "canceled") errs.push("queued job status after cancel: " + cQueued.status);
    const qAfter = (await d.call({ op: "status", job_id: queued.job_id })).job;
    if (qAfter.status !== "canceled") errs.push("queued job status is " + qAfter.status + " (expected canceled)");

    const deadline = Date.now() + 60000;
    let running: any;
    for (;;) {
      running = (await d.call({ op: "status", job_id: long1.job_id })).job;
      if (running.status === "running" && running.frames_done > 0) break;
      if (["done", "failed", "canceled"].includes(running.status)) break;
      if (Date.now() > deadline) throw new Error("long job never reached running");
      await d.sleep(5);
    }
    const cRun = await d.call({ op: "cancel", job_id: long1.job_id });
    let final: any;
    for (;;) {
      final = (await d.call({ op: "status", job_id: long1.job_id })).job;
      if (["done", "failed", "canceled"].includes(final.status)) break;
      if (Date.now() > deadline) throw new Error("running job did not stop after cancel");
      await d.sleep(10);
    }
    if (final.status !== "canceled") errs.push("running job ended as " + final.status + " (expected canceled)");
    if (final.mp4) errs.push("canceled job kept an mp4: " + final.mp4);
    const kept = frameMd5s(d.artifacts(long1.job_id)).length;
    if (kept !== 0) errs.push("canceled job left " + kept + " partial frames on disk");
    if (!(final.frames_done < 160)) errs.push("running job reported frames_done=" + final.frames_done + " of 160 after cancel");
    app.errs = errs;
    app.detail = {
      queued_after_cancel: qAfter.status,
      running_at_cancel: { status: running.status, frames_done: running.frames_done, frames_total: 160 },
      running_cancel_reply: { ok: cRun.ok, status: cRun.status, phase: cRun.phase },
      final: { status: final.status, frames_done: final.frames_done, frames_total: final.params?.frames, mp4: final.mp4 ?? null },
      partial_frames_left: kept,
    };
    app.done = true;
    const { writeReport } = await import("../lib/report.mjs");
    writeReport("cancel", { contract: "e/cancel", ok: errs.length === 0, errs, detail: app.detail });
    return;
  },
  observe: (app) => {
    const det = app.detail as any;
    return {
      done: app.done,
      queued_after_cancel: det.queued_after_cancel ?? null,
      running_status: det.running_at_cancel?.status ?? null,
      frames_done_at_cancel: det.running_at_cancel?.frames_done ?? -1,
      final_status: det.final?.status ?? null,
      mp4: det.final?.mp4 ?? null,
      partial_frames_left: det.partial_frames_left ?? -1,
      errs: app.errs,
    };
  },
  async close(app) {
    await app.d.cleanup();
  },
});

export default test<Act, { steps: number }>({
  id: "hwarod-cancel",
  description: "hwarod child process: queued job canceled at once, running job stopped at a frame boundary with partial output discarded",
  maxSteps: 1,
  hosts: { hwaro: cancelHost },
  state: () => ({ steps: 0 }),
  choices: () => [choice<Act>({ op: "Cancel" })],
  act(w, action) {
    w.hosts.hwaro.send(action);
    w.state.steps += 1;
  },
  check(w) {
    const s = w.snapshots.hwaro;
    for (const e of s.errs) assert(false, "cancel", e);
    if (w.step > 0) assert(s.done, "ran", "cancel contract never reached a verdict");
  },
});
