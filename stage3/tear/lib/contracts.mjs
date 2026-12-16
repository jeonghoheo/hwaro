// The eight deterministic contracts of design §9 (h script added 2026-12-16), as plain functions so the tear suite
// (contract/*.tear.ts) and the node driver (run.mjs) exercise exactly the same code.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { Daemon, HWAROD, frameMd5s, runDaemonOnce } from "./daemon.mjs";

const SCRIPT = fs.readFileSync(new URL("../scenes/contract.js", import.meta.url), "utf8");
const SMALL = { width: 96, height: 72, frames: 3, fps: 24 };

export { SCRIPT, SMALL };

export async function determinism() {
  const d = await new Daemon("determinism").start();
  try {
    const a = await d.render({ script: SCRIPT, seed: 20261210, params: SMALL });
    const b = await d.render({ script: SCRIPT, seed: 20261210, params: SMALL });
    const md5 = (r) => r.frames.map((f) => f.md5).join(",");
    const errs = [];
    if (!a.ok || !b.ok) errs.push("render failed: " + JSON.stringify([a.status, b.status]));
    if (a.frames.length !== SMALL.frames) errs.push(`frame count ${a.frames.length} != ${SMALL.frames}`);
    if (md5(a) !== md5(b)) errs.push("md5 mismatch across two renders of the same script+seed");
    return {
      name: "determinism",
      ok: errs.length === 0,
      errs,
      detail: {
        frames: a.frames.length,
        md5: a.frames.map((f) => f.md5),
        bytes: a.frames.map((f) => f.bytes),
        statuses: [a.statuses, b.statuses],
      },
    };
  } finally {
    await d.cleanup();
  }
}

export async function warmCold() {
  const warm = await new Daemon("warm").start();
  let cold;
  try {
    const w1 = await warm.render({ script: SCRIPT, seed: 7, params: SMALL }); // warms up device+shaders
    const w2 = await warm.render({ script: SCRIPT, seed: 7, params: SMALL });
    cold = await new Daemon("cold").start(); // brand new process, brand new root
    const c1 = await cold.render({ script: SCRIPT, seed: 7, params: SMALL });
    const md5 = (r) => r.frames.map((f) => f.md5).join(",");
    const errs = [];
    if (!w2.ok || !c1.ok) errs.push("render failed: " + JSON.stringify([w2.status, c1.status]));
    if (md5(w2) !== md5(c1)) errs.push("warm and cold renders differ");
    return {
      name: "warm-cold",
      ok: errs.length === 0,
      errs,
      detail: {
        warm_md5: w2.frames.map((f) => f.md5),
        cold_md5: c1.frames.map((f) => f.md5),
        first_warm_md5: w1.frames.map((f) => f.md5),
        cold_root: cold.root,
        warm_root: warm.root,
      },
    };
  } finally {
    await warm.cleanup();
    if (cold) await cold.cleanup();
  }
}

export async function ordering() {
  const d = await new Daemon("ordering").start();
  try {
    const errs = [];
    const cs = await d.call({ op: "create_session", script: SCRIPT, seed: 11, params: SMALL });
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
      const running = [s1, s2].filter((j) => j.status === "running").length;
      maxRunning = Math.max(maxRunning, running);
      if (["done", "failed", "canceled"].includes(s1.status) && ["done", "failed", "canceled"].includes(s2.status)) {
        if (s1.status !== "done" || s2.status !== "done") errs.push("job did not finish done: " + s1.status + "/" + s2.status);
        if (!(s2.started_ms >= s1.finished_ms)) errs.push(`second job started_ms ${s2.started_ms} < first finished_ms ${s1.finished_ms}`);
        if (s2.frames_done !== 8 || s1.frames_done !== 8) errs.push("frames_done " + s1.frames_done + "/" + s2.frames_done);
        return {
          name: "ordering",
          ok: errs.length === 0,
          errs,
          detail: {
            firstStatus,
            maxRunning,
            j1: { status: s1.status, started: s1.started_ms, finished: s1.finished_ms },
            j2: { status: s2.status, started: s2.started_ms, finished: s2.finished_ms },
            frames: [frameMd5s(d.artifacts(j1.job_id)).length, frameMd5s(d.artifacts(j2.job_id)).length],
          },
        };
      }
      if (Date.now() > deadline) throw new Error("ordering timeout");
      await d.sleep(10);
    }
  } finally {
    await d.cleanup();
  }
}

export async function params() {
  const d = await new Daemon("params").start();
  try {
    const cases = [
      { label: "frames=3601", params: { ...SMALL, frames: 3601 } },
      { label: "fps=121", params: { ...SMALL, fps: 121 } },
      { label: "frames=3600", params: { ...SMALL, frames: 3600 } },
      { label: "fps=120", params: { ...SMALL, fps: 120 } },
    ];
    const observed = [];
    for (const c of cases) {
      const res = await d.call({ op: "create_session", script: SCRIPT, seed: 1, params: c.params });
      observed.push({ label: c.label, ok: res.ok, error: res.error, frames: res.params?.frames, fps: res.params?.fps });
    }
    const errs = [];
    // contract: out-of-range values are rejected (bad_params), not silently clamped
    const over = observed.slice(0, 2);
    for (const o of over) if (o.ok || o.error !== "bad_params") errs.push(`${o.label} was not rejected with bad_params (ok=${o.ok} error=${o.error})`);
    const edge = observed.slice(2);
    for (const o of edge) if (!o.ok) errs.push(`${o.label} should be accepted (got ${o.error})`);
    if (edge[0]?.frames !== 3600) errs.push("frames=3600 not preserved: " + edge[0]?.frames);
    if (edge[1]?.fps !== 120) errs.push("fps=120 not preserved: " + edge[1]?.fps);
    return { name: "params", ok: errs.length === 0, errs, detail: { observed, policy: "reject (bad_params)" } };
  } finally {
    await d.cleanup();
  }
}

export async function cancel() {
  const d = await new Daemon("cancel").start();
  try {
    const errs = [];
    const cs = await d.call({ op: "create_session", script: SCRIPT, seed: 3, params: SMALL });
    const long1 = await d.call({ op: "submit", session_id: cs.session_id, params: { ...SMALL, frames: 160 } });
    const queued = await d.call({ op: "submit", session_id: cs.session_id, params: { ...SMALL, frames: 4 } });
    const cQueued = await d.call({ op: "cancel", job_id: queued.job_id });
    if (cQueued.ok !== true) errs.push("cancel of queued job failed: " + JSON.stringify(cQueued));
    if (cQueued.status && cQueued.status !== "canceled") errs.push("queued job status after cancel: " + cQueued.status);
    const qAfter = (await d.call({ op: "status", job_id: queued.job_id })).job;

    // wait until long1 is actually rendering, then cancel it mid-flight
    const deadline = Date.now() + 60000;
    let running;
    for (;;) {
      running = (await d.call({ op: "status", job_id: long1.job_id })).job;
      if (running.status === "running" && running.frames_done > 0) break;
      if (["done", "failed", "canceled"].includes(running.status)) break;
      if (Date.now() > deadline) throw new Error("long job never reached running");
      await d.sleep(5);
    }
    const cRun = await d.call({ op: "cancel", job_id: long1.job_id });
    let final;
    for (;;) {
      final = (await d.call({ op: "status", job_id: long1.job_id })).job;
      if (["done", "failed", "canceled"].includes(final.status)) break;
      if (Date.now() > deadline) throw new Error("running job did not stop after cancel");
      await d.sleep(10);
    }
    if (final.status !== "canceled") errs.push("running job ended as " + final.status + " (expected canceled)");
    if (final.mp4) errs.push("canceled job kept an mp4: " + final.mp4);
    const kept = frameMd5s(d.artifacts(long1.job_id)).length;
    return {
      name: "cancel",
      ok: errs.length === 0,
      errs,
      detail: {
        queued_after_cancel: qAfter.status,
        running_at_cancel: { status: running.status, frames_done: running.frames_done, frames_total: 160 },
        running_cancel_reply: { ok: cRun.ok, status: cRun.status, phase: cRun.phase },
        final: { status: final.status, frames_done: final.frames_done, frames_total: final.params?.frames, mp4: final.mp4 },
        partial_frames_left: kept,
      },
    };
  } finally {
    await d.cleanup();
  }
}

export async function snapshot() {
  const a = await new Daemon("snapshot-src").start();
  let b;
  try {
    const src = await a.render({ script: SCRIPT, seed: 99, params: SMALL });
    const errs = [];
    const file = a.sessionFile(src.session);
    if (!fs.existsSync(file)) throw new Error("session snapshot not written: " + file);
    const snap = JSON.parse(fs.readFileSync(file, "utf8"));
    if (snap.script !== SCRIPT || snap.seed !== 99) errs.push("snapshot content drifted");
    b = await new Daemon("snapshot-dst").start();
    const loaded = await b.call({ op: "load_session", file });
    if (!loaded.ok) errs.push("load_session failed: " + JSON.stringify(loaded));
    const sub = await b.call({ op: "submit", session_id: loaded.session, params: snap.params });
    if (!sub.ok) errs.push("submit after load failed: " + JSON.stringify(sub));
    let job;
    for (;;) {
      job = (await b.call({ op: "status", job_id: sub.job_id })).job;
      if (["done", "failed", "canceled"].includes(job.status)) break;
      await b.sleep(15);
    }
    const re = frameMd5s(b.artifacts(sub.job_id));
    const md5 = (rs) => rs.map((f) => f.md5).join(",");
    if (job.status !== "done") errs.push("re-render status " + job.status);
    if (md5(re) !== md5(src.frames)) errs.push("re-render md5 differs from the source render");
    return {
      name: "snapshot",
      ok: errs.length === 0,
      errs,
      detail: {
        snapshot_bytes: fs.statSync(file).size,
        src_md5: src.frames.map((f) => f.md5),
        re_md5: re.map((f) => f.md5),
        loaded_as: loaded.session,
        cross_process: true,
      },
    };
  } finally {
    await a.cleanup();
    if (b) await b.cleanup();
  }
}

/** Design §9 (g): two daemons. A live socket and an in-use root are refused (no unlink), a dead
 *  socket/dead pid is reclaimed, and two daemons on different roots+socks render the same bytes as
 *  a serial reference. */
export async function concurrency() {
  const errs = [];
  const detail = {};
  const line = (out, re) => (out.split("\n").find((l) => re.test(l)) ?? "").trim();

  const d1 = await new Daemon("concurrency-a").start();
  const secondSock = path.join(d1.root, "run", "second.sock");
  let revived;
  let d2;
  let ref;
  try {
    // C1 — same live socket: refuse, and leave the first daemon reachable
    const second = await runDaemonOnce({ root: d1.root, sock: d1.sock });
    detail.socket_in_use = { exit: second.code, log: line(second.output, /SOCKET IN USE/) };
    if (!(typeof second.code === "number" && second.code !== 0)) errs.push("second daemon on a live socket did not exit non-zero: " + second.code);
    if (!/SOCKET IN USE/.test(second.output)) errs.push("no SOCKET IN USE in the second daemon's log: " + second.output.slice(0, 300));
    const pong = await d1.call({ op: "ping" });
    if (!pong.ok) errs.push("first daemon stopped answering ping after the refused start");
    const after = await d1.render({ script: SCRIPT, seed: 20261214, params: SMALL });
    detail.first_daemon = { ping_pid: pong.pid, render: after.status, frames: after.frames.length };
    if (!after.ok) errs.push("first daemon could not render after the refused start: " + after.status);

    // C2 — same root, different socket: root lock refuses the second daemon
    const dup = await runDaemonOnce({ root: d1.root, sock: secondSock });
    detail.root_in_use = { exit: dup.code, log: line(dup.output, /ROOT IN USE/) };
    if (!(typeof dup.code === "number" && dup.code !== 0)) errs.push("second daemon on a used root did not exit non-zero: " + dup.code);
    if (!/ROOT IN USE/.test(dup.output)) errs.push("no ROOT IN USE in the duplicate-root log: " + dup.output.slice(0, 300));

    // mcp is a client, not a daemon: it never takes the root lock (auto-spawn path must stay open)
    const mcp = spawnSync(HWAROD, ["mcp", "--root", d1.root, "--print-config"], { encoding: "utf8", timeout: 30000 });
    detail.mcp_print_config = { status: mcp.status, stdout_bytes: (mcp.stdout ?? "").length };
    if (mcp.status !== 0) errs.push("mcp --print-config failed under a locked root: status=" + mcp.status + " " + String(mcp.stderr ?? "").slice(0, 200));

    // dead pid is reclaimed: kill -9 the lock holder, then the same root must boot again
    d1.proc.kill("SIGKILL");
    d1.dead = true;
    await d1.sleep(200);
    revived = await new Daemon("concurrency-revived", { root: d1.root, sock: secondSock }).start();
    detail.root_reclaimed = { started: true, sock: revived.sock };

    // C3 — different roots + different socks, rendering at the same time
    d2 = await new Daemon("concurrency-b").start();
    const params = { ...SMALL, frames: 4 };
    const [ra, rb] = await Promise.all([
      revived.render({ script: SCRIPT, seed: 31337, params }),
      d2.render({ script: SCRIPT, seed: 31337, params }),
    ]);
    ref = await new Daemon("concurrency-ref").start();
    const serial = await ref.render({ script: SCRIPT, seed: 31337, params });
    const md5 = (r) => r.frames.map((f) => f.md5).join(",");
    detail.parallel = { a: ra.status, b: rb.status, a_md5: ra.frames.map((f) => f.md5), b_md5: rb.frames.map((f) => f.md5), serial_md5: serial.frames.map((f) => f.md5) };
    if (!ra.ok || !rb.ok) errs.push("parallel render failed: " + ra.status + "/" + rb.status);
    if (!serial.ok) errs.push("serial reference render failed: " + serial.status);
    if (ra.frames.length !== params.frames || rb.frames.length !== params.frames) errs.push("parallel frame counts " + ra.frames.length + "/" + rb.frames.length + " != " + params.frames);
    if (md5(ra) !== md5(rb)) errs.push("two parallel daemons differ for the same script+seed");
    if (md5(ra) !== md5(serial)) errs.push("parallel md5 differs from the serial reference");
    if (md5(rb) !== md5(serial)) errs.push("parallel md5 (daemon b) differs from the serial reference");
    return { name: "concurrency", ok: errs.length === 0, errs, detail };
  } finally {
    if (ref) await ref.cleanup();
    if (d2) await d2.cleanup();
    if (revived) await revived.cleanup();
    await d1.cleanup();
  }
}

/** Design §9 (h), script: PsychoScript 0.10 line:column diagnostics, script_timeout_ms limits,
 *  erasable TypeScript, and snapshot field preservation across load_session. */
export async function script() {
  const d = await new Daemon("script").start();
  const waitTerminal = async (jobId, timeoutMs = 60000) => {
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const job = (await d.call({ op: "status", job_id: jobId })).job;
      if (["done", "failed", "canceled"].includes(job.status)) return job;
      if (Date.now() > deadline) throw new Error("script contract timeout waiting for " + jobId);
      await d.sleep(10);
    }
  };
  try {
    const errs = [];
    const detail = {};
    const TS_SCRIPT = SCRIPT.replace("const W = params.width;", "const W: number = params.width;")
      .replace("const H = params.height;", "const H: number = params.height;");

    // 1. script_timeout_ms=150 infinite loop -> failed TimeoutExceeded; daemon still renders next job
    const csTimeout = await d.call({
      op: "create_session",
      script: "while (true) {}",
      seed: 1,
      params: { ...SMALL, frames: 1, script_timeout_ms: 150 },
    });
    if (!csTimeout.ok) throw new Error("create_session timeout scene: " + JSON.stringify(csTimeout));
    const subTimeout = await d.call({ op: "submit", session_id: csTimeout.session_id, params: csTimeout.params });
    if (!subTimeout.ok) throw new Error("submit timeout scene: " + JSON.stringify(subTimeout));
    const timeoutJob = await waitTerminal(subTimeout.job_id);
    const timeoutErr = timeoutJob.error || "";
    detail.timeout = { status: timeoutJob.status, error: timeoutErr };
    if (timeoutJob.status !== "failed") errs.push("timeout script status " + timeoutJob.status + " (expected failed)");
    if (!/TimeoutExceeded/.test(timeoutErr)) errs.push("timeout error missing TimeoutExceeded: " + timeoutErr);
    if (!/150/.test(timeoutErr)) errs.push("timeout error missing 150ms: " + timeoutErr);
    const alive = await d.render({ script: SCRIPT, seed: 20261216, params: SMALL });
    detail.alive = { status: alive.status, frames: alive.frames.length };
    if (!alive.ok || alive.frames.length !== SMALL.frames) errs.push("daemon did not survive timeout script: " + alive.status);

    // 2. runtime error (user line 2 throw) keeps 2: + message; parse error keeps 1: + ParseError
    const runtime = await d.render({
      script: 'const a = 1;\nthrow new Error("tear runtime boom");\n',
      seed: 1,
      params: { ...SMALL, frames: 1 },
    });
    const runtimeErr = runtime.jobJson?.error || "";
    detail.runtime_error = { status: runtime.status, error: runtimeErr };
    if (runtime.status !== "failed") errs.push("runtime error status " + runtime.status + " (expected failed)");
    if (!runtimeErr.includes("2:")) errs.push("runtime error missing 2: " + runtimeErr);
    if (!runtimeErr.includes("tear runtime boom")) errs.push("runtime error missing message: " + runtimeErr);
    const parse = await d.render({
      script: "const = ;\n",
      seed: 1,
      params: { ...SMALL, frames: 1 },
    });
    const parseErr = parse.jobJson?.error || "";
    detail.parse_error = { status: parse.status, error: parseErr };
    if (parse.status !== "failed") errs.push("parse error status " + parse.status + " (expected failed)");
    if (!parseErr.includes("1:")) errs.push("parse error missing 1: " + parseErr);
    if (!parseErr.includes("ParseError")) errs.push("parse error missing ParseError: " + parseErr);

    // 3. erasable TypeScript scene renders
    const csTs = await d.call({
      op: "create_session",
      script: TS_SCRIPT,
      seed: 7,
      typescript: true,
      params: { ...SMALL, frames: 2 },
    });
    if (!csTs.ok) throw new Error("create_session typescript scene: " + JSON.stringify(csTs));
    const subTs = await d.call({ op: "submit", session_id: csTs.session_id, params: csTs.params });
    if (!subTs.ok) throw new Error("submit typescript scene: " + JSON.stringify(subTs));
    const tsJob = await waitTerminal(subTs.job_id);
    const tsFrames = frameMd5s(d.artifacts(subTs.job_id));
    detail.typescript = { status: tsJob.status, frames: tsFrames.length, pages: tsFrames.map((f) => f.frame) };
    if (tsJob.status !== "done") errs.push("typescript scene status " + tsJob.status + " error=" + tsJob.error);
    if (tsFrames.length !== 2) errs.push("typescript scene frame count " + tsFrames.length + " (expected 2)");

    // 4. typescript + script_timeout_ms preserved in the session file; load_session + submit works
    const csSnap = await d.call({
      op: "create_session",
      script: TS_SCRIPT,
      seed: 9,
      typescript: true,
      params: { ...SMALL, frames: 2, script_timeout_ms: 5000 },
    });
    if (!csSnap.ok) throw new Error("create_session snapshot scene: " + JSON.stringify(csSnap));
    const snapFile = d.sessionFile(csSnap.session_id);
    const snap = JSON.parse(fs.readFileSync(snapFile, "utf8"));
    detail.snapshot = {
      file: snapFile,
      typescript: snap.typescript,
      script_timeout_ms: snap.params?.script_timeout_ms,
    };
    if (snap.typescript !== true) errs.push("session file typescript=" + JSON.stringify(snap.typescript) + " (expected true)");
    if (snap.params?.script_timeout_ms !== 5000) errs.push("session file script_timeout_ms=" + JSON.stringify(snap.params?.script_timeout_ms) + " (expected 5000)");
    const loaded = await d.call({ op: "load_session", file: snapFile });
    if (!loaded.ok) errs.push("load_session failed: " + JSON.stringify(loaded));
    const loadedId = loaded.session;
    const loadedFile = loadedId ? JSON.parse(fs.readFileSync(d.sessionFile(loadedId), "utf8")) : null;
    detail.loaded = {
      session: loadedId ?? null,
      typescript: loadedFile?.typescript,
      script_timeout_ms: loadedFile?.params?.script_timeout_ms,
    };
    if (loadedFile?.typescript !== true) errs.push("loaded session typescript=" + JSON.stringify(loadedFile?.typescript) + " (expected true)");
    if (loadedFile?.params?.script_timeout_ms !== 5000) errs.push("loaded session script_timeout_ms=" + JSON.stringify(loadedFile?.params?.script_timeout_ms) + " (expected 5000)");
    const subLoaded = loadedId ? await d.call({ op: "submit", session_id: loadedId, params: { ...snap.params } }) : { ok: false };
    if (!subLoaded.ok) errs.push("submit after load_session failed: " + JSON.stringify(subLoaded));
    let loadedJob = null;
    if (subLoaded.ok) {
      loadedJob = await waitTerminal(subLoaded.job_id);
      const reFrames = frameMd5s(d.artifacts(subLoaded.job_id));
      detail.resubmit = { status: loadedJob.status, frames: reFrames.length };
      if (loadedJob.status !== "done") errs.push("loaded session resubmit status " + loadedJob.status + " error=" + loadedJob.error);
      if (reFrames.length !== 2) errs.push("loaded session frame count " + reFrames.length + " (expected 2)");
    }

    // 5. script_timeout_ms=0 -> bad_params
    const bad = await d.call({
      op: "create_session",
      script: SCRIPT,
      seed: 1,
      params: { ...SMALL, frames: 1, script_timeout_ms: 0 },
    });
    detail.bad_params = { ok: bad.ok, error: bad.error, detail: bad.detail };
    if (bad.ok || bad.error !== "bad_params") errs.push("script_timeout_ms=0 not rejected with bad_params (ok=" + bad.ok + " error=" + bad.error + ")");

    return { name: "script", ok: errs.length === 0, errs, detail };
  } finally {
    await d.cleanup();
  }
}

export const CONTRACTS = { determinism, warmCold, ordering, params, cancel, snapshot, concurrency, script };
