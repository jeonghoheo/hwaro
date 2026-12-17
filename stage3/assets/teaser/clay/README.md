# rena_clay.glb — 레나 클레이 흉상 (3차 POC)

- **용도**: 티저용 레나 클레이/비닐 인형 흉상 **3차 POC**(사람형 타원 얼굴·매끄러운 보브·자연스러운 소매 어깨 반영). 정호/최종 레나 캐릭터 자산이 아니다(스타일·구성 확인용 임시 자산).
- **출처**: 전부 `stage3/tools/blender/build_clay_rena.py`의 analytic geometry(변형 파라메트릭 head / ellipsoid / lathe / torus / swept tube / swept lock / lofted sleeve)와 스크립트 내 결정론적 노멀맵 합성으로 계산. 외부 모델·스캔·이미지·텍스처 데이터 0, 외부 파일 의존 0.
- **구성**: 턱·하악이 좁아지고 앞턱이 살짝 앞으로 나온 사람형 타원 얼굴(변형 ellipsoid, +0.065 lift), 구리빛(#D2764A) 매끄러운 보브 셸(머리띠 없음, 크라운~턱선) + 넓고 납작한 사이드 스웁트 프린지 1개 + 양옆·뒤의 부드러운 웨이브 릿지 3개(굵은 튜브 락 제거), 레이어드 헤이즐/그린 눈 2개(흰자 clay_sclera + 짙은 올리브 림 clay_iris_rim + 헤이즐/그린 홍채 clay_iris_hazel + 따뜻한 짙은 갈색 동공 clay_pupil + 진주 하이라이트 clay_pearl), 눈과 분리된 따뜻한 클레이 브라운(#824A36)의 아치 눈썹 2개, 작은 코, 같은 색의 위로 굽은 미소, 납작한 분홍 블러시, 턱과 스카프 사이에 보이는 살색 목, 슬림한 민트 A라인 코트 torso와 어깨로 말려 들어가는 퍼프 소매 2개(단일 연속 loft, 바닥 평면 절단)와 작은 단추 2개, 크림 목도리 카울 3겹(카울·목을 감싸는 내부 롤·어깨 폴드), 옆머리에 살짝 보이는 진주 귀걸이 2개.
- **재질**: Principled BSDF **12슬롯**(clay_skin, clay_blush, clay_brow_mouth, clay_hair_copper, clay_coat_mint, clay_knit_cream, clay_pearl, clay_button, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil). hex 팔레트를 sRGB→linear 변환한 baseColorFactor, roughness 0.84~0.95, metallic 0, Specular IOR Level 0.5.
- **임베드 노멀맵 2장(1024×1024 PNG, normalTexture 전용)**: `clay_normal`(부드러운 클레이 그레인 + 얕은 손자국/툴 프레스 + 지문 소용돌이 패치 5개, 평균 B 250.27, 최대 기울기 24.00°)과 `fiber_normal`(짧고 구불구불한 펠트/울 섬유 융기 760개 + 부드러운 울 노이즈, 평균 B 243.40, 최대 기울기 38.00°). 공유 이미지 2장 → 텍스처 2개, 엔진 텍스처 메모리 8 MiB(디코드 RGBA 4 MiB×2; mip 포함 약 10.7 MiB, 실측 texture_bytes는 로그 참조).
  - 매핑: clay_normal → clay_skin, clay_blush, clay_brow_mouth, clay_button. fiber_normal → clay_hair_copper, clay_coat_mint, clay_knit_cream. 노멀맵 없음(매끈) → clay_pearl, clay_sclera, clay_iris_rim, clay_iris_hazel, clay_pupil.

## 빌드

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py
```

출력 폴더를 바꾸려면 인자를 준다(기본 자산 폴더를 덮어쓰지 않음):

```sh
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py -- run/clay_rena_build2
```

생성 파일: `rena_clay.glb`, `build_meta.json`, `README.md`. 노멀맵 PNG는 시스템 임시 디렉터리에 생성해 Blender 이미지로 로드한 뒤 export 후 삭제한다(작업 트리에 남기지 않음).

## 검증

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_rena.py && blender -b --factory-startup --python tools/blender/build_clay_rena.py -- run/clay_rena_build2 && md5 -q assets/teaser/clay/rena_clay.glb run/clay_rena_build2/rena_clay.glb
```

스크립트는 GLB를 export한 뒤 내부 계약(extensionsUsed/Required·root/section extensions 부재, 단일 임베드 buffer uri 없음, 임베드 PNG 2장 1024×1024·디코드 4 MiB×2, textures 2개·normalTexture 전용·재질별 기대 이미지 매핑, skins/animations 0, TRIANGLES·POSITION/NORMAL/TEXCOORD_0·indices, material 8~14슬롯과 팔레트/PBR, 노멀맵 통계 가이드, bbox·높이 1.10~1.36, 필수 구성 파트·headband 부재·눈 레이어 재질)을 자체 검사 25개로 확인해 통과 시에만 build_meta.json·README.md를 기록하고 성공 출력한다. 검사 실패 시 빌드는 실패로 종료되며 출력 GLB는 계약 미검증 파일이므로 사용하면 안 된다.

## 실측값 (이 빌드)

| 항목 | 값 |
| --- | --- |
| GLB md5 | `99ef36d7a36e2f03660eb33cb8ea9afb` |
| GLB bytes | 5887496 |
| vertices (POSITION accessor 합) | 13868 |
| triangles | 20144 |
| primitives / material slots | 12 / 12 |
| images / textures (임베드 PNG 1024×1024) | 2 / 2 |
| 이미지 디코드 바이트 (RGBA, 각/합계) | 4194304 / 8388608 |
| 노멀맵 통계 | clay_normal meanB 250.27 maxTilt 24.00° · fiber_normal meanB 243.40 maxTilt 38.00° |
| Blender bbox min / max | (-0.3710, -0.2927, 0.0000) / (0.3710, 0.3553, 1.2950) |
| glTF bbox min / max (Y-up) | (-0.3710, 0.0000, -0.3553) / (0.3710, 1.2950, 0.2927) |
| 흉상 전체 높이 (glTF Y) | 1.2950 |
| 빌더 | Blender 5.3.0 |

## 축·스케일

- Blender: Z-up, 정면 -Y. glTF export: Y-up, 정면 +Z (카메라는 +Z에서 정면을 본다).
- 1 unit = 1 m 관례, 흉상 전체 높이 약 1.295 unit(허용 1.10~1.36). 원점은 바닥 중심 근처(코트·팔 절단면 z=0).

## 계약 검사 (script 자체 수행 25개, 전부 통과 시에만 출력)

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
- `single_mesh_named_clay_rena`: true
- `material_slots_8_14`: true
- `palette_pbr_ok`: true
- `normal_texture_mapping_ok`: true
- `normal_map_stats_guide`: true
- `scalar_triangles`: true
- `triangle_budget_80k`: true
- `height_1_10_1_36`: true
- `bbox_matches_mesh`: true
- `composition_parts_present`: true
- `headband_absent`: true
- `eye_layer_materials_ok`: true
- `external_file_dependencies_zero`: true

## 한계

- 단일 정적 메시 `clay_rena`, 스킨·애니메이션·모프타깃 없음.
- 노멀맵 2종은 전역 dominant-axis 평면 UV 투영을 공유하는 1024×1024 맵이라 지문이 손끝·부위별로 국소 배치된 것은 아니고, 실루엣을 깨는 실제 섬유 메시/보풀은 없다.
- PBR clay 경로(`hw_clay_pbr`)는 baseColor/normal/occlusion/emissive 텍스처만 사용하고 metallic-roughness/roughness는 무시한다. 노멀맵은 normalTexture 슬롯으로만 들어간다.
- TEXCOORD_0는 면 법선 지배축 기반 결정론적 평면 투영이다(부위별 아틀라스 아님). 노멀맵 이음새가 실루엣 근처에서 보일 수 있다.
- Bevel/Subdivision 모디파이어는 쓰지 않았다. analytic 프리미티브를 필요한 segment 수로 직접 생성해 정점 예산과 결정론을 확보했다.
- 클레이/비닐 인형 POC 스타일이며 사실적 해부·섬세한 머리카락·의상 디테일은 의도적으로 없다.
