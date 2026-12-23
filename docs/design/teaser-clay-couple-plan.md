# 티저 Stage 12 첫 관문 — 반신 조립 대표컷 G0/G1 계획·측정 (클레이 흉상 + 바디 B1)

- 기준일: 2026-12-22
- 상태: **G0 실행·G1 메인 기술 판정 통과 → G2 반려 2회(2연속) 확정(hero v1 + hero_relight) → P2 재조형 전환. P2-1 기준 문서·실측 증거 작성 완료(`docs/design/teaser-clay-couple-rebuild-plan.md`), 빌더·씬·GLB 미수정**
- 워크트리: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple` (브랜치 `feat/teaser-clay-couple`, 기준 main `1eff9e7`, 미커밋)
- 범위: G0 사전점검 + G1 목 이음 검증(목 실측·배치 상수·진단컷 5장) + G2 hero v1(hero_1080p.png) + P1 hero_relight(hero_relight_1080p.png, 마지막 씬 조정 1회) → G2 반려 2회(2연속) 확정 → P2-1 기준 문서·실측(빌더 구현은 승인 후).
- 금지 준수: 엔진 코드(`stage3/src/**`) 무수정, 기존 씬·스모크·기존 GLB·기존 build_meta 무수정, 원본 흉상 GLB 무수정(파생 GLB 미제작), 커밋·푸시 없음.

## 1. 확정 결정 (사용자, 2026-12-22)

- 최종 목표: **닮은 커플 인형** — 닮음 합격선은 X 클레이메이션 영상 수준(질감·헤어 조형·표정 문법·조명), 사실적 해부 기준 아님.
- 구도: **반신 조립** — 정호 v5f·레나 v5 클레이 흉상 헤드를 바디 B1 위에 얹는다.
- **인형 비례 우선**: 흉상은 원본 크기(`s=1`)로 배치한다. 옛 목 맞춤 축소 `s≈0.55`는 폐기. 바디 대비 머리 크기 인상은 G1에서 관찰·보고만 하고 임의 축소하지 않는다.
- **파생본 허용**: primitive 선별 렌더가 엔진에서 불가능할 때만 원본 무수정 + 헤드·목 추출 파생 GLB 신규 제작 허용. (G0 판정: 선별 렌더 가능 → **파생 GLB 미제작**)
- F1(흉상 2개 나란히)은 진단용으로만 쓰며 합격 대체재가 아니다.
- G1 기술 조정 횟수와 G2 사용자 반려 횟수는 별도로 센다. 이번 단계 기술 조정은 최대 1회 추가 수정까지.
- 엔진 수정이 필요해지는 순간 중단·보고. 커밋·푸시 금지.

## 2. G0 사전점검 결과

### 2.1 자산 4개 (md5 불변 기준선)

| 자산 | 경로 (stage3 기준) | bytes | md5 |
|---|---|---|---|
| 정호 클레이 흉상 v5f | `assets/teaser/clay/jeongho/jeongho_clay.glb` | 7,642,400 | `5a78314921c821a47195d180238dea90` |
| 레나 클레이 흉상 v5 | `assets/teaser/clay/rena_clay.glb` | 7,589,680 | `e33d491621160224187270d2cb42e4b2` |
| 정호 바디 B1 | `assets/teaser/body/jeongho_body.glb` | 3,681,680 | `499e21407feb177ebfb76efb23c65631` |
| 레나 바디 B1 | `assets/teaser/body/lena_body.glb` | 3,634,876 | `7f516708f633ede57015832f00d19d58` |

- 흉상 GLB 구조: 노드 1개(`clay_jeongho`/`clay_rena`), 메시 1개, 머티리얼 분할 primitive 14개(정호)/15개(레나), 임베디드 노멀맵 2장(1024² , clay_normal·fiber_normal), 스킨·애니메이션 없음.
- 바디 GLB 구조: 노드 106개(본 체인, 씬 루트 105), 메시 1개(스킨), primitive 2개(피부/의상), 512² PNG 2장, 애니메이션 `testpose`.
- 빌드 메타: `stage3/assets/teaser/body/build_meta.json` 의 `characters.<key>.seam` 계약 — 정호 `body_seam_y_m 1.4761`, `center_x_m 0`, `center_z_m -0.09919`, `body_perimeter_m 0.4021`, `ring_vertices 48`; 레나 `1.33589`, `0`, `-0.09321`, `0.3701`, `52`.
- 기존 MPFB 헤드 전용 목 seam 수치(배치 y 1.6103/1.4676, cut −0.13421/−0.13172)는 클레이 흉상에 사용하지 않는다. 옛 신장 차 15cm ±3cm·중심 편차 ±1cm 기준도 근거가 없어 폐기하고 아래 §4의 측정 도출 기준만 쓴다.

### 2.2 회귀·빌드

- `cargo test --release`: **51 passed; 0 failed** (기준선과 동일).
- `bash regress.sh`: **BASELINE OK (4)**.
- 워크트리 생성: `git worktree add -b feat/teaser-clay-couple .../teaser-clay-couple 1eff9e7`; main 체크아웃 clean 유지.
- **G1 메인 판정 (2026-12-22)**: 메인 세션이 G1 진단 PNG 5장을 직접 열람하고 **기술 통과** 판정 — 목 틈/구멍 없음, 이중 몸통 없음, 중심 정렬, 반전 없음. 관측 기록: 레나 목 밑단 절단면이 카울 위에 얇게 보임, 배경 구체 경계 띠.

### 2.3 4자산 동시 배치 실동작 (렌더 증거)

- `hw.kit.gltf` 4회 호출(정호·레나 흉상 + 정호·레나 바디)을 한 씬에서 동시 로드·렌더 → `smoke_teaser_clay_couple.sh` 2회 렌더 성공, 각 1920×1080 6프레임(G1 진단 5 + G2 hero 1) md5 일치.
- result.json 로그: `GLTF path=...jeongho_clay.glb bytes=7642400 prims=14 nodes=14 images=2 textures=2 animations=0`, `...rena_clay.glb ... prims=15 nodes=15 images=2 textures=2`, `...jeongho_body.glb bytes=3681680 prims=2 nodes=2 images=2 textures=2 animations=1 duration=1`, `...lena_body.glb ... prims=2 nodes=2 images=2 textures=2 animations=1 duration=1`.
- 프레임별 draw 수: 정호 클로즈업 12(흉상 9 + 바디 2 + 배경벽 1), 레나 클로즈업 15(흉상 12 + 바디 2 + 배경벽 1), 2인 와이드 26(흉상 21 + 바디 4 + 배경벽 1), hero 41(벽 1 + 보케/스파클 15 + 흉상 21 + 바디 4).

### 2.4 1080p 텍스처 예산 실측 (128MiB 캡 = 134,217,728 B)

- v6.2 등급 그대로(`aa:2`, HDR ACES+bloom, outline 없음)로 4자산 1080p 렌더 시도 → 실패:
  `texture_budget_exceeded: finish aa depth 3840x2160 needs 33177600 bytes, job already holds 109507920 bytes, cap is 134217728 bytes`
  → 필요 합계 **142,685,520 B (136.08 MiB)**, 캡 초과 **8,467,792 B (8.08 MiB)**.
- 해결: **aa 2→1** (outline은 v6.2 선례대로 생략, HDR Rgba16Float·ACES·bloom·그레이드는 유지). 실측 `texture_bytes = 63,888,720 B (60.93 MiB, 캡의 47.6%)` — 예산 내 통과. hero 배경/보케는 해석적 지오메트리·머티리얼(새 텍스처 0)이라 hero 포함 6프레임에서도 동일 63,888,720 B. aa=1·outline 없음 조합은 finish 패스가 꺼져(`finish_on=false`) 1080p 네이티브 경로로 렌더된다(로그에 FINISH11 없음, POSTFX_HDR/CLAY11 로그 확인).
- 이 예산 조정이 이번 단계의 유일한 기술 조정(G0 예산 해결 1회)이며, G1 진단컷 렌더 후 시각/기술 수정은 0회다.

### 2.5 primitive 선별 렌더 가능 여부 판정 — **가능 (파생 GLB 불필요)**

- 근거:
  - `stage3/src/glb.rs:3111` — glTF primitive마다 인스턴스 이름 `format!("{mesh_name}/{prim_index}")` 생성. 실제 로드 로그에서 흉상 노드 이름이 `clay_jeongho/0..13`(14개), `clay_rena/0..14`(15개)로 노출됨.
  - `stage3/src/engine.rs:3006-3104` — `hw.kit.gltf(path)`가 primitive별 `nodes[]`(`name`, `mesh`, `pos`, `rot`, `color`…)를 반환.
  - `stage3/src/engine.rs:3109-3117` — `hw.kit.draw(canvas, { mesh, camera, pos, rot, scale })`가 메시 핸들 단위로 낱개 드로우.
  - 따라서 씬에서 `model.nodes`를 이름의 primitive 인덱스로 걸러 의상 primitive를 제외한 뒤 `hw.kit.draw`로 그리면 된다(새 엔진 API·GLB 수정 불필요).
- 본 씬의 선별 목록(`scene.js` `KEEP`):
  - 정호 유지 `[0,1,2,3,4,5,11,12,13]` = clay_skin(머리·목·귀·안경 포함), blush, brow_mouth, lips, hair_black, hair_highlight, sclera, iris_brown, pupil(가는 와이어 안경 포함). 제외 `[6,7,8,9,10]` = parka_olive, fur_brown, knit_cream, scarf_navy, button.
  - 레나 유지 `[0,1,2,3,4,5,8,10,11,12,13,14]` = clay_skin(머리·목·귀 포함), blush, brow_mouth, lips, hair_copper, hair_deep, pearl(귀걸이), sclera, iris_rim, iris_hazel, pupil, freckle. 제외 `[6,7,9]` = coat_mint, knit_cream, button.
- 결과: 바디 B1 복장(파카·코트·스카프·니트)만 남아 몸통 이중 겹침 없음. 원본 흉상 GLB 4개 md5 불변. **파생 GLB 제작 안 함.**

## 3. G1 목 실측 (재현 스크립트: `stage3/tools/measure_clay_couple.mjs`)

실행: `cd stage3 && node tools/measure_clay_couple.mjs` (Node 내장만 사용, 결과 파일 `run/measure_clay_couple.out`, md5 `08fb232f7065b8fa564645a963cfa024`).

### 3.1 측정 방법

- 흉상: `clay_skin` 머티리얼 primitive의 POSITION 정점 중 최저 y 밴드(`y ∈ [ymin−1e-4, ymin+1e-4]`)를 목 밑단 링으로 선택. 상단·하단 캡 중앙 정점(r < 0.5×중앙값)은 제거하고, XZ 평면 최소자승 원 피팅(Kasa)으로 중심 `(cx, cz)`를, 중심각 정렬 폐합 다각형의 3D 변 길이 합으로 둘레를 계산.
- 바디: `*_skin_mat` primitive의 최상단 y 밴드(`seamY±1e-4`)로 계약 seam과 검증 비교. 배치의 바디 기준점은 계약값 `build_meta.characters.<who>.seam`을 사용.
- 목·칼라 접합 지표: 바디 의상 `*_outfit_mat` 상단 2cm 밴드의 seam 축 기준 최대 반지름(`collarRmax`), 의상 최고 y(`outfitMaxY`), seam − 8~12cm 슬라이스의 x 폭(어깨 폭 대리값), 흉상 hair 머티리얼 전체 bbox 폭.

### 3.2 측정값

| 항목 | 정호 | 레나 |
|---|---|---|
| 흉상 clay_skin 최저 y | 0.545 | 0.545 |
| 목 밑단 중심 (x,y,z) | (0, 0.545, −0.005) | (0, 0.545, −0.005) |
| 목 밑단 링 정점 수 | 88 (목 lathe 2개 중첩) | 44 |
| 목 밑단 반지름 min/mean/max | 0.09212 / 0.095167 / 0.098 | 0.103316 / 0.107984 / 0.1123 |
| 목 밑단 둘레 (측정) | **0.594969 m** | **0.674888 m** |
| 바디 seam 계약 (seamY, z, 둘레, 링) | 1.47610, −0.09919, 0.4021, 48 | 1.33589, −0.09321, 0.3701, 52 |
| 바디 최상단 피부 y (측정, 계약 대비) | 1.476097 (dy 3 µm) | 1.335891 (dy 1 µm) |
| 바디 상단 링 원피팅 중심 z / 둘레 | −0.109248 / 0.405492 (+0.003392) | −0.105385 / 0.382898 (+0.012798) |
| 의상 최고 y (outfitMaxY) / seam과 간격 | 1.473097 / 0.003003 | 1.333526 / 0.002364 |
| 칼라 상단 최대 반지름 collarRmax | 0.138314 | 0.137169 |
| 목 반지름 대비 칼라 여유 | 0.040314 m | 0.024869 m |
| 흉상 머리(hair 포함) 폭 | 0.5824 (skin; hair 0.5457) | 0.4232 (skin; hair 0.6143) |
| 어깨 폭 대리값 (seam−8~12cm 의상 x폭) | 0.6523 | 0.6196 |
| 흉상 전체 최고 y / seam 위 높이 | 1.2938 / 0.7488 | 1.2234 / 0.6784 |
| 조립 후 최고 y | 2.2249 | 2.0143 |
| 머리 셸 bbox 중심 x / z (흉상 로컬) | 0 / 0.0154 | 0 / 0.0176 |

참고: 바디 상단 링은 비원형(정호 r 0.0535..0.0714, 레나 0.0393..0.0682)이라 원피팅 중심 z가 계약 center_z와 10.1/12.2mm 차이난다. 배치는 계약값(머리 seam 정의에서 산출된 build_meta 계약)을 쓴다.

### 3.3 배치 상수 (s=1, yaw=0)

```
이동량 = 바디 기준점(계약 seam) − 회전된 흉상 기준점(목 밑단 중심, yaw 0 → 그대로)
PLACE.jeongho.pos = (0, 1.47610 − 0.545, −0.09919 − (−0.005)) = (0, 0.9311, −0.09419)
PLACE.rena.pos    = (0, 1.33589 − 0.545, −0.09321 − (−0.005)) = (0, 0.79089, −0.08821)
```

- 좌표계: y 위, +Z 정면(흉상 얼굴·바디 모두 +Z), `yaw = 0`, `scale = 1.0`. 3/4 진단컷은 배우를 회전하지 않고 카메라를 +X/+Z 쪽으로 옮겨 촬영한다. 위치: `stage3/scenes/teaser_clay_couple_scene.js` 상단 `const PLACE` 블록(스모크가 상수 문자열을 검증).

## 4. 판정 기준 (측정값에서 도출 — 진단컷 판정에 사용)

| # | 기준 | 도출 근거 | 판정 |
|---|---|---|---|
| C1 | 배치 정렬 잔차 |(목밑단중심 + 이동량) − 바디 seam| ≤ 0.001 m (1 mm) | 목 반지름(~0.1 m)의 1%, f32 정밀도(~1e-7 m)보다 큼 | 산술적으로 0.000 m |
| C2 | 머리 정중시상 편차 |머리 셸 bbox 중심 x − 바디 중심 x| ≤ 머리 폭의 1% (정호 5.8 mm, 레나 4.2 mm) | 흉상 머리 폭 실측(0.5824/0.4232 m)의 1% | 0.000 m |
| C3 | 머리 중심의 전방 z 오프셋(머리 셸 중심 z − 바디 seam z)이 흉상 고유값과 ±1 mm 내 일치 | 고유값 실측: 정호 +0.0204 m, 레나 +0.0226 m | 정확히 고유값 유지 |
| C4 | 목·칼라 접합: (a) 흉상 목 반지름 < 바디 칼라 상단 반지름, (b) |seamY − 의상 최고 y| ≤ 5 mm | 실측 (a) 0.098<0.1383 / 0.1123<0.1372 (여유 40.3/24.9 mm), (b) 3.0/2.4 mm | (a)(b) 모두 만족 |
| C5 | 인형 비례(게이트 아님, 보고용): 조립 최고 y·등신·머리/어깨 폭 비 | 실측 조립 2.2249/2.0143 m(차 0.2106 m=10.5%), 등신 2.97/2.97, 머리폭/어깨폭 정호 0.893, 레나 hair 0.991(skin 0.683) | 수치 보고, 채택 여부는 사용자 판정 |

- 옛 "신장 차 15cm ±3cm, 중심 편차 ±1cm" 기준은 근거 미확인이므로 사용하지 않는다. 신장 차는 위 C5처럼 실측값만 보고한다.
- G1 합격선(기술): C1~C4 전부 만족 + 진단 PNG 5장에서 ①목·칼라 틈/바디 목 구멍 노출 없음, ②과도한 관통·몸통 이중 노출 없음, ⑤반전·기울어짐 없음. 최종 G1 합격 판정은 메인 세션이 한다.

## 5. 진단컷·hero·산출물

- 씬: `stage3/scenes/teaser_clay_couple_scene.js` — 1920×1080 6컷: t=0..4 G1 진단(정호 정면 목 / 정호 3·4 목 / 레나 정면 목 / 레나 3·4 목 / 2인 반신 와이드), t=5 **G2 hero `hero_pair_34`**.
- 스모크: `stage3/smoke_teaser_clay_couple.sh` — 자산 md5 4개 불변, 정적 계약(6샷·hero 벽/보케), 2회 렌더 md5 일치, 1920×1080, 로그 계약, texture_bytes ≤ 128MiB, `artifacts/clay_couple/diag_*.png` 5장 + `hero_1080p.png` 복사, 마지막 줄 `CLAY COUPLE SMOKE OK`.
- 아티팩트(워크트리 내, gitignore 대상): `stage3/artifacts/clay_couple/diag_jeongho_front_neck.png`, `diag_jeongho_34_neck.png`, `diag_rena_front_neck.png`, `diag_rena_34_neck.png`, `diag_pair_wide.png`, `hero_1080p.png`, `result.json`.
- 관찰·검수: `docs/review/teaser-clay-couple-2026-12-22.md`.

### 5.1 G2 hero 첫 컷 사양 (`hero_pair_34`)

- 원칙: s=1 원본 머리 크기 유지(축소 0), primitive 선별 렌더 유지, 바디 rest(`pose(0,"testpose")`)·정적 메시/포즈 기하 수정 0, PLACE 상수 불변(§3.3). 구도는 카메라·yaw·간격·깊이·크롭으로만 구성.
- 카메라: `pos [0.62, 1.86, 2.38], look [-0.02, 1.68, -0.03], fov 30` → +Z 정면축에서 약 14.9° 3/4.
- 배우(간격·깊이·내향 yaw): 정호 `x -0.51, z 0.02, yaw +0.14`; 레나 `x 0.49, z -0.20, yaw -0.10`. yaw는 바디 원점 기준 강체 회전으로 바디·흉상에 동일 적용(PLACE 오프셋도 함께 회전 → 목 정렬 유지; C1~C4 불변).
- 크롭·여백(정점 투영 실측): 하단 크롭 world y ≈ 0.968(정호)/0.984(레나) — 허리 위 크롭; 머리 상단 NDC y = 0.804(정호, 프레임 상단 여백 ≈ 0.196×540 ≈ 106 px), 레나 0.496. 좌우 인프레임 NDC 정호 [-0.903, 0.070], 레나 [-0.001, 0.851].
- 배경: hero 전용 `HERO_WALL_MESH` = box(16.0 × 10.0 × 0.12), pos [0, 1.6, -2.8], color [0.055, 0.105, 0.155], emissive 0.10 — 카메라 코너 광선의 벽면 도달 범위 x[-3.9,1.7], y[-0.3,3.1]을 크게 덮어 G1의 배경 구체 경계 띠가 프레임에 보이지 않음. (G1 진단 5컷은 기존 배경 구체 그대로 → 진단 PNG md5 불변.)
- 보케/스파클: v6.2 팔레트(`ORB_PALETTE`, hot/soft 2단) + `HERO_BOKEH` 9개(좌상단 웜 앰버/크림 5, 우측 쿨 틸 3, 코랄 1) + `HERO_SPARKLES` 6개. 전부 프레임 내·실루엣과 비겹침(투영 최소 정규화 거리 7.7 이상).
- 등급·조명: v6.2 유지 — `clay({toon:{bands:3,softness:0.50}, clay:{wrap:0.56, grain:0.055, grainScale:16, rim:0.42}})`, `GRADE {aa:1, exposure:1.18, tonemap:"aces", bloom:0.46, bloomThreshold:0.60, brightness:1.035, contrast:1.10, saturation:1.10, vignette:0.22}`(outline 없음), `LIGHT {dir:[-0.36,0.50,0.80], color:[1.0,0.86,0.70], intensity:1.30, ambient:0.44, shadow:false}`, CLEAR night teal [0.030,0.045,0.070,1.0].
- 실측: `hero_1080p.png` 1920×1080, 888,977 B, md5 `0ae2efffd21f50a7b7c916f476f14c4e`, draws 41(벽 1 + 오브 15 + 흉상 21 + 바디 4), texture_bytes 63,888,720 B.
- G2 v1 사용자 판정(정본, 2026-12-22): ① 구분됨 ② 닮음 X 수준 절대 아님 ③ 질감·헤어 아님 ④ 분위기·구도 아님 — **G2 반려 1회차**, 사유 미제공. hero v1은 md5 고정 기준 컷으로 보존.
- G2 relight 사용자 판정(정본, 2026-12-22): ② 원문 "코 부분이 못생겼고, 캐릭터가 너무 못생겨 보이며, 머리카락이 너무 뭉텅뭉텅하고 가느다란 느낌이 전혀 없고, 귀 부분이 정상이 아닌 것 같고, 몸 부분이 너무 각져 있고, 목이 엄청 두껍다." / ③ "전혀 나아지지 않았다." / ④ "잘 모르겠다, 뭐가 변한 건지 차이가 없어 보인다."(씬 체감 변화 없음으로 기록) → **G2 반려 2회차(2연속) 확정, P2 전환.**

### 5.2 P1 hero_relight (마지막 씬 조정 1회, t=6)

- 원칙: s=1·원본 자산(지오메트리·포즈 무수정)·primitive 선별·PLACE 불변. hero_relight 전용 분기만 조정, t=0..5 md5 불변.
- **백업**: `stage3/run/backup_g2_v1/`에 수정 전 scene/smoke/두 문서/hero_1080p.png 복사 + `md5.txt` 기록 (scene `9bf325cd…`, smoke `12eb4546…`, plan `5508bcce…`, review `c5419bce…`, hero `0ae2efff…`). 스모크는 이 폴더를 삭제·수정하지 않으며, 스모크 후 md5 일치 확인.
- **헤어 prim 매핑 (GLB JSON 실측)**: 레나 prim 4=`clay_hair_copper` [0.730461,0.323143,0.155926], prim 5=`clay_hair_deep` [0.434154,0.155926,0.07036], prim 8=`clay_pearl`(진주 귀걸이). 정호 prim 4=`clay_hair_black`, prim 5=`clay_hair_highlight`. (planner의 5,8은 오류, reviewer의 4,5가 정답.) hair 재질은 base color texture 없음(baseColorFactor+노멀맵).
- **카메라·배우**: `pos [0.531,1.925,2.044], look [-0.02,1.77,-0.03], fov 30`(3/4 14.9° 유지, 거리 2.15); 정호 `x -0.55, z 0.02, yaw +0.14` / 레나 `x 0.53, z -0.20, yaw -0.10`. 하단 크롭 world y≈1.150(정호)/1.173(레나) — 가슴 크롭, 얼굴·상단 여백 NDC 정호 hair top 0.774(≈122 px)·레나 0.421; 하단 밴드 좌우 팔 실루엣 간격 0.231 NDC(≈221 px)로 하단 중앙 팔 맞닿음 제거. 인프레임 좌우 NDC 정호 [-0.922,-0.031]·레나 [0.186,0.888].
- **벽 커버리지**: z=-2.8 평면 frustum 코너 (-3.66,-0.07)(1.48,0.39)(-3.53,3.02)(1.40,2.78) → x[-3.66,1.48], y[-0.07,3.02]. 좌단 −3.90 포함 +10cm 여유 → 벽 x[-3.90,1.58], y[-0.17,3.12] = **5.48 × 3.29**, 중심 **[-1.16,1.475,-2.8]**. shadow ortho AABB(엔진 `world_bounds` 구) r=3.578 → big 3.77(texel 7.4mm) vs 16×10 벽 big 10.06(texel 19.6mm), 액터만 big 1.75. 렌더에서 배경 경계 없음.
- **그림자 1회 시도 → 대체**: `LIGHT_RELIGHT shadow:true`(1024² Depth32Float map 4,194,304 B, 예산 63,888,720+4,194,304=68,083,024 ≤ 134,217,728 통과, 로그 `SHADOW map=1024x1024 ... strength=1 bias=0.002`)로 렌더. 결과: 인물 셀프섀도 이득이 읽히지 않고 정호 머리 그림자가 벽 오른쪽 끝(1.58)에서 잘려 우하단에 어두운 얼룩으로 남음 → **수용 불가, `shadow:false` + 측광 조정 유지로 대체**. 최종 texture_bytes 63,888,720 B, shadow map 로그 없음.
- **헤어 채도 완화**: `hw.kit.draw color`는 base를 곱하지 않고 **대체**함(`u.color=d.color`, engine.rs:6103·618). tint [0.88,1.06,1.40]을 그대로 넘긴 첫 시도는 머리가 흰색으로 날아감 → 최종은 GLB baseColorFactor×tint 최종 선형 base 전달: prim 4 `[0.642805,0.342532,0.218297]`, prim 5 `[0.382055,0.165282,0.098504]`. `base_rgb = u.color.rgb*base_s.rgb` → `clay_albedo`(그레인) → `clay_light`(림) 경로(engine.rs:618-654)로 그레인·림 보존, 헤어 크롭에서 확인.
- **보케/스파클**: HERO_BOKEH 9 제거, RELIGHT_SPARKLES 6 유지(역투영 배치, 실루엣 비겹침·프레임 내).
- **측광**: dir [-0.56,0.44,0.70], color [1.0,0.86,0.70], intensity 1.38, ambient 0.36, clay rim 0.48 (v6.2 [-0.36,0.50,0.80]/1.30/0.44/0.42에서 소폭, 전면 평탄 완화).
- **실측**: `hero_relight_1080p.png` 1920×1080, 1,028,581 B, md5 `bbf8711f977ab73d5be89a95656a90ac`, draws 32(벽 1 + 스파클 6 + 흉상 21 + 바디 4), texture_bytes 63,888,720 B, 2회 렌더 md5 일치. 로그 `TEASER FRAME t=6 shot=hero_relight draws=32 ... orbDraws=6 shadow=off`.
- **스모크**: 7프레임(진단 5 + hero v1 + hero_relight). frames 0..5 고정 md5 검사(백업·기존 증거와 동일), frame 6 2회 md5 일치, `CLAY11 rim=0.42/0.48`, shadow map 로그 부재, `hero_relight_1080p.png` 복사, `CLAY COUPLE SMOKE OK`.

## 6. 게이트와 폴백

- **G1**: 메인 기술 판정 통과(2026-12-22, 관측 기록 포함). G1 기술 조정 사용 0회(G0 예산 해결 aa 2→1은 별도 1회).
- **G2**: hero v1(반려 1회차) + hero_relight(반려 2회차) — **G2 반려 2회(2연속) 확정, P2 재조형 전환.** relight 사유 원문은 §5.2·리뷰 문서 §4.2. P2-1 기준 문서 `docs/design/teaser-clay-couple-rebuild-plan.md` 작성(빌더 구현은 승인 후). 내부 인물별 프리뷰 수정 ≤2회, 사용자 반려 총 2회(새 카운트), 동일 측정법·고정 4컷 2회 연속 미달 시 부품별 재시작 없이 중단.
- 중단 조건: 엔진 수정 필요 / G1 1회 조정 후에도 C1~C4·관찰 항목 불충족 / aa·그레이드 축소로도 예산 미해결 / 선별 렌더·파생 GLB 모두 불가. 중단 시 F1(흉상 나란히) 진단컷까지만 남긴다. 해당 없음.
- 폴백: primitive 선별 불가 시에만 원본 무수정 + 헤드·목추출 파생 GLB(신규 파일). 이번엔 선별 가능하여 미사용.
- F1은 진단용이며 합격 대체재가 아니다. 이번 산출물은 G1 진단 5컷 + G2 hero 1컷이다(F1 미제작).
