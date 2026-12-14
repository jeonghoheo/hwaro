// Unix-socket client for hwarod (same op set as src/mcp.rs): ping, create_session, submit,
// status/result, cancel, load_session, list, shutdown. Every daemon runs in its own temp root
// and its own socket, so nothing collides with the dev daemon at stage3/run/hwaro.sock.
import net from "node:net";
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

export const HWAROD =
  process.env.HWAROD_BIN ?? fileURLToPath(new URL("../../target/release/hwarod", import.meta.url));

export function md5File(p) {
  return crypto.createHash("md5").update(fs.readFileSync(p)).digest("hex");
}

// Belt to the daemon's ordering guarantee: a canceled job's partial frames may still vanish while
// we walk the dir (or the dir itself may go away between the existence check and the readdir), so a
// vanished entry is skipped instead of throwing ENOENT. Each frame is read once and hashed from that
// same buffer, so no stat/read pair can straddle a delete.
export function frameMd5s(dir) {
  let names;
  try {
    names = fs.readdirSync(dir);
  } catch (e) {
    if (e?.code === "ENOENT") return [];
    throw e;
  }
  const out = [];
  for (const f of names.filter((n) => /^frame_\d+\.png$/.test(n)).sort()) {
    const p = path.join(dir, f);
    let buf;
    try {
      buf = fs.readFileSync(p);
    } catch (e) {
      if (e?.code === "ENOENT") continue;
      throw e;
    }
    out.push({ frame: f, md5: crypto.createHash("md5").update(buf).digest("hex"), bytes: buf.length });
  }
  return out;
}

// A second hwarod process on a root/sock the caller picks, run until it exits (used by the
// concurrency contract to observe a refusal): { code, signal, output } where output merges stdout
// and stderr, so the "SOCKET IN USE" / "ROOT IN USE" line is in it.
export async function runDaemonOnce({ root, sock, timeoutMs = 30000 }) {
  const proc = spawn(HWAROD, ["daemon", "--root", root, "--sock", sock], { stdio: ["ignore", "pipe", "pipe"] });
  let output = "";
  proc.stdout.on("data", (d) => (output += d.toString()));
  proc.stderr.on("data", (d) => (output += d.toString()));
  const code = await new Promise((resolve) => {
    const timer = setTimeout(() => {
      proc.kill("SIGKILL");
      resolve("timeout");
    }, timeoutMs);
    proc.once("exit", (c, s) => {
      clearTimeout(timer);
      resolve(s ?? c);
    });
  });
  return { code, output };
}

export class Daemon {
  constructor(label, opts = {}) {
    this.label = label ?? "hwaro";
    this.root = opts.root ?? fs.mkdtempSync(path.join(os.tmpdir(), "hwaro-tear-"));
    this.sock = opts.sock ?? path.join(this.root, "hwaro.sock");
    this.proc = null;
    this.conn = null;
    this.buf = "";
    this.pending = [];
    this.stderr = "";
    // set when the caller kills this process itself (the concurrency contract revokes a lock holder)
    this.dead = false;
  }

  async start() {
    this.proc = spawn(HWAROD, ["daemon", "--root", this.root, "--sock", this.sock], {
      stdio: ["ignore", "pipe", "pipe"],
    });
    this.proc.stdout.on("data", () => {});
    this.proc.stderr.on("data", (d) => (this.stderr += d.toString()));
    const deadline = Date.now() + 20000;
    for (;;) {
      if (Date.now() > deadline) throw new Error(`${this.label}: daemon did not listen on ${this.sock} (stderr: ${this.stderr.slice(0, 400)})`);
      try {
        await this.connect();
        const pong = await this.call({ op: "ping" });
        if (pong.ok) return this;
      } catch {
        /* not up yet */
      }
      await new Promise((r) => setTimeout(r, 50));
    }
  }

  connect() {
    if (this.conn) return Promise.resolve(this.conn);
    return new Promise((resolve, reject) => {
      const c = net.connect(this.sock);
      c.once("error", reject);
      c.once("connect", () => {
        this.conn = c;
        c.on("data", (d) => this.onData(d));
        c.on("error", () => {});
        resolve(c);
      });
    });
  }

  onData(d) {
    this.buf += d.toString();
    let i;
    while ((i = this.buf.indexOf("\n")) >= 0) {
      const line = this.buf.slice(0, i);
      this.buf = this.buf.slice(i + 1);
      const p = this.pending.shift();
      if (p) {
        try {
          p.resolve(JSON.parse(line));
        } catch (e) {
          p.reject(new Error("bad json from daemon: " + line));
        }
      }
    }
  }

  async call(req) {
    await this.connect();
    return new Promise((resolve, reject) => {
      this.pending.push({ resolve, reject });
      this.conn.write(JSON.stringify(req) + "\n");
    });
  }

  artifacts(jobId) {
    return path.join(this.root, "artifacts", jobId);
  }

  sessionFile(sid) {
    return path.join(this.root, "sessions", sid + ".json");
  }

  async sleep(ms) {
    await new Promise((r) => setTimeout(r, ms));
  }

  // create_session -> submit -> poll to a terminal status. Returns the whole trace.
  async render({ script, seed, params, wait = true, pollMs = 15, timeoutMs = 120000 }) {
    const cs = await this.call({ op: "create_session", script, seed, params });
    if (!cs.ok) return { ok: false, stage: "create_session", res: cs };
    const sub = await this.call({ op: "submit", session_id: cs.session_id, params });
    if (!sub.ok) return { ok: false, stage: "submit", res: sub };
    const seen = [sub.job?.status ?? "queued"];
    if (!wait) return { ok: true, session: cs.session_id, job: sub.job_id, statuses: seen, jobJson: sub.job };
    const deadline = Date.now() + timeoutMs;
    let last;
    for (;;) {
      last = await this.call({ op: "status", job_id: sub.job_id });
      const st = last.job?.status;
      if (st !== seen[seen.length - 1]) seen.push(st);
      if (st === "done" || st === "failed" || st === "canceled") break;
      if (Date.now() > deadline) throw new Error("job timeout " + sub.job_id + " status=" + st);
      await this.sleep(pollMs);
    }
    const dir = this.artifacts(sub.job_id);
    return {
      ok: last.job?.status === "done",
      session: cs.session_id,
      job: sub.job_id,
      status: last.job?.status,
      statuses: seen,
      frames: frameMd5s(dir),
      framesDone: last.job?.frames_done,
      jobJson: last.job,
      dir,
    };
  }

  async stop() {
    try {
      if (this.conn && !this.dead) await this.call({ op: "shutdown" });
    } catch {
      /* ignore */
    }
    try {
      this.conn?.destroy();
    } catch {}
    if (this.proc && !this.proc.killed) this.proc.kill("SIGKILL");
    await new Promise((r) => setTimeout(r, 50));
  }

  async cleanup() {
    await this.stop();
    try {
      fs.rmSync(this.root, { recursive: true, force: true });
    } catch {}
  }
}
