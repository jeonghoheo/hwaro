# PsychoScript 0.10.0 API 사실 조사 (2026-12-16)

- 기준일: **2026-12-16**
- 대상: crates.io `psychoscript` **0.10.0**, `psychoscript-std` **0.8.0** (crates.io API + 배포 크레이트 타르볼 `psychoscript-0.10.0.crate`, 951,110 bytes)
- 배경: baku 공개 릴리스 노트 v0.7.0(2026-12-16)의 "scripts and meshes: PsychoScript 0.10.0 — line:column errors, erasable TypeScript, compile/render excluded from budget" 항목을 hwaro(Stage 11, psychoscript `=0.9.0`)에 적용하기 위한 최소 API 확인. baku 소스는 참조하지 않는다.
- 표기: `crate:` = psychoscript-0.10.0 크레이트 안 상대 경로.

## 1. 가용성·의존성

- crates.io `GET /api/v1/crates/psychoscript`: max/newest **0.10.0** (yanked=false). 최근 버전: `0.10.0, 0.9.1, 0.9.0, 0.8.1, ...`.
- `psychoscript` 0.10.0: `edition = "2024"`, `rust-version = "1.99.1"`, MIT, features default `compiler, locale, preserve-order`. 현재 머신 `rustc 1.100.0`로 요구 버전 충족.
- `psychoscript-std` 0.8.0: 의존성 `psychoscript ^0.10` → 0.9.0/0.7.0 짝을 0.10.0/0.8.0으로 함께 올린다.
- hwaro 코드는 `psychoscript_std`를 직접 참조하지 않지만(Cargo.toml 선언만), 의존성 짝을 맞춰 함께 갱신한다.

## 2. 실행·진단 API 변경점

### 2.1 Limits (`crate:src/diagnostic.rs`)

`pub struct Limits` 필드:
- `timeout_ms: Option<u64>` — 활성 시간 예산 초과 시 `TimeoutExceeded`.
- `max_output_bytes: Option<usize>` — 결과·로그 출력 상한(기본 동작은 결과를 문자열로 자름).
- `max_result_bytes: Option<usize>` — 결과 JSON 자체 상한, 초과 시 `ResultLimitExceeded`(로그는 `max_output_bytes`로만 제한).
- `max_heap_bytes: Option<u64>` — 도달 가능 힙 상한 초과 시 `MemoryLimitExceeded`.
- `max_value_depth: Option<usize>` — 기본 256.
- `max_source_bytes: Option<usize>` — 기본 256 KiB (`DEFAULT_MAX_SOURCE_BYTES`).
- `clock: Clock` — `Wall`(기본) 또는 `ThreadCpu`(스레드 CPU 시간; 호스트 작업은 제외, 호스트 호출 wall 시간만큼 빼고 계산).
- `slice_ms: Option<u64>` — 호스트 대기 없이 한 번에 계산할 수 있는 최대 시간, 초과 시 `SliceExceeded`.
- `max_steps: Option<u64>` — 루프 back-edge·함수 호출·잡당 스텝; 초과 시 `StepExceeded`. `None`이면 인터프리터 루프 추가 비용 없음.
- `max_objects`, `max_strings`, `max_array_length` — 기본값 각각 2,000,000 / 4,000,000 / 10,000,000 (`LIMIT_CEILING` 이하).
- `names: LimitNames` — 제한 오류 메시지에 노출할 설정 이름(선택).

검증: `Runtime::limits`는 0·범위 밖 값에 panic(참조 구현의 RangeError에 대응). `Runtime::limits(limits)`로 실행기 전체에 적용.

### 2.2 컴파일·라인 오프셋·TypeScript (`crate:src/runtime.rs`, `src/run.rs`)

- `Runtime::compile_with(&self, code: &str, options: &CompileOptions) -> Result<Compiled, Diagnostic>`.
- `CompileOptions::new().typescript(bool).line_offset(u32)`:
  - `typescript(true)`: erasable TypeScript(타입 제거) 모드.
  - `line_offset(lines)`: 프렐루드 등 앞에 붙인 줄 수를 진단 보고 시 뺀다(`line.saturating_sub(line_offset).max(1)`; `crate:src/run.rs:1428-1439`). 컴파일 오류의 코드 프레임/위치와 런타임 스택/호스트 호출 위치에 적용(`SourceCode.line_offset`).
  - 선택 `positions(PositionMap)`은 lowered 소스 위치 매핑용(우리 사용 안 함).
- `Runtime::program(code, &ProgramOptions)`는 `Code`로 `&Compiled`를 받는다(`impl From<&Compiled> for Code`). `Runtime::compile_with` 결과를 넘기면 line_offset이 유지된다.
- `ProgramOptions::new().typescript(bool)`, `ProgramOptions::bindings(...)`, `ProgramOptions::run_id(...)`. 0.9.0과 달리 program 경로에는 line_offset 옵션이 없으므로 `compile_with` → `program(&compiled, ...)` 조합이 필요하다.
- `Runtime::program_lines(first, last)`: 소스 중 "프로그램 본문" 줄 범위(프렐루드 내부 오류를 가장 가까운 프로그램 프레임에 귀속) — 별도 선택 사항.

### 2.3 실행 결과 (`crate:src/runtime.rs`, `src/program.rs`, `src/lib.rs`)

- export: `Clock`, `CompileOptions`, `Limits`, `Diagnostic`, `DiagnosticKind`, `Interrupted`, `ProgramOptions`, `Program`, `Compiled`, `Code`, `Outcome` 등.
- `Outcome { result: Result<Data, Diagnostic>, warnings: Vec<Diagnostic>, logs: Vec<HostString>, truncated: bool, metadata: Data }`.
  - `outcome.log_lines() -> Vec<String>` (0.9.0의 `&[&str]` 반복 변환과 달리 소유 String 벡터).
  - `Outcome::json() -> Result<serde_json::Value, Diagnostic>`.
- `Program::run() -> Result<Outcome, Interrupted>` (동일).
- `Diagnostic { kind: DiagnosticKind, message: HostString, location: Option<(u32,u32)>, suggestions: Vec<HostString> }`.
  - `message_lossy() -> String`, `suggestions_lossy() -> Vec<String>`.
  - `Diagnostic`은 `Debug`만 있으므로 사람이 읽을 포맷은 호스트가 만든다.
  - `DiagnosticKind`는 `TimeoutExceeded, SliceExceeded, MemoryLimitExceeded, StepExceeded, ResultLimitExceeded, ObjectLimitExceeded, StringLimitExceeded, ExecutionFailure, ParseError, UnsupportedSyntax, InvalidDataValue, Host(...), Truncated`.
- 컴파일 오류(`ParseError`)의 `message`에는 이미 메시지·코드 프레임·`<program>:line:col`이 들어 있고 `location`도 `Some((line,col))`이다. 런타임 오류(`ExecutionFailure`)는 `message`에 예외 메시지, `location`에 발생 위치가 들어간다.
- 0.10.0 릴리스 노트(baku v0.7.0): "Compiling builtins and rendering no longer spend the script's execution budget." — `Clock::ThreadCpu`에서 동기 호스트 호출 시간은 예외(`crate:src/cpu.rs`), `Compile time`은 `self.start` 설정 이후라 예산 밖(`crate:src/vm.rs:2256` 이하).

## 3. hwaro 적용 판단(메인, 추론)

- `Runtime::make().extension(...).limits(Limits{..})`만으로 무한 루프/과도 실행을 제한할 수 있고, `compile_with(...line_offset(prelude_lines))`로 프렐루드 줄 수를 보정하면 사용자 스크립트 `line:column`이 그대로 노출된다.
- 렌더·호스트 호출 시간은 `Clock::ThreadCpu`에서 제외되므로 장시간 프레임 렌더가 스크립트 CPU 예산을 소모하지 않는다. 단 `ThreadCpu`는 호스트 호출 wall 시간을 CPU에서 빼되 10배 backstop이 있다(`WAIT_BACKSTOP=10`).
- (`crates.io` 2026-12-16 확인; 로컬 크레이트 타르볼은 작업용 임시 폴더에만 두고 저장소 미추가.)
