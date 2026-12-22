# hwaro (화로)

에이전트 구동형 헤드리스 WebGPU 렌더 데몬. 설계 정본: `docs/design/webgpu-daemon-design.md` (§0~§10). 조사 코퍼스: `docs/research/`.

## 현재 상태 (2026-12-22, main `a8bbb5a` + 후속 문서 커밋 기준 — 최신 진행은 `AI-personal-memory/NOW.md`와 `docs/` 참조)

Stage 0~11 완료 — 설계 §5, Stage 4~8 `docs/design/stage{4..8}-plan.md`, Stage 10 `docs/design/stage10-plan.md`(저작 루프·컨택트시트·glTF loop/poseBlend·카메라 up·MCP/hwagent), Stage 11 `docs/design/stage11-plan.md`(옵트인 `hw.kit.clay`·toon/clay WGSL·PBR clay, `postFX` `aa` 1..=4/`outline`, 미사용 프레임 비트 동일). 검수 `docs/review/stage0-spike.md`·`stage{1..9}.md`·`stage11-2026-12-15.md`.

**에이전트 루프(`ac0baf1`, 2026-12-16, main 반영)**: PsychoScript `=0.10.0`/`psychoscript-std =0.8.0`, `run_script` 실행 상한(ThreadCpu·`script_timeout_ms` 1..=600000·steps 50M·heap 256MiB 등)+line:column 진단+erasable TypeScript, MCP 6종(`hwaro_wait` progress/timeout)·`attach: full|small|none`, tear 계약 8종. 검증: `cargo test --release` 51 passed, `AGENTLOOP SMOKE OK pass=21 fail=0`, `MCP SMOKE OK pass=10 fail=0`, `TEAR CONTRACT OK (8)`, `BASELINE OK (4)`. 문서 `docs/design/agent-loop-plan.md`, `docs/review/agent-loop-2026-12-16.md`.

**티저/오프닝 — 클레이/비닐 인형 방향(2026-12-16 DECISIONS)**: 기존 Stage 12·ink-face·사실적 해부·2D 키아트 방향은 보류·폐기. main 반영분은 티저 바디 B0(`ad74ce8`)·B1(`f05f6c7`, 겨울 복장·512 텍스처·13컷 프리뷰), 클레이 흉상 rounds 4~7(정호 v5f `de51ae6`·레나 v5 `66b1001` 머지), 레나 시네마틱 씬패스 v6.2와 clay night v3.4(`a8bbb5a` 머지). Baku 레나 v13 제작은 2026-12-22 사용자 결정으로 중단·동결했고(G1'' 판정 미결정 이월, `feat/clay-rena-v13`), 이후 기준선은 main 자산이며 닮음보다 단순화를 우선한다. 관련 제작 산출물은 공개 저장소 밖 로컬 비공개 아카이브에 보존했다(정확한 경로는 개인 기록 `AI-personal-memory/DECISIONS.md`의 2026-12-22 항목 참조). **사용자 시각 판정 대기**: 최종 티저(Stage 12)는 클레이 기준 재작성 대상으로, `docs/design/teaser-plan.md`의 기존 Stage 12 정의(사실적 인체 기준)는 효력 정지 상태다.

**도구·작업 방식(2026-12-17)**: 로컬 이미지 생성 기본 경로는 ComfyUI 0.48.0 + Draw Things 확장 v1.15.3 gRPC(`~/DrawThings/{bin,models,logs}`), 기본 MPS는 폴백 — `docs/review/drawthings-comfyui-spike-2026-12-17.md`. 도구 조합 `docs/research/m1-toolchain-fit-2026-12-17.md`, 작업 방식 재점검 `docs/review/workflow-review-2026-12-17.md`.

## 작업 규칙

- 구현 전에 설계 문서 해당 절을 먼저 읽는다. 변경은 문서 먼저, 코드 나중.
- 조사·기록은 `docs/` 안에. 기준일+출처 필수, 미확인은 미환이라고 표기한다.
- 파일 작성 후 재읽기로 니들을 확인하고, 실행 수치를 보고에 남긴다.
- **작업 종류별 통과 기준**: 엔진·코드 = 결정론 스모크·2회 md5·`BASELINE OK (4)`·reviewer 정적 검수 / 시각물 = 매 패스 첫 컷 PNG 경로·달라진 점 3줄 보고·레퍼런스 대조·사용자 시각 판정(승인 전 완료 표기 금지, 리뷰 문서에 "사용자 시각 승인 대기" 필수 칸; 같은 결과 2회 연속 반려 시 방향 전환을 사용자에게 1회 질문) / 조사 = 출처 URL·기준일·미확인 분리.
- 모델 값은 전역 설정(`~/.config/opencode/opencode.jsonc`·`~/.config/opencode/agents/*.md`)이 정본이다. 이 문서는 모델 값을 적지 않는다(정본 지도 참조). 판단·설계는 메인.
- 커밋·푸시는 사용자가 직접한다.
