> 2026-12-17: 이 문서는 6차 POC 기록이며 최신 상태는 `docs/design/teaser-clay-rena-round7.md`를 본다. 6차는 사용자 헥스 주석 피드백("레나 느낌이 안 나")으로 7차에 대체됐다.
# 티저 클레이 캐릭터 6차 — 레나 클레이 흉상 POC 6차 (2026-12-17)

- 상태: **6차 v2 구현·스모크·Baseline 통과 — 사용자 시각 승인 대기.**
- 작업 트리: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4` (브랜치 `feat/teaser-clay-round4`, 기준 `main` `1852c73`; 4·5차 미커밋 변경 위에 6차 반영 — 4·5차는 6차로 대체)
- 관련: [5차 설계](teaser-clay-rena-round5.md), [5차 검수](../review/teaser-clay-rena-round5-2026-12-17.md), [6차 검수](../review/teaser-clay-rena-round6-2026-12-17.md), 조사 [머리](../research/clay-hair-ear-nose-refs-2026-12-17.md)·[귀·코](../research/clay-ear-nose-refs-2026-12-17.md), `stage3/tools/blender/build_clay_rena.py`, `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`

## 1. 사용자 피드백 (헥스 주석 `1797518360699-16b03f3134a78f1e78d0d5e148c3fbbc`, 2026-12-17)

- 원문 #1(머리, contact-sheet·frame-01): "여기 보면 아직도 머리카락 부분이 좀 이상해. 여기 뭐 머리카락이 뭐 나뉘는 거 하나도 없고 그냥 이게 다 뭉탱이가 되어 있는 것 같고. 차라리 아 다른 사람들은 어떻게 이 머리카락을 표현하는지 좀 보고 스케치들이나 뭐 그런 거 있으면 참고도 해보고 해서."
- 원문 #2(귀·코, frame-02): "했으면 좋겠고 여기 귀 부분 봐봐 귀도 뭐 이거 귀 같지도 않고 그냥 뭐 뭐 흙 같은 그냥 하나 붙여놓은 것 같아 코도 막 그 모양이 이렇게 내린 데잖아 이런식 다른 사람들 거를 한번 참조를 해봐 어떻게 하는지 잘 모르겠으면 그리고 나중에 우리가 나중에 뭐 만들 때도 그런 거 다 참고했을 겠지."
- 요청: "@orchestrate ... 병렬로 계획해서 실행해줘."
- 판정: 5차 v4의 얼굴·피부·눈·눈썹·입술·목·옷은 유지하고 **머리·귀·코만 재설계**한다. 5차의 머리는 닫힌 돔 캡 1개 + 70% 겹치는 락 + 반쯤 묻힌 가닥이라 한 덩어리(뭉탱이)로, 귀는 매끈한 타원체 1개 + 분홍 속귀 점이라 흙 덩어리로, 코는 가느다란 막대 콧대 + 아래 매달린 구슬 코끝이라 처진 막대로 읽혔다.

## 2. 병렬 조사·진단 (2026-12-17)

| # | 담당 | 산출물 | 핵심 내용 |
| --- | --- | --- | --- |
| 1 | researcher(머리) | `docs/research/clay-hair-ear-nose-refs-2026-12-17.md` (14,416 B) | 원문 대조 12건: Dan Eder 80.lv(2020-09-11) chunk blockout→DE_HairTubes, Pablander(2023-12-19) chunks→Blocking→중앙 crevice 홈, ItsPaulTodd(2024-01-12) 커브 Alt+S·Ctrl+T·taper, Clay Bum(2022-11-02) 폴리머 클레이 캡+가닥+TLS, Ali Jalali(2026-12-16) flyaways 마감, Ana Carolina Art(2021-12-25) 레이어 변주, hart(2022-05-02) 가르마·헤어라인 변주, Blender Manual Curve Geometry(확인 2026-12-17). 미확인은 문서 §2·§5에 분리. 기법 T1~T10 → 빌더 액션 |
| 2 | researcher(귀·코) | `docs/research/clay-ear-nose-refs-2026-12-17.md` (17,411 B) | 귀: AnimSchool(2025-01-17) 블록아웃→두께→접힘, Sculpt Art School(2026-10-09) helix·antihelix·tragus·lobe 목록, 80.lv(2025-09-16) 스타일화 귀, Sketchfab Ear topology(게시일 미확인). 코: 80.lv(2025-09-02) 큐빅→주요 면 평면화, AnimSchool topology(2024-04-27), Proko(2012-09-26, 스니펫 근거). 기법·미확인 분리 |
| 3 | explore(진단, 읽기 전용) | 반환(파일 없음) | 머리=닫힌 돔 캡 1개 + 14락 70% 겹침 + 정수리 fade·가르마 홈 0.005 + 반쯤 묻힌 가닥, 귀=매끈 타원체 1개(해부 0)+분홍 점, 코=가는 막대+구슬+묻힌 날개. `character-anatomy-spec.md:35-44` 위반 지적, 로컬 참조·계약 위험 정리 |

적용 원칙: ① 매끄러운 캡은 어두운 속층으로 낮추고 그 위에 클럼프 위계(정수리→긴 락→중간 락→표면 리브/가닥→잔머리) ② 클럼프 단면에 2~3로브 홈(crevice)과 별도 리브 ③ 가르마 기준 좌우 스트림 분리 ④ 귀는 helix rim·antihelix·concha·tragus·lobe 해부 ⑤ 코는 미간→코끝 쐐기 콧대 + 위로 선 코끝 + 괄호 콧방울 + 밑면.

## 3. 6차 최종 반영 (v2)

| 항목 | 5차 v4 | 6차 v2 최종 |
| --- | --- | --- |
| 재질·계약 | 13슬롯·prims 13·pbr_prims 7 | **14슬롯·prims 14·pbr_prims 8** — 14번째 `clay_hair_deep` **#A95534**(짙은 구릿빛 갈색, roughness 0.88, `fiber_normal`). 팔레트 14색. `hair_cap` + `hair_inner_01..05` 6파트가 사용. MIN/MAX 8..14 통과, 임베드 PNG 2/해제 textures 2 유지, checks 25 키 유지 |
| 얼굴·목·옷·엔진 | 5차 v4 | **변경 없음** — clay_skin #F8E4D8, clay_blush #ECC8BE(귀 concha 전용), clay_brow_mouth #98604C, clay_lips #E8AEA2, iris_rim #4E5638/iris_hazel #8C9A6A, HEAD_C=(0,0,0.868)·RX/RY/RZ 0.255/0.264/0.290·RZ_BOT 0.60, 눈 0.882·코 0.826·입 0.770·귀 0.850, 뜬 눈·아치 눈썹·대칭 로즈 입술·코트/카울/소매/단추. clay/LIGHT/SHOT/카메라 불변(scene 헤더 주석만 round 6 v2) |
| 머리 | 42파트(닫힌 캡+겹친 락+묻힌 가닥) | **66파트(4층 위계 + 어두운 속층)** — cap 1 + crown 8 + long 16 + mid 8 + inner 5 + side 4 + rib 16 + edge 4 + fly 4 |
| 귀 | 타원체 1 + 속귀 점 + 진주 1 = 3파트/쪽 | **해부 구조 7파트/쪽**(base·helix·antihelix·concha·tragus·lobe + pearl) |
| 코 | 납작 콧대 + 코끝 + 콧방울 2 = 4파트 | **5파트**(쐐기 loft 콧대·−8° 코끝·콧방울 2·밑면 columella), 분홍점 없음 |

### 3-A. 머리 66파트 (`clay_hair_copper` #D97C4B, cap·inner 5는 `clay_hair_deep` #A95534)

1. **`hair_cap` 1(clay_hair_deep)**: 변형 두피 1.075배, 112 az×32 ring, 클럼프·가르마 변위 없는 매끈 베이스, 헤어라인 PCHIP 앞 52°/관자 76°/옆 84°/뒤 126°, 경계 −0.004. 겉 클럼프·락 사이 틈과 가르마로 드러나 깊이·분리감을 만든다.
2. **정수리 클럼프 8개**: `hair_crown_r01..r03`(가르마 x≈−0.04→오른쪽 이마/관자/측면) + `hair_crown_l01..l03`(가르마 평면 기준 거울) + `hair_crown_b01..b02`(정수리→뒤통수). 3로브 단면 groove 0.22, radial 20, n=25, 캡 표면 스냅 Catmull 경로, width_r 0.058~0.064, thick_r 0.021~0.024, 뿌리 lift 0.004~0.005·끝 lift 0.002, **t=0.55부터 taper(끝 width 0.32/thick 0.27)**, 끝점 헤어라인 안쪽으로 당김·**t=0.82부터 팁 0.009 캡 아래 매몰**, 앞 클럼프 r01/l01 뿌리 사이 가르마 틈 실측 ~0.0095~0.0132(r02/l02 ~0.0132·r03/l03 ~0.0121)로 어두운 캡 노출.
3. **바깥 긴 락 16개 `hair_long_00..15`**: 3로브 **groove 0.26~0.32**, radial 16, n=28. phi 14/24/34/44/54/64/74/86°와 거울 94/106/116/126/136/146/156/166°, z_top 1.05~1.10, z_end 0.44~0.60, width_r 0.038~0.046, thick_r 0.026~0.032, **인접 ±0.006 레이어 오프셋**, 접선 웨이브 amp 0.024~0.034·cycles 1.6~2.2 + radial S-웨이브 0.010~0.016·cycles2 1.2~1.8, swirl ±8~14°.
4. **중간 레이어 락 8개 `hair_mid_00..07`**: 2로브 **groove 0.21**, radial 12, n=24. 반 간격 phi 19/39/59/80°와 거울 100/121/141/161°, z_top 0.98~1.06(캡 안쪽 뿌리 root_tuck 0.028), z_end 0.52~0.62, width_r 0.026~0.032, thick_r 0.018~0.024, 반지름 프로파일 +0.012~+0.016, S-웨이브+끝 curl 0.010~0.014.
5. **안쪽 속락 5개 `hair_inner_01..05`(clay_hair_deep)**: phi 36/63/90/117/144°, radius −0.03, z_top 1.04, z_end 0.44~0.47, width_r 0.055, thick_r 0.032.
6. **앞옆 레이어 4개 `hair_side_r01/l01·r02/l02`**: r01 root z 1.032→z_end 0.528·width_r 0.040·thick_r 0.026·±0.013 1.25주기, r02 1.046→0.548·width_r 0.044·thick_r 0.028·±0.011 1.05주기. 귀 높이 z 0.79~0.90에서 **y≥+0.056(귀 뒤)**로 비켜 라우팅해 귀·진주를 가리지 않음.
7. **표면 스트랜드 리브 16개 `hair_rib_00..15`**: radial 6, n=20, 양 끝 taper, 락 표면 위 ~72% 노출. `hair_rib_00..07` = 정수리 클럼프 8개 능선(radius 0.0052), `hair_rib_08..15` = 바깥 락 00/02/04/06/15/13/11/09 능선(radius 0.0047~0.0056), 중심 +0.25r 오프셋.
8. **헤어라인 가장자리 가닥 4개 `hair_edge_r01/r02/l01/l02`**: radial 8, n=12, width_r 0.0070~0.0074, thick_r 0.0054~0.0058, 관자 헤어라인 frac 0.885~0.930, 캡 표면 중심 오프셋 −0.0015~+0.0005(살짝 반매몰), 이마로 내려오는 탭 없음.
9. **잔머리 4개 `hair_fly_00..03`**: radial 8, n=17~21, 좌우 2개씩(관자/귀 뒤 + 어깨 위), width_r 0.0078~0.0086, thick_r 0.0064~0.0070, 머리 흐름을 따라 완만한 Catmull-Rom 호로 실루엣 밖 0.008~0.015만 벗어남, 뿌리 0.45→끝 0.20 taper, 얼굴·귀 가리지 않음.

합계: cap 1 + crown 8 + long 16 + mid 8 + inner 5 + side 4 + rib 16 + edge 4 + fly 4 = **66파트**. 옛 5차 부품(hair_strand·hair_strand_cap 등)과 옛 귀 이름(ear_r/ear_l/ear_inner_*) 잔재 없음(`OLD_HAIR_NAMES`·`stale_ear`·`headband_absent` 검사).

### 3-B. 귀 — 해부 구조 7파트/쪽 (`clay_skin`, concha만 `clay_blush` #ECC8BE, pearl만 `clay_pearl`)

| 파트 | 형태·수치 |
| --- | --- |
| `ear_base_r/l` | 귀 바탕 판: ellipsoid scale 0.008×0.026×0.040, center ±0.261/0.004/EAR_Z(0.850), rot Y ±5°·Z ∓8°(뒤쪽 벌어짐) |
| `ear_helix_r/l` | 바깥 테두리 말림: swept_tube 0.0054→0.0040, radial 10, samples 5, C자 8점 경로 `(y −0.018,z 0.872,x 0.267)→(−0.006,0.886,0.270)→(0.010,0.888,0.272)→(0.025,0.878,0.273)→(0.032,0.858,0.272)→(0.026,0.836,0.270)→(0.012,0.820,0.268)→(−0.002,0.814,0.266)`, base보다 x +0.006~0.010 앞 |
| `ear_antihelix_r/l` | 안쪽 능선: swept_tube 0.0036→0.0030, 4점 곡선 `(y=+0.020,z 0.868,x 0.2685)→(0.011,0.858,0.2680)→(0.008,0.846,0.2675)→(0.012,0.832,0.2670)`, helix보다 x 0.003~0.004 안쪽·concha 위/안쪽 |
| `ear_concha_r/l` | 귓구멍 오목: clay_blush 단일 얕은 타원 ellipsoid scale 0.0028×0.0105×0.0135, center ±0.2640/0.003/0.842, 귀 평면 정렬(antihelix/helix 뒤로 들어가 하나의 오목 타원) |
| `ear_tragus_r/l` | 귓구슬: ellipsoid r 0.0052, center ±0.269/−0.011/0.846, scale 0.72×0.80×1.00 |
| `ear_lobe_r/l` | 귓불: ellipsoid r 0.0105, center ±0.264/−0.002/0.816, scale 0.80×0.90×1.00(helix 아래 끝과 겹침) |
| `pearl_r/l` | 진주 귀걸이: r 0.0122, center ±0.2635/−0.004/0.791, `clay_pearl` |

### 3-C. 코 — 5파트(분홍점 없음)

1. **`nose_bridge`**(쐐기 loft): 11 z링, z NOSE_Z+0.062=0.888 → NOSE_Z+0.002=0.828, 각 z에서 `face_y=head_surface_y(0,z)`, 반폭 **w 0.0045→0.0135**, 전방 돌출 **p 0.0012→0.0105**(t^1.6), 반지름 d 0.0040→0.0085, 링 중심 y=face_y+d−p, 타원 16분할·양 끝 정점 캡. 미간에서 낮게 시작해 코끝으로 이어지는 중심 능선.
2. **`nose`**(코끝): ellipsoid radius 1.0, scale **0.0160×0.0128×0.0108**, center (0, nose_p.y−0.0055, NOSE_Z+0.0040=0.830), rot X **−8°**(끝을 살짝 위/앞으로, 처짐 방지), 콧대 하단과 0.010+ 겹침.
3. **`nose_wing_r/l`**(콧방울): 괄호형 swept_tube 반지름 **0.0060→0.0052**, radial 10, samples 5, 5점 경로 `(side·0.0070, y−0.0050, NOSE_Z+0.0115)→(0.0135,y−0.0078,+0.0045)→(0.0165,y−0.0094,−0.0025)→(0.0115,y−0.0100,−0.0065)→(0.0035,y−0.0098,−0.0080)`(y=head_surface_y(x,z) 기준, 양 끝이 코끝·얼굴 속에 묻힘).
4. **`nose_columella`**(밑면): ellipsoid scale 0.0058×0.0060×0.0036, center (0, nose_p.y−0.0065, NOSE_Z−0.0042). 콧구멍은 별도로 뚫지 않고 그림자로만 처리.

계약: `required_part_groups` 갱신(copper_hair 대표 15이름, ears 신규 12이름, nose 5이름, pearl_earrings), `clay_hair_deep` 파트 존재·재질 검사 추가, tris 예산 ≤ 78,000·height 1.10~1.36·checks 25 키 유지. `stage3/smoke_teaser_clay_rena.sh`는 `GLTF_PBR ... prims=14 pbr_prims=8` 패턴 1줄과 ok 메시지 1줄만 변경.

### 3-D. 패스 기록 (worker 구현 → 메인 시각 확인)

- **v1**: 머리·귀·코 전면 재설계, 14재질 도입. 스모크 통과(materials 14·prims 14·pbr_prims 8·checks 25, parts 114·hair 68, tris 69,568, verts 49,937, height 1.2226, GLB 7,335,780 B md5 `89970bf240b1c48fffd6a7f06b681006`, PNG md5 `180e894cfc177e5ed25b7da3b852857a`). 메인 시각 확인 결과: 가르마·분할 클럼프·홈/리브·어두운 속층·귀 해부·코 연속면 방향은 맞으나 ① 잔머리 6개가 갈고리/더듬이처럼 튀고 ② 이마 헤어라인에 crown 클럼프 끝이 뭉툭한 탭으로 얹히고 ③ 귀가 두꺼운 세로 소시지 3겹+분홍 슬롯처럼 보이고 ④ 코가 작은 로제트(3돌기 고리)처럼 보이며 콧대가 희미함 → v2 보정 지시.
- **v2(최종)**: ① 잔머리 6→**4개**(hair_fly_00..03, 완만한 흐름·실루엣 밖 0.008~0.015) ② crown 끝 taper를 t=0.55부터·t=0.82부터 캡 아래 0.009 매몰·끝점 헤어라인 안쪽, 뿌리 lift 0.004~0.005, 앞 r01/l01 뿌리 간격 ~0.0095~0.0132 ③ 바깥 락 groove 0.26~0.32·mid groove 0.21·리브 0.0047~0.0056(+0.25r 노출), 헤어라인 가장자리 가닥은 관자 헤어라인 frac 0.885~0.930 반매몰 ④ 귀 helix 0.0054→0.0040·antihelix 0.0036→0.0030 곡선 경로·concha 단일 타원(0.0028×0.0105×0.0135)·tragus 0.0052·lobe r 0.0105 z 0.816·pearl r 0.0122 ⑤ 코 콧대 p 0.0012→0.0105·w 0.0045→0.0135, 코끝 0.0160×0.0128×0.0108·y−0.0055, 콧방울 0.0060→0.0052·양 끝 매몰 5점 경로, columella 0.0058×0.0060×0.0036. worker 스모크 통과 후 메인이 스모크·Baseline을 재실행하고 렌더·크롭을 육안 확인함(잔머리 갈고리·헤어라인 탭 제거, 귀 슬림·단일 오목, 코 콧대→코끝→콧방울 연결·처짐/막대/구슬/분홍점 없음).

## 4. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `~/.local/share/opencode/worktree/e49238/teaser-clay-round4/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 629,353 B, md5 `056d6abdc588a613fa106437a8a3d21d`)
- 달라진 점 3줄:
  1. 머리: 5차의 매끄러운 구리 캡+겹친 락을 어두운 속캡(`clay_hair_deep` #A95534) + 3로브 정수리 클럼프 8개(가르마 x≈−0.04 틈 ~0.01) + 3로브 긴 락 16개(홈 0.26~0.32·±0.006 레이어) + 2로브 중간 락 8개 + 안쪽 속락 5개 + 앞옆 레이어 4개 + 표면 리브 16개 + 헤어라인 가닥 4개 + 잔머리 4개로 재구축해 가르마·클럼프 분할·가닥 홈/리브·어두운 속층이 3/4 정면에서 보임.
  2. 귀: 매끈한 타원체 1개+속귀 점을 helix rim·antihelix·concha(단일 clay_blush 오목)·tragus·lobe·진주 귀걸이의 해부 구조 7파트/쪽으로 재설계함.
  3. 코: 가는 막대+처진 구슬을 미간→코끝 쐐기 loft 콧대·위로 선 −8° 코끝·양 끝 매몰된 괄호형 콧방울·밑면(columella) 5파트로 재구성했고 분홍점·처짐을 없앰.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며, 승인 전에는 완료로 표기하지 않는다. 6차는 5차 반려 후 첫 응답 대기 상태이며, 같은 결과 2회 연속 반려 시 3차 수정 전 방향 전환을 사용자에게 1회 묻는다.

## 5. 계약·검증 실측 (메인 재실행, 2026-12-17)

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK` (`stage3/run/clay_r6_smoke_main.log`)
  - Blender 빌드 2회 md5 동일 `09b8987401ba197ce4546401ae912a00`, bytes 7,356,928, verts 50,556·tris 69,792·materials 14·images/textures 2/2·height(glTF Y) 1.2217, `checks=25_all_pass`
  - 1080p 2회 렌더 md5 동일 `056d6abdc588a613fa106437a8a3d21d`, `DIMS OK` 1920×1080, render_ms 201/185, encode_ms 170, texture_bytes 27,773,608, anim.mp4 52,673 B·md5 `8b3c761a4b96241596503e2051f2e678`
  - result 로그: `GLTF images=2 textures=2`, `GLTF_PBR prims=14 pbr_prims=8`, `TEXTURE` 2건, `CLAY11`/`FINISH11`·waiver·`TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)` (기존 4씬 동일)
- 산출물: `rena_clay.glb` 7,356,928 B·md5 `09b8987401ba197ce4546401ae912a00`; `build_meta.json` 47,229 B·md5 `768bed4e07a3e0d88414322487c5f9a1`·scale "bust height 1.222 units"; `README.md` 15,402 B·md5 `5e3d95f0720e0c063c43eb3bec11f1e4`; PNG 629,353 B·md5 `056d6abdc588a613fa106437a8a3d21d`; anim.mp4 52,673 B·md5 `8b3c761a…`
- 파트 112(머리 66·몸/얼굴/귀/코 46), 귀 7파트/쪽, 코 5파트, 팔레트 14색(`clay_hair_deep` #A95534·`clay_hair_copper` #D97C4B), `clay_hair_deep` 파트 = `hair_cap`, `hair_inner_01..05`. bbox Blender min (−0.371, −0.27394, 0)·max (0.371, 0.34507, 1.22166), glTF Y 0..1.22166.
- 엔진 `stage3/src/**`·baseline·기존 자산 수정 0, 레퍼런스 사진 저장소 복사 0(`git ls-files` private/couple 0), `git diff --check` clean. scene diff는 헤더 주석만 round 6 v2, smoke diff는 `prims=14 pbr_prims=8` 패턴 1줄+ok 메시지 1줄.
- reviewer 정적 검수: [6차 검수](../review/teaser-clay-rena-round6-2026-12-17.md) §4 참조.

## 6. 변경 파일

- 수정(6차): `stage3/tools/blender/build_clay_rena.py`(머리·귀·코 재설계·14재질·계약 검사·메타/README 생성), `stage3/scenes/teaser_clay_rena_scene.js`(헤더 주석만), `stage3/smoke_teaser_clay_rena.sh`(prims/pbr_prims 패턴·ok 메시지), `stage3/assets/teaser/clay/{README.md,build_meta.json,rena_clay.glb}`(재생성), `docs/design/teaser-clay-rena-round5.md`(6차 대체 안내 1줄).
- 신규(6차): `docs/design/teaser-clay-rena-round6.md`, `docs/review/teaser-clay-rena-round6-2026-12-17.md`, `docs/research/clay-hair-ear-nose-refs-2026-12-17.md`, `docs/research/clay-ear-nose-refs-2026-12-17.md`.
- 이전 라운드 미커밋 동반 변경(4·5차): `docs/design/teaser-clay-round3.md`(4차 대체 안내), `docs/design/teaser-clay-rena-round4.md`(5차 대체 안내), `docs/design/teaser-clay-rena-round5.md`, `docs/review/teaser-clay-rena-round4-2026-12-17.md`, `docs/review/teaser-clay-rena-round5-2026-12-17.md`.
- 산출물·로그(ignored): `stage3/artifacts/clay_rena/{rena_clay_1080p.png,frame_0000.png,result.json,anim.mp4}`, `stage3/run/clay_r6_v1_smoke.log`, `stage3/run/clay_r6_v2_smoke.log`, `stage3/run/clay_r6_smoke_main.log`.
- 미변경: `stage3/src/**`, baseline, 기존 자산, 정호/다른 씬, 참조 사진(저장소 밖).
