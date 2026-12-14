# baku 아키텍처 역설계 — "에이전트 구동형 렌더 데몬" 패턴 추출

> 대상: https://github.com/anomalyco/baku — 로컬 클론 `/tmp/baku-src` (depth 1)
> 선행 문서: `baku-repo-analysis.md` (1차 표면 분석). 이 문서는 그 아래 구현 층을 판다.
> 목적: wgpu(WebGPU의 Rust 구현) 엔진으로 "headless TypeGPU 데몬"을 만들 때 **그대로 베낄 수 있는 구조**와 **베끼면 안 되는 것(라이선스)** 을 분리한다.
> 모든 주장 뒤의 `파일:줄`은 로컬 클론에서 직접 확인한 위치다. 확인 못 한 것은 "미확인"으로 적었다.

---

## 0. 한 장 요약

baku는 **렌더러를 라이브러리로 바꾼 뒤, 그 위에 4층을 얹은 구조**다.

```
[에이전트(LLM)]
   │  (1) MCP stdio JSON-RPC      crates/ba-mcp/src/lib.rs:1-3
   │  (2) Unix 소켓 + 길이prefix JSON   crates/ba-protocol/src/framing.rs:1-9
   ▼
ba CLI ──► ba-supervisor (세션·수명주기·복구·VRAM 중재)   crates/ba-supervisor/src/session.rs
                │  spawn + "READY <socket>" 한 줄 핸드셰이크   crates/ba-daemon/src/lib.rs:295
                ▼
          ba-daemon 프로세스 (액터 1스레드 = 엔진 소유자, 커넥션당 1스레드)
                │  C ABI 61개 함수   crates/blender-sys/src/lib.rs:118-288
                ▼
          libbaku.dylib / .so  == 패치된 Blender 5.3 (headless GHOST)
                │  patches/blender-5.3-ba-lib.patch (18,853행)
```

핵심 통찰 3개:

1. **"엔진은 스레드 하나가 독점한다"를 프로세스 경계로 강제했다.** 데몬 `lib.rs:282`에 "MAIN THREAD: single-init rule. Every later Blender call happens on this thread." 주석이 있고, 커넥션 스레드는 `Sender<ActorMsg>`로 **요청만 던진다**(`server.rs:4`, `actor.rs:386,413`). wgpu의 `Device`/`Queue` 소유권 문제를 정확히 같은 방식으로 풀 수 있다.
2. **커맨드 스펙 레지스트리 하나가 4개 표면을 동시에 만든다** — 소켓 프로토콜, CLI, MCP 툴, 그리고 샌드박스 JS의 `ba.*` 객체(`ba-commands/src/handlers/script.rs:2055`: "The `ba` global: `ba.<category>.<command>(params)` for every callable command"). 표면을 늘려도 스키마를 다시 안 쓴다.
3. **"스냅샷 = 완전한 상태 파일 + 데이터블록 해시"** 이므로 롤백이 특수 기능이 아니라 그냥 파일 열기다(`ba-commands/src/handlers/snapshot.rs:1-8`). 크래시 복구도 이걸 재사용한다(`ba-supervisor/src/session.rs:1461-1480`).

---

## ① 데몬 수명주기 (웜업 · 세션 · 셧다운 · 재시작)

### 1.1 부팅 = 단계 로그가 붙은 순서 있는 절차

```rust
// crates/ba-daemon/src/lib.rs:276-295 (요약)
let scratch = OwnedDir::create(&scratch)?;            // 세션 스크래치, Blender보다 먼저
boot::enter(Stage::Blender);                          // ← 단계 표식
let engine = BlenderEngine::init_default(opts.gpu)?;  // libbaku 초기화
boot::enter(Stage::Devices);  let started = actor::start(&engine, &opts);
boot::enter(Stage::Socket);   let (listener, identity) = bind_socket(&socket_path)?;
println!("READY {}", socket_path.display());          // ← 부모에게 보내는 유일한 성공 신호
```

- 단계 enum: `crates/ba-supervisor/src/boot.rs:26-46` (`Setup` → `Blender` → `Devices` → `Socket`). 단계 이름은 로그에 남아 **"어디서 죽었는지"를 사람이 읽을 수 있게** 한다(`boot.rs:54-67`).
- `ba-daemon`의 CLI 자체가 수명주기 옵션 표다: `--socket`, `--session`, `--token`, `--gpu/--no-gpu`, `--idle-shutdown SECS`, `--no-idle`, `--max-jobs`, `--log-level` (`crates/ba-daemon/src/main.rs:19-42`).

### 1.2 웜업: "VRAM은 게으르게, 커널은 미리"

- GPU 모듈은 **lazy init** — 주석 그대로 "Initialised lazily: no VRAM is held while idle"(`crates/ba-daemon/src/main.rs:5-6`). 프로세스가 떠 있어도 놀면 VRAM 0.
- 반대로 **Cycles 커널은 백그라운드 스레드로 미리 컴파일**한다. 패치가 `CCL_warm_kernels(Scene*)`, `CCL_warm_kernels_state()`("none"|"compiling"|"ready"|"failed"), `CCL_warm_kernels_stop()`을 C++ 쪽에 추가한다(`patches/blender-5.3-ba-lib.patch:29-45` 부근, CCL_api.h hunk). 첫 렌더의 커널 컴파일 지연을 데몬 시작 시점으로 옮기는 설계다.
- 셰이더/드라이버 캐시를 런타임 폴더로 몰아넣는 테스트가 존재: `crates/ba-daemon/src/lib.rs:399` 부근 `shader_cache_env_points_every_cache_at_the_root_and_bounds_the_driver`.
- → 이식 포인트: **wgpu에서 "파이프라인 캐시(wgpu::PipelineCache / 셰이더 모듈) 웜업을 별도 스레드로, 디바이스 생성은 lazy"**. baku가 이미 같은 트레이드오프를 문서화해뒀다.

### 1.3 동시성: 액터 1스레드 + 커넥션 스레드 N

- `crates/ba-daemon/src/server.rs:4`: "Each connection runs on its own thread; it can only *ask* the main-thread actor".
- `accept_loop`은 블로킹 `accept()`로 폴링 지연 0(`server.rs:233-262`), 종료 시 **자기 소켓에 self-connect** 해서 accept를 깨운다(`crates/ba-daemon/src/lib.rs:353-355`). 폴링 타임아웃으로 종료를 감지하지 않는다.
- `InFlight` 가드: "Held until this request has been answered, so the actor cannot idle-shut down under a client that is waiting for a reply"(`server.rs:352-353`). **유휴 종료와 대기 중인 클라이언트의 경쟁 조건**을 이 한 줄로 막는다. 이건 그대로 가져갈 가치가 있는 디테일이다.

### 1.4 셧다운: 소켓·레코드·락을 역순으로

`crates/ba-daemon/src/lib.rs:344-364` 순서:
1. 감시자 스레드 중지 → 2. `shutdown` 플래그 → 3. self-connect로 accept 깨우기 → 4. `shutdown_streams()`로 모든 클라이언트 reader 언블록 → 5. accept 스레드 join → 6. 잡 큐에 `set_engine_ready(false)` → 7. 소켓 파일 삭제 → 8. 세션 레코드 삭제 → 9. `LifeLock` 해제.

세션 레코드·락은 `flock` 기반이고, 네트워크 파일시스템이면 경고를 낸다(`lib.rs:253-263`) — "라이브니스는 flock이라 로컬 FS가 필요하다"는 제약을 코드가 명시.

### 1.5 재시작·복구: 부모가 스냅샷을 들고 다시 부른다

- `ensure_running_ex`는 `(SessionClient, Option<Value>)`를 돌려준다 — 두 번째 값이 **복원된 스냅샷 정보**(`crates/ba-supervisor/src/session.rs:936`).
- 복구 경로(`session.rs:1461-1480`): 죽은 데몬 감지 → `adopt_crash_snapshot()`(`session.rs:645`) → `cleanup_files` → `start()` → `ensure_running()` → `restore_snapshot()` → **원래 커맨드를 재시도** → 그래도 연결 오류면 `SupervisorError::RecoveryFailed { command, original }`로 원인을 보존.
- 명시적 재시작: `session.rs:1378 restart()`. 세션 단위 명령: `session.open/reset/save/shutdown/ping/info`(`crates/ba-spec/src/specs/session.rs:25,67,161,198,229,274`).
- → 이식 포인트: **에이전트 커맨드는 "부작용 1회 + 복구 시 스냅샷 복원 후 1회 재시도"** 계약. baku는 재시도를 무한 루프로 만들지 않고 실패를 구조화해 올린다.

---

## ② 에이전트 인터페이스 층

### 2.1 전송: Unix 소켓 + 4바이트 BE 길이 + JSON

`crates/ba-protocol/src/framing.rs:1-15`:
- "A frame is a 4-byte big-endian payload length followed by exactly that many bytes of UTF-8 JSON."
- `MAX_FRAME_BYTES: usize = 32 * 1024 * 1024` (`framing.rs:11`) — 32MiB 하드 상한.
- 직렬화를 **바이트 쓰기 전에** 끝내므로, 크기 초과/직렬화 실패가 스트림을 오염시키지 않는다(`framing.rs:24-27`).
- 소켓 경로 기본값 `<runtime folder>/sockets/<session>.sock`(`crates/ba-daemon/src/main.rs:21`), 런타임 디렉터리 권한을 `0o700`으로 강제(`crates/ba-supervisor/src/paths.rs:157-159`).

**왜 개행 구분 JSON이 아니라 길이 prefix인가**: payload 안에 임의 개행이 있어도 되고, 읽기 쪽이 "32MiB 넘으면 즉시 거부"를 프레임 단위로 할 수 있다. NDJSON은 이 상한 검사가 스트림 소진 후에야 가능하다. (이건 내 해석 — 코드에 근거 문장은 없음.)

### 2.2 봉투(envelope): id · cmd · params · protocol · token

`crates/ba-protocol/src/messages.rs:43-48`:

```rust
pub struct Request {
    pub id: Option<String>,
    pub cmd: String,
    pub params: Value,
    pub protocol: u32,          // 없으면 0
    pub token: Option<String>,  // 선택
}
```

- `pub const PROTOCOL_VERSION: u32 = 4;` (`messages.rs:12`). 주석: "a daemon refuses a request with another (or no) version, before running it" — **실행 전에** 거부(`messages.rs:8-11`).
- 예외 두 개를 둔다: `session.ping`과 `session.shutdown`은 구버전 클라이언트도 읽을 수 있는 모양으로 응답(`server.rs:359-371`). 이유가 주석에 있다 — 구버전 supervisor가 데몬을 "멈춘 것"으로 오판해 시그널/킬하지 않도록. **프로토콜 버전 협상의 실패 모드까지 설계**한 사례.
- 잘못된 프레임은 `PARSE_ERROR` 응답 후 그 커넥션만 종료, 데몬은 계속(`server.rs:326-345`).

### 2.3 인증·토큰

- `--token TOKEN` 또는 `BAKU_TOKEN`(`main.rs:23, 51-54`).
- 검사는 커맨드 디스패치 직전, 프레임 루프 안: `server.rs:367-375` → `ErrorCode::AuthError` + 힌트 "Pass the token the daemon was started with (--token or BAKU_TOKEN)."
- 즉 **인증은 소켓 권한(0700) + 선택적 공유 토큰**의 2중. 세션별 사용자 개념은 없다(단일 사용자 로컬 데몬 전제).

### 2.4 진행 상황(progress)과 잡(job)

- `ProgressEvent { job_id, frame, frames_done, total_frames, progress: f32, stage }`(`messages.rs:294-303`). "frames_done/total_frames are authoritative counters" — 비율보다 카운터를 신뢰.
- `crates/ba-daemon/src/jobs.rs:587` `subscribe()` → `(Vec<ProgressEvent>, Receiver<ProgressEvent>)`: **백로그 + 라이브**를 한 번에 준다. 늦게 붙은 클라이언트가 진행률 그래프를 처음부터 그릴 수 있다.
- 에이전트용 잡 API는 폴링/블로킹 둘 다: `job.list`(`ba-spec/src/specs/jobs.rs:123`), `job.status`(`:162`), `job.wait`(timeout_ms, `:186`), `job.cancel`(`:225`). `job.wait` 설명이 "다른 클라이언트는 계속 서빙된다"를 명시(`jobs.rs:189`).

### 2.5 MCP 층: 스펙에서 툴 스키마를 생성

- `crates/ba-mcp/src/lib.rs:1-3`: "Pure-Rust MCP JSON-RPC 2.0 server over stdio. Exposes every ba-spec command as an MCP tool with a generated inputSchema."
- 메타 툴 2개: `ba_describe`(명령 전체 스펙), `ba_session_use`(연결이 구동할 세션 선택) — `ba-mcp/src/tools.rs:6-12`.
- 스키마 투영 규칙이 코드에 명문화돼 있다(`tools.rs:16-30`): `KEPT_KEYWORDS`만 복사하고 `additionalProperties:false`/`pattern` 등 **좁히기만 하는 키워드는 버린다** — "the projection never rejects a call the daemon accepts." 에이전트가 보는 스키마가 데몬보다 엄격해져서 생기는 헛실패를 막는 설계다. 툴 이름 최대 128자(`tools.rs:5`), 긴 기본값은 `ba_describe`로 위임(`tools.rs:14-15`).
- 연결 대상: `ba mcp --session main`(`README.md:31-32`).

### 2.6 표면 규모

커맨드는 34개(`crates/ba-commands/src/handlers/`의 `reg.register("<name>"` 고유값 기준), 스펙 파일 14개(`crates/ba-spec/src/specs/`). 카테고리: `session(6) job(4) scene(4) asset(4) render(3) snapshot(3) config(2) camera(2) bake(2) schema(2) bulk(2) mesh(1) script(1)`.

---

## ③ Psychoscript VM — 어떤 JS 엔진을, 어떻게 샌드박싱했나

### 3.1 정체: 외부 Rust 크레이트(직접 임베드 아님, 의존성)

`crates/ba-commands/Cargo.toml:18-24`:

```toml
psychoscript = { version = "=0.9.0", default-features = false, optional = true }
psychoscript-std = { version = "=0.7.0", default-features = false, features = ["modules"], optional = true }
# feature
script = ["dep:psychoscript", "dep:psychoscript-std"]
```

- **버전을 `=`으로 고정**한다(0.8/0.9 사이 시맨틱 차이를 신뢰하지 않음). 데몬도 `--no-default-features`로 VM을 완전히 뺄 수 있다(`crates/ba-daemon/Cargo.toml:23`).
- 엔진 정체(psychoscript README, 2026-12 확인): "A confined, resumable JavaScript interpreter. Programs are compiled to bytecode and run on a VM with **no ambient access: no file system, network, process or timers**. The only way a program reaches the outside world is through the host functions you give it. A run can be suspended while it waits, saved to bytes, and resumed later, in the same process or another one, with the same result."
- → 즉 Boa/V8/QuickJS가 아니라 **자체 바이트코드 VM + 호스트 함수만이 유일한 외부 접점**인 JS 인터프리터. baku 코드베이스에는 JS 엔진 소스가 없다(`grep boa|v8|quickjs|deno_core` 무결과 — Cargo 의존성만 존재).

### 3.2 샌드박싱의 3중 겹

**(a) 언어/런타임 수준 — ambient authority 0.** 파일·네트워크·프로세스·타이머가 언어에 없다. `fetch`도 `require`도 기본 제공되지 않는다(README 인용 위).

**(b) 자원 상한 — `Limits` + 별도 watcher.** `script.rs:1265-1281`:

```rust
let limits = Limits {
    max_heap_bytes: Some(super::max_heap_mb(params) << 20),
    ...
    max_source_bytes: Some(max_source.max(prepared.code().len())),
    ...  ..Limits::default()
};
```
- 소스 크기 상한은 설정값 `config.script_max_source_bytes`(`script.rs:1156`), 초과 시 힌트까지 붙은 에러: "split the program into modules (module_paths)"(`script.rs:1213-1218`).
- **시간 예산은 VM 시계가 아니라 호스트 watcher가 센다**: "The budget is kept by the run's watcher ([Budget]), not the VM: the VM's clock counts..."(`script.rs:1263-1265`), `Budget { ms, from }`(`:1294-1296`), 기본값은 `timeout_ms` 없으면 `config.default_timeout_ms`(`:13-21`). 이유: VM 내부 시계는 `await`로 멈춘 시간을 못 세고, 호스트 함수에서 블록된 시간도 못 센다.

**(c) 능력(capability) 노출 — 호스트 함수만.** `Runtime`의 `globals` 클로저로 넘긴다(`script.rs:1781-1783`):

```rust
.globals(move |_| { ... ("ba", ba.clone()), ... })
```

그 `ba` 객체는 `script.rs:2055`: "`ba.<category>.<command>(params)` for every callable command" — **소켓/MCP와 동일한 스펙 레지스트리**를 함수 트리로 투영한 것. 에이전트는 `ba.render.frame({...})`를 JS에서 직접 부르고, 그 호출은 데몬의 액터로 들어간다.

### 3.3 "confined"를 실제로 어떻게 유지하나 — 표면 최소화

- 내장 모듈은 3개로 고정: `bpy`, `mathutils`, `bpy_extras.object_utils`(`script.rs:678-682`), 프로세스당 1회 컴파일(`OnceLock`, `:685-700`).
- `fs` 프록시는 **없는 멤버를 읽는 순간 TypeError**로 막고, 사용 가능한 메서드 목록을 에러 메시지에 넣는다. `then`/`toJSON`은 의도적으로 undefined(`script.rs:672-674`):
  > "fs has no member 'k': its methods are fs.write, fs.read, ..."
  이건 단순 방어가 아니라 **에이전트용 오류 설계**다 — 실패 메시지가 다음 행동을 알려준다. 같은 패턴이 `ba.describe` 실패 시 "did you mean ba.X?"(`script.rs:3979-3999`)에도 있다.
- `then`을 undefined로 만드는 이유: `await fs`가 프록시를 Promise로 오인해 무한 대기하는 것을 막는다(내 해석).

### 3.4 wgpu 데몬 관점의 결론

- **psychoscript는 Rust 크레이트이고 MIT이므로(⑦ 참조) wgpu 데몬에서 그대로 의존성으로 쓸 수 있다.** 이게 이 문서에서 가장 값어치 있는 이식 자산이다.
- 재사용할 계약 4개: (i) 소스 상한 + 힙 상한 + **호스트 watcher 시간 예산**, (ii) 호스트 함수 외 접점 0, (iii) 스펙 레지스트리 → `ba.*` 투영, (iv) "실패 메시지가 다음 행동을 말한다".

---

## ④ 스냅샷 · 롤백

### 4.1 메커니즘: 특수 포맷이 아니라 "완전한 씬 파일 + 해시"

`crates/ba-commands/src/handlers/snapshot.rs:1-8` (모듈 문서, 그대로):

> "Snapshots are plain .blend copies written with the direct C ABI (ba_file_save/ba_file_open), so **every snapshot is a complete scene that can also be recovered after a daemon restart**. Every datablock in the saved file is hashed once (crate::blend_digest) and stored with the snapshot, so snapshot.diff only has to hash the live scene."

설계 3요소:
1. **저장 단위 = 씬 전체**(증분 델타 아님). 복구 코드가 "스냅샷 적용"이 아니라 "파일 열기"가 된다 → 실패 표면이 작다.
2. **데이터블록별 해시를 스냅샷과 함께 저장** → `snapshot.diff`는 라이브 씬만 해싱하고 집합 비교(`diff_id_digests`, `snapshot.rs:9`).
3. **diff의 종류 목록이 고정 상수**: `OTHER_KINDS = [scenes, lights, cameras, meshes, actions, worlds, collections, armatures, node_trees, other]`(`snapshot.rs:22-33`) — 에이전트가 읽을 수 있는 고정 스키마.

명령 3개: `snapshot.save`, `snapshot.restore`, `snapshot.diff`.

### 4.2 부모(supervisor)가 "마지막 스냅샷"을 추적한다

- `session.rs:527 last_snapshot_path()`, `:536 track_snapshot(session, cmd, params, result)` — 커맨드 결과를 보고 **어떤 결과가 새 스냅샷인지 부모가 기록**한다. 데몬이 죽어도 남는다.
- `session.rs:645 adopt_crash_snapshot()` — 크래시 후 남은 스냅샷을 세션의 복구 기준으로 채택.
- 복구 시퀀스: `start → ensure_running → restore_snapshot → 커맨드 재시도`(`session.rs:1461-1480`).

### 4.3 세션 리셋과 VM 상태

- `session.reset`(`ba-spec/src/specs/session.rs:161`)은 씬을 초기 상태로 되돌리는 별도 경로.
- psychoscript 자체가 `session.save()` / `runtime.experimental.restore(state)`로 **실행 중 프로그램 상태까지 바이트로 저장·복원**한다(README). "program pruning: cell sources that no live function references"까지 정리. → **씬 스냅샷과 VM 스냅샷을 같은 세대(generation)로 묶어야 일관성**이 생긴다. baku가 둘을 하나로 묶는 명시적 코드는 못 찾았다(미확인 — `session.save` 핸들러 안에 VM 상태 저장 호출이 있는지 확인 안 함).

### 4.4 wgpu로 옮길 때

- .blend 대신 **"씬 직렬화 + 리소스(버퍼/텍스처) 내용 해시"**. GPU 리소스는 파일로 못 떠도 되고, `snapshot.save`는 "씬 그래프 JSON + 텍스처 해시 + 파이프라인/셰이더 캐시 키"면 충분.
- 함정: 스냅샷이 "완전한 상태"라는 성질을 유지하려면 **결정적 재구성**이 필요하다(같은 씬 + 같은 시드 → 같은 픽셀). baku는 Blender의 결정성에 기대지만, wgpu에서는 RNG/시간 의존을 엔진 쪽에서 금지해야 한다(설계 제안, baku 근거 없음).

---

## ⑤ Blender를 공유 라이브러리(libbaku)로 만든 방법

### 5.1 한 개의 거대 패치

- `patches/blender-5.3-ba-lib.patch` = **18,853행**(저장소 내 유일한 패치).
- 고정 대상: "stock Blender v5.3.0 (commit 02f0899d78e3)"(`tools/build-blender.sh:6`).
- `tools/build-blender.sh:1-20` 헤더가 빌드 계약을 그대로 적어둔다:
  - `WITH_BAKU_LIB=ON` → `ba_*` C ABI 심볼 export
  - `WITH_PYTHON=ON` → 임베디드 Python을 **에이전트 능력**으로 사용(`python.*`, `addon.*`)
  - `WITH_HEADLESS=ON` → 창/오디오 없음, **GHOST headless 시스템이 오프스크린 GPU 컨텍스트**를 제공 → "Blender initialises on any thread and outside a GUI session"
  - USD/Alembic/OpenVDB/OpenSubdiv/OIDN/MaterialX/Fluid/Bullet/Jolt ON, FFmpeg/Audaspace/SndFile ON(무비 파일 사운드), 오디오 디바이스 없음
  - Linux는 Vulkan + CUDA/OptiX, Metal OFF(`build-blender.sh` PLATFORM_ARGS 블록)

### 5.2 셰임(shim) 계층: C++ 10파일 + C ABI 61함수

- 패치가 Blender 빌드에 추가하는 셰임 소스 목록(`patches/blender-5.3-ba-lib.patch:3417-3426`):
  `ba_shim.cc`, `ba_shim_scene.cc`, `ba_shim_nodes.cc`, `ba_shim_anim.cc`, `ba_shim_extra.cc`, `ba_shim_spatial.cc`, `ba_shim_health.cc`, `ba_shim_library.cc`, `ba_shim_rig.cc`, `ba_shim_rna.cc`
- Rust 쪽 `extern "C"` 선언 **61개**(`crates/blender-sys/src/lib.rs:118-288`), 예: `ba_init(program_path, init_gpu)`, `ba_shutdown()`, `ba_version()`, `ba_lib_patch()`, `ba_last_error()`, `ba_free_string()`, `ba_gpu_info_json()`, `ba_render_frames_rgba()`, `ba_bmesh_ops_json()`, `ba_node_tree_op_json()`, `ba_oracle_introspect_json()`.
- **메모리 소유 규약이 C ABI에 박혀 있다**: 문자열은 `*mut *mut c_char` out-param + `ba_free_string`, 바이트는 `ba_free_bytes`, 마지막 오류는 TLS `ba_last_error()`. `Result<T, E>`를 못 넘기니 **"정수 코드 + 아웃 파라미터 + 스레드 로컬 에러"** 로 통일.
- 계열별로 함수를 나눈 이유가 이름에 드러난다: `_health`(메모리/언두 사용량), `_spatial`(공간 질의), `_rna`(Blender RNA 리플렉션 → 이게 스크립트 `bpy` 모듈의 기반).

### 5.3 링크: 라이브러리 경로를 "바이너리에 기록하지 않는다"

- `crates/blender-sys/build.rs:5-20`: `BAKU_LIB_DIR`(레인별 빌드) 없으면 `~/opt/baku/lib`. 주석: "Only for linking and for the target dir's lib links; **never recorded in a binary**" → 러스트 바이너리에 절대 경로를 굽지 않으려고 `rpath.rs`를 `include!`(`build.rs:3`)해서 타깃 디렉터리의 `lib/`에 심볼릭 링크를 만든다.
- 결과물 이름: Linux `libbaku.so`, macOS `libbaku.dylib`(`build-blender.sh:4`).

### 5.4 이 방식의 실제 비용 (우리가 배울 점)

- 패치 18,853행 = **Blender 업스트림을 따라가는 유지비**. 버전 1개에 커밋 1개로 고정해야 재현 가능(`build-blender.sh:6`에 커밋 해시 명시).
- 반면 `WITH_HEADLESS` + 오프스크린 GPU 컨텍스트는 "GUI 없이 GPU 렌더"의 정답에 가깝다 — wgpu에서는 이미 기본이므로 **이 부분은 이식 대상이 아니라 이미 해결된 문제**.
- → **wgpu 엔진에는 이 층이 필요 없다.** 대신 `blender-sys`가 보여주는 **"엔진 ↔ 오케스트레이터 사이에 얇은 C ABI/FFI 경계 + 명시적 소유권 규약"** 만 가져오면 된다(그것도 같은 프로세스라면 Rust trait로 충분).

---

## ⑥ 이식 판정: wgpu 데몬에 그대로 vs Blender 전용

| # | 패턴 | 판정 | 근거 | wgpu 이식 형태 |
|---|---|---|---|---|
| ①-1 | 엔진 소유 단일 스레드 + 커넥션 스레드는 메시지만 | **그대로** | `ba-daemon/src/lib.rs:282`, `server.rs:4`, `actor.rs:386,413` | `Device`/`Queue`/`Surface` 소유 액터 + `mpsc` 요청 |
| ①-2 | 단계 로그(Setup→Blender→Devices→Socket) | **그대로** | `ba-supervisor/src/boot.rs:26-67` | Setup→Adapter→Device→Socket |
| ①-3 | `READY <socket>` 한 줄 핸드셰이크 | **그대로** | `ba-daemon/src/lib.rs:295` | 동일 |
| ①-4 | lazy GPU init + 백그라운드 웜업 | **그대로(개념)** | `main.rs:5-6`, 패치 `CCL_warm_kernels` | `PipelineCache`/`create_shader_module` 웜업 |
| ①-5 | 유휴 종료 + `InFlight` 가드 + self-connect로 accept 깨우기 | **그대로** | `server.rs:352`, `lib.rs:353` | 동일 |
| ①-6 | flock 라이브니스 + 세션 레코드 | **그대로** | `lib.rs:253-263`, `paths.rs:157-159` | 동일 |
| ①-7 | 크래시 → 스냅샷 복원 → 커맨드 1회 재시도 | **그대로** | `session.rs:936,645,1461-1480` | 동일 |
| ②-1 | 4바이트 BE 길이 + JSON, 32MiB 상한 | **그대로** | `framing.rs:1-15` | 동일(가장 손쉬운 복사) |
| ②-2 | `id/cmd/params/protocol/token` 봉투 + 버전 실행 전 거부 + ping/shutdown 예외 | **그대로** | `messages.rs:12,43-48`, `server.rs:359-375` | 동일 |
| ②-3 | 잡 큐 + `ProgressEvent` + `job.wait(timeout)` | **그대로** | `jobs.rs:587`, `specs/jobs.rs:123-227` | frame→tile/sample로 치환 |
| ②-4 | MCP stdio + 스펙→툴 스키마 생성 + 좁히기 키워드 제거 | **그대로** | `ba-mcp/src/lib.rs:1-3`, `tools.rs:16-30` | 동일 |
| ②-5 | 커맨드 스펙 1개 → 4표면(소켓/CLI/MCP/JS) | **그대로(핵심)** | `script.rs:2055`, `ba-mcp/src/lib.rs:3` | 동일 |
| ③ | psychoscript 임베드(MIT, Rust) | **그대로(의존성)** | `ba-commands/Cargo.toml:18-24` | `script.run` 그대로 |
| ③-1 | 호스트 watcher 시간 예산 / 소스·힙 상한 | **그대로** | `script.rs:1263-1281` | 동일 |
| ④-1 | "완전한 상태 파일 + 데이터블록 해시 → diff" | **개념 이식** | `snapshot.rs:1-8` | 씬 JSON + 리소스 해시 |
| ④-2 | 부모가 마지막 스냅샷 경로 추적 | **그대로** | `session.rs:527,536` | 동일 |
| ④-3 | .blend 저장/열기, `OTHER_KINDS` 데이터블록 분류 | **Blender 전용** | `snapshot.rs:9,22-33` | 사용 불가 |
| ⑤-1 | libbaku 패치 · `WITH_BAKU_LIB` · ba_shim C ABI 61함수 | **Blender 전용** | `patches/…:3417-3426`, `blender-sys/src/lib.rs:118-288` | 불필요(같은 프로세스 Rust) |
| ⑤-2 | FFI 경계의 소유권 규약(out-param + free + TLS last_error) | **조건부** | `blender-sys/src/lib.rs:118-126` | 엔진을 별 프로세스로 뺄 때만 |
| ⑤-3 | `BAKU_LIB_DIR` + rpath로 절대경로 미기록 | **참고** | `blender-sys/build.rs:5-20` | 배포판 만들 때 |
| ⑤-4 | headless GHOST + 오프스크린 GPU 컨텍스트 | **이미 해결됨** | `build-blender.sh:8-11` | wgpu는 기본 |
| — | VRAM admission(예약·티켓·압력 신호) | **그대로** | `ba-supervisor/src/gpu_slot.rs:1-15` | 텍스처/버퍼 예산 중재에 그대로 |
| — | `ba_app_memory_usage_undo` 등 Blender 내부 상태 질의 | **Blender 전용** | `blender-sys/src/lib.rs:132` | 사용 불가 |

**요약**: baku의 가치의 80%는 **데몬·프로토콜·스펙 레지스트리·VM·복구**에 있고 이들은 전부 엔진 독립적이다. libbaku 패치(⑤)는 baku 고유의 가장 비싼 부분이며 **wgpu에는 통째로 불필요**하다.

VRAM 중재는 별도로 강조할 만하다 — `gpu_slot.rs:1-15`의 규칙: "admitted only while `free - (sum of live reservations) - expected_mib >= min_free_mib`, decided under the admit lock" + 대기 중인 요청이 `<ticket>.vram` 파일로 "내가 얼마 필요하다"를 적어 **다른(유휴) 데몬이 스스로 데이터를 반납**하게 만든다. 여러 프로세스가 한 GPU를 나눠 쓸 때의 실전 패턴.

---

## ⑦ 라이선스와 코드 복사 가능 여부

### 7.1 baku 자체: GPL-3.0-or-later

`LICENSE:1-6` (요지 그대로):

> "Baku links directly against Blender 5.3 in-process via libbaku.so. In accordance with Blender's licensing terms, the entire Baku codebase is licensed under the GNU General Public License, version 3 or (at your option) any later version (GPL-3.0-or-later)."

- 이유가 명시돼 있다: **Blender(GPL)와 in-process 링크** → 파생저작물 → 전체 GPL.
- 함의:
  - **코드 복사 = 우리 프로젝트도 GPL-3.0-or-later.** wgpu 데몬을 MIT/Apache로 배포하려면 복사 금지.
  - 복사 가능 범위: **아이디어·아키텍처·프로토콜 설계**(아이디어/표현 이분법)는 저작권 대상이 아니다. 그러나 "함수 본문·주석·구조체 필드 구성"을 그대로 옮기면 표현 복제다.
  - 안전한 경로: 이 문서의 표(⑥)를 **명세**로 삼아 **클린룸 재작성**(baku 코드를 열지 않고 문서만 보고 쓰기). 실제로 위 패턴들은 대부분 10~100행 규모라 재작성이 복사보다 싸다.
  - 주의: 프로토콜 "형식"(4바이트 길이 + JSON)은 기능적 사실이라 저작권이 약하지만, **에러 메시지 문구·힌트 텍스트·스펙 description 문자열은 표현**이다. 복사하지 말고 다시 쓴다.

### 7.2 psychoscript: MIT

- 저장소 LICENSE 파일 = MIT("MIT License / Copyright (c) 2026 Anomaly", GitHub license API로 확인).
- 단, **crates.io API의 `license` 필드가 비어 있다**(psychoscript 0.9.0 메타데이터에 license 미기재 — 2026-12 확인). 즉 `cargo` 메타데이터만 보면 불명.
- 실무 판단: 저장소 LICENSE가 MIT이므로 **의존성으로 링크 사용 + 저작권 고지 유지**는 가능. 다만:
  - 버전을 `=0.9.0`으로 고정하고(`Cargo.toml:18`), **LICENSE 파일 사본을 벤더링**해 두는 게 안전(메타데이터 공백 때문).
  - MIT는 GPL 프로젝트에도, MIT 프로젝트에도 들어갈 수 있다 → **양쪽 다 OK**. 이게 wgpu 데몬에 가장 큰 실질 자산.
  - 사내 배포 시 MIT 고지문 1개만 붙이면 된다.

### 7.3 나머지

| 대상 | 라이선스 | 복사/사용 |
|---|---|---|
| Blender 5.3 | GPL-3.0-or-later | 링크하면 전염. wgpu 경로에서는 미사용 |
| psychoscript / psychoscript-std | MIT | 의존성 사용 OK |
| MCP(모델 컨텍스트 프로토콜) | 공개 스펙 | 스펙 구현 OK |
| baku 문서·주석·에러 문자열 | GPL-3.0-or-later | **복사 금지** |

**최종 판정**: baku에서 **코드는 한 줄도 복사하지 않는다.** 아키텍처(⑥ 표)만 명세로 옮기고, JS 샌드박스는 MIT인 psychoscript를 의존성으로 쓴다. 이 조합이면 wgpu 데몬을 MIT/Apache로 배포하면서 baku의 설계 이득을 전부 가져간다.

---

## 부록 A. 근거 색인 (이 문서가 인용한 위치 전부)

| 위치 | 무엇 |
|---|---|
| `crates/ba-protocol/src/framing.rs:1-15` | 길이 prefix 프레이밍, 32MiB 상한 |
| `crates/ba-protocol/src/messages.rs:12` | `PROTOCOL_VERSION = 4` |
| `crates/ba-protocol/src/messages.rs:43-48` | `Request { id, cmd, params, protocol, token }` |
| `crates/ba-protocol/src/messages.rs:294-303` | `ProgressEvent` |
| `crates/ba-daemon/src/lib.rs:253-263` | flock 라이브니스 + 네트워크FS 경고 |
| `crates/ba-daemon/src/lib.rs:276-295` | 부팅 순서 + `READY <socket>` |
| `crates/ba-daemon/src/lib.rs:282` | "MAIN THREAD: single-init rule" |
| `crates/ba-daemon/src/lib.rs:344-364` | 셧다운 순서 |
| `crates/ba-daemon/src/server.rs:4` | 커넥션 스레드는 액터에 요청만 |
| `crates/ba-daemon/src/server.rs:233-262` | 블로킹 accept 루프 |
| `crates/ba-daemon/src/server.rs:326-345` | 잘못된 프레임 → PARSE_ERROR |
| `crates/ba-daemon/src/server.rs:352-353` | InFlight 유휴종료 가드 |
| `crates/ba-daemon/src/server.rs:359-375` | 버전 거부, ping/shutdown 예외, 토큰 검사 |
| `crates/ba-daemon/src/main.rs:5-6,19-42` | lazy GPU, CLI 수명주기 옵션 |
| `crates/ba-daemon/src/actor.rs:386,413` | 액터 시작, `Receiver<ActorMsg>` |
| `crates/ba-daemon/src/jobs.rs:587` | 진행 이벤트 subscribe(백로그+라이브) |
| `crates/ba-supervisor/src/session.rs:527,536` | 마지막 스냅샷 추적 |
| `crates/ba-supervisor/src/session.rs:645` | 크래시 스냅샷 채택 |
| `crates/ba-supervisor/src/session.rs:747` | `spawn_daemon` |
| `crates/ba-supervisor/src/session.rs:936,947` | `ensure_running_ex` / `ensure_running_unlocked` |
| `crates/ba-supervisor/src/session.rs:1378` | `restart` |
| `crates/ba-supervisor/src/session.rs:1461-1480` | 복구: 채택→재기동→복원→재시도 |
| `crates/ba-supervisor/src/boot.rs:26-67` | 단계 enum과 이름 |
| `crates/ba-supervisor/src/paths.rs:157-159` | 런타임 디렉터리 0700 |
| `crates/ba-supervisor/src/gpu_slot.rs:1-15` | VRAM 예약·티켓·압력 |
| `crates/ba-commands/src/handlers/script.rs:13-21` | 시간 예산 해석 |
| `crates/ba-commands/src/handlers/script.rs:672-682` | fs 프록시 TypeError, 내장 모듈 3개 |
| `crates/ba-commands/src/handlers/script.rs:1156,1213-1218` | 소스 상한 |
| `crates/ba-commands/src/handlers/script.rs:1263-1281` | `Limits`, watcher 예산 |
| `crates/ba-commands/src/handlers/script.rs:1781-1783` | `globals` 클로저(`ba` 주입) |
| `crates/ba-commands/src/handlers/script.rs:2055` | `ba.<category>.<command>` |
| `crates/ba-commands/src/handlers/script.rs:3979-3999` | "did you mean ba.X?" |
| `crates/ba-commands/src/handlers/snapshot.rs:1-8,9,22-33` | 스냅샷 = .blend + 해시, diff 종류 |
| `crates/ba-commands/Cargo.toml:18-24` | psychoscript `=0.9.0`, feature `script` |
| `crates/ba-spec/src/specs/*` | 커맨드 스펙 34개(14파일) |
| `crates/ba-mcp/src/lib.rs:1-3`, `tools.rs:6-30` | MCP 툴 생성, 스키마 투영 규칙 |
| `crates/blender-sys/src/lib.rs:118-288` | C ABI 61함수 |
| `crates/blender-sys/build.rs:3,5-20` | `BAKU_LIB_DIR`, rpath, 경로 미기록 |
| `patches/blender-5.3-ba-lib.patch:29-45,3417-3426` | `CCL_warm_kernels`, ba_shim 10파일 |
| `tools/build-blender.sh:1-20,6` | 빌드 플래그, Blender 커밋 고정 |
| `LICENSE:1-6` | GPL-3.0-or-later 및 이유 |
| psychoscript README / LICENSE (GitHub) | "confined, resumable JavaScript interpreter", MIT |

## 부록 B. 이 문서를 다시 검증하는 명령

```sh
test -d /tmp/baku-src || git clone --depth 1 https://github.com/anomalyco/baku /tmp/baku-src
cd /tmp/baku-src && wc -l patches/blender-5.3-ba-lib.patch
grep -c 'pub fn ba_' crates/blender-sys/src/lib.rs
grep -rho 'reg.register("[a-z_.]*"' crates/ba-commands/src/handlers/ | sort -u | wc -l
head -6 LICENSE
```

## 부록 C. 미확인 / 후속 확인 필요

1. `session.save` 핸들러가 psychoscript 런타임 상태까지 저장하는지 — 코드 경로 미확인(④-3).
2. `READY` 이후 부모가 소켓 연결을 몇 ms 간격으로 재시도하는지, 타임아웃 값 — `session.rs:852 start()` 내부 대기 루프를 읽지 않았다.
3. psychoscript Rust 크레이트의 정확한 API 표면(`Suspend`/`Suspender` 사용법) — baku 호출부만 봤고 크레이트 문서는 열지 않았다.
4. crates.io에 psychoscript `license` 메타데이터가 없는 이유(저장소는 MIT).
5. `ba-supervisor`가 데몬을 죽일 때 사용하는 시그널 순서 — `process.rs` 미확인.
