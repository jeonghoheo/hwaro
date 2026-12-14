# Stage 2 검수 기록 (2026-12-13)

단위: #1 데몬 코어(worker, ses_d906f485…) → #2 MCP 4툴(worker, ses_d90584c…) → #3 검수(reviewer, ses_d904cc7…, 미검증·지적 1건: §10 5툴·print-config·스냅샷 로드 누락 — 원인은 메인 brief가 설계와 불일치) → #4 §10 정렬(worker, ses_d904a37…, 부분 실패 후 이어붙기로 완결) → #5 재검수(reviewer, ses_d903575…, 검증됨·지적 0건). §10 Rune 결과 카드 1줄 반영(사용자 승인, 메인 직접 편집).

## 판정: 합격 — Stage 2 통과

- 웜 데몬: device/adapter/파이프라인 데몬 수명 1회(engine.rs:70-122, Arc<Gpu> 공유). 소켓 JSON 라인 프로토콜 7 op(create_session|submit|status|result|snapshot save/load|cancel|shutdown).
- MCP `hwarod mcp`: stdio JSON-RPC 2.0, 5툴(render/status/result/snapshot save+load/cancel), thin 프록시(mcp.rs에 wgpu 0건), 콜드 스타트 자동 스폰.
- cancel: queued 즉시(0ms) / running 프레임 경계(engine.rs:331-333, 55-56ms), 부분 아티팩트 삭제 finish_canceled.
- §10 문구→파일:줄 매핑 누락 0·과잉 0(worker 매핑표 + #5 재검수 정적 확인).

## 메인 직접 실측 (§7)

smoke `PASS=17 FAIL=0` · mcp_smoke `PASS=14 FAIL=0`(클라 664ms) · print-config 216B 유효 JSON · daemon.log RECOVER=4(합격 기준 1회 초과) · 무수정: find(stage0/1/docs vs stage2/Cargo.toml) 빈 출력, opencode.jsonc mtime 불변 · 투입 증명 5/5(자식 28).

## 미검증 (남은 것)

- git 부재로 git diff/log 게이트 미실행(mtime 우회 유지).
- Rune ui outline 스펙(이미지 임베드 여부) — §10 반영본대로 MCP 결과 포맷은 경로+통계로 제공, 카드 강등 판단은 스펙 확인 시.
- tear 통합(§9)은 Stage 3+ — Stage 2에는 자원 상한·직렬화만 실증.

## 다음

Stage 3: kit 층(카메라·트윈·메시·재질) — 합격 기준: 에이전트가 kit만으로 씬 완성.
MCP 등록(사용자 직접): `opencode mcp add hwaro -- /Users/heojeongho/Desktop/My/hwaro/stage2/target/release/hwarod mcp`
