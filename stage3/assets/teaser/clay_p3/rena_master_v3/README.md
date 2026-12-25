# rena_master_v3.glb — 레나 P3 MASTER v3 (수준 3 재구축 R4 보정, 계약 v3)

- **상태**: R4 시각 결함 보정 빌드 완료(reviewer R3 5건 접근 변경 보정). **프리뷰 R4 렌더·사용자 시각 승인 대기 전(시각 승인 아님)**. P0 완료 아님.
- **계약 문서**: `docs/design/pilot-12s-v1-remodel-v3-r1.md` (v1 계약 개정: 슬롯 15→17, 텍스처 2→4, 락 부품 허용, iris 내부 슬롯 분리, UV 파츠별 재매핑)
- **출처**: 마스터 `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png` (md5 `2c9eef7de4f6972e66872187c9913be5`) · S0 계측 `stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json` (md5 `34b7c1ee20f0d055e62ef95d4d632855`).
- **빌더**: `stage3/tools/blender/build_clay_p3_rena_master_v3.py` — v1 빌더 fork. 절차적 생성만(외부 데이터/다운로드 없음, 난수·시계 없음).
- **기존 파일**: rena_master_v1.glb·rena_color1.glb·마스터·계측·씬·런타임 무수정.
- **R4 렌더 일치용 albedo 보정(문서화)**: 머리 #8B3C1A→#CC8B78(구리빛·채도 우선), 입술 #BB5945→#FFA39A, 피부 #E7A882→#FFB59A(R3 유지), 상의 #D9A797→#FCC2B6(R3 유지), 홍채 외곽 #72501E→#85803F(올리브 그린-브라운), 홍채 내부 #5E451D→#B87F36 (S0 실측 hex는 meta·v3 문서에 보존; 씬 GRADE/LIGHT 무수정).

## 계약 v3 요약

- 슬롯/머티리얼 17개(prim 17): `head, ear_left, ear_right, neck, eye_sclera, eye_iris, eye_iris_inner, eye_pupil, lid, brow, lips, hair_cap, hair_lock, hair_fine, earring, collar, coat`
- 이미지 4장(전부 ≤1024, 임베드 PNG): clay_normal 1024, fiber_normal 1024(공유 노멀맵), freckle 1024(머리 baseColorTexture), iris 512(홍채 외곽+내부 공유 baseColorTexture)
- 홍채 내부 슬롯 분리: clay_p3_eye_iris_inner #B87F36 (R3 보정; S0 #5E451D 기록), 외곽 clay_p3_eye_iris #85803F (R4 올리브; S0 #72501E 기록)
- 머리: 가운데 가르마 캡(hair_cap) + 내부 언더레이어(hair_under) + 두꺼운 둥근 단면 S자 물결 락 20개(lock_*, 별도 prim hair_lock; 링 8 + 중간층 6 + 얼굴 프레임 6=3/측) + 락 표면에 붙은 얇은 스트랜드 8개
- UV: 파츠별 재매핑(머리=마스터 픽셀 정면 평면, 홍채=로컬 원판, 기타=주축 평면)
- 상한: 삼각형 70,000 이하, 높이 0.95–1.24 m, 텍스처 ≤ 1024px

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | a4425407c13dc41246c3601cb8d80e40 |
| GLB bytes | 7106776 |
| vertices / triangles | 40650 / 63264 |
| primitives / pbr_prims / materials | 17 / 11 / 17 |
| images / textures | 4 / 4 |
| bbox (glTF Y-up) | min (-0.3710, 0.0000, -0.2505) / max (0.3710, 1.0951, 0.2068) |
| 높이(키) | 1.0951 m (허용 0.95–1.24) |
| 계약 검사 | 30 / 30 통과 |
| 빌더 | Blender 5.3.0 |
| freckle GLB 통계 | {"nonwhite_px": 3404, "regions_px": {"cheek_left": 320, "cheek_right": 608, "forehead": 1522, "nose": 833}, "size": [1024, 1024]} |
| iris GLB 통계 | {"max": 255, "min": 124, "size": [512, 512], "std": 36.76} |

## prim 표

| index | name | material | triangles |
| --- | --- | --- | --- |
| 0 | head | clay_p3_head | 20224 |
| 1 | ear_left | clay_p3_ear_left | 1080 |
| 2 | ear_right | clay_p3_ear_right | 1080 |
| 3 | neck | clay_p3_neck | 616 |
| 4 | eye_sclera | clay_p3_eye_sclera | 1296 |
| 5 | eye_iris | clay_p3_eye_iris | 512 |
| 6 | eye_iris_inner | clay_p3_eye_iris_inner | 512 |
| 7 | eye_pupil | clay_p3_eye_pupil | 912 |
| 8 | lid | clay_p3_lid | 1280 |
| 9 | brow | clay_p3_brow | 480 |
| 10 | lips | clay_p3_lips | 1056 |
| 11 | hair_cap | clay_p3_hair_cap | 8720 |
| 12 | hair_lock | clay_p3_hair_lock | 19320 |
| 13 | hair_fine | clay_p3_hair_fine | 2000 |
| 14 | earring | clay_p3_earring | 336 |
| 15 | collar | clay_p3_collar | 864 |
| 16 | coat | clay_p3_coat | 2976 |

## 계약 검사

- extensions_zero: true
- no_root_extensions: true
- no_section_extensions: true
- single_buffer_embedded: true
- images_four_embedded_png: true
- textures_four: true
- no_skins_anims: true
- no_cameras: true
- no_external_uris: true
- triangles_mode: true
- attributes_complete: true
- indices_present: true
- single_mesh_named_p3: true
- prims_contract_ok: true
- color_contract_ok: true
- normal_texture_shared_ok: true
- basecolor_texture_contract: true
- freckle_png_contract: true
- iris_png_contract: true
- uv_head_iris_ok: true
- normal_map_stats_guide: true
- scalar_triangles: true
- triangle_budget: true
- height_range: true
- bbox_matches_mesh: true
- parts_contract_v3: true
- hair_rule_v3: true
- hair_lock_parts_contract: true
- nose_sculpt_continuous_ok: true
- external_file_dependencies_zero: true
