# 파일럿 12초 v1 — 3D 재조형 v1 S0: 마스터 계측·목표 수치 확정 (2026-12-25)

- **상태: S0 가정 승인됨(2026-12-25) → S1 제작 완료, S2 프리뷰·사용자 시각 승인 대기** — GLB md5 `2d71d0329533e4b3bc38d375ee0c0841` · triangles 45,760 · measure S0 gate 21/21 pass.
- 산출(신규 4개): `stage3/tools/blender/measure_master_metrics.py` · `stage3/artifacts/pilot_12s_v1/remodel_v1/master_metrics.json` · `stage3/artifacts/pilot_12s_v1/remodel_v1/master_landmarks_overlay.png` · 이 문서. 기존 파일·스펙 문서 수정 없음. 3D 빌더/GLB 제작(S1)·이미지 생성 없음.
- 마스터: `stage3/artifacts/pilot_12s_v1/design_reconfirm/chatgpt_v1/candidate.png` (1122×1402 RGB, md5 `2c9eef7de4f6972e66872187c9913be5`). 스펙: `docs/design/pilot-12s-v1-design-spec.md` (§2~§7 전 항목 대응, §9 수치 미확인 해소용 S0).
- 계측 결정론 검증: `blender -b --factory-startup --python stage3/tools/blender/measure_master_metrics.py` **2회 실행 → JSON md5 동일** (`34b7c1ee20f0d055e62ef95d4d632855`, 11,073 B) · 오버레이 md5 동일 (`a8e10990c8c537a746e03996920a248f`). 기존 `rena_color1.glb` md5 `a8789e9c4c693700a2cd78dfad83e60d` 불변.
- 좌표계: **마스터 픽셀 좌표(1122×1402, 원점 좌상단, x→오른쪽, y→아래)**. 모든 수치 출처는 마스터 계측값(`master_metrics.json`). **허용오차는 S0 제안(=가정)**이며 사용자 S0 검토 대상이다. 계측으로 못 구한 항목은 “가정”으로 표기했다.

## 가정 (S0)

1. **마스터 우선(가정)**: ChatGPT 마스터(`chatgpt_v1/candidate.png`)를 S0 계측·목표 수치의 단일 출처로 삼는다.
2. **상의 — 마스터 크루넥 우선(가정)**: 스펙 §4의 “연한 핑크-크림 V넥 계열”과 마스터의 **핑크 크루넥**이 충돌한다. S0는 마스터 우선 원칙에 따라 **크루넥을 채택(가정)**한다. **V넥안은 미채택** — 사유: 확정 기준본(마스터)과 불일치, 12초 파일럿/기준본이 크루넥이며 S0는 계측 단계로 디자인 변경 근거 없음. 최종 확정은 **사용자 S0 검토 게이트**에서 한다(크루넥 hex #D9A797, top_edge_y 1063·center_x 571).
3. **허용오차 전부 S0 제안(가정)**: 아래 표의 ± 값은 아직 검증되지 않은 제안이다.
4. 3D 월드 단위 매핑(1 px = k 단위), 깊이(z) 두께, 카메라 fov는 2D 마스터로 계측 불가 → S1/별도 확정(가정).

## 오버레이 (`master_landmarks_overlay.png`, 1122×1402) — 직접 열람 판정

랜드마크·측정 구간을 마스터 위에 그린 그림. **직접 열람 결과**: 양 눈 홍채 원(마젠타)·동공 십자(빨강)가 실제 눈 위치에, 주황 박스가 양 눈썹에, 노란 박스가 이마·코·양 볼 주근깨 영역에, 흰 박스가 입술에, 마젠타 소박스·빨강 십자가 양쪽 진주 스터드에, 빨강 십자가 코밑(베이스)과 턱 하단에, 청록 수평선이 헤어라인·눈선·코밑·입술중심·턱·목선(top edge)·머리끝에, 초록 수직 칼리퍼가 얼굴 최대폭·이마폭·턱폭·목폭에, 파랑 눈금이 머리 길이(상단·중간·끝밴드·하단)와 가르마 중심선에 각각 대응함을 확인했다.

| 색·기호 | 의미 |
| --- | --- |
| CYAN 수평선 | hairline_apex_y(143) · eye_line_y(426.4) · nose base_y(575) · lips center_y(649) · chin_y(784) · top_edge_y(1063) · hair bottom_y(1391) |
| LIME 수직 칼리퍼 | 얼굴 폭 행(y=220·520·754·764) 좌우 경계, 목 폭 행(y=880) 경계 |
| BLUE 눈금/선 | 머리 top_y(8)·mid_y(699)·end band(1253..1336)·bottom_y(1391), 가르마 중심선(x=574.4) |
| ORANGE 박스 + RED 십자 | 좌·우 눈썹 bbox / 중심 |
| MAGENTA 원 + RED 십자 | 양 눈 홍채 원(등가 반지름) / 동공 중심 |
| YELLOW 박스 | 주근깨 4영역(이마·코·볼좌·볼우) 계측 사각형 |
| WHITE 박스 + RED 십자 | 입술 bbox / 중심 |
| MAGENTA 소박스 + RED 십자 | 양쪽 진주 스터드 bbox / 중심 |
| RED 십자 | 코 베이스 중심, 턱 하단 중심, top edge 중심 |

## 얼굴 실루엣 프로파일 (스펙 §2 윤곽, §7 V턱 금지)

측정법: `face_span(y)` — 행마다 `presence = skin | brows | eyes | lips`(hair/bg/top 제외)의 x 280..880 구간에서 x=566 포함 런을 중심으로 인접 런(gap≤30px, 부족 시 ≤130px·폭≤620px 가드)을 병합해 [left_x, right_x] 산출. y 180~760, 20px 간격 30행(`face.silhouette_profile`).

| y | left_x | right_x | width_px |
| --- | --- | --- | --- |
| 180 | 474 | 656 | 183 |
| 200 | 457 | 672 | 216 |
| 220 | 449 | 680 | 232 |
| 240 | 436 | 692 | 257 |
| 260 | 424 | 703 | 280 |
| 280 | 409 | 716 | 308 |
| 300 | 336 | 771 | 436 |
| 320 | 344 | 771 | 428 |
| 340 | 336 | 771 | 436 |
| 360 | 340 | 778 | 439 |
| 380 | 333 | 789 | 457 |
| 400 | 333 | 793 | 461 |
| 420 | 331 | 796 | 466 |
| 440 | 329 | 800 | 472 |
| 460 | 325 | 804 | 480 |
| 480 | 325 | 807 | 483 |
| 500 | 320 | 807 | 488 |
| 520 | 319 | 807 | 489 |
| 540 | 322 | 834 | 513 (귀 포함) |
| 560 | 285 | 840 | 556 (귀·스터드 포함) |
| 580 | 325 | 802 | 478 |
| 600 | 326 | 798 | 473 |
| 620 | 340 | 793 | 454 |
| 640 | 351 | 787 | 437 |
| 660 | 365 | 777 | 413 |
| 680 | 383 | 764 | 382 |
| 700 | 415 | 731 | 317 |
| 720 | 442 | 703 | 262 |
| 740 | 475 | 665 | 191 |
| 760 | 519 | 629 | 111 |

- 얼굴 최대폭 **489 px @ y=520** (귀 밴드 y 530..580 제외), 이마폭 **232 px @ y=220**, 얼굴 높이 **641 px**(hairline apex y=143 → chin y=784). 턱 하단 폭: **y=764(턱−20) 100 px**, **y=754(턱−30) 147 px**.
- 허용오차(S0 제안): 프로파일 각 행 ±10 px(또는 ±5% 중 큰 값) · 최대폭/이마폭 ±5% · 얼굴 높이 ±2% · 턱 하단 폭 ±10 px(±0.03 ratio). **V턱 금지 인코딩(제안): chin_lower/face_max ratio 0.204 이상(≥0.174)**.

## 스펙 §2~§7 대응표 — 목표 수치 · 허용오차 · 측정법

| 스펙 절·항목 | 목표 수치(마스터 실측) | 허용오차(S0 제안=가정) | 측정법(스크립트/JSON 키) |
| --- | --- | --- | --- |
| §2 윤곽 — 얼굴 실루엣 프로파일 | 30행 표(위), max 489px@y520, forehead 232px@y220, face_height 641px | 행 ±10px/±5%, 높이 ±2% | face.silhouette_profile, face_max_width_px, forehead_width_px, face_height_px |
| §2·§7 윤곽 — 짧고 둥근 턱(뾰족 V 금지) | chin_y=784; jaw@−30 147px(ratio 0.301); chin_lower@−20 100px(ratio 0.204) | ±10px, ratio ±0.03 | face_chin via shadow lum argmin(x500..620); face_span rows |
| §2·§7 눈 — 크고 뜬 눈 | iris center L(431.1,427.8)·R(704.4,425.0), 등가반지름 38.0/37.8px, IPD 256.8px, iris_diam/IPD 0.296/0.294, eye_line_y 426.4 | 중심 ±8px, 반지름 ±3px, ratio ±0.02 | eyes.* (iris 색 마스크 centroid, pupil dark core) |
| §2·§7 눈 — 홍채 2점 hex | **중심 amber-brown `#5E451D`**(L #5C451D/R #62461F) / **외곽 `#72501E`**(L #72521E/R #724E1F) | 채널 ±12, ΔE76≤10 | eyes.*_inner_hex / *_outer_hex (등가반지름 0.46–0.62r / 0.74–0.92r annulus 중앙값) |
| §2 눈꺼풀·속눈썹(자연·연속) | **수치 없음 — 가정/QA**: 눈 비율(iris_diam/IPD 0.295±0.02)로 고정, 눈꺼풀 연속·자연 속눈썹은 S1 렌더 시각 QA | — (가정) | colors/eyes에서 비율만; QA 항목 |
| §2·§7 눈썹 — 단일 아치(좌우 각 1개) | L bbox(336–500, 298–345) 165×48px centroid(414.5,318.2) `#883C19` · R bbox(625–771, 298–343) 147×46px centroid(696.1,315.7) `#96431D` · components≥40px = 1/1 | 개수 **정확히 1/1**, bbox ±12%, 중심 ±8px | brows.left/right (brow 색 마스크, 골든 컴포넌트) |
| §2·§7 코 — 작고 부드러운 코(긴 남성적 코·단추코 금지) | base_y=575 (eye_line 426.4 → 길이 148.6px, face_height의 0.674), 콧방울 shadow 폭 117px(x 504–620), center_x=562.0; base shadow lum 118.7 vs skin 165.3 (음영 존재) | 길이 ±10px/±7%, 폭 ±12px, base_y ±4px | nose (행별 lum 최소 x500..630; shadow width) |
| §2·§7 입술 — 로즈-핑크 | bbox(460–682, 611–686) 223×76px, center(571.8,649.0), hex `#BB5945` | 중심 ±8px, w/h ±12%, hex ±12/ΔE≤10 | lips (r/g>1.8·r-g>55 마스크) |
| §2·§7 주근깨 — 이마·코·볼 3영역 | **검출 기준**: skin-like(r/g 1.15–1.92, g-b 18–70, r>135, b>60, sat>25, not bg/hair) & 15×15 국소대비(blur−lum)>10 & lum<208, blob≥3px. 이마 100 blobs/863px/3.20% · 코 63/625/3.52% · 볼좌 25/223/1.64% · 볼우 42/345/2.25% (영역: 이마 430–700×180–288, 코 505–630×415–560, 볼좌 350–480×500–615, 볼우 650–788×500–615) | blob ±35%, density ±1.0%p, spot_px ±35% | freckles.* + criterion (JSON) |
| §3·§7 머리 — 가르마(가운데~약간 옆) | center_part_x=574.4 (hairline apex (574.4,143); 눈 중점 567.75 대비 **+6.6px 오른쪽**) | ±8px; 한쪽 쓸림 금지: 가르마 offset ≤ 20px(제안) | hair.center_part_x, hairline_apex_y; face_span skin 최상단 |
| §3·§7 머리 — 긴 흐르는 락 | top_y=8, bottom_y=1391, **length 1383px**, mid_y=699 mid_width 479px, end band y1253–1336 end_width 280.4px, **taper ratio(end/mid) 0.585**, hex `#8B3C1A` | length ≥1300px(제안)/±5%, width ±10%, taper ±0.08 | hair.* (행별 hair 픽셀 수 ≥30로 top/bottom; mid=0.50·L 행, end=0.90–0.96·L 평균) |
| §3·§7 머리 끝 — 자연 taper(직각 금지) | taper_ratio_end_over_mid **0.585** (end 280.4 / mid 479) | ±0.08; 허용대역 0.50–0.70(제안) | hair.taper_ratio_end_over_mid |
| §3 머리 — 하단 높이 | bottom_y=1391 (이미지 높이의 **0.9929**, 바닥 −11px) | ±15px / ±0.01 | hair.bottom_y, bottom_ratio_to_image_height |
| §4·§7 목 — 정상 길이(긴 목 금지) | chin_y=784 → top_edge_y=1063 (center_x 571): **목 길이 279px**, face_height 비율 **0.435** | ±10px, ratio ±0.03; 상한 ratio ≤0.47(제안) | neck.length_px, length_ratio_to_face_height |
| §4 목 폭 | y=880에서 170px (x 478–647), face_max 비율 0.348 | ±10px, ratio ±0.03 | neck.width_px / width_ratio_to_face_max |
| §4 흉상 구도·대칭 | 정면 흉상(얼굴 중심: 눈 중점 x 567.75, 스터드 중점 562.15, 눈썹 중점 555.3); 가르마 +6.6px | 대칭 편차 ≤±15px(제안) | landmarks.* |
| §4 종횡비 기준 | **1122×1402, aspect w/h = 0.80029 (=561:701)** | aspect ±0.005 | master.width_px/height_px/aspect |
| §4·§7 상의 — **마스터 크루넥 우선(가정)**, V넥 미채택 | top_hex `#D9A797`, top_edge_y=1063 (center_x 571) | hex ±12/ΔE≤10; edge ±6px | neck.top_hex, top_edge_y/center_x |
| §5 재질·색 — 머리/피부/입술/상의 hex | hair `#8B3C1A` · skin `#E7A882` · lips `#BB5945` · top `#D9A797` (+brow #883C19/#96431D, studs #BEA38B/#D0B79E, iris 2점) | 채널 ±12, ΔE76≤10 | colors.* (각 마스크/패치 중앙값; skin=이마 패치 470–650×170–240) |
| §5·§7 배경색 | `#B7B5B3` (bg 마스크 중앙값; 평면 회색) | 채널 ±10 | colors.background_hex |
| §5·§7 무광·광택 금지·미세 클레이·이음새 선 금지·부드러운 조명 | **수치 미계측 — 가정/QA**: S1 렌더에서 정성 검수(스펙 §5) | — (가정) | not_measured 참조 |
| §6·§7 귀걸이 — 양쪽 작은 진주 스터드(드롭 금지) | L center(294.2,564.8) bbox 16×19px equiv_d 16.7px `#BEA38B` · R center(830.1,555.3) bbox 19×18px equiv_d 17.8px `#D0B79E` | 중심 ±8px, equiv_d ±4px; 드롭 금지: 귀당 단일 소형(equiv_d≤26px 제안) | studs.left/right (pearl 밝기·저채도 컴포넌트) |

### 추가 비율(§7 금지 항목 인코딩용, 실측 파생)

- 눈 위치 비율: eye_line_y의 얼굴 높이 비율 **0.442**, 눈썹 중심 y 비율 0.273, 코 base 비율 0.674, 입술 중심 비율 0.789.
- 동공/홍채 면적비: L **0.163**, R **0.100** (작은 점 동공 금지 기준: ≥0.10±0.04 제안).
- 홍채 지름/IPD: L 0.296, R 0.294.
- 홍채 hex 대역은 warm amber-olive `#5C–#72` 계열(청록·파랑 아님). **단 스펙의 “외곽 gray-green”은 마스터에서 약하게만 발현** — 실측 외곽 중앙값은 `#72501E`(올리브-브라운)이며 수치는 실측 우선으로 한다(§9 미확인 참조).

## 스펙 §7 금지/제외 목록 → S0 인코딩

| 금지 항목 | S0 인코딩(실측/제안/가정) |
| --- | --- |
| 이중 눈썹 | 눈썹 컴포넌트 ≥40px = 좌 1·우 1 (실측) |
| 이음새 선(이마·코·목) | 수치 없음 — S1 렌더 QA(가정) |
| 긴 목 | neck length ratio 0.435, 상한 0.47(제안) |
| 뾰족 V턱 | chin_lower ratio 0.204, 하한 0.174(제안) |
| 길고 큼직한 남성적 코 | nose length 148.6px, 상한 측정+8%(제안) |
| 지나치게 작은 단추코 | 콧방울 shadow 폭 117px·shadow lum 118.7 vs skin 165.3 음영 존재(실측), 형태 QA(가정) |
| 볼터치 패치 | 볼 영역은 주근깨 spot만 계측(1.64/2.25%, 실측) — 균일 패치 부재는 S1 QA(가정) |
| 진한 주황 눈그림자 | 홍채 2점 hex 실측 대역 외 — QA(가정) |
| 드롭 귀걸이 | 스터드 단일 컴포넌트 equiv_d 16.7/17.8px, 상한 26px(제안) |
| 광택 도자기·비닐 | 수치 없음 — S1 렌더 QA(가정) |
| 짧은 보브·머리띠·캡·한쪽 쓸림 | hair length 1383px(≥1300 제안), taper 0.585, center part offset +6.6px(≤20 제안) |
| 청록·파랑 홍채 / 작은 점 동공 / 가늘고 좁은 눈 | 홍채 hex warm amber-olive, pupil/iris 0.163/0.100, iris_diam/IPD 0.295(실측) |
| 실사 모발·야외 배경·배경 사각 경계 | bg hex `#B7B5B3`(평면 회색, 실측), 모발 `#8B3C1A` 클레이 색(실측) + QA(가정) |
| 초록 피부 | skin hex `#E7A882` (warm peach-beige, 실측) |
| text·watermark·로고 | S1 렌더 QA(가정) |
| 아동화 | 얼굴 비율(eye 0.442·iris/IPD 0.295 등) 고정 + 연령 인상은 시각 QA(가정) |

## 미확인·한계

- **깊이·3D 치수 미확인**: 단일 2D 마스터로 z 두께·코 돌출량·얼굴 곡률은 계측 불가. 3D 월드 단위 매핑(px→m)과 카메라 fov는 S1에서 별도 확정.
- **허용오차는 전부 S0 제안(가정)**이며 실측 오차 분포·재현 실험으로 검증되지 않았다. 사용자 S0 검토 게이트에서 확정할 항목.
- **색상**: sRGB 8-bit PNG 중앙값(선형/인쇄 캘리브레이션 없음). 마스터 조명·음영이 섞여 있어 ΔE 여유는 제안값. “외곽 gray-green”은 마스터에서 약하게만 나타나 실측 `#72501E`(올리브-브라운)로 기록 — 명목 표현과의 차이는 사용자 검토 사항.
- **주근깨 검출**은 임계 기반 휴리스틱(국소대비>10)이며 마스터 1장에서만 보정했다(일반화 미검증).
- **무광·광택·이음새·속눈썹 디테일·text 유무** 등은 수치 계측 대상이 아니어서 QA 항목(가정)으로 남겼다.
- 계측 스크립트는 결정론(타임스탬프·난수·외부 데이터 없음)이며 2회 실행 JSON·오버레이 md5 동일 확인. 읽기 대상은 마스터 PNG 1개, 쓰기 대상은 산출 2개뿐.
- S1 빌더·GLB 제작 **완료**(2026-12-25): `stage3/tools/blender/build_clay_p3_rena_master_v1.py` → `stage3/assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb` (md5 `2d71d0329533e4b3bc38d375ee0c0841`, triangles 45,760, height 1.0951 m, 계약 25/25) · `stage3/tools/measure_clay_p3_rena_master_v1.mjs` S0 gate 21/21 pass. S2 프리뷰·사용자 시각 승인은 대기.

## 상태

- **S0 가정 승인됨(2026-12-25) → S1 제작 완료, S2 프리뷰·사용자 시각 승인 대기** — GLB `stage3/assets/teaser/clay_p3/rena_master_v1/rena_master_v1.glb` md5 `2d71d0329533e4b3bc38d375ee0c0841` · triangles 45,760 · 계약 25/25 · measure S0 gate 21/21 pass. S1은 GLB까지, 프리뷰 PNG는 S2 소관.
