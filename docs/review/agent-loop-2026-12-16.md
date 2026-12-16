# 에이전트 루프 업그레이드 검수 — PsychoScript 0.10.0·실행 상한·MCP wait/미리보기

- 기준일: 2026-12-16
- 대상 브랜치/트리: `feat/agent-loop` (`/Users/heojeongho/.local/share/opencode/worktree/e49238/agent-loop`, base `ab3493f` = Stage 11)
- 계획 정본: `docs/design/agent-loop-plan.md` · API 조사: `docs/research/psychoscript-0.10.0-api.md`
- 범위: PsychoScript `=0.10.0`/`psychoscript-std =0.8.0`, `line:column` 진단, 명시적 실행 상한(`Clock::ThreadCpu`·`script_timeout_ms` 등), erasable `typescript`, MCP `hwaro_wait`(진행 알림·timeout·terminal), `attach: full|small|none` 미리보기, tear 계약 `script`(h) 추가.

## 판정

**검증됨 (메인 실측 기준)** — 구현·문서·tear 계약 반영 완료, 아래 게이트 전부 실제 실행 통과. reviewer 1차(정적)에서 low 3건, 메인이 progress/total 계산 버그·경고 1건을 추가 발견해 모두 수정했고, reviewer 2차(정적)에서 신규 지적 0건. 단 reviewer는 셸 제한으로 테스트를 실행하지 못했으므로 아래 명령·수치는 **메인이 직접 실행한 결과**다.

## 구현 요약

- **의존성**: `stage3/Cargo.toml` `psychoscript = "=0.10.0"`, `psychoscript-std = "=0.8.0"` (`Cargo.lock` 갱신). crates.io 2026-12-16 확인, `rust-version = "1.99.1"` ≤ 현재 `rustc 1.100.0`.
- **스크립트 실행** (`src/engine.rs` `run_script`): `Runtime::limits(Clock::ThreadCpu, timeout_ms 기본 30000 또는 params.script_timeout_ms 1..=600000, slice_ms=5000, max_steps=50_000_000, max_heap_bytes=268435456, max_output_bytes=1048576, max_result_bytes=65536, max_source_bytes=1048576)`; `compile_with(CompileOptions::new().typescript(ts).line_offset(prelude_lines))` → `program(&compiled, &ProgramOptions::new().typescript(ts))` → `run()`. `outcome.log_lines()`, warnings/truncated 로그, `format_diagnostic` = `psychoscript failed at {line}:{col} ({kind}): {message} [hint: ...]`.
- **세션/파라미터** (`src/store.rs`, `src/main.rs`): `Session.typescript`(기본 false, false면 직렬화 생략), `Params.script_timeout_ms`(Option, 1..=600000 검증, None면 생략), `ParamsOverride` merge, create_session/load_session/submit/snapshot 보존. `submit` 응답에 `session_typescript` 추가.
- **MCP** (`src/mcp.rs`, `src/preview.rs` 신규):
  - `hwaro_wait`: 25ms 폴링, 종료 상태(done|failed|canceled)까지 또는 `timeout_ms`(1..=3600000)까지. `params._meta.progressToken`이 있으면 `notifications/progress` — `progress=frames_done`, `total=frames_total`, 첫 상태 1회 + `frames_done` 증가 시에만(단조·total 초과 없음). done은 `hwaro_result`와 공유 빌더 + `waited_ms`/`polls`/`progress_notifications`; failed/canceled는 터미널 페이로드(isError).
  - `hwaro_result`/`hwaro_wait(done)` `attach`: 기본 `small`; 소스는 `contact_sheet.path` 파일 우선, 없으면 `frames_dir`의 정렬 첫 `frame_*.png`. `full`=원본 PNG 바이트, `small`=최대 변 512px 정수 박스 평균(원본이 ≤512px면 원본 재사용), `none`=이미지 블록 없음. 이미지 content 블록 `{type:"image",data:<표준 base64, 줄바꿈 없음>,mimeType:"image/png"}` + `structuredContent.attach` 메타.
  - 취소 잡 `hwaro_result`는 `ok=false,status="canceled",note="job canceled (terminal)"`으로 터미널 정리. 세션 재사용 시 `typescript` 응답은 `session_typescript`에서 읽음.
  - 도구 6종(render/status/result/wait/snapshot/cancel), 서버 instructions 갱신.
- **검증 헬퍼**: `examples/mcp_agentloop.rs`(`AGENTLOOP` 21체크, Python/jq 0), `smoke_agentloop.sh`. `examples/mcp_client.rs` 도구 수 6.
- **tear 계약**: `tear/lib/contracts.mjs` `script()`(h) + `tear/contract/script.tear.ts` — 런타임/파싱 사용자 `line:column`, `script_timeout_ms=150` `TimeoutExceeded`+데몬 생존, `typescript:true` 렌더, 스냅샷/load_session 필드 보존·재제출, `script_timeout_ms=0` `bad_params`. 총 6파일 8계약.
- **문서**: `README.md`, `stage3/README.md`, `AGENTS.md`, `docs/design/webgpu-daemon-design.md` §9~§10, `docs/research/tear-integration.md`, `docs/research/tear/07-contract-suite.md`, `docs/design/agent-loop-plan.md`, `docs/research/psychoscript-0.10.0-api.md`.

## 최종 게이트 (메인 재실행, 수정 반영 후)

| 명령 | 결과 | 핵심 출력 |
|---|---|---|
| `cargo test --release` | 통과 | `51 passed; 0 failed` (기존 42 + 신규 9: 진단 포맷 1, store 3, preview 5) |
| `cargo build --release --bins --examples` | 통과 | 신규 코드 경고 0 (`cargo check --example mcp_agentloop` clean; 기존 코드 dead_code 경고 다수는 기존 것) |
| `bash smoke_agentloop.sh` | 통과 | `AGENTLOOP SMOKE OK pass=21 fail=0`; progress 예: `count=2 progress=[0, 2] total=2 polls=6`; 스냅샷 재제출 `typescript=true` |
| `bash smoke_mcp.sh` | 통과 | `MCP SMOKE OK pass=10 fail=0 frames=48 mp4_md5=aad847a858c42ead5cfe277df2d9ea18 mp4_bytes=78573 fps=24/1` (불변) |
| `bash smoke_stage10.sh` | 통과 | `STAGE10 SMOKE OK` (MCP10 `pass=14 fail=0`, contact sheet md5 `b0998f86…` 불변) |
| `bash smoke_stage11.sh` | 통과 | `STAGE11 SMOKE OK` (22프레임 결정론·음성 18/18; HD 1080p md5 `1830b4d1da2478a91f75a713dd2a2b74`, render_ms 125/127 avg 126) |
| `bash smoke_pbr9.sh` | 통과 | `PBR9 SMOKE OK` (음성 6종 포함) |
| `bash smoke_gltf7.sh` | 통과 | `GLTF7 SMOKE OK` |
| `bash regress.sh` | 통과 | `BASELINE OK (4)` (kit/gltf/postfx/texlight PNG·MP4 md5 불변) |
| `bash tear/run.sh --node` | 통과 | `TEAR CONTRACT OK (8)`; h/script: timeout failed `TimeoutExceeded 150ms` + 데몬 생존, runtime `2:7 ExecutionFailure`, parse `1:7 ParseError`, TS done 2프레임, snapshot/load 보존·재제출 done, bad_params |
| `bash tear/run.sh` (tear CLI) | 통과 | @anomaly/tear 0.3.0 npm 설치(ignored `node_modules`) 후 `PASS test: 6 tests, 6 passed, 0 not (3616ms)`, `TEAR CONTRACT OK (8)`, `hwarod-script` PASS 1/1 |
| `git diff --check` | 통과 | clean |

로그: `stage3/run/main2_*.log`, `stage3/run/main_*.log`(ignored).

## 검수 기록 (reviewer: `opencode-go/hy4-flash`, 읽기 전용)

- **리뷰어 판정**: 1차 `미검증`(셸 제한으로 명령 실행 불가, 정적 대조만) · 지적 3건(low). 2차 `검증됨`(정적 대조) · 신규 지적 0건.
- **1차 지적과 처리**:
  1. `src/mcp.rs` 세션 재사용 시 `typescript` 응답이 요청 인자 기본값(false)으로 나옴 → `src/main.rs` `submit`에 `session_typescript` 추가, `mcp.rs`가 그 값을 사용, `mcp_agentloop` 재제출 검사에 `typescript=true` 확인 추가.
  2. `smoke_mcp.sh` 헤더 주석 5 tools → 6 tools.
  3. `tear/lib/contracts.mjs`(`seven`)·`tear/run.mjs`(`all seven`) 주석 → `eight`.
- **메인 추가 수정**:
  - `hwaro_wait` 진행 알림이 `last_progress.max(frames_done)+1`로 1씩 부풀고 `total`도 증가하는 버그 → `progress=frames_done`, `total=frames_total`, 첫 상태 + `frames_done` 증가 시에만 발송으로 수정. 테스트에 `total==2·ends_at_total` 검사 추가.
  - `mcp_agentloop.rs` 미사용 `Instant` import 제거.
  - 관련 문서(plan/README) 진행 규칙 문구 정렬.

## 변경 파일

- 수정: `stage3/Cargo.toml`, `stage3/Cargo.lock`, `stage3/src/{engine,main,mcp,store}.rs`, `stage3/examples/mcp_client.rs`, `stage3/smoke_mcp.sh`, `stage3/tear/{lib/contracts.mjs,run.mjs,run.sh}`, `README.md`, `stage3/README.md`, `AGENTS.md`, `docs/design/webgpu-daemon-design.md`, `docs/research/tear-integration.md`, `docs/research/tear/07-contract-suite.md`
- 신규: `stage3/src/preview.rs`, `stage3/examples/mcp_agentloop.rs`, `stage3/smoke_agentloop.sh`, `stage3/tear/contract/script.tear.ts`, `docs/design/agent-loop-plan.md`, `docs/research/psychoscript-0.10.0-api.md`, `docs/review/agent-loop-2026-12-16.md`
- 기존 baseline·GLB 픽스처·기존 scene js는 수정 없음. 커밋·푸시 없음.

## 미검증 / 한계

- `max_steps`(50M)·`max_heap_bytes`(256MiB)·`max_output_bytes`/`max_result_bytes`/`max_source_bytes`는 API 사실·코드·단위 수준이며 e2e로 전부 소진 검증하지 않았다(시간 초과만 e2e).
- 기본 `script_timeout_ms=30000`(ThreadCpu)이 1080p 480프레임 장면의 VM CPU 시간을 충분히 덮는지는 미측정(Stage 12 실측 필요). `Clock::ThreadCpu` 실측은 macOS(M1)만.
- `hwaro_wait`는 stdio 단일 루프라 대기 중 `notifications/cancelled`를 읽지 못한다(`timeout_ms`로 우회; 클라이언트 연결 종료 시 서버는 반환 시점에 정리).
- `attach: "full"`은 1080p PNG 전체를 base64로 실어 응답이 커질 수 있다(의도된 옵트인, 기본은 small).
- 이번 회차 미실행 기존 스모크: `smoke_gltf8/gltfext/gltfhard/gltf/multitex/scenefinish/texlight/postfx/kit` 등 전부는 아니고 위 게이트만 실행했다(Stage 11 스모크가 다수 경로를 포함; 기존 `smoke`/`smoke_gltf`/`smoke_texlight`는 `run/` 삭제 때문에 이전부터 미실행).
- tear CLI 실측을 위해 ignored `stage3/tear/node_modules`에 @anomaly/tear 0.3.0을 npm 설치했다(추적 파일 아님; 새 환경에서는 네트워크 설치 필요). 저장소의 `stage3/tear/package-lock.json`은 base 커밋부터 `/tmp/tear-smoke/package-lock.json` 심볼릭 링크로 존재(이번 작업에서 건드리지 않음).
