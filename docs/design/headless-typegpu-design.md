# headless TypeGPU 데몬 설계 (작업명: tgpu-daemon)

- 기준일: 2026-12-13 · 작성: 메인(설계 단위 — 사용자 지정)
- 대상 하드웨어: MacBook Air M1 (Apple silicon, Metal GPU. 통합 메모리 8GB 추정 — 미확인)
- 조사 근거: `docs/research/baku-architecture-reverse.md` (396줄) · `headless-webgpu-landscape.md` (9,873B) · `typegpu-headless-feasibility.md` (158줄) — 전 단위 검증됨
- 원 요청: "baku는 headless Blender잖아. TypeGPU headless 버전을 만들고 싶어. 필요하면 리버스엔지니어링. 러스트로 할 수 있다면."

## 0. 결론 세 줄

1. **아키텍처는 baku에서, 코드는 못 베낀다.** baku는 GPL-3.0-or-later(Blender in-process 링크)라 코드 복사 금지 — 이식 가능 패턴 13개만 명세로 클린룸 채택. psychoscript(MIT)는 의존으로 쓸 수 있다.
2. **엔진은 Rust wgpu가 아니라 Node + npm `webgpu` 0.6.2(dawn.node, Metal 백엔드) + TypeGPU `initFromDevice()`다.** TypeGPU 자체 CI가 이 조합(Node 24 + dawn.node)으로 헤드리스 GPU 테스트를 돌린다 — 업스트림 실증 경로. wgpu→JS 브릿지는 유지 실패 전례(archived 2026-09-24)로 기각.
3. **"러스트로?" — 셸 패턴은 러스트가 맞지만 v1 구현은 Node다.** 프로토콜을 baku 스펙대로 먼저 고정하면 셸만 나중에 Rust로 이식 가능(에이전트 표면 무변경). 순수 Rust 전면안(안D)은 TypeGPU 자산을 버리는 대가라 기본 기각.

## 1. 목표·비목표

목표
- 에이전트가 TypeGPU/TS 코드나 지시를 던지면 **웜 데몬**이 브라우저 없이 실행해 아티팩트를 반환: PNG 프레임 시퀀스, H.264 MP4, 컨택트시트, 결과 JSON.
- 인터페이스: CLI + MCP (baku의 4표면 준용: daemon/session/render/artifact).
- 실행 환경: M1 Air. Metal 실 GPU 필수 — CPU 폴백 경로 없음(§2 근거).

비목표
- Blender 대체(모델링·리깅·베이킹 아님), 브라우저 자동화 팜, 다중 GPU 렌더팜, 상용 서비스화.

## 2. 조사 판정

| 단위 | 산출물 | 판정 | 비고 |
|---|---|---|---|
| baku 아키텍처 역설계 | `docs/research/baku-architecture-reverse.md` | 검증됨 | 7항목 file:line 근거, 396줄 |
| 서버사이드 WebGPU 지형 | `docs/research/headless-webgpu-landscape.md` | 검증됨 | AI모드 신선도 확정 불가 → 원문 대조 보완 표기 |
| TypeGPU 헤드리스 조건 | `docs/research/typegpu-headless-feasibility.md` | 검증됨 | 1차 실패(연구 세션 쓰기 도구) → worker 접근 변경, 1회 재시도 성공(§8 절차 준수) |

핵심 사실 (원문 대조, 기준일 2026-12-13):
- TypeGPU `initFromDevice({ device })` 디바이스 주입 지원 · `configureContext({canvas})`는 선택적 → 렌더-투-텍스처는 캔버스 불필요 (`packages/typegpu/src/core/root/init.ts` L396-419, L749)
- TypeGPU CI 실증: Node 24 + npm `webgpu` 0.6.2 (dawn.node) + Lavapipe로 헤드리스 실행 (`.github/workflows/test-gpu.yml`)
- npm `webgpu` 0.6.2 (2026-10-02, Dawn node plugin, backend=metal) 활성 · wgpu 계열 `@sylphx/webgpu` archived 2026-09-24
- llvmpipe/Lavapipe 코드생성 대상 x86/x86-64/ppc64le → arm64 CPU 렌더 문서 근거 없음 → M1은 Metal 경로만
- Deno WebGPU는 `--unstable-webgpu` 유지 (v2.9.9) · Playwright 헤드리스는 별도 shell 바이너리("expect different behavior") → 실 Chrome 바이너리 `--headless` 필요
- baku: 엔진 독점 액터 1스레드(`ba-daemon/src/lib.rs:282`) · 길이prefix JSON + protocol=4 + 선택 토큰(`framing.rs:1-15`, `server.rs:359-375`) · 스냅샷=완전 상태파일+데이터블록 해시(`snapshot.rs:1-8`) · psychoscript =0.9.0 MIT, ambient access 0 + watcher 예산(`script.rs:1263-1281`)
- `@typegpu/gl` + headless-gl: headless-gl은 WebGL2 지원하나 HeadlessCanvas≠OffscreenCanvas + 비적합 → 조합 불가(결합 추론)
- TypeGPU PR #3558 (open, 2026-12-11) "Load TypeGPU in headless Chrome without a bundler" — 안C 폴백의 실현 가능성 단서
- blender-mcp ★38,661(2026-12-08 활성) · rust-blender-mcp 0.5.5(darwin-arm64) — 둘 다 Blender에 결박

## 3. 후보 4안 비교 — "Baku가 아니라 뭘로"의 답

| | 안A Rust 전면 (Rust+wgpu+JS VM) | **안B Node 셸 + dawn.node (권장)** | 안C headless Chrome | 안D baku 완전 복제 (Rust+wgpu+psychoscript) |
|---|---|---|---|---|
| 엔진 | wgpu (Rust) | dawn.node → Metal | Chrome WebGPU → Metal | wgpu (Rust) |
| TypeGPU 실행 | 직접 불가 — wgpu→JS 풀 API 브릿지 필수 | **TS 그대로 네이티브 실행** | 페이지에서 실행 | 불가 — psychoscript는 confined JS일 뿐 |
| 실측 근거 | 유지 실패 전례: @sylphx/webgpu archived | 업스트림 CI 동일 경로 | WebGPU 플래그 미확인 | TypeGPU 자산 상실이라 기각 |
| 무게/속도 | 최대·느림 | 중간·빠름(단일 언어 TS) | 중간+브라우저 프로세스·디버그 원격 | 최대 |
| 역할 | 기각 | **본선** | 안B 차단 시 폴백 보험 | 기각 — v3 재검토 메모만 |

**기성품 베이스는 없다.** blender-mcp류는 Blender에 결박, Deno는 unstable, headless Chrome은 폴백. 정답은 조합이다 — TypeGPU(자산) + npm `webgpu`/dawn.node(엔진) + 자체 MCP 셸(baku 아키텍처 클린룸). 이건 도입이 아니라 구축이고, 규모감은 baku의 가장 어려운 층(Blender를 라이브러리화하는 18,853줄 패치 + ba_shim C ABI 61함수)이 **통째로 불필요**하다는 데서 온다 — dawn.node는 이미 라이브러리다.

## 4. 러스트로 해야 하나 — 설계 답변

- 러스트가 맞는 층: **셸**(프로토콜·세션·잡 큐·복구·자원 중재 — baku가 증명한 이식 패턴 13개). 장기적 Rust 이식 가치 있음.
- 러스트가 함정인 층: **엔진 풀브레이징**(wgpu→JS WebGPU API 표면 — 바인딩 유지 실패 전례 + TypeGPU가 어차피 TS라 JS 런타임 필수).
- 권고: v1은 Node/TS 단일 언어로 최단 거리. 단 **프로토콜을 baku 스펙 준용으로 먼저 고정**(길이prefix JSON + protocol=N + 토큰)해, 셸을 Rust로 교체해도 에이전트 표면(CLI/MCP)이 무변경이게 한다. 무거운 자식(ffmpeg)은 이미 프로세스 분리라 언어 무관.

## 5. 시스템 설계 (v1)

프로세스 구조:
- 데몬(Node): 웜업·세션 수명주기·잡 큐·진행·복구·스냅샷·자원 중재. 엔진 리소스는 워커 1개가 독점 — baku "액터 1스레드 엔진 독점" 패턴 준용.
- 렌더 워커(자식 Node 프로세스): dawn.node로 GPUDevice 획득 → `initFromDevice` 주입 → 에이전트 코드 실행 → 렌더-투-텍스처 → 버퍼 리드백 → RGBA → PNG 인코딩. 자식 프로세스 = 코드 격리 1차 방어선.
- ffmpeg(자식): 프레임 시퀀스 → H.264 MP4 + 컨택트시트 타일.

프로토콜(baku 패턴 채택): 웜 데몬(재시작 시 잡 복구) · 길이prefix JSON + protocol=N + 선택 토큰 · 4표면(daemon/session/render/artifact) · 잡/진행/복구 · 자원 중재(동시 렌더 1, 텍스처 바이트 상한) · 스냅샷=씬 상태 파일+해시.
스냅샷 설계: baku "완전 상태 + 데이터블록 해시"를 씬에 준용 — 씬 = 코드 + 데이터 + 시드를 하나의 상태 파일로 버전화, 해시로 롤백 검증.
버리는 것(Blender 전용 4): libbaku 패치 · ba_shim C ABI · .blend diff · RNA 계층.
코드 신뢰: v1 자식 프로세스 + 모듈 화이트리스트 · v2 psychoscript(MIT) 도입 검토 — ambient access 0 + watcher 예산이 요구와 정확히 일치.

## 6. 단계 계획

| 단계 | 내용 | 합격 기준 | 실패 시 |
|---|---|---|---|
| Stage 0 (스파이크, 반나절) | Node 24 + npm webgpu + initFromDevice로 정적 씬 1프레임 → PNG | M1 Air에서 Metal 디바이스 획득 + PNG 1장 | 안C(headless Chrome) 폴백 평가로 전환 |
| Stage 1 | 프레임 N장 → ffmpeg MP4 + 컨택트시트 + 결과 JSON, CLI(`tgpu render scene.ts --frames 120`) | 120프레임 MP4 1개, 반복 실행 안정 | — |
| Stage 2 | 웜 데몬 + 세션 + MCP 서피스 + 스냅샷/롤백 + 자원 예산 | MCP로 render 잡 3종 왕복, 크래시 후 잡 복구 1회 | — |
| Stage 3 (옵션) | 셸 Rust 이식(프로토콜 무변경) | 동일 CLI/MCP 통과 | 이식 보류 — Node 셸 유지 |

## 7. 리스크·미확인

- npm `webgpu` 0.6.2 ↔ TypeGPU API 정합: upstream CI 동일 조합이라 낮음. Stage 0에서 즉시 판명.
- M1 Air 통합 메모리 8GB는 **추정** — 확인 필요. 텍스처 예산 상한 측정 후 조정.
- headless Chrome WebGPU 플래그: 미확인 — 안C 폴백 전용 확인 항목.
- ffmpeg 설치 여부 미확인 — 없으면 ffmpeg-static 번들.
- Deno 기각 근거는 v2.9.9 시점 문서 — 재확인 주기 6개월.
- TypeGPU 0.12.12 기준 — 상위 버전에서 `initFromDevice` 시그니처 확인 필요.
- baku 미확인 5건(session.save VM 상태 등)은 원 문서 부록 C — v2 샌드박스 설계 전 재조사.

## 8. 절차 기록

- 3단위 병렬 → TypeGPU 단위 1차 실패(연구 세션 쓰기 도구 실패, 조사 사실은 원문 대조 완료) → §8 접근 변경(researcher→worker) 1회 재시도 성공.
- baku가 GPL-3.0인 만큼 본 설계는 전 구간 클린룸: 구현 단계는 명세 기반으로만 진행하고 baku 원본 코드를 참조하며 작성하지 않는다. psychoscript(MIT)는 의존 사용 허용.
- 검증: 3 산출물 존재·핵심 니들(GPL-3.0 · initFromDevice · backend=metal · llvmpipe arm64 · archived · blender-mcp) 직접 확인 완료. 산출물 간 충돌 0 (신규 파일 3 + 설계 1, 중복 수정 없음).
