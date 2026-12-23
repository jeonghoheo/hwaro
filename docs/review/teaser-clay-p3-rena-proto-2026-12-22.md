# 티저 클레이 P3 레나 프로토타입 라운드 A 검수 — 무채색 흉상 4뷰 (2026-12-22)

- 기준일: 2026-12-22
- 상태: **레나 P3 프로토타입 라운드 A(1회) + 사용자 승인 라운드 B(표적 보정 1회) 완료 · 수치 선검증 6개 목표 전부 충족 · 시각 판정: 5개 항목 통과/개선, 항목2(헤어 흐름·하단 분할)는 하단 띠 끝단 형태 부분 미달로 기록 — 추가 수정 없이 중단·보고(Round C 없음) · 사용자 시각 승인 대기 · 완료 확정 아님**
- 워크트리: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple` (브랜치 `feat/teaser-clay-couple`, 미커밋 — 커밋·푸시 없음)
- 배경: 중단된 P2 방식(부위 prim 분리형·록 튜브 헤어·분리 코 적층)을 버리고 **레나 프로토타입 1종**을 새로 만든다. 이번 산출은 **실루엣·헤어 흐름·코 연속성·표정만 사용자 판정**받기 위한 것이며 정호·커플·채색 적용은 범위 밖이다.
- 정본 참고: `docs/review/teaser-clay-couple-p2-2026-12-22.md` §14(P2 중단 사유), `docs/design/teaser-clay-couple-rebuild-plan.md` §6.2 체크리스트.
- 제작 원칙(Reviewer 진단 반영): ① 비례부터(머리 축소·특징 좌표 HEAD_C 상대화) ② 코 일체형 sculpt(분리 파트 폐기) ③ 귀 단일 굴곡 판·헤어에 안 가림 ④ 록 튜브 폐기 → 밀착 캡 흐름 골 + 가는 잔가닥(사이드 파트·가슴 길이·느슨한 웨이브) ⑤ 중립~온화 표정 ⑥ 무채색 뉴트럴 그레이 + 기존 노멀맵 2장 공유.
- 범위: 신규 파일만(`build_clay_p3_rena.py`, `assets/teaser/clay_p3/rena_proto/`, `scenes/teaser_clay_p3_rena_proto.js`, `smoke_teaser_clay_p3_rena.sh`, `tools/measure_clay_p3_rena.mjs`, `run/measure_clay_p3_rena.out`, `artifacts/clay_p3/`, 본 문서). P2 빌더·씬·스모크·산출 무수정, 원본 GLB 무수정.

## 1. 실물 사진 관찰 전사 (메인 전달 텍스트 — 작업자는 private 폴더 미열람·사진 미복사)

- **레나 헤어 색**: 자연스러운 적갈색/구리빛 붉은 머리(햇빛에서 밝은 구리 하이라이트, 뿌리는 약간 깊은 오번). 기존 구리 팔레트 계열 유지 — 단 무채색 프로토타입에서는 색을 쓰지 않는다.
- **레나 헤어 길이**: 어깨를 넘어 가슴까지 닿는 긴 머리, 끝은 느슨하게 웨이브지며 자연스럽게 가늘어진다.
- **레나 헤어 질감/흐름**: 굵은 다발이 아닌 가는 가닥들의 모음, 큰 S자 느슨한 웨이브, 볼륨은 부드럽게 옆으로 퍼짐. 중앙 가르마가 아니라 옆으로 흘러넘기는 가르마(사이드 파트)이며 이마 헤어라인이 부드럽게 곡선을 이룸. 옆머리는 귀 뒤/어깨 뒤로 넘어가는 경우가 많아 정면에서 귀와 작은 스터드가 보이는 컷이 있음. 잔가닥(flyaway)이 끝과 옆에 가늘게 있음.
- **정호 헤어(참고, 이번 범위 밖)**: 짧은 검은 머리, 이마에 흘러내리는 앞머리, 옆은 짧게 정리돼 귀가 드러남. 안경은 쓰지 않기로 결정(프로토타입에 없음).

## 2. 산출물

- 신규 빌더: `stage3/tools/blender/build_clay_p3_rena.py` (P2 rena 빌더 사본을 기반으로 하되 형상부·prim 계약·검사 전면 교체; P2 빌더 원본 무수정)
- 자산: `stage3/assets/teaser/clay_p3/rena_proto/{rena_proto.glb,build_meta.json,README.md}`
- 씬/스모크: `stage3/scenes/teaser_clay_p3_rena_proto.js`, `stage3/smoke_teaser_clay_p3_rena.sh` (단독 로드 4뷰 front/34/side/back, 1920×1080)
- 측정: `stage3/tools/measure_clay_p3_rena.mjs` → `stage3/run/measure_clay_p3_rena.out` (35줄, tolBand 없음, md5 `85a571b8dc4a5eac94b9438b88e06c8c`)
- 아티팩트: `stage3/artifacts/clay_p3/rena_proto/` (front/view34/side/back_1080p.png + result.json)
- GLB: md5 **`4dd69ae997e6e41153606b65b71dc0a0`**, 6,599,348 B, vertices 31,056, triangles 45,880, 15 prims, 15 materials, images 2 / textures 2 공유(노멀맵 clay_normal·fiber_normal), pbr_prims 10, height 1.0638, 빌더 자체 검사 25/25 통과, **2회 빌드 md5 동일**(det2 대조).

### prim 표 (build_meta prims[] == GLB, 쌍별 assert 15 pairs)

| idx | prim | material | tris |
|---|---|---|---|
| 0 | head | clay_p3_head | 11,328 |
| 1 | ear_left | clay_p3_ear_left | 1,080 |
| 2 | ear_right | clay_p3_ear_right | 1,080 |
| 3 | neck | clay_p3_neck | 240 |
| 4 | eye_sclera | clay_p3_eye_sclera | 1,208 |
| 5 | eye_iris | clay_p3_eye_iris | 512 |
| 6 | eye_pupil | clay_p3_eye_pupil | 912 |
| 7 | lid | clay_p3_lid | 1,440 |
| 8 | brow | clay_p3_brow | 1,708 |
| 9 | lips | clay_p3_lips | 2,156 |
| 10 | hair_cap | clay_p3_hair_cap | 13,248 |
| 11 | hair_fine | clay_p3_hair_fine | 5,976 |
| 12 | earring | clay_p3_earring | 336 |
| 13 | collar | clay_p3_collar | 2,048 |
| 14 | coat | clay_p3_coat | 2,608 |

### 4뷰 프리뷰 (1920×1080, `stage3/artifacts/clay_p3/rena_proto/`)

| 뷰 | 경로 | md5 | bytes |
|---|---|---|---|
| front | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_proto/front_1080p.png` | `2cb876528d0bd6910141257c4c4cec63` | 786,485 |
| 34 | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_proto/view34_1080p.png` | `786a38fd3595ac082cfe83b39fed025f` | 732,331 |
| side | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_proto/side_1080p.png` | `cd60dad23de84f45a5cbf50517023215` | 471,703 |
| back | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_proto/back_1080p.png` | `db1d53b501ad055f7d3dff475aba2dfe` | 664,967 |

- 스모크 `bash smoke_teaser_clay_p3_rena.sh`: 마지막 줄 **`CLAY P3 RENA PROTO SMOKE OK`**, 4뷰 2회 렌더 md5 일치+FIXED_MD5 일치, 1920×1080, 4뷰 구분, prim gate 15 pairs meta==GLB. `render_ms=637/637 texture_bytes=44362408 cap=134217728` — **프로토타입 단독 로드 기준 로그 기록이며 동등성 게이트가 아니다**(P2 4자산 assembled 63,888,720 B와 비교 대상 아님).
- 불변: 원본 4 md5(`5a7831…`/`e33d49…`/`499e21…`/`7f5167…`), P2 r1(`3b9131…`/`cddb83…`), r2(`fd3123…`/`d928f5…`), r3(`1fb835…`/`9fc2a9…`) 모두 유지.

## 3. 파라미터 변경표 (P2 rena → P3 protoA)

| 항목 | P2 rena | P3 protoA | 비고 |
|---|---|---|---|
| 머리 | HEAD_RX 0.195·RY 0.270·RZ 0.315·RZ_BOT 0.68, HEAD_C.z 0.868 | **HEAD_RX 0.132·RY 0.156·RZ 0.195·RZ_BOT 0.88, HEAD_C (0,0,0.845)** | faceW 0.390→0.266, headH 0.53→0.367 |
| 특징 좌표 | 하드코딩(EYE_CENTER_X 0.070 등) | **HEAD_C 기준 상대**: EYE_X=0.44·HEAD_RX(0.058), EYE_Z=HEAD_C.z+0.012, NOSE_Z=HEAD_C.z−0.048, NOSE_BRIDGE_TOP=EYE_Z+0.052, LIP_Z=HEAD_C.z−0.088, EAR_Z=HEAD_C.z−0.012, EAR_X=0.970·HEAD_RX | 전후 대조 완료 |
| 코 | 분리 파트 5개(bridge loft·tip ellipsoid·wing tube×2·columella) | **분리 파트 폐기 — head 표면 nose_sculpt 필드**(브릿지 amp 0.0050→0.0142·폭 0.0095→0.0165, 팁 0.0128/폭 0.0125/0.0135, 비익 ±0.0160·0.0062, 콧방울 홈·콧구멍 −0.0032·인중) | 별도 nose prim 없음 |
| 귀 | 부품 7개/쪽 부유식(ellipsoid+tube), EAR_P2 1.45/1.15/1.35 | **한 장의 굴곡 판/쪽**(ear_plate: 헬릭스 림 능선 0.0068 + antihelix 0.0020 + concha −0.0042 + 귓불, 2층 매립, EAR_X 0.970·HEAD_RX, EAR_H 0.038·EAR_W 0.017)+스터드 구 r 0.0032 | 스터드 2개 |
| 헤어 | 록 튜브 93파트(크라운·롱·미드·front·side·rib·fly) | **두피 밀착 캡**(hair_cap: 사이드 파트 az −128°, 곡선 헤어라인, 15주기+31주기 흐름 골 표면 변위 0.0024/0.0009 + 비대칭 볼륨, 귀 위 헤어라인 pol 84) + **긴 커튼**(hair_curtain: az 18..162°, z_top≈0.88 → z_end 0.445~0.51 가슴, 2층 테이퍼 시트 두께 0.0155→0.0043, r_end 0.252~0.264, 라디얼 S-웨이브 0.012+0.006, 24/49주기 흐름 골, 물결 끝단) + **가는 잔가닥 23개**(hair_fine_00..22, r 0.0016~0.0022) | 록 튜브·중앙 가르마 없음 |
| 눈/눈썹/입 | 큰 눈, 아치 눈썹, 로즈 미소 | 묻힌 둥근 눈(흰자 0.0265×0.0082×0.0165, 홍채 0.0118, 동공 0.0052, 매립 0.0040), 얇은 위/아래 눈꺼풀, 평평한 완만 눈썹(r 0.0034→0.0022, 아치 0.0022, 안쪽 기울임 없음), 작은 미소(반폭 0.036, 입꼬리 +0.0032, 입술 w 0.0036/0.0048) | 안경 없음 |
| 목 | NECK_PROFILE 0.0898/0.0850/0.0830/0.0869 | **0.0700/0.0672/0.0660/0.0682/0.0700** | neckW/faceW 0.486 |
| 카울/코트 | 카울 0.105/0.162/0.196 | 카울 **0.092/0.146/0.180**(머리 축소에 맞춤), 코트·소매는 기존 프로파일 유지(어깨 문맥) | shoulder corner turn 30.71° |
| 재질 | 25 컬러 슬롯 | **15 무채색 슬롯**(그레이 #B2~#C8, 채널 스프레드 0, sRGB8 178~200 비 1.124): p3_skin #BEBEBE·eye_light/stud #C8C8C8·eye_iris/lips #B8B8B8·feature/hair_fine #B4B4B4·eye_pupil/hair #B2B2B2·knit #B6B6B6·coat #BEBEBE | 노멀맵 2장 공유 |
| 텍스처 | build_clay_height 0.24/0.13·fiber | 동일 함수·계수 유지(2장 임베드, 텍스처 2 공유) | pbr_prims 10 |

## 4. 수치 (GLB 직접, `run/measure_clay_p3_rena.out`)

| 지표 | 값 | 해석 |
|---|---|---|
| faceW(정면 폭) / coatShoulderW | 0.2658 m / 0.742 m = **0.358** | P2 흉상 0.526·P2 베이스라인(B1 proxy) 0.629 대비 감소(자연 비례 방향) |
| headH | 0.3666 m | P2 0.53 |
| eye eyeW/faceW · IPD/faceW · gap/eyeW | 0.176 · 0.447 · 1.546 | P2 r2 0.230·0.376·0.636 (눈 작아짐) |
| mouthW/faceW | 0.265 | P2 0.389 |
| 귀 earH/faceW · earW(X) · earDepth(Z) · earTopAboveEye/faceW | **0.284** · 0.016 m · 0.034 m · 0.053 | earH 0.0756 m, 돌출 0.0051 m, **gap −0.0109 m(매립)** |
| 목 midRing 지름/faceW · 노출 | 0.1292 m / 0.486 · **0.0584 m**(exposed/lowerFace 0.318) | P2 0.414·0.0429 |
| 어깨 코너(코트 상단 프로파일) | shoulderPoint x 0.295, inner 14.0°, outer 44.71°, cornerTurn **30.71°**, fixedIntervalDrop 0.03 m | 1차 보고값 |
| 코(일체형) 미드라인 정점 프로필 | 24정점, tip y 0.8006·frontZ 0.1728, 얼굴 기준면 0.1235, **protrusion 0.0493 m(0.185 faceW)**, 빌더 analytic 돌출 0.02391 m, 2mm 스텝 최대 0.0029 m, **연속 true**, 정점 간 최대 스텝 0.0105 m(y 0.7835, 팁→밑면 회전부) | 브릿지→팁: 0.139→0.1425→0.1464→0.1534→0.158→0.160→0.1617→0.1636→0.165→0.1661→0.1667→0.1668→0.1672→0.1694→**0.1728(팁)**→0.160(밑면) — 단조 연속 |
| 헤어 캡 표면 골 | 시트 2파트(hair_cap·hair_curtain), 굵은 록 파트 0, fine 23가닥; crown-back 밴드 감쇠 진폭 **5.67 mm**, 피크 4(az 3° 빈 37개 ≈111° 구간) | 흐름 골 표면 변위 존재 |
| 무채색 | 재질 15, 채널 스프레드 0, sRGB8 178..200, 값 비 1.124 | 파트 간 명도 차 ~10% 내외 |
| 구조 | nodes 1·mesh 1·prims 15·mats 15·images 2·textures 2·pbr_prims 10·metaPrimGate OK(15 pairs) | 단일 메시 |
| grain | clay_normal meanB 250.21 p50 14.54° · fiber_normal 243.4 p50 22.61° | P2 공유 노멀맵과 동일 통계 |

## 5. 항목별 판정 (PNG 4장 실열람 — 라운드 A 1회, 추가 수정 없음)

| # | 판정 항목 | 판정 | 관찰 |
|---|---|---|---|
| 1 | 실루엣·비례 (큰 머리 탈피) | **부분 통과** | 머리가 작아져(faceW/coatW 0.358) 자연 비례 방향. 단 머리 축소 후 카울 롤 2겹이 과대한 도넛(타이어)처럼 보이고 목 노출 5.8cm로 길어 보여 목-카울 경계가 어색. 어깨·소매 실루엣은 기존 그대로(각진 소매 상단). |
| 2 | 헤어 흐름·사이드 파트 | **부분 통과** | 캡의 사이드 파트·곡선 헤어라인·흐름 골(빗질된 클레이 결)은 front/34에서 잘 읽힘. 단 ① 캡과 긴 커튼의 이음이 후면·측면에서 뚜렷한 수평 단차(두 겹 후드처럼 보임) ② 커튼이 종 모양 판으로 뻣뻣하고 S-웨이브가 약함 ③ 끝단·옆 잔가닥이 전면·측면에서 얇은 철사 고리처럼 튀는 부위(템플 스트랜드) ④ "가는 가닥들의 모음"보다 골 있는 판 인상. |
| 3 | 귀 가시성 (front/34) | **미달(부분)** | 3/4·측면에서 귀 굴곡 판(헬릭스 림·concha·귓불)과 작은 스터드가 읽힘(정면 5mm 실루엣 돌출·스터드 점). 그러나 **정면에서는 판이 edge-on이라 귀 형태가 사실상 보이지 않고**, 옆머리(캡 측면)가 귀 위를 덮는 구도로 "정면에서 귀와 스터드가 보이는 컷" 요구에 못 미침. |
| 4 | 코 측면 연속성 | **통과** | 측면 프로필에서 브릿지→팁이 단차·독립 볼 없이 연속 곡선, 뚜렷한 콧대와 둥근 팁, 밑면 곡선 부드러움. 미드라인 정점 프로필 단조·연속(max step 2.9mm/2mm). 렌더상 돌출 강도는 중간(과하지 않음). |
| 5 | 표정 중립성 | **통과(관찰)** | 평평한 눈썹(안쪽 기울임 없음)·작은 닫힌 미소·얇은 눈꺼풀로 중립~온화. 관찰: 눈꺼풀이 덮어 눈이 가늘고 졸린 인상, 눈·동공 판독 약함. |
| 6 | 무채색·텍스처 공유 | **통과** | 전 파트 뉴트럴 그레이(채널 스프레드 0, 178~200), 노멀맵 2장 슬롯 공유(이미지 2·텍스처 2, 복제 없음), 그레인 가시. |

- **달라진 점/특징 3줄**
  1. **비례**: 머리를 P2 대비 약 2/3 축소(faceW 0.390→0.266, faceW/coatW 0.358)해 큰 머리 인상을 벗어남 — 목 0.129 m·노출 5.8cm로 재설정.
  2. **코·귀 구조 교체**: 분리 코 파트를 없애고 head 일체형 nose_sculpt(연속 프로필·뚜렷한 콧대)로, 다부품 귀를 한 장의 굴곡 판+스터드로 교체.
  3. **헤어 방식 교체**: 록 튜브 93파트 → 밀착 캡(사이드 파트·흐름 골) + 가슴까지 커튼(느슨한 웨이브·물결 끝) + 가는 잔가닥 23개. 단 캡↔커튼 이음 단차와 정면 귀 비가시는 후속 판정 대상.
- **사용자 판정 필요(미달·부분 항목)**: 항목3(정면 귀 가시성)은 작업자 기준 미달, 항목1·2는 부분 통과(카울 과대·캡↔커튼 단차·커튼 뻣뻣함·잔가닥 철사감). 이번 빌드+프리뷰는 프로토타입 라운드 A 1회이며 **임의 2차 수정을 하지 않았다**.

## 6. 미확인·한계

- **전체 인상·닮음·채택 여부**: 사용자 시각 판정 전용 — 미확인. 채색 적용·구리 헤어 팔레트·정호·커플 조립은 범위 밖(미실시).
- 실물 사진은 메인 전달 전사 텍스트만 사용(private 폴더 미열람·사진 미복사).
- 헤어 "가는 가닥들의 모음" 질감은 표면 골+잔가닥 23개로 근사 — 실제 다발 분리 메시 아님, 캡↔커튼 이음 단차 있음.
- 정면 귀 가시성 미달(판이 옆면이라 edge-on) — 후속 라운드에서 귀 전방 기울기·측면 헤어라인 조정 필요 후보.
- 카울 롤 2겹이 머리 축소 대비 과대해 보임(코트·소매는 기존 프로파일 유지).
- 1뷰·1조명·무채색 기준만 확인(타 조명·채색·애니메이션 미검증).
- 아티팩트(`run/clay_p3_*`·`artifacts/clay_p3/`)는 gitignore 비추적.

## 7. 사용자 시각 승인 (라운드 A 시점 기록 — 최신은 §10 라운드 B)

**사용자 시각 승인 대기** — 아래는 사용자 판정 항목이며 작업자 판정이 아니다. 대상: r3가 아닌 **P3 라운드 A 4뷰**(`stage3/artifacts/clay_p3/rena_proto/{front,view34,side,back}_1080p.png`).

| # | 질문 | 사용자 판정 |
|---|---|---|
| ① | 실루엣·비례가 자연 비례(X 방향)로 읽히는가 (큰 머리 탈피) | 대기 |
| ② | 헤어 흐름이 실물 사진 관찰(사이드 파트·긴 길이·느슨한 웨이브·가는 가닥·귀 뒤로 넘김)과 비슷한가 | 대기 |
| ③ | 측면 코가 뚜렷한 콧대의 연속 곡선으로 읽히는가 | 대기 |
| ④ | 표정이 중립~온화한가 (안쪽 기운 눈썹·과한 미소 없음) | 대기 |
| ⑤ | 귀(정면/3·4)·스터드 가시성 | 대기 |

- 사용자 승인 전에는 완료로 표기하지 않는다. 미달·부분 항목(§5)은 수정 없이 보고만 한다.

## 8. 검증 명령

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena.py   # 2회 md5 동일: 4dd69ae997e6e41153606b65b71dc0a0, checks 25/25
node tools/measure_clay_p3_rena.mjs > run/measure_clay_p3_rena.out
bash smoke_teaser_clay_p3_rena.sh   # 마지막 줄 CLAY P3 RENA PROTO SMOKE OK
md5 -q assets/teaser/clay/jeongho/jeongho_clay.glb assets/teaser/clay/rena_clay.glb assets/teaser/body/jeongho_body.glb assets/teaser/body/lena_body.glb assets/teaser/clay_p2/r3/jeongho/jeongho_clay.glb assets/teaser/clay_p2/r3/rena/rena_clay.glb
```

## 9. 라운드 B — 사용자 승인 표적 보정 1회 (2026-12-22)

- **승인 근거**: 사용자 승인 **라운드 B 1회**. 방식 유지(일체형 코·캡/커튼 헤어·단일판 귀·무채색), 범위는 Reviewer 목표값 6개로 한정. 수치 선검증 후 프리뷰 1회만 실시, 미달 시 추가 수정 없이 중단·보고(Round C 금지).
- **백업**: `stage3/run/backup_p3_rena_a_v1/` — A 빌더·measure·씬·스모크·본 문서(A 시점)·A build_meta + `md5.txt`·`md5_glb.txt`(A GLB+원본4+P2 r3). 복사본 md5 1:1 일치 확인. A 산출(`rena_proto.glb` md5 `4dd69ae997e6e41153606b65b71dc0a0` 등) 무변경.
- **산출(B 전용)**: `stage3/assets/teaser/clay_p3/rena_proto_b/{rena_proto_b.glb,build_meta.json,README.md}` — GLB md5 **`e48ab41daaea9bfff71e8f42ebe6080c`**, 6,635,688 B, verts 32,166, tris 46,016, prims 15, materials 15, images 2/textures 2 공유, pbr_prims 10, height 1.0951, 자체 검사 25/25, **빌드 2회 md5 동일**. 신규 `scenes/teaser_clay_p3_rena_proto_b.js`, `smoke_teaser_clay_p3_rena_b.sh`, `tools/measure_clay_p3_rena_b.mjs` → `run/measure_clay_p3_rena_b.out`(37줄, tolBand 없음, md5 `804b9ab3cff77447660244457b5e218e`), 아티팩트 `artifacts/clay_p3/rena_proto_b/`.

### 9.1 목표값 대비 전후 수치 (A → B, `run/measure_clay_p3_rena_b.out`)

| # | 목표(Reviewer) | A 실측 | B 실측 | 판정 |
|---|---|---|---|---|
| 1 | HEAD 0.160/0.190/0.225, faceW/coatW≈0.43 | HEAD 0.132/0.156/0.195, faceW/coatW 0.358 | HEAD **0.160/0.190/0.225**, faceW 0.3222 / coat 0.742 = **0.434** | 충족 |
| 2 | 목 노출 0.035~0.042·중간 지름 A 유지·카울 외폭 A−20%±2%p | 노출 0.0584, 지름 0.1292, 카울 외폭 0.4614 | 노출 **0.0398** (chin 0.647−collarTop 0.6072), 지름 **0.1292**, 카울 외폭 **0.3692** (ratio 0.800) | 충족 |
| 3 | 캡↔커튼 접선 연결·S웨이브 0.020+0.009·하단 띠 실제 틈>0·상부 단일 시트·잔가닥 밀착 | 수평 단차, 웨이브 0.012+0.006, 단일 시트, 템플 고리 | 커튼 상단을 캡 림(hairline pol+cap_off)에 접속(외피 연속), 웨이브 **0.020+0.009**, 상부 단일 시트(t≤0.72)+하단 10띠(간격 0→1.6°·위상/길이 스태거), **하단 실측 띠 8·틈 7·최소 1.10°(≈5.5mm)·평균 1.57°·최대 3.70°**, 잔가닥 25개 표면 밀착(+0.0006~0.0024, 끝 +0.004~0.006) | 수치 충족(시각 판정은 9.3) |
| 4 | 귀 전방 회전 25~35°, EAR_X≈0.99·HEAD_RX, 돌출 0.010~0.014·gap≤0 | 회전 0°, EAR_X 0.97·RX, 돌출 0.0051, gap −0.0109 | 회전 **30°**, EAR_X **0.990·HEAD_RX(0.1584)**, 돌출 **0.0133**, gap **−0.0169**(매립), earH/faceW 0.272 | 충족 |
| 5 | eyeW/faceW 0.20~0.21, 개구 높이 +20%, 눈썹·미소 유지 | eyeW/faceW 0.176, eyeH 0.0330 | eyeW/faceW **0.204**(eyeW 0.0658), eyeH **0.0399** (+20.9%), 평평 눈썹·작은 미소(반폭 0.043) 유지 | 충족 |
| 6 | 브릿지 최대 0.0142→0.017, 팁 증폭 금지, 2mm 스텝 연속 유지 | 브릿지 0.0142·팁 0.0128, 연속 true | 브릿지 **0.017**(0.0050+0.0120·u^1.05)·팁 0.0128 유지, **연속 true**(2mm 스텝 최대 0.00262 m, analytic 돌출 0.02553 m; 미드라인 정점 스텝 최대 0.0112 m: 팁→밑면) | 충족 |

- 보조: 기존 흐름 골 유지(crown-back 감쇠 진폭 6.44mm·피크 4), 무채색 15슬롯(178..200, 비 1.124), 구조 nodes 1·prims 15·images 2·textures 2·metaPrimGate OK(15 pairs), 어깨 코너 cornerTurn 30.71°(코트 유지).

### 9.2 파라미터 전후 (A → B)

| 항목 | A | B |
|---|---|---|
| 머리 | RX/RY/RZ 0.132/0.156/0.195 | **0.160/0.190/0.225**(RZ_BOT 0.88, HEAD_C 0.845 유지). 특징 좌표 HEAD_C 상대값은 SZ/SX/SY(1.154/1.212/1.218) 비례 스케일 |
| 목·카울 | 카울 0.092/0.146/0.180(z 0.596/0.536/0.492), 노출 0.0584 | 카울 **0.0736/0.1168/0.1440**(마이너 0.016/0.044/0.0336, inner z 0.592) −20%, 노출 0.0398. 목 프로파일(0.0700/0.0672/0.0660/0.0682/0.0700) 유지 |
| 코 | 브릿지 0.0050+0.0092·u^1.05, 팁 0.0128, 폭×1 | 브릿지 **0.0050+0.0120·u^1.05**, 팁 0.0128 유지, 폭 SX 스케일 |
| 귀 | 회전 0°, EAR_X 0.97·RX, EAR_H/W 0.038/0.017, 두께 0.0034+0.0072 | **회전 30°**(ear_pt3), EAR_X **0.99·RX**, EAR_H/W 0.044/0.020, 두께 0.0030+0.0062, 스터드 r 0.0036(회전 좌표계) |
| 헤어 | 커튼 top z_top≈0.88·r_head 근사(단차), 웨이브 0.012+0.006, 단일 시트 58×30, 잔가닥 23(템플 고리) | 커튼 top=캡 림 접속(r_top−half thick로 외피 일치), 웨이브 **0.020+0.009**, 상부 단일 시트(44×18)+하단 **10띠**(각 5열×12행, 간격 0→1.6°, 위상 0.55·b+0.3sin, 길이 ±0.020), 잔가닥 25 표면 밀착 |
| 눈·눈썹·입 | 눈 흰자 0.0265×0.0082×0.0165·홍채 0.0118·동공 0.0052·매립 0.0040, 눈썹 0.020+0.070u·r 0.0034→0.0022, 미소 반폭 0.036 | 흰자 **0.0375×0.0105×0.0200**·홍채 0.0161·동공 0.0070·림 0.0195·매립 0.0046, 눈꺼풀 rx 0.0403/0.0352·cz ±0.0166, 눈썹 (0.020+0.070u)×1.21·r 0.0038→0.0025·오프셋 0.047, 미소 반폭 0.043·입술 0.0043/0.0058 |
| 코트·재질·텍스처 | 유지 | 무변경 |

### 9.3 라운드 B 4뷰 (1920×1080, `stage3/artifacts/clay_p3/rena_proto_b/`)

| 뷰 | 경로 | md5 | bytes |
|---|---|---|---|
| front | `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p3/rena_proto_b/front_1080p.png` | `abd6f87d1fb96e73e324ae5a2ae58427` | 816,731 |
| 34 | `.../rena_proto_b/view34_1080p.png` | `8481568f51d21c0a1d826e10f741eb01` | 761,189 |
| side | `.../rena_proto_b/side_1080p.png` | `3caaad2185928a7f9eecac9edc304109` | 482,271 |
| back | `.../rena_proto_b/back_1080p.png` | `41b2d68c98beea971c6a1520fd689adb` | 693,013 |

- 스모크 `bash smoke_teaser_clay_p3_rena_b.sh`: 마지막 줄 **`CLAY P3 RENA PROTO B SMOKE OK`**, 4뷰 2회 렌더 md5 일치+FIXED_MD5 일치, 1920×1080, 4뷰 구분, prim gate 15 pairs meta==GLB, `render_ms=657/680 texture_bytes=44362408 cap=134217728`(프로토 단독 로그, 동등성 게이트 아님). 불변: 원본4·P2 r1/r2/r3·P3 A(`4dd69ae9…`) md5 유지.

### 9.4 라운드 B 항목별 판정 (PNG 4장 실열람 — 프리뷰 1회, 추가 수정 없음)

| # | 항목 | A | **B 판정** | 관찰 |
|---|---|---|---|---|
| 1 | 실루엣·목/카울 | 부분 통과 | **통과(개선)** | 머리 확대로 비례 자연화(0.434), 카울 −20%·목 노출 3.98cm로 균형. 관찰: 카울 2겹 도넛 인상 잔존, 하단 커튼 끝이 어깨 위에서 날개처럼 벌어져 실루엣에 얹힘. |
| 2 | 헤어 흐름·이음·하단 분할 | 부분 통과 | **부분 통과(미달 요소 기록)** | 캡↔커튼 수평 단차 **제거**(후면 연속), S웨이브 확대, 하단 띠 실제 틈·위상차 확보, 템플 철사 고리 제거. **미달 요소**: 하단 띠 끝이 뻣뻣한 사각 탭/날개처럼 어깨·등 높이에서 수평으로 벌어지고 잘린 끝 인상 — 느슨하게 가늘어지는 자연스러운 웨이브 끝("끝은 느슨하게 웨이브지며 자연스럽게 가늘어진다")에 못 미침. |
| 3 | 귀 가시성(front 포함) | 미달(부분) | **통과(해소)** | 30° 전방 회전으로 3/4·측면에서 귀 판 윤곽·concha·스터드가 분명히 읽힘, 정면에서도 좌우 귀 판 끝 윤곽과 스터드가 머리 옆으로 보임(헤어에 안 가림·5mm대 실루엣+판 기울기). |
| 4 | 코 측면 연속 | 통과 | **통과(강화)** | 측면 프로필에서 콧대가 뚜렷해지고 팁까지 단차·독립 볼 없이 연속 곡선. 수치 연속 true. |
| 5 | 표정 중립 | 통과(관찰) | **통과** | 눈 확대·개구 +20%로 A의 졸린 인상 완화, 평평한 눈썹·작은 미소로 중립~온화 유지. 관찰: 눈꺼풀 비중은 여전히 높음. |
| 6 | 무채색·텍스처 공유 | 통과 | **통과** | 15슬롯 그레이(178..200), 노멀맵 2장 공유. |

- **달라진 점 3줄 (A → B)**:
  1. **비례·목/카울**: 머리 0.160/0.190/0.225로 확대(faceW/coatW 0.358→0.434), 카울 롤 20% 축소·목 노출 5.84→3.98cm로 균형 — 큰 머리/긴 목/과대 카울 인상 해소.
  2. **귀·코·눈**: 귀 판 30° 전방 회전·외측 돌출 0.0133m로 **정면에서도 귀·스터드 가시**(A 미달 해소); 콧대 최대 0.017·팁 유지로 측면 콧대 뚜렷; eyeW/faceW 0.204·개구 +20%로 눈 인상 개선.
  3. **헤어**: 캡↔커튼 이음 연속화·S웨이브 0.020+0.009·하단 10띠 실제 틈(최소 5.5mm)·잔가닥 밀착. 단 하단 띠 끝이 어깨 높이에서 뻣뻣한 사각 탭/날개처럼 보여 항목2 부분 미달.
- **중단·보고**: 라운드 B 프리뷰 1회 결과 항목2의 하단 띠 끝단 형태가 미달 요소로 남았다. **Round C는 금지이며 추가 수정·재렌더를 하지 않는다.** 나머지 5개 항목은 통과(항목3 미달 해소 포함). 최종 채택 여부는 사용자 판정 대기.

## 10. 사용자 시각 승인 (B 기준, 대기)

**사용자 시각 승인 대기** — 대상: **라운드 B 4뷰**(`stage3/artifacts/clay_p3/rena_proto_b/{front,view34,side,back}_1080p.png`). A 4뷰(`rena_proto`)는 보존.

| # | 질문 | 사용자 판정 |
|---|---|---|
| ① | 실루엣·비례·목/카울이 자연스러운가 | 대기 |
| ② | 헤어 흐름·이음·하단 분할이 실물 관찰(사이드 파트·긴 길이·느슨한 웨이브·가는 가닥·귀 뒤로 넘김)과 비슷한가 — 하단 띠 끝 형태 포함 | 대기 |
| ③ | 정면·3/4·측면에서 귀와 스터드가 보이는가 | 대기 |
| ④ | 측면 코가 뚜렷한 콧대의 연속 곡선인가 | 대기 |
| ⑤ | 표정이 중립~온화한가 | 대기 |

- 사용자 승인 전에는 완료로 표기하지 않는다. 항목2 부분 미달은 주장 완화 없이 기록하며, 추가 라운드(Round C)는 없다.

## 11. 라운드 B 검증 명령

```sh
cd stage3
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p3_rena.py   # B 2회 md5 동일: e48ab41daaea9bfff71e8f42ebe6080c, checks 25/25
node tools/measure_clay_p3_rena_b.mjs > run/measure_clay_p3_rena_b.out
bash smoke_teaser_clay_p3_rena_b.sh   # 마지막 줄 CLAY P3 RENA PROTO B SMOKE OK
md5 -q assets/teaser/clay_p3/rena_proto/rena_proto.glb assets/teaser/clay_p3/rena_proto_b/rena_proto_b.glb
```
