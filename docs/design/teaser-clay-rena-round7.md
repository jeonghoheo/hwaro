# 티저 클레이 캐릭터 7차 — 레나 클레이 흉상 POC 7차 (2026-12-17)

- 상태: **7차 v5 구현·스모크·Baseline 통과 — 사용자 시각 승인 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4` (브랜치 `feat/teaser-clay-round4`, 기준 `main` `1852c73`; 4·5·6차 미커밋 위에 7차 반영 — 4·5·6차는 7차로 대체)
- 관련: [6차 설계](teaser-clay-rena-round6.md), [6차 검수](../review/teaser-clay-rena-round6-2026-12-17.md), [7차 검수](../review/teaser-clay-rena-round7-2026-12-17.md), [머리 조사](../research/clay-hair-ear-nose-refs-2026-12-17.md), [귀·코 조사](../research/clay-ear-nose-refs-2026-12-17.md), `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 사용자 피드백 (헥스 주석 `1797521724431-792dd398e3466a1c32c9490355e30308`, 2026-12-17)

- 확인: `contact-sheet.webp`와 `frames/frame-01..10.png`를 메인이 직접 열어 마크·화면 확인. OpenCode Dev 화면에 실제 레나 사진 7장이 차례로 크게 표시되고, 빨간 원으로 레나의 얼굴·머리(사진 1·3·4·7·9·10)가 표시됨.
- 원문(주요): #1 "네가 만든 거 있잖아. 그냥 여기 레나가 있거든 레나. 레나 얼굴 보이지? 머리카락이랑 어떤 느낌이야? 이거 보고 네가 진짜 사진 볼 보고 네가 만든 거랑 계속 비교해서 이렇게 사진과 같이 될 때까지 수정해서 계속 똑같이 만드라고." #2~#10 "여기들 레나 보이지? … 네가 계속 비교해서 똑같이 될 때까지 만들어 … 네가 지금 만든 건 레나 느낌이 안 나 … 계속 비교 분석 해가지고 될 때까지 수정해 그리고 만들어 똑같이."
- 지시: "@orchestrate 계속 똑같이 될때까지 니가 비교하면서 만들어 알아서."
- 판정: 4·5·6차의 기하·재질 보강에도 **6차 v2 렌더가 레나의 인물 느낌과 맞지 않는다**는 사용자 반려. 7차는 머리·귀·코 단품 수리가 아니라 **실사 7장 + 헥스 프레임을 기준으로 얼굴 비율·이목구비·표정·헤어 실루엣·색을 전면 재대조**하고, worker 5패스(v1~v5)마다 메인이 실사 사진과 나란히 비교해 보정했다.

## 2. 실제 레나 사진 분석 vs 6차 v2 → 7차 v5 결과 (메인 직접 열람, 저장소 미복사)

참조 경로(열람 전용): `~/.local/share/opencode/files/references/hwaro-teaser/private/couple-photos-2026-12-15/private_couple_01..07.jpg` (7장, 저장소 복사 0). 분석용 크롭·비교 합성은 저장소 밖 임시 폴더(`.../T/opencode/r7ref/`, `r7_cmp_p0*_v*.png`)에만 생성했고 worker에는 사진을 열람시키지 않고 메인이 수치·방향을 지시했다.

| 항목 | 실제 레나 (사진 01·03·04·05·06·07) | 6차 v2 | 7차 v5 |
| --- | --- | --- | --- |
| 인상·비율 | 20대 성인 여성, 세로로 긴 타원형 얼굴, 풍성한 볼·부드러운 턱, 자연스러운 중안부 | 가로:세로 ≈ 1:1의 넓은 원형·치비 비율 | 좁고 긴 성인 타원(HEAD_RX 0.195·RZ 0.315·RZ_BOT 0.68·얼굴 폭 ~0.39·턱 z≈0.654), lower taper 14%·볼 +0.020, 눈구멍·광대·입옆·눈썹 위 부드러운 relief |
| 피부 | 밝은 흰 바탕에 핑크빛, 코·볼·이마에 주근깨, 자연 홍조 | 균일한 살구빛 매트, 주근깨 없음 | `clay_skin` **#F7E1DB**, 단일 병합 `freckles` 60개(`clay_freckle` **#E8C1B0**, 코허리 14·볼 24·이마 10·관자 6·턱 6, 납작 flush) |
| 머리색 | 구릿빛/적갈색(햇빛 밝은 구리·황금빛, 그늘 따뜻한 적갈색) | #88250C 부근의 어둡고 진한 빨강 | `clay_hair_copper` **#DE9A6E**·`clay_hair_deep` **#B06E4B** (차분한 구리·따뜻한 갈색) |
| 머리모양 | 가운데 가르마, 앞머리 없음, 정수리는 두상에 밀착, 가슴 앞까지 길게 내려오는 느슨한 웨이브 | 측면 가르마(−0.04), 솟은 양파형 돔, 어깨에서 끝남 | **중앙 가르마 x=0**, 캡 1.050배·120 az×36 ring·홈 −0.0030/폭 0.010, 헤어라인 55.5/83/89/131°, crown **17개**(r01..r06/l01..r06/b01..b04/c01, 3로브·radial 14·n 22·폭 0.058~0.076·lift 0.0012/0.0030~0.0048·극점 겹침 −0.050), long 16(radial 12·z_end 0.44~0.53)·mid 8(radial 10·n 20)·inner 5·side 4·**가슴 앞 4층 8가닥 hair_front_00..07**(end_w 0.27~0.31, z_end 0.47~0.555)·rib 16+fine rib 8·fly 4 = **머리 87파트**, 헤어라인 가장자리 가닥(hair_edge) 삭제 |
| 눈 | 중간 크기 아몬드형, 위 눈꺼풀이 덮인 깊은 눈, 회녹색·헤이즐, 자연 속눈썹 | 얼굴에 튀어나온 큰 초록 구슬눈·두꺼운 검은 테두리 | 중심 ±0.082·EYE_Z 0.878·틸트 0°·embed 0.0012, sclera **#F5EADF** 0.0375×0.0100×0.0265, iris_rim **#5C5742**, iris **#9A9470** 0.0182×0.0032×0.0178, pupil 0.0072×0.0020×0.0078, `upper_lid_r/l`(홍채 상단 14~18%)·`lower_lid_r/l`(하단 12~14%)·upper_lash r 0.0022→0.0014 |
| 눈썹 | 밝은 적갈색, 부드럽고 자연스러운 아치, 길게 이어짐 | 짙은 갈색의 짧은 막대 | `clay_brow_mouth` **#A76B53**, r 0.0058→0.0032, x ±(0.034+0.104u), EYE_Z+0.035+0.0070·sin^1.1 아치 |
| 코 | 뚜렷한 콧대·둥근 코끝·콧방울, 얼굴 폭의 ~1/5 | 콧대 거의 없는 작은 고양이 코 | 5파트: bridge 14링 z 0.819→0.898·w 0.0080→0.0220·p 0.0030→0.0260·d 0.0050→0.0130, tip 0.0290×0.0235×0.0200·y−0.0200·rot −4°, wings r 0.0100→0.0078·바깥 ±0.035, columella 0.0115×0.0100×0.0065 |
| 입·표정 | 넓고 도톰한 자연 로즈빛 입술, 입꼬리 올라간 따뜻한 미소 | 작고 어두운 무표정 | **다문 미소**(치아·입안 없음), `clay_lips` **#F5C2BB**, LIP_HALF ±0.0735·LOWER ±0.0715·MOUTH ±0.064, 입꼬리 +0.0128, lip_upper 0.0070×0.0094·lip_lower 0.0104×0.0119, mouth_line **#A76B53** r 0.0004 |
| 귀·귀걸이 | 작은 실버/골드 스터드·링, 큰 진주 드롭 아님 | 큰 흰 진주 구슬 2개 | 귀 7파트/쪽(좁아진 머리에 맞춰 −0.034 이동, concha `clay_blush` #EBC3BB), `pearl_r/l` 작은 스터드 **r 0.0048**·center ±0.1985/−0.012/**0.800** |
| 목·옷 | 사진 1 초록 가디건, 그 외 흰 드레스·분홍 셔츠 등 | 민트 코트+크림 카울, 가는 긴 목 | **민트 코트·크림 카울·소매·단추 유지**, 목 반지름 +22%(0.1123/0.1062/0.1037/0.1086), clay/LIGHT/SHOT/카메라 불변 |

## 3. 7차 v5 최종 계약·재질

- **재질 15슬롯·prims 15·pbr_prims 8·임베드 PNG 2(1024² normalTexture 전용)**: `clay_skin` #F7E1DB, `clay_blush` #EBC3BB(concha 전용), `clay_brow_mouth` #A76B53(눈썹·입 선·lash), `clay_lips` #F5C2BB, `clay_hair_copper` #DE9A6E, `clay_hair_deep` #B06E4B, `clay_coat_mint` #9CBFAD, `clay_knit_cream` #F1E4CB, `clay_pearl` #FFF7E8, `clay_button` #C9B38F, `clay_sclera` #F5EADF, `clay_iris_rim` #5C5742, `clay_iris_hazel` #9A9470, `clay_pupil` #2B211C, **`clay_freckle` #E8C1B0**(노멀맵 없음 → pbr_prims 8 유지). 팔레트 15색.
- **파트 138개** = 머리 87(cap 1 + crown 17 + long 16 + mid 8 + inner 5 + side 4 + front 8 + rib 16 + fine rib 8 + fly 4) + 몸·얼굴·귀·코·주근깨 51(코트 3·목 1·카울/스카프 3·단추 2·head·귀 12·pearl 2·코 5·눈 파트 7×2·눈썹 2·입 3·freckles 1). `hair_edge_*` 4개는 v5에서 삭제(이마 위 어두운 선 원인 제거), 옛 헤어/귀/치아/입안 부품 잔재 0.
- `required_part_groups` 갱신: copper_hair 대표 15이름(hair_cap, hair_crown_r01/l01/b01, hair_long_00/15, hair_mid_00/07, hair_inner_01, hair_side_r01/l02, hair_front_00/07, hair_rib_00/15, hair_rib_fine_00/07, hair_fly_00), ears 12이름(ear_base/helix/antihelix/concha/tragus/lobe ×r/l), nose 5이름, pearl_earrings, eyes/lids, lips/mouth_line, freckles 등. `clay_hair_deep` 6파트(hair_cap + hair_inner_01..05) 검사, `OLD_HAIR_NAMES`·`stale_ear`(ear_r/ear_l)·headband_absent·eye_layer_materials_ok 유지.
- 계약 검사 25 키 유지(`material_slots_8_15`로 슬롯 범위 갱신), triangle budget ≤78,000, height 1.10~1.36, bbox·노멀맵 통계·임베드 PNG 2장·단일 버퍼 등 기존 검사 유지. `stage3/smoke_teaser_clay_rena.sh`는 `GLTF_PBR ... prims=15 pbr_prims=8` 패턴 1줄과 ok 메시지 `pbr_prims=8` 1줄만 변경. scene `stage3/scenes/teaser_clay_rena_scene.js`는 헤더 주석만 round 7 v5, clay/LIGHT/SHOT/카메라/AA/outline 불변.

## 4. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 614,935 B, md5 `5c1b63a7c13599a92fdabdfbc324aa81`)
- 달라진 점 3줄:
  1. 얼굴을 좁고 긴 성인 타원형(HEAD_RX 0.195·HEAD_RZ 0.315·HEAD_RZ_BOT 0.68, 눈구멍·광대·입옆·눈썹 위 relief)으로 재구성하고, 밝은 핑크 피부(#F7E1DB)·덮인 회헤이즐 눈(#9A9470/#5C5742, 위·아래 눈꺼풀)·풍성한 아치 눈썹(#A76B53)·뚜렷한 중간 코·밝은 로즈 다문 미소(#F5C2BB)·은은한 주근깨 60개(#E8C1B0)로 레나의 성인 얼굴 특징에 맞춤.
  2. 머리를 중앙 가르마(x=0)·차분한 구리색(#DE9A6E/#B06E4B)으로 재구축해 정수리 crown 17개·긴 락 16개·중간 락 8개·안쪽 5개·앞옆 4개·가슴 앞 4층 가닥 8개·표면 리브 16+가는 리브 8·잔머리 4개(머리 87파트)로 가슴까지 내려오는 느슨한 웨이브와 매끈한 단일 돔 정수리·가르마 홈을 만듦.
  3. 큰 흰 진주 드롭을 작은 스터드(r 0.0048)로 줄이고 목을 두툼하게(+22%) 했으며, 15번째 재질 `clay_freckle`을 추가(materials/prims 15·pbr_prims 8)하고 코트·카울·소매·단추·clay/LIGHT/SHOT/카메라는 유지함.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다. 7차는 6차 반려 후 첫 응답 대기 상태이며, 같은 결과 2회 연속 반려 시 3차 수정 전 방향 전환을 사용자에게 1회 묻는다.

## 5. 계약·검증 실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK` (`stage3/run/clay_r7_smoke_final.log`; 메인 최종 주석 수정 후 재실행)
  - Blender 빌드 2회 md5 동일 `e33d491621160224187270d2cb42e4b2`, bytes 7,589,680, verts 56,731·tris 74,748·materials 15·images/textures 2/2·height(glTF Y) 1.2234, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `5c1b63a7c13599a92fdabdfbc324aa81`, `DIMS OK` 1920×1080, render_ms 190/177(최종 run; 회차 변동), encode_ms 167, texture_bytes 27,773,608, anim.mp4 51,679 B·md5 `50dd74289c990eca7257eb2c98b50f33`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=15 pbr_prims=8`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (기존 4씬 동일, 메인 재실행)
- 산출물: `rena_clay.glb` 7,589,680 B·md5 `e33d491621160224187270d2cb42e4b2`; `build_meta.json` 68,865 B·md5 `a3c2e6de04d5cb5d6127aa0f2cf4afc7`·scale "bust height 1.223 units"; `README.md` 18,372 B·md5 `0fee822815cc7e0214571ef1fc5f4c9a`; PNG 614,935 B·md5 `5c1b63a7c13599a92fdabdfbc324aa81`; anim.mp4 51,679 B·md5 `50dd7428…`
- 파트 138(머리 87·기타 51), 팔레트 15색, bbox Blender min (−0.371, −0.30514, 0)·max (0.371, 0.33323, 1.22344), glTF Y 0..1.22344. `clay_hair_deep` 재질 6파트 = hair_cap + hair_inner_01..05. `hair_rib_*` 24파트 = rib 16 + fine 8.
- 엔진 `stage3/src/**`·baseline·기존 자산 수정 0, 레퍼런스 사진 저장소 복사 0, `git diff --check` clean. scene diff는 헤더 주석만, smoke diff는 prims 패턴 1줄+ok 메시지 1줄, builder 상단 주석의 crown 수(17개) 갱신.
- reviewer 정적 검수: [7차 검수](../review/teaser-clay-rena-round7-2026-12-17.md) §5 참조.

## 6. 패스 기록 (worker 구현 → 메인 실사 대조)

- **v1**: 15슬롯(`clay_freckle` 도입)·성인 타원 얼굴(HEAD_RX 0.243·RZ 0.296)·덮인 눈(±0.098·upper_lid)·중간 코 5파트·열린 미소(teeth_upper 8개·mouth_inner)·주근깨 36·머리 70파트(중앙 가르마·crown 8·front 4)·작은 스터드 r 0.0048. 121파트·tris 75,580·height 1.20394·GLB 7,556,044 B md5 `b59fcfcba69ab9dbd108ab5abade0df4`·PNG md5 `3a7f47dc4c6f0e5116fba46a5a234ee7`. 메인 대조: 윗니 구슬 미소 부자연·얼굴 넓고 짧음·눈 크고 돌출·진한 초록·콧대 선·주근깨 클러스터·정수리 구멍·성긴 앞 튜브·진한 적갈색 → v2 지시.
- **v2**: 다문 미소(teeth 삭제, 입꼬리 +0.013, lips #EDADA6)·HEAD_RX 0.228·RZ 0.300·RZ_BOT 0.63·LIP_Z 0.763·NOSE_Z 0.822·목 +8%·눈 ±0.095·sclera 0.031×0.0085×0.0190· iris #7F7A5A·눈썹 0.0026→0.0016·코 브리지/tip/wings 확대·주근깨 60 #E3BAA7·머리 #E9A87A/#B4704D·crown 12·long radial14·z_end 0.43~0.51·front 6·rib 16·edge 4·fly 4. 125파트(머리 76)·tris 74,296·verts 55,020·height 1.20835·GLB 7,532,216 B md5 `7fd52451db1a4a238a3ed0b55f81fa07`·PNG md5 `ef52ad3d3e4db57d3784ca6bddb4d41f`. 메인 대조: 다문 미소·밝은 구리·주근깨 개선, 그러나 얼굴 가로:세로 ≈1:1·눈 졸린 실눈·눈썹 얇은 선·코 혹 덩어리·입술 립스틱·정수리 M자/쐐기 틈·앞가닥 성김 → v3 지시.
- **v3**: HEAD_RX 0.195·RY 0.270·RZ 0.315·RZ_BOT 0.68·cheek +0.015·EYE_Z 0.878·NOSE_Z 0.816·LIP_Z 0.750·눈구멍/광대 relief·눈 ±0.082·sclera 0.036×0.0100×0.0255·iris #8C8763·눈썹 0.0050→0.0026·코 w 0.008→0.021·p 0.023·tip 0.0265×0.0215×0.0185·wings ±0.031·입 ±0.068 #F0B7B0·목 +12~15%·머리 #E8A97D/#BE7A55·caps 1.050·crown 12(r01..r04/l01..l04/b01..b04)·long radial12·front 6·edge 4·관자 83°/옆 89°. 125파트(머리 76)·tris 68,300·verts 51,810·height 1.22351·GLB 7,390,692 B md5 `a95fd441f77ec88e3f36b85270fbc98a`·PNG md5 `1d44ef32f32fad59075efbac6d9917e6`. 메인 대조: 비율·정수리 진전, 그러나 눈 어두운 올리브 구슬·얇은 눈썹·작은 코 혹·진한 립스틱/검은 선·뾰족한 아래턱·정수리 사각 아티팩트/쐐기 틈·굵은 앞 튜브 → v4 지시.
- **v4**: lower taper 0.14·cheek +0.020·relief 강화·iris #9A9470/#5C5742·sclera #F5EADF·sclera 0.0375×0.0100×0.0265·lower_lid 추가·위 덮개 18~22%·눈썹 0.0058→0.0032 #A76B53·코 w 0.022·p 0.026·d 0.013·tip 0.0290×0.0235×0.0200·wings 0.0100→0.0078·±0.035·입술 #F5C2BB·±0.072/0.070/0.063·+0.011·mouth_line 0.0004·머리 #DE9A6E/#B06E4B·crown 14(r05/l05 브리징)·front 8·fine rib 8·hair_edge 4. 139파트(머리 88)·tris 73,668·verts 56,138·height 1.2241·GLB 7,561,396 B md5 `7646390f864a87ad6e8168c23b4173a4`·PNG md5 `9908ef833182a04889a81c24b2bf7ad1`. 메인 대조: 얼굴·눈·입·머리 큰 진전, 다만 이마 위 어두운 선 2개(hair_edge)·정수리 V 홈/쐐기 틈/미세 주름·처진 아래덮개·미소 조금 더 따뜻하게 → v5 지시.
- **v5(최종)**: `hair_edge_*` 4개 삭제, 브리징 crown c01(폭 0.076·가르마 덮음)·r06/l06(우측 쐐기 틈 덮음)·극점 겹침 −0.050·taper 0.60~0.90(끝 0.46/0.42·groove 0.18) → crown 17, upper_lid z 0.0180(홍채 상단 14~18%)·틸트 0°·lower_lid 0.0365×0.0036×0.0060·중심 −0.0158, LIP_HALF 0.0735·LOWER 0.0715·MOUTH 0.064·SMILE_LIFT +0.0128. 최종 138파트(머리 87)·verts 56,731·tris 74,748·height 1.22344·GLB 7,589,680 B md5 `e33d491621160224187270d2cb42e4b2`·PNG md5 `5c1b63a7c13599a92fdabdfbc324aa81`. 메인 최종 대조: 이마 어두운 선 0, 정수리 V 홈/쐐기 틈/꼭대기 노치 제거, 눈이 더 열리고 아래 눈가 매끈, 미소 약간 더 넓고 따뜻함. 스모크·Baseline·reviewer(§5) 통과.

## 7. 변경 파일

- 수정(7차): `stage3/tools/blender/build_clay_rena.py`(v1~v5 전면 재설계·15재질·계약 검사·메타/README 생성), `stage3/scenes/teaser_clay_rena_scene.js`(헤더 주석만 round 7 v5), `stage3/smoke_teaser_clay_rena.sh`(prims=15 pbr_prims=8 패턴·ok 메시지), `stage3/assets/teaser/clay/{README.md,build_meta.json,rena_clay.glb}`(재생성), `docs/design/teaser-clay-rena-round6.md`(7차 대체 안내 1줄).
- 신규(7차): `docs/design/teaser-clay-rena-round7.md`, `docs/review/teaser-clay-rena-round7-2026-12-17.md`.
- 이전 라운드 미커밋 동반(4·5·6차): `docs/design/teaser-clay-round3.md`·`round4`·`round5`·`round6` 대체 안내, `docs/research/clay-hair-ear-nose-refs-2026-12-17.md`·`clay-ear-nose-refs-2026-12-17.md`, `docs/review/teaser-clay-round4..6-2026-12-17.md`.
- 산출물·로그(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`, `stage3/run/clay_r7_v1..v5_smoke.log`, `stage3/run/clay_r7_smoke_main.log`, `stage3/run/clay_r7_smoke_final.log`.
- 미변경: `stage3/src/**`, baseline, 기존 자산, 정호/다른 씬, 참조 사진(저장소 밖).

## 8. 남은 한계 (정직한 판정)

- 7차 v5는 6차 v2의 치비·어두운 빨간 돔·작은 고양이 코·작은 입에서 벗어나 **밝은 핑크 피부·주근깨·좁고 긴 성인 타원·밝은 회헤이즐 눈·자연 아치 눈썹·뚜렷한 중간 코·밝은 로즈 다문 미소·가운데 가르마·차분한 구리색 가슴까지 내려오는 웨이브·작은 스터드**를 갖춘 클레이 POC로 개선됐다.
- 다만 전체적으로 여전히 **스타일화된 클레이 인형**이며 사진과 1:1 동일한 초상은 아니다: 눈은 여전히 비교적 또렷한 아몬드 클레이 눈, 코끝·콧방울은 단순화된 볼륨, 머리카락은 가는 실 시뮬레이션 없이 87개 analytic 락/리브로 근사, 미소는 다문 형태이며 사진의 활짝 웃는 표정·치아·미세한 피부 음영은 재현하지 않았다. 실사 판정은 사용자 시각 승인 대기.