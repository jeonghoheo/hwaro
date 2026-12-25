# 파일럿 12초 v1 — 스토리보드 (pilot-12s-v1-storyboard)

- 날짜: 2026-12-24
- 상태: **사용자 시각 승인 대기** (S0~S2만 실행, S3 미승인·미실행)

## 기준 고정 절

- **기준 이미지(단일)**: `stage3/artifacts/clay_p3/rena_color1/front_1080p.png` · md5 `81d3f2aa50d38221cb43da3edd73f5ab` · 1920×1080 · `stage3/scenes/teaser_clay_p3_rena_color1.js` SHOTS[0] faceFront(fov 26, pos [0.0, 0.86, 1.13], look [0.0, 0.86, 0.0]).
- **출처 GLB**: `stage3/assets/teaser/clay_p3/rena_color1/rena_color1.glb` · md5 `a8789e9c4c693700a2cd78dfad83e60d`.
- **가정(채택안 A)**: color1 front를 기준 이미지이자 컷1 프리뷰로 겸용한다. 이 게이트에서 color1 자체·컷1 구도·대사(3컷 초안)를 함께 승인 요청한다. 반려 시 face3 복귀는 후속 판단이다.
- **고정 규칙**: S3(승인 후)에서도 이 기준과 기준 3뷰 md5(front `81d3f2aa50d38221cb43da3edd73f5ab` · view34 `0f59f9bd534b77742277ee79377c4fac` · back `2f660eaf0502ff11f71603c4e6568535`)를 유지한다. 카메라 상수(fov 26, EYE 0.86, D 1.13, LOOK [0, 0.86, 0])와 color1 팔레트를 바꾸지 않는다. 기준 변경은 사용자 재승인 후에만.
  - 참고: `back_1080p.png`는 smoke 산출 파일명이며 실제 샷은 SHOTS[3] faceFrontLower다. 참고 side 뷰 `side_1080p.png` md5 `fcd68b471245fa91a9cf60d65e2cd6dc`.
- **프레임 규약**: 24 fps · 3컷 × 4.0 s = 288 f = 12.0 s. 원장 JSON은 `[start_frame, end_frame)`(end 배타).
- 혈흔·유혈 연출 없음(blood 미사용).

## 컷 표 (3행)

| cut | 기준 PNG + md5 | 카메라 | 대사 |
| --- | --- | --- | --- |
| cut01 | `stage3/artifacts/pilot_12s_v1/cut01_preview_1080p.png` (내용 = `stage3/artifacts/clay_p3/rena_color1/front_1080p.png`) · `81d3f2aa50d38221cb43da3edd73f5ab` | faceFront — fov 26, pos [0.0, 0.86, 1.13], look [0.0, 0.86, 0.0] · 정지 1프레임(S2 프리뷰) | 레나: "편지엔… 오늘 밤이라고 썼는데." |
| cut02 | `stage3/artifacts/clay_p3/rena_color1/front_1080p.png` · `81d3f2aa50d38221cb43da3edd73f5ab` (기준 고정) | TBD — S3 미승인·미확정 | 레나(가정): "문 좀 열어 줘. 나, 다 왔어." |
| cut03 | `stage3/artifacts/clay_p3/rena_color1/front_1080p.png` · `81d3f2aa50d38221cb43da3edd73f5ab` (기준 고정) | TBD — S3 미승인·미확정 | 정호(가정): "…응. 나도 기다렸어." |

## 메모

- 컷1 프리뷰는 headless MCP 1프레임 렌더(자막 미번인, 음성 없음)다. 자막은 `docs/design/pilot-12s-v1-dialogue.srt`로만 관리한다.
- 컷2·컷3 앵글 후보(view34/side/faceFrontLower)는 참고 뷰일 뿐 이 게이트에서 확정하지 않는다.
- 혈흔·유혈 연출 사용 안 함(blood 미사용).
