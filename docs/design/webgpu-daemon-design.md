# baku형 WebGPU 데몬 설계 v2 — 안D 채택 (구 headless-TypeGPU 안 대체)

- 기준일: 2026-12-13 · 작성: 메인(설계) · 방향 결정: 사용자가 안D(완전 baku 복제) 확정
- 대상 하드웨어: MacBook Air M1 (Metal GPU 필수 — llvmpipe arm64 부재, 조사 근거 §6)
- 이전 버전: `headless-typegpu-design.md` (안B 본선 — **폐기, 참조용 보존**)
- 조사 근거: `docs/research/`의 baku-architecture-reverse.md · headless-webgpu-landscape.md · typegpu-headless-feasibility.md + psychoscript-crate-api.md(작성 중)

## 0. 결론 — 이제 만드는 것

baku의 구조를 WebGPU로 옮긴 **Rust 데몬**: 에이전트는 Psychoscript(confined JS VM)로 씬을 짜고, Rust가 wgpu(Metal)로 렌더해 PNG 시퀀스·MP4·컨택트시트·JSON을 반환한다. 언어 비율은 baku와 같은 결(약 90%+ Rust, ffmpeg·에이전트 JS 제외) — 단 baku와 달리 엔진 개조가 필요 없다: wgpu는 처음부터 라이브러리라 baku의 가장 어려운 층(Blender 라이브러리화 18,853줄 패치 + ba_shim C ABI 61함수)이 **통째로 소멸**한다. 이것이 안D의 규모감 근거다.

## 1. 목표·비목표

목표
- 에이전트가 confined JS(Psychoscript)로 씬/렌더 코드를 던지면 웜 데몬이 실행해 아티팩트 반환: PNG 시퀀스, H.264 MP4, 컨택트시트, 결과 JSON.
- 인터페이스: CLI + MCP (baku 4표면 준용: daemon/session/render/artifact).
- 언어 비율 목표: Rust = 데몬·프로토콜·엔진·인코딩 전부. JS = 에이전트 코드·kit 정의만.

비목표 (v1 대비 변경 표시)
- **TypeGPU/TS 코드 직접 실행 — 안D에서 제외됨.** TypeGPU는 이제 아키텍처 참조(API 형상·문화)로만 기여.
- Blender 대체(모델링·리깅·베이킹), 브라우저 자동화, 다중 GPU 렌더팜, 상용화.

## 2. 방향 전환 기록

- 2026-12-13: 메인 권고 안B(Node+dawn.node) → 사용자가 안D 선택. 근거: 언어 비율·Psychoscript 재사용·baku 충실도를 TypeGPU 실행 가능성보다 우선.
- 회귀 조건(중요): **Stage -1/0에서 Psychoscript 통합 가정(§4)이 무산되면 안B'(Rust 셸 + Node 렌더 워커)로 회귀** — 프로토콜·스냅샷 설계는 안D와 공유라 전환 비용이 낮다.
- DECISIONS.md 반영 대기(이 세션 쓰기 범위 밖): "안B 폐기, 안D 채택, 회귀 조건 포함" 1건.

## 3. 아키텍처 (안D)

계층:
- **데몬(Rust)**: 웜업·세션·잡 큐·진행·복구·스냅샷·자원 중재. 엔진 독점은 액터 1스레드 패턴 준용(baku `ba-daemon/src/lib.rs:282`).
- **엔진(wgpu, Rust)**: Metal 백엔드, 렌더-투-텍스처(캔버스 불필요) → 버퍼 리드백 → PNG(`image` 크레이트) → ffmpeg(자식) → H.264 MP4.
- **에이전트 VM(Psychoscript, Rust 안에 내장)**: ambient access 0 + watcher 예산(자체 감금 — Node 권한 모델 구상은 폐기). MIT 의존.
- **kit API 층**: VM에 주입하는 JS 호출면 — 아래 원칙.

API 설계 원칙 (baku의 전략 복제):
- baku는 새 언어를 발명하지 않고 **기존 API(bpy)를 VM에 미러링**했다. 우리의 "기존 API"는 **WebGPU JS API 형상(navigator.gpu 계열)**이다 — WebGPU/TypeGPU 문서로 학습한 에이전트의 지식이 그대로 이전되도록.
- 2층 구성: ① **core** — WebGPU JS API 미러(버퍼·텍스처·파이프라인·렌더/컴퓨트 패스. 기계적·안정적), ② **kit** — 씬 편의(카메라·변환·트윈·메시·재질). 장대(장기 공사)는 이 kit 층이다 — baku의 bpy 매핑에 해당.
- 수학: Rust 측 `glam`이 담당, JS에는 vec/mat 프리미티브만 노출(wgpu-matrix를 JS로 싣는 대신). GSAP은 confined VM 실행이 미확인(아마 불가) → 트윈·이징은 kit 층 기본 제공.
- 스냅샷: 씬 = 코드 + 데이터 + 시드 상태파일 + 해시(baku `snapshot.rs:1-8` 패턴 준용).

버리는 것(baku의 Blender 전용 4): libbaku 패치 · ba_shim C ABI · .blend diff · RNA 계층.

## 4. Psychoscript 통합 — 확정 (치명 경로 통과)

역조사 완료(`docs/research/psychoscript-crate-api.md`, file:line 근거 60건, 기준일 2026-12-13). 가정 5건의 결과:
1. **op 주입 — 확인됨.** `Runtime::globals(runtime.rs:529)` + `Extension(extension.rs:21-46)` + `HostFunction::{new:1323, direct:1333, new_async:1347}`. baku 실증: `ba-commands/src/handlers/script.rs:1780-1791,2711`. `global_object`은 Rust 쪽에서 panic(`runtime.rs:647-651`) — 전역은 확장으로만.
2. **JS 범위 — 확인됨.** 현대 strict JS, test262 19,802 pass/실패 0(`README.md:465`), TypedArray/ArrayBuffer 전종 지원(`SharedArrayBuffer` 없음, 뷰당 10MB 상한 `interpreter-support.md:676-696`), `export`는 parse error.
3. **감금 실체 — 호스트 계층과 분리됨.** "ambient 0"은 호스트가 준 전역 외 차단이지만 `Date`는 기본 OS 시계(`runtime.rs:700-703`) — `DisabledRandom/ClockProvider`(`providers.rs:111,166`)로 꺼야 감금 강도 유지. watcher 예산은 psychoscript API가 아니라 **호스트가 구현하는 계층**(baku `RunWatch+Budget`, `script.rs:1753-1774,1913-1931`, GPU 대기 제외 `:1925`) → 예산·감독 계층은 우리가 Rust로 짠다.
4. **VM 스냅샷 — 조건부 가능.** `Session::save:97` → `Runtime::resume:890/resume_bytes:895`, `from_bytes/to_bytes(lib.rs:131)`. 단 **살아있는 토큰(핸들)이 있으면 거부**(`host_function.rs:341-352`) → 스냅샷은 데이터 전용(코드+데이터+시드)으로 설계 — 5절 스냅샷 모델과 일치, GPU 핸들은 저장 전 정리.
5. **라이선스 — MIT 확인**(`Copyright (c) 2026 Anomaly`, `LICENSE:1-3`), 버전 0.9.0, crates.io 게시는 baku `Cargo.lock:872,907`로 간접 확인.

**새 설계 제약 2건(반영):**
- a. **GPU 리드백은 자체 구축.** `psychoscript-gpu` 확장은 캔버스 리플레이 전용(`apply(&[Arg],&[u8])`, `MAP_READ/mapAsync/compute` grep 0건) → 렌더-투-텍스처→버퍼→PNG op 계층은 우리가 짠다 — Stage 0의 실제 내용.
- b. **대용량 통로**: 무복사는 동기 direct + `HostCtx::bytes_mut(session.rs:687)`, 뷰당 10MB 상한 → 리드백은 청크 단위.

**판정: 안D 통합 경로 열림.** Stage 0 합격 기준(VM→wgpu 왕복 1프레임 PNG) 유지.

## 5. 단계 계획 (안D)

| 단계 | 내용 | 합격 기준 | 실패 시 |
|---|---|---|---|
| Stage -1 (진행 중) | Psychoscript 크레이트 API 역조사 | op 주입 경로·JS 범위 확인 | 안B' 회귀 평가 |
| Stage 0 | 스파크: Rust 데몬 최소 + wgpu Metal + VM에 core op 대표 3종 주입 → 텍스처 1장 PNG | M1 Air에서 VM→wgpu 왕복 1프레임 | 안B' 회귀 |
| Stage 1 | core API 최소면 + 프레임 N장 → MP4 + CLI | 120프레임 MP4 1개, 반복 안정 | — |
| Stage 2 | 웜 데몬·세션·MCP 서피스·스냅샷/롤백·자원 중재(8GB: 동시 렌더 1·텍스처 상한) | MCP 잡 3종 왕복, 크래시 후 복구 1회 | — |
| Stage 3 | kit 층(카메라·트윈·메시·재질) — 장기 공사 | 에이전트가 kit만으로 씬 완성 | 범위 축소 지속 |

> Stage 3 완료(2026-12-13). Stage 4(회귀 게이트·재질 v2·2데몬 동시성)는 [`stage4-plan.md`](stage4-plan.md)가 정한다.
> Stage 4 완료(2026-12-14). Stage 5(장면 완성도: 스페큘러·HDR 마감·그림자)는 [`stage5-plan.md`](stage5-plan.md)가 정한다.
> Stage 5 완료(2026-12-14). Stage 6(glTF 실전 확장: 머티리얼·임베드 텍스처·노드 애니메이션)은 [`stage6-plan.md`](stage6-plan.md)가 정한다.
> Stage 9 완료(2026-12-15). Stage 9(opt-in GGX PBR·4광원·절차적 hemisphere IBL·PBR BLEND 정렬·MASK 그림자)는 [`stage9-plan.md`](stage9-plan.md)가 정한다.

## 6. 리스크·미확인

- §4의 5건 — 문서 작성 시점 미확인, 역조사 단위가 판명.
- wgpu Metal 헤드리스: 라이브러리 주 용도라 리스크 낮음(단 M1 Air 실측은 Stage 0).
- 통합 메모리 8GB **추정** — 확인 필요, 텍스처 상한 측정 후 조정.
- ffmpeg 설치 여부 미확인 — 없으면 ffmpeg-static 대응.
- GPL 재확인: baku 코드는 전 구간 미참조(클린룸). psychoscript(MIT)·wgpu(MIT/Apache-2.0)는 의존 사용.
- baku 미확인 5건(부록 C)은 Stage 2 샌드박스·스냅샷 설계 전 재조사.

## 7. 폐기·보존

- 폐기: 안B(Node+dawn.node+TypeGPU 본선)·Node 권한 모델 구상 — 회귀 시 안B'(Rust 셸+Node 워커) 형태로 부활 가능(프로토콜·스냅샷·자원 중재 설계는 안D와 공유).
- 보존: 안B 조사 문서 3건 + v1 설계(`headless-typegpu-design.md`) — 회귀 조건 판단용.
- DECISIONS.md 항목(승인 대기): "2026-12-13 headless-TypeGPU 프로젝트 안B 폐기 → 안D 채택. 회귀 조건: Psychoscript op-주입 통합 무산 시 안B'."

## 8. 절차 기록

- 방향 전환 경로: 조사 3단위 → v1 설계(안B 권장) → 사용자 안D 확정 → v2(본 문서) + Psychoscript 역조사 병행.
- 검증: v2 저장 worker wc/grep/md5 + 메인 직접 재독(88줄·절 9개·md5 6ffc639d…)으로 확정 완료(2026-12-13).
- 2026-12-13 추가: §9 tear 검증 전략 — 조사 단위 2회(실패→재시도 성공) + 메인 니들 점검 10/10 + §4 근거 21건. 섹션 9개→10개.

## 9. 검증 전략 — tear (2026-12-13 추가)

조사: `docs/research/tear-integration.md`(96줄·근거 21건) + 사용자 기존 실측 `docs/research/tear/` 7파일(2026-12-10).

- **도입 판정: 한다.** 사용자 12-10 판정 기준 "tear는 '이미 비동기·동시성이 있는 앱'에만 값을 낸다"를 이 데몬이 처음 충족 — wgpu 비동기 완료·VM 감시/예산·잡 큐·다중 표면(CLI+MCP)·스냅샷 경쟁.
- **통합 모드: baku 방식 준용.** baku `ba-tear` 크레이트(워크스페이스 밖)는 실 데몬을 **자식 프로세스로 구동**(가상 클록·StepScheduler 0건 사용). tear가 찾은 baku 테스트 = 잡 계약·잡 순서·웜/콜드 렌더·CLI 파라미터(`ba-daemon/tests/rs15_*.rs`, `warm_cold_render.rs`, `cli_params.rs`) — 우리 Stage 2가 같은 곳에서 시작.
- **필수 seam(경감):** 가상 클록·스케줄러 추상은 **선택으로 강등**(baku도 미사용). 필수는 "자식 프로세스로 결정론적 구동 가능한 데몬" — 고정 토큰·포트·임시 디렉터리 플래그뿐.
- **경계:** Rust 데몬은 tear 시스템 모드 노드 불가(어댑터 JS/Effect/Cloudflare/browser만). tokio 비지원(roadmap 정책상 in-process hook 미제공) — in-process 결정론 포기로 우회. 라이선스 **MIT 단일**(12-10 기록 "MIT OR Apache-2.0"은 정정). `tear view` 재생은 ffmpeg 불필요, `--video`만 필요.
- **Stage 3 병행:** tgpu-lite JS 헬퍼는 TS PBT(bun)로 검증 — 이 머신에서 @anomaly/tear 0.3.0 darwin-arm64 구동 실측 있음(12-10 스모크).
- **계약 목록(8종, 2026-12-16 갱신):** a 잡 순서·동시성 1 · b 결정론 · c 웜/콜드 동등 · d 파라미터(bad_params) · e cancel · f snapshot save→load→재렌더 · **g concurrency** — 살아있는 소켓(`SOCKET IN USE`)·사용 중 root(`ROOT IN USE`)는 exit 2로 거부하고 unlink하지 않으며, 죽은 소켓·죽은 pid는 회수한다. 서로 다른 root+sock의 2데몬 동시 렌더는 프레임 md5가 직렬 참조와 동일하다 · **h script**(2026-12-16) — 런타임/파싱 오류의 사용자 `line:column`·kind, `script_timeout_ms` 초과 시 `TimeoutExceeded`와 데몬 생존, erasable `typescript:true` 장면 렌더, 세션 파일·`load_session`의 `typescript`/`script_timeout_ms` 보존과 재제출, `script_timeout_ms=0` → `bad_params`. 파일 수는 6개(`contract/*.tear.ts`)이고 판정 문자열은 계약 수 8을 센다 — `TEAR CONTRACT OK (8)`.

## 10. OpenCode 퍼스트 표면 (2026-12-13 추가)

사용자 확정: "이거 만들 때 opencode에서 사용하기 편하게 해줘" — 소비자를 OpenCode 세션으로 정의한다. §1의 "CLI + MCP"에서 **MCP가 1등 표면**이고 CLI는 개발·디버깅용 2등이다.

- **MCP 서버 모드**: `hwaro mcp` (stdio). 도구 6종(2026-12-16) — `hwaro_render`(Psychoscript 0.10 소스+파라미터→job id; 선택 `typescript`·`script_timeout_ms` 1..=600000) · `hwaro_status`(job id→진행) · `hwaro_result`(job id→산출물 경로+미리보기 `attach: full|small|none`, 기본 small) · **`hwaro_wait`**(종료까지 폴링, 선택 `timeout_ms` 1..=3600000, `_meta.progressToken`이 있으면 `notifications/progress` 발행, done은 `hwaro_result`와 같은 페이로드+waited_ms/polls/progress_notifications) · `hwaro_snapshot`(save/load, `typescript`·`script_timeout_ms` 포함) · `hwaro_cancel`. `hwaro_result`/`hwaro_wait`는 contact_sheet(없으면 첫 `frame_*.png`)을 full=원본 바이트 또는 small=최대 변 512px 정수 박스 평균 이미지 블록(base64 표준·줄바꿈 없음)으로 반환하고 `structuredContent.attach` 메타를 붙인다; 취소 잡은 `ok=false, status=canceled, note="job canceled (terminal)"` 터미널. baku 4표면 준용은 그대로.
- **등록 DX**: `hwaro mcp --print-config` — opencode.jsonc의 `mcp.servers.hwaro` 블록(`{"type":"local","command":["<hwaro 절대경로>","mcp"]}`)을 그대로 출력해 붙여넣기만 하게 한다. opencode.ai/docs/mcp-servers/ 스키마(2026-12-13 확인). 연결 확인은 `opencode mcp list`.
- **SKILL.md 배포**: `~/.config/opencode/skills/hwaro/SKILL.md` — "렌더·영상·프레임·씬" 의도에서 세션에 자동 로드. 주입 op 치트시트·스냅샷 패턴·docs/ 포인터를 담는다. Stage 3 키트와 같이 갱신.
- **저장소 AGENTS.md**: 이 저장소 안 세션의 작업 규칙(빌드·검증·Stage 포인터). Stage 0과 함께 생성 — 구현 시작 전부터 OpenCode 안에서 개발 경험이 일관된다.
- **seam 공유**: MCP 구동 플래그(고정 토큰·포트·임시 디렉터리)는 §9 tear 통합의 자식-구동 seam과 동일 규칙을 쓴다 — 테스트성과 감금이 한 설정으로 동시에 확보된다.
- **Stage 배치**: MCP 도구는 Stage 2(감독·프로토콜)에서, SKILL.md·AGENTS.md는 Stage 0~1에서 먼저.
- **Rune 결과 카드(스펙 확인 후 확정)**: 세션 UI의 `ui outline`로 렌더 완료 미리보기(상태·경로·컨택트시트)를 띄운다. outline의 이미지·비디오 임베드 여부는 미확인 — MCP 결과 포맷 설계 시 원문 확인해, 미지원이면 경로+통계 카드로 강등한다. (2026-12-13 사용자 승인 반영) — 2026-12-14 확인: rune MCP 네임스페이스 도구 18종 전수조사에서 결과 카드 전용 도구 없음(browser_* 10·knobs_* 3·open_* 3·settings_* 2만). `ui outline`은 채팅 마크다운 문법(rune-ui 스킬이 정본)인데 본 CLI 환경에 그 스킬 미설치(로드 실패 실측)라 원문을 공식 저장소(anomalyco/opencode-rune dev 브랜치 `skills/rune-ui/SKILL.md`, 2026-12-14 fetch)에서 직접 확인: outline 카탈로그는 **frames·rows·chat threads·key-value facts·statuses·controls** — **이미지·비디오 위젯 없음** → 렌더 완료 카드는 **경로+통계 강등안 확정**(컨택트시트·MP4는 파일 경로로 표기). plugin-spec의 `UiImageProps`·`ui.video`는 Luau 앱 패널 전용이라 이 경로에 무관. 원문 사본: `docs/research/rune-ui-outline.md`.
- **2026-12-14 등록 완료**: `opencode mcp add hwaro --global`(전역 opencode.jsonc 반영 확인) + stdio 초기화 프로브 ready 실측(`hwaro mcp` 배너: pid·sock·JSON-RPC 2.0) + 본 세션 Code Mode 카탈로그에 hwaro 네임스페이스 반영.
