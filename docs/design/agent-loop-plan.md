# 에이전트 루프 업그레이드 계획 — PsychoScript 0.10.0·실행 상한·MCP wait/미리보기

- 기준일: 2026-12-16
- 작업 트리: `/Users/heojeongho/.local/share/opencode/worktree/e49238/agent-loop` (브랜치 `feat/agent-loop`, 기준 `ab3493f` = Stage 11)
- 근거: baku 공개 릴리스 노트 v0.5.0~v0.7.1(소스 미참조) + `docs/research/psychoscript-0.10.0-api.md`(2026-12-16) + 기존 `docs/research/tear-integration.md`·`docs/research/typegpu-kit-fit-2026-12-15.md`
- 사용자 지시(2026-12-16): 앞선 조사 보고의 추천 묶음(① PsychoScript 업그레이드+실행 상한/오류, ② `hwaro_wait`+결과 이미지 첨부)을 그대로 진행하고, PsychoScript 업그레이드를 tear 계약 스위트로도 확인한다.
- 선행 설계 정본: `docs/design/webgpu-daemon-design.md` §4(Psychoscript 통합)·§9(검증 전략 tear)·§10(OpenCode MCP 표면)
- Stage 12(티저 최종 캐릭터·1080p·오디오)는 `teaser` 워크트리의 별도 작업이므로 건드리지 않는다.

## 1. 목표와 완료 기준

### 1.1 목표

1. **① PsychoScript 0.10.0 업그레이드 + 실행 상한/오류 위치**
   - `psychoscript = "=0.10.0"`, `psychoscript-std = "=0.8.0"` (crates.io 2026-12-16 확인; 둘은 서로 짝).
   - 장면 원문의 `line:column`을 보존한다: 프렐루드 줄 수를 `CompileOptions::line_offset`으로 보정하고, 진단은 `kind`·`line:column`·`message`·`suggestions`를 읽기 쉽게 포맷한다(디버그 덤프 `{diagnostic:?}` 제거).
   - 스크립트 실행에 명시적 `Limits`를 건다: `Clock::ThreadCpu`(호스트 렌더 작업은 예산에서 제외), 기본 `timeout_ms=30000`(장면별 `params.script_timeout_ms` 1..=600000으로 조정), `slice_ms=5000`, `max_steps=50_000_000`, `max_heap_bytes=268435456`(256 MiB), `max_output_bytes=1048576`(1 MiB), `max_result_bytes=65536`, `max_source_bytes=1048576`.
   - 옵트인 erasable TypeScript: `hwaro_render.typescript=true` → 세션에 `typescript: bool`로 저장(데이터 전용 스냅샷 포함). 기존 세션 JSON과 기본 스크립트 동작은 불변(필드 없으면 false).
   - 무한 루프 스크립트가 렌더 워커를 영구 점유하지 않는다: 상한 초과 잡은 `failed`가 되고 데몬·다음 잡은 생존한다. 취소 플래그가 이미 켜진 잡은 기존 `canceled` 정리 경로를 유지한다.
2. **② MCP `hwaro_wait` + 결과 이미지 미리보기**
   - 새 도구 `hwaro_wait`: `job`, 선택 `timeout_ms`(1..=3600000, 없으면 종료까지 대기), 선택 `attach`. 잡이 `done`이면 `hwaro_result`와 같은 결과 페이로드를 반환하고, 실패/취소는 터미널 상태를, 타임아웃은 `ok=true, done=false, timed_out=true`와 현재 상태를 반환한다.
   - 클라이언트가 요청 `params._meta.progressToken`을 주면 대기 중 `notifications/progress`(progressToken·progress·total·message)를 보낸다. `progress=frames_done`, `total=frames_total`이며 첫 상태에서 1회, 이후 `frames_done`이 증가할 때만 보낸다(단조 증가·total 초과 없음).
   - `hwaro_result`(및 `hwaro_wait`의 done 결과)에 `attach: "full" | "small" | "none"`(기본 `small`). 원본 소스 이미지는 `contact_sheet`가 있으면 그것, 없으면 `frames_dir`의 첫 `frame_*.png`. `full`은 원본 PNG 바이트 그대로, `small`은 최대 변 512px로 결정론적 박스 평균 축소(원본이 512px 이하면 원본 재사용). 이미지는 MCP `content`의 두 번째 블록 `{type:"image", data:base64, mimeType:"image/png"}`로, 메타데이터는 `structuredContent.attach`로 반환한다. `none`은 이미지 블록 없음. 실패/비완료 잡에는 첨부하지 않는다.
   - `hwaro_result`의 취소 잡 처리를 터미널로 정리한다: `status="canceled"`, `ok=false`, `isError=true`, note `"job canceled (terminal)"`.
   - 도구 설명·서버 `instructions`·README를 새 표면에 맞게 갱신하고 MCP 클라이언트 도구 수 검사(5→6)를 갱신한다.
3. **tear 계약 확인**
   - 기존 tear 계약 7종(`stage3/tear/run.sh --node`와 tear CLI `stage3/tear/run.sh`)을 업그레이드된 데몬에서 전부 통과시킨다.
   - 새 계약 `script`(h): 스크립트 `line:column` 진단(파싱·런타임), `script_timeout_ms` 초과 시 `TimeoutExceeded`와 데몬 생존, `typescript:true` 장면 성공, 스냅샷에 `typescript`/`script_timeout_ms` 보존을 tear 계약 스위트에 추가한다(node 드라이버 + `contract/script.tear.ts` 래퍼, 실패 시 테스트 가능한 경로만 유지).
4. **문서**
   - `docs/design/webgpu-daemon-design.md` §10(도구 6종·wait/attach)·§9(계약 8종) 갱신, `stage3/README.md`·`README.md`·`AGENTS.md` 현재 상태 갱신, `docs/research/tear-integration.md`/관련 조사에 기준일·계약 수 반영.
   - 검수 기록 `docs/review/agent-loop-2026-12-16.md`(메인이 reviewer 결과 반영).

### 1.2 배제 범위

- baku 소스 미참조(릴리스 노트·crates.io 공개 API만).
- Stage 12 자산·기존 baseline/GLB 픽스처/기존 스모크 스크립트(도구 수 검사 등 신규 표면에 필요한 최소 수정 제외) 수정 금지. 기존 `regress.sh` 4씬 PNG/MP4 md5와 `smoke_mcp` MP4 md5 불변.
- 렌더 파이프라인·WGSL·픽셀 동작 변경 없음. `attach`만 PNG 미리보기를 읽는다.
- 프리렌더 lint, reference 이미지 비교, 잡 결과 캐시, 파이프라인 캐시, 실패 잡 아티팩트 삭제, 오디오 검증은 이번 범위 밖(후속 후보).
- 커밋·푸시는 사용자가 직접 한다.

## 2. 세부 설계

### 2.1 PsychoScript 실행(engine.rs / main.rs / store.rs)

- `Session`에 `#[serde(default, skip_serializing_if = "is_false")] pub typescript: bool` 추가. `load_session`·`create_session`·`load_glb` 경로의 Session 생성부를 갱신한다.
- `Params`/`ParamsOverride`에 `#[serde(default, skip_serializing_if = "Option::is_none")] pub script_timeout_ms: Option<u64>` 추가. `Params::validate`: `script_timeout_ms`가 있으면 1..=600000 범위. `merged`에서 덮어쓰기. MCP `hwaro_render` 입력에 `script_timeout_ms`, `typescript` 스키마 추가(둘 다 선택, 하위 호환).
- `run_script(engine, code, typescript)`:
  - `Runtime::make().extension(Hw{...}).limits(Limits{...})` (`Clock::ThreadCpu` 포함).
  - `program_text = format!("{PRELUDE}\n{code}")`; `prelude_lines = PRELUDE.matches('\n').count() as u32 + 1`.
  - `runtime.compile_with(&program_text, &CompileOptions::new().typescript(typescript).line_offset(prelude_lines))` → 실패 시 `format_diagnostic`. 성공 시 `runtime.program(&compiled, &ProgramOptions::new().typescript(typescript))` → `program.run()`.
  - `outcome.log_lines()`(0.10.0은 `Vec<String>`), `outcome.warnings`는 `psychoscript warning ...` 로그 줄로 추가, `outcome.truncated`면 잘림 경고 1줄 추가.
  - `outcome.result`가 `Err(diag)`면 `Err(format_diagnostic(&diag))`; `Interrupted`는 기존 문구 유지.
  - 진단 포맷: `psychoscript failed at {line}:{col} ({kind}): {message}`(위치 없으면 `psychoscript failed ({kind}): {message}`), `suggestions`가 있으면 ` [hint: ...]`를 덧붙인다. 기존 스모크가 검사하는 메시지 substring(`hw: ...`, `intentional failure` 등)은 그대로 포함된다.
- `main.rs`: `run_script(&engine, &session.script, session.typescript)`. 기존 `cancel.load` 분기·`finish_canceled` 순서 불변.
- 단위 테스트(engine.rs `mod tests`): 진단 포맷(위치 있음/없음·hint), `Params` 범위 검증·merge/serde(기존 JSON에 필드 없음→None/false), PRELUDE 줄 수로 사용자 1행 오류가 1:col이 되는지 e2e(가벼운 가짜 엔진 없이 `run_script`을 실행할 수 있으면 GPU 필요; 가능한 범위만 단위, 나머지는 MCP/스크립트 e2e).

### 2.2 MCP wait/progress/attach (mcp.rs, preview.rs, sheet.rs)

- `tools_call(state, params, out)`로 stdout writer를 전달한다. 도구 결과 `Ok(payload)`에 이미지 블록을 붙일 수 있게 `(payload, Option<Value> image_block)` 또는 attach 후처리.
- `hwaro_wait` 구현:
  - `_meta.progressToken`: `params.get("_meta").and_then(|m| m.get("progressToken"))`.
  - 25ms 간격으로 `daemon_call(state, {"op":"status","job_id":...})` 폴링. 첫 상태와 `frames_done` 증가 시 `notifications/progress` 한 줄(`progress=frames_done`, `total=frames_total`)을 stdout에 쓰고 flush.
  - `timeout_ms` 있으면 시작 시각 기준으로 초과 시 타임아웃 페이로드 반환(현재 프레임/상태 포함). 없으면 터미널까지 대기.
  - 터미널 `done`: `result_payload`(hwaro_result와 공유하는 빌더) + `waited_ms`·`polls`·`progress_notifications`. `failed`: 기존 실패 페이로드 + 대기 필드. `canceled`: 터미널 취소 페이로드.
  - `hwaro_result`와 동일하게 `attach` 처리(기본 `small`).
- `preview.rs`(신규 모듈, `main.rs`에 `mod preview;`):
  - `AttachMode`(`full`/`small`/`none`) 파싱(오류 문구 `attach must be full|small|none`).
  - 소스 선택: 결과 페이로드의 `contact_sheet.path`가 파일이면 `contact_sheet`, 아니면 `frames_dir`(없으면 `artifacts_dir`)에서 정렬된 첫 `frame_*.png`.
  - `full`: 원본 PNG 바이트·치수. `small`: 최대 변 512px; 원본이 더 작으면 원본 재사용; 크면 RGBA 디코드(`engine::decode_png`)→정수 박스 평균→PNG 인코딩(인메모리). SHA/결정론적.
  - base64 인코더(표준 알파벳·줄바꿈 없음) 내장, 단위 테스트 포함. `structuredContent.attach` 메타: `mode, attached, source, path, width, height, bytes, source_width, source_height, scaled, (reason)`.
  - `none`: `attach: {mode:"none", attached:false, reason:"attach disabled"}`, 이미지 블록 없음. 첨부할 이미지가 없으면 `attached:false, reason:"no preview image"`.
- tool_defs: `hwaro_wait` 추가, `hwaro_result`/`hwaro_wait` `attach` enum·기본값 문서화, `hwaro_render` `typescript`/`script_timeout_ms` 추가, 서버 `instructions` 갱신. `mcp_client.rs` expected tools 6개·`hwaro_wait` 포함으로 갱신(스텝 수 10 유지).

### 2.3 검증 헬퍼·스모크

- `stage3/examples/mcp_agentloop.rs`(신규, Rust only·python3/jq 0):
  - `mcp <hwarod> <root>`: 격리 root에서 `hwarod mcp` stdio 구동.
    1. `initialize` instructions에 `hwaro_wait`/`attach` 포함, `tools/list` 6개·hwaro_wait 스키마 확인.
    2. `hwaro_render`(`typescript:true`, `script_timeout_ms: 10000`, 640×360 2프레임) → `hwaro_wait`(`_meta.progressToken`, `attach:"small"`)로 대기. 진행 알림 1개 이상·progress 단조·최종 done, 결과 필드·이미지 블록(base64 디코드 PNG 시그니처/IHDR 치수 = attach 메타, 최대 변 ≤512, content[0] 텍스트 유지) 확인.
    3. 같은 잡 `hwaro_result` `attach:"full"`: 이미지 바이트 == `frame_0000.png` 원본(또는 contact_sheet가 있으면 그것) 및 `attach:"none"` 이미지 블록 없음, 잘못된 attach는 isError.
    4. 런타임 오류(3행 throw) → `hwaro_wait` failed·isError, error에 `3:`·`ExecutionFailure`·메시지 포함; 파싱 오류(2행) → `2:`·`ParseError`.
    5. 무한 루프+`script_timeout_ms:150` → failed, error에 `TimeoutExceeded`·`150`, 데몬 생존 후 정상 잡 done.
    6. `script_timeout_ms:0` → bad_params 거부.
    7. 스냅샷 save→load 후 `typescript:true`·`script_timeout_ms` 보존, 로드 세션 재제출 성공.
    8. 짧은 `hwaro_wait timeout_ms` 대기 시간 초과(`timed_out:true`, `done:false`) 확인(긴 잡 하나를 `hwaro_cancel`로 정리).
  - `png <path>` 보조(치수 확인용)는 기존 예제처럼 최소 유틸리티로.
- `stage3/smoke_agentloop.sh`: python3/jq 0. `cargo build --release --bins --examples` → `mcp_agentloop mcp target/release/hwarod run/agentloop_root` → 실패 시 로그 tail·exit 1, 성공 시 마지막 줄 `AGENTLOOP SMOKE OK pass=... fail=0`. 데몬 소켓 정리 검사.
- 기존 `smoke_tear`: `stage3/tear/contract/script.tear.ts` + `lib/contracts.mjs` `script()` 계약 추가. `run.sh` 주석의 계약 수(6파일 8계약) 갱신. tear 설치는 기본 경로(`tear test`)와 node 폴백(`--node`) 모두 검증 시도; 설치 불가 시 node 경로 실측만 기록하고 tear TS 래퍼는 미검증으로 표기.
- 기존 `stage3/smoke_mcp.sh`의 `mcp_client` 출력 기대값(도구 수 등)만 갱신, MP4 md5 불변 확인.

### 2.4 tear 계약 'script' (h)

검사 항목(격리 데몬 1개, node/tear 동일 로직):
1. `create_session`(`script_timeout_ms=150`, `while(true){}`, frames=1) → submit → status failed, error에 `TimeoutExceeded`; 이어서 정상 contract 장면 렌더가 done(데몬 생존).
2. 런타임 오류 스크립트(사용자 2행 throw) → failed, error에 `2:`와 메시지; 파싱 오류(1행) → `1:`와 `ParseError`.
3. `typescript:true` + 타입 주석이 있는 contract 장면 → done·프레임 생성.
4. `typescript:true`, `script_timeout_ms=5000` 세션 파일에 두 필드가 보존되고, `load_session` 후 재제출해도 done(md5는 원본과 동일하지 않아도 status/frame count 확인 가능; 같은 scene이면 동일).
5. `script_timeout_ms=0` create_session → `bad_params`.
판정 detail은 관측값(오류 문자열·frames·status 등)을 기록, 실패 시 errs.

## 3. 변경 파일(예상)

- 코드: `stage3/Cargo.toml`, `stage3/Cargo.lock`, `stage3/src/engine.rs`, `stage3/src/main.rs`, `stage3/src/mcp.rs`, `stage3/src/preview.rs`(신규), `stage3/src/store.rs`, `stage3/examples/mcp_agentloop.rs`(신규), `stage3/examples/mcp_client.rs`
- 계약/테스트: `stage3/smoke_agentloop.sh`(신규), `stage3/tear/lib/contracts.mjs`, `stage3/tear/contract/script.tear.ts`(신규), `stage3/tear/run.sh`
- 문서: `docs/design/agent-loop-plan.md`(이 문서), `docs/research/psychoscript-0.10.0-api.md`, `docs/design/webgpu-daemon-design.md`, `docs/research/tear-integration.md`, `docs/research/tear/07-contract-suite.md`, `docs/review/agent-loop-2026-12-16.md`, `README.md`, `stage3/README.md`, `AGENTS.md`

## 4. 합격 기준·검증 명령

```sh
cd /Users/heojeongho/.local/share/opencode/worktree/e49238/agent-loop/stage3
cargo test --release                  # 기존 42 + 신규 단위테스트 전부 통과
cargo build --release --bins --examples
bash smoke_agentloop.sh               # AGENTLOOP SMOKE OK pass=N fail=0 (python3/jq 0)
bash smoke_mcp.sh                     # MCP SMOKE OK pass=10 fail=0, mp4 md5 aad847a8…/78573B 불변
bash smoke_stage10.sh                 # STAGE10 SMOKE OK
bash smoke_stage11.sh                 # STAGE11 SMOKE OK
bash regress.sh                       # BASELINE OK (4)
bash tear/run.sh --node               # TEAR CONTRACT OK (8)
bash tear/run.sh                      # tear CLI 경로도 TEAR CONTRACT OK (8) (@anomaly/tear 0.3.0 설치 후)
git diff --check
```

- 기존 부정 테스트(18/18, 10/10 등)가 기대 substring을 검사하므로 오류 포맷 변경 뒤에도 전부 통과해야 한다. 실패 시 기존 substring을 보존하도록 포맷을 조정한다.
- 통과하지 못한 항목·미설치로 못 돈 게이트는 그대로 "미검증"으로 기록한다.

## 5. 리스크·미검증(예상)

- `Clock::ThreadCpu`는 macOS 스레드 CPU 시계를 읽는다(`thread_clock`); 미지원 플랫폼에서는 wall-clock 폴백(공식 문서). 실측은 이 M1/macOS만.
- `max_heap_bytes`/`max_steps`/출력 상한은 단위·문서 근거이고 e2e로 전부 소진하지 않을 수 있다(특히 heap 256MiB는 테스트 비용상 생략 가능, 미검증 표기).
- 1080p 480프레임 장면의 총 VM CPU 시간은 미측정(기본 30s가 충분한지는 teaser Stage 12 실측 필요).
- `hwaro_wait`는 stdio 단일 루프라 대기 중 `notifications/cancelled`를 읽지 못한다(클라이언트가 연결을 끊거나 timeout_ms 사용). `timeout_ms`로 우회 가능.
- tear CLI 경로는 @anomaly/tear 0.3.0 npm 설치(ignored `node_modules`) 후 실측 완료(2026-12-16). 새 환경에서는 npm 설치가 필요하다(네트워크 의존).
- 이미지 `full`은 1080p PNG 전체 base64로 큰 응답을 만들 수 있다(의도된 옵트인; 기본은 `small`).
