# Stage 0 스파이크 검수 기록 (2026-12-13)

단위: #1 구현 worker(deepseek-v4.1-flash) → #2 검수 reviewer(hy4-flash) → 수정 1회 worker(hy4-flash) → 메인 직접 실측. 자동 수정 1회 소진(§8).

## 판정: 합격 — Stage 0 통과

- 왕복 증명: JS 인자(클리어 [0.10,0.20,0.30]·삼각형 색 [229,115,26]) → wgpu(Metal) 렌더 → 리드백 1,228,800B → PNG → 재디코드 일치.
- 메인 재실행 실측(2026-12-13 13:31): `CLEAR OK / TRI OK / PNG MATCH / EXIT=0`, PNG 640×480 3761B.
- 실측 수치: wgpu 31.0.1, psychoscript 0.9.0, psychoscript-std 0.7.0(핀·미사용), png 0.18.1, release 빌드 63.5s, 실행 1.0s.

## 검수 지적·처리

1. [수정 완료] PNG 파일 디코드 대조 누락 → main.rs:254-263(decode_png_rgba)·561-578 추가, `PNG MATCH` 통과.
2. [수용] 임의 확장 2건(`hw.canvas(w,h,clear?)`·`renderPng(id,path,sink?)`) — 설계 §5 "대표 3종" 범위 내 수용, 대위험 없음.
3. [남김] op가 설계 §3의 WebGPU 미러가 아니라 편의 op — 본 API 형상은 Stage 1 설계 과제.

## 미검증 (git 없음)

- 범위 무수정 증명은 mtime 우회(`find -newer` 빈 출력)로 대체. 근거: 검수자 실행 `find docs -newer stage0/Cargo.toml` → 빈, AGENTS.md 동일.
- Rust 엔진 test262 수치는 역조사 문서의 원래 미확인 그대로.

## 다음

Stage 1: 커맨드 루프·지속 디바이스 재사용·프레임 N장 → MP4(합격 기준 120프레임 MP4 1개·반복 안정). 스파이크의 매-호출 device 생성 구조 재사용화가 첫 과제(worker 보고).
