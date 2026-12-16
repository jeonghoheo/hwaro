# hwaro (화로)

에이전트 구동형 헤드리스 WebGPU 렌더 데몬. 설계 정본: `docs/design/webgpu-daemon-design.md` (§0~§10). 조사 코퍼스: `docs/research/`.

## 현재 상태 (2026-12-16)

Stage 0~8 + 증분 완료(2026-12-15, 전 단계 검수 합격; Stage 8 Khronos glTF 10종 재프로브 **10/10** — skins·morph targets/weights CPU 지원, MCP E2E `smoke_mcp.sh`) — 설계 §5, Stage 4 `docs/design/stage4-plan.md`, Stage 5 `docs/design/stage5-plan.md`, Stage 6 `docs/design/stage6-plan.md`, Stage 7 `docs/design/stage7-plan.md`, Stage 8 `docs/design/stage8-plan.md`, 검수 `docs/review/stage{0..8}.md`. 빌드·검증 명령은 `README.md`·`stage3/README.md`.

**티저/오프닝 브랜치(feat/teaser, 미커밋)**: Stage 10 저작 루프 완료(2026-12-15, 컨택트시트·glTF loop/poseBlend·카메라 up·MCP/hwagent 표면 — `docs/design/stage10-plan.md`, `smoke_stage10.sh`, 메인 재검증: cargo test 38 passed, `STAGE10 SMOKE OK`, `BASELINE OK (4)`, `smoke_mcp` md5 불변, `TEAR CONTRACT OK (7)`). Blender 자산 PoC 3종·CC0 란턴 임포트 검증(`docs/review/teaser-asset-poc-2026-12-15.md`), 정호·레나 최종 캐릭터 사실적 인체·얼굴·머리카락 스펙(`docs/design/character-anatomy-spec.md`) 확정. **Stage 11 클레이/툰 셰이딩·깊이 외곽선·SSAA 완료(2026-12-15, `docs/design/stage11-plan.md`·`docs/review/stage11-2026-12-15.md`)**: 옵트인 `hw.kit.clay`(32B uniform, toon/clay WGSL, PBR clay) + `postFX` `aa` 1..=4/`outline`(3-submit finish·128MiB 예산·waiver), 미사용 프레임 비트 동일. 메인 재검증: `cargo test --release` 42 passed, `STAGE11 SMOKE OK`(22프레임 2회 22/22 md5·음성 18/18·1080p aa2+outline w2+shadow+bloom 2회 1920×1080 md5 일치·render_ms 195/194·texture_bytes 24930304), `BASELINE OK (4)`, `smoke_mcp` mp4 md5/bytes 불변, `TEAR CONTRACT OK (7)`, 기존 스모크 13종 OK. reviewer 1차 `검증됨`·low 2건 문서 수정(2차 재확인 타임아웃→독립 llm 재확인 `검증됨`). **Stage 12(최종 정호·레나 캐릭터·CC0 배경/소품·1080p 20~24초·오디오·타이틀) 미착수.**

**에이전트 루프(2026-12-16, agent-loop 브랜치)**: `docs/design/agent-loop-plan.md` §1~§3 구현 — PsychoScript `=0.10.0`/`psychoscript-std =0.8.0`, `run_script` 실행 상한(ThreadCpu·script_timeout_ms 1..=600000·slice 5s·steps 50M·heap 256MiB·출력/결과/소스 상한)+line:column 진단+erasable TypeScript, `Session.typescript`/`Params.script_timeout_ms` 스냅샷 보존, MCP 6종(`hwaro_wait` progress/timeout)과 `attach: full|small|none`(`preview.rs` 512px 박스 평균·base64), tear 계약 8종(`script` 추가, node·tear CLI 양 경로 통과). 검증: cargo test 51 passed, `AGENTLOOP SMOKE OK pass=21 fail=0`, `MCP SMOKE OK pass=10 fail=0` mp4 md5/bytes 불변, `TEAR CONTRACT OK (8)`(node·CLI 6/6 파일), `STAGE10 SMOKE OK`, `STAGE11 SMOKE OK`(음성 18/18), `PBR9/GLTF7 SMOKE OK`, `BASELINE OK (4)`. 검수 문서는 `docs/review/agent-loop-2026-12-16.md`(메인 담당).

## 작업 규칙

- 구현 전에 설계 문서 해당 절을 먼저 읽는다. 변경은 문서 먼저, 코드 나중.
- 조사·기록은 `docs/` 안에. 기준일+출처 필수, 미확인은 미환이라고 표기한다.
- 파일 작성 후 재읽기로 니들을 확인하고, 실행 수치를 보고에 남긴다.
- 하위에이전트는 저가 플래시로: 구현·조사 `opencode-go/deepseek-v4.1-flash`, 탐색·검증 `opencode-go/hy4-flash`. 판단·설계는 메인.
- 커밋·푸시는 사용자가 직접한다.
