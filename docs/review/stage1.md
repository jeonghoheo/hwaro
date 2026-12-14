# Stage 1 검수 기록 (2026-12-13)

단위: #1 구현 worker(deepseek-v4.1-flash, ses_d90a5f087ffe034SyjSDxOgGY6) → #2 검수 reviewer(hy4-flash, ses_d908a217affevElaGbqBZ6ECAq) → 메인 직접 실측(3회 실행 out3 포함). 투입 증명: 자식 목록 대조 통과.

## 판정: 합격 — Stage 1 통과

- 산출: 120프레임 PNG 시퀀스 + H.264 MP4(24fps, 115,690B, encode 230ms) + 최소 CLI(--frames/--out/--fps).
- 지속 device: init 37ms·1회(instance/adapter/device/pipeline main.rs:460-520) — 프레임 루프는 렌더+리드백만(120프레임 552ms). stage0의 매-호출 생성 구조 폐지 완료.
- 결정성(메인 직접 실측): out↔out2 DIFF=0 · out↔out3 DIFF=0 · md5 3-way 동일(frame_0000 addd778ab…, frame_0119 8b243abf…). anim.js는 닫힌꼴 t 계산 + 시드 20260101 고정, Date/random 미사용(검수 확정).
- op 5종: canvas/reset/tri/frames/renderFramePng — reset(tris.clear)은 프레임 경계 정리로 "core API 최소면" 이탈 아님(검수 판정 수용).
- 자가검증: FRAMES OK 120/120, MP4 OK frames=120.

## 메인 정정 (틀린 진단 먼저)

- 메인 첫 cmp 루프가 `out3/$f` 경로 오류로 DIFF=120 오탐 → basename 비교로 정정, 실측 DIFF=0. worker·reviewer의 결정성 주장은 메인 손으로 최종 확정됨.

## 미검증

- MP4 바이트 동일성 — 인코더 타임스탬프로 원칙적으로 불안정, ffprobe 스트림 사양 동일(24/1,120)로 대체 판정(설계 계약대로).
- git 부재 — 범위 무수정 증명은 mtime(find -newer 빈 출력) 우회.

## 다음

Stage 2: 웜 데몬·세션·MCP 서피스·스냅샷/롤백·자원 중재(8GB: 동시 렌더 1·텍스처 상한) — 합격 기준: MCP 잡 3종 왕복, 크래시 후 복구 1회.
