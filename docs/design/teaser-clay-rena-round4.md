> 2026-12-17: 이 문서는 4차 POC 기록이며 최신 상태는 `docs/design/teaser-clay-rena-round5.md`를 본다. 4차는 사용자 피드백으로 5차에 대체됐다.
# 티저 클레이 캐릭터 4차 — 레나 클레이 흉상 POC 4차 (2026-12-17)

- 상태: **4차 POC v3 구현·스모크 통과 — 사용자 시각 승인 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4` (브랜치 `feat/teaser-clay-round4`, 기준 `main` `1852c73`)
- 관련: [3차 설계](teaser-clay-round3.md), [3차 검수](../review/teaser-clay-round3-2026-12-17.md), [4차 검수](../review/teaser-clay-rena-round4-2026-12-17.md), `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 사용자 피드백(헥스 주석 + 메시지, 2026-12-17)

- 헥스 주석 `1797505753402-3bfeb92a627479abaf1102a5ba37ed94.hexannotation` (0:49) — frame-01 ① 헤어 영역, ②③ 코 영역 표시:
  - #1 (0:16): "지금 여기 보면은 여기 헤어 헤어 부분 좀 볼륨감도 있고 진짜 머리카락 재질처럼 느껴졌으면 좋겠어 그리고 여기 코 떼도 콧대가 없는데 코대가 막 이런 식으로. 하여튼 그 내가 준 레나 사진 있잖아."
  - #2 (0:25), #3 (0:34): "그거 보고 코대 좀 있었으면 좋겠고 입술 같은 경우도 이거 너무." / "장난 같아 너무 이게 좀 약간 입술 형태도 제대로 갖춰졌으면 좋겠어."
  - #5 (0:35), #6 (0:40): "그리고 귀도 이거 안 보이고 뭐 그러 그러잖아 지금. 뭐가 있어야 되나. 표정 같은 건도 아직 뭐 괜찮겠지."
- 메시지: "@orchestrate 지금 말한거 참고해서 수정해줘. 눈매같은것도 너무 동글동글하기만하고 캐릭터 특징이 없는데 레나 사진보고 그 느낌을 살려줘. 얼굴형태도 마찬가지고"
- frame-02는 입술 영역(넓은 미소 선) 표시, frame-06은 양옆 귀 위치(3차에서는 진주 귀걸이만 보이고 귀가 헤어에 가려짐) 표시.

## 2. 레나 참조 사진 분석 (저장소 미복사)

사용자가 2026-12-16 22:23 메시지에 첨부한 클레이/펠트 인형 레퍼런스 6장 중 `pasted-image-4.png`(blob `d0cbf98cbbc34a0e8c89c89eefdae41c419ccc604b11cae5327699092ec05e66`, 544×720)을 "레나 사진"으로 읽었다. 머리색(구리빛)·성별·표정 특징이 현재 레나와 일치한다. 원본은 저장소에 복사하지 않았다.

- **헤어**: 구리빛의 크고 풍성한 곱슬 보브. 머리 볼륨이 얼굴보다 크고, 굵은 컬 덩어리들이 이마와 양옆을 감싸며 털/섬유 결이 살아 있다. 실루엣이 둥글고 위·옆으로 부풀어 있다.
- **눈매**: 반쯤 감긴(half-lidded) 가로로 긴 아몬드형 눈. 두꺼운 위 눈꺼풀/속눈썹 선이 홍채 위쪽에 닿고, 흰자는 양옆·아래로 보이며, 짙은 눈썹이 눈 바로 위에 낮게 놓인다. 동그란 구슬 눈이 아니다.
- **얼굴형**: 볼이 통통하고 턱이 짧고 부드러운 둥근 얼굴. 긴 달걀형 턱이 아니다.
- **코**: 콧대가 눈 사이에서 코끝까지 이어지고, 작고 둥근 코끝이 붉게 물든다. 콧방울이 있다.
- **입술**: 작고 다문 미소. 윗입술(컵틱스 보우)과 도톰한 아랫입술의 부피가 있고 입꼬리가 살짝 올라간다. 굵은 한 줄 미소 선이 아니다.
- **귀**: 참조 사진은 헤어에 가려져 있으나 사용자가 "귀가 안 보인다"고 지적 → 귀를 앞쪽으로 꺼내 둘이 보이게 한다.
- **주근깨**: 참조에는 있으나 이전 라운드에서 제거한 방향이므로 추가하지 않는다.

## 3. 4차 반영 설계 (최종 v3)

| 항목 | 3차 | 4차 최종 반영 |
| --- | --- | --- |
| 얼굴형·목 | `HEAD_RX/RY/RZ=0.252/0.268/0.305`, 아래쪽 20% taper, `HEAD_C.z=0.945`, `HEAD_LIFT=0.065` → 긴 턱으로 얼굴 하단이 비고 목이 길어짐 | `HEAD_RX=0.252·HEAD_RY=0.262·HEAD_RZ=0.285·HEAD_RZ_BOT=0.72`(아래 반지름 0.72배), `HEAD_C=(0,0,0.915)`, `HEAD_LIFT=0.035`(머리·특징·귀·귀걸이 동반 하향으로 목 단축), `head_z/head_h` 비대칭 z 매핑. `head_taper=(1-0.17·lower)·(1-0.05·top)·(1+0.035·cheek)` — 하관 17% 축소로 평평한 사각형을 부드러운 타원 턱으로, 볼은 유지. |
| 눈매·눈썹 | 흰자 (0.039, 0.011, 0.038) 원형 + 홍채 원형, 눈썹은 눈 위로 멀리 뜬 아치 | 흰자 (0.045, 0.011, 0.027) 가로 아몬드 + 바깥쪽 5° 상승 틸트; 홍채 림 (0.0265, 0.0045, 0.0225), 홍채 (0.0212, 0.0040, 0.0185), 동공 (0.0100, 0.0030, 0.0108), 하이라이트 (0.0048, 0.0016, 0.0054); 위 눈꺼풀 피부 덮개 `upper_lid` (0.044, 0.009, 0.016)/(0, 0.0030, 0.0225)로 flush; 위 속눈썹/아이라인 `upper_lash` swept tube 0.0035→0.0050, 외측 윙 축소. 눈썹은 낮게(기준 z `0.947+HEAD_LIFT`, 약한 아치 0.009 + 외측 상승 0.006, 반지름 0.0118→0.0088). |
| 코 | 작은 구형 코끝 하나(`nose`) | `nose` 구(0.024, scale (1.0, 0.88, 0.80), y 표면-0.010) + `nose_tip_blush`(0.012, clay_blush) + `nose_wing_r/l`(0.0125, clay_skin) + `nose_bridge` swept tube: 7점 `bz=NOSE_Z+0.078-0.069u`(≈0.953→0.884), y 표면-(0.0010+0.0040u), 반지름 0.0088→0.0132. 눈 사이에서 시작하는 짧고 부드러운 콧대. |
| 입술 | `smile` swept tube 한 줄(반지름 0.010, 반폭 0.070) | 새 재질 `clay_lips` (#D47A66, roughness 0.86, 노멀맵 없음)로 `lip_upper`(swept_lock, 컵틱스 보우, 반폭 0.080, 0.0066×0.0088) · `lip_lower`(더 도톰한 swept_lock, 반폭 0.076, 0.0096×0.0122) · `mouth_line`(얇은 입 다문 선, 반지름 0.0020→0.0014, 반폭 0.082, 입꼬리 상승 0.012u², clay_brow_mouth). `smile` 제거. |
| 귀 | `ear_r/l`는 헤어 셸 안에 묻혀 안 보이고 진주만 옆머리에 떠 있음 | `ear_r/l` radius 0.048, center (±0.268, -0.055, `EAR_Z=0.865+HEAD_LIFT`), scale (0.54, 0.84, 1.00)로 앞·밖으로 이동, `ear_inner_r/l`(radius 0.014, clay_blush, center (±0.281, -0.081, EAR_Z+0.002), scale (0.30, 0.42, 0.95)). 헤어 셸을 뒤로 물려(`HAIR_C.y=0.095`) 양쪽 귀가 헤어 앞면 밖으로 보임. 진주 귀걸이는 귓불 아래(`EAR_Z-0.072`, radius 0.022)로 이동. |
| 헤어 | 매끄러운 보브 셸(0.305, 0.278, 0.310) + 프린지 1 + 웨이브 릿지 3 | `HAIR_C=(0,0.095,1.000)`·`HAIR_R=(0.320,0.268,0.300)`; `hair_shell_mesh`(64×36) + `hair_shell_off`: `wave=0.017·sin(8az+22pol)+0.008·sin(15az-40pol)`, `off=fade·(0.004+wave)`. 낮춘 프린지 2개(`hair_fringe` 0.056×0.038, `hair_fringe_l` 0.048×0.032, 끝 z 0.978/0.966로 눈썹 위 정지), `hair_part_crown` 1개, 볼륨 락 7개(`hair_crown_r/l` 0.066×0.026, `hair_lock_front_r/l` 0.068×0.028, `hair_lock_back` 0.075×0.030, `hair_side_r/l` 0.062×0.027) + 끝 컬 `hair_tip_r/l` 2개(0.052×0.024; 셸 오프셋 `off·0.55+hair_shell_off`로 융합), 가는 가닥 릿지 25개(`hair_strand_00..24`, radius 0.0082, `hair_shell_off+0.0040+0.0015sin`, front pol≤64로 얼굴 미침범). 13개 원통 컬 덩어리 없음. |
| 재질 | 12슬롯 | `clay_lips` 추가로 **13슬롯**(pbr_prims 7 유지), **prims 13**. 임베드 노멀맵 2장·검사 25개 유지. |
| 계약 | smoke `prims=12 pbr_prims=7` | `smoke_teaser_clay_rena.sh` 패턴 1곳 `prims=13 pbr_prims=7`로 갱신(그 외 로직·clay 파라미터 로그 패턴 불변). `scenes/teaser_clay_rena_scene.js`는 헤더 주석만 round 4로 갱신, clay/LIGHT/SHOT/카메라 불변. |

### 3-A. 패스 기록

- v1: 4차 명세 1차 구현. 스모크 통과했으나 확대 점검에서 목이 길고, 콧대가 이마까지 튀어나오고, 입술이 어두운 가로 막대처럼 보이고, 위 눈꺼풀 덮개가 돌출되고, 하관이 넓고, 헤어 가닥 결이 약함.
- v2: `HEAD_LIFT 0.035·HEAD_C 0.915·taper 0.17`, 눈꺼풀 flush, 콧대 하향·완화, 입술 #D0725E·부피 확대·입꼬리 상승, 프린지 하향, `hair_shell_off` 도입·가닥 25개·`hair_tip` 2개 추가.
- v3(최종): 눈꺼풀 덮개 (0.044, 0.009, 0.016)로 돌출 제거, 콧대 상단 `NOSE_Z+0.078`로 단축, 입술 #D47A66·반폭 축소·입 선 얇게, 프린지 추가 하향(이마 축소), 락 오프셋 0.55배·두께 축소로 실루엣 혹 완화, 귀 얇게(scale 0.54, 0.84, 1.00).

## 4. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 646,551 B, md5 `adb3be9596c07285f158100b6c66f65b`)
- 달라진 점 3줄:
  1. 얼굴형이 짧은 턱·통통한 볼의 둥근 사람형으로 바뀌고(하관 17% taper, 목 단축), 눈매가 반쯤 감긴 가로 아몬드형 + 위 눈꺼풀/속눈썹 선 + 낮은 눈썹으로 레나 참조 사진의 특징을 살림.
  2. 콧대·콧방울·붉은 코끝과 윗입술(컵틱스 보우)·아랫입술(clay_lips #D47A66)·얇은 입 다문 선이 추가되어 코·입이 장난스러운 한 줄에서 벗어남.
  3. 헤어가 물결 클럼프 셸 + 낮춘 프린지 2개 + hair_part_crown + 볼륨 락 7개 + 끝 컬 hair_tip 2개 + 가닥 릿지 25개로 볼륨과 머리카락 결이 생기고, 양쪽 귀·속귀·진주 귀걸이가 보임.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다.

## 5. 계약·검증 실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - Blender 빌드 2회 md5 동일 `487cc5baed264acce6e8a7127ba6eff5`, bytes 6,589,144, verts 31,695·tris 41,844·materials 13·images/textures 2/2·height(glTF Y) 1.3277, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `adb3be9596c07285f158100b6c66f65b`, `DIMS OK` 1920×1080, render_ms 134/126(최신 스모크; 직전 130/124 — 회차 변동), texture_bytes 27,773,608, anim.mp4 53,309 B·md5 `2b862651a5779ca9aca8837211f32c48`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=13 pbr_prims=7`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (기존 4씬 동일)
- 산출물: `rena_clay.glb` 6,589,144 B·md5 `487cc5baed264acce6e8a7127ba6eff5`; `build_meta.json` 22,635 B·md5 `6dfbfef3f8e06ae4dcae0c028fbef903`·scale "bust height 1.328 units"; `README.md` 8,146 B·md5 `31b273b0e4331f75ca98087d576bae8c`·헤어 구성 "hair_part_crown 1 + 볼륨 락 7 + hair_tip 2 + 가닥 25" (reviewer low 2건 수정 후 재빌드, GLB·PNG md5 불변); PNG 646,551 B·md5 `adb3be9596c07285f158100b6c66f65b`; 80개 파트·clay_lips #D47A66, bbox Blender X ±0.371·Y -0.28935..0.38933·Z 0..1.32769
- 엔진 `stage3/src/**`·baseline·기존 자산 수정 0, 레퍼런스 이미지 저장소 복사 0, `git diff --check` clean.
- reviewer 정적 검수: [4차 검수](../review/teaser-clay-rena-round4-2026-12-17.md) §4 참조.

## 6. 변경 파일

- 수정: `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`(헤더 주석), `stage3/smoke_teaser_clay_rena.sh`(prims 패턴 1곳), `stage3/assets/teaser/clay/README.md`, `build_meta.json`, `rena_clay.glb`, `docs/design/teaser-clay-round3.md`(상단 대체 안내 1줄).
- 신규: `docs/design/teaser-clay-rena-round4.md`, `docs/review/teaser-clay-rena-round4-2026-12-17.md`.
- 산출물(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`.
- 미변경: `stage3/src/**`, 기존 baseline, 기존 자산, 정호/다른 씬.
