# 검수 — 레나 클레이 흉상 POC 3차 (2026-12-17)

- 대상: `feat/teaser-clay-round3` 델타(기준 main `362aee2`) — `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, 재생성 자산 3파일, 설계/리뷰 문서
- 기간: 2026-12-17. 검수 범위: 이번 3차 델타만(기존 변경·무관 파일 제외).
- 방법: 메인이 스모크·Baseline 재실행 + Code Mode reviewer 정적 검수(읽기 전용).

## 1. 사용자 피드백 대응(헥스 주석 2026-12-17)

| # | 피드백 | 반영 | 근거 |
| --- | --- | --- | --- |
| 1 | 얼굴이 너무 동그랗고 사람 형태면 좋겠다 | 반지름 0.30 구형 → 반경 (0.252, 0.268, 0.305) 변형 파라메트릭 head: 턱·하악 taper 최대 20%·상부 5.5%, chin bump 0.020, 깊이 5% 축소 | `build_clay_rena.py` `head_taper/head_map_dir/head_mesh/head_surface_point`; `HEAD_RX/RY/RZ` |
| 2 | 머리카락에 덩어리 같은 게 많다 | 튜브 컬 10개+락 3개 제거 → 매끄러운 보브 셸(`HAIR_R=(0.305,0.278,0.310)`, 밑단 z≈0.675) + 납작한 사이드 스웁트 프린지 1개 + 밀착 웨이브 릿지 3개 | `swept_lock`·`hair_fringe`·`hair_lock_front_r/l`·`hair_lock_back` |
| 3 | 몸통·어깨 관절 연결과 비율 | 넓은 torso(±0.436)+원통 arm+shoulder ellipsoid → 슬림 torso(`COAT_SY=0.64`, rx 0.238→0.104) + 어깨로 말려 들어가는 loft 소매 2개(`arm_mesh`, bbox ±0.371) | `COAT_PROFILE`·`ARM_PROFILE`·`arm_mesh` |

## 2. 시각 작업 관문(필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round3/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, md5 `497f8793295efa87e36e350d92576ddf`)
- 달라진 점 3줄:
  1. 얼굴이 구형에서 턱·하악이 좁아진 사람형 타원으로 바뀌고 코·입·블러시·눈이 새 표면에 밀착.
  2. 헤어가 굵은 튜브 컬·락 덩어리에서 매끄러운 보브 셸+스웁트 프린지+부드러운 웨이브 릿지로 정리.
  3. 몸통이 슬림 torso와 어깨로 말려 들어가는 퍼프 소매로 이어져 어깨 연결부·비율이 정리(별도 shoulder ellipsoid 제거).
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 3. 실행 명령·실측(메인)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - 빌드 2회 md5 동일 `99ef36d7a36e2f03660eb33cb8ea9afb`, bytes 5,887,496, verts 13,868·tris 20,144·materials 12·images/textures 2/2·height 1.2950, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `497f8793295efa87e36e350d92576ddf`, `DIMS OK`, render_ms 192/183(2회차 183은 스모크 stdout 로그 기준; 회차 변동 있음, 직전 189/183), texture_bytes 27,773,608, anim.mp4 51,152 B
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=12 pbr_prims=7`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)`(기존 4씬 동일)
- 스모크 스크립트 소켓 경로 1줄 수정: Hwaro SUN_LEN 제한으로 긴 워크트리 경로에서 실패 → `SOCK="/tmp/clay_rena_smoke_$$.sock"`.

## 4. reviewer 정적 검수

- 1차(Code Mode reviewer): `검증됨`·low 4건 — 설계 문서 시각 관문 필수 칸 라벨 부재, "텍스처 없음" 모순, 미사용 `hair_arc`·`MASK64`·round2 주석 잔존, render_ms 2회차 출처 미표기. 4건 모두 수정 후 스모크 재실행(산출 md5 동일).
- 2차(최종): `검증됨`, 남은 지적은 이 §4 기록이 갱신 전이던 low 1건뿐(본 기록으로 반영). reviewer는 정적 대조만 수행하고 게이트·스모크는 메인 실측 근거를 인용했다.
