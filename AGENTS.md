# hwaro (화로)

에이전트 구동형 헤드리스 WebGPU 렌더 데몬. 설계 정본: `docs/design/webgpu-daemon-design.md` (§0~§10). 조사 코퍼스: `docs/research/`.

## 현재 상태 (2026-12-15)

Stage 0~8 + 증분 완료(2026-12-15, 전 단계 검수 합격; Stage 8 Khronos glTF 10종 재프로브 **10/10** — skins·morph targets/weights CPU 지원, MCP E2E `smoke_mcp.sh`) — 설계 §5, Stage 4 `docs/design/stage4-plan.md`, Stage 5 `docs/design/stage5-plan.md`, Stage 6 `docs/design/stage6-plan.md`, Stage 7 `docs/design/stage7-plan.md`, Stage 8 `docs/design/stage8-plan.md`, 검수 `docs/review/stage{0..8}.md`. 빌드·검증 명령은 `README.md`·`stage3/README.md`.

## 작업 규칙

- 구현 전에 설계 문서 해당 절을 먼저 읽는다. 변경은 문서 먼저, 코드 나중.
- 조사·기록은 `docs/` 안에. 기준일+출처 필수, 미확인은 미환이라고 표기한다.
- 파일 작성 후 재읽기로 니들을 확인하고, 실행 수치를 보고에 남긴다.
- 하위에이전트는 저가 플래시로: 구현·조사 `opencode-go/deepseek-v4.1-flash`, 탐색·검증 `opencode-go/hy4-flash`. 판단·설계는 메인.
- 커밋·푸시는 사용자가 직접한다.
