# rena_proto.glb — 레나 P3 프로토타입 라운드 A (무채색 흉상)

- **용도**: 중단된 P2 방식 대신 새로 만든 **레나 무채색 프로토타입 1종** — 실루엣·헤어 흐름(사이드 파트·긴 길이·느슨한 웨이브·귀 뒤로 넘기는 옆머리)·코 측면 연속성·중립 표정만 사용자 판정받기 위한 것. 채색·정호·커플 적용은 범위 밖.
- **비율(자연 비례 방향)**: HEAD_RX **0.132**(P2 0.195) · HEAD_RY 0.156 · HEAD_RZ 0.195(P2 0.315) · HEAD_RZ_BOT 0.88, HEAD_C (0,0,0.845). 특징 좌표는 HEAD_C 기준 상대값: EYE_X = 0.44·HEAD_RX(0.058), EYE_Z = HEAD_C.z+0.012, NOSE_Z = HEAD_C.z−0.048, LIP_Z = HEAD_C.z−0.088, EAR_Z = HEAD_C.z−0.012, EAR_X = 0.970·HEAD_RX.
- **코**: 분리 파트 폐기. 정호 빌더의 nose_sculpt 필드를 head 표면에 이식한 일체형(브릿지 0.0050→0.0142, 팁 0.0128, 비익 ±0.0160·0.0062, 콧구멍·인중 홈). 미드라인 돌출 0.0239 m, 2mm 스텝 최대 0.0029 m, 연속=True. 별도 nose 파트 없음.
- **귀**: 한 장의 굴곡진 판 1개씩(ear_left/ear_right, 헬릭스 림 능선 + concha 오목 + 귓불)을 머리 옆면에 매립(EAR_X 0.970·HEAD_RX, 외측 돌출 소폭). 작은 스터드 구 2개(stud_l/r, r 0.0032). 옆머리는 귀 뒤로 넘김.
- **헤어**: 두피 밀착 캡(hair_cap, 사이드 파트 az −128°, 곡선 헤어라인, 15-주기 흐름 골 표면 변위, 귀 위 헤어라인) + 가슴까지 내려오는 긴 커튼(hair_curtain, 앞뒤 2층 테이퍼 시트, 라디얼 S-웨이브, 흐름 골, 물결 지는 부드러운 끝단) + 가는 잔가닥 23개(hair_fine_00.., 반지름 0.0016~0.0022). 굵은 록 튜브·중앙 가르마 쐐기·잘린 끝 없음.
- **표정**: 묻힌 둥근 눈(흰자 0.0265×0.0082×0.0165, 홍채 0.0118, 동공 0.0052, 매립 0.0040), 얇은 위/아래 눈꺼풀, 평평한 완만 눈썹(안쪽 기울임 없음), 작은 닫힌 미소(반폭 0.036, 입꼬리 +0.0032). 안경 없음.
- **목·어깨**: 목 반지름 0.070→0.066(자연 폭, P2 0.0898), 코트/소매 실루엣은 기존 COAT/ARM 프로파일 유지(어깨 폭 문맥), 카울 3겹 롤 축소(0.092/0.146/0.180).
- **무채색 팔레트(파트 간 명도 ±6%)**: p3_skin #BEBEBE · eye_light/stud #C8C8C8 · eye_iris/lips #B8B8B8 · feature/hair_fine #B4B4B4 · eye_pupil/hair #B2B2B2 · knit #B6B6B6 · coat #BEBEBE. 노멀맵은 기존 clay_normal/fiber_normal 2장을 슬롯 공유(임베드 이미지 2·텍스처 2).
- **산출**: `rena_proto.glb`, `build_meta.json`, `README.md`. 빌드: `cd stage3 && /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena.py` (기본 출력 stage3/assets/teaser/clay_p3/rena_proto/; 인자로 다른 폴더 지정 가능).

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `4dd69ae997e6e41153606b65b71dc0a0` |
| GLB bytes | 6599348 |
| vertices / triangles | 31056 / 45880 |
| primitives / pbr_prims / materials | 15 / 10 / 15 |
| images / textures | 2 / 2 |
| bbox (glTF Y-up) | min (-0.3710, 0.0000, -0.2869) / max (0.3710, 1.0638, 0.2145) |
| 높이 | 1.0638 |
| 계약 검사 | 25 / 25 통과 |
| 빌더 | Blender 5.3.0 |

## prim 표

| index | name | material | triangles |
| --- | --- | --- | --- |
| 0 | head | clay_p3_head | 11328 |
| 1 | ear_left | clay_p3_ear_left | 1080 |
| 2 | ear_right | clay_p3_ear_right | 1080 |
| 3 | neck | clay_p3_neck | 240 |
| 4 | eye_sclera | clay_p3_eye_sclera | 1208 |
| 5 | eye_iris | clay_p3_eye_iris | 512 |
| 6 | eye_pupil | clay_p3_eye_pupil | 912 |
| 7 | lid | clay_p3_lid | 1440 |
| 8 | brow | clay_p3_brow | 1708 |
| 9 | lips | clay_p3_lips | 2156 |
| 10 | hair_cap | clay_p3_hair_cap | 13248 |
| 11 | hair_fine | clay_p3_hair_fine | 5976 |
| 12 | earring | clay_p3_earring | 336 |
| 13 | collar | clay_p3_collar | 2048 |
| 14 | coat | clay_p3_coat | 2608 |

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
- `palette_neutral_gray_ok`: true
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
