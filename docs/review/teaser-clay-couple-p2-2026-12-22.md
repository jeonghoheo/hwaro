# 티저 클레이 커플 P2-2 구현 라운드 1·2 검수 — 부위별 primitive 분리형 재조형 (r1/r2)

- 기준일: 2026-12-22
- 상태: **P2-2 라운드1·2 + 사용자 승인 B안 예외 라운드 r3(귀 표적 1회) 완료 · 정호 체크리스트 1~6 r3 기준 통과(항목2 해소) · 레나 항목2(귀 형태) r1·r2·r3 연속 미달 → 레나 중단·보고 유지(예외 라운드 소진, r4 금지) · 사용자 시각 승인 대기 · 완료 확정 아님**
- 워크트리: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple` (브랜치 `feat/teaser-clay-couple`, main `1eff9e7`, 미커밋 — 커밋·푸시 없음)
- 정본: `docs/design/teaser-clay-couple-rebuild-plan.md` §6.1 슬롯 계약·§6.2 게이트·§7 카운트/롤백
- 범위: 신규 파일만(백업·P2 빌더 2·clay_p2 r1/r2 자산·P2 프리뷰 씬·P2 스모크·P2 측정 도구·본 문서). 원본 GLB 4·기존 빌더/씬/스모크·`stage3/src/**`·기존 문서 무수정.

## 1. 게이트 한눈에

| 게이트 | 결과 | 근거 |
|---|---|---|
| S0 백업 | 통과 | `stage3/run/backup_p2_v1/` 원본 GLB4·build_meta3·빌더2·scene·smoke·measure3·문서3 + `md5.txt`, 원본 대조 불일치 0 |
| S1 사본 동일성 | 통과 | 사본 빌드 GLB md5 = 원본 (정호 `5a783149…`, 레나 `e33d4916…`) |
| S2 슬롯 분리 기하 동일 | 통과 | prim 14→24(정호)·15→25(레나), triangles 78,500/74,748 동일, vertex multiset 동일 |
| S3 build_meta prims[] | 통과 | `{name,index,material,triangles}` 기록, `prim_count` 24/25, images 2·textures 2 공유 |
| S4 형태 수정 | 통과 | r1·r2 빌더 자체 검사 26/26 통과 (아래 §3) |
| S5 결정성 | 통과 | r1/r2 각각 2회 빌드 GLB md5 동일 + prim별 md5 24/24·25/25 동일 |
| S6 프리뷰 스모크 | 통과(기술 검증) | r1·r2·r3 `CLAY P2 SMOKE OK`, 9컷×2회 렌더 md5 일치(각 라운드 고정 md5 포함), 1920×1080, 9컷 구분. 체크리스트 최종 상태는 별도(아래 체크리스트 행) |
| S7 측정 도구 | 통과 | `stage3/tools/measure_clay_p2.mjs` → `run/measure_clay_p2.out`(r2), `run/measure_clay_p2_r1.out`(r1 보존), tolBand 없음 |
| S8 문서 | 통과(검수 F1 정정 반영) | 본 문서 — §4 레나 항목2 r2 미달·중단·보고 기록 |
| 체크리스트(정호) | 통과(r3 기준) | 항목 1~6 r3 통과 — 항목2 r3 해소(귀 내측 이동: gap −0.0106m·돌출 0.0561m, 3/4·측면 C 헬릭스/대이각/귓불 유지) |
| 체크리스트(레나) | **중단·보고** | 항목2 r1·r2·r3 연속 미달(정면 귀 비가시 지속) → 레나 중단·보고 유지(예외 라운드 r3 소진, r4 금지). 항목 1·3·4·5·6은 r3 통과(항목3 회귀 없음) |
| S9 조립 texture_bytes | 통과 | `texture_bytes=63888720 == 63888720` (cap 134217728, shadow 없음), 조립 컷 육안 기록 §6 |
| 원본 불변 | 통과 | 정호 흉상 `5a78314921c821a47195d180238dea90` · 레나 흉상 `e33d491621160224187270d2cb42e4b2` · 정호 바디 `499e21407feb177ebfb76efb23c65631` · 레나 바디 `7f516708f633ede57015832f00d19d58` |
| 엔진 수정 | 없음 | `git status --short` 추적 파일 무변경(모두 `??` 신규), `stage3/src/**` diff 0 |

- 카운트: 첫 성공 스모크 프리뷰(r1) = 내부 1회차, r2 = 2회차(상한 소진). 스모크 내부 2회 렌더는 결정성 검증이며 회차 아님. 사용자 반려 카운트 0(신규).
- 사용자가 지적한 이전 반려 사유(코/인상/머리카락/귀/몸 각짐/목 두꺼움)에 대응하는 형태 수정을 r1에서 적용했고, r1 체크리스트 미달 2건(정호 항목5, 레나 항목2)에 대해 r2에서 인물별 1회 수정했다. 결과: 정호 항목5는 r2 통과(해소), **레나 항목2는 r2에서도 미달 — r1·r2 연속 2회 미달로 계약 §6.2·§7에 따라 레나 중단·보고(부품별 재시작·라운드3 금지)**.

## 2. 산출물 경로·md5

### 2.1 GLB/build_meta (모두 신규 경로, 원본 덮어쓰기 없음)

| 회차 | 인물 | 경로 | md5 | bytes | verts | tris | prims | images/textures | pbr_prims | height |
|---|---|---|---|---|---|---|---|---|---|---|
| r1 | 정호 | `stage3/assets/teaser/clay_p2/r1/jeongho/jeongho_clay.glb` | `3b9131c64202772d0e690ca9134c25fd` | 7,768,252 | 60,574 | 81,940 | 24 | 2/2 | 19 | 1.2937 |
| r1 | 레나 | `stage3/assets/teaser/clay_p2/r1/rena/rena_clay.glb` | `cddb83da52165c519d323d9e0842e21e` | 7,648,576 | 57,941 | 76,204 | 25 | 2/2 | 17 | 1.2234 |
| r2 | 정호 | `stage3/assets/teaser/clay_p2/r2/jeongho/jeongho_clay.glb` | `fd31232696d1467001917f0dd732d491` | 7,768,252 | 60,574 | 81,940 | 24 | 2/2 | 19 | 1.2937 |
| r2 | 레나 | `stage3/assets/teaser/clay_p2/r2/rena/rena_clay.glb` | `d928f572e32047020ce256633674131e` | 7,628,016 | 57,425 | 75,532 | 25 | 2/2 | 17 | 1.2234 |

- 두 빌더 자체 검사 26/26 통과(`checks=26_all_pass`), 텍스처 공유: `structure: nodes=1 meshes=1 prims=24/25 materials=24/25 images=2 textures=2 normalTextureIndices=[0,1] imagesShared=true`.
- build_meta prim 표(r2): 정호 24 prim(0 head, 1–2 ear_skin_L/R, 3–4 ear_concha_L/R, 5 neck, 6 eye_sclera, 7 eye_iris, 8 eye_pupil, 9 glasses, 10 lid, 11 brow, 12 lips, 13 hair_front_black, 14 hair_front_highlight, 15 hair_side_black, 16 hair_back_black, 17 hair_fine_black, 18 hair_fine_highlight, 19 collar, 20 collar_knit, 21 collar_scarf, 22 outfit_rest, 23 outfit_button) / 레나 25 prim(0 head, 1 nose, 2–3 ear_skin_L/R, 4–5 ear_concha_L/R, 6 neck, 7 eye_sclera, 8 eye_iris_rim, 9 eye_iris, 10 eye_pupil, 11 eye_highlight, 12 lid, 13 brow, 14 lips, 15 freckles, 16 earring, 17 hair_front_copper, 18 hair_side_copper, 19 hair_back_copper, 20 hair_back_deep, 21 hair_fine_copper, 22 collar, 23 outfit_rest, 24 outfit_button).

### 2.2 프리뷰 PNG (1920×1080, `stage3/artifacts/clay_p2/`, gitignore 아티팩트)

r1 (`stage3/artifacts/clay_p2/r1/`, 첫 컷: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p2/r1/p2_jeongho_front.png`):

| 파일 | md5 | bytes |
|---|---|---|
| p2_jeongho_front.png | `806cd0229044896772080d1f8fbf454b` | 733,845 |
| p2_jeongho_34.png | `1f470ecce8dc9cc4b73ab79f5a209029` | 770,413 |
| p2_jeongho_side.png | `b6def8077c9a7b3b6050447a2e8bb648` | 657,253 |
| p2_jeongho_half.png | `e70141b2ecf59fb457d017df64653a7d` | 773,867 |
| p2_rena_front.png | `d47540eb14cf84517a49b419afa5ff7e` | 905,678 |
| p2_rena_34.png | `16007341b0b3a57468810c39d02279be` | 1,126,828 |
| p2_rena_side.png | `1fe9dab0d95dadaabca07c09ba2e7678` | 1,305,980 |
| p2_rena_half.png | `c7527f0b934585953f74bd09c47d63a4` | 876,463 |
| p2_assembly_pair.png | `533ed47022c60d3dff1a30846dd94e69` | 1,019,934 |

r2 (`stage3/artifacts/clay_p2/r2/`, 첫 컷: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p2/r2/p2_jeongho_front.png`):

| 파일 | md5 | bytes |
|---|---|---|
| p2_jeongho_front.png | `3cca61a02973261163e4458aab79e535` | 722,194 |
| p2_jeongho_34.png | `1ea92b0ec02660a757a76c3db66d1802` | 757,347 |
| p2_jeongho_side.png | `776c1800cbdd7b30fcd27816fe04fd68` | 641,933 |
| p2_jeongho_half.png | `a2182bbba48d4742d8738abdb191d811` | 765,127 |
| p2_rena_front.png | `85ffee468923a3384be1adcfb0a0df77` | 901,150 |
| p2_rena_34.png | `8cebf39060d8a22e6a5c933158012a38` | 1,129,161 |
| p2_rena_side.png | `040bb225b66659add488d3bbb9a5ddad` | 1,305,942 |
| p2_rena_half.png | `af06b52b15368b8f70ae9951219e455a` | 874,830 |
| p2_assembly_pair.png | `969648babb30027079a25eda4cd582d0` | 1,010,166 |

- 스모크: r1·r2 모두 frames 0..8 2회 렌더 md5 일치, 9컷 구분, DIMS OK(1920×1080), 마지막 줄 `CLAY P2 SMOKE OK`.
- 스모크 로그 계약: 4× GLTF 로드(P2 r2 흉상 2 + B1 바디 2), 9 프레임 로그, 조립 컷 keep/drop(정호 0..21 keep·22,23 drop / 레나 0..22 keep·23,24 drop), `CLAY11 toon=on bands=3 softness=0.5 clay=on wrap=0.56 grain=0.055 grainScale=16 rim=0.42`, `POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.18 bloom=0.46 threshold=0.6`, finish 패스 없음(aa=1), shadow map 없음. r2 `render_ms=1409/1437 texture_bytes=63888720 cap=134217728`.

### 2.3 신규/수정 파일 목록

- `stage3/tools/blender/build_clay_p2_jeongho.py`, `stage3/tools/blender/build_clay_p2_rena.py` (r1 → r2 파라미터·출력 경로 `clay_p2/r2`)
- `stage3/scenes/teaser_clay_p2_preview.js` (r2 GLB 경로로 갱신; r1 씬 동작 보존 위해 r1 경로 주석 기록)
- `stage3/smoke_teaser_clay_p2.sh` (r2 md5·prim 표·경로·`OUT=artifacts/clay_p2/r2`, r1 md5도 보존 검사)
- `stage3/tools/measure_clay_p2.mjs` (r2 경로)
- `stage3/run/backup_p2_v1/**`, `stage3/run/measure_clay_p2.out`(r2), `stage3/run/measure_clay_p2_r1.out`(r1 보존), 빌드 결정성 산출 `stage3/run/clay_p2_*`
- 본 문서 `docs/review/teaser-clay-couple-p2-2026-12-22.md`

## 3. S4 파라미터 변경표 (r1 + r2 델타)

| 항목 | 정호 v5f → P2 r1 | 정호 r2 | 레나 v5 → P2 r1 | 레나 r2 |
|---|---|---|---|---|
| 눈 | `EYE_X 0.102→0.086`, `EYE_SCALE 1.35`(x/z), 림 중심 `GLASSES_RIM_X=EYE_X`, 눈썹 x 0.044..0.134, 브리지 반폭 0.686·RIM_INNER_X | — | `EYE_CENTER_X 0.082→0.070`, `EYE_SCALE 1.35`, eye_socket relief 0.070/0.036, 눈썹 0.024..0.128·r 0.0062→0.0035, lash r 0.0026→0.0017 | — |
| 귀 | `EAR_SCALE 0.94→1.22`, `EAR_C (0.284,-0.046,0.900)`, 템플 훅 재계산 | — | `EAR_P2_SX/SY/SZ 1.20/1.15/1.35`, 반지름 1.15×, 스터드 1.15× | `EAR_P2_SX 1.20→1.45`(돌출 0.0215→0.0245), `HAIR_SIDE_WAY_01/02` 귀 높이 wrap y +0.024(귀 뒤로), `hair_fly` 템플 쌍 제거(고리형 잔가닥), hair 파트 95→93 |
| 코 | 팁 gaussian 0.0245/0.0235/0.0205→0.0205/0.0215/0.0225, 브릿지 amp 0.0075+0.0112·기울기 1.25, tip_blend 0.62·창 확대, 비익 ±0.0270·0.0100, 홈 −0.0030/±0.040 | — | bridge w 0.0074→0.0205 t^0.85, p 0.0028→0.0228 t^1.8, d 0.0048→0.0122, blend 0.0068; tip 0.0248×0.0205×0.0178; wing r 0.0084→0.0064·x 0.0320; columella 0.0100×0.0090×0.0060 | — |
| 목/칼라 | NECK_PROFILE −18%(0.0804..0.0787), top 0.730→0.720; 터틀넥 0.658/0.686·목도리 0.584/0.611·칼라 밴드 0.583 | 터틀넥 0.658→0.590·0.686→0.605, 목도리 0.584→0.560·0.611→0.585, 털 칼라 밴드 0.583→0.575 (노출 0.0212m) | NECK_PROFILE −20%(0.0898/0.0850/0.0830/0.0869) | — |
| 어깨 | PARKA_PROFILE 중간점 3개 삽입(0.207/0.466·0.191/0.494·0.171/0.514·0.149/0.531), ARM_PROFILE 전이행 +1 | — | COAT_PROFILE 중간점 3개 삽입(0.197/0.466·0.183/0.494·0.164/0.514·0.143/0.531), ARM_PROFILE 전이행 +2 | — |
| 헤어 | 뱅 폭 ×0.86·end 0.66/0.60→0.46/0.42, 크라운 end 0.26/0.24, fringe ×0.88·end 0.44/0.38, strand ×0.90·end 0.22/0.20, fine 8개 추가(strand_20..27), `TRIANGLE_BUDGET 80000→90000` | — | 크라운 폭 ×0.72·end 0.34/0.30, long ×0.90·end 0.40/0.30, mid ×0.90·end 0.36/0.30, side end 0.46/0.40, front ×0.92·end ×0.78, fine rib 8개 추가 | (`hair_fly` 제외분 반영, hair_fine_copper 7008→6336 tris) |
| grain | `0.17→0.24`, value_noise `0.10→0.13` | — | 동일 | — |

## 4. 체크리스트 판정표 (인물 × 항목 × 회차, 작업자 이진 판정 — PNG 9장 실열람)

전체 인상(캐릭터 인상·최종 느낌)은 **사용자 판정 전용** 항목으로 작업자 카운트에서 제외한다.

| # | 항목 | 정호 r1 | 정호 r2 | 레나 r1 | 레나 r2 |
|---|---|---|---|---|---|
| 1 | 측면 코끝 (연속 곡선·뭉툭 볼 없음·둥근 팁) | 통과 — 프로필 실루엣에 작은 둥근 팁, 브릿지→팁 단차 없음 | 통과 (동일) | 통과 — 미세한 둥근 팁, 볼 없음, 아래 곡선 부드러움 | 통과 (동일) |
| 2 | 귀 형태 (헬릭스 C·둥근 귓볼·적정 돌출) | 통과 — 정면 귀 윤곽+3/4·측면 C 헬릭스/대이각 판독, 돌출 0.070m 다소 큼 관찰·검수 이견 병기 | 통과 (동일, 관찰·검수 이견 병기 유지) | **미달** — 정면에서 헤어에 가려지고 귀 높이에 고리형 잔가닥(플라이어웨이) 돌출, 3/4에서 헬릭스 C·귓볼 판독 불가 | **미달(검수 F1 정정)** — 고리 제거·귀 x돌출 확대(1.20→1.45)로 3/4에서 귀 일부(진주 스터드·외곽 윤곽)가 보이나, 정면 귀 비가시(장발 가림)+3/4도 헬릭스 C곡선·둥근 귓볼 형태가 부분 가시에 그쳐 체크리스트 "정면·3/4에서 읽힌다" 미충족. r1 미달→r2 미달 = **연속 2회 미달 → 레나 중단·보고** |
| 3 | 록 간격·뾰족함 (틈·가는 스트랜드·테이퍼) | 통과 — 이마 경계 V 홈 3곳에서 피부 보임, 가는 하이라이트 스트랜드 혼재, 팁 뾰족. 관찰: 정수리 덩어리는 여전히 밀도 높음 | 통과 (동일) | 통과 — 록 사이 틈·가슴 앞 락 뾰족 끝·리브 라인 읽힘. 관찰: 귀 높이 고리형 잔가닥(항목2 r2에서 제거) | 통과 — 고리 제거로 실루엣 정리, 간격·테이퍼 유지 |
| 4 | 질감 (클레이 그레인 가시·과평탄/과거침 아님) | 통과 — 볼·이마 그레인 가시, 니트·파카 섬유 촉감 읽힘 | 통과 (동일) | 통과 — 얼굴 그레인·코트 촉감 가시 | 통과 (동일) |
| 5 | 목 (지름·노출 균형·칼라 가림 과다 없음) | **미달** — 터틀넥 상단(0.712)이 턱끝(0.651)을 덮어 정면·반신에서 목 피부 노출 0, 목 지름 판독 불가 | 통과 — 터틀넥·목도리·칼라 하강으로 목 피부 노출 0.0212m, 굵기/길이 균형, 칼라 가림 정상 | 통과 — 목 노출 0.0429m, 지름 −20% 후 균형 | 통과 (동일) |
| 6 | 몸·어깨 실루엣 (급꺾임 없음·곡선 연속) | 통과 — 반신에서 칼라→어깨→소매 곡선 연속, 급꺾임 없음 | 통과 (동일) | 통과 — 민트 코트 어깨 곡선 연속(소매 블렌드) | 통과 (동일) |
| 별도 | 전체 인상 (사용자 판정 전용) | — | — | — | — |

- 연속 미달 카운트: 정호 항목5 = r1 미달 → r2 통과(해소). **레나 항목2 = r1 미달 → r2 미달 = 연속 2회 미달 → 계약 §6.2(연속 미달 판정 단위)·§7(중단 조건)에 따라 레나 중단·보고. 레나 부품별 재시작·라운드3 금지.** 정호는 중단 사유 없음(r2 통과 유지).
- **r3 예외 라운드(사용자 승인 B안) 판정은 §14**: 정호 항목2 = r3 해소(통과), 레나 항목2 = r3에서도 미달(연속 미달 지속 → 레나 중단·보고 유지, r4 금지).

### 달라진 점 3줄 (r1 → r2)

1. **정호 목·칼라**: 터틀넥 2겹 롤과 네이비 목도리 루프, 털 칼라 밴드를 아래로 내려(롤 z 0.686/0.658→0.605/0.590 등) 턱 아래 목 피부가 약 2.1cm 노출됨 — r1의 "목 완전 가림" 해소.
2. **레나 귀**: 귀 x돌출 1.20→1.45(돌출 0.0215→0.0245), 얼굴 옆 레이어 락의 귀 높이 경로를 귀 뒤로 이동(y +0.024)해 3/4에서 귀 윤곽·진주 스터드가 읽힘.
3. **레나 헤어 정리**: 정면 귀 높이에 고리처럼 튀어나오던 플라이어웨이 템플 쌍을 제거(hair 파트 95→93, hair_fine_copper 7008→6336 tris) — 실루엣의 인공 고리 제거. 정호는 r2에서 목 주변 외 무변경.

## 5. r2 사유와 수정 범위

- r1 체크리스트 미달 2건: 정호 항목5(칼라 가림 과다로 목 노출 0), 레나 항목2(귀 형태가 헤어·고리형 잔가닥에 가려 판독 불가).
- r2는 해당 인물만 1회 수정(§3 r2 열), 신규 경로 `stage3/assets/teaser/clay_p2/r2/`에 산출, r1 자산·r1 아티팩트 보존. 스모크 재실행(2회 렌더 결정성·md5·texture_bytes 재검증) 후 재판정.
- 정호 r2 md5 `fd31232696d1467001917f0dd732d491`(2회 빌드 동일), 레나 r2 md5 `d928f572e32047020ce256633674131e`(2회 빌드 동일).
- **r2 재판정 결과(검수 F1 정정 반영)**: 정호 항목5 통과(해소) / **레나 항목2 미달** — r2 주관 판정을 미달로 바로잡음(근거: 정면 귀 비가시+3/4 부분 가시로 "정면·3/4에서 읽힌다" 미충족). 레나는 r1·r2 연속 2회 미달로 중단·보고 상태이며 라운드3(추가 형태 수정)은 계약상 금지.

## 6. S9 조립 컷·이음 육안 기록 (진단 전용, 게이트 컷 아님)

- 컷: `p2_assembly_pair.png` (r2 `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p2/r2/p2_assembly_pair.png`, md5 `969648babb30027079a25eda4cd582d0`; r1 `…/r1/p2_assembly_pair.png`, md5 `533ed47022c60d3dff1a30846dd94e69`).
- PLACE는 신규 씬에서만 `tools/measure_clay_p2.mjs`로 재도출(기존 `teaser_clay_couple_scene.js` 무수정): neckBase `(0, 0.545, -0.005)` + body build_meta seam → 정호 `[0, 0.93110, -0.09419]`, 레나 `[0, 0.79089, -0.08821]` (scale 1, yaw 0). 기존 씬 상수와 동일값(목 베이스 중심·z 불변).
- 로그: `render_ms=1409/1437 texture_bytes=63888720 == 63888720 (cap=134217728, shared textures; no shadow map)`, `TEASER P2 FRAME t=8 shot=assembly_pair cut=assembly draws=50 bustDraws=45 bodyDraws=4`.
- 육안(r2 조립 컷, PNG 실열람): 정호 — 목 피부 기둥이 터틀넥·목도리·털 칼라 안으로 자연스럽게 들어가고 B1 상단과의 틈·구멍·머리 관통 없음; B1 어깨(연올리브)와 흉상 칼라(짙은 양털·네이비 목도리)가 겹침 허용 구간 안에서 겹치며 이중 몸통 없음. 레나 — 목이 크림 카울 안으로 들어가고 카울이 B1 민트 어깨 상단을 덮음, 틈·관통·이중 칼라 없음; 진주 스터드·귀 일부 가시.
- 관찰(결함 아님·기록): 조립 컷에서 정호 흉상의 짙은 올리브 파카(outfit_rest 제외로 미표시)와 B1 상단 색 차이, 레나 가슴 앞 락이 B1 어깨 위로 드레이프되어 색 경계가 보임 — 조립 컷은 이음 검증 전용이며 게이트 판정에는 사용하지 않음.

## 7. 계약 대비 편차 (메인 결정 수용 기록)

1. **outfit_rest 단독컷 포함**: 계약 표(§6.1)는 outfit_rest를 "조립컷용. 흉부 단독컷에서는 제외"로 적었으나, 구현은 **흉부 단독 4컷에 outfit_rest(+outfit_button)를 포함**(어깨 실루엣·소매·파카/코트 프로파일을 판정하기 위함)하고 **조립컷에서만 outfit_rest·outfit_button을 제외**한다(중복 몸통 방지, collar 계열은 양쪽 모두 유지). 메인 결정 (a)로 수용됨.
2. **추가 prim(계약 표에 없는 부위)**: 정호 `glasses`(clay_glasses, 기존 clay_pupil 파라미터 복제 — eye_pupil prim과 분리해 눈 측정 오염 방지), `collar_knit`·`collar_scarf`(같은 collar 부위의 다른 재질), 레나 `eye_highlight`(clay_eye_hi, 기존 clay_pearl 복제 — earring과 분리), `earring`(clay_pearl), 양쪽 `outfit_button`(clay_button). 메인 결정 (b)로 build_meta 기록대로 인정됨. 그 외 계약 이름 고정 prim(head/nose/ear_skin_L·R/ear_concha_L·R/neck/eye_sclera/eye_iris(+rim)/eye_pupil/lid/brow/lips/freckles/hair_front·side·back·fine×색상/collar/outfit_rest) 준수.
3. 정호 코는 계약대로 head 변형장 통합 유지(별도 nose prim 없음), 레나만 `nose` prim.
4. 정호 `TRIANGLE_BUDGET` 80,000→90,000(추가 fine 스트랜드 8개로 81,940 tris). 엔진·씬 계약에는 영향 없음(보고용).

## 8. 측정값 요약 (GLB 직접, `stage3/run/measure_clay_p2.out` r2)

| 항목 | 정호 r2 | 레나 r2 | v5f/v5 베이스라인(참고) |
|---|---|---|---|
| faceW(head prim x) | 0.5000 m | 0.3904 m | 0.490 / 0.390 |
| eyeW/faceW · IPD/faceW · gap/eyeW | 0.166 · 0.357 · 1.148 | 0.230 · 0.376 · 0.636 | 0.122·?·2.541 / 0.163·?·1.699 |
| mouthW/faceW · lipH/faceW | 0.329 · 0.075 | 0.389 · 0.103 | — |
| 코 alarW/faceW · tipW/faceW | 0.135 · 0.067 (가상 영역) | 0.202 · 0.103 (nose prim) | 0.173·0.096 / 0.220..0.231·0.149 |
| noseL/lowerFace | 0.297 | 0.362 | — |
| 귀 earH/faceW · earW(X)/faceW · earDepth(Z)/faceW · 돌출 | 0.304 · 0.132 · 0.228 · 0.0701 m | 0.297 · 0.092 · 0.174 · 0.0245 m | 0.239 / 0.223 (earH/faceW) |
| 목 midRing neckW/faceW | 0.300 (0.1499 m) | 0.414 (0.1617 m) | 0.388 / 0.554 |
| 목 노출(단독, chinY−collarTopY) | 0.0212 m (0.075 lowerFace) | 0.0429 m (0.191 lowerFace) | 0.387 / 0.497 (조립 기준) |
| 헤어 hairW/faceW | 1.085 | 1.574 | — |
| bust 어깨(outfit_rest) cornerTurn · fixedIntervalDrop | 19.22° · 0.022 m | −6.64° · 0.024 m (outer 구간 평탄) | turn 17.2° / 20.7° |
| grain normal stats (build_meta) | clay p50 14.54° max 24° · fiber p50 22.56° | clay p50 14.54° max 24° · fiber p50 22.61° | clay p50 14.38° · fiber p50 22.56° |
| B1 shoulder cornerTurn · fixedIntervalDrop | 16.79° · 0.0333 m | 22.27° · 0.0317 m | — |

- 수치는 방향 참고용이며 합격선이 아니다(보조 통계, tolBand 없음). B1 어깨 proxy는 B1 고정 자산 값(무수정)으로 참조 기록.
- 귀 earW는 계약 정의(ears prim bbox X폭, 좌우 폭)이며 깊이(Z front-back)는 earDepth로 분리 표기한다(검수 F4 정정). 정호 earW 0.0659 m·earDepth 0.1139 m, 레나 earW 0.0357 m·earDepth 0.0679 m (출처: `run/measure_clay_p2.out` r2 재실행, 2026-12-22).
- 정호 코 tipW/alarW는 전용 prim이 없어 head 정점의 가상 영역(|x|≤0.06, y eyeY−0.085..−0.022, 얼굴 기준면 대비 돌출) 판독이며 정의 의존이다.

## 9. 미확인·한계

- **전체 인상(닮음·매력·최종 느낌)**: 사용자 시각 판정 전용 — 미확인.
- **레나 항목2(귀 형태) r1·r2 연속 2회 미달 → 레나 중단·보고**: 정면 귀 비가시(장발 가림), 3/4 부분 가시. 계약상 라운드3 금지로 추가 수정 미실시. 정호 귀 돌출 0.070 m는 다소 큰 편이라는 관찰·검수 이견 있음 — 인상 판정은 사용자 몫.
- 정호 코는 head 변형장 통합이라 폭·팁 수치는 가상 영역 proxy, 측면 형태는 프로필 컷 육안 판정 의존.
- bust 어깨 cornerTurn/fixedIntervalDrop은 번짐 bin(0.01 m) 및 고정 구간 proxy이며 프로파일 곡률 자체의 절대 지표가 아니다.
- 조립 컷은 r1·r2 모두 같은 B1(GLBs 불변) 사용, 이음의 미세 관통은 정적 컷 육안 한계.
- X 영상 정밀 비례·여성 대응 기준은 기준 문서대로 미확인. 레퍼런스 사진 대조 없음(범위 제한).
- 렌더 2회 md5 일치로 결정성 확인, 타 해상도·애니메이션·타 조명에서의 검증 없음.
- `stage3/run/clay_p2_*` 임시 빌드 산출·`backup_p2_v1`·아티팩트는 gitignore(비추적) 상태.

## 13. 검수 후속 수정 (F1~F5, 2026-12-22)

- **F1(판정 정정)**: 레나 항목2(귀 형태) r2 판정을 통과→**미달**로 정정(정면 귀 비가시+3/4 부분 가시 → "정면·3/4에서 읽힌다" 미충족), r1 미달→r2 미달 = 연속 2회 미달로 **레나 중단·보고**(라운드 소진·라운드3 없음). 상태줄(4행)·게이트표·판정표(2행)·카운트(§4)·§5·§9·§10·§12를 일관되게 정정. 정호 항목2는 통과 유지(근거: 정면 윤곽+3/4·측면 C/대이각 판독, 돌출 0.070m 다소 큼 관찰·검수 이견 병기).
- **F2(README 위험 명령)**: P2 빌더 README 템플릿의 재현·검증 명령을 `tools/blender/build_clay_p2_jeongho.py`/`build_clay_p2_rena.py` + `assets/teaser/clay_p2/r2/{jeongho,rena}` 출력 경로로 정정(정호 `build_clay_p2_jeongho.py` 2511행 부근, 레나 `build_clay_p2_rena.py` 3030행 부근). r1 폴더 `README.md`·`build_meta.json`에도 같은 구 명령·구 설명을 텍스트만 직접 패치(GLB 무변경: r1 md5 `3b9131c6…`/`cddb83da…` 유지). r2 재빌드 GLB md5 `fd312326…`/`d928f572…` 동일(형상 불변).
- **F3(prim 게이트 허점)**: `smoke_teaser_clay_p2.sh`의 독립 grep 게이트를 node 쌍별 assert로 교체 — r2 `build_meta.json prims[]`와 GLB JSON primitives를 읽어 index 순서·name·material·triangles를 한 쌍씩 대조(불일치 시 FAIL). 로그: `P2 r2 jeongho prim gate: 24 pairs (index order, name, material, triangles) meta==GLB`, `P2 r2 rena prim gate: 25 pairs ...`. `measure_clay_p2.mjs`도 배열 순서를 신뢰하지 않고 재질명 기반 매핑 후 build_meta 순서와 GLB 순서 일치를 assert.
- **F4(earW 정의)**: `measure_clay_p2.mjs`의 earW(Z폭)를 계약 정의인 **X폭**(ears prim bbox 좌우 폭, 좌/우 평균)으로 정정하고 Z폭은 `earDepth`로 별도 출력. `run/measure_clay_p2.out` 갱신(재실행), §8 표 수치(정호 0.132/0.228, 레나 0.092/0.174)와 출처 명시.
- **F5(구 설명)**: 빌더 생성 메타(`limits`·`purpose`·README)의 14/15슬롯 설명을 실제 **24/25 prim 슬롯(pbr_prims 19/17)**으로 정정(`build_clay_p2_jeongho.py` 2467행 부근, `build_clay_p2_rena.py` 2983행 부근), `measure_clay_p2.mjs` 헤더·출력 타이틀의 r1 표기를 실제 입력 라운드(기본 r2, 인자로 r1 등 지정)로 정정.
- **형상·구도 불변 증명**: 빌더 문자열만 수정 후 r2 재빌드 md5 동일(`fd31232696d1467001917f0dd732d491`/`d928f572e32047020ce256633674131e`, 26/26 체크), 원본 4 md5 불변. 스모크 재실행은 기술 검증이며 9컷 프레임 md5가 r2 기존값과 동일(frame0 `3cca61a02973261163e4458aab79e535` … frame8 `969648babb30027079a25eda4cd582d0`), `texture_bytes=63888720 == 63888720`, 마지막 줄 `CLAY P2 SMOKE OK`. 프리뷰 3차 라운드 없음.

## 10. 사용자 시각 승인 (대기)

**사용자 시각 승인 대기** — 아래는 사용자 판정 항목이며 작업자 판정이 아니다. 최종 프리뷰는 r3 9장(`stage3/artifacts/clay_p2/r3/`, r2·r1 보존) 기준. 작업자 체크리스트 판정: 정호 항목2는 r3에서 해소(§14), **레나 항목2(귀 형태)는 r1·r2·r3 연속 미달로 레나 중단·보고 유지**(§14). 사용자 판정은 정호·조립 컷과 레나의 나머지 항목에 유효하다.

| # | 질문 | 사용자 판정 |
|---|---|---|
| ① | 두 인물 구분·특징이 보이는가 | 대기 |
| ② | 실물 대비 닮음 X 양식 수준인가 (+ 비율 인상: 코·귀·목·머리카락·몸 각짐 해소 여부) | 대기 |
| ③ | 클레이 질감·헤어 완성도 (그레인·록 간격·가는 스트랜드·팁) | 대기 |
| ④ | 분위기·조명·구도 | 대기 |

- 사용자 판정 전에는 완료로 표기하지 않는다. 반려 시 P2 사용자 반려 카운트(신규, 총 2회)로 기록하며 내부 프리뷰 수정 한도(2회)는 소진 상태다. 레나 부품 수정은 중단(항목2 연속 2회 미달, 라운드3 없음).

## 11. 재현·검증 명령

```sh
cd stage3
bash smoke_teaser_clay_p2.sh                 # 마지막 줄 CLAY P2 SMOKE OK (r2, run/clay_p2_smoke_root·artifacts/clay_p2/r2)
node tools/measure_clay_p2.mjs > run/measure_clay_p2.out
md5 -q assets/teaser/clay/jeongho/jeongho_clay.glb assets/teaser/clay/rena_clay.glb assets/teaser/body/jeongho_body.glb assets/teaser/body/lena_body.glb
md5 -q assets/teaser/clay_p2/r2/jeongho/jeongho_clay.glb assets/teaser/clay_p2/r2/rena/rena_clay.glb
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_jeongho.py   # 2회 md5 동일(fd312326…)
/opt/homebrew/bin/blender -b --factory-startup --python tools/blender/build_clay_p2_rena.py      # 2회 md5 동일(d928f572…)
```

## 12. 완료 보고 3줄 형식(스모크 근거)

1. 변경 파일: §2.3 목록
2. 실행한 명령: `cd stage3 && bash smoke_teaser_clay_p2.sh`
3. 검증 결과 — 검증됨: `CLAY P2 SMOKE OK`(r3) + `texture_bytes=63888720 == 63888720 (cap=134217728, shared textures; no shadow map)` — 기술 게이트 통과이며, 체크리스트 판정은 정호 1~6 r3 통과·**레나 항목2 r1·r2·r3 연속 미달로 레나 중단·보고 유지**다.

## 14. r3 예외 라운드 (사용자 승인 B안 — 귀 표적 1회, 2026-12-22)

- **승인 근거**: 사용자 승인 **B안 — 계약 예외 1회 라운드 r3**. 범위는 **양쪽 귀 표적 수정만**(정호 귀 내측 이동, 레나 귀 높이 헤어 우회)이며 코·앞머리·헤어 볼륨·눈·목·어깨·질감·통과 항목은 무변경. r3에서도 항목2 미달 시 그 인물은 중단·보고하고 r4는 하지 않는다.
- **백업**: `stage3/run/backup_p2_r2_v1/` — P2 빌더 2(r2 상태)·`measure_clay_p2.mjs`·r2 프리뷰 씬·r2 스모크·본 문서(r2 시점)·r2 build_meta 2 + `md5.txt`(백업 파일 해시) + `md5_glb.txt`(r2 GLB2+원본4). 복사본 md5 원본 1:1 일치 확인.
- **산출 분리**: `stage3/assets/teaser/clay_p2/r3/{jeongho,rena}/` 만 빌드(r1·r2 폴더 무변경). 신규 `stage3/scenes/teaser_clay_p2_r3_preview.js`(r2 씬 복사 + r3 GLB 경로만 변경; 카메라·조명·그레이드·PLACE·KEEP·9컷 동일), 신규 `stage3/smoke_teaser_clay_p2_r3.sh`(r2 스모크 복사 + r3 경로/md5·FIXED_MD5 r3 프레임값; r2 스모크 무수정). r3 아티팩트 `stage3/artifacts/clay_p2/r3/`. 측정 `node tools/measure_clay_p2.mjs r3 > run/measure_clay_p2_r3.out`(93줄, tolBand 없음).

### 14.1 파라미터 전후 (r2 → r3)

| 대상 | r2 | r3 |
|---|---|---|
| 정호 귀 중심 `EAR_C` | `(0.284, -0.046, 0.900)` | `(0.270, -0.046, 0.900)` (x −0.014 내측) |
| 정호 `EAR_SCALE` · concha · 안경 템플 | 1.22, 귀 레이어 동반, 템플 훅 `_ear_top_x/z = EAR_C + offset` 파생 | **1.22 유지**(earH/faceW 0.304 보존). concha는 귀 프레임(ear_pt) 파생으로 동반 이동. 템플 훅은 코드상 `EAR_C`/`EAR_SCALE` 참조 파생임을 확인해 자동 동반 이동, 별도 하드코딩 없음 + 빌더 클리어런스 검사(`_ear_temple_clear`·`_head_temple_clear`) 통과 |
| 레나 귀·스터드 | `EAR_P2_SX/SY/SZ = 1.45/1.15/1.35`, 진주 r 0.0048×1.15 | **변경 없음** |
| 레나 `HAIR_SIDE_WAY_01/02` (side 록) | 귀 구간 y_blender 0.058~0.072, \|x\| 0.228~0.244 | 귀 높이·전이 구간 waypoint를 뒤(+y_blender) 0.09~0.112·외측 \|x\| 0.236~0.258로 우회(코드상 ±0.014 이내; 귀 높이 EAR_Z 0.845±0.06 + 전이부) |
| 레나 `HAIR_FRONT_INNER/NECK/MIDDLE/OUTER` (front 록) | 귀 구간 모두 y_blender −0.16 전후(얼굴 앞) | 귀 높이 waypoint(z 0.77~0.90)만 뒤·외측으로 우회: INNER y −0.148~−0.150/x 0.191~0.194, NECK y −0.115~−0.125/x 0.201~0.203, MIDDLE y −0.110~−0.120/x 0.204~0.212, OUTER y +0.055~+0.100/x 0.234~0.249. 록 개수·fine·전체 길이·아래(가슴 앞) 경로 유지 |
| 그 외(코·눈·목·어깨·질감·헤어 볼륨·칼라·기타) | — | 무변경(prim별 델타 §14.3) |

### 14.2 측정 수치 (gap·돌출, `run/measure_clay_p2_r3.out`, GLB 직접)

| 지표 | 정호 r2 | 정호 r3 | 레나 r2 | 레나 r3 |
|---|---|---|---|---|
| ear gap (ear_skin 내측 \|x\| min − head \|x\| max, 귀 밴드) | +0.0034 m (0.2534−0.2500) | **−0.0106 m** (0.2394−0.2500, 접촉/매립 ✓) | −0.0132 m | −0.0132 m (귀 무변경) |
| protrusion (earMaxAbsX−headHalfAtEar) | 0.0701 m | **0.0561 m** (감소 ✓) | 0.0245 m | 0.0245 m (유지 ✓) |
| earH/faceW | 0.304 | **0.304** (≥0.28 방향 유지 ✓) | 0.297 | **0.297** (유지 ✓) |
| earW(X)/faceW · earDepth(Z)/faceW | 0.132 · 0.228 | 0.132 · 0.228 | 0.092 · 0.174 | 0.092 · 0.174 |
| earMaxAbsX · earTopY | 0.3193 · 0.9715 | 0.3053 · 0.9715 | 0.2177 · 0.903 | 0.2177 · 0.903 |

- 정호 gap 정의: 귀 중심 y 밴드 [0.8355, 0.9555]에서 head prim 정점 \|x\| 최대 0.2500, ear_skin prim 내측 \|x\| 최소 0.2394 → gap −0.0106 m(겹침 1.06cm 매립). 후보 x=0.270에서 목표(gap≤0, 돌출<0.0701, earH/faceW≥0.28) 모두 충족해 EAR_C.x=0.270로 결정.
- **레나 록–귀 이격 수치**(one-off GLB 정점 최근접, 귀 밴드, r2→r3): `clay_hair_copper_front` <5mm 14→0 (minDist 0.0010→0.0063 m), `clay_hair_copper_side` <2mm 34→0·<5mm 86→0 (minDist 0.0008→0.0070 m), `clay_hair_copper_fine` 0 (0.0889 m). 수정한 side/front 록은 귀와 최소 6.3mm/7.0mm 이격으로 **관통 없음**. `clay_hair_copper_back`(r2와 동일 958 verts·minDist 0.0026 m·<2mm 0)·`clay_hair_deep_back`(300 verts·0.0028 m·<2mm 0)는 r2부터의 인접 상태 그대로(r3 스코프 밖, <2mm 0).

### 14.3 r3 GLB·결정성·기하 델타

| 인물 | r3 GLB md5 | bytes | verts | tris | prims | 빌드 |
|---|---|---|---|---|---|---|
| 정호 | `1fb83505373a8a8499657ed246108b93` | 7,768,376 | 60,578 | 81,940 | 24 | 2회 빌드 md5 동일, 26/26 체크 |
| 레나 | `9fc2a9460932f2b8a5d1e10e36af479a` | 7,666,544 | 58,413 | 76,684 | 25 | 2회 빌드 md5 동일, 26/26 체크 |

- r2 대비 prim별 델타(r2/r3 GLB 직접 대조): **정호** — 변경 prim은 1 clay_skin_ear_l, 2 clay_skin_ear_r, 3/4 concha_l/r, 9 clay_glasses뿐(x −0.014 이동, maxDelta 0.0140). 삼각형 81,940 동일, verts 60,574→60,578(+4, 내보내기 노멀 분할). **레나** — 변경 prim은 17 hair_front_copper·18 hair_side_copper(5,568→6,720 tris: side 록 waypoint 추가로 경로 분할 증가, 록 개수·재질 불변)·21 hair_copper_fine(앞 side 록 능선 추종 미세 이동, 0.0007). 삼각형 75,532→76,684(+1,152, 전부 hair_side_copper), verts 57,425→58,413. 귀_skin·concha·earring·다른 prim·코·눈·목·어깨·질감 prim은 r2와 동일. **의도한 표적(귀·귀 우회 경로) 밖의 변화 없음**.
- 자산 불변: 원본 4 md5 `5a7831…`/`e33d49…`/`499e21…`/`7f5167…`, r1 `3b9131…`/`cddb83…`, r2 `fd3123…`/`d928f5…` 유지.

### 14.4 r3 프리뷰 (1920×1080, `stage3/artifacts/clay_p2/r3/`, 첫 컷: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_p2/r3/p2_jeongho_front.png`)

| 파일 | md5 | bytes |
|---|---|---|
| p2_jeongho_front.png | `f23b00b13d38efb3cf9be2d9ed4028d8` | 719,668 |
| p2_jeongho_34.png | `602a263daaffaa5620ba7d9a90328522` | 748,000 |
| p2_jeongho_side.png | `8c756b5d8db1b41a064eb456ec8d37a6` | 642,317 |
| p2_jeongho_half.png | `7215e4e8281e988fec292323e5423fad` | 763,725 |
| p2_rena_front.png | `1628cf3db9a68fba149d5a877b8c8c0c` | 900,670 |
| p2_rena_34.png | `887205a782cdab15bab3fce6de4f5caf` | 1,129,572 |
| p2_rena_side.png | `fe94573f012d93aa30fb41b5168437d9` | 1,310,992 |
| p2_rena_half.png | `7f0a500caf7e81b48a4c5d561ed516b2` | 875,358 |
| p2_assembly_pair.png | `62405c999a5922c3103ef8e8329d291f` | 1,010,021 |

- 스모크: `bash smoke_teaser_clay_p2_r3.sh` → 마지막 줄 `CLAY P2 SMOKE OK`. prim gate `P2 r3 jeongho prim gate: 24 pairs` / `P2 r3 rena prim gate: 25 pairs`(meta==GLB), 9컷 2회 렌더 md5 일치 + FIXED_MD5(위 9값) 일치, 1920×1080, 9컷 구분, `render_ms=1430/1461 texture_bytes=63888720 == 63888720 (cap=134217728, shared textures; no shadow map)`, 원본4+r1+r2 불변 검사 통과.

### 14.5 r3 체크리스트 판정 (PNG 9장 실열람, 이진)

| # | 항목 | 정호 r2 | **정호 r3** | 레나 r2 | **레나 r3** |
|---|---|---|---|---|---|
| 1 | 측면 코끝 | 통과 | 통과 (무변경) | 통과 | 통과 (무변경) |
| 2 | 귀 형태 | 통과(돌출 0.070m 다소 큼) | **통과(해소)** — 귀가 머리 측면에 접촉·매립(gap −0.0106m), 돌출 0.0561m로 감소, 정면 귀 윤곽이 덜 튀고 3/4·측면에서 C 헬릭스/대이각/concha/귓불 판독, 템플 훅 정상 | 미달 | **미달(유지)** — 3/4·측면 개구는 r2보다 확대(헬릭스 윤곽·진주 스터드 가시), 그러나 **정면 귀 비가시 지속**(앞가닥 가림)으로 "정면·3/4에서 읽힌다" 미충족 → r1·r2·r3 연속 미달 → **레나 중단·보고 유지, r4 금지** |
| 3 | 록 간격·뾰족함 | 통과 | 통과 (무변경) | 통과 | **통과(회귀 없음)** — side/front 록 우회 후에도 틈·테이퍼·fine 리브 유지, 고리형 잔가닥 없음 |
| 4 | 질감 | 통과 | 통과 (무변경) | 통과 | 통과 (무변경) |
| 5 | 목 | 통과 | 통과 (무변경) | 통과 | 통과 (무변경) |
| 6 | 몸·어깨 실루엣 | 통과 | 통과 (무변경) | 통과 | 통과 (무변경) |
| 별도 | 전체 인상 | 사용자 판정 전용 | 사용자 판정 전용 | 사용자 판정 전용 | 사용자 판정 전용 |

- **달라진 점 3줄 (r2 → r3)**:
  1. **정호 귀 내측 이동**: EAR_C.x 0.284→0.270으로 귀가 머리 옆에 접촉·매립(gap +0.0034→−0.0106 m), 돌출 0.0701→0.0561 m 감소. 정면에서 귀가 옆으로 덜 튀어나오고 3/4·측면의 C 헬릭스·대이각·귓불·concha 판독 유지(earH/faceW 0.304 유지), 안경 템플 훅 동반 이동.
  2. **레나 귀 개구 확대**: side/front 록의 귀 높이 경로를 뒤(+y)·소폭 외측으로 우회해 3/4·측면에서 귀(헬릭스 윤곽·진주 스터드·귓불) 개구가 커짐. 록–귀 최소 이격 6.3–7.0 mm로 관통 없음, 록 개수·fine·길이·가슴 앞 경로 유지(항목3 회귀 없음).
  3. **레나 정면은 앞가닥 가림으로 귀 비가시 지속** — 항목2 r3 미달 유지, 레나 중단·보고, 예외 라운드 소진(r4 금지).
- **종결 상태**: 정호 = r3 기준 1~6 통과(사용자 시각 승인 대기). 레나 = 항목2 r1·r2·r3 연속 미달로 **중단·보고**(해소 주장 없음, 추가 수정 없음). 조립 컷(r3 `p2_assembly_pair.png`) 이음: 정호 귀 내측 이동 후에도 목·칼라·어깨 이음 틈/관통/이중 몸통 없음, 레나 동일(무변경), `texture_bytes=63888720` 유지.
