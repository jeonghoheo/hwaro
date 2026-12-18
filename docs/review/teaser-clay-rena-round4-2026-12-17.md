# 검수 — 레나 클레이 흉상 POC 4차 (2026-12-17)

- 대상: `feat/teaser-clay-round4` 델타(기준 main `1852c73`) — `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, 재생성 자산 3파일, 설계 문서
- 기간: 2026-12-17. 검수 범위: 이번 4차 델타만(기존 변경·무관 파일 제외).
- 방법: 메인이 스모크·Baseline 재실행 + worker 3패스(Code Mode) + reviewer 정적 검수(읽기 전용).

## 1. 사용자 피드백 대응(헥스 주석 `1797505753402-…` + 메시지, 2026-12-17)

| # | 피드백 | 반영 | 근거 |
| --- | --- | --- | --- |
| 1 | 헤어 볼륨·진짜 머리카락 재질감 | `HAIR_C=(0,0.095,1.000)`·`HAIR_R=(0.320,0.268,0.300)`, 물결 클럼프 셸(`hair_shell_off` wave 0.017/0.008), 낮춘 프린지 2개, `hair_part_crown` 1개 + 볼륨 락 7개(`hair_crown_r/l`·`hair_lock_front_r/l`·`hair_lock_back`·`hair_side_r/l`) + 끝 컬 `hair_tip_r/l` 2개, 가닥 릿지 25개(`hair_strand_00..24`) | `build_clay_rena.py` hair 상수·`hair_shell_mesh`·`hair_lock`·`hair_strand`; `build_meta.json` parts 80개(`hair_strand_` 25개) |
| 2 | 콧대 없음 → 레나 참조 사진처럼 | `nose_bridge` swept tube 7점 `bz=NOSE_Z+0.078-0.069u`(0.953→0.884), 반지름 0.0088→0.0132 + `nose_wing_r/l` + `nose_tip_blush` | `build_clay_rena.py` `nose_bridge`/`nose_wing_`/`nose_tip_blush` |
| 3 | 입술이 장난 같다 → 입술 형태 | `clay_lips` #D47A66(13번째 재질), `lip_upper`(컵틱스 보우 swept_lock 0.0066×0.0088)·`lip_lower`(0.0096×0.0122)·`mouth_line`(r 0.0020→0.0014), `smile` 제거 | `build_clay_rena.py` lips 블록, `PALETTE_HEX["clay_lips"]`, `required_part_groups["lips"]` |
| 4 | 귀가 안 보인다 | `ear_r/l` center (±0.268, -0.055, EAR_Z) scale (0.54,0.84,1.00) 반지름 0.048 + `ear_inner_r/l`(clay_blush), 헤어 셸 y 0.095로 뒤로, 진주 (`EAR_Z-0.072`) | `build_clay_rena.py` ear/pearl 블록; `build_meta.json` parts `ear_r/l`·`ear_inner_r/l`·`pearl_r/l` |
| 5 | 눈매·얼굴형이 동글동글, 캐릭터 특징 없음 → 레나 참조 사진 느낌 | 가로 아몬드 흰자 (0.045,0.011,0.027)+5° 틸트, 홍채·동공·하이라이트 축소 배치, `upper_lid`(0.044,0.009,0.016 flush), `upper_lash`(0.0035→0.0050), 낮고 긴 눈썹(0.0118→0.0088); `HEAD_RX/RY/RZ=0.252/0.262/0.285`·`HEAD_RZ_BOT=0.72`·`HEAD_C.z=0.915`·`HEAD_LIFT=0.035`, `head_taper` 하관 17%·볼 +3.5% | `build_clay_rena.py` eye/brow/`head_taper`/`head_z`/`head_h`/`head_map_dir`/`head_surface_point` |

## 2. 시각 작업 관문(필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 646,551 B, md5 `adb3be9596c07285f158100b6c66f65b`)
- 달라진 점 3줄:
  1. 얼굴형이 짧은 턱·통통한 볼의 둥근 사람형으로 바뀌고(하관 17% taper, 목 단축), 눈매가 반쯤 감긴 가로 아몬드형 + 위 눈꺼풀/속눈썹 선 + 낮은 눈썹으로 레나 참조 사진의 특징을 살림.
  2. 콧대·콧방울·붉은 코끝과 윗입술(컵틱스 보우)·아랫입술(clay_lips #D47A66)·얇은 입 다문 선이 추가되어 코·입이 장난스러운 한 줄에서 벗어남.
  3. 헤어가 물결 클럼프 셸 + 낮춘 프린지 2개 + `hair_part_crown` + 볼륨 락 7개 + 끝 컬 `hair_tip_r/l` 2개 + 가닥 릿지 25개로 볼륨과 머리카락 결이 생기고, 양쪽 귀·속귀·진주 귀걸이가 보임.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 3. 실행 명령·실측(메인)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - 빌드 2회 md5 동일 `487cc5baed264acce6e8a7127ba6eff5`, bytes 6,589,144, verts 31,695·tris 41,844·materials 13·images/textures 2/2·height 1.3277, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `adb3be9596c07285f158100b6c66f65b`, `DIMS OK`, render_ms 134/126(최신 스모크; 직전 130/124 — 회차 변동), texture_bytes 27,773,608, anim.mp4 53,309 B
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=13 pbr_prims=7`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)`(기존 4씬 동일)
- `stage3/smoke_teaser_clay_rena.sh` diff 1줄: `prims=12` → `prims=13`. 씬 diff: round 4 헤더 주석만(3줄). 엔진 `stage3/src/**` 수정 0. `git diff --check` clean.
- 산출물 md5/bytes: GLB 6,589,144 B·`487cc5ba…`(reviewer low 수정 후에도 불변), build_meta 22,635 B·`6dfbfef3…`, README 8,146 B·`31b273b0…`, PNG 646,551 B·`adb3be95…`, anim.mp4 53,309 B·`2b862651…`.

## 4. reviewer 정적 검수

- 1차(Code Mode reviewer, 읽기 전용·게이트 미실행): `검증됨`, low 2건 — ① `meta["scale"]` "~1.30 units"가 실측 1.32769·README 1.328과 불일치 ② README 헤어 구성에서 `hair_tip` 이중 계산·`hair_part_crown` 누락. 둘 다 수정(builder scale를 실측 height `%.3f` 포맷으로, README 문장을 "hair_part_crown 1개 + 볼륨 락 7개(크라운 2·프론트 2·백 1·사이드 2) + 끝 컬 hair_tip 2개 + 가는 가닥 릿지 25개"로) 후 재빌드·스모크 재실행(GLB md5 `487cc5ba…`·PNG md5 `adb3be95…` 불변, build_meta md5 `6dfbfef3…`, README md5 `31b273b0…`).
- 2차(최종, Code Mode reviewer, 읽기 전용·게이트 미실행): `검증됨`, 남은 low 2건 — ① README/build_meta의 락 두께 범위 "0.024~0.030"이 `hair_tip`(0.024)을 포함한 값이라 볼륨 락 7개만 보면 최소 0.026(문구 정밀도 low, 자산·동작 영향 없음; 후속 문구 정리 후보) ② 이 review 문서 §4가 자리표시이던 것 → 본 기록으로 해소. reviewer는 게이트를 실행하지 않았고(게이트 미실행 명시), 메인의 스모크·Baseline 재실행 근거를 인용했다.
