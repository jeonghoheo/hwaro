# 티저 Stage 12 첫 관문 G0/G1/G2 검수 — 반신 조립 대표컷 (클레이 흉상 + 바디 B1)

- 기준일: 2026-12-22
- 상태: **G0 실행 · G1 메인 기술 판정 통과 · G2 반려 2회(2연속) 확정 — P1 hero_relight 사용자 판정: ②③④ 아님(사유 원문 §4.2) → P2 재조형 전환. P2-1 기준 문서 초안 작성 완료(`docs/design/teaser-clay-couple-rebuild-plan.md`), 빌더·씬·GLB 미수정. 완료 확정 아님.**
- 워크트리: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple` (브랜치 `feat/teaser-clay-couple`, 기준 main `1eff9e7`, **미커밋**)
- 계획·측정 정본: `docs/design/teaser-clay-couple-plan.md`
- main 체크아웃 `/Users/heojeongho/Desktop/My/hwaro`: clean 유지 (`## main...origin/main`, `1eff9e7`).
- 범위: 엔진(`stage3/src/**`)·기존 씬·스모크·기존 GLB·build_meta·measure 도구·기존 문서 수정 0. 파생 GLB 미제작. 커밋·푸시 없음.
- **P0 정정 이력**: G2 hero v1 판정 전 공란 표기는 2026-12-22 사용자 판정(① 구분됨, ②③④ 아님, G2 반려 1회차)으로 정정 완료. 이후 P1 hero_relight에 대해 **G2 반려 2회차(2연속) 확정** — 사유는 사용자 원문 그대로 §4.2에 기록하며 추정 추가 없음.

## 1. G1 메인 판정 기록 (2026-12-22)

- 메인 세션이 G1 진단 PNG 5장을 직접 열람하고 **기술 통과** 판정: 목 틈/구멍 없음, 몸통 이중 노출 없음, 머리 중심 정렬, 반전·기울어짐 없음. 관측 기록: 레나 목 밑단 절단면이 카울 위에 얇게 보임, 배경 구체 경계 띠.
- G1 기술 조정 0회, G0 예산 해결 조정 1회(aa 2→1)는 별도. G1 진단 5컷은 P1 확장 후에도 **프레임 md5 동일**.

## 2. G0 결과

| 항목 | 결과 |
|---|---|
| 워크트리 | `teaser-clay-couple`, `feat/teaser-clay-couple`, 기준 `1eff9e7` 생성 |
| 자산 4개 md5 | 정호 흉상 `5a78314921c821a47195d180238dea90` (7,642,400 B) · 레나 흉상 `e33d491621160224187270d2cb42e4b2` (7,589,680 B) · 정호 바디 `499e21407feb177ebfb76efb23c65631` (3,681,680 B) · 레나 바디 `7f516708f633ede57015832f00d19d58` (3,634,876 B) — 최종 실행까지 불변 |
| `cargo test --release` | `51 passed; 0 failed; 0 ignored` |
| `bash regress.sh` | `BASELINE OK (4)` (kit/gltf/postfx/texlight same) |
| 4자산 동시 배치 | **실동작**. 한 씬에서 `hw.kit.gltf` 4회 로드·2회 렌더 성공(7프레임: 진단 5 + hero v1 + hero_relight). draw: 진단 12/15/26, hero v1 41, hero_relight 32(벽 1 + 스파클 6 + 흉상 21 + 바디 4) |
| 1080p 텍스처 예산 | aa2+HDR 시도 실패(필요 142,685,520 B=136.08 MiB > 캡 134,217,728 B) → **aa 2→1**(outline 없음, HDR/ACES/bloom 유지)로 해결. shadow:true 시도 시 63,888,720+4,194,304=68,083,024 B ≤ 134,217,728 B; **shadow:false 대체 후 최종 63,888,720 B (60.93 MiB, 캡의 47.6%)** |
| primitive 선별 렌더 | **가능 — 파생 GLB 불필요**. `hw.kit.gltf`가 primitive별 노드 `clay_jeongho/0..13`·`clay_rena/0..14` 반환(`stage3/src/glb.rs:3111`, `engine.rs:3006-3104`), `hw.kit.draw`(`engine.rs:3109-3117`). `KEEP`: 정호 [0,1,2,3,4,5,11,12,13] (제외 6 parka,7 fur,8 knit,9 scarf,10 button), 레나 [0,1,2,3,4,5,8,10,11,12,13,14] (제외 6 coat,7 knit,9 button) |

## 3. G1 결과 (진단 5컷, md5 불변 유지)

- 측정: `stage3/tools/measure_clay_couple.mjs` (출력 `run/measure_clay_couple.out`). 목 밑단 y **0.545**, 중심 **(0, 0.545, −0.005)**; 둘레 정호 **0.594969 m**(r 0.09212..0.098), 레나 **0.674888 m**(r 0.103316..0.1123). 바디 seam 계약: 정호 (1.47610, z −0.09919, 둘레 0.4021) / 레나 (1.33589, z −0.09321, 둘레 0.3701).
- PLACE (`teaser_clay_couple_scene.js` `const PLACE`, s=1, yaw=0, +Z 정면): 정호 `[0.0, 0.9311, -0.09419]`, 레나 `[0.0, 0.79089, -0.08821]`. hero·relight에서도 불변.
- 판정 기준 C1~C4(측정 도출) 전부 충족. 진단 PNG (`stage3/artifacts/clay_couple/`, 1920×1080, gitignore) — **P1 확장 후 재렌더 md5 동일**:

| 파일 | md5 | bytes |
|---|---|---|
| `diag_jeongho_front_neck.png` | `5ffc5c40b30cbda3bf9db6a2e6e73f2a` | 811,979 |
| `diag_jeongho_34_neck.png` | `26349ed595bf65a715101b891ad8caca` | 843,698 |
| `diag_rena_front_neck.png` | `19bff5d1ef5757aa207a582f314016dc` | 1,095,712 |
| `diag_rena_34_neck.png` | `88fdafec271fdf999f3539f1a7629a05` | 1,310,855 |
| `diag_pair_wide.png` | `264efca246f7ea3bc579cdf0f9ab394f` | 791,384 |

## 4. G2 hero v1 + 사용자 판정 + P1 hero_relight

### 4.1 G2 hero v1 (기준 컷, md5 고정 유지)

- 경로: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_couple/hero_1080p.png` — 1920×1080, 888,977 B, md5 `0ae2efffd21f50a7b7c916f476f14c4e`.
- 사양: 카메라 `pos [0.62,1.86,2.38], look [-0.02,1.68,-0.03], fov 30`; 정호 `x -0.51, z 0.02, yaw +0.14` / 레나 `x 0.49, z -0.20, yaw -0.10`; 허리 크롭(하단 world y≈0.97/0.98), 머리 상단 여백 ≈106 px; 16×10 벽 + 보케 9·스파클 6.

**사용자 판정 (정본, 2026-12-22): ① 구분됨 ② 닮음 X 수준 절대 아님 ③ 질감·헤어 아님 ④ 분위기·구도 아님 — G2 반려 1회. 사유 미제공(추정 금지).**

| # | 질문 | 작업자 tentative 관찰 (hero v1) | 사용자 판정 |
|---|---|---|---|
| ① | 두 인물 구분·특징이 보이는가 | 구분됨. 정호 = 짧은 검은 머리·원형 검은 와이어 안경(v5f 자산)·짙은 눈썹·갈색 눈·온화한 미소·올리브 파카·크림 털 칼라·남색 스카프. 레나 = 구리빛 긴 웨이브·회녹색 눈·주근깨·로즈 미소·민트 코트·크림 카울·진주 귀걸이. | **통과(구분됨)** |
| ② | 실물 대비 닮음 X 양식 수준? (+ 비율 인상) | 인형 톤 단순화 얼굴, 사적 사진 대조 금지·미확인. 머리폭/어깨폭 0.893/0.991·2.97등신 bobblehead(s=1). | **아님(반려) — 닮음 X 수준 절대 아님** |
| ③ | 클레이 질감·헤어 완성도? | clay 그레인/툰 밴드/림 있음. 헤어 록이 굵은 튜브 인상, 레나 머리 오렌지 채도 강함, 피부 그레인 거친 소품 질감. | **아님(반려) — 질감·헤어 아님** |
| ④ | 분위기·조명·구도? | 밤 청록 배경·비대칭 보케/스파클·따뜻한 키·ACES/블룸. 3/4·허리 크롭이나 rest A자세로 양팔이 하단 중앙에서 화면상 맞닿아 손잡은 듯 보이고 하단 경계에 걸림. | **아님(반려) — 분위기·구도 아님** |

### 4.2 P1 hero_relight (마지막 씬 조정 1회, t=6) — 사용자 반려 2회차

- **첫 컷 PNG**: `/Users/heojeongho/Desktop/My/hwaro-worktrees/teaser-clay-couple/stage3/artifacts/clay_couple/hero_relight_1080p.png` — 1920×1080, **1,028,581 B**, md5 `bbf8711f977ab73d5be89a95656a90ac`.
- 씬 분기: `hero_relight`(`relight: true`) 전용. t=0..5(진단 5 + hero v1)는 코드 경로·md5 불변.
- **달라진 점 3줄 (hero v1 → hero_relight)**:
  1. **가슴 크롭 상승**: 카메라를 `pos [0.531,1.925,2.044], look [-0.02,1.77,-0.03], fov 30`으로 당기고(약 27% 확대, 3/4 각도 14.9° 유지) 간격을 `-0.55/+0.53`으로 4 cm씩 벌려 하단 world y≈1.15/1.17(가슴 위)에서 크롭 — 하단 중앙 양팔 맞닿음 제거(하단 밴드 좌우 팔 실루엣 간격 0.231 NDC ≈ 221 px), 머리 상단 여백 ≈122 px 유지.
  2. **배경·조명·헤어 정리**: 원판 보케 9개 제거(스파클 6개만 유지), 배경 벽을 16×10 → 최소 5.48×3.29(중심 [-1.16,1.475,-2.8], 좌단 −3.90 포함)로 축소, 측광을 측면광 방향으로 미세 조정(dir [-0.56,0.44,0.70], intensity 1.38, ambient 0.36, rim 0.48 — v6.2 [-0.36,0.50,0.80]/1.30/0.44/0.42에서 소폭), 레나 헤어 prim 4·5에 틴트 적용(채도 완화).
  3. **그림자 1회 시도 후 대체**: shadow:true + 최소 벽 + 1024² shadow map(예산 63,888,720+4,194,304=68,083,024 B 통과)으로 렌더해 보니 유효한 셀프섀도 이득 없이 정호 머리 그림자가 벽 오른쪽 끝(1.58)에서 잘린 어두운 얼룩이 우하단에 남음 → **shadow:false 대체**(측광 조정 유지, 최종 texture_bytes 63,888,720 B).
- **매핑·벽·그림자·헤어 결정 근거**:
  - **헤어 prim 매핑 (GLB JSON 실측)**: 레나 prim 4 = `clay_hair_copper`([0.730461, 0.323143, 0.155926]), prim 5 = `clay_hair_deep`([0.434154, 0.155926, 0.07036]); prim 8 = `clay_pearl`(진주 귀걸이, 헤어 아님) — planner의 5,8은 오류이고 reviewer 지적(4,5)이 맞음. 정호 prim 4 = `clay_hair_black`, prim 5 = `clay_hair_highlight`. 전 hair 재질 base color texture 없음(색은 baseColorFactor, 노멀맵만).
  - **헤어 채도 완화**: `hw.kit.draw`의 `color`는 머티리얼 base를 곱하는 것이 아니라 **대체**함(`u.color = d.color`, engine.rs:6103·618). 첫 시도에서 tint [0.88,1.06,1.40]을 그대로 전달해 머리가 흰색으로 날아갔고, 최종은 GLB baseColorFactor × tint의 최종 선형 base를 전달: prim 4 `[0.642805, 0.342532, 0.218297]`, prim 5 `[0.382055, 0.165282, 0.098504]`(≈25% chroma→luminance, 시각적으로 과한 오렌지 완화). clay 그레인/림 보존: `base_rgb = u.color.rgb * base_s.rgb` → `clay_albedo`(그레인) → `clay_light`(림) 경로(engine.rs:618-654); 렌더 헤어 클로즈업 크롭에서 노멀맵 그레인·림 유지 확인.
  - **벽 커버리지 계산**: relight 카메라(z=-2.8 평면) frustum 코너 = (-3.66,-0.07) (1.48,0.39) (-3.53,3.02) (1.40,2.78) → x[-3.66,1.48], y[-0.07,3.02]. 좌단 −3.90 커버 포함·10 cm 여유 → 벽 x[-3.90,1.58], y[-0.17,3.12] = **5.48 × 3.29**, 중심 **[-1.16, 1.475, -2.8]**. shadow ortho AABB(엔진 `world_bounds` 구): r=3.578 → big 3.77(texel 7.4 mm) vs 기존 16×10 벽 big 10.06(texel 19.6 mm), 액터만 big 1.75. 렌더에서 배경색 경계 없음(최종 relight 4코너 확인).
  - **그림자 결정**: 시도 렌더에서 우하단에 벽 끝에 잘린 정호 머리 그림자 얼룩이 보였고 인물 셀프섀도는 읽을 이득이 없어 **수용 불가 판정 → shadow:false 대체**. 로그: shadow:true 시도 회차에 `SHADOW map=1024x1024 format=Depth32Float bytes=4194304 strength=1 bias=0.002`, texture_bytes 68,083,024 확인; 최종 회차는 shadow map 로그 없음, texture_bytes 63,888,720.
  - **보케/스파클**: HERO_BOKEH 9 제거, RELIGHT_SPARKLES 6 유지(역투영 배치, 실루엣과 비겹침·프레임 내).
  - **측광**: dir [-0.56,0.44,0.70], color [1.0,0.86,0.70], intensity 1.38, ambient 0.36, clay rim 0.48 — v6.2에서 소폭 이탈, 전면 평탄 완화.
- **P1 hero_relight 사용자 판정 (정본, 2026-12-22) — G2 반려 2회차(2연속) 확정**:
  - ② 원문: "코 부분이 못생겼고, 캐릭터가 너무 못생겨 보이며, 머리카락이 너무 뭉텅뭉텅하고 가느다란 느낌이 전혀 없고, 귀 부분이 정상이 아닌 것 같고, 몸 부분이 너무 각져 있고, 목이 엄청 두껍다."
  - ③ 원문: "전혀 나아지지 않았다."
  - ④ 원문: "잘 모르겠다, 뭐가 변한 건지 차이가 없어 보인다." (씬 체감 변화 없음으로 기록)
  - ①은 이번 반려 사유에 별도 언급 없음(추정 추가 금지).
  - **G2 반려 2회(2연속) 확정 → P2 재조형 전환.** P2-1 기준 문서: `docs/design/teaser-clay-couple-rebuild-plan.md`.

| # | 질문 | 작업자 tentative 관찰 (hero_relight) | 사용자 판정 (hero_relight) |
|---|---|---|---|
| ① | 두 인물 구분·특징 | 구분 유지. 레나 구리빛 헤어가 채도 완화로 차분해졌으나 웨이브·회녹색 눈·주근깨·민트 코트로 식별; 정호 검은 머리·안경·올리브 파카 유지. | **별도 언급 없음** (v1 판정: 구분됨) |
| ② | 실물 대비 닮음 X 수준 (+ 비율 인상) | **자산 고정(s=1·원본 v5f/v5 지오메트리 무수정)이라 구조적 개선 없음.** 두상·얼굴 조형·bobblehead 비율(2.97등신) 변화 0; 색·조명·크롭만 변경. | **아님(반려 2회차)** — 원문: 코 부분이 못생겼고, 캐릭터가 너무 못생겨 보이며, 머리카락이 너무 뭉텅뭉텅하고 가느다란 느낌이 전혀 없고, 귀 부분이 정상이 아닌 것 같고, 몸 부분이 너무 각져 있고, 목이 엄청 두껍다. |
| ③ | 클레이 질감·헤어 완성도 | 지오메트리·헤어 록 조형 변화 없음. 레나 헤어 채도 완화(대략 20% 수준)로 과한 오렌지 감소, clay 그레인·림 유지; 피부·코트 질감은 동일. | **아님(반려 2회차)** — 원문: 전혀 나아지지 않았다. |
| ④ | 분위기·조명·구도 | 가슴 크롭으로 하단 중앙 팔 맞닿음 제거, 원판 보케 제거·스파클만으로 밤하늘 정리, 배경 경계·그림자 얼룩 없음, 측면광 강화로 전면 평탄 완화, 3/4 구도·헤드룸(≈122 px) 유지. | **아님(반려 2회차)** — 원문: 잘 모르겠다, 뭐가 변한 건지 차이가 없어 보인다. (씬 체감 변화 없음으로 기록) |

- **G2 반려 누적 2회(2연속) 확정**: P1은 마지막 씬 조정 1회로 종료. 이제 빌더·자산 재조형(P2)으로 전환하며, P2-1은 기준 문서·실측 증거만 작성(빌더·씬·GLB 미수정). P2 내부 인물별 프리뷰 수정 ≤2회, 사용자 반려 총 2회(새 카운트) 규칙은 `teaser-clay-couple-rebuild-plan.md` §6 참조.
- **F1 명시**: F1(흉상 2개 나란히)은 진단용이며 합격 대체재가 아니다. 이번 산출물은 G1 진단 5컷 + hero v1 + hero_relight이며 F1 미제작.

## 5. 백업·회귀 증거

- **백업**: `stage3/run/backup_g2_v1/` — `teaser_clay_couple_scene.js` `9bf325cdf7ab62991ff45a3fe2133ed8`, `smoke_teaser_clay_couple.sh` `12eb45464a08d5f2868ad6951000d186`, `teaser-clay-couple-plan.md` `5508bcce85dd4319a880c9e5ee4a97ed`, `teaser-clay-couple-2026-12-22.md` `c5419bce63f25d67efa35a20c176dd1c`, `hero_1080p.png` `0ae2efffd21f50a7b7c916f476f14c4e` + `md5.txt`. 스모크 이후 전 파일 md5 일치 확인(무손상; 스모크는 이 폴더를 삭제·수정하지 않음).
- `cargo test --release`: `test result: ok. 51 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out`
- `bash regress.sh`: `same kit/gltf/postfx/texlight` → `BASELINE OK (4)`
- `bash smoke_teaser_clay_couple.sh`: **`CLAY COUPLE SMOKE OK`**
  - 원본 자산 4개 md5 불변: `5a78314921c821a47195d180238dea90` / `e33d491621160224187270d2cb42e4b2` / `499e21407feb177ebfb76efb23c65631` / `7f516708f633ede57015832f00d19d58`
  - 2회 렌더 md5 일치·1920×1080 DIMS OK·서로 다른 7컷: frames 0..5 고정 md5 = `5ffc5c40…`/`26349ed5…`/`19bff5d1…`/`88fdafec…`/`264efca2…`/`0ae2efff…` (백업·G1/G2 증거와 동일), frame 6 hero_relight `bbf8711f977ab73d5be89a95656a90ac`
  - 로그 계약: 4× GLTF 로드, kept/dropped, `TEASER FRAME t=0..6` (t=5 hero_pair_34, t=6 hero_relight shadow=off), `CLAY11 ... rim=0.42` + `... rim=0.48`, `POSTFX_HDR ... tonemap=aces exposure=1.18 bloom=0.46 threshold=0.6`, finish 패스 없음(aa=1), shadow map 로그 없음
  - `render_ms=2148/2315(직전 회차 2157/2146) texture_bytes=63888720 cap=134217728 (within budget; no shadow map)`
- `git diff --stat -- stage3/src`: 빈 출력 (엔진 무수정)
- `git status --porcelain=v1 -uall`: 의도된 파일만 — `docs/design/teaser-clay-couple-plan.md`, `docs/review/teaser-clay-couple-2026-12-22.md`, `stage3/scenes/teaser_clay_couple_scene.js`, `stage3/smoke_teaser_clay_couple.sh`, `stage3/tools/measure_clay_couple.mjs` (모두 `??`, 미커밋). 아티팩트 `stage3/artifacts/clay_couple/*`·`run/`(backup 포함)은 gitignore대로 미추적. **커밋하지 않음.**

## 6. 남은 한계·미확인·사용자 판정 필요

- **G2 반려 2회(2연속) 확정 → P2 전환**: hero_relight 사용자 판정 원문은 §4.2. P2-1 기준 문서 `docs/design/teaser-clay-couple-rebuild-plan.md` 작성(빌더·씬·GLB 미수정, 빌더 구현은 승인 후).
- **② 구조적 개선 없음**: P1은 색·조명·크롭만 조정했고 자산 고정으로 얼굴·비율·닮음 변화가 없었다(사용자 ② 반려 사유의 직접 배경). P2에서 흉부 전체 primitive 분리형 재조형으로 다룬다.
- **그림자**: shadow:true 1회 시도 후 잘린 그림자 얼룩으로 shadow:false 대체(최종 예산 63,888,720 B).
- **aa 1 / outline 없음**: 4자산 1080p HDR 예산으로 aa2 불가(필요 136.08MiB > 128MiB).
- **정호 안경·레나 주근깨**: 원본 자산(v5f/v5) 포함 요소 그대로. 사적 레퍼런스 사진 대조는 범위 제한상 미실시.
