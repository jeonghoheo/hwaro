# 파일럿 12초 v1 — 3D 재조형 v1 S2 G1 프리뷰 r1 (rena_master_v1)

- **상태**: S1 GLB `rena_master_v1.glb` 첫 3D 프리뷰(G1) 생성·검증 완료. **사용자 시각 승인 대기 (G1)** — 완료 아님. 빌더·GLB·기존 씬·기존 문서 무수정.
- **날짜**: 2026-12-25
- **대상**: `stage3/assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb` (md5 `2d71d0329533e4b3bc38d375ee0c0841`, 6,638,488 B, 45,760 tris, 15 prims, height 1.0951 m, S1 계약 25/25). 렌더 전후 GLB md5 동일.
- **마스터 레퍼런스**: `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png` (1122×1402, md5 `2c9eef7de4f6972e66872187c9913be5`).
- **필수 문구**: **사용자 시각 승인 대기 (G1)**.

## 신규 산출물

| 종류 | 경로 |
| --- | --- |
| 씬 | `stage3/scenes/teaser_clay_p3_rena_master_v1.js` |
| 스모크 | `stage3/smoke_teaser_clay_p3_rena_master_v1.sh` |
| 프리뷰 PNG | `stage3/artifacts/clay_p3/rena_master_v1/front_1080p.png` (faceFront, 1920×1080) |
| | `stage3/artifacts/clay_p3/rena_master_v1/view34_1080p.png` (face34, 1920×1080) |
| | `stage3/artifacts/clay_p3/rena_master_v1/side_1080p.png` (faceSide, 1920×1080) |
| | `stage3/artifacts/clay_p3/rena_master_v1/frontLower_1080p.png` (faceFrontLower, 1920×1080) |
| | `stage3/artifacts/clay_p3/rena_master_v1/front_master_1280x1600.png` (faceFrontMaster, 1280×1600, master framing) |
| | `stage3/artifacts/clay_p3/rena_master_v1/result.json` · `result_portrait.json` (스모크가 복사) |
| 마스터 대조 | `stage3/artifacts/pilot_12s_v1/remodel_v1/preview_r1/compare.png` (2324×1568, 왼쪽 마스터 / 오른쪽 동일 프레이밍 front 렌더, 라벨 포함) |
| 이 문서 | `docs/review/pilot-12s-v1-remodel-v1-r1.md` |

### 뷰 PNG md5 (스모크 산출, 직접 열람함)

| 뷰 | 파일 | 크기 | md5 |
| --- | --- | --- | --- |
| faceFront | `front_1080p.png` | 1920×1080 | `4cb665163b07f85a74b34ceae89d6bd6` |
| face34 | `view34_1080p.png` | 1920×1080 | `2170850b1120252ea580b3f8378a859f` |
| faceSide | `side_1080p.png` | 1920×1080 | `97fda614775e4f5ad21c2cfce3609b94` |
| faceFrontLower | `frontLower_1080p.png` | 1920×1080 | `9a9f31b62fa022628f35e0201d73a486` |
| faceFrontMaster | `front_master_1280x1600.png` | 1280×1600 | `6efff0772de234d00b8af6c3b57aba8b` |
| compare | `compare.png` | 2324×1568 | `b96f1d576cf01a2920ef4d55b2b23bb7` |

## 실행 명령·소요

- 스모크(최종, FIXED md5 확정 후): `cd stage3 && /usr/bin/time -p bash smoke_teaser_clay_p3_rena_master_v1.sh` → rc=0, 마지막 줄 `CLAY P3 RENA MASTER_V1 SMOKE OK`, real 8.14 s. 내부 렌더 `render_ms 1080p=1106/1115 portrait=496`, `texture_bytes=44362408` (상한 134,217,728, 여유 있음; 장면 그림자 없음).
- 참고: 최초 성공 렌더(run2, 7.80 s)에서 4뷰·세로 뷰 md5를 얻어 `FIXED_MD5`/`FIXED_PORTRAIT_MD5`에 고정한 뒤 최종 스모크를 재실행해 고정 md5 일치를 확인했다. 세로 카메라 배경 보정 후 세로 md5만 변경되어 최종값 `6efff077…`으로 확정.
- 장면 배경 보정 라운드(run3: 7.8 s대)에서 세로 모드 clear의 rendered 배경을 실측 샘플링(center edge (183,181,179) ≈ S0 `#B7B5B3`; vignette로 코너 (176,174,173))하고 최종 스모크 실행.
- compare.png 생성: 로컬 Pillow(PIL 11.3.0) 스크립트, 마스터 1122×1402 → 1120×1400, 세로 렌더 1280×1600 → 1120×1400 리사이즈 후 라벨·푸터 합성(외부 전송·생성 모델 미사용).
- S0 정량 재확인: `cd stage3 && node tools/measure_clay_p3_rena_master_v1.mjs` → `S0_GATE_SUMMARY pass=21 fail=0 total=21` (rc=0).
- Blood 호환성: `cd stage3/tools/blood && blood run hwaro_tools.smoke_runner.main -- smoke_teaser_clay_p3_rena_master_v1 ..` → `SMOKE_RUNNER FAIL unknown smoke=smoke_teaser_clay_p3_rena_master_v1 (see --list)` rc=2.

## 씬·뷰셋·카메라 결정

- **기존 뷰셋 채택**: fork 원본 `teaser_clay_p3_rena_color1.js`의 실제 샷은 `faceFront / face34 / faceSide / faceFrontLower` 4개이며 "back" 샷은 없다. 기존 color1 산출물의 파일명 `back_1080p.png`는 실제로 이 `faceFrontLower` 샷의 저장 이름이었다(명칭 불일치). planner의 frontLower/back 표기 차이는 **실제 기존 씬 뷰셋(shot 이름)** 을 채택하고, 이번 산출 파일명은 실제 뷰에 맞춰 `frontLower_1080p.png`로 명명했다. (근거: 기존 씬 `SHOTS`와 `smoke_teaser_clay_p3_rena_color1.sh`의 `ART_NAMES=(front_1080p view34_1080p side_1080p back_1080p)`·`SHOT_NAMES=(faceFront face34 faceSide faceFrontLower)` 대조.)
- **4뷰(1920×1080)**: color1 씬과 동일 — `fov=26`, `D=1.13, EYE=0.86, LOOK=[0,0.86,0]`; face34 az 32°; faceSide pos [D,EYE,0]; faceFrontLower `D=0.95, EYE=0.78, LOOK=[0,0.78,0]`. `LIGHT`·`GRADE`(aa1, exposure 1.12, aces, bloom0, brightness 1.03, contrast 1.06, saturation 1.00, vignette 0.08)·`hw.kit.clay`(toon 3/0.50, wrap0.55, grain0.050, grainScale16, rim0.30)·clear `[0.070,0.074,0.082]` 동일.
- **마스터 프레이밍용 세로 1280×1600 `faceFrontMaster`**: params의 세로/가로 비율(`H > W`)로 자동 선택(데몬이 width/height/frames/fps 외 커스텀 params 키를 세션에 보존하지 않아 `params.portrait` 방식은 무효였고, 비율 추론으로 수정). 카메라는 S0 마스터 프레이밍에서 역산: 마스터 hair top y=8px ↔ 모델 1.0951 m, chin y=784px ↔ 0.647 m → 0.00057745 m/px, 프레임 높이 1402px = 0.8096 m; fov 26이면 `D=1.753`, `EYE=LOOK y=0.695`. S0 배경 `#B7B5B3`는 상속 GRADE(exposure 1.12+ACES)에서 어두워지므로 portrait clear를 linear `[0.606,0.592,0.577]`로 사전 보정했다. 4뷰 클로즈업은 기존 color1의 어두운 clear 관례 유지.

## 정량 게이트 판정 (S0 확정값 기준)

- 계약: `S0_GATE_SUMMARY pass=21 fail=0 total=21`. 15소재 hex 전부 정확(예: hair `#8B3C1A`, skin `#E7A882`, lips `#BB5945`, top `#D9A797`, iris outer `#72501E`, brow `#883C19`, stud `#C7AD94`). GLB 계약 25/25.
- 주요 비율(달성/목표/허용): faceW/faceH **0.7811** / 0.763 ±0.03 · forehead/faceW **0.5263** / 0.4744 ±0.06 · chin_lower/faceW **0.2252** / 0.2045 ±0.03 · jaw30/faceW **0.2896** / 0.3006 ±0.03 · eye-line from chin **0.5710** / 0.558 ±0.03 · IPD/faceW **0.5411** / 0.5252 ±0.03 · iris dia/IPD **0.2830** / 0.295 ±0.025 · pupil/iris area **0.1402** / 0.13 ±0.05 · brow components **2** (좌1·우1) · brow above eye **0.1755** / 0.169 ±0.045 · brow span/faceW **0.3613** / 0.337 ±0.06 · neck len/faceH **0.4460** / 0.435 ±0.035 · neck width/faceW **0.3666** / 0.3476 ±0.03 · nose len/faceH **0.2212** / 0.2318 ±0.05 · lips w/faceW **0.4306** / 0.456 ±0.06 · lips y from chin **0.2212** / 0.211 ±0.03 · studs **2** (diam/faceW **0.0360** / 0.036 ±0.012) · hair len/faceH **2.1986** / 2.157 ±0.15 · hair taper **0.635** (S0 실측 대역 **0.50–0.70**, 통과; planner 초안 ≤0.45는 S0 실측 대역으로 대체 — 채택하지 않음).
- **정량·시각 간극(한계 명시)**:
  - 주근깨는 S1에서 **미구현 확정**(UV/baseColorTexture 경로 없음). 프리뷰에 없음 — 위조·후처리 합성 금지. S0 검출: forehead 100 / nose 63 / cheekL 25 / cheekR 42 blobs.
  - 홍채 내부색 `#5E451D`는 15슬롯 단일 iris 소재(`#72501E`) 한계로 **미표현**. 렌더에서 홍채는 거의 검은 갈색 원판으로 보이고 동공·테두리·하이라이트 구분이 시각적으로 읽히지 않는다.
  - 홍채 정면 투영 가로 지름/IPD는 **0.235** (scaffold 눈 법선 yaw로 투영 축소). 게이트의 0.283은 세로/기하학 지름 기준 — 수치상 통과지만 정면 렌더 인상은 작고 어둡다.
  - 색: GLB baseColor는 S0 실측 hex와 정확히 일치하나, 상속 GRADE·LIGHT·clay 셰이딩 때문에 렌더 픽셀은 마스터보다 어둡고 채도가 높다(portrait 실측 샘플: skin (207,148,90) vs 마스터 (233,172,135); hair (84,1,0) vs (124,46,24); top (203,157,133) vs (227,178,161)). GLB 팔레트 불일치가 아니라 씬 조명·그레이드 영향이며 이번 라운드에서는 고치지 않고 기록만 한다.

## 마스터 대조 체크리스트 (모든 뷰 PNG 직접 열람)

| 항목 | 판정 | 근거 (관찰) |
| --- | --- | --- |
| 실루엣 | **부분 미달** | 정량 비율은 통과(0.7811 등). 그러나 얼굴이 평면적이고 광대·볼 곡선이 없어 길고 각진 인상. hairline이 뾰족한 V자(가운데 가르마 아님), 측면 실루엣은 납작한 판. |
| 턱 | **부분 미달** | chin_lower 0.2252 통과. 그러나 턱이 각진 V·평면 페이싯으로 보이고 턱밑 곡선이 딱딱하다(portrait, frontLower). |
| 목 | **부분 미달** | 비율 통과(visible 0.446, width 0.3666). 그러나 승모근/어깨 연결 없이 곧은 원통 기둥이 칼라에 꽂힌 형태라 시각적으로 더 길어 보인다(portrait, side). |
| 코 | **미달** | nose len 0.2212 통과. 그러나 콧등·콧방울·콧구멍 평면 구분이 거의 없는 완만한 돌출이며 profile에서 작은 쐐기로만 보인다(front, side, frontLower). |
| 눈썹 단일 | **부분 미달** | 컴포넌트 좌 1·우 1 통과, span/높이 통과. 그러나 끝이 직각으로 잘린 얇은 막대 두 개이며 아치·결·털 흐름이 없어 피부에 얹힌 막대처럼 보인다(모든 뷰; 34뷰에서 좌측 눈썹이 머리카락 경계에 걸림). |
| 홍채 | **미달** | 기하·hex 게이트 통과. 그러나 실제 렌더는 검은 테두리 + 어두운 갈색 원판이고 동공·rim·하이라이트가 구분되지 않으며 호박-올리브 홍채 인상이 없다. 눈꺼풀이 두툼한 피부 롤로 부풀어 있다. 내부색 `#5E451D` 미표현, 정면 가로 투영 비 0.235. |
| 주근깨 | **미달(미구현 확정)** | GLB에 없음(UV/baseColorTexture 없음). 프리뷰에서도 0개. 위조·합성 금지. S0 마스터에는 forehead/nose/cheek L/R에 100/63/25/42 blobs. |
| 스터드 2개 | **통과(부분)** | earring 컴포넌트 2개, diam/faceW 0.036 정확, front/34/side에서 양쪽 모두 보임. 다만 마스터의 진주광 구슬보다 작고 무광 베이지 회색 알갱이. |
| 입술 | **부분 미달** | 폭 0.4306·높이 위치 0.2212·hex `#BB5945` 통과. 그러나 렌더에서는 두툼한 진홍 스택 두 줄, 끝이 뭉툭하고 입꼬리 미소·윗입술 곡선이 없다. 마스터의 더스티 코랄 얇은 미소와 차이(front, portrait). |
| 락 흐름 | **미달** | 머리: 매끈한 캡 + 세로로 곧게 떨어지는 커튼 시트(세로 스트라이프·평평한 끝단). 마스터의 굵은 물결 락·가운데 가르마 볼륨·레이어드 흐름 없음. side/34에서 캡-커튼 경계선과 띠 사이 홈이 보인다. |
| taper | **통과** | 0.635 (S0 대역 0.50–0.70). planner 초안 ≤0.45는 S0 실측 대역으로 대체. |
| 무광 | **부분 통과** | 금속 0·roughness 0.88–0.94, 렌더에 광택·플라스틱 하이라이트 없음(무광). 다만 노멀 grain이 균일하고 거칠어 마스터의 고운 클레이 질감보다 석고/스티로폼 인상. |
| 이음새 | **미달** | 캡-커튼 봉제선(34·side), 눈꺼풀-얼굴 교차면, 떠 있는 눈썹 막대, 칼라 토러스-상의 돔 접합, 어깨·팔 별도 덩어리 사이 골(portrait), 커튼 끝 절단면. |
| 배경 | **조건부 통과** | master framing portrait: 중앙 배경 (183,181,179) ≈ S0 `#B7B5B3`, vignette로 코너 (176,174,173) 약간 어두움. 4뷰 클로즈업은 기존 color1의 어두운 clear(배경은 GLB 소유가 아닌 scene-owned). |
| 크루넥 | **부분 미달** | 존재함(토러스 칼라 + 핑크 돔 상의, hex `#D9A797`). 그러나 얇은 고리를 둥근 돔 위에 얹은 형태이고 니트 밴드·어깨로 이어지는 크루넥 구조가 아니며, 어깨/팔은 잘린 덩어리로 보인다(portrait). |

## 시각 결함 목록 (이번 라운드 미수정, 기록만)

1. **머리카락**: 물결 락·가운데 가르마·볼륨·레이어드 흐름 부재. 캡+커튼 시트가 매끈한 헬멧처럼 보이고 색이 어두운 진홍빛으로 렌더됨(최대 격차).
2. **눈**: 홍채가 검은 테두리의 어두운 원판으로 보여 호박-올리브 색·동공·하이라이트가 읽히지 않음. 속눈썹 없음, 눈꺼풀 롤이 두툼.
3. **눈썹**: 직선 막대, 직각 끝, 아치·질감 없음, 34뷰에서 머리카락 경계에 걸림.
4. **얼굴 평면**: 볼·광대·인중·입가 곡선 부족, 코 디테일 약함, 하드 페이싯 인상.
5. **주근깨 없음**: S1 미구현 확정(한계).
6. **입술**: 지나치게 두껍고 진한 붉은색, 뭉툭한 끝, 미소 없음.
7. **목·어깨·상의**: 목 원통, 칼라 고리, 상의 돔·어깨·팔 덩어리 분리 및 절단.
8. **이음새**: 캡/커튼, 눈꺼풀, 눈썹, 칼라, 어깨, 커튼 끝단.
9. **질감·색**: 노멀 grain이 균일·거침; 상속 GRADE/LIGHT로 hair 과포화·어두움, skin 주황기, top 둔탁(ALBEDO hex는 S0와 일치).
10. **프레이밍**: 4뷰는 기존 클로즈업 관례이며, 마스터 대조는 portrait `faceFrontMaster`(fov 26, D 1.753) 기준. 세로 배경 코너는 vignette로 약간 어둡다.

## 첫 컷(front) PNG·마스터 대비 달라진 점 3줄

- **첫 컷(front)**: `stage3/artifacts/clay_p3/rena_master_v1/front_1080p.png` (faceFront, 1920×1080, md5 `4cb665163b07f85a74b34ceae89d6bd6`). 마스터 동일 프레이밍 대조는 `stage3/artifacts/clay_p3/rena_master_v1/front_master_1280x1600.png` / `preview_r1/compare.png`.
- 달라진 점 1: **머리카락**이 마스터의 구리빛 굵은 물결 락·가운데 가르마 볼륨이 아니라 어두운 진홍빛 매끈 캡 + 곧은 커튼 시트로, 가르마 홈·락 흐름·웨이브가 없다.
- 달라진 점 2: **눈·눈썹**이 마스터의 호박-올리브 홍채·뚜렷한 동공·속눈썹·아치 눈썹이 아니라 검은 테두리의 어두운 갈색 원판 눈 + 부푼 피부 눈꺼풀 + 직선 막대 눈썹이다.
- 달라진 점 3: **피부·주근깨·입술·목** — 주근깨 0개(미구현 확정), 피부는 평면적이고 주황기가 강하며 입술은 두껍고 진한 붉은색, 목은 길고 원통형이며 크루넥은 얇은 고리+돔 상의로 보인다.

## Blood 큐 판정

- `stage3/tools/blood/smoke_runner.blood` 존재(읽기 전용). smoke 이름→성공 마커 화이트리스트를 `marker_for()`에 하드코딩하고 `<dir>/<name>.sh`를 bash로 실행하는 구조.
- 신규 `smoke_teaser_clay_p3_rena_master_v1` 이름은 목록에 없어 실행 시 `SMOKE_RUNNER FAIL unknown smoke=smoke_teaser_clay_p3_rena_master_v1 (see --list)` rc=2로 거부된다(실행 확인). Blood 파일은 수정 범위 밖(읽기 전용)이라 alias 등록 불가 → 보조 사용 불가.
- planner 명세의 bash smoke(2회 렌더 md5 동일)가 본 계약이므로 **`smoke_teaser_clay_p3_rena_master_v1.sh`를 정본**으로 검증했다. 충돌 사유: Blood smoke_runner의 정적 smoke 이름 화이트리스트 미등재(신규 스크립트용 확장 미지원).

## 검증 기록

- `bash smoke_teaser_clay_p3_rena_master_v1.sh` (stage3) → rc=0, `CLAY P3 RENA MASTER_V1 SMOKE OK`; 4뷰 1920×1080 각각 **2회 렌더 md5 동일** + 고정 md5 일치(위 표), 세로 1280×1600 2회 렌더 md5 동일 + 고정 md5 일치; 4뷰 서로 상이; dims 검증; js_log 계약(GLTF load, 4뷰+portrait frame, CLAY11, POSTFX_HDR, finish/shadow 없음); texture_bytes 44,362,408 ≤ 134,217,728; GLB md5 렌더 전후 동일 `2d71d0329533e4b3bc38d375ee0c0841`; 기존 `rena_color1.glb` md5 `a8789e9c4c693700a2cd78dfad83e60d` 불변; 기존 GLB md5 불변식(원본 4 + P2 r1/r2/r3 + P3 proto/loop1/loop2/face1/face2/face3/face3_turn/color1 + master_v1) 전부 통과; build_meta 계약(p3_round master_v1, palette_kind master_v1, 11 hex, S0 승인/소스 md5, 25/25, freckles.implemented=false) 통과; prim 15쌍 meta==GLB 통과.
- 모든 뷰 PNG(4뷰 1080p + 세로 1280×1600)와 `compare.png` 직접 열람·판정 완료.
- 정리: 스모크 종료 시 데몬 shutdown·sock 삭제(trap), `run/clay_p3_master_v1_smoke_root`·로그·임시 파일은 검증 후 삭제. 커밋·푸시·외부 전송·이미지 재생성 없음.

## 판정

- **사용자 시각 승인 대기 (G1)** — S2 G1 프리뷰는 생성·기계 검증까지 완료했으나 미적 합격 판정은 사용자 몫이다. 시각 결함은 위 목록에 기록만 했고 빌더·GLB는 수정하지 않았다. 보정은 사용자 판정 후 다음 라운드에서 진행한다.
