/** Design §9 (b)+(c)+(f): same script+seed renders the same bytes, warm or cold, and a data-only
 *  snapshot re-renders the same bytes again. One local host = one real hwarod child process on its
 *  own unix socket and its own mktemp root (stage3/run/hwaro.sock is never touched). */
import { assert, choice, host, test } from "@anomaly/tear/mbt";
import fs from "node:fs";

type Act = { op: "Render"; seed: number } | { op: "Snapshot" } | { op: "Cold" };
interface App {
  d: any; // lib/daemon.mjs Daemon (JS module, so typed loosely)
  md5: string[];
  prev: string | null;
  crossProcess: string | null;
  snapshotBytes: number;
  coldMd5: string[] | null;
}
interface Snap {
  md5: readonly string[];
  crossProcess: string | null;
  snapshotBytes: number;
}
interface State {
  renders: number;
  mismatches: string[];
}

const SCENES = new URL("../scenes/contract.js", import.meta.url);
const SMALL = { width: 96, height: 72, frames: 3, fps: 24 };

export const hwaroHost = host<App, Act, Snap, Snap>({
  async open() {
    const { Daemon } = await import("../lib/daemon.mjs");
    const script = fs.readFileSync(SCENES, "utf8");
    const d = await new Daemon("tear").start();
    (globalThis as any).__script = script;
    return { d, md5: [], prev: null, crossProcess: null, snapshotBytes: 0, coldMd5: null };
  },
  async act(app, action) {
    const script = (globalThis as any).__script as string;
    if (action.op === "Render") {
      const r = await app.d.render({ script, seed: action.seed, params: SMALL });
      if (!r.ok) throw new Error("render failed: " + JSON.stringify(r.status));
      app.md5 = r.frames.map((f: any) => f.md5);
    } else if (action.op === "Snapshot") {
      const r = await app.d.render({ script, seed: 42, params: SMALL });
      const file = app.d.sessionFile(r.session);
      app.snapshotBytes = fs.statSync(file).size;
      const { Daemon } = await import("../lib/daemon.mjs");
      const b = await new Daemon("tear-snapshot").start();
      try {
        const snap = JSON.parse(fs.readFileSync(file, "utf8"));
        const loaded = await b.call({ op: "load_session", file });
        const sub = await b.call({ op: "submit", session_id: loaded.session, params: snap.params });
        let job;
        for (;;) {
          job = (await b.call({ op: "status", job_id: sub.job_id })).job;
          if (["done", "failed", "canceled"].includes(job.status)) break;
          await b.sleep(15);
        }
        const re = (await import("../lib/daemon.mjs")).frameMd5s(b.artifacts(sub.job_id));
        const want = r.frames.map((f: any) => f.md5).join(",");
        app.crossProcess = re.map((f: any) => f.md5).join(",") === want ? "same" : "different";
      } finally {
        await b.cleanup();
      }
    } else {
      const { Daemon } = await import("../lib/daemon.mjs");
      const c = await new Daemon("tear-cold").start();
      try {
        const r = await c.render({ script, seed: 7, params: SMALL });
        app.coldMd5 = r.frames.map((f: any) => f.md5);
      } finally {
        await c.cleanup();
      }
    }
    return { md5: app.md5, crossProcess: app.crossProcess, snapshotBytes: app.snapshotBytes };
  },
  observe: (app) => ({ md5: app.md5, crossProcess: app.crossProcess, snapshotBytes: app.snapshotBytes }),
  async close(app) {
    await app.d.cleanup();
  },
});

export default test<Act, State>({
  id: "hwarod-determinism",
  description: "hwarod child process: same script+seed -> same frame md5, cold process equal, snapshot re-render equal",
  maxSteps: 5,
  hosts: { hwaro: hwaroHost },
  state: () => ({ renders: 0, mismatches: [] }),
  choices: () => [choice<Act>({ op: "Render", seed: 7 }), choice<Act>({ op: "Snapshot" }), choice<Act>({ op: "Cold" })],
  act(w, action) {
    w.hosts.hwaro.send(action);
    if (action.op === "Render") w.state.renders += 1;
  },
  check(w) {
    const md5 = w.snapshots.hwaro.md5;
    if (md5.length) assert(md5.length === SMALL.frames, "frame-count", `${md5.length} != ${SMALL.frames}`);
    if (w.snapshots.hwaro.crossProcess)
      assert(w.snapshots.hwaro.crossProcess === "same", "snapshot-rerender", "snapshot re-render md5 differs");
    if (w.apps.hwaro.coldMd5 && md5.length) {
      const warm = md5.join(",");
      assert(w.apps.hwaro.coldMd5.join(",") === warm, "warm-cold", "cold process md5 differs from warm");
    }
  },
});
