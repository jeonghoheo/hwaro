# Stage 3 검수 기록 (2026-12-13)

단위: #6 kit 최소면 구현(worker, deepseek-v4.1-flash, ses_d902b44a…) → #7 검수(reviewer, hy4-flash, ses_d900002…, 1차 반환 공란 → 같은 세션 재출력 1회 = §8 재시도 → 검증됨·지적 0건).

## 판정: 합격 — §5 로드맵 전 단계(Stage -1·0·1·2·3) 통과

- 엔진 최소면: depth(Depth32Float·LessEqual) + MVP(자체 mat4, glam 미사용) + 램버트 방향광(WGSL vs3/fs3) — engine.rs:22-80, :262, :638+.
- kit: hw.kit.camera/mesh/material/draw(호스트 op) + tween(JS 프렐루드 12 이징, 호스트 op 아님, engine.rs:373-520).
- 씬 kit-only: scenes/kit_scene.js의 hw.* 전수 = canvas·frames·renderFramePng(라이프사이클) + kit.{camera,mesh,material,draw,tween,tick} — hw.tri 0건(메인 grep 재현).
- 판단 지점 2건 — 모두 합격: ⑴ draw op는 행렬 적용 글루로 stage1 reset 판례(docs/review/stage1.md)와 동일 성격(최소면 이탈 아님). ⑵ 프레임 84 경계 예외는 광선이 면 경계 3% 내일 때만 발동, 내부 엄격 tol4 유지 + 프레임 0/60 독립 디코드 대조 center==expected — 검증 강도 훼손 아님(README:37-39 근거).

## 메인 직접 실측 (§7)

smoke 재현 `KIT SMOKE OK` / `PIXEL CHECK OK (0 problems)` · build 162ms·render 161ms·encode 92ms·wall 361ms · MP4 62,990B · artifacts 실재(frame_0118/0119.png·result.json) · grep hw.tri=0 · 투입 증명 2/2(자식 30).

## 미검증 (남은 것)

- 프레임 84 자체의 독립 디코드 대조(smoke는 0/60만) — 예외 규칙의 README 근거는 정적 확인됨.
- git 부재로 mtime 우회 유지. tear 통합(§9)·Rune ui outline 스펙 — 후속 범위.

## 다음 (사용자 지정 우선)

kit 확장(glTF·포스트FX·추형) · tear 통합(§9) · Rune 카드 스펙 확인 · MCP 등록(사용자 직접): `opencode mcp add hwaro -- /Users/heojeongho/Desktop/My/hwaro/stage3/target/release/hwarod mcp`
