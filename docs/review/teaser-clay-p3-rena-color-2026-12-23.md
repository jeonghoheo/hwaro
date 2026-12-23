# 티저 클레이 P3 레나 COLOR1 — 채색 1라운드 (형상 동결, 2026-12-23)

- **목표·계약**: reviewer 추천안(사용자 승인 '1로 진행') — 레나 face3에 **채색만 1라운드** 적용. 형상·헤어·엔진 동결, 재질 baseColor만 변경. 시각 판정 없음(메인 재검증+블라인드 reviewer+사용자 승인 대기).
- **베이스**: `tools/blender/build_clay_p3_rena_face3.py`, GLB `46c38f2b13361ae5c290b522cea80f6d` (무수정). 백업 `stage3/run/backup_p3_rena_face3_v1/`는 기존 존재 확인만: `md5.txt` 17항목 재검증 `bad=0`(신규 백업 없음).
- **신규 파일**: `tools/blender/build_clay_p3_rena_color1.py`, `tools/measure_clay_p3_rena_color1.mjs`, `scenes/teaser_clay_p3_rena_color1.js`, `smoke_teaser_clay_p3_rena_color1.sh`, `assets/teaser/clay_p3/rena_color1/{rena_color1.glb,build_meta.json,README.md}`, `run/measure_clay_p3_rena_color1_base.out`, `run/measure_clay_p3_rena_color1.out`, `run/color1_build_run{1,2}.log`, `run/smoke_clay_p3_rena_color1_{1,2}.out`, `artifacts/clay_p3/rena_color1/`.

## 1. 팔레트 (기존 채색 참조 우선 — P2 Rena PALETTE_HEX)

repo grep 결과: **B1 빌더 계열(teaser_body_*)에는 hex 상수 없음**(색상은 선형 배열 cfg), **기존 clay 자산 README/meta에는 P2 Rena 색상 hex가 존재** — `stage3/tools/blender/build_clay_p2_rena.py` `PALETTE_HEX`(clay_skin #F7E1DB, clay_sclera #F5EADF, clay_iris_hazel #9A9470, clay_pupil #2B211C, clay_brow_mouth #A76B53, clay_lips #F5C2BB, clay_hair_copper #DE9A6E, clay_hair_deep #B06E4B, clay_button #C9B38F, clay_knit_cream #F1E4CB, clay_coat_mint #9CBFAD, clay_pearl #FFF7E8, clay_iris_rim #5C5742 …). 지시대로 **기존 참조 hex를 우선** 적용(메인 기본값 미사용)하고 출처를 아래 표기. roughness·노멀맵 키·슬롯 구조는 face3 그대로.

| P3 base | hex | 사용 슬롯(prim) | 출처 |
|---|---|---|---|
| p3_skin | **#F7E1DB** | head, ear_left/right, neck, lid | P2 Rena `clay_skin` |
| p3_eye_light | **#F5EADF** | eye_sclera (eye_hi 공유) | P2 Rena `clay_sclera` (하이라이트 `clay_pearl` #FFF7E8은 슬롯 공유로 sclera 채택) |
| p3_eye_iris | **#9A9470** | eye_iris | P2 Rena `clay_iris_hazel` |
| p3_eye_pupil | **#2B211C** | eye_pupil (iris_rim 공유) | P2 Rena `clay_pupil` (rim `clay_iris_rim` #5C5742와 슬롯 공유로 pupil 채택) |
| p3_feature | **#A76B53** | brow (mouth_line 공유) | P2 Rena `clay_brow_mouth` |
| p3_lips | **#F5C2BB** | lips | P2 Rena `clay_lips` |
| p3_hair | **#DE9A6E** | hair_cap(캡+커튼) | P2 Rena `clay_hair_copper` (딥 캡 `clay_hair_deep` #B06E4B와 단일 슬롯이라 메인 copper 채택) |
| p3_hair_fine | **#DE9A6E** | hair_fine | P2 Rena `clay_hair_copper` |
| p3_stud | **#C9B38F** | earring(studs) | P2 Rena `clay_button` (금속 장식 계열) |
| p3_knit | **#F1E4CB** | collar(카울/스카프) | P2 Rena `clay_knit_cream` |
| p3_coat | **#9CBFAD** | coat | P2 Rena `clay_coat_mint` |

## 2. 빌더 변경 요약 (face3→color1, diff 출력 121줄 = 변경 줄 90 + hunk 헤더)

- **색상**: `P3_BASE` 11개 base의 hex 문자열만 교체(roughness 값·normal key·PRIM_SPECS/파트/지오메트리 함수 무변경).
- **색상 계약 검사**: 중성 그레이 검사(채널 스프레드 0 + value spread)를 `color_contract_ok`로 교체 — 15슬롯 각각의 실측 linear baseColorFactor→sRGB8 hex가 기대 hex와 정확히 일치(불일치 시 problems). 기존 baseColorFactor(linear, tol 0.002)·roughness·metallic·비노멀 텍스처 검사는 유지. checks 키 수 25 유지(`palette_neutral_gray_ok`→`color_contract_ok`).
- **자산명/메타/주석**: out_dir·glb·MESH_NAME `rena_color1`/`clay_rena_p3_color1`, asset/generator/p3_round=`color1`, purpose/README 색 설명, meta `palette_kind`·`color_contract` 추가(`neutral_palette` 키는 슬롯 구조 보존을 위해 유지). **지오메트리 파라미터 변경 0줄**.
- measure `measure_clay_p3_rena_color1.mjs`: face3 measure 사본에서 중성 palette 출력을 `colorContract`(15슬롯 기대 hex 대조)로 교체, 지오메트리 지표 전부 유지.

## 3. 기술 게이트

- 빌드: 동일 파라미터 2회 md5 동일 **`a8789e9c4c693700a2cd78dfad83e60d`** (6,685,112 B = face3 +20 B hex 문자열), checks 25/25, prim gate 15 pairs, verts 33,472·tris 47,280(face3과 동일), p3_round=color1. **탐색 빌드 0회**(결정론 교체, 조정 없음).
- 형상 동결: `primPosMd5_list` **15/15 face3과 동일**(`PRIMPOS_LIST_IDENTICAL_15`), measure baseline↔color1 diff는 헤더/파일/colorContract/paletteHex 줄뿐(**비색상 diff 0줄**) — eyeOpening 0.0217·irisRimW 0.0316·irisW 0.0259, normalScale head 0.650·effP50Tilt 9.57°, proportion/mouth/ear/neck/nose/brow/lip 지표 전부 baseline exact, grain(clay_normal 250.21/14.54, fiber_normal 243.4/22.61)·images 2·textures 2 동일.
- 색상 계약: `colorContract: materials=15 maxChannelDiff=0 mismatches=0 all15Exact=true`; paletteHex(15): head/ear_l/ear_r/neck/lid #F7E1DB · eye_sclera #F5EADF · eye_iris #9A9470 · eye_pupil #2B211C · brow #A76B53 · lips #F5C2BB · hair_cap #DE9A6E · hair_fine #DE9A6E · earring #C9B38F · collar #F1E4CB · coat #9CBFAD.
- 스모크: 1차(`run/smoke_clay_p3_rena_color1_1.out`, PENDING→md5 취득) → FIXED_MD5 채움 → 2차(`run/smoke_clay_p3_rena_color1_2.out`) exit 0 → 3차(`run/smoke_clay_p3_rena_color1_3.out`)에서 face3 prim meta·face3 meta 검사 복원 후 재실행 exit 0, 마지막 줄 **`CLAY P3 RENA COLOR1 SMOKE OK`**(ok 39건), 4뷰 2회 md5 일치·FIXED 일치(2차·3차 동일 md5), 1920×1080, `render_ms=1189/1216 texture_bytes=44362408≤134217728`, EXPECT에 color1 `a8789e9c…`·turn `1b36231f…` 포함, 원본4·P2 3종·P3 A/B·loop1/loop2·face1/face2/face3·turn md5 불변, 프리셋 파일 5종(빌더·measure·씬·스모크·build_meta) 백업↔현행 md5 동일, stage3/src diff 0·추적 diff 0.

### 4뷰 프리뷰 (`stage3/artifacts/clay_p3/rena_color1/`)

| 뷰 | 파일 | md5 | bytes |
|---|---|---|---|
| faceFront | `front_1080p.png` | `81d3f2aa50d38221cb43da3edd73f5ab` | 965,661 |
| face34 | `view34_1080p.png` | `0f59f9bd534b77742277ee79377c4fac` | 1,071,060 |
| faceSide | `side_1080p.png` | `fcd68b471245fa91a9cf60d65e2cd6dc` | 1,112,626 |
| faceFrontLower | `back_1080p.png` | `2f660eaf0502ff11f71603c4e6568535` | 1,247,171 |

- face3 대비 4/4 md5 상이(채색 반영). face3 front `030b103b…`→`81d3f2aa…` 등.
- 씬 diff(face3↔color1): 주석 3줄+GLB 경로 1줄뿐(카메라·LIGHT·GRADE·clay·4뷰 동일).

## 4. 판정

| 항목 | 판정 |
|---|---|
| 형상 동결·색상 계약·스모크 (기술 게이트) | **통과** |
| 시각 판정(팔레트 색감·레나 인상) | **미판정 — 독립 reviewer 판정 대기** |
| 최종 상태 | **독립 reviewer 판정 대기** |

## 5. 검증 명령

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_color1.py   # 2회 md5 동일 a8789e9c…
/opt/homebrew/bin/node tools/measure_clay_p3_rena_color1.mjs face3 > run/measure_clay_p3_rena_color1_base.out
/opt/homebrew/bin/node tools/measure_clay_p3_rena_color1.mjs color1 > run/measure_clay_p3_rena_color1.out
bash smoke_teaser_clay_p3_rena_color1.sh   # CLAY P3 RENA COLOR1 SMOKE OK
md5 -q assets/teaser/clay_p3/rena_color1/rena_color1.glb
```

## 판정 (독립 블라인드 reviewer, 2026-12-23) — 메인 기록

- 절차: color1 PNG와 face3 무채색 PNG를 중립 폴더(color1_blind/set1·set2)로 복사해 라벨을 숨긴 뒤 신선한 reviewer가 8장을 열람 판정했다(채색/무채색은 눈에 보여 블라인드는 형태 기준의 절대 판정으로 운용). 매핑(secret): set1 = color1, set2 = face3. 메인은 스모크 재실행 CLAY P3 RENA COLOR1 SMOKE OK, primPosMd5 15/15 동일, colorContract 전 슬롯 정확 일치, stage3/src diff 0을 직접 재검증했다.
- 블라인드 결과:

| 기준 | color1(set1) | face3(set2) |
|---|---|---|
| 유지1 시선 | true (검은 동공 선명·놀란 표정 아님) | true |
| 유지2 미소 | true | true |
| 유지3 표면 | true (무광·연속 볼면) | true |
| 비악화1 코 옆 경계 | false (기준선과 동일) | false |
| 비악화2 입술 밀착 | false (기준선과 동일) | false |
| 비악화3 코 정면 구분 | false (기준선과 동일) | false |

- 색상 조화: true — 밝은 피부·적갈색 눈썹·분홍 입술·올리브 홍채가 어울리고, 주황빛 머리의 채도가 가장 눈에 띔. 회귀 없음. 비교: 형태 인상 동등, 세 잔여 약점의 판정 변화 없음(악화 없음).
- 메인 결정: 게이트(시선·미소·표면 유지 + 잔여 결함 비악화)를 충족해 color1(GLB a8789e9c4c693700a2cd78dfad83e60d)을 채색 후보로 채택한다. 형상은 face3와 동일하고 팔레트는 P2 Rena 기존 참조에서 가져왔다.
- 상태: **채색 1라운드 완료 · 사용자 시각 승인 대기** (완료·채택 아님). 정호 착수는 레나 시각 판정 이후 별도 결정.
