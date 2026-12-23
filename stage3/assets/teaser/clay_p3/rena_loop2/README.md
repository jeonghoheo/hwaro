# rena_loop2.glb — 레나 P3 프로토타입 loop2 (무채색 흉상, 라운드 B 헤어 하단 표적 수정)

- **용도**: loop1의 잔여 결함 2건 표적 수정(개선 루프 loop2, 조건부 2라운드). 비헤어 파라미터·방식(일체형 코·캡/커튼 헤어·단일판 귀·무채색)은 B/loop1과 동일. S1 팁 완화(TIP_WIDTH_FACTOR 0.45, 끝 24 mm는 0.45 일정 폭·끝 24→38 mm에서 sstep으로 완만 확장 — 끝에 점 없음, 컬럼 스캘럽 0.006), S2 내측 컬 완화(0.030, sstep t 0.72→1.0 ^1.5로 전 구간 완만), S3 길이 회복(z_end 0.417+0.030·side_f+0.024·sin, zextra ±0.045 위상 0.9), S4 끝단 길이 파동(0.001·sin(2π·1.5t+0.9u+1.1b)), S5 잔가닥 27 동기·끝 두께 0.0028 유지.
- **비율(라운드 B 목표 1)**: HEAD_RX **0.160** · HEAD_RY **0.190** · HEAD_RZ **0.225** · HEAD_RZ_BOT 0.88, HEAD_C (0,0,0.845) — faceW 0.322 / coat 0.742 = **0.434**(목표 0.43). 특징 좌표는 HEAD_C 상대값 유지·머리 크기에 비례 스케일(SZ/SX/SY): EYE_X=0.44·HEAD_RX, EYE_Z=HEAD_C.z+0.06154·HEAD_RZ, NOSE_Z=−0.24615·HEAD_RZ, LIP_Z=−0.45128·HEAD_RZ, EAR_Z=−0.06154·HEAD_RZ, EAR_X=0.990·HEAD_RX.
- **코(목표 6)**: 일체형 유지 — 브릿지 최대 진폭 0.0142→**0.017**(0.0050+0.0120·u^1.05), 팁 0.0128 유지(별도 증폭 없음), 폭은 HEAD_RX 비례. 미드라인 돌출 0.0255 m, 2mm 스텝 최대 0.0026 m, 연속=True.
- **귀(목표 4)**: 단일판 1개씩, **전방 회전 30°**, EAR_X=0.990·HEAD_RX(0.1584), EAR_H/W 0.044/0.020, 두께 profile 조정(돌출 0.0133), 매립(gap −0.0169). 스터드 r 0.0036(회전 판 좌표계 파생). 옆머리는 귀 뒤로.
- **헤어(목표 3)**: 캡(hair_cap) — 사이드 파트 az −128°, 곡선 헤어라인, 흐름 골, **커튼 상단을 캡 림(헤어라인 pol+cap_off)에 정확히 접속**(외피 연속, 수평 단차 제거). 커튼 — **S웨이브 0.020+0.009**, 상부 단일 시트(t≤0.72) + **하단 10 띠 분할**(간격 0→1.6° 개방, 띠별 위상·길이 스태거, 실제 틈>0). 잔가닥 27개는 두피/커튼 표면 밀착(+0.0006~0.0024, 끝 플라이 +0.004~0.006).
- **표정(목표 5)**: 흰자 x 0.0375·z 0.0200 → eyeW/faceW 0.204, 개구 높이 +20%, 홍채 0.0161·동공 0.0070·매립 0.0046; 얇은 눈꺼풀, 평평한 눈썹(스케일 ×1.21), 작은 미소(반폭 0.043).
- **목·카울(목표 2)**: 목 프로파일·중간 지름 0.1292 유지, 카울 3겹 롤 반지름/마이너 **−20%**(0.0736/0.1168/0.1440, 외폭 0.3692=A 0.4614×0.800), 노출 chinY 0.647−collarTop 0.6072=**0.0398 m**. 코트/소매 유지.
- **무채색 팔레트(파트 간 명도 ±6%)**: p3_skin #BEBEBE · eye_light/stud #C8C8C8 · eye_iris/lips #B8B8B8 · feature/hair_fine #B4B4B4 · eye_pupil/hair #B2B2B2 · knit #B6B6B6 · coat #BEBEBE. 노멀맵은 기존 clay_normal/fiber_normal 2장을 슬롯 공유(임베드 이미지 2·텍스처 2).
- **산출**: `rena_proto.glb`, `build_meta.json`, `README.md`. 빌드: `cd stage3 && /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena.py` (기본 출력 stage3/assets/teaser/clay_p3/rena_proto/; 인자로 다른 폴더 지정 가능).

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `c94e64882b0159d8e40f37d84d631dde` |
| GLB bytes | 6801780 |
| vertices / triangles | 36339 / 51440 |
| primitives / pbr_prims / materials | 15 / 10 / 15 |
| images / textures | 2 / 2 |
| bbox (glTF Y-up) | min (-0.3710, 0.0000, -0.3057) / max (0.3710, 1.0951, 0.2072) |
| 높이 | 1.0951 |
| 계약 검사 | 25 / 25 통과 |
| 빌더 | Blender 5.3.0 |

## prim 표

| index | name | material | triangles |
| --- | --- | --- | --- |
| 0 | head | clay_p3_head | 11328 |
| 1 | ear_left | clay_p3_ear_left | 1080 |
| 2 | ear_right | clay_p3_ear_right | 1080 |
| 3 | neck | clay_p3_neck | 240 |
| 4 | eye_sclera | clay_p3_eye_sclera | 1296 |
| 5 | eye_iris | clay_p3_eye_iris | 512 |
| 6 | eye_pupil | clay_p3_eye_pupil | 912 |
| 7 | lid | clay_p3_lid | 1440 |
| 8 | brow | clay_p3_brow | 1708 |
| 9 | lips | clay_p3_lips | 2156 |
| 10 | hair_cap | clay_p3_hair_cap | 17112 |
| 11 | hair_fine | clay_p3_hair_fine | 7584 |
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
