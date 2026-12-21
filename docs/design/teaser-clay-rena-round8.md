# 티저 클레이 캐릭터 8차 — 레나 클레이 흉상 시네마틱 씬 패스 v6 (2026-12-18)

- 상태: **8차 v6.2 구현·스모크(`CLAY RENA SMOKE OK`)·Baseline(`BASELINE OK (4)`) 통과 — 사용자 시각 승인 대기.**
- 작업 트리: `/Users/heojeongho/Desktop/My/hwaro-worktrees/clay-rena-v6` (브랜치 `feat/clay-rena-v6`, 기준 main `66b1001`, 미커밋). main 작업 트리 clean 유지.
- 발단: 사용자 피드백 "영상느낌과 가까워졌어 이거 작업했던거 어떤식으로했는지 기록해놔 나중에 참고해서 하게끔 또한 레나 캐릭터도 이런식으로 다시 개선해봐. 그리고 저기에 추가해 저 남자는 빼버리고."
  - 같은 피드백 중 작업법 기록은 `docs/research/clay-cinematic-pass-workflow-2026-12-18.md`(clay-short 워크트리), clay night에 레나 추가·남자 제거는 `docs/design/short-clay-night-v3-plan.md` §10·`docs/review/short-clay-night-v3-2026-12-18.md` v3.4 절에 기록.
  - 이 문서는 hwaro 티저 측 레나 클레이 흉상(7차 v5 POC)에 clay night v3.3의 시네마틱 문법을 적용한 **씬 패스**를 다룬다.
- 관련: [7차 설계](teaser-clay-rena-round7.md), [7차 검수](../review/teaser-clay-rena-round7-2026-12-17.md), [8차 검수](../review/teaser-clay-rena-round8-2026-12-18.md), `stage3/scenes/teaser_clay_rena_scene.js`, `stage3/smoke_teaser_clay_rena.sh`, `stage3/tools/blender/build_clay_rena.py`(무수정)

## 1. 변경 범위 (씬·스모크 패턴만; GLB·builder·engine 무수정)

- `stage3/scenes/teaser_clay_rena_scene.js`: 베이지 단색 clear·단일 약한 빛·약한 그레이드·outline on → 밤 청록 배경 + 따뜻한 키/강한 클레이 림 + ACES/블룸/비네트 그레이드 + 비대칭 보케 오브 + 살짝 클로즈한 3/4 구도.
- `stage3/smoke_teaser_clay_rena.sh`: grep 패턴 2줄만 변경 — `CLAY11 ... rim=0.15` → `rim=0.42`, `FINISH11 aa=2 outline=on width=1 threshold=0.08 color=0.2,0.13,0.1` → `FINISH11 aa=2 outline=off width=0 threshold=0 color=0,0,0`.
- 미변경: `stage3/tools/blender/build_clay_rena.py`·`assets/teaser/clay/{rena_clay.glb,build_meta.json,README.md}`(GLB md5 `e33d491621160224187270d2cb42e4b2` 불변, 7,589,680 B, checks 25/25), `stage3/src/**`, baseline, 다른 씬, 참조 사진(저장소 미복사).

## 2. v6.2 씬 사양 (as-built)

- `CLEAR = [0.030, 0.045, 0.070, 1.0]`.
- `hw.kit.clay({ toon: { bands: 3, softness: 0.50 }, clay: { wrap: 0.56, grain: 0.055, grainScale: 16, rim: 0.42 } })`.
- `GRADE = { aa: 2, exposure: 1.18, tonemap: "aces", bloom: 0.46, bloomThreshold: 0.60, brightness: 1.035, contrast: 1.10, saturation: 1.10, vignette: 0.22 }` — **outline 없음**(HDR exposure/ACES/bloom + aa2 조합에서 1920×1080 R32F depth_lin outline 타깃까지 128MB job texture cap을 초과해 실패; aa2 SSAA를 유지하고 outline을 생략).
- `LIGHT = { dir: [-0.36, 0.50, 0.80], color: [1.0, 0.86, 0.70], intensity: 1.30, ambient: 0.44, shadow: false }` (따뜻한 키; clay rim은 같은 light.color를 곱하는 엔진 제약상 웜 림).
- `SHOT = { name: "clay_rena_34", pos: [0.40, 0.73, 2.62], look: [0.0, 0.655, 0.0], fov: 29, rot: [0.0, -0.30, 0.0], scale: 1.0 }` (7차 pos z 2.85·fov 30·rot y −0.26보다 약 8% 클로즈(pos z 2.85→2.62), fov 30→29 포함 화면 약 12% 확대, 3/4 강화).
- **배경벽**: `hw.kit.primitives.sphere(1, 16)`을 `pos [-1.26, 0.42, -8.25]`, `scale 6.0`으로 그린 큰 구체, `color [0.055, 0.105, 0.155]`, `emissive 0.10`. 왼쪽 밝고 오른쪽 어두운 밤 청록 그라데이션(화면 4모서리 모두 구체 내부, 오브(z −1.18~−1.78) 뒤에 위치).
- **오브(보케 9 + 스파클 6)**: 비대칭 배치, 화면 밖 잘림 0.
  - 좌상단 웜 클러스터 5: amberSoft r 0.090 `[-1.18,1.44,-1.62]`·amberHot r 0.058 `[-0.90,1.25,-1.35]`·cream r 0.050 `[-1.32,1.20,-1.72]`·amberHot r 0.040 `[-0.72,1.42,-1.55]`·amberSoft r 0.046 `[-0.76,1.16,-1.18]`.
  - 우측 쿨 클러스터 3: tealSoft r 0.072 `[1.20,1.24,-1.55]`·tealHot r 0.055 `[1.38,0.94,-1.70]`·tealSoft r 0.046 `[1.04,0.58,-1.25]`.
  - 코랄 1: coralHot r 0.045 `[-1.08,0.68,-1.25]`.
  - 스파클 6(sparkCream 4·sparkAmber 2, r 0.010~0.013): `[-1.48,1.38,-1.78]`, `[-0.62,1.52,-1.65]`, `[-1.05,1.62,-1.75]`, `[1.12,1.42,-1.68]`, `[1.46,0.68,-1.55]`, `[-0.42,1.26,-1.45]`.
  - 팔레트(엔진 emissive 0..1 제한으로 hot/soft 2단): amberHot `[0.58,0.27,0.10]` e0.85 / amberSoft `[0.35,0.17,0.08]` e0.35 / cream `[0.55,0.45,0.32]` e0.82 / tealHot `[0.14,0.24,0.36]` e0.92 / tealSoft `[0.06,0.13,0.22]` e0.35 / coralHot `[0.50,0.22,0.17]` e0.80 / sparkCream `[0.80,0.70,0.52]` e0.95 / sparkAmber `[0.75,0.42,0.19]` e0.95.
- draws 31(벽 1 + 오브 15 + 모델 노드 15), 결정론(고정 배열, `Math.random`/`Date` 0), `TEASER CLAY RENA`/`TEASER FRAME t=0 shot=clay_rena_34` 로그 유지.

## 3. 반복(worker 2패스 + 메인 이미지 판정)

- **v6.1**: 위 구도·그레이드를 먼저 적용했으나 배경 오브 24개(보케 14+스파클 10)가 좌우 대칭 폴카도트처럼 보이고 인물이 어둡고 회색빛 → 메인이 "색종이 스티커" 지적.
- **v6.2(최종)**: 큰 밤 청록 배경 구체 그라데이션 도입, 오브를 비대칭 소수(보케 9+스파클 6)·저채도 2단 팔레트로 축소, 따뜻한 키 1.30·exposure 1.18·bloom 0.46/0.60·rim 0.42로 인물을 밝고 생기 있게, SHOT z 2.62·fov 29·rot −0.30으로 약 12% 확대.

## 4. 시각 작업 관문 (필수 칸)

- 첫 컷 PNG 경로: `/Users/heojeongho/Desktop/My/hwaro-worktrees/clay-rena-v6/stage3/artifacts/clay_rena/rena_clay_1080p.png` (1920×1080, 967,160 B, md5 `9250b3077b64a4615054c600ecd713ad`)
- 달라진 점 3줄:
  1. 베이지 단색 배경을 **밤 청록 그라데이션 배경벽 + 비대칭 보케/스파클(좌상단 따뜻한 앰버·크림, 우측 쿨 틸, 코랄 1)**로 교체해 clay night의 야간 제작실 분위기를 만들었다.
  2. 따뜻한 키(1.30·ambient 0.44·#ffc48a 계열 색)와 강한 클레이 림(0.42), ACES·블룸(0.46/0.60)·exposure 1.18·contrast 1.10·saturation 1.10·따뜻한 brightness 1.035·vignette 0.22로 인물의 피부·구리 머리·민트 코트를 살렸다(outline은 HDR+aa2 텍스처 한도 때문에 생략).
  3. 3/4 구도를 약 8% 클로즈(pos z 2.85→2.62)·fov 29로 당겨 화면 약 12% 확대해 흉상을 더 크게 배치했다. **캐릭터 지오메트리·재질 팔레트·GLB는 7차 v5 그대로**(GLB md5 `e33d4916…` 불변) — 이번 패스는 씬·조명·구도 한정.
- **사용자 시각 승인 대기**: 최종 심미 판정은 사용자 몫이며 승인 전 완료로 표기하지 않는다.

## 5. 계약·검증 실측

- `bash stage3/smoke_teaser_clay_rena.sh` → `CLAY RENA SMOKE OK`
  - Blender 빌드 2회 md5 동일 `e33d491621160224187270d2cb42e4b2` (7,589,680 B, verts 56,731·tris 74,748, `checks=25_all_pass`)
  - 1080p 2회 렌더 md5 동일 `9250b3077b64a4615054c600ecd713ad`, 967,160 B, `DIMS OK` 1920×1080, render_ms 195/181(메인 최종 result.json; 이전 main 회차 191/173·worker 회차 188/176), texture_bytes 31,920,808, encode_ms·anim.mp4는 최종 result.json 참조
  - result 로그: `TEASER FRAME t=0 shot=clay_rena_34 draws=31 center=240,210,183 corner=10,34,48`, `POSTFX_HDR format=Rgba16Float tonemap=aces exposure=1.18 bloom=0.46 threshold=0.6`, `CLAY11 ... rim=0.42`, `FINISH11 aa=2 outline=off width=0 threshold=0 color=0,0,0`, `GLTF_PBR ... prims=15 pbr_prims=8`
- `cd stage3 && bash regress.sh` → `BASELINE OK (4)`
- 엔진 `stage3/src/**`·baseline·builder·GLB 수정 0, 참조 사진 저장소 복사 0, scene/smoke 외 변경 0.

## 6. 남은 한계 (정직)

- **지오메트리·팔레트 무변경**: 레나 흉상의 조형·재질 팔레트는 7차 v5 그대로다. 7차 한계(스타일화된 클레이 인형, 사진 1:1 초상 아님, analytic 87파트 헤어·다문 미소 등)는 그대로 남는다.
- **블룸·보케**: 엔진 블룸 커널이 half-res 7탭(반경 약 6px)이라 큰 소프트 디스퍼전이 아니라 국소 글로우이고, 큰 오브는 경계가 또렷한 원판으로 보인다. DOF·쿨 림·다중 라이트는 엔진 clay 경로에 없다.
- **outline 생략**: HDR+aa2와 outline을 동시에 쓸 수 없어(outline depth_lin 타깃이 128MB cap 초과) aa2를 택하고 outline을 뺐다. outline을 원하면 aa1로 내려야 한다.
- **배경벽 밴드**: 배경벽도 씬 공용 clay(toon 3밴드) 셰이더를 타 좌→우 명도 차 약 1.3배의 약한 밴드·그레인이 남는다.
- 사용자 시각 승인 전이며, 미커밋(`feat/clay-rena-v6`).
