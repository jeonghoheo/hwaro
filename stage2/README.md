# Stage 2 — warm daemon (hwarod)

Scope: `/Users/heojeongho/Desktop/My/hwaro/stage2` only. Stage 0/1, `docs/`, `AGENTS.md` untouched.

## What it is

`hwarod daemon` keeps one Metal device/adapter/pipeline alive for its whole lifetime (the Stage 1
structure, wrapped in a daemon) and takes jobs over a unix socket with a JSON-line protocol.
Sessions are data-only snapshots (`{id, script, seed, params}`) per design §4: no live Psychoscript
tokens, so a session can be replayed after a crash.

## Build / run

```bash
cd stage2
cargo build --release --bins --examples      # hwarod + examples/smoke_client
./target/release/hwarod daemon --root "$PWD"  # socket: stage2/run/hwaro.sock
bash smoke.sh                                 # full proof, see below
```

## Protocol (one JSON object per line, one response line)

| op | request | response |
|---|---|---|
| create_session | `{op, script | script_path, seed, params?}` | `{ok, session_id, session_file, seed, params}` |
| submit | `{op, session_id, params?}` | `{ok, job_id, job, queue_depth}` / `{ok:false, error:"texture_budget_exceeded", need_bytes, live_bytes, cap_bytes}` |
| status | `{op, job_id}` | `{ok, job}` |
| result | `{op, job_id}` | `{ok, job}` (job.mp4, mp4_bytes, result_json …) |
| list | `{op}` | `{ok, sessions, jobs, live_texture_bytes, texture_cap_bytes, artifacts_dir}` |
| shutdown | `{op}` | `{ok, shutdown:true}` then exit |
| ping | `{op}` | `{ok, daemon_pid, uptime_ms}` |

`params` = `{width, height, frames, fps}` (defaults 640×480, 120 frames, 24 fps).

## Resource arbitration

- **max_concurrent_renders = 1**: one render thread drains an mpsc queue; a second submit only
  enqueues. `RENDER START`/`RENDER END` lines in the daemon log never interleave.
- **texture cap = 64 MiB total** (`store::TEXTURE_CAP_BYTES`): estimated as
  `w*h*4 (texture) + padded(w*4)*h (readback)`, summed over every queued/running job. A job that
  would exceed it is rejected at submit with `texture_budget_exceeded` and the numbers that failed.

## State on disk

| path | content |
|---|---|
| `sessions/<id>.json` | data-only session snapshot (script text + seed + params) |
| `state/jobs.json` | job records, rewritten atomically on every transition and every rendered frame |
| `artifacts/<job>/` | `frame_%04d.png` sequence, `anim.mp4`, `result.json` |
| `run/hwaro.sock`, `run/daemon.log` | socket + daemon log |

On startup the daemon reloads sessions and jobs; anything left `queued`/`running` is requeued and
logged as `RECOVER job=<id> was=<status> now=queued` — so a `kill -9` mid-render loses the partial
frames but not the session, the job or its identity.

## smoke.sh proves

1. 3 roundtrips: create_session → submit → status → result, each returning an MP4 path + JSON.
2. Serialization: two jobs submitted back to back, log evidence that A started and ended before B started.
3. Crash recovery: `kill -9` while a 240-frame job runs → restart → `RECOVER` line → same job completes.
4. Texture cap: a 4096×4096 submit is rejected with `texture_budget_exceeded`.
5. Artifacts: every job has a non-empty `anim.mp4` under `artifacts/<job>/`.

## MCP surface (`hwarod mcp`) — design §10

`hwarod mcp` is an MCP server on the **stdio transport**: JSON-RPC 2.0, one JSON object per line,
stdin in / stdout out. It is a **thin proxy** — every tool call is forwarded to the warm daemon over
`run/hwaro.sock`, so no rendering logic lives here. If nothing is listening (cold start, stale
socket after a crash) it spawns `hwarod daemon --root <root>`, waits for the socket and retries; the
daemon stays warm afterwards.

| tool | input | result |
|---|---|---|
| `hwaro_render` | `{script, seed?, frames?, fps?}` | `{job, session, session_file, status:"queued", frames, fps, queue_depth}` |
| `hwaro_status` | `{job}` | `{status, frames_done, frames_total, progress_pct, elapsed_ms, error}` |
| `hwaro_result` | `{job}` | `{status, mp4, mp4_exists, mp4_bytes, frames, fps, render_ms, encode_ms, wall_ms, artifacts_dir, result_json}` |
| `hwaro_snapshot` | `{session}` | `{snapshot_file, exists, bytes, fingerprint, seed, params}` |

Every result also carries `rpc_ms` (this call) and `daemon` (`pid`, `auto_spawned`, `spawn_ms`,
`calls`) — that is the material for a Rune result card (§10): status, MP4 path, frame count, bytes,
wall time. Failures come back as MCP `isError: true` results with the daemon's message; JSON-RPC
errors are reserved for protocol faults (`-32700` parse, `-32601` method, `-32602` params).

Methods: `initialize` (echoes the client's `protocolVersion`, advertises `capabilities.tools`) →
`notifications/initialized` → `tools/list` → `tools/call`; `ping` answers `{}`.

### Register in OpenCode (documentation only — not run by this stage)

```bash
opencode mcp add hwaro -- /Users/heojeongho/Desktop/My/hwaro/stage2/target/release/hwarod mcp
```

`opencode mcp list` should then show `hwaro` connected. `opencode.jsonc` is never touched by the
agent (§6); the line above is the whole registration.

### mcp_smoke.sh proves

1. Cold start: 0 daemons and no socket → `hwarod mcp` auto-spawns the daemon (`daemon_auto_spawned=true`).
2. `initialize` advertises protocolVersion + `capabilities.tools`; `notifications/initialized` accepted.
3. `tools/list` carries exactly 4 tools. 4. `hwaro_render` → `hwaro_status` (poll) → `hwaro_result`
   (MP4 path verified on disk + frames + bytes + wall time). 5. `hwaro_snapshot` returns an existing
   data-only session file.