# tear × 안D 데몬 — 2026-12-13 판정 갱신

- 기준일: **2026-12-13**
- tear 커밋: `380ee4d2637bb2a185b26533f826d40b7c16b417` (dev 브랜치, 클론 `/tmp/tear-src-new`)
- baku 커밋: `71d6d64a724e1c0be3f35e0e8adb74b3c043f412` (depth-1, 클론 `/tmp/baku-src`)
- 선행 조사(무수정, 인용만): `docs/research/tear/00-facts.md` `01-engine.md` `02-smoke.md` `03-fit.md` `04-risk.md` `05-opencode.md` `06-plan.md` — 2026-12-10, 우리 실측 포함.
- 안D 설계 정본: `docs/design/webgpu-daemon-design.md` (2026-12-13, 이 저장소).
- 이 문서의 역할: 12-10 판정을 **뒤집지 않고 기준만 옮긴다**. 새 조사는 "안D 데몬이 그 기준을 처음으로 충족하는가" + baku의 실사용 패턴 + 통합 설계.
- **2026-12-16 갱신**: 계약 스위트가 8종이 되었다(`TEAR CONTRACT OK (8)` — `contract/script.tear.ts` + `lib/contracts.mjs` `script()`, PsychoScript 0.10 `line:column`·`script_timeout_ms` `TimeoutExceeded`+데몬 생존·erasable TypeScript·스냅샷 `typescript`/`script_timeout_ms` 보존·`script_timeout_ms=0` `bad_params`). node 경로(`bash tear/run.sh --node`)와 tear CLI 경로(`bash tear/run.sh`, @anomaly/tear 0.3.0 npm 설치 후) 모두 실측 검증: 6/6 test files, 8 contracts, CLI 3616ms, `TEAR CONTRACT OK (8)`. 상세는 `docs/design/webgpu-daemon-design.md` §9와 `docs/research/tear/07-contract-suite.md`.

인용 규약: **모든 사실에 file:line** — `tear file:<경로>:<행>` = tear 커밋 클론, `baku file:<경로>:<행>` = baku 커밋 클론, `이 저장소 file:<경로>:<행>` = agent-chat.

## ① 왜 이번에는 다른가 — 12-10 판정 기준과 안D 데몬의 충족 (기존 docs/research/tear/ 7파일 인용: "이미 비동기·동시성이 있는 앱에만 값을 낸다" — wgpu 비동기 완료·VM 감시·잡 큐·다중 표면·스냅샷 경쟁 대응표)

기존 결론 전문: `이 저장소 file:docs/research/tear/06-plan.md:5` **"tear는 좋은 도구지만 우리 셋 중 어디에도 지금은 안 맞는다."** 근거 문장 `06-plan.md:31`: 비동기가 **한 프로세스 안**에 있고, 그 코드를 **직접 실행**할 수 있고, 버그가 **가끔 나야** 한다. 재판단 트리거 `06-plan.md:44-50`도 같은 세 조건.

12-10이 배제한 사유와, 안D 데몬에서 그 사유가 성립하는지의 대응표:

| 12-10 배제 사유 (근거) | 안D 데몬의 해당 지점 (근거) | 성립? |
|---|---|---|
| "동기 코드에는 아무것도 못 한다" — cairn `appendEntry`가 전부 동기 fs (`06-plan.md:26`) | wgpu 제출은 비동기 완료다: 렌더-투-텍스처 → 버퍼 리드백 → PNG (`이 저장소 file:docs/design/webgpu-daemon-design.md:33`), 잡 큐·진행·복구·자원 중재는 데몬 한 프로세스 안(`webgpu-daemon-design.md:32`). 순서를 고를 await 지점이 구조적으로 존재 | **설계상 성립 / 실측 미확인** |
| "프로세스 간 경합은 재현 못 한다" — in-process 호스트는 한 프로세스만 본다 (`06-plan.md:27`) | 안D의 경합 대상(잡 큐·세션·웜업·스냅샷/롤백·자원 중재)이 **데몬 1프로세스 내부**(`webgpu-daemon-design.md:32`, `:67`) | **성립** (단 ffmpeg 자식 인코딩 경계는 여전히 tear 밖 — ④) |
| "권한·SIP 앱에는 주입이 안 된다" — fermat (`03-fit.md:36`) | 안D는 우리가 빌드하는 Rust 바이너리이고 cargo 테스트 대상(`webgpu-daemon-design.md:10`, `:65`) — 주입 대상이 아니라 호스트 그 자체 | **성립** (실 주입 실측은 미확인) |
| "비동기·채널이 없으면 모델링할 것이 없다" — meari 0건 (`03-fit.md:23`) | VM 감시 예산 + 데몬 스레드 + 잡 큐(`webgpu-daemon-design.md:34`, `:32`) | **성립** |
| 다중 표면(surface) 단위 계약이 없다 | 인터페이스 4표면 daemon/session/render/artifact 준용(`webgpu-daemon-design.md:16`), Stage 2의 웜 데몬·세션·MCP 서피스(`:67`) | **성립** |
| 스냅샷·롤백이 없어 상태 경쟁을 못 만든다 | 씬 = 코드+데이터+시드+해시 스냅샷(`webgpu-daemon-design.md:41`), VM 스냅샷은 데이터 전용으로 조건부 가능(`:51`) | **성립(조건부)** — 살아있는 핸들은 저장 거부(`:51`) |

**판정: 안D 데몬은 12-10이 세운 세 조건을 처음으로 만족하는 우리 프로젝트다.** 단 이 충족은 *구조 판정*이고, wgpu 비동기 완료를 tear 호스트가 실제로 스케줄한 실측은 아직 없다 → `미확인`(Stage 0/2에서 확인). 12-10의 "우리 셋(cairn·meari·fermat)은 아니다"는 **유지**된다.

## ② 제작사 본인의 실증 — baku의 ba-tear

baku는 tear 제작사(anomaly)의 WebGPU/Blender 렌더 데몬이고, 그 안에 **실제 tear 통합 크레이트**가 있다. 12-10 조사는 이걸 못 봤다(우리 셋만 봤다).

- 통합 크레이트: `baku file:tear/Cargo.toml:37` — `tear-pbt = { git = ..., rev = "3b20f144..." }`, 워크스페이스 **밖**(baku 루트 `tear/`).
- 테스트 수집: `baku file:tear/src/main.rs:27-38` `Vec<Box<dyn ErasedTest>>`, 어댑터 `baku file:tear/src/harness/apptest.rs:278` `impl<T: AppTest> Test`.
- tear 스킬 미사용: baku에 `skills/` 디렉터리 없음.
- **가상 클록·스케줄러 미사용**: `scheduler`/`next_timer_ns`/clock 사용 grep 0건 → 결정론 주입(shim) 없이 **실 데몬 자식 프로세스를 그대로 구동**.
- tear가 실제로 찾은 버그(같은 4종): `baku file:crates/ba-daemon/tests/rs15_jobs_contract.rs:3`, `rs15_job_order.rs:3`, `warm_cold_render.rs:3`, `baku file:crates/ba-daemon/tests/cli_params.rs:1`.
- 무관 확인: RunWatch/Budget/Suspender는 `baku file:crates/ba-commands/src/handlers/script.rs`에만 등장, tear와 접점 없음.

**설계적 의미(핵심)**: 제작사는 자기 데몬에 tear를 붙일 때 **가상 클록도, StepScheduler도, det shim도 쓰지 않았다.** 그들이 잡은 것은 ⑴ **잡 계약**(rs15_jobs_contract), ⑵ **잡 순서**(rs15_job_order), ⑶ **웜/콜드 렌더 동등성**(warm_cold_render), ⑷ **CLI 파라미터**(cli_params) — 넷 다 "데몬을 자식 프로세스로 띄워 결과를 계약으로 비교"하는 층이다. 즉 12-10이 tear의 힘으로 본 "실행 순서 지배(`00-facts.md` 엔진 구조 절)"는 **후순위**이고, 실무 가치는 계약·순서·웜/콜드·파라미터에서 먼저 나왔다. 통합 모드 요약: **실 데몬 자식 프로세스 / 가상 클록 0**.

(주의: baku는 GPL 클린룸 대상 — 코드 미참조 원칙 유지, `이 저장소 file:docs/design/webgpu-daemon-design.md:76`.)

## ③ 우리 통합 설계 — baku 방식 준용 (Stage 2부터)

- 착수 시점: Stage 0(VM→wgpu 왕복 1프레임 PNG)·Stage 1은 렌더 왕복 검증이라 tear 무관(`webgpu-daemon-design.md:64-65`). **Stage 2**(웜 데몬·세션·MCP 서피스·스냅샷/롤백·자원 중재, `:67`)부터 붙인다.
- 첫 표적은 baku와 같은 순서: ⑴ 잡 계약(성공/부분 실패/취소의 응답 스키마) ⑵ 잡 순서(큐 삽입 순서·우선순위·재시도) ⑶ 웜/콜드 렌더 동등성(같은 씬 → 같은 PNG 해시) ⑷ CLI·MCP 파라미터 파싱. 각각 baku가 찾은 `rs15_jobs_contract`/`rs15_job_order`/`warm_cold_render`/`cli_params`와 동형.
- 모델 위치: tear의 Rust 호스트 경로 — `tear file:crates/tear-host/src/test.rs:115` `pub trait Host`, `:546` `pub trait Test`, 서빙은 `tear file:crates/tear-host/src/serve.rs`. 최소형 예제 `tear file:examples/counter/src/main.rs`.
- **필수 seam 3개(이것만 지키면 나머지는 데몬 자유)** — "자식 프로세스로 결정론적 구동 가능한 데몬":
  1. **고정 토큰**: 호출마다 발급/검증되는 토큰이 테스트 재현 토큰과 분리되고, 환경변수로 주입 가능해야 한다. tear는 호스트 환경을 그대로 넘길 수 있다(`tear file:web/book/src/content/docs/reference/cli.mdx:178` `TEAR_PASSTHROUGH_ENV`, `:`174 `TEAR_CALL_TIMEOUT_MS`).
  2. **고정 포트/소켓**: MCP·HTTP 표면이 고정 포트를 받아야 한다. tear는 소켓 다이인 경로를 제공한다(`cli.mdx:269` `--listen`/`TEAR_SOCKET`), 뷰어도 `--port N`을 받는다(`tear file:web/book/src/content/docs/mbt/visualizer.mdx:89`).
  3. **임시 디렉터리 플래그**: 출력·기록 경로를 인자로 받아야 한다. tear는 `ctx.record_dir`를 호스트에 넘긴다(`tear file:crates/tear-host/src/erased.rs:29`, `tear file:crates/tear-host/src/test.rs:66`) — 우리 데몬은 `--out-dir`/`--record-dir` 한 쌍으로 대응.
- 구동 방식: `tear file:crates/tear-run/src/host_link/process.rs:1066` `HostCommand::new("bun").with_det(...)` — 자식 프로세스로 임의 커맨드를 띄우는 경로가 이미 있다. 우리는 `bun` 대신 데몬 바이너리를 넣는다(det는 끈다 = baku와 동일).
- async 순서 선택은 **선택 사항**: 앱이 자기 실행기에서 `StepScheduler::pick(&tasks)`를 호출하는 구조(`tear file:web/book/src/content/docs/mbt/hosts.mdx:291-293`, `tear file:examples/fiber-race/src/lib.rs:93-110`). 안D는 1차에서 이걸 쓰지 않는다(baku도 안 씀). 쓸 여지가 있는 곳은 자원 중재(동시 렌더 1)·세션 스냅샷 롤백 경쟁.

## ④ 경계 — tokio 비지원·시스템 모드 노드 불가·StepScheduler는 선택(baku도 안 씀)

- **tokio ready queue 미노출**: "Tokio 같은 ready queue를 노출하지 않는 런타임용 in-process hook은 정책상 미제공, StepScheduler/EffectHostScheduler로 자체 스케줄 호스트가 답" → `tear file:web/book/src/content/docs/project/roadmap.mdx:66`. `tear-pbt`도 "doesn't schedule tasks", 시간·경합은 mbt 영역 → `tear file:crates/tear-pbt/README.md:118-120`. (12-10 기록의 `README.md:100` "Tokio crate not provided"는 행 번호가 틀렸다 — 같은 클론 재확인 결과 정확한 위치는 `:118-120`.)
- **시스템 모드(Rust 데몬은 노드 불가)**: `*.system.ts` + `test({hosts, links, services})`(`tear file:web/book/src/content/docs/mbt/systems.mdx:30`)의 어댑터는 JS/Effect/Cloudflare/browser뿐(`mbt/adapters.mdx:316`). Rust는 노드가 아니라 **호스트**로만 참여 → 안D는 "시스템"이 아니라 "단일 호스트 + 자식 프로세스"로 검증한다.
- **StepScheduler는 선택**: ③의 근거대로 baku도 미사용. 우리가 쓰지 않아도 계약·순서·웜/콜드 테스트는 성립.
- **클록·전송**: `next_timer_ns`·전송 계층·스케줄러는 전부 호스트가 직접 구현/주입. 우리 데몬은 자체 클록을 쓰고, tear에는 넘기지 않는다(가상 클록 0 모드).
- **ffmpeg/MP4 구간 제외**: 인코딩은 자식 프로세스(`webgpu-daemon-design.md:33`)라 tear 호스트 밖 → MP4 동등성은 tear가 아니라 해시 비교 스크립트로.
- **macOS 하드닝/SIP 한계**(`04-risk.md`)는 안D에 해당 없음(자체 바이너리), 단 실측 미확인.

## ⑤ tgpu-lite JS 헬퍼 검증 — TS PBT 경로 (④근거 + 이 머신 12-10 스모크 실측 인용: @anomaly/tear 0.3.0 darwin-arm64 설치·구동 확인)

데몬 통합(③)과 **별개 레인**. 안D에서 JS로 남는 것은 에이전트가 쓰는 kit 헬퍼(`webgpu-daemon-design.md:34-35`)이고, 이건 tear의 TypeScript PBT로 직접 검증할 수 있다.

- TS 진입점: `tear file:web/book/src/content/docs/pbt/typescript.mdx:67-75` bun 최소형(`propTest`+`property`+`gen`), 제너레이터 `:164` `gen.float64`, `:171` `gen.array`, `:175` `gen.tuple`, `:176` `gen.record` — kit 인자(vec/mat·시드·해상도) 합성에 그대로 맞는다.
- 러너 어댑터: Vitest/Jest/node:test `pbt/typescript.mdx:57-60`.
- 실측 근거(이 머신 12-10, `02-smoke.md`): `npm install --save-dev @anomaly/tear` 35초·취약점 0(`:8`), 네이티브 바이너리 `@anomaly/tear-cli-darwin-arm64` 자동 선택(`:12`), `npx tear init shop`(`:18`), `--plant-bug`로 2스텝 반례(`:27-32`), `--fixed --runs 50` PASS(`02-smoke.md` §5).
- 버전 어긋남: npm 배포 `0.3.0` vs 저장소 HEAD `0.3.1`(`02-smoke.md:11`; 이번 커밋에서도 `tear file:npm/tear/package.json:3` = `0.3.1`).
- 12-10 미실행 항목 중 하나가 `--record`+`tear view`(`02-smoke.md:68`) → 이번에 사용 조건만 소스로 확정(⑥).
- 주의: kit 헬퍼가 GPU를 직접 부르는 순수 JS라면 TS PBT로 충분하고, 왕복 1프레임(VM→wgpu) 검증은 Rust 호스트 경로(③)가 맡는다. 둘을 한 모델에 섞지 않는다.

## ⑥ 요구사항·라이선스 (남은 확인 2건 결과로 완성)

- **라이선스 확정(확인 1)**: `tear file:LICENSE:1` = `MIT License`, `:3` = `Copyright (c) 2026 Anomaly`. `tear file:npm/tear/package.json:6` = `"license": "MIT"`. 루트 `Cargo.toml`에 `license` 키 없음(grep 0). → **MIT 단일**. 12-10 `00-facts.md`의 "MIT OR Apache-2.0" 표기는 이 커밋 기준 **정정 대상**.
- **npm 배포 형태**: `@anomaly/tear` `0.3.1`(`package.json:2-3`), `files`(`:162`)에 스킬·문서 포함, optionalDependency `@anomaly/tear-cli-darwin-arm64` `0.3.1`(`:173`), Node `>=18`(`:20`).
- **툴체인**: 개발 기준 Rust 1.98 / Bun 1.4 / Swift 6.2.3, Kotlin은 JDK 17+·Gradle 8.11+(`tear file:web/book/src/content/docs/start/installation.mdx:35`). Rust 호스트는 cargo 경로(`installation.mdx:99`), `tear doctor`가 cargo/bun/node/swift/java/adb/simctl/**ffmpeg** 프로브(`:127`, `:272`), 프리빌트는 SHA-256 검증 후 설치(`:96`).
- **macOS ARM64 det shim 기본 on**: `installation.mdx:241`(앞선 세션 수집) — 기본값이며 `TEAR_DET`/`--no-namespaces`로 조절(`tear file:web/book/src/content/docs/reference/cli.mdx:160`, `:176`). 우리는 baku처럼 **끈다**.
- **`tear view` 사용 조건 확정(확인 2)**:
  - 재생 대상은 `tear test ... --record <DIR>`가 만든 녹화 폴더다(`cli.mdx:39`, `visualizer.mdx:24-31`). 폴더에는 `manifest.json`(스텝·스냅샷·아티팩트·페이싱, `visualizer.mdx:27`)와 오프라인 플레이어가 들어간다.
  - **로컬 호스트 테스트도 녹화된다**: `*.tear.ts`, Rust 크레이트, `--host` 모두 `ctx.record_dir`(Rust `record_dir`)를 받는다(`visualizer.mdx:31`, `crates/tear-host/src/test.rs:66`). → 안D 데몬 녹화는 시스템 모드 없이 가능.
  - `tear view <DIR>` 재생, `--info`/`--info --json` 요약(`visualizer.mdx:54`), `--explore` 라이브 트리(`visualizer.mdx:100` — 로컬 호스트·Rust 크레이트·`--host` 포함).
  - **ffmpeg은 `--video`에서만 필요**: `--video <OUT.mp4>`가 ffmpeg를 단일스레드 `-bitexact`로 호출(`visualizer.mdx:89`), ffmpeg는 선택 프로브(`cli.mdx:477`). 재생·`--info`에는 불필요.
  - `--port N`/`--no-open` 고정 포트 옵션(`visualizer.mdx:89`) — ③의 seam 2와 일치.
- **미확인**: `--record`+`tear view` 실제 실행(12-10에서도 미실행, `02-smoke.md:68`). 안D 데몬을 tear Rust 호스트로 실제 구동한 결과. 종료코드 2·3(`02-smoke.md:63`).

## 출처

- tear 커밋 `380ee4d2637bb2a185b26533f826d40b7c16b417` (2026-12-13, dev, `/tmp/tear-src-new`)
- baku 커밋 `71d6d64a724e1c0be3f35e0e8adb74b3c043f412` (2026-12-12, depth-1, `/tmp/baku-src`)
- 기존 조사(무수정 인용): `docs/research/tear/00-facts.md`~`06-plan.md` (2026-12-10)
- 안D 설계: `docs/design/webgpu-daemon-design.md` (2026-12-13)
- 기준일: **2026-12-13**
