# 파일럿 12초 v1 — 레나 마스터 v3 (수준 3 재구축) R1: 계약 개정 · GLB 빌드 · 정량 게이트 · 결정론

- **상태: R1 GLB 구조·정량 게이트·결정론 검증 완료. 프리뷰 렌더·사용자 시각 승인 대기 전(시각 승인 아님). P0 완료 아님.**
  - 이번 라운드는 새 GLB와 v3 계약 문서만 만들고 **GLB 구조·수치 게이트·결정론까지** 판정했다. 프리뷰 렌더·사용자 시각 판정은 다음 라운드다.
  - 근거: 사용자 결정 "수준 3 고품질 재구축"(기존 planner 권고 수준 2 대비). 최종 목표는 카메라·캐릭터가 움직이는 애니메이션이며 P0(마스터↔GLB 외형 일치)는 그 전제다.
- **날짜**: 2026-12-25
- **기준 마스터**: stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png (1122×1402, md5 2c9eef7de4f6972e66872187c9913be5)
- **S0 계측**: stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json (md5 34b7c1ee20f0d055e62ef95d4d632855)
- **보존 대상(무수정)**: rena_master_v1.glb (md5 2d71d0329533e4b3bc38d375ee0c0841), rena_color1.glb (md5 a8789e9c4c693700a2cd78dfad83e60d), 기존 빌더·measure·씬·스모크·문서, stage3/src/** 런타임, tear/**, Blood 도구.

## 1. 선행 스파이크 판정 — clay 렌더 경로는 GLB baseColorTexture를 표시한다

**판정: 표시함(런타임 수정 불필요) → 본 빌드 진행.**

근거(읽기 전용, 코드·줄):
- **baseColorTexture 파싱**: stage3/src/glb.rs:922-925 — material.pbrMetallicRoughness.baseColorTexture를 parse_tex_info로 읽어 base_color(텍스처 슬롯 0)로 보관. 텍스처 슬롯 사용 시 TEXCOORD_0 필수: stage3/src/glb.rs:3089-3097.
- **텍스처 업로드(sRGB)**: stage3/src/engine.rs:7228 — srgb_flags = [true, false, false, false, true] (baseColor 슬롯 0 = sRGB). base 텍스처는 stage3/src/engine.rs:7394에서 prim_slots[pi][0]로 바인딩.
- **clay PBR 경로**(normalTexture가 있어 PBR 파이프라인을 타는 프림, 예: v3 head): stage3/src/engine.rs:612-655 hw_clay_pbr — 613행 textureSample(pbr_base_img, ...), 618행 base_rgb = u.color.rgb * base_s.rgb(baseColorFactor×baseColorTexture), 653행 clay_albedo로 곱해 654행 clay_light. 진입은 stage3/src/engine.rs:659-666 fs3p의 "if (clay.c0.x > 0.5) c = hw_clay_pbr(...)" 분기. 파이프라인 선택은 stage3/src/engine.rs:6428-6475(mesh.pbr가 있으면 PBR, 없으면 텍스처 유무로 tex/plain).
- **clay 레거시 텍스처 경로**(baseColorTexture만 있고 normalTexture가 없는 프림, 예: v3 iris 외곽/내부): stage3/src/glb.rs:3098-3103 needs_pbr는 baseColorTexture만으로는 켜지지 않음 → stage3/src/engine.rs:6470 이하 texed 경로 → fs3t의 stage3/src/engine.rs:224 "let base = u.color.rgb * textureSample(tex_img, tex_sampler, in.uv).rgb" 뒤 226-228행 clay 분기(clay_albedo/clay_light) → 텍스처가 clay에도 곱해짐.
- **씬 사용례**: stage3/scenes/teaser_clay_p3_rena_master_v1.js:16 hw.kit.gltf(...), :20 hw.kit.clay(...) — v1 씬도 같은 GLB 로드+clay 호출 경로를 쓴다.
- 결론: v3의 baseColorTexture(주근깨 freckle=전용 1024 PNG, 홍채 iris=공유 512 PNG)는 PBR·레거시 텍스처 두 경로 모두에서 clay 셰이더를 거쳐 표시된다. **stage3/src/** 수정 없이 진행했고 런타임은 무수정이다.**

## 2. v3 계약 개정 (v1 계약과의 충돌 해소)

v1 계약(15슬롯/시트형 머리만/락 부품 금지/단일 홍채/텍스처는 노멀맵 2장 고정/baseColorTexture 금지)이 마스터 특징과 충돌했다. v3 계약은 다음을 명시적으로 개정한다.

### 2.1 슬롯·머티리얼 (15 → 17)

| # | prim | material slot | baseColorFactor | normalTexture | baseColorTexture |
| --- | --- | --- | --- | --- | --- |
| 0 | head | clay_p3_head | #E7A882 | clay_normal (scale 0.65) | freckle |
| 1 | ear_left | clay_p3_ear_left | #E7A882 | clay_normal | — |
| 2 | ear_right | clay_p3_ear_right | #E7A882 | clay_normal | — |
| 3 | neck | clay_p3_neck | #E7A882 | clay_normal | — |
| 4 | eye_sclera | clay_p3_eye_sclera | #F5EADF | — | — |
| 5 | eye_iris | clay_p3_eye_iris | #72501E | — | iris |
| 6 | eye_iris_inner | clay_p3_eye_iris_inner (신규) | #5E451D | — | iris |
| 7 | eye_pupil | clay_p3_eye_pupil | #2B211C | — | — |
| 8 | lid | clay_p3_lid | #E7A882 | clay_normal | — |
| 9 | brow | clay_p3_brow | #883C19 | clay_normal | — |
| 10 | lips | clay_p3_lips | #BB5945 | — | — |
| 11 | hair_cap | clay_p3_hair_cap | #8B3C1A | fiber_normal | — |
| 12 | hair_lock | clay_p3_hair_lock (신규) | #8B3C1A | fiber_normal | — |
| 13 | hair_fine | clay_p3_hair_fine | #8B3C1A | fiber_normal | — |
| 14 | earring | clay_p3_earring | #C7AD94 | — | — |
| 15 | collar | clay_p3_collar | #D9A797 | fiber_normal | — |
| 16 | coat | clay_p3_coat | #D9A797 | fiber_normal | — |

- 슬롯·머티리얼 17개(prim 17), pbr_prims 11(head/ear_left/ear_right/neck/lid/brow/hair_cap/hair_lock/hair_fine/collar/coat), roughness 0.88–0.94, metallic 0.
- 팔레트는 S0 실측 hex(15슬롯 기존 값 유지) + 신규 홍채 내부 #5E451D(S0 내부색). 모든 baseColorFactor는 S0 hex와 채널 오차 0(measure color_all17_exact PASS).

### 2.2 텍스처 목록·용도 (2 → 4장, 전부 ≤1024, 임베드 PNG, 총 이미지 4장)

| 이미지 | 크기 | 용도 | 참조 슬롯 |
| --- | --- | --- | --- |
| clay_normal | 1024×1024 | 공유 노멀맵(클레이 피부/얼굴) | 6개 slot (head, ears×2, neck, lid, brow) |
| fiber_normal | 1024×1024 | 공유 노멀맵(머리/니트) | 5개 slot (hair_cap, hair_lock, hair_fine, collar, coat) |
| freckle | 1024×1024 | **baseColorTexture** 주근깨(이마·코·볼 L/R; S0 영역 100/63/25/42 blobs, 총 230 blobs). 텍셀 코어 sRGB (206,206,180) → 피부 #E7A882에 선형 곱셈 | clay_p3_head 전용 |
| iris | 512×512 | **baseColorTexture** 홍채 방사 섬유·림버스 어둠(중립 회색 배율; 색상은 baseColorFactor가 결정) | clay_p3_eye_iris + clay_p3_eye_iris_inner (공유 텍스처 1 엔트리) |

- GLB 텍스처 엔트리 4(이미지 4, 공유), 샘플러 1. 디코드 RGBA 합계 13,631,488 B(1024²×4B×3 + 512²×4B).
- baseColorTexture 허용 규칙: 위 3개 슬롯(head=freckle, eye_iris/eye_iris_inner=iris)만 허용. 그 외 슬롯의 baseColorTexture, metallicRoughnessTexture/occlusionTexture/emissiveTexture는 금지(빌더·measure 모두 검사).
- 주근깨는 위조·후처리 합성이 아니라 GLB 내 freckle PNG로 구현했고, measure가 GLB에서 PNG를 디코드해 4개 S0 영역의 비백색 픽셀(forehead 9145 / nose 5202 / cheek_left 2255 / cheek_right 3675, 총 22,035 px)을 확인한다.

### 2.3 락 허용 규칙 (시트형 머리만 → 락 중심 머리)

- 머리 구성은 **가운데 가르마 캡(hair_cap) + 내부 언더레이어 시트 1장(hair_under) + 가늘어지는 swept 락 14개(별도 prim hair_lock) + 얇은 fine 스트랜드 10개(hair_fine)**. v1의 밴드형 커튼 시트(hair_curtain)는 제거했다.
- 락 부품: lock_ring_16/40/64/86/94/116/140/164(링 락 8개, phi 16..164°) + lock_face1/2/3 _r/_l(얼굴 앞 프레임 락 6개, 가르마 뿌리→관자/볼→어깨 앞). 모두 Catmull-Rom/원호 경로를 따라 폭·두께가 뿌리 0.72에서 끝 0.38–0.42로 가늘어지는 ellipse_lock_mesh(radial 10) swept lock이며, root는 캡 표면 안쪽에 bury(tuck), end는 tail_scale 0.50로 닫힌다.
- 락 envelope: LOCK_ENVELOPE z 1.075→0.235 m, 반경 0.170→0.115 m. 락 폭 0.026–0.043 m(half), 두께 0.014–0.017 m(half). 가르마 축 PART_AZ=-90°(정면 중앙), HAIR_PART_X=+0.0044 m(S0 +6.6px).
- 금지 유지: 별도 nose 부품, 안경, 머리 밴드/리본, 밴드형 커튼 시트(이름에 curtain 금지), bob(짧은 보브).

### 2.4 UV 방식 (파츠별 재매핑)

- **head**: 마스터 픽셀 정면 평면 투영. px = 566 + x×1608.55, py = 784 − (z−0.647)×1638.86 (마스터 1122×1402 좌표계, 얼굴 정면 y<−0.015만), 뒤/측면은 (0.03, 0.03) 빈 영역(Blender UV; glTF v=0.97). 내보낸 UV는 glTF v=py/1402(top-down)로 freckle 텍스처의 마스터 픽셀 위치와 일치.
- **iris 외곽/내부**: 로컬 원판 UV — u=0.5+(x−cx)/(2R), v=0.5+(z−0.647상대 아님; eye 중심 EYE_Z 기준)/(2R). 외곽 R=0.0258 m, 내부 R=0.0158 m.
- **기타 파츠**: v1과 동일한 지배 법선축 평면 투영[0.02, 0.98] (공유 노멀맵용).
- 모든 prim에 TEXCOORD_0 존재. head UV는 measure가 faceBox 3,645 verts / backBlank 5,193 verts로 확인.

### 2.5 상한·기타 계약

- 삼각형 상한 **70,000 이하** (달성 52,452), 높이 **0.95–1.24 m** (달성 1.09512 m), 텍스처 최대 **1024px** (달성 1024), **총 이미지 4장**.
- **에셋 빌더 예외**: 기존 S1 관례대로 Blender Python(헤드리스, --factory-startup)을 유지한다. 이유: (1) v1 빌더의 절차적 메시·노멀맵 합성·GLB 익스포트 파이프라인과 결정론 검사가 이미 Blender Python으로 검증됨, (2) 외부 에셋·다운로드 없이 절차적 생성만 사용, (3) 렌더러 런타임 Rust/Psychoscript는 수정하지 않음. 절차적 생성만 사용(난수 모듈·시계·외부 데이터 없음).
- S0 기존 게이트 21개는 유지한다. 머리 길이·taper 게이트만 v3 구성에 맞춰 hair_cap + hair_lock 정점 합집합으로 계산한다(기준·허용 대역 동일). measure 게이트 9개 추가: v3_contract_version, iris_inner_slot_separated, iris_inner_hex_exact, freckle_texture_head, iris_texture_refs, texture_inventory_v3, hair_lock_parts_present, hair_rule_lock_centred, head_uv_face_region.

### 2.6 v3에서 새로 구현한 수준 3 범위

- **얼굴 윤곽**: 볼·광대·턱·짧고 둥근 턱(아래쪽 급 taper, V턱 금지)·턱끝 볼(face_relief 10필드: 볼 애플 -6.2mm·광대 -4.8mm·볼 옆 함몰 +1.8mm·턱 모서리 -3.2mm·턱끝 -3.8mm·이마·관자·미소 보조개·인중). 헤드 메시 128×72(18,176 tris).
- **코**: 통합 nose_sculpt 유지(별도 부품 없음) — 팁 볼 확대(폭 0.0138×SX), 콧방울 +0.0090·콧구멍 -0.0018·콧방울 주름 -0.0028·팁 옆 홈 -0.0042·콜루멜라 -0.0024. 중앙선 돌출은 0.02939 m(v1 0.02931, 상한 0.030) 유지, 연속성 검사 통과.
- **어깨·상의**: COAT_PROFILE을 목선(r 0.078 @ z 0.480)까지 매끄러운 어깨 경사로 재설계 + 전면 bust 0.020 m + 소매 프로파일을 어깨 경사 안으로 끌어들여 몸통과 18–23 mm 겹침(별도 덩어리 제거) + 크루넥 니트 밴드 토러스(major 0.086, minor 0.016, top z 0.4855) + 목 밑승모근 플레어(r 0.0905 @ z 0.428). 상의 prim 2,976 tris.
- **머리**: 가운데 가르마(캡 앞·뒤 메리디언 홈 -5.2/-4.0 mm, 좌우 볼륨 로브, 넓고 평평한 앞 헤어라인 34°), 14개 swept 락, 언더레이어, 10개 스트랜드. 락 prim 9,720 tris, hair_cap 8,720 tris(cap+under), hair_fine 1,600 tris.
- **눈**: 홍채 내부 슬롯 분리(clay_p3_eye_iris_inner #5E451D, 외곽 #72501E보다 1.8 mm 밖·앞), 홍채 텍스처, 눈꺼풀 얇게(상 (0.046,0.0040,0.0068)·하 (0.041,0.0032,0.0042)), 눈썹은 15중심 아치형 테이퍼 리본(swept lock), 입술은 얇고 부드러운 로즈(윗 wr 0.0058/아래 0.0070, 미소 lift 0.0066).
- **주근깨**: head 전용 freckle baseColorTexture + 마스터 픽셀 UV.
- **UV**: 파츠별 재매핑(2.4).

## 3. 산출물 (신규만)

| 종류 | 경로 |
| --- | --- |
| 계약 문서 | docs/design/pilot-12s-v1-remodel-v3-r1.md (이 문서) |
| 빌더 | stage3/tools/blender/build_clay_p3_rena_master_v3.py (v1 빌더 fork) |
| measure | stage3/tools/measure_clay_p3_rena_master_v3.mjs (v1 measure fork) |
| GLB | stage3/assets/teaser/clay_p3/rena_master_v3/rena_master_v3.glb |
| 빌드 메타 | stage3/assets/teaser/clay_p3/rena_master_v3/build_meta.json |
| 자산 README | stage3/assets/teaser/clay_p3/rena_master_v3/README.md |

## 4. Round 1 실행 기록

### 4.1 빌더 2회 실행 (결정론)

명령(stage3): /opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena_master_v3.py (2회 연속)

| 산출 | run1 md5 | run2 md5 | 동일 |
| --- | --- | --- | --- |
| rena_master_v3.glb | 1df31f8a9105f16752c74ac8296c0d1e | 1df31f8a9105f16752c74ac8296c0d1e | 예 |
| build_meta.json | c597d768a8abd68a3108a1c13eaa4113 | c597d768a8abd68a3108a1c13eaa4113 | 예 |

- 빌드 출력: CLAY_P3_V3_BUILD ok ... bytes=6831456 md5=1df31f8a9105f16752c74ac8296c0d1e verts=33081 tris=52452 materials=17 images=4 textures=4 pbr_prims=11 height=1.0951 checks=30_all_pass
- README.md md5 49a26322f9b4e77d0c9ab30f42e54c0f.
- 빌더 내부 계약 검사 30/30 통과. post-export 텍스처 dedup 14→4, baseColorFactor 패치 3슬롯, 노멀맵 통계(clay mean_b 250.21/max_tilt 24.00°, fiber 243.40/38.00°) S0 가이드 내.

### 4.2 measure 2회 실행 (출력 동일, 실패 게이트 0)

명령(stage3): node tools/measure_clay_p3_rena_master_v3.mjs (2회, 출력 diff 동일)

- **S0_GATE_SUMMARY pass=30 fail=0 total=30**
- S0 21게이트(달성/목표/허용): color_all17_exact PASS(17/17 hex 정확) · faceW/faceH 0.7859/0.763±0.03 · forehead/faceW 0.5221/0.4744±0.06 · chin_lower/faceW 0.2029/0.2045±0.03 · jaw30/faceW 0.2986/0.3006±0.03 · eye_line 0.5710/0.558±0.03 · IPD/faceW 0.5378/0.5252±0.03 · iris_dia/IPD 0.2829/0.295±0.025 · pupil area 0.1402/0.13±0.05 · brow comps 2/2 · brow_above_eye 0.1730/0.169±0.045 · brow_span 0.3495/0.337±0.06 · neck_len 0.4129/0.435±0.035 · neck_width 0.3493/0.3476±0.03 · nose_len 0.2171/0.2318±0.05 · lips_w 0.4297/0.456±0.06 · lips_y 0.2245/0.211±0.03 · studs 2/2 · stud_d 0.0358/0.036±0.012 · hair_len 2.2019/2.1576±0.15 · hair_taper 0.5620 band 0.50–0.70.
- V3 9게이트 전부 PASS: v3_contract_version(17/17) · iris_inner_slot_separated(왼130/오른130 verts, innerDiaV 0.0291<0.0468, outer 대비 +0.0014 m 바깥) · iris_inner_hex_exact(#5E451D/#72501E) · freckle_texture_head(freckle 1024², nonwhite 22,035, 4영역 ≥20) · iris_texture_refs(외곽·내부 공유 texture 2, iris 512², min 161/max 255/std 23.728) · texture_inventory_v3(이미지 4·텍스처 4·usedSrc 4·baseMats 3·normalMats 11·금지 슬롯 0·TEXCOORD_0 전체) · hair_lock_parts_present(락 14, 9,720 tris, end factor 0.38–0.42, bboxX -0.2201..0.2151, bboxY 0.2338..1.0574) · hair_rule_lock_centred(p3_hair=hair_cap|hair_under, fine 10, curtain 0) · head_uv_face_region(faceBox 3,645 / backBlank 5,193).
- prim 삼각형: head 18,176 · ear_left/right 1,080×2 · neck 504 · eye_sclera 1,296 · eye_iris 512 · eye_iris_inner 512 · eye_pupil 912 · lid 1,280 · brow 924 · lips 1,960 · hair_cap 8,720 · hair_lock 9,720 · hair_fine 1,600 · earring 336 · collar 864 · coat 2,976 — 합 52,452.
- 높이 1.09512 m(bbox glTF Y 0..1.09512), 머리 top 1.0951 / bottom 0.2338, 상의 y 0..0.48(칼라 top 0.4855).
- nose 연속성(빌더): protrusion 0.02939 m(0.014–0.030), max_step_2mm 0.00317(≤0.0045), monotone true.

### 4.3 기준선 md5 (작업 전 = 작업 후)

| 파일 | 작업 전 md5 | 작업 후 md5 | 불변 |
| --- | --- | --- | --- |
| stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png | 2c9eef7de4f6972e66872187c9913be5 | 2c9eef7de4f6972e66872187c9913be5 | 예 |
| stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json | 34b7c1ee20f0d055e62ef95d4d632855 | 34b7c1ee20f0d055e62ef95d4d632855 | 예 |
| stage3/assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb | 2d71d0329533e4b3bc38d375ee0c0841 | 2d71d0329533e4b3bc38d375ee0c0841 | 예 |
| stage3/assets/teaser/clay_p3/rena_color1/rena_color1.glb | a8789e9c4c693700a2cd78dfad83e60d | a8789e9c4c693700a2cd78dfad83e60d | 예 |

### 4.4 git status --short (신규 v3 범위만)

- ?? docs/design/pilot-12s-v1-remodel-v3-r1.md
- ?? stage3/assets/teaser/clay_p3/rena_master_v3/
- ?? stage3/tools/blender/build_clay_p3_rena_master_v3.py
- ?? stage3/tools/measure_clay_p3_rena_master_v3.mjs

기존 추적 파일 수정 0건(빌더·measure·씬·스모크·스펙 문서·런타임·tear·Blood·기준선 전부 무수정).

## 5. 남은 리스크 · 다음 라운드(프리뷰) 전제

- **시각 미검증(이번 라운드 범위 밖)**: 주근깨의 실제 렌더 크기·농도, 홍채 텍스처·내부 슬롯의 시각 구분, 락 볼륨·가르마 홈·얼굴 윤곽·코·입술·어깨 실루엣의 마스터 일치 여부는 **프리뷰 렌더 후 사용자 시각 판정**으로만 확정된다. 이 문서의 30/30 게이트는 정량·구조 증거일 뿐 시각 승인이 아니다.
- **프리뷰 씬·스모크 미제작(다음 라운드)**: 이번 라운드는 씬·스모크 파일을 만들지 않았다. 다음 라운드에서 v1 씬(teaser_clay_p3_rena_master_v1.js) 관례를 참고해 v3 전용 씬·스모크를 신규로 만들고 프리뷰 PNG(4뷰+세로 master framing)를 렌더한다.
- **clay 렌더 경로 확인은 정적 코드 근거**: baseColorTexture가 clay 셰이더를 거쳐 표시됨을 코드로 확인했지만(§1), 실제 프레임에서의 표시는 다음 라운드 프리뷰 렌더 md5·육안으로 확인해야 한다.
- **주근깨는 head 정면 평면 UV**: 얼굴 뒤·옆(빈 UV)에는 주근깨가 없고 S0 4영역(이마·코·볼 L/R)만 해당 — 정면 마스터 대조에는 맞지만 측면 뷰에서는 주근깨가 적게 보일 수 있다(의도).
- **색·톤**: 렌더 픽셀 색은 다운스트림 씬의 GRADE/LIGHT(clay) 영향이며 이번 라운드는 GLB 팔레트(S0 hex)만 보장한다.
- **R1 미구현(다음 판정)**: 속눈썹 라인, 니트 세로골(리브), 언더레이어의 프리뷰 톤 일치, 락-캡 경계 미세 조정.
- **상태**: 프리뷰 렌더·사용자 시각 승인 대기 전. P0 완료·시각 승인 아님.


---

## R2 보정 기록 (2026-12-25, 같은 v3 계약 안 R2)

- **상태: R2 보정 빌드 완료. 프리뷰 R2 렌더 → 사용자 시각 승인 대기 (P0 완료 아님·일치 선언 아님).** 검수 문서: docs/review/pilot-12s-v1-remodel-v3-r2.md.
- **R1 스냅샷 보존**: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r1/ — R1 빌더 사본(md5 24de42c193bd3d317ae49b827b8fa631), measure 사본, build_meta_r1(md5 c597d768a8abd68a3108a1c13eaa4113), README_r1, R1 뷰 PNG 5장(front 3d765f9e…/34 10a2a92b…/side e4f9fd2c…/frontLower 24d1dfe5…/portrait a74ec71d…), R1 compare(6de0c911…). R1 GLB md5 1df31f8a9105f16752c74ac8296c0d1e는 문서·스냅샷 기록으로 보존(현재 GLB는 R2 재생성).
- **R2 GLB**: md5 3a43f897ee6c382fe7e828f2086ba1b2 · 6,804,044 B · 53,116 tris · height 1.09512 m · 17 prims / 17 materials · 4 images / 4 textures · 빌더 checks 30/30. build_meta md5 2228ef2e3b8c575046489bc2c3340999, README md5 d2bbffbe252b1eb7d0a409c218af84d8.
- **렌더 일치용 albedo 보정 (명시적 계약 변경, 침묵 아님)**:

| 항목 | S0 실측 hex(보존) | R2 목표 hex | 사유·R2 렌더 실측 |
| --- | --- | --- | --- |
| p3_hair / p3_hair_lock / p3_hair_fine | #8B3C1A | **#E6B594** | 동일 씬 조건 R1 렌더 실측 ~(80,1,0) vs 마스터 머리 (173,111,76); R2 렌더 (163,110,67) |
| p3_lips | #BB5945 | **#F7A8A0** | R1 렌더 ~(122,10,0) vs 마스터 입술 (189,91,72); R2 렌더 (180,96,83) |

  - 다른 슬롯·씬 GRADE/LIGHT/clay는 무수정. measure EXPECT_HEX(hair family #E6B594, lips #F7A8A0)와 헤더·출력 주석에 사유 명시; 게이트 이름·임계값·나머지 슬롯 불변. build_meta.albedo_render_match에 동일 기록. 피부·상의는 범위 밖 미보정.
- **v3 계약 내 수치 갱신(슬롯 17·텍스처 4 유지)**:
  - 락: 14 → **12** (ring 8 + face-frame 4), 평판 리본 → **원형 단면 웨이브 튜브**(r=wr=tr; radial 18–22 mm·lateral 16 mm ring / 8 mm face 사인; end factor 0.40; root 0.70/0.72 buried). hair_lock tris 11,280.
  - 가르마/캡: 홈 6.5°·5.2 mm → **3.2°·3.0 mm + 커버 2.2 mm**; 측면 헤어라인 상향(az -55° pol 88→48, -30° 94→~66, 0° 94→88), 앞 apex pol 34 유지(faceH 게이트 불변).
  - 스트랜드: 10 → **8**, ring 락 표면 밀착(반경 +1.4 mm·동일 웨이브).
  - 눈: eye group 내측 2.0 mm + sclera 로컬 ±2.5 mm 외측 + iris stack 로컬 -4.6 mm×side(월드 ≈ -3.7 mm 내측) → IPD/faceW **0.5006**(S0 밴드 0.495–0.555 이내, 게이트 미완화); 눈꺼풀 얇게.
  - 눈썹: 아치 0.0165 m·두께 0.0072/0.0050(단일 아치 유지).
  - 입술: ellipse_lock_mesh 두 롤(중앙 3.7 mm 겹침·틈 없음·세리프 없음) + mouth_line 0.5 mm 내부 매립.
  - 목/크루넥: 승모근 플레어(0.108@0.420→0.0625@0.526, mid r 0.0537), 크루넥 torus 0.088/0.014 @ z 0.4720 (top 0.4855→**0.4860**, +0.5 mm; minor 0.016→0.014) → neck_len/faceH 0.4116(S0 게이트 0.400–0.470, 미완화).
  - freckle 텍스처: sigma 2.0–4.6 → **0.85–1.90 px**, alpha 0.26–0.66 → **0.30–0.52**, core (206,206,180) → (202,202,178); blob 230 유지, nonwhite 22,035→4,618 px.
  - iris 텍스처: 내부 밝게·외곽 밴드 어둡게(대비 강화) 프로파일.
  - 얼굴/코: face_relief(볼·광대·턱·턱끝) 재배분, nose_sculpt 팁 0.0140·콧방울 0.0102·콧구멍/주름 깊게(중앙 돌출 0.02964 ≤ 0.030 유지).
- **검증**: 빌더 2회 GLB·build_meta md5 동일; measure 2회 diff 동일 S0_GATE_SUMMARY pass=30 fail=0 total=30; 스모크(FIXED md5 고정 후) rc=0 CLAY P3 RENA MASTER_V3 SMOKE OK, 4뷰+세로 2렌더 md5 동일·FIXED 일치; 기준선 candidate 2c9eef7d… · metrics 34b7c1ee… · master_v1 2d71d032… · color1 a8789e9c… 불변. 씬 파일(teaser_clay_p3_rena_master_v3.js)은 GLB 경로 동일로 무수정. 로컬 분할 샷은 스모크가 아니라 별도 PIL 명령(검수 문서 기록)으로 생성.
- **상태**: 사용자 시각 승인 대기 (R2). R3 자동 진행 가정 없음 — 사용자 판정 후 결정.


---

## R3 보정 기록 (2026-12-25, 같은 v3 계약 안 R3 — 독립 reviewer 5건 대응)

- **상태: R3 보정 빌드 완료. 프리뷰 R3 렌더 → 사용자 시각 승인 대기 (P0 완료 아님·일치 선언 아님).** 검수 문서: docs/review/pilot-12s-v1-remodel-v3-r3.md.
- **R2 스냅샷 보존**: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r2/ — R2 빌더 사본, measure 사본, build_meta_r2(md5 2228ef2e3b8c575046489bc2c3340999), README_r2, compare.png(86fdce67…), views/ PNG 5장(front_master 2ac2f28a…).
- **R3 GLB**: md5 3293c22d06c2fefcfd0b1e7b2446450a · 6,979,576 B · 58,520 tris · height 1.09512 m · 17 prims / 17 materials · 4 images / 4 textures · checks 30/30. build_meta md5 46dc065cd90874fb4c293522a185f0af, README md5 84410d888da353b5e73d318343ce21b3. 씬 파일 무수정(GLB 경로 동일).
- **R3 렌더 일치용 albedo 보정 (샘플링 2회 반복, 명시적 계약 갱신 — 침묵 아님)**:

| 항목 | S0 실측(보존) | R2 목표 | R3 최종 목표 | R3 렌더 샘플 vs 목표 |
| --- | --- | --- | --- | --- |
| p3_skin_freckled / p3_skin | #E7A882 | — | **#FFB59A** | 이마 (222,169,133) vs (231,168,130) |
| p3_knit / p3_coat | #D9A797 | — | **#FCC2B6** | 상의 (211,166,150) vs (217,167,151) |
| p3_hair / p3_hair_lock / p3_hair_fine | #8B3C1A | #E6B594 | **#DDA988** | 앞락 (164,104,60), 전체 머리 (173,112,70) vs (173,111,76) |
| p3_lips | #BB5945 | #F7A8A0 | **#F8A698** | 입술 (182,95,74) vs (189,91,72) |
| p3_eye_iris_inner | #5E451D | — | **#B87F36** | amber 내부 가독성 (외곽 p3_eye_iris #72501E는 S0 유지) |

  - 샘플링 경위(머리): 후보1 #CF9471 → 앞락 (151,79,35); 후보2 #DDA988 → 앞락 (164,104,60)·전체 (173,112,70). 피부: 후보1 #FFC2B4 → (222,182,165) 과분홍; 후보2 #FFB59A → (222,169,133). 상의: 후보1 #F5C6C0 → (207,170,161); 후보2 #FCC2B6 → (211,166,150). 각 2회에서 확정(추가 반복 없음).
  - measure 변경: EXPECT_HEX를 R3 목표 hex로 갱신(헤더·출력 주석에 사유·S0 실측 보존 명시); iris_inner_hex_exact 게이트는 R3 목표(#B87F36)와 외곽 S0(#72501E) 검사로 갱신하고 S0 내부(#5E451D)는 meta.iris.inner_hex_s0·S0.hex에 보존. 게이트 이름·임계값·나머지 슬롯 불변. 씬 GRADE/LIGHT/clay 무수정.
- **R3 계약 내 수치 갱신(슬롯 17·텍스처 4 유지)**:
  - 얼굴: head_taper 아래턱 확폭·턱끝 라운드(cheek 0.027, jaw 0.036@-0.72, bottom 0.44@-0.89), face_relief 볼 애플 0.0068·광대 0.0052·하부 볼 0.0040·턱끝 0.0048; nose_sculpt 브리지 0.0038+0.0094u, 팁 0.0146(폭 0.0142), 콧방울 0.0108, 콧구멍 0.0028, 주름 0.0040(중앙 돌출 0.0297 ≤ 0.030). measure: chin_lower/faceW 0.2276, jaw30/faceW 0.3246, faceW/faceH 0.7866.
  - 머리: 락 12 → **18** (ring layer1 8: r0 0.032–0.035 / mid layer2 6: r0 0.025–0.026 / face-frame 4: r0 0.025–0.027), radial wave 0.020–0.028·lateral 0.018–0.022·cycles 2.25–2.75·n 42–48; 락 뿌리 캡 매립, 캡 커버 2.8mm·홈 2.4°/2.4mm; face2 안쪽 락 2가닥이 목 옆(정면 x≈0.07–0.09, z 0.456–0.576) 하강; face1 끝 (0.140,-0.128,0.285)로 어깨 아래까지; fine 8개 ring 락 표면 밀착.
  - 목·어깨: 목 확폭(프로파일 mid r 0.0537→0.0572, base flare 0.112@0.418), 코트 어깨선 z≈0.487·소매 캡 z≈0.478 상향, 크루넥 torus 0.090/0.014 @ z 0.4745(top 0.4885). **S0 목 비율 게이트와 충돌**: neck_len/faceH = (0.647-0.4885)/0.3912 = 0.4052, 게이트 하한 0.400(칼라 top 최대 0.4905) 근접 — 게이트는 완화하지 않았고 추가 상향 불가. 시각적 목 길이는 개선됐으나 앞목 노출은 잔존.
  - 눈: 홍채 스택 축소 — rim 0.0232/0.0034/0.0230, outer 0.0208/0.0036/0.0215, inner 0.0130/0.0028/0.0134, pupil 0.0072, highlight 0.0020; 홍채 중심 이동 없음(IPD/faceW 0.5002 유지). irisDia/IPD 0.278, pupil/iris 0.112. iris 텍스처 R3: 밝은 중심 + 밝은 올리브 외곽 밴드(섬유 0.17) + 얇은 어두운 경계 링(0.46@0.90–0.995). iris UV 반경 0.0218(외곽)/0.0140(내부).
  - 입술: 단일 lips_volume(ellipse_lock_mesh 15중심, 반높이 0.0110·깊이 0.0066, 입꼬리 taper·cupid dip·smile lift 7.2mm) + 매립 크리스 0.5mm(mouth_line). lip_upper/lip_lower 파츠 제거(need_parts lips_volume).
  - 주근깨: sigma 0.85–1.90 → **0.70–1.40 px**, alpha 0.30–0.52 → **0.28–0.52**, core (202,202,178) → **(196,186,160)**; nonwhite 4,618 → 2,993 px(4영역 유지).
  - iris/freckle 텍스처 스탯: iris min 124/max 255/std 37.09; freckle regions forehead 1346 / nose 725 / cheek_left 285 / cheek_right 535.
- **검증**: 빌더 2회 GLB·build_meta·README md5 동일; measure 2회 diff 동일 S0_GATE_SUMMARY pass=30 fail=0 total=30; 스모크 2회 rc=0 CLAY P3 RENA MASTER_V3 SMOKE OK(FIXED md5 5장 일치·2렌더 md5 동일); 기준선 candidate 2c9eef7d… · metrics 34b7c1ee… · master_v1 2d71d032… · color1 a8789e9c… 불변.
- **상태**: 사용자 시각 승인 대기 (R3). R4 자동 진행 가정 없음 — 사용자/메인 판정 후 결정.


---

## R4 보정 기록 (2026-12-25, 같은 v3 계약 안 R4 — reviewer R3 5건 접근 변경 보정, iter2)

- **상태: R4 보정 빌드 완료. 프리뷰 R4 렌더 → 사용자 시각 승인 대기 (P0 완료 아님·일치 선언 아님).** 검수 문서: docs/review/pilot-12s-v1-remodel-v3-r4.md.
- **R3 스냅샷 보존**: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r3/ — compare b925b4d771dd3c9711f58f6d6d5f4f18, views front_master fbd8a61d47979cccf91897a7a8e93b91 (그 외 R3 스냅샷 무수정). R3 GLB md5 3293c22d06c2fefcfd0b1e7b2446450a는 기록으로 보존(현재 GLB는 R4 재생성).
- **R4 GLB**: md5 a4425407c13dc41246c3601cb8d80e40 · 7,106,776 B · 63,264 tris · 40,650 verts · height 1.09512 m · 17 prims / 17 materials · 4 images / 4 textures · checks 30/30. build_meta md5 a1d25add197a92cd16c914d3989087cc, README md5 473e80b69367ab675a6828ca27b16f5c. 씬 파일 무수정(GLB 경로 동일).
- **R4 스냅샷**: stage3/artifacts/pilot_12s_v1/remodel_v3/preview_r4/ — build_clay_p3_rena_master_v3_r4.py (56aec64e…), measure_clay_p3_rena_master_v3_r4.mjs (190fa01b…), build_meta_r4.json (a1d25add…), README_r4.md (473e80b6…), compare.png (ea580a24e97b7483d9645793a045468b), views/ 5 PNG.
- **R4 렌더 일치용 albedo 보정 (샘플링 2회 반복, 명시적 계약 갱신 — 침묵 아님)**:

| 항목 | S0 실측(보존) | R3 목표 | R4 최종 목표 | R4 렌더 샘플 vs 목표 |
| --- | --- | --- | --- | --- |
| p3_skin_freckled / p3_skin | #E7A882 | #FFB59A | **#FFB59A** (R3 유지) | 이마 (222,169,133) vs (231,168,130) |
| p3_knit / p3_coat | #D9A797 | #FCC2B6 | **#FCC2B6** (R3 유지) | 클리어 패치 (218,178,163) vs (217,167,151) |
| p3_hair / p3_hair_lock / p3_hair_fine | #8B3C1A | #DDA988 | **#CC8B78** | narrow 마스크: cap (158.6,80.4,53.0) · 앞락 (149.6,69.4,43.6)/(154.6,74.9,47.7) · whole (161.5,83.7,55.5) vs 마스터 같은 마스크 (156.4,78.2,43.9) · (146.4,70.8,37.3)/(153.5,77.0,42.6) · (161.3,86.8,51.8) |
| p3_lips | #BB5945 | #F8A698 | **#FFA39A** | (186,90,76) vs (189,91,72) |
| p3_eye_iris (외곽) | #72501E | #72501E | **#85803F** (올리브 그린-브라운) | — |
| p3_eye_iris_inner | #5E451D | #B87F36 | **#B87F36** (R3 유지) | — |

  - 샘플링 경위(머리): 후보1 #D18F5E → narrow cap (162.9,85.2,27.6) · 앞락 (154.5,74.3,20.2)/(159.0,79.4,25.2) · whole (165.9,88.3,35.4) (마스터 같은 마스크보다 B −15~−24, 과포화 오렌지); 후보2 #CC8B78 → 위 최종값. 입술: 후보1 #FFA38E → (186,90,60/61); 후보2 #FFA39A → (186,90,76). 각 2회에서 확정(추가 반복 없음).
  - **가정(목표 좌표)**: R3까지 쓰던 목표 (173,111,76)은 이전 라운드 기준값. R4는 마스터 candidate.png에 **동일 마스크**를 적용한 실측을 목표로 사과-대-사과 비교했다: narrow(R>90,G<0.72R,B<0.55R) cap (156.4,78.2,43.9)/앞락 (146.4,70.8,37.3)·(153.5,77.0,42.6)/whole (161.3,86.8,51.8); broad(R>110,G<0.80R,B<0.68R) whole (172.8,99.8,65.4) vs R4 (174.4,101.7,72.0). 옛 (173,111,76)은 broad whole과 가까웠던 R3 기준값으로 기록만 남긴다.
  - **가정(ROI)**: R4 앞락이 R3 상의 ROI(720..820,1250..1350)를 지나가 상의가 아니게 되어 상의는 클리어 패치 (640..760,1350..1450) 중앙값으로 샘플했다(상의 알베도는 R3 유지). 피부·입술 ROI는 R3와 동일.
  - measure 갱신: EXPECT_HEX(hair #CC8B78, lips #FFA39A, eye_iris #85803F; skin/top/iris_inner 유지), 헤더·출력 주석·S0.render_match에 사유·S0 실측 보존 명시(iris outer_hex_s0 #72501E). 게이트 이름·임계값·나머지 슬롯 불변. 씬 GRADE/LIGHT/clay 무수정.
- **R4 계약 내 접근 변경(기하·텍스처; 슬롯 17·텍스처 4 유지)**:
  - 얼굴: EYE_Z 0.111→0.089·RZ(eye_line/faceH 0.5710→0.5583 = S0 0.558), NOSE_Z −0.302→−0.313·RZ(nose_len/faceH 0.2171→0.2085, S0 대역 0.2318±0.05 이내), LIP_Z −0.520→−0.511·RZ(lips_y 0.2245→0.203, 0.211±0.03 이내). head_wide(h): h<−0.78에서 초타원(p=2.6)으로 하부 단면 전환(둥근 턱끝·V 인상 해소). head_taper: cheek +0.027·jaw +0.010 밴드 + 2단 cut(0.42@−0.86~−0.94, 0.16@−0.93~−1.0). face_relief: 볼 애플 0.0062·광대 0.0058·하부 볼 0.0050·볼 옆 함몰 0.0028·턱 0.0040·턱끝 0.0052·입가 0.0018·인중 0.0010 분리 레이어. head mesh 128×72→128×80. nose_sculpt: 연속 브리지(0.0050+0.0110u)·팁 볼(0.0126, dx 0.0150)·콧방울(0.0112)·콧구멍(0.0046)·콧방울 주름(0.0040)·콜루멜라(0.0028) — builder 중앙 돌출 0.0298 m(≤0.030)·max_step 0.00336·연속 true. measure: faceW/faceH 0.7866, chin_lower/faceW 0.2165, jaw30 0.3054, forehead 0.5187.
  - 머리: 락 18 → **20** (ring layer1 8 r0 0.034–0.037·end 0.46–0.48 / mid layer2 6 r0 0.027–0.028·end 0.50 / face-frame 6=3/측 r0 0.029–0.032·end 0.50, chunky tips). 정수리·캡: 볼륨 0.0048→0.0054·커버 0.0028→0.0032·기저 0.0076→0.0080. **iter2**: 앞락 아래 웨이포인트를 앞으로 이동(face1 (0.146,−0.122,0.390)/(0.140,−0.148,0.285), face2 (0.072,−0.110,0.468)/(0.076,−0.142,0.420)/(0.082,−0.150,0.365), face3 (0.146,−0.124,0.385)/(0.142,−0.140,0.310)) — iter1에서 앞락 2가닥이 상의 앞면을 뚫고 나와 갈색 삼각형으로 보이던 것 제거. hair_taper 0.5177→0.596(밴드 0.50–0.70), hair_len 2.2093→2.2154.
  - 목·어깨: 목 lathe 유지(하부 0.112@0.418), 크루넥 torus 0.090/0.014 → **0.094/0.0175** @ z 0.4715(top 0.4885→**0.4890**, +0.5 mm), 소매 캡 z 0.478→**0.486** 상향. **iter1의 별도 trapezius(승모근) skin lathe는 프리뷰에서 크루넥 앞으로 피부 렌즈처럼 삐져나와 iter2에서 제거**. **게이트 충돌**: neck_len/faceH = (0.647−0.489)/0.3912 = **0.4039** (S0 하한 0.400 → 칼라 top 최대 0.4905, 여유 1.5 mm); 게이트 완화 없음, 추가 상향 불가.
  - 입술: **iter2** 두 롤 연결 — 윗입술이 아랫입술보다 0.8 mm 앞(overhang → 경계 음영), z 방향 약 6 mm 겹침(전폭), 아랫입술 더 두껍게(0.0108/0.0080 vs 윗 0.0088/0.0076), 입꼬리 lift 7.5 mm, 입꼬리 접합 롤 0.0060→0.0046 m·입술 앞면 뒤로 매립. iter1은 두 롤 사이 피부 틈(~2 mm)·구슬 입꼬리가 보여 수정. lips_w 0.4019→0.4147, lips_y 0.2274→0.203, lips h 0.033.
  - 홍채: 외곽 **#85803F**(R4 올리브 그린-브라운), 내부 #B87F36 유지; 스택 재축소 — rim 0.0212/0.0032/0.0217, outer 0.0190/0.0034/0.0211, inner 0.0124/0.0026/0.0128, pupil 0.0070, highlight 0.0018; sclera 0.0206(약간 높게). 홍채 중심 이동 없음(IPD/faceW 0.5001). irisDia/IPD **0.2732**(S0 밴드 0.270–0.320 하단 근접), pupil/iris 0.1101. iris 텍스처 R4 그라디언트: 밝은 중심(내부 amber) → 밝음~짙은 올리브 외곽 + 섬유 + 얇은 어두운 림버스 링(std 36.763, min 124/max 255).
  - 주근깨: sigma 0.70–1.40 유지, alpha 0.30–0.56, core (186,168,138); nonwhite 3,404 px(forehead 1522/nose 833/cheek_left 320/cheek_right 608).
- **검증**: 빌더 2회 GLB a4425407…·build_meta a1d25add…·README 473e80b6… md5 동일; measure 2회 diff 동일 S0_GATE_SUMMARY pass=30 fail=0 total=30; 스모크(FIXED 5장 고정) 2회 rc=0 CLAY P3 RENA MASTER_V3 SMOKE OK, 2렌더 md5 동일·FIXED 일치(front 1cc759c4…/34 cf98c126…/side 342c9014…/frontLower 2788d1a3…/portrait 60fe6838…), texture_bytes 51,352,912 ≤ 134,217,728; 기준선 candidate 2c9eef7d… · metrics 34b7c1ee… · master_v1 2d71d032… · color1 a8789e9c… 불변; 렌더 전후 GLB md5 불변.
- **상태**: 사용자 시각 승인 대기 (R4). R5 자동 진행 가정 없음 — 사용자/메인 판정 후 결정.

---

## R5 중단 기록 (2026-12-25)

- R5는 투입 직후 사용자 중단 지시로 취소됨(미완료). 빌드·measure·문서 산출물 변경 없음.
- 본 커밋은 R4 검증 상태(설계·검수 R1~R4, v3 에셋·씬·스모크·빌더·measure)까지만 포함한다.
