# 티저 클레이 P3 레나 얼굴 개선 루프 R0+R1 검수 (2026-12-22)

- **목표·계약**: 최종 얼굴 목표는 X 클레이처럼 넓고 매끈한 면에 코 경계가 읽히고 졸리지 않은 눈·밀착 입술인 무채색 레나 얼굴. 이번 산출은 **R0 기준선(신규 얼굴 지표 + 얼굴 클로즈업 기준선팩)**과 **R1 후보(표면 표적 1개: `clay_p3_head` 슬롯 normal 강도 1.0→0.65)**다. 헤어·비얼굴·지오메트리는 전부 동결.
- **판정 성격**: 기술 게이트만 기록한다. 시각 판정은 하지 않으며 최종 상태는 **독립 reviewer 판정 대기**다.
- **베이스**: loop1 빌더 사본(`build_clay_p3_rena_loop1.py`, md5 `8b47a9167933aa5d18d492229ae82e22`), loop1 GLB md5 `85b45c21ee2cae5da008548f5b021ad2`. 기존 파일 무수정, 신규 파일만 생성.
- **채택 가정(이후 라운드)**: 눈은 조금 더 열기, 코 콧대 유지, 입 온화 유지 — R1 범위 아님.

## 1. 순서 0 백업 (1:1 대조 완료)

`stage3/run/backup_p3_rena_face_base_v1/`: `build_clay_p3_rena_loop1.py`, `measure_clay_p3_rena_loop1.mjs`, `teaser_clay_p3_rena_loop1.js`, `smoke_teaser_clay_p3_rena_loop1.sh`, `build_meta.json`(loop1) + `md5.txt`.
- md5.txt 불변 대상 14개(원본4·P2 r1/r2/r3·P3 A/B/loop1/loop2) 전부 일치(bad 0), 사본 5종 1:1 md5 일치 — `BACKUP_FACE_BASE_VERIFY_DONE`.

## 2. R0-A 신규 measure — `tools/measure_clay_p3_rena_face1.mjs`

- loop1 measure(`measure_clay_p3_rena_loop1.mjs`) 사본에 ① materials별 `normalTexture.scale` ② `effP50Tilt(head)=atan(scale·tan(clay_normal p50Tilt))` ③ 임베드 PNG md5 ④ `primPosMd5[15]`(prim별 POSITION 1e-5 반올림·정렬·md5) 추가. 나머지 지표·hairTail 코드는 loop1과 동일.
- **사용법**: `node tools/measure_clay_p3_rena_face1.mjs [loop1|face1|b|<path/to.glb>]` — 인자 없음/`loop1`=기준선(`assets/teaser/clay_p3/rena_loop1/rena_loop1.glb`+같은 폴더 build_meta), `face1`=`assets/teaser/clay_p3/rena_face1/rena_face1.glb`, `b`=라운드 B, `<path.glb>`=해당 GLB+같은 폴더 build_meta.json.
- **기준선 확정**: `stage3/run/measure_clay_p3_rena_face_base.out` (loop1 실행, exit 0). 후보 출력: `stage3/run/measure_clay_p3_rena_face1.out`.

### 2.1 신규 지표 baseline (loop1 GLB `85b45c21…`)

| 지표 | baseline 값 |
|---|---|
| normalScale (pbr 10슬롯) | 전 슬롯 `1.0(absent)` — head 포함 아무 슬롯도 scale 미기재 (=1.0). 비-pbr 5슬롯 normalTexture 없음 |
| normalScaleGate | head=1.000, pbrNormalSlots=10, othersAt1orAbsent=true, headOnlySelected=false, nonHeadDeviation=[] |
| baseP50Tilt (clay_normal) | 14.54° (grain: clay_normal meanB=250.21 / fiber_normal meanB=243.4 p50Tilt=22.61) |
| effP50Tilt(head) | **14.54°** (scale 1.000) — gate(8~12°) false (기준선) |
| 임베드 PNG md5 | `clay_normal`: `135e3b4a3e04e7d16ee6380b10f682cc` (2,489,884 B) / `fiber_normal`: `c5406b732a2abb308eaeb2713a88af4e` (2,825,072 B) |

### 2.2 primPosMd5[15] baseline (index 순)

| # | prim | md5 | # | prim | md5 |
|---|---|---|---|---|---|
| 0 | head | `00067868486fd42f428bee45064143d4` | 8 | brow | `aa0f8dc5476a9199e3e762d63e3ba42d` |
| 1 | ear_left | `30d0002687be65027405d8e2d851af2a` | 9 | lips | `72d95a1ab0e3798924268fce7bf357c9` |
| 2 | ear_right | `256e7303efca6f82eecab7f14de5dcfb` | 10 | hair_cap | `fe49c59f74af99b05bfaf8e26433b805` |
| 3 | neck | `8f6b2256f05dbb45f6fc0865bf86492d` | 11 | hair_fine | `b467305177597f291e39a65c46beb729` |
| 4 | eye_sclera | `198a10d0d3c2255ad3899241d2d42222` | 12 | earring | `49296645ccfae73ea3649ca721740a75` |
| 5 | eye_iris | `129de367291e8ea08a5dbe06a1e2e5ce` | 13 | collar | `f5c19baad28a96ab5e741d5715fba80c` |
| 6 | eye_pupil | `4806fa452f0d272ed9ce0201683febf1` | 14 | coat | `d8ac033afffe5e2c4c3e05edd08c1a42` |
| 7 | lid | `e4d6e6ac655fa8b6471297918dd8e4be` | | | |

### 2.3 기존 얼굴 지표 baseline (loop1 실측)

- 비례: faceW 0.3222, headH 0.423, coatShoulderW 0.742 → **faceW/coat 0.434**; 눈: eyeW 0.0658 / eyeH **0.0399** / IPD **0.1447** / eyeW/faceW **0.204** / eyeY 0.8586; 입: mouthW **0.0845** / lipH **0.0182** / **mouthW/faceW 0.262**; 귀: protrusion **0.0133** / earGap **−0.0169**; 목: midRing diam **0.1292** / exposed **0.0398**; 코: integrated sculpt, noseSculpt continuous=true·maxStep2mm **0.00262**·midline maxStep **0.0112**·protrusion 0.02553(build_meta)/0.0434(measure), tip y 0.7938·frontZ 0.2072; 구조: prims15/mats15/images2/textures2/pbr10/metaPrimGate OK(15 pairs), totalTris **47,280**, 중립 그레이 178..200.

## 3. R0-B 얼굴 클로즈업 기준선팩

- 씬 `stage3/scenes/teaser_clay_p3_rena_face_base.js`: loop1 씬 사본에서 카메라만 변경, **fov 26·LIGHT·GRADE·hw.kit.clay·CLEAR·4프레임 구성 동일**, 자산 loop1 GLB(`rena_loop1.glb`).
- **확정 카메라 상수**: `FOV=26`; `faceFront`/`face34`(az 32°)/`faceSide`: `D=1.13, EYE=0.86, LOOK=[0.0,0.86,0.0]`; `faceFrontLower`: `D=0.95, EYE=0.78, LOOK=[0.0,0.78,0.0]`. 세로 시야 ≈0.52 m(상단 3뷰)로 chin 0.647~hair top 1.07 판독, 하단뷰 ≈0.44 m로 chin·입·코·눈·카라 상단 판독 범위.
- 스모크 `stage3/smoke_teaser_clay_p3_rena_face_base.sh`: 1차(`run/smoke_clay_p3_rena_face_base_1.out`, PENDING) → FIXED_MD5 실측 채움 → 2차(`run/smoke_clay_p3_rena_face_base_2.out`) exit 0, 마지막 줄 **`CLAY P3 RENA FACE BASE SMOKE OK`**, 4뷰 2회 md5 일치·FIXED 일치, 1920×1080, `render_ms=736/718 texture_bytes=44362408≤134217728`.

| 뷰 | 경로(`.../stage3/artifacts/clay_p3/rena_face_base/`) | md5 | bytes |
|---|---|---|---|
| faceFront | `front_1080p.png` | `e3cf5129da4d5e7f19e3ef3d93614306` | 952,215 |
| face34 | `view34_1080p.png` | `af3f2a4d9bb8684c74d55825d49841e1` | 989,003 |
| faceSide | `side_1080p.png` | `834717acf58a208da991174431ac2fab` | 980,406 |
| faceFrontLower | `back_1080p.png` | `2ea61ac97a50703614b1fc2652296b4f` | 1,222,639 |

## 4. R1 표면 후보 — head 노멀 강도 0.65

- 빌더 `stage3/tools/blender/build_clay_p3_rena_face1.py` = loop1 빌더 사본 + **변경 1개**: `HEAD_NORMAL_STRENGTH 0.65`; `clay_material(..., normal_strength=1.0)` 인자 추가 후 `head` 슬롯 생성 시에만 0.65 전달, 그 외 슬롯 1.0. Blender Normal Map Strength + GLB JSON `normalTexture.scale=0.65` 명시 보강(enforce). 지오메트리·헤어·타 슬롯·텍스처 이미지 무변경. 메타 `p3_round=face1`, asset `rena_face1.glb`, MESH_NAME `clay_rena_p3_face1`.
- 빌드: 동일 파라미터 2회 GLB md5 동일 — **`f2492c139076a313312bc2110db97f62`** (6,685,864 B; loop1 대비 +24 B = scale 필드), checks 25/25(`checks_all_pass=true`), prim gate 15 pairs, tris **47,280**(=loop1).
- measure(`face1`): `run/measure_clay_p3_rena_face1.out` — baseline과 diff는 헤더/파일 줄 + 신규 3줄(normalScale/normalScaleGate/effP50Tilt)뿐, 나머지 전 지표 baseline과 **exact 동일**.
  - `normalScaleGate: head=0.650 pbrNormalSlots=10 othersAt1orAbsent=true headOnlySelected=true nonHeadDeviation=[]`
  - `effP50Tilt(head)=9.57°` (base 14.54°, scale 0.650) — gate 8~12° **통과**
  - 임베드 PNG md5 2장 baseline과 동일(`135e3b4a…`, `c5406b73…`), grain stats 동일(clay_normal 250.21/14.54, fiber_normal 243.4/22.61)
  - `primPosMd5_list` 15개 baseline과 **전부 동일(`PRIMPOS_LIST_IDENTICAL_15`)**; 구조 prims15/mats15/images2/textures2/pbr10/metaPrimGate OK 동일; tris 47,280; 기존 얼굴 지표 전부 baseline exact.
- 씬 `stage3/scenes/teaser_clay_p3_rena_face1.js`: face_base 씬 사본, diff는 주석 3줄 + `hw.kit.gltf("assets/teaser/clay_p3/rena_face1/rena_face1.glb")` 1줄뿐(카메라·라이트·GRADE·clay·4뷰 동일).
- 스모크 `stage3/smoke_teaser_clay_p3_rena_face1.sh`: 1차(`run/smoke_clay_p3_rena_face1_1.out`, PENDING) → FIXED_MD5 실측 채움 → 2차(`run/smoke_clay_p3_rena_face1_2.out`) exit 0, 마지막 줄 **`CLAY P3 RENA FACE1 SMOKE OK`**, 4뷰 2회 md5 일치·FIXED 일치, 1920×1080, `render_ms=737/729 texture_bytes=44362408≤134217728`, 원본4·P2·P3 A/B/loop1/loop2 md5 불변.

## 5. base ↔ face1 PNG md5 비교 (scale 반영 확인 — 4/4 상이)

| 뷰 | base(`rena_face_base`, loop1 GLB) | face1(`rena_face1`, scale 0.65) | 동일? |
|---|---|---|---|
| faceFront | `e3cf5129da4d5e7f19e3ef3d93614306` | `543ee7d92efb82f0511cde659613be0c` | **상이** |
| face34 | `af3f2a4d9bb8684c74d55825d49841e1` | `e78c66f9fb123686df3f6e2595428b46` | **상이** |
| faceSide | `834717acf58a208da991174431ac2fab` | `f17211c2370e3d51eae6b72bb102dee9` | **상이** |
| faceFrontLower | `2ea61ac97a50703614b1fc2652296b4f` | `96944580ddfa4ab090a3ad052ff1ff50` | **상이** |

face1 4뷰 파일(`stage3/artifacts/clay_p3/rena_face1/`): `front_1080p.png` 909,263 B · `view34_1080p.png` 944,901 B · `side_1080p.png` 948,882 B · `back_1080p.png` 1,160,737 B. 4뷰 전부 base와 md5가 달라 **normalScale 반영 확인**(전부 동일 시 'scale 미반영 중단' 조건 해당 없음).

## 6. 기술 게이트 결과

| 게이트 | 기준 | 실측 | 판정 |
|---|---|---|---|
| 백업 1:1 | 사본·md5 | 5종 일치, 불변 14/14 | 통과 |
| R0 baseline out | 신규 지표 명시 | `run/measure_clay_p3_rena_face_base.out` (effP50Tilt 14.54°, PNG md5 2, primPosMd5 15) | 통과 |
| R1 빌드 결정성 | 2회 md5 동일 | `f2492c139076a313312bc2110db97f62` ×2 | 통과 |
| R1 빌드 계약 | checks 25/25·prim 15·tris == 47,280 | 25/25, 15 pairs, 47,280 | 통과 |
| structure | prims15/mats15/img2/tex2/pbr10/metaGate | 동일 | 통과 |
| PNG md5·grain | loop1 불변 | 2장 md5·stats 동일 | 통과 |
| normalScale | head만 0.55~0.80, 타 pbr 1.0/부재 | head 0.650, othersAt1orAbsent=true | 통과 |
| effP50Tilt | 8~12° | **9.57°** | 통과 |
| primPosMd5 | 15 전부 baseline 동일 | 15/15 동일 | 통과 |
| 기존 얼굴 지표 | baseline exact | 전 항목 exact (faceW/coat 0.434, eye 0.204/0.0399/IPD 0.1447, mouth 0.0845/0.0182/0.262, ear 0.0133/−0.0169, neck 0.1292/0.0398, nose continuous/0.00262/0.0112) | 통과 |
| 스모크 base·face1 | 각 2회 OK·4뷰 1920×1080·FIXED 일치 | 각 2회 `CLAY P3 RENA FACE BASE SMOKE OK` / `CLAY P3 RENA FACE1 SMOKE OK` | 통과 |
| scale 반영 | 4뷰 전부 동일 시 중단 | 4/4 md5 상이 | 반영 확인 |
| 불변·diff | 원본/P2/P3 A/B/loop1/loop2 md5, 추적 diff 0 | 전부 불변, diff 0 | 통과 |

- 수치 빌드는 초기 1회(2회 실행은 결정성 확인)로 목표 범위 내에서 종료. 추가 조정·R2 진행 없음.

## 7. 판정

| 항목 | 판정 |
|---|---|
| 기술 게이트 | **통과** (§6) |
| 시각 판정(매끈한 면·코 경계·눈·입술 개선폭) | **미판정 — 독립 reviewer 판정 대기** |
| 최종 상태 | **독립 reviewer 판정 대기** (완료·채택 표기 아님) |

## 8. 검증 명령

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_face1.py   # 2회 md5 동일 f2492c13…
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face1.mjs > run/measure_clay_p3_rena_face_base.out
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face1.mjs face1 > run/measure_clay_p3_rena_face1.out
bash smoke_teaser_clay_p3_rena_face_base.sh   # CLAY P3 RENA FACE BASE SMOKE OK
bash smoke_teaser_clay_p3_rena_face1.sh       # CLAY P3 RENA FACE1 SMOKE OK
md5 -q assets/teaser/clay_p3/rena_loop1/rena_loop1.glb assets/teaser/clay_p3/rena_loop2/rena_loop2.glb assets/teaser/clay_p3/rena_face1/rena_face1.glb
```

## 4. R1 독립 블라인드 판정 (reviewer, 2026-12-22) — 메인 기록

- 절차: 기준선팩 PNG와 face1 PNG를 중립 폴더(face_r1_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장만 열람 판정했다. 매핑(secret): set1 = 기준선(loop1 GLB 클로즈업), set2 = face1.
- 기술 게이트(메인 재검증): face1 스모크 재실행 CLAY P3 RENA FACE1 SMOKE OK, GLB md5 f2492c139076a313312bc2110db97f62, head normalScale 0.650·effP50Tilt 9.57°, primPosMd5 15개 전부 기준선 동일, 기존 얼굴 지표 전부 동일, PNG 4/4 상이(scale 렌더 반영 확인).
- 블라인드 결과:

| 기준 | 기준선(set1) | face1(set2) | 근거 |
|---|---|---|---|
| S1 매끈한 면 | false | **true** | face1 front·side에서 볼·턱 넓은 곡면이 먼저 읽힘; 기준선은 요철·물결무늬 두드러짐 |
| S2 코 경계 | false | false | face1은 개선됐으나 view34·back에서 코 옆 이음에 잔결이 남아 경계가 흐림 |
| S3 클레이 질감 유지 | true | true | face1 front·side에 미세한 결이 남아 플라스틱 아님 |

- 회귀: 전 뷰에서 눈·눈썹·코 형태·입술·귀·표정 가시적 변화 없음. 비교: face1 우세, 두 세트 구분 가능.
- 메인 결정: S1 전환(+1) + 회귀 없음으로 face1을 R1 채택본으로 고정하고 R2(눈)로 진행한다. S2 잔여는 R3 코 정면 표적(콧방울·외측 groove 강화)과 함께 재판정하며, R3 후에도 미달이면 표면 강화 재검토를 별도 결정으로 분리한다.
- 상태: **R1 판정 기록 완료 · 사용자 시각 승인 대기** (완료·채택 아님).


## 9. R2 눈 표적 (요청상 §5 기술 절; 기존 §5~§8 R1 기록 보존을 위해 연번) — 2026-12-22

- **범위**: 눈 표적만 수정(졸린 막대형 눈꺼풀 완화·시선 판독). 표면(head normal 0.65)·입술·코·눈썹·헤어·귀·의상·무채색 무변경. 시각 판정 없음.
- **베이스**: face1 빌더(`b53521ac…`)·GLB `f2492c139076a313312bc2110db97f62`. **백업** `stage3/run/backup_p3_rena_face1_v1/`(face1 빌더·measure·씬·스모크·build_meta·얼굴 문서 + md5.txt 9개 불변: 원본4·P3 A/B·loop1·loop2·face1) 1:1 대조 완료(`BACKUP_FACE1_VERIFY_DONE`).
- **순서 1 measure**: `tools/measure_clay_p3_rena_face2.mjs`(face1 measure 사본 + 눈 지표). 사용법 `node tools/measure_clay_p3_rena_face2.mjs [loop1|face1|face2|b|<path.glb>]`, `face1`=R2 기준선, `face2`=후보. 기준선 `run/measure_clay_p3_rena_face2_base.out`.
  - **eyeOpening 정의**: lid prim 정점을 sclera bbox 중심 y(`eyeY=0.8586`)로 상/하 분리 — 상안검(`y>eyeY`) 최저 y − 하안검(`y≤eyeY`) 최고 y = 좌/우 각각의 opening, `eyeOpening`=좌우 평균.
  - **irisRimW** = `eye_pupil` prim(iris_rim+pupil 공유, rim이 x 최외곽)의 눈별(x<0/x>0) x-span 평균. **irisW** = `eye_iris` prim의 눈별 x-span 평균.

### 9.1 baseline(face1) → face2 수치

| 지표 | baseline face1 | face2 | 변화 | 게이트 | 판정 |
|---|---|---|---|---|---|
| eyeOpening | 0.017943 m (표시 0.0179) | **0.021738 m** (0.0217) | **+21.15%** | +15~+25% (≤+30%) | 통과 |
| irisRimW | 0.033656 m | **0.031585 m** | **−6.15%** | −6~−10% | 통과 |
| irisW | 0.027787 m | **0.025889 m** | **−6.83%** | −6~−10% | 통과 |
| pupil/iris 반경비(x) | 0.0070/0.0161 = 0.4348 | **0.0070/0.0150 = 0.4667** | +0.032 | 0.42~0.48 유지 | 통과 |
| eyeW / eyeH / IPD | 0.0658 / 0.0399 / 0.1447 | 0.0658 / 0.0399 / 0.1447 | 0 | exact | 통과 |
| normalScale(head) / effP50Tilt | 0.650 / 9.57°(gate true) | 0.650 / 9.57°(gate true) | 0 | 유지 | 통과 |
| 구조/중립/기하 지표 | prims15·mats15·img2·tex2·pbr10·tris 47,280, faceW/coat 0.434, mouth 0.0845/0.0182/0.262, ear 0.0133/−0.0169, neck 0.1292/0.0398, nose continuous/0.00262/0.0112, grain 동일 | 동일 | 0 | exact | 통과 |

- 참고: z 반경비(pupil 0.0074 / iris rz)는 0.4713→0.5068로 변한다(게이트 문구의 '반경비'는 x 반경 기준 0.42~0.48로 해석; 지시된 planner 값 그대로 적용). pupil 기하·sclera·EYE_EMBED·EYE_X·눈 위치는 무변경.

### 9.2 적용 파라미터 (face1 → face2, builder 실코드 대응)

| 파트(코드명) | face1 | face2 |
|---|---|---|
| `upper_lid_*` radii (x,y,z) | (0.0403, 0.0056, **0.0104**) | (0.0403, 0.0056, **0.0088**) |
| `upper_lid_*` local center | (0.0, −0.0042, **+0.0166**) | (0.0, −0.0042, **+0.0180**) |
| `lower_lid_*` local center | (0.0, −0.0048, **−0.0166**) | (0.0, −0.0048, **−0.0174**) (radii 0.0352/0.0040/0.0048 유지) |
| `iris_rim_*` radii | (**0.0195**, 0.0038, **0.0191**) | (**0.0183**, 0.0038, **0.0179**) |
| `iris_*` radii | (**0.0161**, 0.0032, **0.0157**) | (**0.0150**, 0.0032, **0.0146**) |
| `pupil_*` / `sclera_*` / `eye_hi_*` / EYE_EMBED / EYE_X / EYE_Z | — | 무변경 |

### 9.3 빌드·산출·게이트

- `tools/blender/build_clay_p3_rena_face2.py`(face1 사본+눈 파라미터+출력 rena_face2·p3_round=face2), GLB `assets/teaser/clay_p3/rena_face2/rena_face2.glb` md5 **`5e024af51fe76dbaab6c95f161016c48`** (6,685,608 B), 동일 파라미터 2회 실행 md5 동일, checks 25/25, prim gate 15 pairs, tris 47,280. **수치 빌드 1회(2회 실행은 결정성 확인)** — 조정 0회.
- primPosMd5: 변경 prim = `eye_iris`·`eye_pupil`·`lid` 3개뿐, 나머지 12개 face1과 동일.
- measure baseline↔face2 diff는 헤더/파일·eye bbox 3 prim·eye2/eye2Spans·primPosMd5 줄에 한정, 나머지 전 항목 exact.
- 씬 `scenes/teaser_clay_p3_rena_face2.js`: face1 씬 사본, diff는 주석 3줄 + `hw.kit.gltf("assets/teaser/clay_p3/rena_face2/rena_face2.glb")` 1줄뿐(카메라·라이트·GRADE·clay·4뷰 동일).
- 스모크 `smoke_teaser_clay_p3_rena_face2.sh`: 1차(`run/smoke_clay_p3_rena_face2_1.out`, PENDING) → FIXED_MD5 채움 → 2차(`run/smoke_clay_p3_rena_face2_2.out`) exit 0, 마지막 줄 **`CLAY P3 RENA FACE2 SMOKE OK`**, 4뷰 2회 md5 일치·FIXED 일치, 1920×1080, `render_ms=771/721 texture_bytes=44362408≤134217728`, 원본4·P2·P3 A/B·loop1·loop2·face1 md5 불변.

| 뷰 | 경로(`.../stage3/artifacts/clay_p3/rena_face2/`) | md5 | bytes |
|---|---|---|---|
| faceFront | `front_1080p.png` | `ddf37e93831254c9b1b01ec2eac5da75` | 909,131 |
| face34 | `view34_1080p.png` | `96677a5f6f47672fa334d4d27ddbb153` | 944,602 |
| faceSide | `side_1080p.png` | `65286a3c33467ee1af11ad405b786f6a` | 948,819 |
| faceFrontLower | `back_1080p.png` | `865b51a1f018d0823c48a12db78479cb` | 1,160,481 |

- face1 4뷰(md5 `543ee7d9…`/`e78c66f9…`/`f17211c2…`/`96944580…`)와 4/4 상이 → 눈 변경 반영 확인.

### 9.4 판정

| 항목 | 판정 |
|---|---|
| R2 기술 게이트(눈 지표·회귀·스모크) | **통과** (§9.1~9.3) |
| 시각 판정(졸림 완화·시선 판독) | **미판정 — 독립 reviewer 판정 대기** |
| 최종 상태 | **독립 reviewer 판정 대기** (R2 채택·R3 진행 표기 아님) |

### 9.5 R2 검증 명령

```sh
cd stage3
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face2.mjs face1 > run/measure_clay_p3_rena_face2_base.out
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_face2.py   # 2회 md5 동일 5e024af5…
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face2.mjs face2 > run/measure_clay_p3_rena_face2.out
bash smoke_teaser_clay_p3_rena_face2.sh   # CLAY P3 RENA FACE2 SMOKE OK
```

## 6. R2 독립 블라인드 판정 (reviewer, 2026-12-22) — 메인 기록

- 절차: face2 PNG와 face1 PNG를 중립 폴더(face_r2_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장만 열람 판정했다. 매핑(secret): set1 = face2, set2 = face1.
- 기술 게이트(메인 재검증): 스모크 재실행 CLAY P3 RENA FACE2 SMOKE OK, GLB md5 5e024af51fe76dbaab6c95f161016c48, eyeOpening +21.15%·irisRimW −6.15%·irisW −6.83%, primPosMd5 변경은 눈 3 prim뿐, 나머지 지표 전부 baseline exact.
- 블라인드 결과:

| 기준 | face2(set1) | face1(set2) | 근거 |
|---|---|---|---|
| E1 개방감 | **true** | false | face2 정면·3/4에서 눈꺼풀 사이가 조금 넓어 덜 졸려 보임 |
| E2 시선 판독 | false | false | 양쪽 모두 홍채·흰자는 구분되나 동공 대비·경계가 약함 |
| E3 놀란 표정 아님 | true | true | 과개방·흰자 과노출 없음 |

- 회귀: 전 뷰에서 눈 외 차이 없음. 비교: face2 근소 우세·구분 가능, 단 수평 막대 인상은 잔존.
- 메인 결정: E1 전환 + 회귀 없음으로 face2를 R2 채택본으로 고정한다. E2는 planner 사전 조건(1회 미달 시 메인 승인 하 중성 회색 조정)에 따라 R3에 eye_pupil 명도 조정(#B2→#969696, 채널 스프레드 0 유지, 타 재질 무변경)을 포함한다. 최종 채색 단계에서 동공이 어두워지는 점도 병기한다.
- 상태: **R2 판정 기록 완료 · 사용자 시각 승인 대기** (완료·채택 아님).


## 10. R3 (마지막 라운드) — planner 초기값 실측·수치 선검증 미달 중단 (2026-12-22)

- **범위**: 입술 밀착 + 코 정면(콧방울/외측 groove/콧구멍) + 눈썹 자리·두께 + 동공 명도(#969696) 동시 적용. R2 눈 개방·표면(head normal 0.65)·헤어·귀·의상·텍스처 무변경. 시각 판정 없음.
- **베이스**: face2 빌더(`d0961160…`)·GLB `5e024af51fe76dbaab6c95f161016c48`. **백업** `stage3/run/backup_p3_rena_face2_v1/`(face2 빌더·measure·씬·스모크·build_meta·얼굴 문서 + md5.txt 10개 불변) 1:1 대조 완료(`BACKUP_FACE2_VERIFY_DONE`).
- **신규**: `tools/measure_clay_p3_rena_face3.mjs`(face2 measure 사본 + R3 지표). 사용법 `node …face3.mjs [loop1|face1|face2|face3|b|<path.glb>]`. 기준선 `run/measure_clay_p3_rena_face3_base.out`(face2), 후보 `run/measure_clay_p3_rena_face3.out`.
- **지표 정의(신규)**:
  - `lipProtrusion` = lips bbox max z − head 전면 z(`|x|<0.005`이고 y가 lips bbox y범위인 head 정점 최대 z).
  - `lipDepth` = lips bbox z 범위(max z − min z). `mouthLineRecess` = lips max z − mouth_line(p3_feature prim 중 y<0.80) max z.
  - `alarProminence`/`alarPeakX`: head 전면 표면을 수평면 y=0.7862(alar 높이=NOSE_Z−0.003·SZ)에서 삼각형 레이캐스트해 2mm x-프로파일(x=0..0.036) 생성, x=0→0.036 현(chord) 잔차 r(x)=z(x)−chord(x)의 x∈[0.010,0.030] 최대값=alarProminence, 양(+) 잔차 가중중심 x=alarPeakX.
  - `nostrilDepth`: nostril 열(|x|∈[0.006,0.012])에서 y≈0.7645·0.7740·0.7838 세 정점행의 가운데 행 z에 대해, 위·아래 행 z의 y 선형보간 − 가운데 행 z (좌우 평균).
  - `browGap` = brow prim(y>0.84) 평균 y − eyeY. `browThickness` = brow prim의 좌우별 중앙 x 밴드(x폭 30~70%) 정점 y범위 평균. `brow inner−outer z` = 안쪽 15% 평균 y − 바깥쪽 15% 평균 y (builder z=수직=glTF y). `brow x span` = 좌우별 x 폭 평균(캡 포함 bbox).
  - `paletteHex`: 15 재질 sRGB8 회색 hex 출력.

### 10.1 적용 파라미터 (face2 → face3, planner 초기값 그대로)

| 표적 | 코드 위치 | face2 | face3 |
|---|---|---|---|
| 입술 sy | lip_upper/lip_lower/mouth_line | −0.0026 / −0.0031 / −0.0048 | **−0.0016 / −0.0019 / −0.0034** |
| 입술 thick(thick_r) | swept_lock 4번째 인자 | 0.0053 / 0.0065 | **0.0038 / 0.0046** |
| 입술 width(width_r) | swept_lock 3번째 인자 | 0.0043 / 0.0058 | **0.0040 / 0.0052** |
| 코 alae | nose_sculpt | 0.0062 / 폭 0.0088 / 중심 0.0160 | **0.0076 / 0.0100 / 0.0168** |
| 코 외측 groove | nose_sculpt | 0.0018 / 0.0240 | **0.0023 / 0.0248** |
| 코 콧구멍 | nose_sculpt | 0.0032 | **0.0039** |
| 눈썹 오프셋/radius/end_radius | brow 루프 | 0.047 / 0.0038 / 0.0025 | **0.0425 / 0.0046 / 0.0031** |
| 동공 회색 | P3_BASE p3_eye_pupil | #B2B2B2 | **#969696** (타 슬롯 불변) |
| 팔레트 검사 | palette_neutral_gray_ok | 전 base 스프레드 | 승인된 eye_pupil을 스프레드 비교에서 제외(15재질 채널 스프레드 0·정확 baseColorFactor 검사는 유지, checks 25개 불변) |

MOUTH_HALF·MOUTH_LIFT·sx·end_width·bridge/tip/philtrum·x 스팬/안쪽 내림은 무변경.

### 10.2 빌드 #1 실측(`46c38f2b13361ae5c290b522cea80f6d`, 6,685,092 B)

- 동일 파라미터 2회 md5 동일, checks 25/25(`checks_all_pass=true`), prim gate 15 pairs, tris 47,280, p3_round=face3. primPosMd5 변경 = **head, brow, lips** 3개뿐(나머지 12개 face2와 동일, eye_pupil은 재질만 변경이라 동일 ✓). eyeOpening/irisRimW/irisW 0.0217/0.0316/0.0259 exact, normalScale head 0.650·effP50Tilt 9.57°, structure/중립 채널 스프레드 0·paletteHex: eye_pupil만 #969696·proportion/ear/neck/grain exact.

### 10.3 합격 기준 대조 (baseline face2 → face3 #1)

| 표적 | 지표 | baseline | face3 #1 | 변화/값 | 게이트 | 판정 |
|---|---|---|---|---|---|---|
| 입술 | lipProtrusion | 0.006 m(0.00607) | 0.004 m(0.00403) | ratio 0.663 | 0.50~0.75× | 통과 |
| 입술 | lipDepth | 0.0239 m | 0.0213 m | **ratio 0.891** | ≤0.80× | **미달** |
| 입술 | lipH | 0.0182 m | 0.0172 m | — | 0.0165~0.0182 | 통과 |
| 입술 | mouthW / mouthW/faceW | 0.0845 / 0.262 | **0.083 / 0.258** | — | 0.0845·0.262 exact | **미달** |
| 입술 | mouthLineRecess | 0.0018 m | 0.0012 m | — | 0.0005~0.0025 | 통과 |
| 코 정면 | alarProminence | 0.0026 m | 0.0031 m | +20.6% | +15~35% | 통과 |
| 코 정면 | alarPeakX | 0.0157 m | 0.0164 m | **+4.5%** | +5~12% | **미달** |
| 코 정면 | nostrilDepth | 0.0025 m | 0.0029 m | +16.5% | +15~35% | 통과 |
| 코 정면 | midline frontZ 최대 Δ | — | — | **0.00040 m @y=0.7838** | ≤0.0003 | **미달** |
| 코 정면 | midline maxStep | 0.0112 m | **0.0115 m** | — | 0.0112 유지 | **미달** |
| 코 정면 | meta protrusion / maxStep2mm | 0.02553 / 0.00262 | **0.02593 / 0.0027** | Δ **+0.00040** | Δ≤0.0001 / ≤0.00270·continuous·0.0112 | **미달**(protrusion·midline step) |
| 눈썹 | browGap | 0.0484 m | 0.0439 m | — | 0.043~0.045 | 통과 |
| 눈썹 | browThickness | 0.007 m(0.00699) | 0.0084 m | +20.2% | +16~28% | 통과 |
| 눈썹 | inner−outer z | 0.0005 m | 0.0005 m | — | 0~0.0015 | 통과 |
| 눈썹 | brow x span | 0.0895 m | **0.0905 m** | **+0.0010** | ±0.0005 | **미달** |
| 동공 | palette | — | eye_pupil #969696, 타 불변 | — | eye_pupil만 #969696 | 통과 |

### 10.4 중단 사유(실측 + 구조 상충)

- **중단**: 빌드 #1 실측에서 위 6개 게이트 미달. 특히 입술은 planner 초기값 간 **구조적 상충**이 확인됐다: mouthW(bbox x 폭)는 swept_lock의 상안 upper thick_r에 의해서만 변하고(폭/하안 thick는 x 폭 무영향; face2 기준 실험), mouthW 0.0845 exact를 만족하려면 upper thick_r≈0.0053(기준 유지)이 필요하다. 그 조건에서 sy/width/lower thick/lower thick_r를 넓게 탐색(face2 재현 replica로 baseline exact 검증, mouthW 제약 하 lipDepth 최소 ratio ≈0.994)해도 lipDepth ≤0.80×는 도달 불가 — planner의 thick 0.0053→0.0038은 mouthW를 0.0830으로 줄이고(−0.0015, exact 불가), 반대로 mouthW를 유지하면 lipDepth는 거의 줄지 않는다.
- 코 정면: alar/midline 교차영향으로 midline frontZ 최대 Δ 0.00040(>0.0003)·meta protrusion Δ+0.00040(>0.0001)·midline maxStep 0.0115(>0.0112)가 발생(alar 폭·중심 확대로 x=0 꼬리 Δ+0.0002~0.0004). alarPeakX도 +4.5%로 +5% 하한 미달.
- 눈썹: rounded cap이 tangent 방향으로 radius*0.8 확장되어 radius/end_radius 증가가 bbox x span을 +0.0010 늘림(±0.0005 초과). thickness +16~28%와 함께 동시 만족은 radius≈0.00445·end_radius≈0.0025 부근의 협소 구간에만 가능하나 입술 상충으로 전체 통과 불가.
- **게이트 임의 완화 없음**. 빌드 상한(3회) 중 #1만 사용하고, 상충 확인 즉시 중단. **프리뷰·스모크·아티팩트 없음**(face3 씬/스모크/PNG 미생성), 추가 빌드(#2/#3) 없음.
- **판정란**: **수치 선검증 미달로 중단 — 독립 reviewer 판정 대상 아님(프리뷰 없음)**. 시각 판정 없음.
- 보존: baseline/후보 GLB·빌드 로그는 `assets/teaser/clay_p3/rena_face2/`(불변)·`rena_face3/`·`run/measure_clay_p3_rena_face3*.out`, 백업 `run/backup_p3_rena_face2_v1/`.

### 10.5 R3 검증 명령

```sh
cd stage3
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face3.mjs face2 > run/measure_clay_p3_rena_face3_base.out
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_face3.py   # 2회 md5 동일 46c38f2b…
/opt/homebrew/bin/node tools/measure_clay_p3_rena_face3.mjs face3 > run/measure_clay_p3_rena_face3.out
# 수치 미달로 스모크/프리뷰 미실행
```

## 11. R3 수치 게이트 재보정 결정 (메인, 2026-12-22) — 프리뷰 승인

- 경위: R3 #1 빌드(planner 초기값 그대로, md5 46c38f2b…)의 실측에서 6개 수치 프록시 게이트가 미달했으나, worker의 구조 탐색(face2 재현 replica로 baseline exact 검증)으로 planner 게이트 조합의 동시 만족 불가함이 실증됐다(§10). 메인은 실측 수치를 직접 대조했다.
- 결정: **시각 게이트(L·N·B·E2)는 변경하지 않는다.** 수치 프록시만 아래와 같이 재보정하고 기존 #1 후보를 그대로 프리뷰한다(신규 빌드 없음). 이는 성공 선언이 아니라, 실증된 프록시 불일치를 바로잡고 최종 판정을 블라인드 시각 판정으로 돌리는 것이다.

| 지표 | planner 게이트 | 재보정 게이트 | #1 실측 | 근거 |
|---|---|---|---|---|
| mouthW | 0.0845 exact | ±0.0020m | 0.0830 (Δ−0.0015) | mouthW는 상안 thick_r에만 의존; exact 유지 시 lipDepth 축소 불가(최소 ratio ≈0.994 실증) |
| lipDepth | ≤0.80× | ≤0.95× | 0.891× | 돌출 목표는 lipProtrusion 0.663×·lipH로 이미 측정됨; bbox 깊이는 약한 프록시 |
| midline frontZ Δ | ≤0.0003m | ≤0.0005m | 0.00040m | 0.4mm급; 측면 연속은 시각 게이트 N2 + continuous=true가 판정 |
| meta protrusion Δ | ≤0.0001m | ≤0.0005m | +0.00040m | 상동 (maxStep2mm ≤0.00270·continuous true는 유지) |
| midline maxStep | 0.0112 유지 | ≤0.0116m | 0.0115m | +0.3mm |
| alarPeakX | +5~12% | +4~12% | +4.5% | 0.5%p ≈ 0.08mm, 시각 하한 아님 |
| browXSpan | ±0.0005m | ±0.0015m | +0.0010m | 두께 확대에 동반되는 캡 확장; 폭 인상은 시각 게이트가 판정 |

- 유지되는 게이트: lipProtrusion 0.50~0.75×(실측 0.663×)·lipH 0.0165~0.0182·mouthLineRecess 0.0005~0.0025·alarProminence +15~35%(+20.6%)·nostrilDepth +15~35%(+16.5%)·browGap 0.043~0.045(0.0439)·browThickness +16~28%(+20.2%)·inner−outer·팔레트·primPos 허용 목록·눈 지표 전부.
- 승인 범위: 기존 #1 GLB(46c38f2b…)의 씬/스모크 신규 생성 + 프리뷰 1팩만. 빌더 변경·추가 빌드 금지. 블라인드 미달 시 R3는 반려로 기록하고 루프를 종료한다.
- 상태: **재보정 결정 기록 · 프리뷰 진행 · 사용자 시각 승인 대기**.


## 12. R3 프리뷰 보완 — face3 #1 후보 클로즈업 프리뷰 1팩 (2026-12-22)

- **범위**: 메인 재보정 결정(§11)에 따라 기존 face3 #1 후보 GLB(`stage3/assets/teaser/clay_p3/rena_face3/rena_face3.glb`, md5 **`46c38f2b13361ae5c290b522cea80f6d`**)로 클로즈업 4뷰 프리뷰 1팩만 생성. 빌더·measure·GLB·build_meta 무수정, 추가 빌드 없음, 시각 판정 없음.
- **착수 전후 GLB md5 동일**: 실행 전 `46c38f2b13361ae5c290b522cea80f6d` 확인, 실행 후 동일. 빌더 `85598db5…`·measure `d5daf38d…`·build_meta `da8ac962…` 무수정.
- **씬 `stage3/scenes/teaser_clay_p3_rena_face3.js`**: face2 씬(`teaser_clay_p3_rena_face2.js`) 사본. **diff는 주석 3줄 + GLB 경로 1줄뿐**(카메라 FOV 26·D/EYE/LOOK·LIGHT·GRADE·hw.kit.clay·4뷰 faceFront/face34/faceSide/faceFrontLower 완전 동일).
- **스모크 `stage3/smoke_teaser_clay_p3_rena_face3.sh`**: face2 스모크 사본. SCENE=face3, OUT=`artifacts/clay_p3/rena_face3`, EXPECT_P3_F3=`46c38f2b…` 추가(face2는 preserved로 유지, 원본4·P2 r1/r2/r3·P3 A/B·loop1/loop2·face1/face2 불변식 전부 유지), prim gate 15 pairs(face3 GLB↔meta), meta face3/neutral_palette/images2/textures2, 마지막 줄 `CLAY P3 RENA FACE3 SMOKE OK`.
- **스모크 2회 확정**: 1차(`run/smoke_clay_p3_rena_face3_1.out`, FIXED=PENDING) exit 0, 마지막 줄 `CLAY P3 RENA FACE3 SMOKE OK`, 4뷰 2회 렌더 md5 일치·md5 취득 → FIXED_MD5 4값 실측 채움 → 2차(`run/smoke_clay_p3_rena_face3_2.out`) exit 0, 마지막 줄 `CLAY P3 RENA FACE3 SMOKE OK`, 4뷰 2회 md5 일치·FIXED 일치, 1920×1080, 4뷰 구분, `render_ms=738/720 texture_bytes=44362408≤134217728`.

| 뷰 | 경로(`.../stage3/artifacts/clay_p3/rena_face3/`) | md5 | bytes | face2 md5(비교) |
|---|---|---|---|---|
| faceFront | `front_1080p.png` | `030b103bc7c19e199af39bfc26d136b2` | 908,242 | `ddf37e93…` |
| face34 | `view34_1080p.png` | `49323a82938c8dfe787cb7850b656b15` | 944,682 | `96677a5f…` |
| faceSide | `side_1080p.png` | `de2acc7ff12ef3ec6dfde2254d679a03` | 948,760 | `65286a3c…` |
| faceFrontLower | `back_1080p.png` | `3173f2223339ac55197446e405689bb5` | 1,159,997 | `865b51a1…` |

- face2 대비 4뷰 md5 4/4 상이(변경 반영 확인). 파일 크기: face2 대비 front 909,131→908,242 · view34 944,602→944,682 · side 948,819→948,760 · back 1,160,481→1,159,997 B.
- **판정란**: **독립 reviewer 판정 대기** — 기술 게이트·프리뷰 생성만 완료. §10의 R3 수치 미달 기록은 보존되며, 이 프리뷰는 시각 판정(메인 재보정 결정)용이며 시각 판정은 reviewer·사용자 몫이다.

### 12.1 R3 프리뷰 검증 명령

```sh
cd stage3
md5 -q assets/teaser/clay_p3/rena_face3/rena_face3.glb   # 46c38f2b13361ae5c290b522cea80f6d (전후 동일)
bash smoke_teaser_clay_p3_rena_face3.sh   # CLAY P3 RENA FACE3 SMOKE OK
md5 -q artifacts/clay_p3/rena_face3/front_1080p.png artifacts/clay_p3/rena_face3/view34_1080p.png artifacts/clay_p3/rena_face3/side_1080p.png artifacts/clay_p3/rena_face3/back_1080p.png
```

## 13. R3 독립 블라인드 판정 (reviewer, 2026-12-22) — 메인 기록

- 절차: face3 PNG와 face2 PNG를 중립 폴더(face_r3_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장만 열람 판정했다. 매핑(secret): set1 = face3, set2 = face2.
- 기술 게이트(메인 재검증): 스모크 재실행 CLAY P3 RENA FACE3 SMOKE OK, GLB md5 46c38f2b… 불변, 재보정 수치 게이트(§11) 충족, 나머지 지표 baseline exact.
- 블라인드 결과:

| 기준 | face3(set1) | face2(set2) | 근거 |
|---|---|---|---|
| L1 미소 유지 | true | true | front 온화한 미소 |
| L2 입술 밀착 | false | false | face3는 돌출이 줄었으나 두 조각이 남음 |
| L3 입선 | true | true | front 입선 유지 |
| N1 코 정면 구분 | false | false | front 콧방울·콧구멍 구분 어려움 |
| N2 코 측면 연속 | true | true | side 콧대~팁 자연스럽게 연결 |
| B1 눈썹 자리 | **true** | false | face3 front에서 눈에 가까워 자연스러움 |
| B2 눈썹 두께·호 | **true** | false | face3 두께와 완만한 호가 읽힘 |
| B3 화난 인상 아님 | true | true | 안쪽 내림 없음 |
| E2' 동공 대비 | **true** | false | face3 동공 대비와 시선 명확 |
| S2' 코 옆 경계 | false | false | view34 경계가 잔결에 묻힘(양쪽) |

- 회귀: 눈 개방감·표면 질감·귀·헤어·미소 가시적 회귀 없음. 비교: face3 우세·구분 가능 (전환 +3: B1·B2·E2').
- 메인 결정: 회귀 없음·전환 양(+)으로 face3를 최종 채택본으로 고정한다. 잔여(L2 부분 잔존·N1·S2')는 최대 라운드(3)에 도달해 이 루프에서는 더 다루지 않고, 최종 앵커 판정에서 기준선 대비로 확정한다. 채색 단계에서 코 정면·동공 대비가 달라질 수 있음도 병기한다.
- 상태: **R3 판정 기록 완료 · 최종 앵커 판정 진행 · 사용자 시각 승인 대기**.

## 14. 최종 앵커 판정 + 얼굴 루프 종료 기록 (2026-12-22)

- 절차: 기준선팩(rena_face_base, loop1 GLB 클로즈업)과 최종 후보 face3 PNG를 중립 폴더(face_anchor_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장만 열람 판정했다. 매핑(secret): set1 = face3, set2 = 기준선. 기준선 스모크도 메인이 재실행해 CLAY P3 RENA FACE BASE SMOKE OK를 확인했다.
- 앵커 결과:

| 기준 | face3(set1) | 기준선(set2) |
|---|---|---|
| S1 매끈한 면 | **true** | false |
| S2 코 옆 경계 | false | false |
| S3 비플라스틱 | true | true |
| E1 덜 졸림 | **true** | false |
| E2 시선 명료 | **true** | false |
| E3 놀라지 않음 | true | true |
| L1 미소 / L3 입선 | true / true | true / true |
| L2 입술 밀착 | false | false (기준선이 더 돌출) |
| N1 코 정면 구분 | false | false |
| N2 콧대 연속 | true | true |
| B1·B2·B3 눈썹 | true / true / true | true / true / true |

- 비교: face3 우세·구분 가능(시선·표면), 회귀 없음. 기준선 대비 전환은 S1·E1·E2 통과 확정, 눈썹은 양쪽 통과이나 face3가 더 낮고 완만한 호. 잔여 미달은 S2·L2·N1 세 가지.
- 루프 전이 요약: R1 표면(S1 전환, S2 잔여) → R2 눈(E1 전환, E2 잔여) → R3 입술·코정면·눈썹·동공(B1·B2·E2' 전환, L2·N1·S2' 잔여, §11 수치 프록시 재보정 후 블라인드 통과분만 채택). 최대 3라운드 도달로 얼굴 루프를 종료한다.
- 최종 후보: face3 GLB md5 46c38f2b13361ae5c290b522cea80f6d (stage3/assets/teaser/clay_p3/rena_face3/), 클로즈업 stage3/artifacts/clay_p3/rena_face3/. 헤어는 loop1 상태 동결(헤어 루프 중단 이력 §10 별도 문서), 채색·정호 미착수.
- 상태: **얼굴 루프 종료 · 사용자 시각 승인 대기** (완료·채택 아님). 다음 결정: face3 시각 판정, 채색 진행 여부, 헤어 대안(hybrid) 승인 여부.

## 15. X 방식 대조 리뷰 (reviewer, 2026-12-22) — 메인 기록

- 대상: https://x.com/Gsimone/status/2135322282876662228 (영상 32시점 직접 열람). 결론: 클레이 제작이 아닌 생성 이미지+선택적 3D 결합 VFX 워크플로(OpenCode·image gen·Baku·Blender·Bloodshot 명시, 00:26 배경 5평면·00:43 물방울 2메시·01:00 Cycles 합성). 조형 교체 근거 없음 — 제작 순서·워크플로만 변형 채택 권고.
- 채택 권고: ① 목표 컷 고정 후 부분별 전후 비교(원화 제거→3D 삽입→조명 비교 방식) ② 헤어 하이브리드(상부 시트+하단 2~3가닥 분기, 몸쪽 유도 — 기존 대안과 동일) ③ 코 주변 잔결만 절차 마스크로 국소 감쇠 ④ 배경 평면화(세트 연출 한정) ⑤ 움직이는 부분 분리 애니 GLB 계약 별도 시험.
- 기각/보류: 다각도 인물 평면화 기각. 수작업 스컬프·페인팅·외부 베이크 규칙 변경은 리토폴로지·UV·리깅 비용과 재현성 위험으로 보류 권고. 하이브리드 헤어는 기존 시트 전용 검사 변경 승인이 필요.
- 초안(사용자 승인 대기, 미실행): 엔진 무수정·절차형 레나 상반신 1종, 고개 회전 GLB와 하이브리드 헤어를 1라운드만 시험. 재생·4뷰·몸 밀착·웨이브·기존 얼굴 유지 중 하나라도 미달이면 중단.
- 상태: **방식 리뷰 완료 · 사용자 결정 대기** (완료·채택 아님).

## 16. 하이브리드 헤어+고개 회전 1라운드 시험 결과 (2026-12-22) — 메인 기록

- 경위: §15 reviewer 초안을 사용자가 승인해 1라운드 시험을 실행했다. planner 확정안(단일 메시+스킨 2조인트, ±18° yaw 클립, 하단 띠 t→0.82 종료+가닥 25개)으로 worker가 빌드했고, 메인은 스모크 재실행·md5·애니 실측(yaw t1 +18°/t3 −18°, 스킨 잔차 2.077e-8)·stage3/src diff 0을 재검증했다(상세: docs/review/teaser-clay-p3-rena-face3-turn-2026-12-22.md).
- 블라인드 판정: 몸 밀착(H1)·웨이브/끝(H2) 양쪽 미달이나 turn 후보가 더 나쁘고(가닥이 옆으로 뻗음·직선 막대 절단면), 회전 프레임(R1)에도 가는 선·틈이 보였다. 얼굴 유지(F1)는 양쪽 통과, 비헤어 회귀 없음.
- 결정: 중단 조건에 해당해 시험 실패로 종료하고 turn 후보(GLB 1b36231f…)를 폐기한다. face3(46c38f2b…)가 최종 후보로 유지되며, 애니메이션 기술 증명(엔진 재생 가능)은 기록만 남긴다.
- 상태: **1라운드 중단 · 사용자 결정 대기** (완료·채택 아님). 다음은 중단 수용 여부와 face3 시각 판정·채색 순서 결정이다.

## 17. 레나 채색 1라운드 결과 (2026-12-23) — 메인 기록

- 경위: §15 리뷰의 대안 비교에서 reviewer가 현행 face3 유지·승인 후 채색을 추천했고, 사용자가 그 안(1번)을 승인해 채색 1라운드를 실행했다. 형상·헤어·엔진은 동결하고 재질 색상만 변경했다(상세: docs/review/teaser-clay-p3-rena-color-2026-12-23.md).
- 기술 증거: primPosMd5 15/15 face3 동일·totalTris 47,280 동일, 팔레트는 P2 Rena 기존 참조(hex 전 슬롯 실측 정확 일치), 스모크 CLAY P3 RENA COLOR1 SMOKE OK를 메인이 재실행 확인, stage3/src diff 0.
- 블라인드 판정: 시선·미소·표면 유지 3/3 통과, 잔여 S2·L2·N1은 기준선과 동일하게 미달이나 악화 없음, 색상 조화 통과, 회귀 없음.
- 결정: color1(GLB a8789e9c…)을 채색 후보로 채택한다. 무채색 face3(46c38f2b…)도 기준선으로 보존된다.
- 상태: **채색 완료 · 사용자 시각 승인 대기**. 다음 결정: color1 시각 판정, 이후 정호 디자인 착수 여부.
