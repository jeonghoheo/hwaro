# rena_master_v1.glb — 레나 P3 MASTER v1 (S1 재조형 빌드, S0 승인 반영)

- **상태**: S0 가정 승인됨(2026-12-25) → **S1 제작 완료, S2 프리뷰·사용자 시각 승인 대기**. S1은 GLB까지이며 프리뷰 PNG는 S2 소관.
- **출처**: 마스터 `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png` (md5 `2c9eef7de4f6972e66872187c9913be5`) · S0 문서 `docs/design/pilot-12s-v1-remodel-v1.md` · 계측 `stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json` (md5 `34b7c1ee20f0d055e62ef95d4d632855`).
- **빌더**: `stage3/tools/blender/build_clay_p3_rena_master_v1.py` — `build_clay_p3_rena_color1.py` 스캐폴드 fork(Blender 5.x 헤드리스·결정론·prim 15슬롯 유지). 기존 color1·face3·rena_color1.glb는 무수정(md5 a8789e9c… 불변).
- **Blood 자산 검토(읽기 전용)**: `tools/blood/measure_*.blood`는 각 `.mjs` 측정의 Blood 포트, `md5.blood`는 MD5 규약, `run_blender.blood`는 Blender 래퍼(`blender -b --factory-startup --python <builder>`) — 모두 읽기만 했다. 신규 master 전용 Blood 포트는 없고 planner 명세가 `.mjs` 측정을 요구하므로 **신규 measure는 Node `measure_clay_p3_rena_master_v1.mjs`로 작성**(충돌 시 planner .mjs 우선). 빌드 실행은 run_blender.blood가 감싸는 명령 관례와 동일하다.
- **S0 승인 반영(2026-12-25)**: ① 상의는 마스터 핑크 크루넥 우선(V넥 미채택) ② 홍채 외곽 `#72501E`(내부 `#5E451D` 기록, 15슬롯 단일 iris 머티리얼은 외곽값) ③ 허용오차는 S0 제안값 사용.
- **color1 대비 변경**: 팔레트 전면 S0 실측(머리 `#8B3C1A`·피부 `#E7A882`·입술 `#BB5945`·상의/칼라 `#D9A797`·눈썹 `#883C19`·스터드 `#C7AD94` 중간값·홍채 `#72501E`) · 목 노출 0.0398→**0.184 m**(비율 0.435, 지름 0.112 m=0.348×faceW) · 카울 3롤 제거 → **크루넥 칼라 밴드**(z 0.4635) + 핑크 상의(어깨 낮춤) · 눈: EYE_X 0.44→0.528·HEAD_RX(IPD/faceW 0.525), EYE_Z 상향(눈선 0.558 from chin), 홍채 r 0.0245·동공 r 0.0088·눈꺼풀 확대 · 눈썹 span 0.045–0.150 m·상향(+0.068) · 입술 확대(W 0.456×faceW) · 머리: 가운데 가르마(PART_AZ −90°, HAIR_PART_X +0.0044 m), 커튼 z_end≈0.14(머리 길이 ≈0.912 m=2.157×faceH).
- **주근깨 — 미구현(한계, 위조 아님)**: color1 스캐폴드는 UV·baseColorTexture가 없고 노멀맵 2장 공유 구조라 주근깨를 표현할 텍스처 경로가 없다(UV 언랩+baseColorTexture 파이프라인은 S1 스캐폴드 범위 밖). S0 검출 기준·영역별 개수는 master_metrics.json에 보존.
- **무광 클레이**: roughness 0.88–0.94·노멀맵 유지, 금속/광택 없음(PBR metallic 0, glossy 소재 없음).
- **색상 계약**: color_contract가 P3_BASE 11키 hex를 그대로 기대·검사(color1 검사 대체).

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `2d71d0329533e4b3bc38d375ee0c0841` |
| GLB bytes | 6638488 |
| vertices / triangles | 32299 / 45760 |
| primitives / pbr_prims / materials | 15 / 10 / 15 |
| images / textures | 2 / 2 |
| bbox (glTF Y-up) | min (-0.3710, 0.0000, -0.2232) / max (0.3710, 1.0951, 0.2066) |
| 높이(키) | 1.0951 m (허용 0.95–1.24) |
| 계약 검사 | 25 / 25 통과 |
| 빌더 | Blender 5.3.0 |

## prim 표

| index | name | material | triangles |
| --- | --- | --- | --- |
| 0 | head | clay_p3_head | 11328 |
| 1 | ear_left | clay_p3_ear_left | 1080 |
| 2 | ear_right | clay_p3_ear_right | 1080 |
| 3 | neck | clay_p3_neck | 288 |
| 4 | eye_sclera | clay_p3_eye_sclera | 1296 |
| 5 | eye_iris | clay_p3_eye_iris | 512 |
| 6 | eye_pupil | clay_p3_eye_pupil | 912 |
| 7 | lid | clay_p3_lid | 1440 |
| 8 | brow | clay_p3_brow | 1708 |
| 9 | lips | clay_p3_lips | 2156 |
| 10 | hair_cap | clay_p3_hair_cap | 12952 |
| 11 | hair_fine | clay_p3_hair_fine | 7584 |
| 12 | earring | clay_p3_earring | 336 |
| 13 | collar | clay_p3_collar | 640 |
| 14 | coat | clay_p3_coat | 2448 |

## 계약 검사

- `extensions_zero`: true
- `no_root_extensions`: true
- `no_section_extensions`: true
- `single_buffer_embedded`: true
- `images_two_embedded_png_1024`: true
- `textures_two`: true
- `no_skins_anims`: true
- `no_cameras`: true
- `no_external_uris`: true
- `triangles_mode`: true
- `attributes_complete`: true
- `indices_present`: true
- `single_mesh_named_p3`: true
- `prims_contract_ok`: true
- `color_contract_ok`: true
- `normal_texture_shared_ok`: true
- `normal_map_stats_guide`: true
- `scalar_triangles`: true
- `triangle_budget`: true
- `height_range`: true
- `bbox_matches_mesh`: true
- `parts_no_separate_nose_no_lock_tubes_ok`: true
- `nose_sculpt_continuous_ok`: true
- `hair_cap_sheet_only_ok`: true
- `external_file_dependencies_zero`: true
